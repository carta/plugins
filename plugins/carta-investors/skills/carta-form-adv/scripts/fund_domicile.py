# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Where each fund is organized (its state or country): what each source says and the one answer the filing uses.

No network and no file access: `build_form_adv_data.py` hands this module what the other scripts read (the Form ADV
`prior_filing.py` read, the EDGAR Form D read `form_d_lookup.py search` wrote, the optional Query 9 and 10 rows). A Form ADV read
settles a fund's domicile whichever filing it is (an `ok` read (last year's annual or an other-than-annual amendment) or a filing dated after the reporting date (`filing_use` `current_season`): `prior_filing.domicile_funds`), and each record names the filing's type and date.

A fund's evidence is a list of records `{source, value, in_us, from}`:
`source` is a tag of `schedule_d_answers.DOMICILE_PRECEDENCE`, `value` is a US state, a US territory or a country name,
`in_us` is True, False or None (the text is not a place this module knows, so it is never read as the US), and `from`
says which filing or record it came from. `decide` turns a fund's records into one of four states:

    settled      the sources that name a place agree: the first by precedence is the answer, used without asking
    conflict     two sources disagree (inside against outside the US, or two different countries), or one gave
                 text that is not a known place: use the best evidence and flag it for review
    hint         only the name, currency or structure hint says outside the US: suggest offshore
    unmatched    no evidence: suggest US without inferring a state

The one mapping from a text to a place is `normalize_country` (a country field) and `normalize_state` (a state field);
a US territory is the US, and an unknown text is never the US.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

import sec_adviser_lookup as sec
from data_checks import funds_without_data
from own_funds import name_role_words
from prior_filing import DEFAULT_TYPE_LABEL, MATCH_ID, TYPE_LABELS, domicile_funds, match_prior_funds, to_number
from schedule_d_answers import (DOMICILE_PRECEDENCE, SOURCE_ADV, SOURCE_FORMD, SOURCE_HINT, SOURCE_LABELS,
                                SOURCE_WAREHOUSE_DOMICILE, SOURCE_WAREHOUSE_INCORPORATION, FORM_D_FILE_NUMBER, source_suggestion)

SETTLED = "settled"
CONFLICT = "conflict"
HINT_ONLY = "hint"
UNMATCHED = "unmatched"

# -- places ----------------------------------------------------------------------

# The place tables (US_PLACES, COUNTRY_ROWS) live in `sec_adviser_lookup`, which also reads them to tell a place from a
# company tag in a fund name.
US_PLACES = sec.US_PLACES
# The territories' ISO codes are also read in a country field (PR, GU, VI, AS, MP and the three-letter forms).
_US_TERRITORY_CODES = {"PR": "PR", "PRI": "PR", "GU": "GU", "GUM": "GU", "VI": "VI", "VIR": "VI", "AS": "AS",
                       "ASM": "AS", "MP": "MP", "MNP": "MP"}
UNITED_STATES = "United States"
_US_COUNTRY_NAMES = sec.US_COUNTRY_NAMES
# A name that is both a US state and a country (or a bare "Virgin Islands", which can be the British islands): in a
# country field it says nothing, so it is unknown rather than guessed. In a state field it is the state.
_AMBIGUOUS_COUNTRY_TEXT = {"georgia", "virgin islands"}

# A bare "Georgia" is left to `_AMBIGUOUS_COUNTRY_TEXT`; the table's Georgia answers to its codes (GE, GEO) only.
_COUNTRY_NAME_ONLY_BY_CODE = {"Georgia"}

# EDGAR's own codes for the jurisdiction of a Form D issuer. A US state is its USPS code; these are the other places the
# skill reads. The value is the country's ISO alpha-2 code, so `normalize_country` holds every name. A code not listed
# here is unknown, flagged for review, never read as the US.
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
    for alpha2, alpha3, name, aliases in sec.COUNTRY_ROWS:
        names = [name] + aliases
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


INVESTOR_COUNTRY_REFUSAL = "Pick a country from the list."

