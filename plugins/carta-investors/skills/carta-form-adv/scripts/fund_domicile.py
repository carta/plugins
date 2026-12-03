# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Where each fund is organized (its state or country): what each source says and the one answer the filing uses.

No network and no file access: `build_form_adv_data.py` hands this module what the other scripts read (the Form ADV
`prior_filing.py` read, the EDGAR Form D read `form_d_lookup.py search` wrote, the optional Query 9 rows). A Form ADV read
settles a fund's domicile whichever filing it is (an `ok` read (last year's annual or an other-than-annual amendment) or a filing dated after the reporting date (`filing_use` `current_season`): `prior_filing.domicile_funds`), and each record names the filing's type and date.

A fund's evidence is a list of records `{source, value, in_us, from}`:
`source` is a tag of `schedule_d_answers.DOMICILE_PRECEDENCE`, `value` is a US state, a US territory or a country name,
`in_us` is True, False or None (the text is not a place this module knows, so it is never read as the US), and `from`
says which filing or record it came from. `decide` turns a fund's records into one of four states:

    settled      the sources that name a place agree: the first by precedence is the answer, used without asking
    conflict     two sources disagree (inside against outside the US, or two different countries), or one gave
                 text that is not a known place: asked, showing each value
    hint         only the name, currency or structure hint says outside the US: asked
    unmatched    nothing says anything: assumed to be in the US, asked when the user is asked about the rest

The one mapping from a text to a place is `normalize_country` (a country field) and `normalize_state` (a state field);
a US territory is the US, and an unknown text is never the US.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

import sec_adviser_lookup as sec
from prior_filing import DEFAULT_TYPE_LABEL, TYPE_LABELS, domicile_funds, match_prior_funds
from schedule_d_answers import (DOMICILE_PRECEDENCE, SOURCE_ADV, SOURCE_FORMD, SOURCE_HINT, SOURCE_LABELS,
                                SOURCE_WAREHOUSE_DOMICILE, SOURCE_WAREHOUSE_INCORPORATION)

SETTLED = "settled"
CONFLICT = "conflict"
HINT_ONLY = "hint"
UNMATCHED = "unmatched"

# -- places ----------------------------------------------------------------------

# USPS code -> name: the 50 states, the District of Columbia and the territories, all "in the US" (Regulation S's
# meaning of the United States, which Form ADV follows).
US_PLACES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
    "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
    "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky",
    "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
    "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire",
    "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina", "ND": "North Dakota",
    "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina",
    "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia",
    "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
    "PR": "Puerto Rico", "GU": "Guam", "VI": "U.S. Virgin Islands", "AS": "American Samoa",
    "MP": "Northern Mariana Islands",
}
# The territories' ISO codes are also read in a country field (PR, GU, VI, AS, MP and the three-letter forms).
_US_TERRITORY_CODES = {"PR": "PR", "PRI": "PR", "GU": "GU", "GUM": "GU", "VI": "VI", "VIR": "VI", "AS": "AS",
                       "ASM": "AS", "MP": "MP", "MNP": "MP"}
UNITED_STATES = "United States"
_US_COUNTRY_NAMES = {"us", "u s", "usa", "u s a", "united states", "united states of america", "america",
                     "united states of america usa", "the united states", "the united states of america"}
# A name that is both a US state and a country (or a bare "Virgin Islands", which can be the British islands): in a
# country field it says nothing, so it is unknown rather than guessed. In a state field it is the state.
_AMBIGUOUS_COUNTRY_TEXT = {"georgia", "virgin islands"}

