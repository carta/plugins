# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Render the LPA governance page for one fund from the Query G rows the skill read.

long-comment-ok: positional-argument contract for a CLI entry point
Usage:
    uv run render-artifact.py <output> <artifact_id> <org_pk> <base_url> <data_file>

<data_file> is {"fund_name": ..., "firm_name": ..., "read_from": "<EXTRACTION_ID>",
"lpac_members": [<LP name>, ...] | null, "lpac_member_contacts": [{"name": ..., "email": ... | null}, ...] | null,
"rows": [<Query G row>, ...]}; lpac_members and lpac_member_contacts are optional. The names travel in the file, not on the shell line, because
Carta data can hold `$`, backticks and quotes. The page makes no calls; everything it shows
is embedded here.
"""

import html
import json
import re
import sys
from pathlib import Path

_LIB = next(p for p in Path(__file__).resolve().parents if (p / "lib" / "live_artifact_render").is_dir()) / "lib"
sys.path.insert(0, str(_LIB))

from live_artifact_render import (  # noqa: E402
    ARTIFACT_ID_RE,
    BASE_URL_RE,
    CARTA_ID_RE,
    UUID_RE,
    check_path_under_cwd,
    fill_placeholders,
    js_safe_json,
)

TEMPLATE = Path(__file__).resolve().parent.parent / "references" / "artifact.html"
PLACEHOLDERS = ("{{TITLE}}", "{{STATE_JSON}}")
DOCUMENT_TYPES = ("limited_partnership_agreement", "operating_agreement")
COUNT_RE = re.compile(r"^[0-9]{1,9}$")


def _fail(message: str):
    print(f"error: {message}", file=sys.stderr)
    return None


def _extraction_id(value):
    """An extraction id as text: the warehouse may return it as a number."""
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    return value


def _object_column(i: int, row: dict, key: str, required: bool):
    """A VARIANT column as a dict. The warehouse may return it as JSON text."""
    value = row.get(key)
    if value is None and not required:
        return {}
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except json.JSONDecodeError:
            return _fail(f"row #{i} {key} is not valid JSON")
    if not isinstance(value, dict):
        return _fail(f"row #{i} {key} must be an object, got {type(value).__name__}")
    return value


def _load_row(i: int, row):
    """Check one Query G row and return it with its object columns parsed, or None."""
    if not isinstance(row, dict):
        return _fail(f"row #{i} must be an object")
    document_id = row.get("DOCUMENT_ID")
    if not isinstance(document_id, str) or not UUID_RE.match(document_id):
        return _fail(f"row #{i} DOCUMENT_ID must be a UUID, got {document_id!r}")
    extraction_id = _extraction_id(row.get("EXTRACTION_ID"))
    if not isinstance(extraction_id, str) or not extraction_id.strip():
        return _fail(f"row #{i} EXTRACTION_ID must be a non-empty string")
    if row.get("DOCUMENT_TYPE") not in DOCUMENT_TYPES:
        return _fail(f"row #{i} DOCUMENT_TYPE must be one of {DOCUMENT_TYPES}")
    created_at = row.get("CREATED_AT")
    if created_at is not None and not isinstance(created_at, str):
        return _fail(f"row #{i} CREATED_AT must be text")
    copies = row.get("COPIES")
    if isinstance(copies, bool) or not COUNT_RE.match(str(copies)) or int(copies) < 1:
        return _fail(f"row #{i} COPIES must be a positive count, got {copies!r}")
    terms = _object_column(i, row, "TERMS", required=True)
    pages = _object_column(i, row, "PAGES", required=False)
    quotes = _object_column(i, row, "QUOTES", required=False)
    if terms is None or pages is None or quotes is None:
        return None
    return {
        "DOCUMENT_ID": document_id,
        "EXTRACTION_ID": extraction_id,
        "DOCUMENT_TYPE": row["DOCUMENT_TYPE"],
        "CREATED_AT": created_at,
        "COPIES": int(copies),
        "TERMS": terms,
        "PAGES": pages,
        "QUOTES": quotes,
    }


def _lpac_members(data: dict):
    """The LPs tagged "LPAC member" as a list of names, or None when Carta gave no usable list.

    Members are optional on the page: a missing or malformed value is a warning, never a failed
    render, so the page still shows every LPA term and says the members can't be identified.
    """
    members = data.get("lpac_members")
    if members is None:
        return None
    if isinstance(members, list) and all(isinstance(name, str) and name.strip() for name in members):
        return [name.strip() for name in members]
    print("warning: data_file lpac_members is not a list of names; the page shows the members as unavailable",
          file=sys.stderr)
    return None


def _lpac_member_contacts(data: dict):
    """Each tagged LP's primary contact email as [{name, email}], or None when Carta gave no usable list.

    Emails only add to the member names, so a malformed list drops the emails and keeps the names.
    """
    contacts = data.get("lpac_member_contacts")
    if contacts is None:
        return None
    if isinstance(contacts, list) and all(
        isinstance(c, dict) and isinstance(c.get("name"), str) and c["name"].strip()
        and "email" in c and (c["email"] is None or isinstance(c["email"], str))
        for c in contacts
    ):
        return [{"name": c["name"].strip(), "email": (c["email"] or "").strip() or None} for c in contacts]
    print("warning: data_file lpac_member_contacts is not a list of {name, email}; the page shows no emails",
          file=sys.stderr)
    return None


def load_data(path: Path):
    """Read the data file (shape in the module docstring), or return None on error."""
    if not path.is_file():
        return _fail(f"data_file not found or not a regular file: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return _fail(f"data_file is not valid JSON: {e}")
    if not isinstance(data, dict):
        return _fail("data_file must hold an object with fund_name, firm_name, read_from and rows")
    names = {}
    for key in ("fund_name", "firm_name"):
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            return _fail(f"data_file {key} must be a non-empty string, got {value!r}")
        names[key] = value.strip()
    rows = data.get("rows")
    if not isinstance(rows, list) or not rows:
        return _fail("data_file rows must be a non-empty array of Query G rows")
    loaded = []
    for i, row in enumerate(rows):
        row = _load_row(i, row)
        if row is None:
            return None
        loaded.append(row)
    read_from = _extraction_id(data.get("read_from"))
    if read_from not in {r["EXTRACTION_ID"] for r in loaded}:
        return _fail(f"read_from must be the EXTRACTION_ID of one of the rows, got {read_from!r}")
    return {**names, "read_from": read_from, "lpac_members": _lpac_members(data),
            "lpac_member_contacts": _lpac_member_contacts(data), "rows": loaded}


def validate_args(artifact_id, org_pk, base_url) -> bool:
    checks = (
        (ARTIFACT_ID_RE.match(artifact_id), f"artifact_id is not a valid kebab-case slug: {artifact_id!r}"),
        (CARTA_ID_RE.match(org_pk), f"org_pk must be the numeric organization pk (digits only); got: {org_pk!r}"),
        (BASE_URL_RE.match(base_url),
         f"base_url must be a plain https origin with no path (e.g. https://app.carta.com); got: {base_url!r}"),
    )
    for ok, message in checks:
        if not ok:
            _fail(message)
            return False
    return True


def main() -> int:
    if len(sys.argv) != 6:
        print("usage: render-artifact.py <output> <artifact_id> <org_pk> <base_url> <data_file>", file=sys.stderr)
        return 2

    output, artifact_id, org_pk, base_url, data_file = sys.argv[1:6]
    if not validate_args(artifact_id, org_pk, base_url):
        return 1

    out_path = check_path_under_cwd(Path(output), "output path")
    if out_path is None:
        return 1
    data_path = check_path_under_cwd(Path(data_file), "data_file")
    if data_path is None:
        return 1
    data = load_data(data_path)
    if data is None:
        return 1

    if not TEMPLATE.is_file():
        print(f"error: template artifact.html not found at {TEMPLATE}", file=sys.stderr)
        return 1
    content = TEMPLATE.read_text(encoding="utf-8")
    missing = [p for p in PLACEHOLDERS if p not in content]
    if missing:
        print(f"error: template missing required placeholders: {missing}", file=sys.stderr)
        return 1

    state = {
        "fund_name": data["fund_name"],
        "firm_name": data["firm_name"],
        "org_pk": org_pk,
        "base_url": base_url,
        "read_from": data["read_from"],
        "lpac_members": data["lpac_members"],
        "lpac_member_contacts": data["lpac_member_contacts"],
        "rows": data["rows"],
    }
    content = fill_placeholders(content, {
        "{{STATE_JSON}}": js_safe_json(state),
        "{{TITLE}}": html.escape(f"{data['fund_name']} ({data['firm_name']}) — LPA governance terms"),
    })

    out_path.write_text(content, encoding="utf-8")
    print(out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
