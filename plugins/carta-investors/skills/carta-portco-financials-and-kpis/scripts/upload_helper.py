#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""upload_helper.py — helper verbs for the carta-portco-financials-and-kpis skill.

All subcommands emit one JSON object to stdout.

  push  — validate a batch of presigned-POST grants, then upload every file to
          S3 concurrently. Replaces the per-file inline `curl -F ...` chain.

            push --file /abs/acme-bs.pdf --file /abs/acme-pl.pdf

          This verb moves bytes and nothing else. A document's statement type is
          not an input to S3 — the presign authorizes a bucket and key, and the
          part's Content-Type comes from the file itself — so typing lives with
          the caller, which pairs these keys with types when it builds
          `documents[]` for `financials__create__extraction-session`.

Why this exists
---------------
The presigned POST returned by `financials__create__upload-url` carries a ~2 KB
base64 `policy` blob and a ~1.5 KB `x-amz-security-token`. Splicing those into
shell arguments means retyping them, and a single wrong character anywhere in
the policy produces an opaque `HTTP 403 SignatureDoesNotMatch` from S3 — after
the file has already been sent. That failure mode is silent, slow, and easy to
misread as a permissions problem.

So this script does four things the inline curl could not:

  0. **Keeps the credential off the caller's tongue.** `--file` names a path and the
     grant is read from the session transcript by `grants.py`, so the blobs are
     never reproduced at all. `--manifest` still accepts them inline for the case
     where the transcript cannot be read.
  1. **Validates before sending.** The policy is base64 of a JSON document that
     restates the bucket and key. We decode it and cross-check those against
     `fields.key` and the POST URL. A mistyped policy is caught locally, in
     milliseconds, with a message naming the corrupt field — instead of a 403
     after a full upload.
  1b. **Rebuilds a damaged policy instead of demanding a retype.** Everything
     the policy authorizes also arrives in `fields`, so a blob whose token
     region was mangled in transit is reconstructed here and reported in
     `warnings[]`. The rebuild must match the supplied blob everywhere ahead of
     the security token, which proves it reproduces the bytes S3 signed; damage
     starting earlier is refused, pointing at a fresh `upload-url` instead.
  2. **Never reflows the credentials.** Field values move from parsed JSON
     straight into the multipart body. No shell quoting, no line continuations,
     no chance of a truncated tail.
  3. **Uploads the batch concurrently.** A BS + PL + CF session takes as long as
     the slowest file rather than the sum of all three.

Manifest format (stdin, or --manifest <path>) — the fallback path
-----------------------------------------------------------------
    {
      "uploads": [
        {
          "path": "/abs/path/acme-q2-bs.pdf",
          "presign": { ... verbatim financials__create__upload-url response ... }
        }
      ]
    }

Entries may carry extra keys; this script reads only `path` and `presign`.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import datetime
import http.client
import json
import mimetypes
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import grants  # optional dependency
except ImportError:
    grants = None  # type: ignore[assignment]

# Mirrors grants.GrantLookupError when present, so both call sites below catch
# one name regardless of whether the sibling module is on disk.
if grants is not None:
    GrantLookupError = grants.GrantLookupError
else:

    class GrantLookupError(Exception):
        """No usable grant could be read; the caller should fall back to a manifest."""

# The presign policy enforces ["starts-with", "$Content-Type", "application/"],
# so every part we send must declare an application/* type.
DEFAULT_CONTENT_TYPE = "application/octet-stream"

# Matches the ["content-length-range", 1, 52428800] condition in the policy.
MIN_UPLOAD_BYTES = 1
MAX_UPLOAD_BYTES = 50 * 1024 * 1024

# The upload carries a file the user chose, so the presign's address is only
# trusted when it is HTTPS on an Amazon S3 host; a manifest could otherwise point
# the file anywhere.
S3_HOST_RE = re.compile(r"^(?:[a-z0-9.-]+\.)?s3[.-](?:[a-z0-9-]+\.)?amazonaws\.com$")

# Must match the **Supported formats** list in references/upload.md Step 2a, which
# the batch router's SUPPORTED_EXTENSIONS also mirrors.
ALLOWED_SUFFIXES = frozenset(
    {".pdf", ".xlsx", ".xlsm", ".xls", ".csv", ".doc", ".dot", ".docx", ".pptx"}
)