# ISO 3166-1: alpha-2 | alpha-3 | name | aliases (separated by ;). A country this table lacks is unknown, which is asked
# about and never read as the US.
_COUNTRY_TABLE = """
KY|CYM|Cayman Islands|Cayman;Grand Cayman
VG|VGB|British Virgin Islands|BVI;Virgin Islands (British);Virgin Islands, British;British Virgin Is
BM|BMU|Bermuda|
LU|LUX|Luxembourg|Grand Duchy of Luxembourg
IE|IRL|Ireland|Republic of Ireland;Eire
GB|GBR|United Kingdom|UK;Great Britain;England;Scotland;Wales;Northern Ireland;England and Wales;United Kingdom of Great Britain and Northern Ireland
JE|JEY|Jersey|Jersey Channel Islands
GG|GGY|Guernsey|
IM|IMN|Isle of Man|
MT|MLT|Malta|
CY|CYP|Cyprus|
NL|NLD|Netherlands|The Netherlands;Holland
BE|BEL|Belgium|
FR|FRA|France|
DE|DEU|Germany|Deutschland
CH|CHE|Switzerland|
LI|LIE|Liechtenstein|
AT|AUT|Austria|
IT|ITA|Italy|
ES|ESP|Spain|
PT|PRT|Portugal|
SE|SWE|Sweden|
NO|NOR|Norway|
DK|DNK|Denmark|
FI|FIN|Finland|
IS|ISL|Iceland|
PL|POL|Poland|
CZ|CZE|Czech Republic|Czechia
HU|HUN|Hungary|
GR|GRC|Greece|
RO|ROU|Romania|
BG|BGR|Bulgaria|
EE|EST|Estonia|
LV|LVA|Latvia|
LT|LTU|Lithuania|
HR|HRV|Croatia|
SI|SVN|Slovenia|
SK|SVK|Slovakia|
RU|RUS|Russia|Russian Federation
UA|UKR|Ukraine|
TR|TUR|Turkey|Turkiye
MC|MCO|Monaco|
SM|SMR|San Marino|
AD|AND|Andorra|
GI|GIB|Gibraltar|
RS|SRB|Serbia|
ME|MNE|Montenegro|
BA|BIH|Bosnia and Herzegovina|
MK|MKD|North Macedonia|
AL|ALB|Albania|
MD|MDA|Moldova|
BY|BLR|Belarus|
CA|CAN|Canada|
MX|MEX|Mexico|
BR|BRA|Brazil|
AR|ARG|Argentina|
CL|CHL|Chile|
CO|COL|Colombia|
PE|PER|Peru|
UY|URY|Uruguay|
PA|PAN|Panama|
CR|CRI|Costa Rica|
BS|BHS|Bahamas|The Bahamas
BB|BRB|Barbados|
AG|ATG|Antigua and Barbuda|
CW|CUW|Curacao|
AW|ABW|Aruba|
TC|TCA|Turks and Caicos Islands|Turks and Caicos
AI|AIA|Anguilla|
LC|LCA|Saint Lucia|St Lucia
VC|VCT|Saint Vincent and the Grenadines|
JM|JAM|Jamaica|
DO|DOM|Dominican Republic|
BZ|BLZ|Belize|
AE|ARE|United Arab Emirates|UAE
SA|SAU|Saudi Arabia|
QA|QAT|Qatar|
BH|BHR|Bahrain|
KW|KWT|Kuwait|
OM|OMN|Oman|
IL|ISR|Israel|
EG|EGY|Egypt|
ZA|ZAF|South Africa|
NG|NGA|Nigeria|
KE|KEN|Kenya|
MA|MAR|Morocco|
MU|MUS|Mauritius|
SC|SYC|Seychelles|
GH|GHA|Ghana|
IN|IND|India|
CN|CHN|China|People's Republic of China;PRC
HK|HKG|Hong Kong|Hong Kong SAR
MO|MAC|Macau|Macao
TW|TWN|Taiwan|
JP|JPN|Japan|
KR|KOR|South Korea|Korea;Republic of Korea
SG|SGP|Singapore|
MY|MYS|Malaysia|
TH|THA|Thailand|
ID|IDN|Indonesia|
PH|PHL|Philippines|
VN|VNM|Vietnam|Viet Nam
PK|PAK|Pakistan|
BD|BGD|Bangladesh|
LK|LKA|Sri Lanka|
KZ|KAZ|Kazakhstan|
GE|GEO|Georgia|
AM|ARM|Armenia|
AZ|AZE|Azerbaijan|
AU|AUS|Australia|
NZ|NZL|New Zealand|
MH|MHL|Marshall Islands|
WS|WSM|Samoa|
FJ|FJI|Fiji|
"""
# A bare "Georgia" is left to `_AMBIGUOUS_COUNTRY_TEXT`; the table's Georgia answers to its codes (GE, GEO) only.
_COUNTRY_NAME_ONLY_BY_CODE = {"Georgia"}

