"""Read a presigned upload grant out of the Claude Code session transcript.

The grant `financials__create__upload-url` returns is ~3.5 KB of base64 across the
`policy` and `x-amz-security-token` fields. Routing it through the manifest means
the model reproduces every character of it, which costs far more than the upload
itself and is the one way the blob can be corrupted at all.

It does not need to travel that way. Claude Code already records each tool result
in the session transcript, so the grant is on local disk the moment the MCP call
returns. This module finds it there and hands it to the same validator the
manifest path uses, leaving the model to name a file instead of a credential.

The transcript belongs to Claude Code, not to us, and its layout can change
without notice. Every failure here raises `GrantLookupError`, which the caller
reports as a `fallback: "manifest"` signal — a format change should cost a slower
run, not a broken skill.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# The MCP tool whose result carries a grant. Recorded inside the `call_tool`
# wrapper's arguments rather than as the tool_use name itself.
UPLOAD_URL_TOOL = "financials__create__upload-url"

# Claude Code writes <session-id>.jsonl under a per-working-directory slug.
def transcript_root() -> Path:
    """`$CLAUDE_CONFIG_DIR/projects` when that moves Claude's config, else `~/.claude/projects`."""
    config = os.environ.get("CLAUDE_CONFIG_DIR")
    base = Path(config).expanduser() if config else Path.home() / ".claude"
    return base / "projects"


SESSION_ID_VAR = "CLAUDE_CODE_SESSION_ID"


class GrantLookupError(Exception):
    """No usable grant could be read; the caller should fall back to a manifest."""


def discover_transcript(session_id: Optional[str] = None) -> Path:
    """Locate the transcript for the running session.

    Globs for the session file rather than deriving the directory name: the
    cwd-to-slug rule is Claude Code's, and reimplementing it would be a second
    thing to keep in step with an internal format.
    """
    session_id = session_id or os.environ.get(SESSION_ID_VAR)
    if not session_id:
        raise GrantLookupError(
            f"${SESSION_ID_VAR} is not set, so the session transcript cannot be "
            f"located — pass --transcript, or supply the grant in a manifest"
        )

    root = transcript_root()
    matches = [p for p in root.glob(f"*/{session_id}.jsonl") if p.is_file()]
    if not matches:
        raise GrantLookupError(
            f"no transcript named {session_id}.jsonl under {root}"
        )
    # One session id should map to one file; newest wins if a slug ever collides.
    return max(matches, key=lambda p: p.stat().st_mtime)


def _requested_filename(part: dict) -> Optional[str]:
    """Return the filename an upload-url tool_use asked for, if that's what it is."""
    if part.get("type") != "tool_use":
        return None
    payload = part.get("input")
    if not isinstance(payload, dict) or payload.get("name") != UPLOAD_URL_TOOL:
        return None
    arguments = payload.get("arguments")
    if isinstance(arguments, str):
        try:
            arguments = json.loads(arguments)
        except ValueError:
            return None
    if not isinstance(arguments, dict):
        return None
    filename = arguments.get("filename")
    return filename if isinstance(filename, str) else None


def _result_text(content) -> str:
    """Flatten a tool_result's content to the text the server returned.

    Claude Code stores an MCP result as a plain string; other clients and older
    versions use a list of content parts. Both shapes appear in the wild.
    """
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            part.get("text", "")
            for part in content
            if isinstance(part, dict) and isinstance(part.get("text"), str)
        )
    return ""


def _unwrap_grant(text: str) -> Optional[dict]:
    """Pull the grant out of an MCP result envelope.

    The result arrives double-encoded — `{"result": "<json string>"}` — so the
    payload needs a second decode before it looks like the upload-url response.
    """
    try:
        outer = json.loads(text)
    except ValueError:
        return None

    payload = outer
    if isinstance(outer, dict) and "result" in outer:
        payload = outer["result"]
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except ValueError:
                return None

    if not isinstance(payload, dict):
        return None
    # A grant is only useful with both halves; anything else is a different tool's
    # result that happened to be logged nearby.
    if not isinstance(payload.get("fields"), dict) or not payload.get("url"):
        return None
    return payload


def _collect_line(
    line: str, pending: Dict[str, str], grants: Dict[str, List[dict]]
) -> None:
    """Fold one transcript line into `pending` and `grants`."""
    line = line.strip()
    if not line:
        return
    try:
        entry = json.loads(line)
    except ValueError:
        # A partially flushed final line is normal while a session is live.
        return

    if not isinstance(entry, dict):
        return
    message = entry.get("message")
    if not isinstance(message, dict):
        return
    content = message.get("content")
    if not isinstance(content, list):
        return

    for part in content:
        if not isinstance(part, dict):
            continue

        filename = _requested_filename(part)
        if filename and isinstance(part.get("id"), str) and part["id"]:
            pending[part["id"]] = filename
            continue

        if part.get("type") != "tool_result":
            continue
        use_id = part.get("tool_use_id")
        filename = pending.get(use_id) if isinstance(use_id, str) else None
        if not filename:
            continue
        grant = _unwrap_grant(_result_text(part.get("content")))
        if grant:
            grants.setdefault(filename, []).append(grant)


def load_grants(transcript: Path) -> Dict[str, List[dict]]:
    """Map each requested filename to every grant issued for it, oldest first."""
    pending: Dict[str, str] = {}  # tool_use_id -> requested filename
    grants: Dict[str, List[dict]] = {}

    # Line by line: a long session's transcript can be large.
    try:
        with transcript.open(encoding="utf-8", errors="replace") as handle:
            for line in handle:
                _collect_line(line, pending, grants)
    except OSError as exc:
        raise GrantLookupError(f"cannot read transcript {transcript}: {exc}") from exc

    return grants


def resolve_grant(
    grants: Dict[str, List[dict]], filename: str
) -> Tuple[dict, Optional[str]]:
    """Pick the grant to use for one filename, newest last.

    Newest-wins makes a retry after an expired presign automatically correct: the
    fresh grant is the one at the end. Where earlier grants authorized a different
    key, say so — that is the shape of a stale presign being superseded, and it is
    worth showing rather than silently discarding.
    """
    issued = grants.get(filename)
    if not issued:
        if grants:
            raise GrantLookupError(
                f"no upload-url grant found for {filename!r} in this session "
                f"(grants present for: {', '.join(sorted(grants))})"
            )
        # Zero grants for any file is a different fault from one missing grant: the
        # upload-url calls failed, or they are not in the transcript we read.
        raise GrantLookupError(
            f"no upload-url grant found for {filename!r}, and this transcript holds "
            f"none for any file — either the upload-url calls did not succeed, or they "
            f"are not recorded here"
        )

    chosen = issued[-1]
    warning = None
    chosen_key = chosen.get("key") or chosen.get("fields", {}).get("key")
    keys = {g.get("key") or g.get("fields", {}).get("key") for g in issued}
    if len(keys) > 1:
        warning = (
            f"{filename}: {len(issued)} grants were issued in this session; using "
            f"the most recent key {chosen_key!r}"
        )
    return chosen, warning