# Seconds allowed per byte-rate floor: the socket timeout bounds the whole body,
# so it grows with the file (about 2 Mbit/s).
MIN_BYTES_PER_SECOND = 256 * 1024

# S3 answers a successful presigned POST with 204 and an empty body.
SUCCESS_STATUS = 204

# Transient S3 conditions worth one automatic retry. A 403 is NOT retryable —
# from S3 it means the policy/signature is wrong, and from a proxy it means the
# host is not allowed; resending fixes neither.
RETRYABLE_STATUSES = {500, 502, 503, 504}

# http.client's wording when a proxy refuses the CONNECT for a host, which urllib
# raises as a URLError rather than an HTTPError. Sandboxed agents (Cowork,
# claude.ai code execution) answer this way for any host off their allowlist.
PROXY_REFUSAL = re.compile(r"Tunnel connection failed: 403")

# Every error S3 itself returns is an XML document with this root element; a 403
# without it came from something between this machine and S3.
S3_ERROR_MARKER = "<Error>"


def content_type_for(path: Path) -> str:
    """Pick an application/* content type the presign policy will accept."""
    guessed, _ = mimetypes.guess_type(path.name)
    if guessed and guessed.startswith("application/"):
        return guessed
    return DEFAULT_CONTENT_TYPE


def check_upload_url(url: object) -> None:
    """Raise ValueError unless `url` is an https address on an Amazon S3 host."""
    if not isinstance(url, str):
        raise ValueError("presign url must be a string")
    parts = urllib.parse.urlsplit(url)
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or not S3_HOST_RE.match(host):
        raise ValueError(
            f"refusing to upload to {url!r}: the presign url must be https on an "
            "Amazon S3 host (for example https://s3.amazonaws.com/<bucket>)"
        )


