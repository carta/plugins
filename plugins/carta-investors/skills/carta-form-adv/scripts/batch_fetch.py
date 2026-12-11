# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""The two ends of the one-call fetch: the ten queries as one batch payload, and the batch reply split back apart.

`queries_payload` reads the SQL out of references/queries.md (the only copy), puts the reporting date in and drops
the comments and the extra white space, so the payload the model sends on unchanged is about a third smaller.
`find_results` finds the positional array of per-query results in whatever the Carta MCP client saved: the plain JSON
array, a base64 resource blob that holds it, or a string wrapper around either. It returns None rather than guess
when it cannot find exactly the number of results asked for."""
import base64
import binascii
import json
import re
from typing import Any, Dict, List, Optional, Sequence

_HEADING = re.compile(r"^### Query (\d+)\b", re.M)
_SQL_FENCE = re.compile(r"```sql\n(.*?)```", re.S)
_MAX_DEPTH = 12


def sql_by_query(markdown: str) -> Dict[int, str]:
    """The SQL fence under each `### Query N` heading of queries.md."""
    heads = list(_HEADING.finditer(markdown))
    found = {}  # type: Dict[int, str]
    for k, head in enumerate(heads):
        end = heads[k + 1].start() if k + 1 < len(heads) else len(markdown)
        fence = _SQL_FENCE.search(markdown, head.end(), end)
        if fence:
            found[int(head.group(1))] = fence.group(1)
    return found


def compact_sql(sql: str) -> str:
    """The statement without `--` comments and with every run of white space as one space. Text inside quotes is
    kept exactly as written."""
    out = []  # type: List[str]
    space = False
    i, n = 0, len(sql)
    while i < n:
        c = sql[i]
        if c in "'\"":
            j = i + 1
            while j < n:
                if sql[j] == c:
                    if j + 1 < n and sql[j + 1] == c:
                        j += 2
                        continue
                    break
                j += 1
            if space and out:
                out.append(" ")
            space = False
            out.append(sql[i:j + 1])
            i = j + 1
        elif sql.startswith("--", i):
            while i < n and sql[i] != "\n":
                i += 1
            space = True
        elif c.isspace():
            space = True
            i += 1
        else:
            if space and out:
                out.append(" ")
            space = False
            out.append(c)
            i += 1
    return "".join(out)


def queries_payload(markdown: str, reporting_date: str, numbers: Sequence[int]) -> Dict[str, Any]:
    """`{"queries": [...], "numbers": [...]}`: the compacted SQL of each numbered query with the date in."""
    sql = sql_by_query(markdown)
    missing = [n for n in numbers if n not in sql]
    if missing:
        raise ValueError("queries.md has no SQL for Query %s" % ", ".join(str(n) for n in missing))
    queries = [compact_sql(sql[n].replace("{reporting_date}", reporting_date)) for n in numbers]
    return {"queries": queries, "numbers": list(numbers)}


def _is_result(item: Any) -> bool:
    return isinstance(item, dict) and any(k in item for k in ("index", "error", "total_rows", "result"))


def _ordered(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """In the order of each result's own `index` when every one has a distinct whole-number index, else as listed."""
    indexes = [x.get("index") for x in items]
    if all(isinstance(i, int) and not isinstance(i, bool) for i in indexes) and len(set(indexes)) == len(items):
        return sorted(items, key=lambda x: x["index"])
    return list(items)


def _json_text(text: str) -> Any:
    st = text.strip()
    if st[:1] not in ("[", "{"):
        return None
    try:
        return json.loads(st)
    except ValueError:
        return None


def _blob_json(blob: Any) -> Any:
    try:
        return _json_text(base64.b64decode(blob, validate=False).decode("utf-8", "replace"))
    except (binascii.Error, ValueError, TypeError):
        return None


def _search(node: Any, n: int, depth: int) -> Optional[List[Dict[str, Any]]]:
    if depth > _MAX_DEPTH:
        return None
    if isinstance(node, list):
        if len(node) == n and all(_is_result(x) for x in node):
            return _ordered(node)
        children = node
    elif isinstance(node, dict):
        children = []
        for key, value in node.items():
            if key == "blob" and isinstance(value, str):
                children.append(_blob_json(value))
            elif isinstance(value, str):
                children.append(_json_text(value))
            elif isinstance(value, (dict, list)):
                children.append(value)
    else:
        return None
    for child in children:
        hit = _search(child, n, depth + 1)
        if hit is not None:
            return hit
    return None


def find_results(text: str, n: int) -> Optional[List[Dict[str, Any]]]:
    """The `n` per-query results of a batch reply in query order, or None when the reply does not hold exactly `n`."""
    if n <= 0:
        return None
    return _search(_json_text(text.lstrip("\ufeff")), n, 0)