# The ISO 3166-1 countries and territories that `sec_adviser_lookup.COUNTRY_TABLE` (fund domiciles, which drives adviser-name
# matching) leaves out, so every country can be an investor's country. None of them is the US or a US territory.
OTHER_ISO_COUNTRIES = (
    "Afghanistan", "Aland Islands", "Algeria", "Angola", "Antarctica", "Benin", "Bhutan", "Bolivia",
    "Bonaire, Sint Eustatius and Saba", "Botswana", "Bouvet Island", "British Indian Ocean Territory", "Brunei",
    "Burkina Faso", "Burundi", "Cambodia", "Cameroon", "Cape Verde", "Central African Republic", "Chad",
    "Christmas Island", "Cocos (Keeling) Islands", "Comoros", "Cook Islands", "Cote d'Ivoire", "Cuba",
    "Democratic Republic of the Congo", "Djibouti", "Dominica", "Ecuador", "El Salvador", "Equatorial Guinea",
    "Eritrea", "Eswatini", "Ethiopia", "Falkland Islands", "Faroe Islands", "French Guiana", "French Polynesia",
    "French Southern Territories", "Gabon", "Gambia", "Greenland", "Grenada", "Guadeloupe", "Guatemala", "Guinea",
    "Guinea-Bissau", "Guyana", "Haiti", "Heard Island and McDonald Islands", "Honduras", "Iran", "Iraq", "Jordan",
    "Kiribati", "Kyrgyzstan", "Laos", "Lebanon", "Lesotho", "Liberia", "Libya", "Madagascar", "Malawi", "Maldives",
    "Mali", "Martinique", "Mauritania", "Mayotte", "Micronesia", "Mongolia", "Montserrat", "Mozambique", "Myanmar",
    "Namibia", "Nauru", "Nepal", "New Caledonia", "Nicaragua", "Niger", "Niue", "Norfolk Island", "North Korea",
    "Palau", "Palestine", "Papua New Guinea", "Paraguay", "Pitcairn Islands", "Republic of the Congo", "Reunion",
    "Rwanda", "Saint Barthelemy", "Saint Helena", "Saint Kitts and Nevis", "Saint Martin",
    "Saint Pierre and Miquelon", "Sao Tome and Principe", "Senegal", "Sierra Leone", "Sint Maarten",
    "Solomon Islands", "Somalia", "South Georgia and the South Sandwich Islands", "South Sudan", "Sudan", "Suriname",
    "Svalbard and Jan Mayen", "Syria", "Tajikistan", "Tanzania", "Timor-Leste", "Togo", "Tokelau", "Tonga",
    "Trinidad and Tobago", "Tunisia", "Turkmenistan", "Tuvalu", "Uganda", "Uzbekistan", "Vanuatu", "Vatican City",
    "Venezuela", "Wallis and Futuna", "Western Sahara", "Yemen", "Zambia", "Zimbabwe",
)


def investor_countries() -> List[Dict[str, Any]]:
    """The countries an investor's country can be set to: the United States first, then every other ISO 3166-1 country
    (the table's and `OTHER_ISO_COUNTRIES`) and the US territories A-Z. `in_us` says whether the place counts as the US in
    the look-through: the United States and its territories do, no other country does."""
    names = ({name for _, _, name, _ in sec.COUNTRY_ROWS} | set(OTHER_ISO_COUNTRIES)
             | {US_PLACES[code] for code in set(_US_TERRITORY_CODES.values())}) - {UNITED_STATES}
    return [{"name": name, "in_us": bool((normalize_country(name) or {}).get("in_us"))}
            for name in [UNITED_STATES] + sorted(names, key=str.casefold)]


def investor_country(text: Any) -> Optional[str]:
    """The listed country a typed text names (any case), else None."""
    key = str(text or "").strip().casefold()
    return next((c["name"] for c in investor_countries() if c["name"].casefold() == key), None) if key else None


_COUNTRY_SMALL_WORDS = {"and", "of", "the"}

# Where an LP record's country text sits in the data file: the lists of rows and the fields of a row that hold it.
_INVESTOR_COUNTRY_LISTS = ("lp_detail", "lp_detail_left_out", "lp_records", "lp_records_left_out", "lp_left_out_investors")
_INVESTOR_COUNTRY_FIELDS = ("partner_country", "firm_partner_country")


def title_case_country(text: Any) -> Any:
    """A country text as the guide and the Excel file show it: a listed country by its listed name, any other text in
    title case word by word ("channel islands" is "Channel Islands"; "and", "of" and "the" are never a code: lower case
    inside a name, capitalised first, even in an all-capitals entry; any other word whose letters are at most three
    capitals, such as "UK", "U.S.A.", "ST." or "(US)", stays as written, whatever punctuation surrounds the letters). Anything that is not text is returned as it is."""
    if not isinstance(text, str) or not text.strip():
        return text
    listed = investor_country(text)
    if listed:
        return listed
    words = []
    for i, word in enumerate(text.split()):
        letters = "".join(ch for ch in word if ch.isalpha())
        if letters and len(letters) <= 3 and letters.isupper() and word.lower() not in _COUNTRY_SMALL_WORDS:
            words.append(word)
        elif i and word.lower() in _COUNTRY_SMALL_WORDS:
            words.append(word.lower())
        else:
            words.append("-".join(part[:1].upper() + part[1:].lower() for part in word.split("-")))
    return " ".join(words)