# EDGAR's own codes for the jurisdiction of a Form D issuer. A US state is its USPS code; these are the other places the
# skill reads. The value is the country's ISO alpha-2 code, so `normalize_country` holds every name. A code not listed
# here is unknown, which is asked about, never read as the US.
EDGAR_COUNTRY_CODES = {"E9": "KY", "D8": "VG", "N4": "LU", "D0": "BM", "K3": "HK", "X0": "GB", "Y7": "GG", "L2": "IE",
                       "U0": "SG"}

_ISO_SUBDIVISION = re.compile(r"^([A-Za-z]{2})-[A-Za-z0-9]{1,3}$")


def _key(raw: Any) -> str:
    """A text as lower-case words: case, accents on the common letters, full stops and punctuation folded."""
    text = str(raw or "").strip().lower().replace("&", " and ").replace("ç", "c").replace("ü", "u")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.replace(".", "")).split())


def _build_country_index() -> Dict[str, Tuple[str, str]]:
    """key -> (country name, alpha-2) for every code, name and alias of the table."""
    index = {}  # type: Dict[str, Tuple[str, str]]
    for line in _COUNTRY_TABLE.strip().splitlines():
        alpha2, alpha3, name, aliases = line.split("|")
        names = [name] + [a for a in aliases.split(";") if a]
        for text in (alpha2, alpha3):
            index[_key(text)] = (name, alpha2)
        for text in names:
            if text not in _COUNTRY_NAME_ONLY_BY_CODE:
                index[_key(text)] = (name, alpha2)
    return index


_COUNTRY_INDEX = _build_country_index()
_COUNTRY_BY_ALPHA2 = {alpha2: name for name, alpha2 in _COUNTRY_INDEX.values()}
_STATE_BY_KEY = {_key(name): name for name in US_PLACES.values()}
_STATE_BY_KEY.update({_key(code): name for code, name in US_PLACES.items()})


def q2_place_keys() -> Dict[str, List[str]]:
    """The texts the guide reads as a place typed in Q2 (state or country organized), as `_key` words, for the page.

    `us`: a state, the District of Columbia or a territory (name or code) and any spelling of the United States.
    `non_us`: a country by name, alias or ISO code. A text that is both (`CO` is Colorado and Colombia) or that
    `normalize_country` leaves unknown (`Georgia`, `Virgin Islands`) is in neither list, so the page says nothing."""
    us = set(_STATE_BY_KEY) | _US_COUNTRY_NAMES | {_key(code) for code in _US_TERRITORY_CODES}
    non_us = {key for key in _COUNTRY_INDEX if not (normalize_country(key) or {}).get("in_us", True)}
    clash = us & non_us | _AMBIGUOUS_COUNTRY_TEXT
    return {"us": sorted(us - clash), "non_us": sorted(non_us - clash)}


def _place(value: Optional[str], in_us: Optional[bool]) -> Dict[str, Any]:
    return {"value": value, "in_us": in_us}


def normalize_state(raw: Any) -> Optional[str]:
    """The US state, district or territory a text names (by name or USPS code), else None."""
    return _STATE_BY_KEY.get(_key(raw))


def normalize_country(raw: Any) -> Optional[Dict[str, Any]]:
    """The place a country field names, as `{value, in_us}`, or None when the text is blank or not a place known here.

    The United States (any spelling) and a US territory or state by name are the US; other countries come by name,
    alias or ISO code (an ISO 3166-2 code such as `AE-AZ` reads as its country). A US state's two-letter code is not a
    country code: `CO` and `DE` are Colombia and Germany here (use `normalize_state` where a state is meant). One bad
    text never reads as the US."""
    key = _key(raw)
    if not key or key in _AMBIGUOUS_COUNTRY_TEXT:
        return None
    if key in _US_COUNTRY_NAMES:
        return _place(UNITED_STATES, True)
    code = key.upper()
    if code in _US_TERRITORY_CODES:
        return _place(US_PLACES[_US_TERRITORY_CODES[code]], True)
    state = _STATE_BY_KEY.get(key) if len(key) > 2 else None
    if state:
        return _place(state, True)
    hit = _COUNTRY_INDEX.get(key)
    if hit:
        return _place(hit[0], False)
    sub = _ISO_SUBDIVISION.match(str(raw or "").strip())
    if sub:
        return normalize_country(sub.group(1))
    return None


