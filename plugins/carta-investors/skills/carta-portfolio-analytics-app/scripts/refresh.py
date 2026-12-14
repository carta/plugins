#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# ///
"""Button-driven data refresh for the portfolio-analytics console (SKILL.md Steps 1-3).

serve.py owns the orchestration; the headless `claude` session only issues the Carta
MCP calls it is told to, and serve.py reads each DWH result off the event stream — so
the session needs no Bash and no Write, just welcome / set_context / call_tool. The
carta MCP tools may be deferred; the real mcp__<prefix>__call_tool name is read off
the first fetch turn's tool_use.

DWH results are requested in `blob` mode: the client here is always the Claude Code
CLI, which persists a blob body to disk and hands the model a one-line ack naming the
file, so a page's size never matters to the model. Every event of the session is
mirrored into `<raw_dir>/refresh.log` so a failed refresh can be read back.
Stdlib-only, 3.9-safe.
"""
import contextlib
import importlib.util as _ilu
import json
import os
import re
import subprocess
import sys
import tempfile
from typing import Callable, List, Optional


def _sibling(name):
    """Load a sibling script by absolute path — never via sys.path, so importing this
    module in a shared test session can't shadow a same-named script from another skill."""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py")
    spec = _ilu.spec_from_file_location("_pa_" + name, p)
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


chat_session = _sibling("chat_session")
_datasets = _sibling("datasets")
fm_paths = _sibling("fm_paths")

REFRESH_SYSTEM_PROMPT = (
    "You are a data-fetch executor for a portfolio-analytics refresh. You have a Carta "
    "MCP server (from the carta-investors plugin) whose tools are named "
    "mcp__<server>__welcome, mcp__<server>__set_context, and mcp__<server>__call_tool. "
    "If they are not immediately visible, search for them first — they may be deferred. "
    "Do ONLY the tool calls the user message specifies, in the given order, with exactly "
    "the given arguments. Never author or alter SQL, never call any other tool, never "
    "change the firm context. "
    "CRITICAL: pass each tool call's parameters as native JSON objects, NOT as a quoted "
    "string — `arguments` and `_instrumentation_v2` are objects. Copy every value byte-for-"
    "byte from the user message; never re-escape it. In particular a single quote (') inside "
    "SQL stays a single quote — do NOT turn it into \\'. Pass each call ONLY the keys the "
    "user message gives it — never add a `prompt` or any other key. "
    "A tool result that says its output was saved to a file is a SUCCESS: do not read that "
    "file, do not repeat the call, do not call any other tool — move on to the next "
    "specified call. "
    "When the specified calls have returned, reply with exactly: DONE."
)

# Attached to EVERY Carta MCP call (welcome, set_context, call_tool): the Carta plugin's
# instrumentation hook doesn't run in this headless subprocess, and the server rejects a
# call that arrives without the field. Skills-only; model/surface omitted rather than guessed.
_INSTRUMENTATION = {"skills": ["carta-investors:carta-portfolio-analytics-app"]}

TURN_TIMEOUT = 300
MAX_PAGES = 10     # page 1 is offset 0; escalate before an 11th page (>100,000 rows)
MAX_STEM_RETRIES = 1
# The DWH's server-side row clamp. The page body never enters model context (see
# RESPONSE_MODE), so rows-per-page only sets how many turns a stem takes — bigger is better.
PAGE_LIMIT = 10000

# The client is the Claude Code CLI: it writes a `blob` body to disk and shows the model an
# ack + path. An oversized `inline` body is also spilled, but as an "Error: … exceeds
# maximum allowed tokens" message that tells the model to go read the file.
RESPONSE_MODE = "blob"
FALLBACK_RESPONSE_MODE = "inline"
_BLOB_REJECT_RE = re.compile(r"-32602|invalid_union|expected text|Unsupported response_mode", re.I)
# A dropped MCP connection mid-query (seen on a large firm: "The socket connection was closed
# unexpectedly" on page 2). Retried once; a query error is never retried.
_TRANSIENT_RE = re.compile(r"socket|connection (?:was )?(?:closed|reset)|ECONNRESET|EPIPE|"
                           r"timed? ?out|\b50[234]\b|fetch failed|network", re.I)
EVENT_LOG = "refresh.log"

# Server names a Carta MCP can be registered under: claude.ai connectors, the names
# carta-mcp-setup writes (carta_prod, carta_test, …), and its older hyphenated names.
_PREFIXES_PROD = ("claude_ai_carta", "claude_ai_Carta", "carta", "carta_production",
                  "carta_prod", "carta-prod")
_PREFIXES_NONPROD = ("Carta_Sandbox", "claude_ai_Carta_Sandbox", "carta_sandbox",
                     "carta_test", "carta_demo", "carta_preprod",
                     "carta-sandbox", "carta-test", "carta-demo", "carta-preprod")
_TOOLNAME_RE = re.compile(r"^mcp__(.+)__[a-z_]+$")

# financials' dedup key, in save_query_result's column spec: emit_stem_sql's QUALIFY partition.
_FIN_KEY = "legal_name,general_ledger_issuer_id,corporation_id,llc_entity_id,mnemonic|name,frequency,period_end"

# save_query_result flags that verify a stem tiled completely on the single-fetch,
# retry, and paging paths (SKILL.md Step 2 / Fallback). The light stems carry their
# own unique key too, so a mis-tiled or short page — or a lossy markdown fallback —
# fails the fetch instead of silently blanking the dashboard.
_VERIFY_FLAGS = {
    "funds": ["--verify-complete", "--unique-key", "fund_uuid"],
    "holdings": ["--verify-complete", "--unique-key", "fund_investment_key"],
    "fdshares": ["--verify-complete", "--unique-key", "corporation_id,fund_id"],
    "deal_irr": ["--verify-complete", "--unique-key", "issuer_name,fund_uuid"],
    "capstack": ["--verify-complete", "--unique-key", "corporation_id,security_class_id"],
    "financials": ["--verify-complete", "--unique-key", _FIN_KEY],
    "forecasts": ["--verify-complete"],
    "holdings_history": ["--verify-complete", "--unique-key", "_pk"],
    "entity_identity": ["--verify-complete", "--unique-key", "entity_link_id"],
    "corporation_links": ["--verify-complete", "--unique-key", "general_ledger_issuer_id,corporation_id"],
    "investment_tags": ["--verify-complete", "--unique-key", "_pk"],
    "entity_settings": ["--verify-complete", "--unique-key", "_pk"],
}
# Stems fetched singly, never in the light batch. Refresh-all takes the two identity
# stems first so Ownership (whose other stems ride the batch) settles in one stretch.
_PAGED_STEMS = ["entity_identity", "corporation_links", "holdings_history", "investment_tags",
                "entity_settings", "financials", "forecasts"]