def title_case_investor_countries(data: Dict[str, Any]) -> None:
    """Puts every investor country of the data file in `title_case_country`'s form, in place. The one place the rule
    runs: the guide and the Excel file both call it before they read a country."""
    for name in _INVESTOR_COUNTRY_LISTS:
        for row in data.get(name) or []:
            for field in _INVESTOR_COUNTRY_FIELDS:
                if field in row:
                    row[field] = title_case_country(row[field])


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


def _strict_pairs(funds: List[Dict[str, Any]], prior: List[Dict[str, Any]]) -> List[Tuple[Optional[int], Optional[str]]]:
    """Per Carta fund, in order: (index, how) of its fund in `prior` by private fund ID, else by a strict name. The match
    domicile, the Q10 type and the private fund ID use."""
    return match_prior_funds(funds, prior, same_name=sec.same_fund_strict, strict=True)


def _strict_matches(funds: List[Dict[str, Any]], prior: List[Dict[str, Any]]) -> List[Optional[int]]:
    """Per Carta fund, in order: the index of its fund in `prior` by private fund ID, else by a strict name (`_adv_pass`);
    None for a fund the filing does not clearly hold. The match fund domicile and the Q10 type use."""
    return [index for index, _ in _strict_pairs(funds, prior)]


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


def _without_master(name: Any) -> str:
    """A fund's loose name (`sec.normalize_fund`) without the word "master"; a feeder, blocker or parallel word stays."""
    return " ".join(t for t in sec.normalize_fund(str(name or "")).split() if t != "master")


def _master_twins(funds: List[Dict[str, Any]], prior: List[Dict[str, Any]],
                  pairs: List[Tuple[Optional[int], Optional[str]]]) -> Dict[int, int]:
    """Carta fund index -> index in `prior` of the master whose private fund ID that fund probably holds. A filing fund
    that is a master (its own name or its Carta fund's carries "master") is paired with a Carta fund that has no data
    (`funds_without_data`); the twin is the one other Carta fund with data and no filing fund of its own whose
    name is the empty master's apart from the word "master" and that carries no role word (feeder, blocker, parallel). A twin
    claimed by two masters, or a master with no single twin, gives nothing."""
    empty = {f.get("fund_uuid") for f in funds_without_data(funds)}
    claims = {}  # type: Dict[int, List[int]]
    for m, (index, _) in enumerate(pairs):
        if index is None or funds[m].get("fund_uuid") not in empty:
            continue
        if "master" not in name_role_words(funds[m].get("fund_name")) + name_role_words(prior[index].get("name")):
            continue
        base = _without_master(funds[m].get("fund_name"))
        twins = [t for t, other in enumerate(funds)
                 if t != m and pairs[t][0] is None and other.get("fund_uuid") not in empty
                 and not name_role_words(other.get("fund_name"))
                 and sec.normalize_fund(str(other.get("fund_name") or "")) == base]
        if len(twins) == 1:
            claims.setdefault(twins[0], []).append(index)
    return {t: found[0] for t, found in claims.items() if len(found) == 1}


def adv_fund_ids(funds: List[Dict[str, Any]], read: Optional[Dict[str, Any]]) -> List[Optional[Dict[str, Any]]]:
    """Per Carta fund, in order: the private fund ID its fund in the Form ADV read gives, as a `source_suggestion`; None
    for a fund the filing does not hold or gives no ID for. The match is by private fund ID, else a strict name (the same
    legal form and series letter, `_strict_pairs`): another legal form or a feeder is another entity with an ID of its own.
    An ID is a characteristic of the fund, so the filing's date does not matter.

    A fund the filing does not hold may get its master's ID (`_master_twins`): the suggestion then carries `master_twin`
    true and the master's `gross_assets` in the filing (a number, 0 when the filing prints zero, None when the read has no Q11;
    the Actions row leaves the amount out for both)."""
    prior = domicile_funds(read)
    if not prior:
        return [None] * len(funds)
    origin = adv_filing_origin(read)
    pairs = _strict_pairs(funds, prior)
    twins = _master_twins(funds, prior, pairs)
    out = []  # type: List[Optional[Dict[str, Any]]]
    for n, (index, how) in enumerate(pairs):
        found = prior[index].get("fund_id") if index is not None else None
        if found:
            out.append(source_suggestion(found, SOURCE_ADV, origin, str(prior[index].get("name") or "").strip(), how != MATCH_ID))
        elif n in twins and prior[twins[n]].get("fund_id"):
            master = prior[twins[n]]
            out.append(dict(source_suggestion(master["fund_id"], SOURCE_ADV, origin, str(master.get("name") or "").strip(), False),
                            master_twin=True, gross_assets=to_number(master.get("q11"))))
        else:
            out.append(None)
    return out


