# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Read where each fund says it is incorporated in its public SEC Form D filings.

    form_d_lookup.py search --funds <file of fund names> --out FILE

Asks EDGAR's public full-text search (efts.sec.gov) once per fund name, in the file's order and at most
FORMD_MAX_REQUESTS times in all, for the Form D filings (and amendments) under that exact name (as `sec.drop_company_tag` reads it), and keeps each filing
entity's EDGAR code for its state or country of incorporation, the filing's form (D or D/A), its file number and the 3(c)(1) or 3(c)(7) exemptions it lists. The fund names in the file are the only thing sent, and
every one is sent, including a fund that has filed no Form D. A name made only of generic words and numbers ("Growth
Fund II") is not sent: any unrelated issuer can carry it, so it settles nothing. It uses the same client as `sec_adviser_lookup.py`: one request at a
time, spaced out, the same generic User-Agent, never retried, and no attempt to get around a block. A block (HTTP 403 or
429) ends the run, and so do FORMD_FAILURE_STREAK failures in a row; the cap, or FORMD_TIME_BUDGET seconds, ends the search with the funds not reached
marked `skipped`. The result goes to `--out` and stdout only when the search finished or reached the cap or the time budget.
`build_form_adv_data.py funds --form-d-read FILE` and `build --form-d-read FILE` read the result.

Exit codes: 0 done, 1 EDGAR could not be reached or failed FORMD_FAILURE_STREAK times in a row, 2 unusable input,
3 EDGAR blocked the request (HTTP 403 or 429).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
from typing import Any, Dict, List, Optional, Tuple

import sec_adviser_lookup as sec

# EDGAR full-text search for Form D filings under an exact name (public, no key); `%s` is the quoted name.
FORMD_URL = "https://efts.sec.gov/LATEST/search-index?q=%s&forms=D&size=100"
FORMD_MAX_REQUESTS = 150  # per run, one per distinct fund name: the funds beyond it are left to the user's answer; form_pf_form_d counts its searches and its filing reads together against the same cap
FORMD_TIME_BUDGET = 240  # seconds per run, below the 5-minute timeout SKILL.md gives the command (Form PF's Step 5b gives form_pf_form_d the same 5 minutes): the funds beyond it are skipped
FORMD_FAILURE_STREAK = 2  # failures in a row (not a block) that end the run
SOURCE = "edgar_form_d"

EXEMPTIONS = {"3C.1": "3(c)(1)", "3C.7": "3(c)(7)"}  # the Form D item codes for the 3(c)(1) and 3(c)(7) exemptions

_ACCESSION = re.compile(r"^\d{10}-\d{2}-\d{6}$")
_NAME_CIK = re.compile(r"\s*\(CIK\s+\d+\)\s*$")


def _at(values: Any, index: int, count: int) -> Optional[str]:
    """One entity's value from a list that lines up with the filing's entities, else the filing's first value."""
    items = values[index:index + 1] if isinstance(values, list) and len(values) == count else (values if isinstance(values, list) else [values])
    return next((str(v).strip() for v in items if v not in (None, "") and str(v).strip()), None)


def parse_hits(payload: Any, fund_name: str) -> List[Dict[str, Any]]:
    """The Form D filing entities that carry this fund's name, from one full-text search answer.

    A filing lists its issuer and related entities side by side (`display_names`, `ciks` and `inc_states` line up by
    position), so an entity counts only when its own name equals the fund name after `normalize_fund` (case,
    punctuation, legal form and series letter ignored). `fund_domicile` then separates the entities that also match
    in legal form and series letter, which are the fund's own, from the look-alikes, which settle nothing; a hit whose lists
    do not line up, or whose accession number is not in EDGAR's form, is skipped. Each entity: cik, name, code (EDGAR's
    state or country code of incorporation), filed (YYYY-MM-DD), accession, form (D or D/A), file_number (the entity's own, else the
    filing's first) and exemptions (the 3(c)(1) and 3(c)(7) labels the filing lists). The last three are read by `form_pf_form_d`."""
    try:
        hits = payload["hits"]["hits"]
    except (KeyError, TypeError):
        raise sec.LookupFailed("EDGAR's search answer was not in the expected shape")
    wanted = sec.normalize_fund(fund_name)
    out = []  # type: List[Dict[str, Any]]
    for hit in hits or []:
        source = hit.get("_source") if isinstance(hit, dict) else None
        if not isinstance(source, dict):
            continue
        names, ciks, codes = source.get("display_names"), source.get("ciks"), source.get("inc_states")
        accession = sec._clean(source.get("adsh")) or ""
        if not (isinstance(names, list) and isinstance(ciks, list) and isinstance(codes, list)
                and len(names) == len(ciks) == len(codes)) or not _ACCESSION.match(accession):
            continue
        items = source.get("items") if isinstance(source.get("items"), list) else []
        exemptions = [label for key, label in EXEMPTIONS.items() if any(str(i).strip().upper() == key for i in items)]
        for i, (name, cik, code) in enumerate(zip(names, ciks, codes)):
            bare = _NAME_CIK.sub("", str(name))
            if sec.normalize_fund(bare) == wanted:
                out.append({"cik": sec._clean(cik), "name": bare.strip(), "code": sec._clean(code),
                            "filed": sec._clean(source.get("file_date")), "accession": accession,
                            "form": sec._clean(source.get("form")), "file_number": _at(source.get("file_num"), i, len(names)),
                            "exemptions": exemptions})
    return out


def quoted_query(fund_name: str) -> str:
    """The exact-phrase search text for a fund name, without what `sec.drop_company_tag` leaves out (the filings carry
    the name without it): quotes inside the name are dropped so they cannot end the phrase."""
    return urllib.parse.quote('"%s"' % " ".join(sec.drop_company_tag(fund_name).replace('"', " ").split()), safe="")


def search(client: sec.SecClient, fund_names: List[str]) -> Dict[str, Any]:
    """One EDGAR search per fund name, in order, until the cap, a block, or FORMD_FAILURE_STREAK failures in a row.

    A block is raised as it came. Funds whose names read the same once those are dropped share one request and
    one answer, a failure included, so no name is asked twice. A name that is not `sec.distinctive_name` after normalising (too short, or no word
    that is neither generic nor a number) is not searched. A fund not reached (the cap, or FORMD_TIME_BUDGET seconds of the client's clock) is
    `skipped`; one EDGAR answered for is `found` or `not_found`; one whose request failed is `failed`."""
    funds = []  # type: List[Dict[str, Any]]
    notes = []  # type: List[str]
    streak = 0
    answered = {}  # type: Dict[str, Dict[str, Any]]
    started = client._clock()
    for name in fund_names:
        item = {"name": name, "status": "skipped", "entities": []}  # type: Dict[str, Any]
        funds.append(item)
        key = sec.normalize_fund(name, strict=True)
        if key in answered:
            item.update(status=answered[key]["status"], entities=answered[key]["entities"])
            continue
        if not sec.distinctive_name(sec.normalize_fund(name)) or notes:
            continue
        if client._clock() - started >= FORMD_TIME_BUDGET:
            notes.append("time_budget_reached")
            continue
        try:
            payload = client.get_json(FORMD_URL % quoted_query(name))
            entities = [] if payload is None else parse_hits(payload, name)
        except sec.CapReached:
            notes.append("request_cap_reached")
            continue
        except sec.LookupFailed as exc:
            if exc.blocked:
                raise
            item["status"] = "failed"
            answered[key] = item
            streak += 1
            if streak >= FORMD_FAILURE_STREAK:
                raise sec.LookupFailed("EDGAR failed %d times in a row; stopped (last: %s)" % (streak, exc))
            continue
        streak = 0
        item["entities"] = entities
        item["status"] = "found" if entities else "not_found"
        answered[key] = item
    return {"source": SOURCE, "funds": funds, "notes": notes, "requests_made": client.count}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("search", help="read the Form D filings under each fund's exact name")
    s.add_argument("--funds", required=True, help="file of fund names (one per line, or a JSON list); each is sent to EDGAR")
    s.add_argument("--out", required=True, help="where to write the JSON result")
    return parser


def run(argv: Optional[List[str]] = None, client: Optional[sec.SecClient] = None) -> Tuple[int, Optional[Dict[str, Any]], str]:
    """(exit code, JSON result or None, message for stderr)."""
    args = _parser().parse_args(argv)
    client = client or sec.SecClient(max_requests=FORMD_MAX_REQUESTS, label="EDGAR")
    try:
        result = search(client, sec.read_fund_names(args.funds))
        try:
            with open(args.out, "w", encoding="utf-8") as fh:
                json.dump(result, fh, indent=1)
        except OSError as exc:
            raise sec.BadInput("cannot write %s: %s" % (args.out, exc))
        return 0, result, ""
    except sec.BadInput as exc:
        return 2, None, str(exc)
    except sec.LookupFailed as exc:
        return (3 if exc.blocked else 1), None, "Form D lookup failed: %s" % exc


def main(argv: Optional[List[str]] = None) -> int:
    code, result, message = run(argv)
    if message:
        print(message, file=sys.stderr)
    if result is not None:
        print(json.dumps(result, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main())