def place_from_filing(state: Any, country: Any) -> Optional[Dict[str, Any]]:
    """Q2 of Schedule D 7.B.(1) gives a state and a country. A US country with a state is that state; a country alone
    is that country; a state alone is a US state. Text this module does not know comes back as filed, with `in_us`
    None. None when the filing gave neither."""
    state_text, country_text = str(state or "").strip(), str(country or "").strip()
    if not state_text and not country_text:
        return None
    if country_text:
        found = normalize_country(country_text)
        if found is None:
            return _place(country_text, None)
        if found["in_us"]:
            return _place(normalize_state(state_text) or found["value"], True)
        return found
    named = normalize_state(state_text)
    return _place(named, True) if named else _place(state_text, None)


def place_from_edgar(code: Any) -> Optional[Dict[str, Any]]:
    """The place an EDGAR jurisdiction code names; None for a blank code, in_us None for one this module does not know."""
    text = str(code or "").strip().upper()
    if not text:
        return None
    if text in EDGAR_COUNTRY_CODES:
        return normalize_country(EDGAR_COUNTRY_CODES[text])
    named = normalize_state(text) if len(text) == 2 else None
    return _place(named, True) if named else _place("EDGAR code %s" % text, None)


def place_from_warehouse(raw: Any) -> Optional[Dict[str, Any]]:
    """A hand-entered country column (ISO alpha-2, alpha-3 or a name); None when blank, in_us None when unknown."""
    text = str(raw or "").strip()
    if not text:
        return None
    return normalize_country(text) or _place(text, None)


# -- evidence ---------------------------------------------------------------------

def _record(source: str, place: Optional[Dict[str, Any]], origin: str) -> Optional[Dict[str, Any]]:
    if place is None:
        return None
    return {"source": source, "value": place["value"], "in_us": place["in_us"], "from": origin}


def adv_filing_origin(read: Dict[str, Any]) -> str:
    """Which filing a record came from, by its type and date: `Form ADV Other-Than-Annual Amendment filed 2026-07-16`.
    A filing whose type the cover did not give is `Form ADV filed <date>`, and one with no date `Form ADV (filing)`."""
    kind = TYPE_LABELS.get(read.get("filing_type"), DEFAULT_TYPE_LABEL)
    if read.get("filing_date"):
        return "Form ADV%s filed %s" % ("" if kind == DEFAULT_TYPE_LABEL else " " + kind, read["filing_date"])
    return "Form ADV (%s)" % kind


LOOKALIKE_NOTE = "a different name from this fund's"


def _lookalike(record: Optional[Dict[str, Any]], other_name: Any) -> Optional[Dict[str, Any]]:
    """A record read for an entity whose name differs from the fund's only by legal form or series letter ("Oakmere Fund
    I Ltd" for "Oakmere Fund I LP"): a different entity may be organized elsewhere, so it settles nothing. It keeps
    the place it names as text, and its `in_us` is None so `decide` turns it into a conflict."""
    if record is None:
        return None
    return dict(record, in_us=None, lookalike=True,
                **{"from": "%s for \"%s\", %s" % (record["from"], str(other_name or "").strip(), LOOKALIKE_NOTE)})


def _strict_matches(funds: List[Dict[str, Any]], prior: List[Dict[str, Any]]) -> List[Optional[int]]:
    """Per Carta fund, in order: the index of its fund in `prior` by private fund ID, else by a strict name (`_adv_pass`);
    None for a fund the filing does not clearly hold. The match fund domicile and the Q10 type use."""
    return [index for index, _ in match_prior_funds(funds, prior, same_name=sec.same_fund_strict, strict=True)]