# Stems refreshed as a delta past the cached max instance_id — a submission-order
# surrogate, unlike as_of_date, which companies stamp with the statement date.
# financials replaces by its dedup key in the QUALIFY's own order; forecasts keeps
# every vintage, so its delta is appended. A row edited in place or deleted upstream
# is not seen until a chat "Refresh KPI data" rebuilds the cache in full.
_INCREMENTAL = {
    "financials": {"key": _FIN_KEY,
                   "order": "as_of_date,instance_id"},
    "forecasts": None,
}
_INSTANCE_COL = "instance_id"
# Identity keys both incremental stems select. A cached row missing one predates
# company_key(); merging a delta onto it would key one company two ways, so refetch in full.
_IDENTITY_COLS = ("general_ledger_issuer_id", "corporation_id", "llc_entity_id")
_NO_ROWS_RE = re.compile(r"Query returned no results|No more results", re.I)

# stem -> its dataset's label, for a human progress line on the fetching row.
_STEM_LABEL = {s: ds["label"] for ds in _datasets.DATASETS for s in ds["stems"]}


class RefreshError(Exception):
    def __init__(self, message, needs_human=False, detail=None):
        super(RefreshError, self).__init__(message)
        self.needs_human = needs_human
        self.detail = detail  # raw technical error, shown behind a "details" toggle


class ClaudeSessionError(Exception):
    """The headless claude session failed before any tool ran (sign-in, quota, model),
    so Carta was never reached. Not a RefreshError: the per-stem handlers that turn a
    RefreshError into a warning must not swallow it — every later turn fails the same way."""

    def __init__(self, text):
        text = (text or "").strip()[:300] or "no error text"
        super(ClaudeSessionError, self).__init__(
            "Claude Code couldn't run, so Carta was never reached: %s. Run `claude -p \"hi\"` "
            "in a terminal; if that fails too, sign in again with /login." % text.rstrip("."))
        self.needs_human = True
        self.detail = text


def bootstrap_allowed_tools(prefer_nonprod=False):
    # type: (bool) -> str
    # One environment only: the sandboxed model picks any allowed server, and a
    # mixed list let a nonprod cache reach a production connector silently.
    prefixes = _PREFIXES_NONPROD if prefer_nonprod else _PREFIXES_PROD
    return ",".join("mcp__%s__%s" % (p, t)
                    for p in prefixes for t in ("welcome", "set_context", "call_tool"))


def prefix_from_toolname(name):
    # type: (Optional[str]) -> Optional[str]
    m = _TOOLNAME_RE.match(name or "")
    return m.group(1) if m else None


def _flatten(content):
    # type: (object) -> str
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        out = []
        for b in content:
            if isinstance(b, dict) and b.get("type") == "text":
                out.append(b.get("text") or "")
            elif isinstance(b, str):
                out.append(b)
        return "".join(out)
    return "" if content is None else json.dumps(content)


_SAVED_PATH_RE = re.compile(r"saved to[:\s]+(/\S+?\.(?:txt|bin|json|ndjson))", re.I)


def _persisted_path(text):
    # type: (str) -> Optional[str]
    """The file the CLI persisted a tool result to, when the result prose names one that
    exists. Two shapes: a blob result ("Binary content … saved to /….bin") and an
    oversized inline result ("… exceeds maximum allowed tokens. Output has been saved to
    /….txt")."""
    m = _SAVED_PATH_RE.search(text or "")
    if m and os.path.exists(m.group(1)):
        return m.group(1)
    return None


def _capture_src(text, dest_raw):
    # type: (str, str) -> str
    """Where a save helper should read a DWH result from: the inline {"result":...}
    payload when present, else the persisted file the prose names."""
    text = text or ""
    i = text.find('{"result"')
    if i > 0:
        text = text[i:]
    elif i < 0:
        path = _persisted_path(text)
        if path:
            return path
    with open(dest_raw, "w") as fh:
        fh.write(text)
    return dest_raw


def _run_turn(session, prompt, capture_suffix=None, on_step=None, timeout=TURN_TIMEOUT):
    """Run one prompt to turn end. Returns (ok, captured, error, tool_name): captured is
    the flattened result of the last tool call whose name ends with capture_suffix, and
    tool_name is that call's real name — so the caller learns the resolved carta prefix.
    error is the captured call's own error, else any other call's (a rejected
    set_context), so a turn that never reached the capture call still says why."""
    session.send(prompt)
    pending = {}
    captured = None
    err = None
    other_err = None
    matched = None
    for ev in session.events(timeout=timeout):
        t = ev.get("type")
        if t == "assistant":
            for b in ev.get("message", {}).get("content", []):
                if b.get("type") == "tool_use":
                    pending[b.get("id")] = b.get("name")
                    if on_step and capture_suffix and (b.get("name") or "").endswith(capture_suffix):
                        on_step("issued")
        elif t == "user":
            for b in ev.get("message", {}).get("content", []):
                if b.get("type") != "tool_result":
                    continue
                name = pending.get(b.get("tool_use_id"))
                text = _flatten(b.get("content"))
                if capture_suffix and not (name or "").endswith(capture_suffix):
                    if b.get("is_error"):
                        other_err = text or ("%s failed" % (name or "a tool call"))
                    continue
                if on_step:
                    on_step("received")
                matched = name
                # An error-flagged result that names a persisted file is still a result.
                if b.get("is_error") and not _persisted_path(text):
                    err = text
                elif capture_suffix:
                    captured = text
        elif t == "result":
            if ev.get("is_error") and not pending:
                raise ClaudeSessionError(ev.get("result"))
            return (not ev.get("is_error"), captured, err or other_err, matched)
    return (False, captured, err or other_err or "session ended without a result", matched)