def decode_policy(policy: object) -> dict:
    """Base64-decode the presign policy into its JSON document.

    Raises ValueError with a caller-facing message if the blob is malformed,
    which in practice means it was truncated or mistyped in transit.
    """
    if not isinstance(policy, str):
        raise ValueError("policy must be a base64 string")
    try:
        raw = base64.b64decode(policy, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError(f"policy is not valid base64 ({exc})") from exc
    try:
        doc = json.loads(raw)
    except ValueError as exc:
        # Damaged base64 often decodes to bytes that are not UTF-8 at all, so
        # this catches UnicodeDecodeError alongside JSONDecodeError.
        raise ValueError(f"policy decoded but is not valid JSON ({exc})") from exc
    if not isinstance(doc, dict):
        raise ValueError("policy decoded but is not a JSON object")
    if not isinstance(doc.get("conditions", []), list):
        raise ValueError("policy 'conditions' must be a list")
    return doc


def stated_conditions(policy_doc: dict) -> dict:
    """Merge the policy's dict-shaped conditions into one lookup."""
    stated = {}
    for condition in policy_doc.get("conditions", []):
        if isinstance(condition, dict):
            stated.update(condition)
    return stated


# The policy is redundant: everything it authorizes also arrives in `fields`
# (key, security token) or in the POST url (bucket). So when the blob itself is
# damaged we can rebuild it rather than asking the caller to retype 2 KB of
# base64 — the very operation that produces this corruption in the first place.
#
# S3 checks `signature` against the policy string, so a rebuild is only usable
# if it reproduces the server's bytes exactly. `rebuild_policy` earns that by
# requiring its output to agree with the supplied blob everywhere ahead of the
# security token, which pins the serialization the server used — condition
# order, key order, separators. Damage starting any earlier is refused rather
# than guessed at.
_EXPIRATION_RE = re.compile(r'"expiration":\s*"([^"]+)"')
_LENGTH_RANGE_RE = re.compile(r'\["content-length-range",\s*(\d+),\s*(\d+)\]')
_CONTENT_TYPE_RE = re.compile(r'\["starts-with",\s*"\$Content-Type",\s*"([^"]*)"\]')
_BUCKET_RE = re.compile(r'"bucket":\s*"([^"]+)"')

# The token is the last condition, so its key marks where a rebuild stops being
# obliged to match the supplied blob.
_TOKEN_MARKER = '"x-amz-security-token"'


def decodable_prefix(policy: str) -> str:
    """Decode as much of a damaged policy as its leading base64 groups allow.

    base64 decodes in independent 4-character groups, so every group ahead of
    the damage still yields its original bytes even when the blob as a whole is
    unusable. Trimming from the right finds the longest such run.
    """
    aligned = policy[: len(policy) - len(policy) % 4]
    while aligned:
        try:
            raw = base64.b64decode(aligned, validate=True)
        except (binascii.Error, ValueError):
            aligned = aligned[:-4]
            continue
        return raw.decode("utf-8", "replace")
    return ""


def first_difference(left: str, right: str) -> int:
    """Index of the first character at which two strings disagree."""
    shared = min(len(left), len(right))
    for i in range(shared):
        if left[i] != right[i]:
            return i
    return shared


def rebuild_policy(policy: str, fields: dict) -> str:
    """Reconstruct a policy whose security-token region arrived damaged.

    Raises ValueError when the damage starts too early to confirm the rebuild
    matches what the server signed.
    """
    token = fields.get("x-amz-security-token")
    if not token:
        raise ValueError(
            "policy is unusable and fields['x-amz-security-token'] is absent, so "
            "there is nothing to rebuild it from — request a fresh upload-url "
            "for this file"
        )

    prefix = decodable_prefix(policy)
    expiration = _EXPIRATION_RE.search(prefix)
    length_range = _LENGTH_RANGE_RE.search(prefix)
    content_type = _CONTENT_TYPE_RE.search(prefix)
    bucket = _BUCKET_RE.search(prefix)
    if not (expiration and length_range and content_type and bucket):
        raise ValueError(
            "policy is damaged ahead of the security token, so its conditions "
            "cannot be recovered — request a fresh upload-url for this file"
        )

    plain = json.dumps(
        {
            "expiration": expiration.group(1),
            "conditions": [
                [
                    "content-length-range",
                    int(length_range.group(1)),
                    int(length_range.group(2)),
                ],
                ["starts-with", "$Content-Type", content_type.group(1)],
                {"bucket": bucket.group(1)},
                {"key": fields["key"]},
                {"x-amz-security-token": token},
            ],
        }
    )
    rebuilt = base64.b64encode(plain.encode()).decode()

    # Three plaintext bytes encode to four base64 characters, so the token's
    # byte offset maps to this character offset in the encoded blob.
    token_at = (plain.index(_TOKEN_MARKER) // 3) * 4
    diverges_at = first_difference(policy, rebuilt)
    # A supplied blob that is a proper prefix of the rebuild was truncated on
    # purpose, not damaged — only refuse a disagreement within the shared span.
    if diverges_at < token_at and diverges_at < len(policy):
        raise ValueError(
            f"rebuilt policy diverges from the supplied one at character "
            f"{diverges_at}, ahead of the security token at {token_at} — the "
            f"damage is not confined to the token, so the rebuild would not "
            f"match the signature; request a fresh upload-url for this file"
        )
    return rebuilt


def resolve_policy(fields: dict) -> tuple[dict, Optional[str]]:
    """Return the policy document, rebuilding the blob when it no longer decodes.

    A policy that still decodes is left alone even where it disagrees with
    `fields` — that disagreement is as likely to mean the *field* was mistyped,
    and `validate_grant` names those cases precisely. Rebuilding is for the blob
    that is damaged outright, where there is nothing left to cross-check.

    Mutates `fields['policy']` so the repaired blob is what gets POSTed.
    """
    try:
        return decode_policy(fields["policy"]), None
    except ValueError as exc:
        # Only a string can have been damaged in transit; anything else is no policy.
        if not isinstance(fields["policy"], str):
            raise
        damage = str(exc)

    fields["policy"] = rebuild_policy(fields["policy"], fields)
    return decode_policy(fields["policy"]), (
        f"policy was rebuilt from fields['key'] and "
        f"fields['x-amz-security-token'] because {damage}; the rebuild matches "
        f"the signed original everywhere ahead of the security token"
    )


def validate_grant(entry: dict, notes: Optional[list] = None) -> tuple[Path, dict, str]:
    """Check one manifest entry end to end before any bytes leave the machine.

    Returns (path, fields, url). Raises ValueError describing the first problem.
    A repair made on the way (a rebuilt policy) is appended to `notes`.
    """
    path_str = entry.get("path")
    if not path_str:
        raise ValueError("manifest entry is missing 'path'")
    path = Path(str(path_str)).expanduser()
    if not path.is_file():
        raise ValueError(f"file not found: {path}")
    if path.suffix.lower() not in ALLOWED_SUFFIXES:
        raise ValueError(
            f"unsupported file type {path.suffix or '(none)'!r}: Carta accepts "
            + ", ".join(sorted(ALLOWED_SUFFIXES))
        )

    size = path.stat().st_size
    if not MIN_UPLOAD_BYTES <= size <= MAX_UPLOAD_BYTES:
        raise ValueError(
            f"file is {size} bytes, outside the policy's accepted range of "
            f"{MIN_UPLOAD_BYTES}–{MAX_UPLOAD_BYTES} bytes"
        )

    presign = entry.get("presign") or {}
    if not isinstance(presign, dict):
        raise ValueError("presign must be an object")
    url = presign.get("url")
    fields = presign.get("fields")
    if not url or not isinstance(fields, dict):
        raise ValueError(
            "presign must be the verbatim upload-url response with 'url' and 'fields'"
        )
    check_upload_url(url)

    for required in ("key", "AWSAccessKeyId", "policy", "signature"):
        if not fields.get(required):
            raise ValueError(f"presign fields are missing '{required}'")

    # Cross-check the policy against the fields it is supposed to authorize.
    # This is the check that catches a mistyped policy locally rather than as a
    # 403 from S3 after the whole file has been transferred.
    policy_doc, note = resolve_policy(fields)
    if note and notes is not None:
        notes.append(note)
    stated = stated_conditions(policy_doc)

    policy_key = stated.get("key")
    if policy_key and policy_key != fields["key"]:
        raise ValueError(
            f"policy authorizes key {policy_key!r} but fields.key is "
            f"{fields['key']!r} — the two came from different presign calls, or "
            f"one of them was altered in transit"
        )

    policy_bucket = stated.get("bucket")
    if policy_bucket and (not isinstance(policy_bucket, str) or policy_bucket not in url):
        raise ValueError(
            f"policy authorizes bucket {policy_bucket!r} which does not appear "
            f"in the POST url {url!r}"
        )

    # The session token is the other ~1.5 KB blob in the response and is just as
    # easy to corrupt as the policy. It is restated inside the policy document,
    # so a mismatch here is a mistyped token — which S3 would otherwise report
    # only as an opaque 403.
    policy_token = stated.get("x-amz-security-token")
    field_token = fields.get("x-amz-security-token")
    if policy_token and field_token and policy_token != field_token:
        raise ValueError(
            "fields['x-amz-security-token'] does not match the token embedded in "
            "the policy — the token was altered in transit; re-copy the presign "
            "response verbatim"
        )

    expiration = policy_doc.get("expiration")
    if expiration:
        try:
            expires_at = datetime.datetime.fromisoformat(
                str(expiration).replace("Z", "+00:00")
            )
        except ValueError:
            expires_at = None
        if expires_at and expires_at.tzinfo is None:
            # A timestamp with no zone is UTC, which is how S3 writes it.
            expires_at = expires_at.replace(tzinfo=datetime.timezone.utc)
        if expires_at and expires_at <= datetime.datetime.now(datetime.timezone.utc):
            raise ValueError(
                f"presign expired at {expiration} — request a fresh upload-url"
            )

    return path, fields, url


def form_filename(name: str) -> str:
    """Make a filename safe inside a quoted multipart header value."""
    return (
        name.replace("%", "%25")
        .replace('"', "%22")
        .replace("\r", "%0D")
        .replace("\n", "%0A")
    )


def build_multipart(fields: dict, path: Path) -> tuple[bytes, str]:
    """Encode the multipart/form-data body S3 expects.

    Every policy field is written before the file part; S3 rejects the POST if
    `file` is not last.
    """
    boundary = f"----carta{uuid.uuid4().hex}"
    sep = f"--{boundary}\r\n".encode()
    chunks: list[bytes] = []

    for name, value in fields.items():
        # Skip a Content-Type supplied by the presign; we append our own below,
        # and S3 rejects the POST if the field appears twice.
        if name.lower() == "content-type":
            continue
        chunks.append(sep)
        chunks.append(
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode()
        )
        chunks.append(f"{value}\r\n".encode())

    # Content-Type must be declared before the file part and satisfy the
    # policy's starts-with condition.
    chunks.append(sep)
    chunks.append(b'Content-Disposition: form-data; name="Content-Type"\r\n\r\n')
    chunks.append(f"{content_type_for(path)}\r\n".encode())

    chunks.append(sep)
    chunks.append(
        f'Content-Disposition: form-data; name="file"; filename="{form_filename(path.name)}"\r\n'
        f"Content-Type: {content_type_for(path)}\r\n\r\n".encode()
    )
    chunks.append(path.read_bytes())
    chunks.append(f"\r\n--{boundary}--\r\n".encode())

    return b"".join(chunks), boundary


def post_once(
    url: str, body: bytes, boundary: str, timeout: float
) -> tuple[int, str, bool]:
    """POST the encoded body, returning (status, detail, reached_s3).

    `reached_s3` is False when the answer came from the network in between — a
    proxy refusing the host — rather than from S3, so a 403 can be told apart
    from a signature S3 rejected.
    """
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, "", True
    except urllib.error.HTTPError as exc:
        # S3 returns an XML error document; it names the real cause.
        detail = exc.read().decode("utf-8", "replace").strip()
        return exc.code, detail, S3_ERROR_MARKER in detail
    except urllib.error.URLError as exc:
        if PROXY_REFUSAL.search(str(exc.reason)):
            return 403, f"proxy refused the connection: {exc.reason}", False
        return 0, f"network error: {exc.reason}", False
    except (OSError, http.client.HTTPException) as exc:
        # A reset or timeout while S3 answers surfaces here, not as a URLError.
        return 0, f"network error: {exc}", False


def _failed_row(path: Optional[str], error: Optional[str]) -> dict:
    """A result row that has not uploaded: no key, no status, `ok` false."""
    return {"path": path, "s3_key": None, "status": None, "ok": False, "error": error}


def push_one(entry: dict, timeout: float, notes: Optional[list] = None) -> dict:
    """Validate then upload a single manifest entry, appending repairs to `notes`."""
    result = _failed_row(entry.get("path"), None)

    try:
        path, fields, url = validate_grant(entry, notes)
        result["s3_key"] = fields["key"]
        body, boundary = build_multipart(fields, path)
    except (ValueError, OSError) as exc:
        result["error"] = str(exc)
        return result

    # The socket timeout bounds the whole body, so a big file needs more than the
    # per-request floor.
    timeout = max(timeout, len(body) / MIN_BYTES_PER_SECOND)

    status, detail, reached_s3 = post_once(url, body, boundary, timeout)
    if status in RETRYABLE_STATUSES or status == 0:
        status, detail, reached_s3 = post_once(url, body, boundary, timeout)

    result["status"] = status
    if status == SUCCESS_STATUS:
        result["ok"] = True
        return result

    if status == 403 and not reached_s3:
        host = urllib.parse.urlsplit(url).hostname
        result["cause"] = "network_blocked"
        result["blocked_host"] = host
        result["error"] = (
            f"The network this runs in refused the connection to {host} before "
            "it reached S3; the grant itself was not checked. " + detail
        )
    elif status == 403:
        result["error"] = (
            "S3 rejected the signature (403). The policy and signature must be "
            "byte-identical to the upload-url response. " + detail
        )
    else:
        result["error"] = f"expected HTTP {SUCCESS_STATUS}, got {status}. {detail}"
    return result


def uploads_from_files(args: argparse.Namespace) -> tuple[list, list, list]:
    """Build manifest entries for --file paths, taking each grant from the transcript.

    Returns (uploads, unresolved, warnings). `unresolved` holds a result row per
    file whose grant could not be recovered, so one missing grant costs that file
    rather than the whole batch.
    """
    if grants is None:
        raise GrantLookupError(
            "the transcript reader (grants.py) is not available in this "
            "directory — pass --manifest with the presign inline instead"
        )

    transcript = (
        Path(args.transcript).expanduser()
        if args.transcript
        else grants.discover_transcript()
    )
    found = grants.load_grants(transcript)

    uploads: list = []
    unresolved: list = []
    warnings: list = []

    # The grant lookup keys on the basename alone, so two files sharing one would
    # both take the newest grant and overwrite the same S3 key.
    counts: dict = {}
    for path_str in args.file:
        counts[Path(path_str).name] = counts.get(Path(path_str).name, 0) + 1

    for path_str in args.file:
        basename = Path(path_str).name
        if counts[basename] > 1:
            unresolved.append(
                _failed_row(
                    path_str,
                    f"several files are named {basename!r}, so the "
                    "transcript cannot tell their grants apart; use the manifest",
                )
            )
            continue
        try:
            grant, warning = grants.resolve_grant(found, basename)
        except GrantLookupError as exc:
            unresolved.append(
                _failed_row(path_str, f"{exc} — transcript: {transcript}")
            )
            continue
        if warning:
            warnings.append(warning)
        uploads.append({"path": path_str, "presign": grant})

    return uploads, unresolved, warnings


def fail(message: str) -> int:
    """Print a one-object JSON error and return the failing exit code."""
    json.dump({"ok": False, "error": message}, sys.stdout)
    print()
    return 1


def cmd_push(args: argparse.Namespace) -> int:
    unresolved: list = []
    warnings: list = []

    if args.max_parallel < 1:
        return fail("--max-parallel must be at least 1")

    if args.file:
        if args.manifest:
            return fail("pass either --file or --manifest, not both")
        try:
            uploads, unresolved, warnings = uploads_from_files(args)
        except GrantLookupError as exc:
            # The transcript is unreadable, so a manifest is the only way through.
            json.dump(
                {"ok": False, "fallback": "manifest", "error": str(exc)}, sys.stdout
            )
            print()
            return 1
        except ValueError as exc:
            # Mis-paired flags are the caller's to fix; pointing at the manifest
            # here would send them to retype 2 KB of base64 over a typo.
            return fail(str(exc))
    else:
        try:
            if args.manifest:
                raw = Path(args.manifest).expanduser().read_bytes().decode("utf-8")
            else:
                raw = sys.stdin.buffer.read().decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            return fail(f"cannot read the manifest: {exc}")

        try:
            manifest = json.loads(raw)
        except json.JSONDecodeError as exc:
            return fail(f"manifest is not valid JSON: {exc}")

        if not isinstance(manifest, dict):
            return fail("manifest must be a JSON object with an 'uploads' list")
        uploads = manifest.get("uploads") or []
        if not isinstance(uploads, list) or not all(
            isinstance(entry, dict) for entry in uploads
        ):
            return fail("manifest 'uploads' must be a list of objects")

    if not uploads and not unresolved:
        return fail("nothing to upload")

    notes: list = [[] for _ in uploads]
    if args.dry_run:
        results = []
        for entry, entry_notes in zip(uploads, notes):
            try:
                _, fields, _ = validate_grant(entry, entry_notes)
                results.append(
                    {
                        "path": entry.get("path"),
                        "s3_key": fields["key"],
                        "ok": True,
                        "error": None,
                    }
                )
            except (ValueError, OSError) as exc:
                results.append(
                    {
                        "path": entry.get("path"),
                        "s3_key": None,
                        "ok": False,
                        "error": str(exc),
                    }
                )
    elif uploads:
        workers = min(len(uploads), args.max_parallel)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(
                pool.map(lambda e, n: push_one(e, args.timeout, n), uploads, notes)
            )
    else:
        results = []

    # Repairs are recorded during validation, so collect them once both branches
    # have run. A rebuilt policy uploads fine but still means the manifest
    # arrived damaged, which the caller should see.
    for entry, entry_notes in zip(uploads, notes):
        for note in entry_notes:
            warnings.append(f"{entry.get('path')}: {note}")

    uploaded = [r for r in results if r["ok"]]
    failed = [r for r in results if not r["ok"]] + unresolved

    payload = {}
    # A grant we could not recover is the one failure the caller can route around,
    # so name the way out rather than leaving it to infer one.
    if unresolved:
        payload["fallback"] = "manifest"

    payload.update(
        {
            "ok": not failed,
            "dry_run": args.dry_run,
            "uploaded": uploaded,
            "failed": failed,
            "warnings": warnings,
        }
    )

    json.dump(payload, sys.stdout, indent=2)
    print()
    return 0 if not failed else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    push = sub.add_parser("push", help="validate and upload a batch of presigned files")
    push.add_argument(
        "--file",
        action="append",
        default=[],
        help="path to upload; repeatable. The grant is read from the session "
        "transcript, so no presign is needed",
    )
    push.add_argument(
        "--transcript",
        help="transcript to read grants from; defaults to the "
        "$CLAUDE_CODE_SESSION_ID session",
    )
    push.add_argument(
        "--manifest",
        help="fallback path carrying grants inline; reads stdin when omitted",
    )
    push.add_argument(
        "--dry-run",
        action="store_true",
        help="validate the grants and exit without sending any bytes",
    )
    push.add_argument("--timeout", type=int, default=120, help="per-file seconds")
    push.add_argument("--max-parallel", type=int, default=4)
    push.set_defaults(func=cmd_push)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