def _adv_pass(funds: List[Dict[str, Any]], read: Optional[Dict[str, Any]]):
    """One pass over the Form ADV read: per Carta fund, in order, `(own, lookalikes)`. `own` is what the filing says
    about the fund, matched by private fund ID (805-...) and else by a name that is the same after
    `sec.normalize_fund(strict=True)` (the same legal form and series letter, never a part of a name, so "Alder Fund I"
    is not "Alder Fund I Feeder" or "Alder Fund I Ltd"; an unclear match is left unmatched: `match_prior_funds`).
    `lookalikes` is a look-alike record (`_lookalike`) for the filing's fund whose name matches only once the legal form
    and series letter are ignored, for a fund `own` did not match. Both are None for a fund absent from the filing, and
    for a filing `domicile_funds` gives no funds of."""
    prior = domicile_funds(read)
    if not prior:
        return [None] * len(funds), [None] * len(funds)
    origin = adv_filing_origin(read)
    own, looks = [], []  # type: List[Optional[Dict[str, Any]]], List[Optional[Dict[str, Any]]]
    loose_matches = match_prior_funds(funds, prior, same_name=lambda a, b: a == b)
    for index, (loose, _) in zip(_strict_matches(funds, prior), loose_matches):
        if index is not None:
            q2 = prior[index].get("q2") or {}
            own.append(_record(SOURCE_ADV, place_from_filing(q2.get("state"), q2.get("country")), origin))
            looks.append(None)
            continue
        own.append(None)
        if loose is None:
            looks.append(None)
            continue
        q2 = prior[loose].get("q2") or {}
        looks.append(_lookalike(_record(SOURCE_ADV, place_from_filing(q2.get("state"), q2.get("country")), origin),
                                prior[loose].get("name")))
    return own, looks


def adv_evidence(funds: List[Dict[str, Any]], read: Optional[Dict[str, Any]]) -> List[Optional[Dict[str, Any]]]:
    """Per Carta fund, in order: what the Form ADV read says about it (`_adv_pass`)."""
    return _adv_pass(funds, read)[0]


def adv_fund_types(funds: List[Dict[str, Any]], read: Optional[Dict[str, Any]]) -> List[Optional[Dict[str, str]]]:
    """Per Carta fund, in order: the Q10 type its own fund in the Form ADV read gives, as `{"type", "from"}` (`from` names
    the filing, `adv_filing_origin`); None for a fund the filing does not hold or gives no readable type for."""
    prior = domicile_funds(read)
    if not prior:
        return [None] * len(funds)
    origin = adv_filing_origin(read)
    return [{"type": prior[i]["q10"], "from": origin} if i is not None and prior[i].get("q10") else None
            for i in _strict_matches(funds, prior)]


def _formd_entities(funds: List[Dict[str, Any]], read: Optional[Dict[str, Any]]) -> List[Tuple[str, List[Dict[str, Any]]]]:
    """Per Carta fund, in order: (its strict name, the newest filing of each EDGAR entity whose name is the fund's name
    apart from legal form and series letter), only when the fund's name is `sec.distinctive_name` (an unrelated issuer
    can carry "Growth Fund II")."""
    records = {}  # type: Dict[str, Dict[str, Any]]
    for item in (read or {}).get("funds") or []:
        records[str(item.get("name") or "")] = item
    out = []  # type: List[Tuple[str, List[Dict[str, Any]]]]
    for fund in funds:
        name = str(fund.get("fund_name") or "")
        key = sec.normalize_fund(name)
        newest = {}  # type: Dict[str, Dict[str, Any]]
        for entity in (records.get(name) or {}).get("entities") or []:
            if sec.distinctive_name(key) and sec.normalize_fund(str(entity.get("name") or "")) == key:
                cik = str(entity.get("cik") or "")
                if cik not in newest or str(entity.get("filed") or "") > str(newest[cik].get("filed") or ""):
                    newest[cik] = entity
        out.append((sec.normalize_fund(name, strict=True), list(newest.values())))
    return out