def _formd_entities(funds: List[Dict[str, Any]], read: Optional[Dict[str, Any]]):
    """Per Carta fund, in order: (its strict name, the newest filing of each EDGAR entity whose name is the fund's name
    apart from legal form and series letter, every filing of those entities by cik), only when the fund's name is
    `sec.distinctive_name` (an unrelated issuer can carry "Growth Fund II")."""
    records = {}  # type: Dict[str, Dict[str, Any]]
    for item in (read or {}).get("funds") or []:
        records[str(item.get("name") or "")] = item
    out = []
    for fund in funds:
        name = str(fund.get("fund_name") or "")
        key = sec.normalize_fund(name)
        newest = {}  # type: Dict[str, Dict[str, Any]]
        filings = {}  # type: Dict[str, List[Dict[str, Any]]]
        for entity in (records.get(name) or {}).get("entities") or []:
            if sec.distinctive_name(key) and sec.normalize_fund(str(entity.get("name") or "")) == key:
                cik = str(entity.get("cik") or "")
                filings.setdefault(cik, []).append(entity)
                if cik not in newest or str(entity.get("filed") or "") > str(newest[cik].get("filed") or ""):
                    newest[cik] = entity
        out.append((sec.normalize_fund(name, strict=True), list(newest.values()), filings))
    return out


def _tag_clash(funds: List[Dict[str, Any]]) -> List[bool]:
    """Per Carta fund, in order: True when its name reads the same as another fund's once a company tag is dropped
    (`sec.tag_alike_keys`): no Form D record is the fund's own then."""
    alike = sec.tag_alike_keys(str(fund.get("fund_name") or "") for fund in funds)
    return [sec.normalize_fund(str(fund.get("fund_name") or "")) in alike for fund in funds]


def _formd_origin(entity: Dict[str, Any]) -> str:
    return "SEC Form D filed %s (accession %s)" % (entity.get("filed") or "unknown date", entity.get("accession") or "unknown")


def _formd_record(entity: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    return _record(SOURCE_FORMD, place_from_edgar(entity.get("code")), _formd_origin(entity))


def _same_entity_name(entity: Dict[str, Any], strict_name: str) -> bool:
    return sec.same_fund_strict(sec.normalize_fund(str(entity.get("name") or ""), strict=True), strict_name)


def _formd_pass(funds: List[Dict[str, Any]], read: Optional[Dict[str, Any]]):
    """One pass over the Form D read: per Carta fund, in order, `(own, lookalikes)`. `own` is what the fund's own Form D
    says: only an entity whose name is the fund's name with the same words, series letter and legal form counts
    (`sec.same_fund_strict`; never a part of a name), and only when that name is `sec.distinctive_name`. The newest
    filing of each entity is used, and a name that belongs to entities with different answers gives None. `lookalikes`
    holds a look-alike record (`_lookalike`) for each EDGAR entity whose name matches only once the legal form and
    series letter are ignored; a fund with an entity of its own name has none. Dropping a company tag
    (`sec.drop_company_tag`) never lets one Carta fund take a record another Carta fund could take too: funds that read
    the same loosely (`sec.normalize_fund` without `strict`) while one of them carries a tag are None and empty, however
    the tag was told from a word that names a vehicle."""
    own, looks = [], []  # type: List[Optional[Dict[str, Any]]], List[List[Dict[str, Any]]]
    for (strict_name, entities, _), clash in zip(_formd_entities(funds, read), _tag_clash(funds)):
        if clash:
            own.append(None)
            looks.append([])
            continue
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


def _own_formd_filings(funds: List[Dict[str, Any]], read: Optional[Dict[str, Any]]) -> List[Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]]:
    """Per Carta fund, in order: (the newest filing of each EDGAR entity that is the fund's own, every filing of those
    entities), chosen as `_formd_pass` chooses the fund's own entities; two empty lists for a fund with none."""
    out = []
    for (strict_name, newest, filings), clash in zip(_formd_entities(funds, read), _tag_clash(funds)):
        own = [] if clash else [e for e in newest if _same_entity_name(e, strict_name)]
        out.append((own, [f for e in own for f in filings[str(e.get("cik") or "")]]))
    return out