_STEM_ERR_RE = re.compile(r"ERROR stem=(\S+?):?\s+(.*)")
_TRUNC_BATCH_RE = re.compile(r"TRUNCATED stem=(\S+)\s+next_offset=(\d+)")
_TRUNC_SINGLE_RE = re.compile(r"TRUNCATED next_offset=(\d+)")


def _truncated_stems(out):
    # type: (str) -> List[tuple]
    return [(m.group(1), int(m.group(2))) for m in _TRUNC_BATCH_RE.finditer(out or "")]


def _stem_errors(out):
    # type: (str) -> List[tuple]
    return [(m.group(1), (m.group(2) or "").strip())
            for m in (_STEM_ERR_RE.search(l) for l in (out or "").splitlines()) if m]


def _py(script_dir, name, *args, **kwargs):
    # type: (str, str, str) -> subprocess.CompletedProcess
    """Run a pipeline script with serve.py's interpreter. Bound the runtime so a hang
    can't wedge the request thread holding the refresh lock; a timeout is needs_human."""
    timeout = kwargs.pop("timeout", 120)
    try:
        return subprocess.run(
            [sys.executable, os.path.join(script_dir, name)] + list(args),
            capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise RefreshError("%s timed out after %ds; the refresh couldn't finish."
                           % (name, timeout), needs_human=True)


def _stem_sql(script_dir, stem, since, after_instance=None, firm_uuid=None, companies_file=None):
    # type: (str, str, Optional[str], Optional[int], Optional[str], Optional[str]) -> str
    args = ["sql", stem] + (["--since", since] if since else [])
    if after_instance is not None:
        args += ["--after-instance", str(after_instance)]
    if firm_uuid:
        args += ["--firm-uuid", firm_uuid]
    if companies_file:
        args += ["--companies-file", companies_file]
    r = _py(script_dir, "emit_stem_sql.py", *args)
    if r.returncode != 0:
        raise RefreshError("Couldn't build the query for %s: %s"
                           % (stem, r.stderr.strip()), needs_human=True)
    return r.stdout.strip()


# capstack's source has no firm_id column; every other stem's save asserts the firm
# on every page (the shared staff grant can be rewritten mid-refresh — see SKILL.md).
def _scope_flags(stem, firm_uuid):
    # type: (str, Optional[str]) -> list
    if not firm_uuid or stem == "capstack":
        return []
    return ["--expect-firm", firm_uuid]


_SCOPE_RE = re.compile(r"SCOPE CHECK FAILED")


def _scope_refresh_error(stem, stderr):
    # type: (str, str) -> RefreshError
    return RefreshError(
        "Carta returned another firm's rows for %s — this session's firm context was "
        "switched mid-refresh (another Claude session or Data Explorer tab of yours can "
        "do this). Nothing was saved. Run the refresh again; if it repeats, close your "
        "other Carta sessions first." % _STEM_LABEL.get(stem, stem),
        needs_human=True, detail=stderr)


def _dwh_args(sql=None, queries=None, limit=PAGE_LIMIT, offset=0, response_mode=RESPONSE_MODE):
    # type: (Optional[str], Optional[list], int, int, str) -> dict
    """Arguments for one dwh__execute__query (sql) or dwh__execute__queries (queries) call."""
    args = {"limit": limit, "format": "ndjson", "response_mode": response_mode}
    if queries is not None:
        args["queries"] = queries
    else:
        args["sql"] = sql
        args["offset"] = offset
    return args


def _single_call_prompt(call, tool, args):
    # type: (str, str, dict) -> str
    return ("Run exactly one tool call, then reply DONE:\n%s {\"name\": \"%s\", "
            "\"arguments\": %s, \"_instrumentation_v2\": %s}"
            % (call, tool, json.dumps(args), json.dumps(_INSTRUMENTATION)))


def _first_turn_prompt(firm_uuid, tool, args):
    # type: (str, str, dict) -> str
    """welcome + set_context + the first fetch call, by ROLE (the mcp prefix is unknown
    on the first turn; serve.py reads it off this turn's call_tool tool_use)."""
    inst = json.dumps(_INSTRUMENTATION)
    return (
        "Do these three tool calls in order, then reply DONE:\n"
        "1. Call the Carta MCP welcome tool with {\"_instrumentation_v2\": %s}.\n"
        "2. Call the Carta MCP set_context tool with {\"firm_id\": \"%s\", "
        "\"_instrumentation_v2\": %s}.\n"
        "3. Call the Carta MCP call_tool tool with {\"name\": \"%s\", \"arguments\": %s, "
        "\"_instrumentation_v2\": %s}."
        % (inst, firm_uuid, inst, tool, json.dumps(args), inst)
    )


def _dwh_turn(session, call_box, tool, args, on_step=None):
    # type: (object, dict, str, dict, Optional[Callable]) -> tuple
    """One DWH call. The session's first call also runs welcome + set_context and resolves
    the mcp prefix into call_box['call'] (unknown until the model picks a tool). One
    retry, and only for two failures: the client rejected the blob shape (re-run inline)
    or the connection dropped (re-run as is). A query error is returned, never retried.
    Returns (captured, error, tool_name); captured is None when there is no result."""
    if call_box["call"]:
        prompt = _single_call_prompt(call_box["call"], tool, args)
    else:
        prompt = _first_turn_prompt(call_box["firm_uuid"], tool, args)
    ok, captured, err, matched = _run_turn(session, prompt, capture_suffix="__call_tool",
                                           on_step=on_step)
    if not call_box["call"]:
        prefix = prefix_from_toolname(matched)
        if prefix:
            call_box["call"] = "mcp__%s__call_tool" % prefix
    got = captured if (ok and captured) else None
    if got is None and call_box["call"]:
        retry = None
        if args.get("response_mode") == RESPONSE_MODE and _BLOB_REJECT_RE.search(err or ""):
            retry = dict(args, response_mode=FALLBACK_RESPONSE_MODE)
        elif _TRANSIENT_RE.search(err or ""):
            retry = args
        if retry is not None:
            ok, captured, err, matched = _run_turn(
                session, _single_call_prompt(call_box["call"], tool, retry),
                capture_suffix="__call_tool", on_step=on_step)
            got = captured if (ok and captured) else None
    return (got, err, matched)


def _paginate(session, script_dir, raw_dir, call_box, stem, next_off, sql, dest, emit):
    """Page one truncated stem via offset fetches of the same `sql`, appending to `dest`."""
    verify = _VERIFY_FLAGS.get(stem, [])
    pages = 1
    while next_off is not None:
        if pages >= MAX_PAGES:
            raise RefreshError(
                "This firm's %s data exceeds 100,000 rows, which an in-app refresh can't "
                "page through. Ask Claude to “Refresh KPI data” for a full rebuild." % stem,
                needs_human=True)
        emit("fetch", "Fetching more %s rows…" % stem, page=pages + 1)
        captured, err, _n = _dwh_turn(session, call_box, "dwh__execute__query",
                                      _dwh_args(sql=sql, offset=next_off))
        if not captured:
            raise RefreshError("Paging %s failed: %s" % (stem, err or "no result"), needs_human=True)
        src = _capture_src(captured, os.path.join(raw_dir, "%s_p%d.raw" % (stem, next_off)))
        r = _py(script_dir, "save_query_result.py", src, dest, "--append", *verify,
                *_scope_flags(stem, call_box.get("firm_uuid")))
        if r.returncode != 0:
            if _SCOPE_RE.search(r.stderr or ""):
                raise _scope_refresh_error(stem, r.stderr.strip())
            raise RefreshError("Couldn't append a %s page: %s"
                               % (stem, r.stderr.strip() or "no rows"), needs_human=True)
        pages += 1
        m = _TRUNC_SINGLE_RE.search((r.stdout or "") + (r.stderr or ""))
        next_off = int(m.group(1)) if m else None


_INTEGRITY_RE = re.compile(r"INTEGRITY CHECK FAILED")


def _is_integrity_failure(e):
    # type: (RefreshError) -> bool
    return bool(_INTEGRITY_RE.search("%s %s" % (e, e.detail or "")))


def _fetch_single_stem(session, script_dir, raw_dir, call_box, stem, since, emit,
                       companies_file=None, since_override=None):
    """Fetch one stem, re-fetching once if its pages failed the integrity check: the
    warehouse tables refresh every few minutes, and a refresh that lands mid-fetch
    shifts every later OFFSET page (seen on a large firm: 554 rows duplicated, 554 missed)."""
    try:
        _fetch_stem_once(session, script_dir, raw_dir, call_box, stem, since, emit,
                         companies_file, since_override)
    except RefreshError as e:
        if not _is_integrity_failure(e):
            raise
        emit("fetch", "Carta's data changed mid-fetch; fetching %s again…"
             % _STEM_LABEL.get(stem, stem), active=[stem])
        _fetch_stem_once(session, script_dir, raw_dir, call_box, stem, since, emit,
                         companies_file, since_override)


def _stem_watermark(raw_dir, stem):
    # type: (str, str) -> Optional[int]
    """Max instance_id in the cached stem, read line by line; None when the file is
    missing, empty, or any row predates a column the stem now selects (instance_id or
    the identity keys) — which means a full fetch."""
    path = os.path.join(raw_dir, "%s.ndjson" % stem)
    best = None
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if any(c not in row and c.upper() not in row for c in _IDENTITY_COLS):
                    return None
                v = row.get(_INSTANCE_COL, row.get(_INSTANCE_COL.upper()))
                try:
                    v = int(v)
                except (TypeError, ValueError):
                    continue
                if best is None or v > best:
                    best = v
    except OSError:
        return None
    return best


def _no_rows(src):
    # type: (str) -> bool
    """True when the captured result is the DWH's zero-row message rather than a page."""
    try:
        with open(src, encoding="utf-8", errors="replace") as fh:
            return bool(_NO_ROWS_RE.search(fh.read(400)))
    except OSError:
        return False


_CONTEXT_ERR_RE = re.compile(r"No firm context set|not found or not authorized", re.I)


def _context_failure(src):
    # type: (str) -> Optional[str]
    """The raw refusal text when the captured result is the MCP's firm-context error,
    else None. set_context failed upstream, so every query this session would return
    this instead of data — fail the run with a clear message instead of limping into
    a confusing extract error downstream."""
    try:
        with open(src, encoding="utf-8", errors="replace") as fh:
            head = fh.read(400)
    except OSError:
        return None
    return head.strip() if _CONTEXT_ERR_RE.search(head) else None


def _raise_on_context_failure(src):
    # type: (str) -> None
    detail = _context_failure(src)
    if detail:
        raise RefreshError("Carta couldn't set this firm's context — this account isn't "
                           "authorized for the firm on the connected Carta environment. "
                           "Fix access or switch the Carta connector, then try again.",
                           needs_human=True, detail=detail)


def _merge_delta(script_dir, stem, dest, delta):
    spec = _INCREMENTAL[stem]
    args = ([dest, delta, "--key", spec["key"], "--order", spec["order"]] if spec
            else [dest, delta, "--append-only"])
    r = _py(script_dir, "merge_stem_delta.py", *args)
    if r.returncode != 0:
        raise RefreshError("Couldn't merge new %s rows." % _STEM_LABEL.get(stem, stem),
                           needs_human=True, detail=r.stderr.strip() or "merge failed")
    try:
        os.remove(delta)
    except OSError:
        pass


def _merge_company_delta(script_dir, stem, dest, delta, companies_file, since=None):
    """Fold a company-scoped fetch into the cached stem: drop the selected companies'
    existing rows (only their period_end >= since rows when the run was date-narrowed,
    so older history survives), append the freshly-fetched ones, leave every other
    company alone. Callers guarantee `dest` exists — a stem with no cache takes the
    full-fetch path instead. See merge_stem_delta.py's --replace-companies mode."""
    args = [dest, delta, "--replace-companies", "--companies-file", companies_file]
    if since:
        args += ["--since", since]
    r = _py(script_dir, "merge_stem_delta.py", *args)
    if r.returncode != 0:
        raise RefreshError("Couldn't merge new %s rows." % _STEM_LABEL.get(stem, stem),
                           needs_human=True, detail=r.stderr.strip() or "merge failed")
    try:
        os.remove(delta)
    except OSError:
        pass


_MARKER_SUFFIXES = (".truncated", ".integrity_error")


def _staging_path(dest):
    # type: (str) -> str
    """Where a full fetch accumulates its pages. It replaces `dest` in one move only once
    complete, so an escalated or failed fetch leaves the previous stem untouched."""
    return dest + ".fetching"


def _discard(path):
    # type: (str) -> None
    for p in (path,) + tuple(path + s for s in _MARKER_SUFFIXES):
        try:
            os.remove(p)
        except OSError:
            pass


def _promote(staging, dest):
    # type: (str, str) -> None
    os.replace(staging, dest)
    for s in _MARKER_SUFFIXES:  # a marker left beside dest by an older refresh is stale now
        try:
            os.remove(dest + s)
        except OSError:
            pass


def _save_pages(session, script_dir, raw_dir, call_box, stem, src, sql, target, emit):
    """Save the first page into `target` and page the rest after it, discarding the file
    and its markers if anything stops the fetch short."""
    try:
        r = _py(script_dir, "save_query_result.py", src, target, *_VERIFY_FLAGS.get(stem, []),
                *_scope_flags(stem, call_box.get("firm_uuid")))
        if r.returncode != 0:
            if _SCOPE_RE.search(r.stderr or ""):
                raise _scope_refresh_error(stem, r.stderr.strip())
            raise RefreshError("Couldn't refresh %s." % _STEM_LABEL.get(stem, stem), needs_human=True,
                               detail=r.stderr.strip() or "no rows")
        m = _TRUNC_SINGLE_RE.search((r.stdout or "") + (r.stderr or ""))
        if m:
            _paginate(session, script_dir, raw_dir, call_box, stem, int(m.group(1)), sql, target, emit)
    except (RefreshError, ClaudeSessionError):
        _discard(target)
        raise


def _fetch_stem_once(session, script_dir, raw_dir, call_box, stem, since, emit,
                     companies_file=None, since_override=None):
    """Fetch one stem: company-scoped delta merge (filter set + cached base), watermark
    delta merge, or full fetch via staging. A company filter with NO cached base falls
    back to an unfiltered full fetch, so a narrow delta never becomes the whole cache.
    `since_override` narrows only the delta paths; a full fetch keeps the stored window
    so history never silently shrinks. The session's first call also runs welcome +
    set_context and resolves the mcp prefix into call_box['call']."""
    label = _STEM_LABEL.get(stem, stem)
    emit("fetch", "Fetching %s…" % label, active=[stem])
    dest = os.path.join(raw_dir, "%s.ndjson" % stem)
    # Only the two time-series stems take the company/since filters.
    filterable = stem in _INCREMENTAL
    company_scoped = bool(companies_file) and filterable and os.path.exists(dest)
    after = _stem_watermark(raw_dir, stem) if (filterable and not company_scoped) else None
    incremental = company_scoped or after is not None
    use_since = since_override if (since_override and filterable and incremental) else since
    sql = _stem_sql(script_dir, stem, use_since, after_instance=after,
                    firm_uuid=call_box.get("firm_uuid"),
                    companies_file=companies_file if company_scoped else None)
    captured, err, _n = _dwh_turn(session, call_box, "dwh__execute__query", _dwh_args(sql=sql))
    if not call_box["call"]:
        raise RefreshError("Couldn't reach the Carta data warehouse.", needs_human=True,
                           detail=err or "No Carta MCP call_tool was found in the refresh session.")
    if not captured:
        raise RefreshError("Couldn't refresh %s." % label, needs_human=True,
                           detail=err or "no result")
    src = _capture_src(captured, os.path.join(raw_dir, "%s.raw" % stem))
    _raise_on_context_failure(src)
    if _no_rows(src):
        # Empty company-scoped fetch keeps the cache; the post-run no-rows scan
        # (run_fetch) turns "filter matched nothing" into per-company warnings.
        if company_scoped:
            os.utime(dest, None)
        elif after is None:
            open(dest, "w").close()
        else:
            os.utime(dest, None)
        emit("fetch", "Saved %s." % label, active=[], completed=[stem])
        return
    if company_scoped:
        delta = os.path.join(raw_dir, "%s.delta.ndjson" % stem)
        _save_pages(session, script_dir, raw_dir, call_box, stem, src, sql, delta, emit)
        _merge_company_delta(script_dir, stem, dest, delta, companies_file, since_override)
    elif after is not None:
        delta = os.path.join(raw_dir, "%s.delta.ndjson" % stem)
        _save_pages(session, script_dir, raw_dir, call_box, stem, src, sql, delta, emit)
        _merge_delta(script_dir, stem, dest, delta)
    else:
        staging = _staging_path(dest)
        _save_pages(session, script_dir, raw_dir, call_box, stem, src, sql, staging, emit)
        _promote(staging, dest)
    emit("fetch", "Saved %s." % label, active=[], completed=[stem])


def _fetch_optional_stem(session, script_dir, raw_dir, call_box, stem, since, emit, warnings,
                         companies_file=None, since_override=None):
    """Fetch a stem whose failure should NOT abort the whole refresh — the other datasets
    that already succeeded are worth keeping. Turns a failure into a warning + continues,
    mirroring how the light batch handles a bad stem."""
    try:
        _fetch_single_stem(session, script_dir, raw_dir, call_box, stem, since, emit,
                           companies_file, since_override)
    except RefreshError as e:
        issue = "Couldn't refresh %s." % _STEM_LABEL.get(stem, stem)
        warnings.append(issue)
        emit("issue", issue, active=[])  # clear the spinner; the run keeps going


def _retry_stem(session, script_dir, raw_dir, call_box, stem, since, emit):
    """Re-fetch one stem that errored inside the batch, so a transient fault doesn't
    silently blank data the dashboard needs. Returns True on recovery."""
    for _ in range(MAX_STEM_RETRIES):
        emit("fetch", "Retrying %s…" % stem)
        sql = _stem_sql(script_dir, stem, since, firm_uuid=call_box.get("firm_uuid"))
        captured, _err, _n = _dwh_turn(session, call_box, "dwh__execute__query", _dwh_args(sql=sql))
        if not captured:
            continue
        dest = os.path.join(raw_dir, "%s.ndjson" % stem)
        src = _capture_src(captured, os.path.join(raw_dir, "%s_retry.raw" % stem))
        staging = _staging_path(dest)
        try:
            _save_pages(session, script_dir, raw_dir, call_box, stem, src, sql, staging, emit)
        except RefreshError:
            continue
        _promote(staging, dest)
        return True
    return False


def _fetch_batch(session, script_dir, raw_dir, call_box, since, emit, warnings):
    """Refresh-all fast path: the 5 light stems in one dwh__execute__queries call, run on
    the first turn (welcome + set_context resolve the prefix), then page/retry per stem."""
    firm_uuid = call_box.get("firm_uuid")
    r = _py(script_dir, "emit_stem_sql.py", "batch",
            *(["--since", since] if since else []),
            *(["--firm-uuid", firm_uuid] if firm_uuid else []))
    if r.returncode != 0:
        raise RefreshError("Couldn't build the fetch queries: %s" % r.stderr.strip())
    batches = json.loads(r.stdout)
    total = len(batches)
    for i, batch in enumerate(batches, 1):
        stems = batch["stems"]
        emit("fetch", "Fetching fund data from Carta…", step=i, total=total, active=stems)
        captured, err, _n = _dwh_turn(
            session, call_box, "dwh__execute__queries",
            _dwh_args(queries=batch["queries"], limit=batch.get("limit", PAGE_LIMIT)))
        if not call_box["call"]:
            raise RefreshError("Couldn't identify the Carta MCP tools in this session. "
                               "Ask Claude to “Refresh KPI data” instead.", needs_human=True,
                               detail=err)
        if not captured:
            raise RefreshError("A data fetch failed on batch %d of %d: %s"
                               % (i, total, err or "no result"), needs_human=True)
        src = _capture_src(captured, os.path.join(raw_dir, "batch%d.raw" % i))
        _raise_on_context_failure(src)
        r = _py(script_dir, "save_batch_result.py", src, raw_dir, "--stems", ",".join(stems),
                *(["--expect-firm", firm_uuid] if firm_uuid else []))
        out = (r.stdout or "") + (r.stderr or "")
        if r.returncode != 0:
            if _SCOPE_RE.search(out):
                raise _scope_refresh_error("batch %d" % i, r.stderr.strip())
            raise RefreshError("Couldn't parse batch %d of %d: %s"
                               % (i, total, r.stderr.strip() or "envelope mismatch"), needs_human=True)
        for stem_name, next_off in _truncated_stems(out):
            _paginate(session, script_dir, raw_dir, call_box, stem_name, next_off,
                      _stem_sql(script_dir, stem_name, since, firm_uuid=firm_uuid),
                      os.path.join(raw_dir, "%s.ndjson" % stem_name), emit)
        for stem_name, detail in _stem_errors(out):
            if _retry_stem(session, script_dir, raw_dir, call_box, stem_name, since, emit):
                continue
            issue = "Couldn't load %s data (%s)." % (stem_name, detail[:200])
            warnings.append(issue)
            emit("issue", issue)
        # The batch stage is done — mark all its stems complete so their datasets can settle.
        emit("fetch", "Saved fund data.", active=[], completed=stems)


def _read_source(data_dir):
    # type: (str) -> dict
    try:
        with open(os.path.join(data_dir, "kpi.json")) as fh:
            return (json.load(fh) or {}).get("source") or {}
    except (OSError, ValueError):
        raise RefreshError("This firm's cache is missing or unreadable; relaunch it "
                           "from Claude before refreshing.", needs_human=True)


def _identity_reverse_maps(raw_dir):
    """(gl_by_el, corp_by_el) from the cached identity stems, canonical-folded —
    the same mapping the builder's company_key() attributes rows with."""
    bkd = _sibling("build_kpi_datadir")
    ident = bkd.load_identity(raw_dir)
    canon = ident.get("canonical") or {}
    gl_by_el = {}
    for gl, el in ident["by_gl_issuer"].items():
        gl_by_el.setdefault(canon.get(el, el), set()).add(gl)
    corp_by_el = {}
    for cu, rec in ident["by_corp_uuid"].items():
        el = canon.get(rec["entityLinkId"], rec["entityLinkId"])
        corp_by_el.setdefault(el, set()).add(cu)
    return canon, gl_by_el, corp_by_el


def _resolve_company_filter(raw_dir, company_ids):
    # type: (str, List[str]) -> tuple
    """Resolve kpi.json company ids to warehouse identity values. Returns
    (aggregate, per_company, skipped_ids): the aggregate feeds SQL + the merge, the
    per-company map drives the post-run no-rows scan, skipped ids surface as
    structured warnings. Raises when NOTHING resolves — a scoped run whose whole
    selection dropped must not report success."""
    canon, gl_by_el, corp_by_el = _identity_reverse_maps(raw_dir)
    per_company = {}
    skipped = []
    for cid in company_ids:
        gl, corp, llc = set(), set(), set()
        if cid.startswith("gl:"):
            gl.add(cid[3:])
        elif cid.startswith("llc:"):
            llc.add(cid[4:])
        elif cid.startswith("corp:"):
            corp.add(cid[5:])
        elif cid.startswith("name:"):
            skipped.append(cid)  # name-keyed companies have no identity columns to filter by
            continue
        else:
            el = canon.get(cid, cid)
            gl = set(gl_by_el.get(el) or ())
            corp = set(corp_by_el.get(el) or ())
            if not gl and not corp:
                skipped.append(cid)
                continue
        per_company[cid] = {"gl": gl, "corp": corp, "llc": llc}
    if not per_company:
        raise RefreshError("None of the selected companies could be matched to Carta "
                           "identities. Select all companies and refresh all datasets "
                           "once, then try again.", needs_human=True)
    agg = {"glIssuerIds": sorted(set().union(*(c["gl"] for c in per_company.values()))),
           "corporationUuids": sorted(set().union(*(c["corp"] for c in per_company.values()))),
           "llcEntityIds": sorted(set().union(*(c["llc"] for c in per_company.values())))}
    return agg, per_company, skipped


def _eligible_company_map(raw_dir):
    # type: (str) -> dict
    """Per-company identity map for every company the identity stems can key — the
    population a date-only no-rows scan checks. Companies keyed only by an unlinked
    GL issuer or an LLC id aren't enumerable here; they're covered on subset pulls."""
    _canon, gl_by_el, corp_by_el = _identity_reverse_maps(raw_dir)
    per = {}
    for el, gls in gl_by_el.items():
        per.setdefault(el, {"gl": set(), "corp": set(), "llc": set()})["gl"].update(gls)
    for el, cus in corp_by_el.items():
        per.setdefault(el, {"gl": set(), "corp": set(), "llc": set()})["corp"].update(cus)
    return per


def _scan_company_rows(raw_dir, stem, per_company, since):
    # type: (str, str, dict, Optional[str]) -> set
    """Company ids from per_company with at least one cached row in the requested
    window (period_end >= since when set) for this stem. Runs on the merged cache,
    so it reflects what the dashboard will actually show for that window."""
    by_val = [{}, {}, {}]
    for cid, t in per_company.items():
        for i, k in enumerate(("gl", "corp", "llc")):
            for v in t[k]:
                by_val[i][v] = cid
    cols = ("general_ledger_issuer_id", "corporation_id", "llc_entity_id")
    found = set()
    path = os.path.join(raw_dir, "%s.ndjson" % stem)
    try:
        fh = open(path, encoding="utf-8")
    except OSError:
        return found
    with fh:
        for line in fh:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            folded = {k.lower(): v for k, v in row.items()}
            if since:
                pe = folded.get("period_end")
                if isinstance(pe, str) and pe < since:
                    continue
            for i, col in enumerate(cols):
                v = folded.get(col)
                cid = by_val[i].get(str(v)) if v is not None else None
                if cid:
                    found.add(cid)
                    break
            if len(found) == len(per_company):
                break
    return found


def _write_companies_file(resolved):
    # type: (Optional[dict]) -> Optional[str]
    """Write the resolved filter to a run-scoped temp file the subprocess scripts read.
    The caller deletes it when the run ends — the filter never outlives its pull."""
    if not resolved:
        return None
    fd, path = tempfile.mkstemp(prefix="pa_company_filter_", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(resolved, fh)
    return path


def run_fetch(data_dir, emit, stems=None, claude_bin=None, model=None, on_session=None,
              since_override=None, companies=None):
    # type: (str, Callable, Optional[object], Optional[str], Optional[str], Optional[Callable], Optional[str], Optional[List[str]]) -> dict
    """Fetch this firm's Carta data into the raw dir; emit streams progress. stems=None
    (or "all") refreshes everything; a list of dataset keys refreshes only those. Writes
    ONLY raw ndjson (never kpi.json/firms.json/portfolio.json), so the app stays usable —
    run_build does the rebuild+swap. Returns {ok, warnings} or raises RefreshError.

    since_override ('YYYY-MM-DD') and companies (a list of kpi.json company ids, resolved
    here to warehouse identity values) narrow this run's time-series pulls only — a speed
    lever to pull less; widening still needs a full rebuild. Neither outlives the run.

    emit(phase, message, **extra) phase strings are a client contract (UpdateDataButton.jsx):
    preflight, fetch, build, issue.
    """
    script_dir = os.path.dirname(os.path.abspath(__file__))
    emit("preflight", "Checking your Carta connection…")
    src = _read_source(data_dir)
    firm_uuid = src.get("firmUuid")
    if not firm_uuid:
        raise RefreshError("This cache predates firm-id tracking, so an in-app refresh "
                           "can't target it. Ask Claude to “Refresh KPI data” once.",
                           needs_human=True)
    # The stored window is the run's baseline; since_override narrows only the
    # time-series delta paths (see _fetch_stem_once), never another stem's SQL.
    since = src.get("since")
    prefer_nonprod = (src.get("cartaEnvironment") == "nonprod")

    if stems in (None, "all"):
        target = None
    else:
        try:
            target = _datasets.stems_for(list(stems))
        except ValueError as e:
            raise RefreshError(str(e), needs_human=True)

    slug = os.path.basename(os.path.normpath(data_dir))
    raw_dir = str(fm_paths.raw_dir(slug))
    os.makedirs(raw_dir, exist_ok=True)
    warnings = []
    per_company, skipped = {}, []
    companies_file = None
    if companies:
        resolved, per_company, skipped = _resolve_company_filter(raw_dir, companies)
        companies_file = _write_companies_file(resolved)
    elif since_override:
        # Date-only run: the no-rows scan checks every company the identity stems can key.
        per_company = _eligible_company_map(raw_dir)

    session = chat_session.ChatSession(
        cwd=raw_dir, add_dirs=[raw_dir], claude_bin=claude_bin,
        model=model or chat_session.DEFAULT_MODEL,
        allowed_tools=bootstrap_allowed_tools(prefer_nonprod),
        system_prompt=REFRESH_SYSTEM_PROMPT,
        event_log=os.path.join(raw_dir, EVENT_LOG))
    try:
        session.start()
    except Exception:
        raise RefreshError("Couldn't start a Claude session to run the refresh.", needs_human=True)
    if on_session:
        on_session(session)

    # 'call' is the resolved mcp__<prefix>__call_tool name, None until the first turn.
    call_box = {"call": None, "firm_uuid": firm_uuid}
    try:
        if target is None:
            # The batch resolves the prefix (first turn); every paged stem after it is
            # optional — its failure warns rather than aborting the whole refresh.
            _fetch_batch(session, script_dir, raw_dir, call_box, since, emit, warnings)
            for stem in _PAGED_STEMS:
                _fetch_optional_stem(session, script_dir, raw_dir, call_box, stem, since, emit,
                                     warnings, companies_file, since_override)
        else:
            # The FIRST targeted stem runs the welcome/set_context turn and resolves the
            # prefix, so its failure is fatal; the rest are optional (warn + continue).
            for idx, stem in enumerate(target):
                if idx == 0:
                    _fetch_single_stem(session, script_dir, raw_dir, call_box, stem, since, emit,
                                       companies_file, since_override)
                else:
                    _fetch_optional_stem(session, script_dir, raw_dir, call_box, stem, since, emit,
                                         warnings, companies_file, since_override)
    finally:
        session.close()
        if on_session:
            on_session(None)
        if companies_file:
            with contextlib.suppress(OSError):
                os.remove(companies_file)

    # Post-run no-rows scan (filtered runs only): per selected company, per time-series
    # dataset in the run, does the merged cache hold any rows in the requested window?
    company_warnings = []
    if per_company or skipped:
        run_stems = [s for s in (target if target is not None else _PAGED_STEMS)
                     if s in _INCREMENTAL]
        no_rows = {}
        for stem in run_stems:
            have = _scan_company_rows(raw_dir, stem, per_company, since_override)
            ds_key = _datasets.STEM_TO_DATASET.get(stem, stem)
            for cid in per_company:
                if cid not in have:
                    no_rows.setdefault(cid, []).append(ds_key)
        for cid in sorted(no_rows):
            company_warnings.append({"id": cid, "noRows": no_rows[cid]})
        for cid in skipped:
            company_warnings.append({"id": cid, "skipped": True})

    return {"ok": True, "warnings": warnings, "companyWarnings": company_warnings,
            "selectedCount": (len(per_company) + len(skipped)) or None,
            "filterSince": since_override}


def _ensure_meta(raw_dir, kpi):
    # type: (str, dict) -> str
    """Reuse the build's persisted meta.json; reconstruct it from kpi.json when gone."""
    meta_path = os.path.join(raw_dir, "meta.json")
    try:
        with open(meta_path) as fh:
            if isinstance(json.load(fh), dict):
                return meta_path
    except (OSError, ValueError):
        pass
    src = (kpi or {}).get("source") or {}
    name = (kpi.get("branding") or {}).get("firmName") or src.get("firm") or ""
    meta = {
        "name": name,
        "slug": os.path.basename(os.path.normpath(raw_dir)),
        "currency": src.get("currency"),
        "mark": (kpi.get("branding") or {}).get("mark"),
        "firmId": src.get("firmId"),
        "firmUuid": src.get("firmUuid"),
        "cartaEnvironment": src.get("cartaEnvironment") or "production",
    }
    with open(meta_path, "w") as fh:
        json.dump(meta, fh)
    return meta_path


def run_build(data_dir, emit, build_lock=None):
    # type: (str, Callable, Optional[object]) -> dict
    """Rebuild kpi.json/firms.json from the fetched raw dir and swap it in atomically —
    a non-zero build wrote nothing, so live data is untouched. Returns {ok, builtAt}."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    slug = os.path.basename(os.path.normpath(data_dir))
    raw_dir = str(fm_paths.raw_dir(slug))
    try:
        with open(os.path.join(data_dir, "kpi.json")) as fh:
            kpi = json.load(fh) or {}
    except (OSError, ValueError):
        kpi = {}
    since = ((kpi.get("source") or {}).get("since"))

    with (build_lock if build_lock is not None else contextlib.nullcontext()):
        emit("build", "Rebuilding your dashboard…")
        meta_path = _ensure_meta(raw_dir, kpi)
        args = ["build_kpi_datadir.py", "--raw", raw_dir, "--out", data_dir, "--meta", meta_path]
        if since:
            args += ["--since", since]
        r = _py(script_dir, *args, timeout=300)
        if r.returncode != 0:
            raise RefreshError("The dashboard rebuild failed and your existing data was "
                               "left in place: %s" % (r.stderr.strip()[:400] or "unknown error"),
                               needs_human=True)
        built_at = None
        try:
            with open(os.path.join(data_dir, "kpi.json")) as fh:
                built_at = (json.load(fh).get("source") or {}).get("builtAt")
        except (OSError, ValueError):
            pass
        return {"ok": True, "builtAt": built_at}


def run_refresh(data_dir, emit, stems=None, claude_bin=None, model=None, build_lock=None,
                since_override=None, companies=None):
    # type: (str, Callable, Optional[object], Optional[str], Optional[str], Optional[object], Optional[str], Optional[List[str]]) -> dict
    fetched = run_fetch(data_dir, emit, stems=stems, claude_bin=claude_bin, model=model,
                        since_override=since_override, companies=companies)
    built = run_build(data_dir, emit, build_lock=build_lock)
    return {"ok": True, "builtAt": built.get("builtAt"), "warnings": fetched.get("warnings", []),
            "companyWarnings": fetched.get("companyWarnings", []),
            "selectedCount": fetched.get("selectedCount"),
            "filterSince": fetched.get("filterSince")}