def _formd_record(entity: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    origin = "SEC Form D filed %s (accession %s)" % (entity.get("filed") or "unknown date", entity.get("accession") or "unknown")
    return _record(SOURCE_FORMD, place_from_edgar(entity.get("code")), origin)


def _same_entity_name(entity: Dict[str, Any], strict_name: str) -> bool:
    return sec.same_fund_strict(sec.normalize_fund(str(entity.get("name") or ""), strict=True), strict_name)


def _formd_pass(funds: List[Dict[str, Any]], read: Optional[Dict[str, Any]]):
    """One pass over the Form D read: per Carta fund, in order, `(own, lookalikes)`. `own` is what the fund's own Form D
    says: only an entity whose name is the fund's name with the same words, series letter and legal form counts
    (`sec.same_fund_strict`; never a part of a name), and only when that name is `sec.distinctive_name`. The newest
    filing of each entity is used, and a name that belongs to entities with different answers gives None. `lookalikes`
    holds a look-alike record (`_lookalike`) for each EDGAR entity whose name matches only once the legal form and
    series letter are ignored; a fund with an entity of its own name has none."""
    own, looks = [], []  # type: List[Optional[Dict[str, Any]]], List[List[Dict[str, Any]]]
    for strict_name, entities in _formd_entities(funds, read):
        same = [e for e in entities if _same_entity_name(e, strict_name)]
        found = [(r, e) for e in same for r in [_formd_record(e)] if r is not None]
        answers = {(r["value"], r["in_us"]) for r, _ in found}
        own.append(found[0][0] if len(answers) == 1 else None)
        if same:
            looks.append([])
        else:
            made = [_lookalike(_formd_record(e), e.get("name")) for e in entities]
            looks.append([r for r in made if r is not None])
    return own, looks


def formd_evidence(funds: List[Dict[str, Any]], read: Optional[Dict[str, Any]]) -> List[Optional[Dict[str, Any]]]:
    """Per Carta fund, in order: what the fund's own Form D says (`_formd_pass`)."""
    return _formd_pass(funds, read)[0]


def warehouse_evidence(funds: List[Dict[str, Any]], rows: Optional[List[Dict[str, Any]]]) -> List[List[Dict[str, Any]]]:
    """Per Carta fund, in order: the records Query 9 gives. The incorporation country is a record when it is not blank.
    The domicile country is one only when it names a place outside the US: it defaults to the US, so a US or blank value
    settles nothing."""
    by_uuid = {str(r.get("fund_uuid")): r for r in rows or [] if r.get("fund_uuid")}
    out = []  # type: List[List[Dict[str, Any]]]
    for fund in funds:
        row = by_uuid.get(str(fund.get("fund_uuid"))) or {}
        records = [_record(SOURCE_WAREHOUSE_INCORPORATION, place_from_warehouse(row.get("fund_incorporation_country")),
                           "Carta's incorporation address")]
        domicile = place_from_warehouse(row.get("fund_domicile_country"))
        if domicile is not None and domicile["in_us"] is False:
            records.append(_record(SOURCE_WAREHOUSE_DOMICILE, domicile, "Carta's fund terms"))
        out.append([r for r in records if r is not None])
    return out


def hint_record(reasons: List[str]) -> Optional[Dict[str, Any]]:
    """The name, currency and structure hint as a record, when it flags the fund. No reason is no record: the US is the
    assumption, not evidence."""
    if not reasons:
        return None
    return {"source": SOURCE_HINT, "value": None, "in_us": False, "from": "; ".join(reasons)}


def collect(funds: List[Dict[str, Any]], reasons: List[List[str]], prior_read: Optional[Dict[str, Any]] = None,
            form_d_read: Optional[Dict[str, Any]] = None,
            warehouse_rows: Optional[List[Dict[str, Any]]] = None) -> List[List[Dict[str, Any]]]:
    """Per fund, every record from every source, in precedence order.

    `reasons` are a fund's reasons to guess it is outside the US (a name marker, the reporting currency, the legal
    structure); each names a place, so the hint is a record only when it flags the fund. A look-alike record (a filing
    entity that differs only in legal form or series letter) is kept only when no record for the fund's own name
    exists: beside a real record it is another entity's answer and would only add noise."""
    adv, adv_looks = _adv_pass(funds, prior_read)
    formd, formd_looks = _formd_pass(funds, form_d_read)
    warehouse = warehouse_evidence(funds, warehouse_rows)
    out = []  # type: List[List[Dict[str, Any]]]
    for i in range(len(funds)):
        named = warehouse[i] + [r for r in (adv[i], formd[i]) if r is not None]
        if not named:
            named = [r for r in [adv_looks[i]] + formd_looks[i] if r is not None]
        hint = hint_record(reasons[i])
        records = named + ([hint] if hint is not None else [])
        records.sort(key=lambda r: DOMICILE_PRECEDENCE.index(r["source"]))
        out.append(records)
    return out


# -- the decision -------------------------------------------------------------------

def decide(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """One fund's state (`SETTLED`, `CONFLICT`, `HINT_ONLY`, `UNMATCHED`), the winning record and every record.

    The hint counts only when it says outside the US, and only against a record that says inside. Records that name a
    place and agree settle the fund; the first by precedence is the answer, except that a US answer without a state
    takes the state of a lower record that agrees. A record whose text is not a known place, beside any other record,
    is a conflict: the text may say something else."""
    named = [r for r in records if r["source"] != SOURCE_HINT]
    hint = next((r for r in records if r["source"] == SOURCE_HINT), None)
    known = [r for r in named if r["in_us"] is not None]
    unknown = [r for r in named if r["in_us"] is None]
    if not named:
        return {"status": HINT_ONLY if hint else UNMATCHED, "winner": hint, "records": records}
    if not known:
        return {"status": CONFLICT, "winner": None, "records": records}
    sides = {r["in_us"] for r in known} | ({False} if hint else set())
    specific = {r["value"] for r in known if r["value"] != UNITED_STATES}  # two different states or countries disagree
    if len(sides) > 1 or len(specific) > 1 or unknown:
        return {"status": CONFLICT, "winner": known[0], "records": records}
    winner = known[0]
    if winner["in_us"] and winner["value"] == UNITED_STATES:
        deeper = next((r for r in known if r["value"] != UNITED_STATES), None)
        if deeper:
            winner = dict(winner, value=deeper["value"], source=deeper["source"], **{"from": deeper["from"]})
    return {"status": SETTLED, "winner": winner, "records": records}


def says(record: Dict[str, Any]) -> str:
    """One record in a sentence part: `Form ADV Annual Amendment filed 2025-03-26 says Cayman Islands`; the hint's text stands alone."""
    if record["source"] == SOURCE_HINT:
        return record["from"]
    return "%s says %s" % (record["from"], record["value"])


def conflict_text(decision: Dict[str, Any]) -> str:
    return "; ".join(says(r) for r in decision["records"])


def has_own_record(decision: Dict[str, Any]) -> bool:
    """A record for the fund's own name: not the hint and not a look-alike."""
    return any(r["source"] != SOURCE_HINT and not r.get("lookalike") for r in decision["records"])


def needs_form_d(decision: Dict[str, Any]) -> bool:
    """A fund no record settled and none of whose records is for its own name: only these are looked up on EDGAR. A fund
    whose records disagree already has an answer to ask about; one whose only record is a look-alike ("Fund I Ltd" for
    "Fund I LP") is still looked up, because its own Form D entity may settle it."""
    return decision["status"] in (HINT_ONLY, UNMATCHED) or not has_own_record(decision)


def source_counts(decisions: List[Dict[str, Any]]) -> Dict[str, int]:
    """How many settled funds each source answered, labelled for the user, in precedence order."""
    counts = {}  # type: Dict[str, int]
    for d in decisions:
        if d["status"] == SETTLED:
            label = SOURCE_LABELS[d["winner"]["source"]]
            counts[label] = counts.get(label, 0) + 1
    order = [SOURCE_LABELS[s] for s in DOMICILE_PRECEDENCE]
    return {label: counts[label] for label in order if label in counts}


def source_counts_text(decisions: List[Dict[str, Any]]) -> str:
    """`source_counts` as one line, `From the Form ADV filing: 9; From the SEC Form D filing: 2`; empty when no fund is
    settled. Both commands print this, and SKILL.md builds the user's sentence from it."""
    return "; ".join("%s: %d" % item for item in source_counts(decisions).items())


def fund_fields(decision: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The fields a settled fund takes in the data file; None for any other state."""
    if decision["status"] != SETTLED:
        return None
    w = decision["winner"]
    return {"organized_outside_us": not w["in_us"], "domicile_source": w["source"], "domicile_value": w["value"],
            "domicile_from": w["from"]}