def formd_facts(funds: List[Dict[str, Any]], read: Optional[Dict[str, Any]]) -> List[Dict[str, Dict[str, Any]]]:
    """Per Carta fund, in order: `{"file_number": suggestion, "exemption": suggestion}` from the fund's own Form D entities
    (`source_suggestion`; a key is absent when EDGAR gives no clear value). The file number needs every filing of those
    entities to carry the same valid number (amendments share one). The exemption comes from each entity's newest filing and
    needs exactly one of 3(c)(1) and 3(c)(7), the same one across entities; a filing naming both or neither gives none.
    A filing's number is the one `form_d_lookup.parse_hits` read for the entity, which for a filing whose file numbers do not
    line up with its entities is the filing's first: the Verify row asks the filer to check it."""
    out = []  # type: List[Dict[str, Dict[str, Any]]]
    for own, filings in _own_formd_filings(funds, read):
        found = {}  # type: Dict[str, Dict[str, Any]]
        newest = max(own, key=lambda e: str(e.get("filed") or ""), default=None)
        numbers = {n if FORM_D_FILE_NUMBER.fullmatch(n or "") else None for n in (f.get("file_number") for f in filings)}
        if newest is not None and len(numbers) == 1 and None not in numbers:
            found["file_number"] = source_suggestion(newest["file_number"], SOURCE_FORMD, _formd_origin(newest),
                                                     str(newest.get("name") or "").strip(), False)
        named = {tuple(e.get("exemptions") or ()) for e in own}
        if newest is not None and len(named) == 1 and len(next(iter(named))) == 1:
            found["exemption"] = source_suggestion(next(iter(named))[0], SOURCE_FORMD, _formd_origin(newest),
                                                   str(newest.get("name") or "").strip(), False)
        out.append(found)
    return out


def warehouse_evidence(funds: List[Dict[str, Any]], rows: Optional[List[Dict[str, Any]]]) -> List[List[Dict[str, Any]]]:
    """Per Carta fund, in order: the records Queries 9 and 10 give. The two queries each return one country column, so a
    fund's rows from both are joined. The incorporation country is a record when it is not blank. The domicile country
    is one only when it names a place outside the US: it defaults to the US, so a US or blank value settles nothing."""
    by_uuid = {}  # type: Dict[str, Dict[str, Any]]
    for r in rows or []:
        if r.get("fund_uuid"):
            by_uuid.setdefault(str(r["fund_uuid"]), {}).update(r)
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
    exists: beside a real record it is another entity's answer and would only add noise. The Form D record counts only for
    a fund no other source gave a record for (`needs_form_d`): the Form D read may hold every fund, but it settles
    where a fund is organized only when nothing else did."""
    adv, adv_looks = _adv_pass(funds, prior_read)
    formd, formd_looks = _formd_pass(funds, form_d_read)
    warehouse = warehouse_evidence(funds, warehouse_rows)
    out = []  # type: List[List[Dict[str, Any]]]
    for i in range(len(funds)):
        named = warehouse[i] + [r for r in (adv[i], formd[i] if not warehouse[i] and adv[i] is None else None) if r is not None]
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
    """A fund whose domicile Form D can settle: no record settled it and none of its records is for its own name. A fund
    whose records disagree already has evidence to review; one whose only record is a look-alike ("Fund I Ltd" for
    "Fund I LP") counts, because its own Form D entity may settle it. These funds come first in the names file."""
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
    """`source_counts` as one line, `Form ADV: 9; SEC Form D: 2`; empty when no fund is
    settled. Both commands print this, and SKILL.md builds the user's sentence from it."""
    return "; ".join("%s: %d" % item for item in source_counts(decisions).items())


def fund_fields(decision: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The fields a settled fund takes in the data file; None for any other state."""
    if decision["status"] != SETTLED:
        return None
    w = decision["winner"]
    return {"organized_outside_us": not w["in_us"], "domicile_source": w["source"], "domicile_value": w["value"],
            "domicile_from": w["from"]}
