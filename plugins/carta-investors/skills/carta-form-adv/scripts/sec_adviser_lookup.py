# /// script
# requires-python = ">=3.9"
# dependencies = ["pypdf"]
# ///
"""Find an investment adviser's own SEC Form ADV filing and read its registration status.

    sec_adviser_lookup.py search --name "<firm name>" --funds <file of Carta funds> [--reporting-date YYYY-MM-DD] [--out FILE] [--other-advisers]
    sec_adviser_lookup.py status --crd <crd number>

`search` sends the firm name to the SEC's public adviser search (api.adviserinfo.sec.gov),
then downloads each active candidate's public Form ADV PDF (reports.adviserinfo.sec.gov) into
memory and reads the private fund names in Schedule D 7.B.(1). It reports a candidate as the
firm only when enough of those names match the firm's own fund names, which stay on this machine.
The SEC site shows only an adviser's latest Form ADV, so the PDF cover also gives that filing's
type (annual or other-than-annual amendment) and date, and `filing_use` says whether it can stand
in for last year's filing relative to `--reporting-date`.

A confirmed firm is counted against the Carta funds that existed at its filing's date (a fund the filing does not
list and whose Carta formation date is later is `funds_formed_after_filing`, neither matched nor missing).
`settled_without_asking` is `settled_without_asking()`'s answer, the one rule for taking the match without asking the
filer. Each Carta fund is in one list: matched, `funds_not_found`, `funds_without_data` (`no_value`: no NAV and no ledger
data at all), `listed_elsewhere` or `funds_formed_after_filing`.
Only with `--other-advisers` (Form ADV's call; Form PF does not pass it, so only the firm name leaves this machine for
it): when more than OTHER_MIN_MISSING of the funds of that date are missing and have data in Carta, and they are at least
OTHER_MIN_SHARE of them, the search sends the sponsor-brand words of those fund names (never a whole fund name) to the
SEC's adviser search, reads the other advisers it returns, and reports in `listed_elsewhere` each one whose latest Form
ADV lists them, with the Carta fund names it lists. The SEC's search matches firm names, not Schedule D fund names.
`status` reads one adviser's live status by CRD number.

The JSON result goes to stdout, and to `--out` when given. Every failure is a plain message
on stderr (a failure that shows the session's proxy refused the host, a "Tunnel connection failed: 403" connect error, adds the marker [sec-unreachable] after "SEC lookup failed:"; DNS failures, timeouts, offline machines and the SEC's own HTTP 403/429 do not): no retry, and no attempt to get around a block.

Exit codes: 0 done (a firm that does not verify is a normal result), 1 the SEC could not be
reached or answered badly on the search itself (a candidate whose own pages fail is listed unverified), 2 unusable input or missing PDF reader, 3 the SEC blocked the request (HTTP 403 or 429).
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Iterable, List, Optional, Tuple

USER_AGENT = "CartaFormADV/1.0"
SEARCH_URL = "https://api.adviserinfo.sec.gov/search/firm?query=%s&hl=true&nrows=10&start=0"
DETAIL_URL = "https://api.adviserinfo.sec.gov/search/firm/%s"
PDF_URL = "https://reports.adviserinfo.sec.gov/reports/ADV/%s/PDF/%s.pdf"

_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_CRD = re.compile(r"^\d{1,9}$")

MIN_INTERVAL = 0.6  # seconds between two requests
MAX_REQUESTS = 60  # per run, counting every request
MAX_CANDIDATES = 10
# How many other advisers `search` names when it confirms one.
MAX_OTHER_ADVISERS = 3
JSON_TIMEOUT = 30
PDF_TIMEOUT = 90
MAX_PDF_BYTES = 80 * 1024 * 1024
MIN_SEC_NAME_CHARS = 4  # a shorter fund name matches too much to count
FUNDS_NEEDED = 2  # matched fund names that confirm a firm
SMALL_FIRM_FUNDS = 3  # a firm with fewer funds needs one distinctive match instead
SETTLE_MIN_FUNDS = 2  # matched Carta funds that settle the match without asking the filer ...
SETTLE_MIN_SHARE = 0.5  # ... or this share of the Carta funds that existed at the filing's date
OTHER_MIN_MISSING = 2  # more funds than this missing from the filing (and with data in Carta) start the other-adviser search; a fund with no NAV and no data has nothing in Carta to reconcile, so it is not searched for
OTHER_MIN_SHARE = 0.2  # ... when they are also at least this share of the funds that existed at the filing's date
OTHER_HANDFUL = 4  # with this many or fewer missing, one listed fund is enough to name another adviser
OTHER_MAX_BRANDS = 3  # sponsor-brand searches
OTHER_MAX_CANDIDATES = 6  # advisers read in that search
OTHER_MAX_REQUESTS = 24  # requests that search may add to the run


# Printed in the failure line only when the failure shows a proxy refused the host (the proxy's CONNECT answer,
# "Tunnel connection failed: 403"). Not for DNS failures, timeouts, an offline machine or the SEC's own HTTP 403/429.
# SKILL.md keys its allow-list steps to this exact text.
UNREACHABLE_MARKER = "[sec-unreachable]"


class LookupFailed(Exception):
    """The SEC could not be reached or answered badly. `blocked` is true for the SEC's HTTP 403 and 429; `unreachable` only when a proxy refused the host."""

    def __init__(self, message: str, blocked: bool = False, unreachable: bool = False):
        super().__init__(message)
        self.blocked = blocked
        self.unreachable = unreachable


class PdfReaderUnavailable(Exception):
    """A local setup failure affects every candidate, even when the SEC returns a valid PDF."""


class BadInput(Exception):
    pass


class CapReached(Exception):
    pass


# -- requests -----------------------------------------------------------------

class SecClient:
    """One request at a time, spaced out, counted against a cap, never retried."""

    def __init__(self, opener=None, sleep=None, clock=None, max_requests: Optional[int] = None, label: str = "the SEC"):
        self.label = label  # who is asked, for the messages
        self._open = opener or urllib.request.urlopen
        self._sleep = sleep or time.sleep
        self._clock = clock or time.monotonic
        self.max_requests = MAX_REQUESTS if max_requests is None else max_requests
        self.count = 0
        self._last = None  # type: Optional[float]

    def get(self, url: str, timeout: int, limit: Optional[int] = None) -> Optional[bytes]:
        """The response body, or None for an HTTP 404. Raises LookupFailed for anything else."""
        if self.count >= self.max_requests:
            raise CapReached()
        if self._last is not None:
            wait = MIN_INTERVAL - (self._clock() - self._last)
            if wait > 0:
                self._sleep(wait)
        self.count += 1
        self._last = self._clock()
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with self._open(request, timeout=timeout) as response:
                body = response.read() if limit is None else response.read(limit + 1)
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            if exc.code in (403, 429):
                raise LookupFailed("%s blocked the request (HTTP %d); not retrying" % (self.label, exc.code), blocked=True)
            raise LookupFailed("%s answered HTTP %d" % (self.label, exc.code))
        except urllib.error.URLError as exc:
            reason = str(getattr(exc, "reason", exc))
            raise LookupFailed("could not reach %s: %s" % (self.label, reason),
                               unreachable=reason.startswith("Tunnel connection failed: 403"))
        except (OSError, ValueError) as exc:  # includes socket timeouts
            raise LookupFailed("could not reach %s: %s" % (self.label, exc))
        if limit is not None and len(body) > limit:
            raise LookupFailed("%s's Form ADV file is larger than %d MB" % (self.label, limit // (1024 * 1024)))
        return body

    def get_json(self, url: str) -> Optional[Any]:
        body = self.get(url, JSON_TIMEOUT)
        if body is None:
            return None
        try:
            return json.loads(body.decode("utf-8"))
        except ValueError:
            raise LookupFailed("the SEC answered something that is not JSON")


# -- firm name variants -------------------------------------------------------

_LEGAL = {"llc", "lp", "llp", "lllp", "inc", "incorporated", "ltd", "limited", "corp", "corporation", "co", "company", "plc", "pllc"}
_GENERIC = {"capital", "partners", "ventures", "venture", "management", "advisors", "advisers", "group", "holdings", "investments", "investment", "investors"}


def _words(name: str) -> List[str]:
    cleaned = name.replace("&", " and ")
    cleaned = re.sub(r"[,;:()\"]", " ", cleaned)
    cleaned = re.sub(r"\b(l\.?\s?l\.?\s?c\.?|l\.?\s?p\.?|l\.?\s?l\.?\s?p\.?)(?=\s|$)", " ", cleaned, flags=re.I)
    cleaned = cleaned.replace(".", "")
    return cleaned.split()


def _core_words(words: List[str]):
    """`(words without legal suffixes, those without generic words such as Capital and Management)`."""
    no_legal = [w for w in words if w.lower() not in _LEGAL] or words
    return no_legal, [w for w in no_legal if w.lower() not in _GENERIC] or no_legal


def firm_core_name(name: str) -> str:
    """The distinctive part of a firm name, normalised like a fund name: "Sample Capital Management LLC" is "sample"."""
    words = _words(name)
    return normalize_fund(" ".join(_core_words(words)[1])) if words else ""


def name_variants(name: str) -> List[str]:
    """Search strings for one firm name, most specific first, without repeats.

    The SEC search takes firm names only and returns nothing for a query with a comma."""
    words = _words(name)
    if not words:
        return []
    no_legal, core = _core_words(words)
    out = []  # type: List[str]

    def add(text: str) -> None:
        text = " ".join(text.split())
        if text and text.lower() not in [v.lower() for v in out]:
            out.append(text)

    add(" ".join(words))
    add(" ".join(no_legal))
    add(" ".join(core))
    add(" ".join(core) + " Management")
    if len(core) > 1:
        add("".join(core))  # "Blue Peak" -> "BluePeak"
    else:
        split = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", core[0])  # "BluePeak" -> "Blue Peak"
        add(split)
    if len(core) > 1 and len(core[0]) >= 3:
        add(core[0])  # first word alone
    return out


# -- places -------------------------------------------------------------------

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

# Any spelling of the United States in a country field.
US_COUNTRY_NAMES = {"us", "u s", "usa", "u s a", "united states", "united states of america", "america",
                     "united states of america usa", "the united states", "the united states of america"}

# ISO 3166-1: alpha-2 | alpha-3 | name | aliases (separated by ;). A country this table lacks is unknown, which is asked
# about and never read as the US.
COUNTRY_TABLE = """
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
# The table parsed once: (alpha-2, alpha-3, name, aliases).
COUNTRY_ROWS = [(a2, a3, name, [x for x in aliases.split(";") if x])
                for a2, a3, name, aliases in (line.split("|") for line in COUNTRY_TABLE.strip().splitlines())]
# Words a fund name adds to say which region, currency or investor class a vehicle is for. A parenthetical that holds one is
# never a company tag.
REGION_WORDS = frozenset({"europe", "european", "asia", "apac", "emea", "latam", "africa", "americas", "global", "international"})
CURRENCY_CODES = frozenset("""USD EUR GBP CAD AUD NZD JPY CHF SEK NOK DKK ISK CNY CNH HKD SGD INR KRW TWD THB MYR IDR PHP VND
    ILS AED SAR QAR KWD BHD OMR TRY ZAR BRL MXN ARS CLP COP PEN UYU PLN CZK HUF RON BGN HRK RUB UAH EGP NGN KES GHS MAD
    TND PKR BDT LKR KZT""".split())
INVESTOR_CLASSES = frozenset({"qp", "te", "erisa", "ti", "qib", "ria"})


# -- fund name matching -------------------------------------------------------

_ROMAN = {"i": "1", "ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "ix": "9",
          "x": "10", "xi": "11", "xii": "12", "xiii": "13", "xiv": "14", "xv": "15"}
# Legal forms that end a fund's name. Domicile matching (`normalize_fund(strict=True)`) keeps and compares them.
LEGAL_FORMS = frozenset({"lp", "llc", "ltd", "llp", "inc", "scsp", "scs", "sarl", "sicav"})
# The forms a US fund carries: a name with none still matches a name with one of these, never one with another form.
_US_LEGAL_FORMS = frozenset({"lp", "llc", "llp", "inc"})
# Forms that exist only outside the US; every one must be a marker in `OFFSHORE_NAME_MARKERS`.
NON_US_LEGAL_FORMS = LEGAL_FORMS - _US_LEGAL_FORMS
# What the loose name drops. A non-US form (SCSp, SCS, SARL, SICAV) is not dropped: it keeps a parallel fund of another
# form from reading as the same fund, which prior-filing, own-fund and Form PF matching rely on.
_FUND_LEGAL = frozenset({"lp", "llc", "ltd", "llp", "inc", "l", "p", "the", "a"})
# "L.P.", "L.L.C.", "S.C.Sp." and "S.a r.l." spelled with full stops read as the form they abbreviate.
_DOTTED_LEGAL = re.compile(r"\b(l\.\s?p|l\.\s?l\.\s?c|l\.\s?l\.\s?p|s\.\s?c\.\s?sp|s\.\s?c\.\s?s|s\.\s?a\.?\s?r\.\s?l)\b\.?")
# Words that name a kind of fund rather than a fund: a match made of these alone proves nothing.
_FUND_GENERIC = {"fund", "funds", "capital", "partners", "ventures", "venture", "growth", "opportunity", "opportunities",
                 "investors", "investment", "investments", "holdings", "series", "spv", "feeder", "parallel", "master",
                 "co", "invest", "offshore", "onshore", "and", "of", "annual", "fund-of-funds"}
# Words a fund name adds to name another vehicle of the same fund.
_VEHICLE_WORDS = {"feeder", "parallel", "offshore", "onshore", "master", "blocker", "co", "invest", "aiv"}


def _fold_words(text: str) -> List[str]:
    """A text as lower-case words: accents, case, "&", dotted legal forms ("L.P.") and punctuation folded."""
    text = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode("ascii").replace("&", " and ")
    text = _DOTTED_LEGAL.sub(lambda m: " %s " % re.sub(r"[^a-z]", "", m.group(1)), text)
    return re.sub(r"[^a-z0-9]+", " ", text).split()


def _place_tables() -> Tuple[frozenset, frozenset]:
    """(phrases, codes) read from the place tables. `phrases` holds every state, country and alias longer than three
    letters as a tuple of words; it keeps a parenthetical wherever it appears. `codes` holds every state and country
    code and every name or alias of three letters or fewer ("us", "usa", "uk"); a code keeps a parenthetical only
    when it is the whole parenthetical ("(TX)")."""
    phrases, codes = set(), set()
    for name in list(US_PLACES.values()) + sorted(US_COUNTRY_NAMES):
        phrases.add(tuple(_fold_words(name)))
    codes.update(c.lower() for c in US_PLACES)
    for alpha2, alpha3, name, aliases in COUNTRY_ROWS:
        codes.update((alpha2.lower(), alpha3.lower()))
        phrases.update(tuple(_fold_words(t)) for t in [name] + aliases)
    short = {p for p in phrases if len(p) == 1 and len(p[0]) <= 3}
    return frozenset(p for p in phrases if p and p not in short), frozenset(codes | {p[0] for p in short})


_PLACE_PHRASES, _PLACE_CODES = _place_tables()
# Codes of three letters or fewer: places, ISO currencies and investor classes. Each keeps a parenthetical only when it is
# the whole parenthetical or written in capitals, so "(Ron Lee)" and "(Acme of Us)" are tags and "(RON)", "(TE)" and
# "(Non-US)" are not.
_SHORT_CODES = _PLACE_CODES | {c.lower() for c in CURRENCY_CODES} | {c for c in INVESTOR_CLASSES if len(c) <= 3}
# A parenthetical at the end of a fund name is a company tag ("Oakmere SPV I, LLC (Acme)") unless it says what the fund
# is: a legal form, a class or series, a vehicle word, a place, a region, a currency, an investor class, a number or a
# single letter.
_TAG_KEEPS = (LEGAL_FORMS | _FUND_LEGAL | _VEHICLE_WORDS | REGION_WORDS | {c for c in INVESTOR_CLASSES if len(c) > 3}
              | {"class", "series"})
_TRAILING_PAREN = re.compile(r"\s*\(([^()]*)\)\s*$")
# ", a series of Oakmere Master LLC": a series is named by what comes before it only when that names one fund.
_SERIES_OF_PARENT = re.compile(r"[\s,]+an?\s+series\s+of\s+[^()]+$", re.I)
# "(FKA Willow SPV II, LLC)", ", f/k/a Birch Fund III, L.P." and " and Subsidiary" name a former name or an affiliate, never
# a different fund, so what they hold (a legal form, a letter, a place) is no reason to keep them.
_FORMER = r"(?:f[./]?k[./]?a\.?|formerly(?:\s+known\s+as)?)"
_FORMER_PAREN = re.compile(r"\s*\(\s*%s\s(?:[^()]|\([^()]*\))*\)\s*$" % _FORMER, re.I)
_FORMER_CLAUSE = re.compile(r"[\s,;]+%s\s[^()]*$" % _FORMER, re.I)
_AND_SUBSIDIARY = re.compile(r"[\s,;]+(?:and|&)\s+subsidiar(?:y|ies)\s*$", re.I)


def _names_place(tokens: List[str]) -> bool:
    if len(tokens) == 1 and tokens[0] in _SHORT_CODES:
        return True
    return any(tuple(tokens[i:i + len(p)]) == p for p in _PLACE_PHRASES for i in range(len(tokens) - len(p) + 1))


def _writes_short_code_in_capitals(inner: str) -> bool:
    return any(len(w) >= 2 and w.isupper() and w.lower() in _SHORT_CODES for w in re.findall(r"[A-Za-z]+", inner))


def _is_company_tag(inner: str) -> bool:
    tokens = _fold_words(inner)
    if not tokens or _names_place(tokens) or _writes_short_code_in_capitals(inner):
        return False
    return not any(t in _TAG_KEEPS or t in _ROMAN or t.isdigit() or len(t) == 1 for t in tokens)


def _names_one_fund(text: str) -> bool:
    """The text, read loosely, has a word that is neither generic nor a number (so "Series 1" and "III" do not)."""
    return distinctive_name(" ".join(_ROMAN.get(t, t) for t in _fold_words(text) if t not in _FUND_LEGAL))


def _trailing_extra(text: str) -> Optional[int]:
    """Where the last thing `drop_company_tag` leaves out starts in `text`, or None when the name ends in none."""
    for clause in (_FORMER_PAREN, _FORMER_CLAUSE, _AND_SUBSIDIARY):
        match = clause.search(text)
        if match and match.start() > 0:
            return match.start()
    match = _TRAILING_PAREN.search(text)
    if match and match.start() > 0 and _is_company_tag(match.group(1)):
        return match.start()
    match = _SERIES_OF_PARENT.search(text)
    if match and match.start() > 0 and _names_one_fund(text[:match.start()]):
        return match.start()
    return None


def drop_company_tag(name: str) -> str:
    """The fund name without what Carta or the filing adds after it that is not part of the fund's name: a company tag
    in parentheses ("Oakmere SPV I, LLC (Acme)" reads "Oakmere SPV I, LLC"), a former name ("(FKA Willow SPV II, LLC)",
    ", f/k/a Birch Fund III, L.P.", "formerly ..."), an "and Subsidiary" / "& Subsidiaries" clause ("Oakmere Fund I,
    Ltd. and Subsidiary"), or a ", a series of <Parent>". The filings and EDGAR carry none of these on the name Carta
    holds, or carry them where Carta does not. A former-name or "and Subsidiary" clause is dropped whatever it holds
    (it never names another fund) only when it ends the name once every later dropped part (a company tag, "and
    Subsidiary") is gone: a parenthetical after it that stays ("Oakmere Fund I (FKA Willow Fund I) (Cayman)") keeps the
    name whole, as does a bare clause inside a parenthesis, and a name that is only that clause is left as it is. A tag that names a place, a
    region, a currency or an investor class, or holds a legal form, a class or series, a vehicle word, a number or a
    single letter ("(Parallel)", "(Singapore)", "(EUR)", "(QP)", "(Class A)", "(Series 2)") names a different entity
    and stays: the places are the tables above. A code of three letters or fewer (a state or country code, a currency,
    TE, QP) keeps a parenthetical only when it is the whole parenthetical or the name writes it in capitals, so "(Ron
    Lee)" and "(Acme of Us)" are tags and "(TX)", "(Non-US)" and "(USD Hedged)" are not. No list names every variant:
    when two Carta funds read the same once these are dropped (`tag_alike_keys`), `fund_domicile._formd_pass` gives neither a Form D
    record, `form_pf_form_d.search` searches for neither, and `prior_filing.match_prior_funds` matches neither. A trailing ", a series of <Parent>" is dropped only
    when the name before it names one fund by itself ("Oakmere Fund III, a series of ..." reads "Oakmere Fund III";
    "Series 1, a series of ..." keeps its parent, so series of different parents stay apart). Every name comparison in
    the skill and the name sent to EDGAR go through this."""
    text = name.strip()
    while True:
        cut = _trailing_extra(text)
        if cut is None:
            return text
        text = text[:cut].rstrip(" ,;-")


def tag_alike_keys(names: Iterable[str]) -> set:
    """The loose keys (`normalize_fund` without `strict`) of fund names that read the same once a company tag is dropped while one of the
    spellings carries a tag. Such a name could belong to either Carta fund, so neither takes a Form D record
    (`fund_domicile._formd_pass`) and neither is searched (`form_pf_form_d.search`)."""
    spelled = {}  # type: Dict[str, set]
    for name in names:
        spelled.setdefault(normalize_fund(name), set()).add(name)
    return {key for key, spellings in spelled.items()
            if len(spellings) > 1 and any(drop_company_tag(n) != n.strip() for n in spellings)}


def count_company_tags(names: List[str]) -> int:
    """How many fund names carry something `drop_company_tag` leaves out."""
    return sum(1 for n in names if drop_company_tag(n) != n.strip())


def normalize_fund(name: str, strict: bool = False) -> str:
    """Case, punctuation, legal forms and roman numerals normalised, so two spellings compare equal.

    The loose form (the default) also drops the forms LP, LLC, Ltd, LLP and Inc and the words "a" and "the", so
    "Oakmere Fund I LP", "Oakmere Fund I Ltd" and "Oakmere Fund I-A" all read "oakmere fund 1": enough to tell which
    adviser a fund belongs to, never enough to say where a fund is organized. It keeps SCSp, SCS, SARL and SICAV, so a
    parallel fund in one of those forms stays apart from its LP. The `strict` form keeps every legal form and a class
    or series letter, and drops only "the"; compare strict names with `same_fund_strict`. Both forms drop a trailing
    company tag first (`drop_company_tag`)."""
    dropped = {"the"} if strict else _FUND_LEGAL
    return " ".join(_ROMAN.get(t, t) for t in _fold_words(drop_company_tag(name)) if t not in dropped)


def _split_legal(strict_name: str) -> Tuple[str, frozenset]:
    tokens = strict_name.split()
    return " ".join(t for t in tokens if t not in LEGAL_FORMS), frozenset(t for t in tokens if t in LEGAL_FORMS)


def same_fund_strict(a: str, b: str) -> bool:
    """Two `normalize_fund(strict=True)` names that name one entity: the same words, class or series letter and legal
    form. A name with no legal form still matches one that carries a US form ("Oakmere Fund I" and "Oakmere Fund I
    LP"), never one that carries another ("Oakmere Fund I Ltd"). "Fund I" is not "Fund I-A", and "Series" is not
    "Series A"."""
    core_a, legal_a = _split_legal(a)
    core_b, legal_b = _split_legal(b)
    if core_a != core_b or not core_a:
        return False
    return legal_a == legal_b or (not legal_a and legal_b <= _US_LEGAL_FORMS) or (not legal_b and legal_a <= _US_LEGAL_FORMS)


def _contains(haystack: str, needle: str) -> bool:
    return (" " + needle + " ") in (" " + haystack + " ")


def _distinctive(normalized: str) -> bool:
    return any(t not in _FUND_GENERIC and not t.isdigit() for t in normalized.split())


def distinctive_name(normalized: str) -> bool:
    """A normalised fund name long enough and specific enough to identify one fund: at least MIN_SEC_NAME_CHARS
    characters and a word that is neither generic nor a number."""
    return len(normalized) >= MIN_SEC_NAME_CHARS and _distinctive(normalized)


def same_spaceless(a: str, b: str) -> bool:
    """Two normalised names equal once spaces are removed ("4d 1" and "4d1")."""
    return a.replace(" ", "") == b.replace(" ", "")


def _same_fund(a: str, b: str) -> bool:
    """Two normalised names that name the same fund: equal, equal once spaces are removed ("4d 1" and "4d1"), or the
    longer is the shorter plus vehicle words only, with the same numbers."""
    short, long_ = (a, b) if len(a) <= len(b) else (b, a)
    if short == long_ or same_spaceless(short, long_):
        return True
    if not _contains(long_, short):
        return False
    short_tokens, long_tokens = short.split(), long_.split()
    same_numbers = {t for t in short_tokens if t.isdigit()} == {t for t in long_tokens if t.isdigit()}
    return same_numbers and all(t in short_tokens or t in _VEHICLE_WORDS for t in long_tokens)


def _carta_keys(carta_names: List[str]) -> List[str]:
    """The Carta fund names as `normalize_fund` spells them, without names under MIN_SEC_NAME_CHARS, which match too much."""
    return [c for c in (normalize_fund(n) for n in carta_names) if len(c) >= MIN_SEC_NAME_CHARS]


def match_funds(sec_names: List[str], carta_names: List[str]) -> List[str]:
    """The SEC fund names that name the same fund as one of the Carta fund names.

    "Zephyr Ridge Fund I" matches "Zephyr Ridge Fund I, L.P. (Feeder)" (only a vehicle word is added) but not
    "Zephyr Ridge Fund" or "Zephyr Ridge Fund II", so a look-alike firm whose funds share this firm's stem is not matched.
    Each SEC name counts once. A name under MIN_SEC_NAME_CHARS after normalising is ignored.
    Returns them as `normalize_fund` spells them, so the caller can test distinctiveness."""
    carta = _carta_keys(carta_names)
    matched = []  # type: List[str]
    for raw in sec_names:
        sec = normalize_fund(raw)
        if len(sec) < MIN_SEC_NAME_CHARS or sec in matched:
            continue
        if any(_same_fund(sec, c) for c in carta):
            matched.append(sec)
    return matched


def carta_funds_matched(matched: List[str], carta_names: List[str]) -> int:
    """How many of the Carta fund names name the same fund as at least one matched SEC name, however many SEC
    vehicles (main, feeder, parallel) that takes."""
    return sum(1 for c in _carta_keys(carta_names) if any(_same_fund(m, c) for m in matched))


def is_confirmed(matched: List[str], carta_fund_count: int) -> bool:
    """At least two matched fund names; one distinctive match is enough for a firm with fewer than three funds."""
    if len(matched) >= FUNDS_NEEDED:
        return True
    if carta_fund_count < SMALL_FIRM_FUNDS:
        return any(_distinctive(m) for m in matched)
    return False


# -- reading the SEC's answers ------------------------------------------------

def _clean(value: Any) -> Optional[str]:
    return str(value).strip() if value not in (None, "") else None


def parse_search(payload: Any) -> List[Dict[str, Any]]:
    """Candidate firms from a search answer: crd, name, sec_file_number, active."""
    out = []
    try:
        hits = payload["hits"]["hits"]
    except (KeyError, TypeError):
        raise LookupFailed("the SEC's search answer was not in the expected shape")
    for hit in hits or []:
        source = hit.get("_source") or {}
        crd = _clean(source.get("firm_source_id"))
        if not crd or not crd.isdigit():
            continue
        scope = (_clean(source.get("firm_ia_scope")) or "").upper()
        out.append({
            "crd": crd,
            "name": _clean(source.get("firm_name")) or "",
            "sec_file_number": _clean(source.get("firm_ia_full_sec_number")),
            "active": scope != "INACTIVE",
        })
    return out


def _iso_date(value: Optional[str]) -> Optional[str]:
    """The SEC writes MM/DD/YYYY; return YYYY-MM-DD, or None when it is not a date."""
    match = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", (value or "").strip())
    if not match:
        return None
    return "%s-%02d-%02d" % (match.group(3), int(match.group(1)), int(match.group(2)))


def parse_detail(payload: Any) -> Optional[Dict[str, Any]]:
    """Status of one adviser from /search/firm/<crd>, or None when the SEC has no such firm."""
    try:
        hits = payload["hits"]["hits"]
    except (KeyError, TypeError):
        raise LookupFailed("the SEC's detail answer was not in the expected shape")
    if not hits:
        return None
    try:
        content = json.loads((hits[0].get("_source") or {}).get("iacontent") or "{}")
    except ValueError:
        raise LookupFailed("the SEC's detail answer was not in the expected shape")
    basic = content.get("basicInformation") or {}
    flags = content.get("orgScopeStatusFlags") or {}
    number_type = _clean(basic.get("iaSECNumberType"))
    number = _clean(basic.get("iaSECNumber"))
    active = (_clean(basic.get("iaScope")) or "").upper() == "ACTIVE"
    return {
        "legal_name": _clean(basic.get("firmName")) or "",
        "status": adviser_status(flags, number_type) if active else "inactive",
        "sec_file_number": ("%s-%s" % (number_type, number)) if number_type and number else None,
        "latest_filing_date": _iso_date(basic.get("advFilingDate")),
        "active": active,
        "has_pdf": _clean(basic.get("hasPdf")) == "Y",
    }


def adviser_status(flags: Dict[str, Any], sec_number_prefix: Optional[str] = None) -> str:
    """registered, era, state-only or unknown (parse_detail says inactive for a firm that is no longer active).

    The live flags decide. The SEC file number prefix (801- registered, 802- exempt reporting
    adviser) answers only when the flags say nothing about the SEC."""
    if flags.get("isSECRegistered") == "Y":
        return "registered"
    if flags.get("isSECERARegistered") == "Y":
        return "era"
    if sec_number_prefix == "801":
        return "registered"
    if sec_number_prefix == "802":
        return "era"
    if flags.get("isStateRegistered") == "Y" or flags.get("isStateERARegistered") == "Y":
        return "state-only"
    return "unknown"


_FUND_LABEL = re.compile(r"Name of the private fund:\s*\n(.+)")


def fund_names_from_text(page_texts: List[str]) -> List[str]:
    """The private fund names in Schedule D 7.B.(1), from the PDF's page texts, without repeats."""
    names = []  # type: List[str]
    for text in page_texts:
        for match in _FUND_LABEL.finditer(text or ""):
            name = match.group(1).strip()
            if name and not name.startswith("(") and name not in names:
                names.append(name)
    return names


_COVER_TYPE = re.compile(r"^\s*(Other-Than-Annual Amendment|Annual Amendment|Initial (?:Filing|Application)|Final (?:Filing|Amendment))\b", re.M | re.I)
_COVER_DATE = re.compile(r"(\d{1,2}/\d{1,2}/\d{4})\s+\d{1,2}:\d{2}:\d{2}\s*[AP]M")


def parse_cover(first_page: str) -> Dict[str, Optional[str]]:
    """Type and date of the filing from the first page of the PDF.

    type is annual, other_than_annual, other (an initial or final filing) or None; date is YYYY-MM-DD or None."""
    kind = None
    match = _COVER_TYPE.search(first_page or "")
    if match:
        label = match.group(1).lower()
        kind = "other_than_annual" if label.startswith("other-than") else "annual" if label.startswith("annual") else "other"
    date = _COVER_DATE.search(first_page or "")
    return {"type": kind, "date": _iso_date(date.group(1)) if date else None}


def filing_use(cover_type: Optional[str], filed: Optional[str], reporting_date: Optional[str]) -> Optional[str]:
    """Whether the latest filing the SEC shows can stand in for last year's filing. The one home of that rule.

    Both the cover's type and its date must have been read. A filing filed after the reporting date is
    `current_season`: this season's filing, not last year's. Filed on or before it, an annual amendment is
    `last_year` and an other-than-annual amendment is `other_than_annual` (an interim amendment, which may not
    have refreshed Item 5 or Schedule D). `unknown`: the type (or an initial or final filing) or the date could
    not be read. None when no reporting date was given."""
    if not reporting_date:
        return None
    if cover_type not in ("annual", "other_than_annual") or not filed:
        return "unknown"
    if filed > reporting_date:
        return "current_season"
    return "last_year" if cover_type == "annual" else "other_than_annual"


def open_pdf(body: bytes) -> Any:
    """A pypdf reader over a PDF held in memory. Raises LookupFailed when pypdf is missing or the PDF cannot be opened."""
    try:
        from pypdf import PdfReader
    except ImportError:
        raise PdfReaderUnavailable("the pypdf package is not available, so the Form ADV PDF cannot be read")
    try:
        return PdfReader(io.BytesIO(body))
    except Exception as exc:  # a damaged PDF is one file that cannot be read
        raise LookupFailed("could not read the Form ADV PDF: %s" % exc)


def reader_page_texts(reader: Any) -> List[str]:
    """Text of each page of an open PDF. Raises LookupFailed when a page cannot be extracted."""
    try:
        return [page.extract_text() or "" for page in reader.pages]
    except Exception as exc:  # a damaged page is the same as a damaged PDF
        raise LookupFailed("could not read the Form ADV PDF: %s" % exc)


def pdf_page_texts(body: bytes) -> List[str]:
    """Text of each page of a PDF held in memory. Raises LookupFailed when it cannot be read; search treats that as one
    candidate left unverified."""
    return reader_page_texts(open_pdf(body))


def latest_pdf(client: "SecClient", crd: str) -> Optional[bytes]:
    """The adviser's latest public Form ADV PDF, or None when the SEC holds none."""
    body = client.get(PDF_URL % (crd, crd), PDF_TIMEOUT, limit=MAX_PDF_BYTES)
    return body if body is not None and body.startswith(b"%PDF") else None


# -- the two commands ---------------------------------------------------------

def adviser_detail(client: SecClient, crd: str) -> Optional[Dict[str, Any]]:
    payload = client.get_json(DETAIL_URL % crd)
    return None if payload is None else parse_detail(payload)


def candidate_filing(client: SecClient, crd: str) -> Optional[Tuple[List[str], Dict[str, Optional[str]]]]:
    """Schedule D 7.B.(1) fund names and the cover's type and date from the latest Form ADV PDF,
    or None when the SEC holds no PDF for the firm."""
    body = latest_pdf(client, crd)
    if body is None:
        return None
    pages = pdf_page_texts(body)
    return fund_names_from_text(pages), parse_cover(pages[0] if pages else "")


def _collect(client: "SecClient", queries: List[str]) -> List[Dict[str, Any]]:
    """Active candidates from each search string, deduplicated by CRD, at most MAX_CANDIDATES."""
    found = []  # type: List[Dict[str, Any]]
    for query in queries:
        payload = client.get_json(SEARCH_URL % urllib.parse.quote(query))
        if payload is None:
            continue
        for hit in parse_search(payload):
            if hit["active"] and hit["crd"] not in [c["crd"] for c in found]:
                found.append(hit)
    return found[:MAX_CANDIDATES]


def collect_candidates(client: "SecClient", name: str) -> List[Dict[str, Any]]:
    """Active candidates from every variant of the firm name."""
    return _collect(client, name_variants(name))


def _unconfirmed(cand: Dict[str, Any], matched: List[str]) -> Dict[str, Any]:
    return {"crd": cand["crd"], "name": cand["name"], "matched_fund_names": len(matched)}


def read_candidates(client: "SecClient", candidates: List[Dict[str, Any]], carta_names: List[str], confirms, notes: List[str]):
    """Read each candidate's status and latest Form ADV and sort it: `(verified, unverified)`.

    `verified` holds `(candidate, detail, matched fund names, cover)` for each one whose matched names satisfy
    `confirms(matched)`; `unverified` holds the rest. A cap reached is noted in `notes` and leaves the remaining
    candidates unverified; a block raises; one failing candidate does not end the run."""
    verified = []  # type: List[Tuple[Dict[str, Any], Dict[str, Any], List[str], Dict[str, Optional[str]]]]
    unverified = []  # type: List[Dict[str, Any]]
    for cand in candidates:
        listed = {"crd": cand["crd"], "name": cand["name"]}
        if "request_cap_reached" in notes:
            unverified.append(listed)
            continue
        try:
            detail = adviser_detail(client, cand["crd"])
            if detail is None or not detail["active"]:
                continue  # the SEC lists the firm as gone: not a candidate
            filing = candidate_filing(client, cand["crd"]) if detail["has_pdf"] else None
        except CapReached:
            notes.append("request_cap_reached")
            unverified.append(listed)
            continue
        except LookupFailed as exc:
            if exc.blocked:
                raise  # a block on any request stops the whole run
            unverified.append(listed)  # one unreadable or failing candidate does not end the search
            continue
        if filing is None:
            unverified.append(listed)
            continue
        matched = match_funds(filing[0], carta_names)
        if confirms(matched):
            verified.append((cand, detail, matched, filing[1]))
        else:
            unverified.append(_unconfirmed(cand, matched))
    return verified, unverified


# -- the firm's funds: which count against a filing ---------------------------

def fund_records(items: List[Any]) -> List[Dict[str, Any]]:
    """The firm's funds as `{name, formation_date, no_value}`. An item is a fund name, or an object with those keys:
    `formation_date` is Carta's (YYYY-MM-DD or None) and `no_value` says the fund has no NAV and no ledger data at all."""
    out = []  # type: List[Dict[str, Any]]
    for item in items:
        raw = item if isinstance(item, dict) else {"name": item}
        name = str(raw.get("name") or "").strip()
        if name and name not in [f["name"] for f in out]:
            out.append({"name": name, "formation_date": (_clean(raw.get("formation_date")) or "")[:10] or None,
                        "no_value": bool(raw.get("no_value"))})
    return out


def formed_after(fund: Dict[str, Any], filing_date: Optional[str]) -> bool:
    """The fund's formation date per Carta is after the filing's date. A fund with no formation date, or a filing
    with no date, is never formed after it: Carta cannot say."""
    return bool(fund["formation_date"] and filing_date and fund["formation_date"] > filing_date)


def settled_without_asking(verified_count: int, status: str, matched_funds: int, funds_at_filing: int) -> bool:
    """The one rule for taking the SEC match without asking the filer: exactly one adviser verified, it is SEC-registered
    or an ERA, and at least SETTLE_MIN_FUNDS of the Carta funds that existed at the filing date match its filing, or at
    least SETTLE_MIN_SHARE of them."""
    if verified_count != 1 or status not in ("registered", "era") or matched_funds < 1 or funds_at_filing < 1:
        return False
    return matched_funds >= SETTLE_MIN_FUNDS or matched_funds >= funds_at_filing * SETTLE_MIN_SHARE


def other_adviser_wanted(missing: int, funds_at_filing: int) -> bool:
    """Whether enough funds with data in Carta are missing from the matched filing to look for another adviser."""
    return missing > OTHER_MIN_MISSING and missing >= funds_at_filing * OTHER_MIN_SHARE


def other_adviser_lists(matched: List[str], missing: int) -> bool:
    """An adviser lists the missing funds when it lists at least FUNDS_NEEDED of them, or one distinctive one when
    OTHER_HANDFUL or fewer are missing."""
    if len(matched) >= FUNDS_NEEDED:
        return True
    return missing <= OTHER_HANDFUL and any(_distinctive(m) for m in matched)


def fund_brand(name: str) -> str:
    """The sponsor-brand words a fund name starts with, up to its first generic word or number: "Oakmere Fund I" is
    "oakmere". The SEC's search matches firm names, so this is what it can find. "" when nothing distinctive leads."""
    words = []  # type: List[str]
    for token in normalize_fund(name).split():
        if token in _FUND_GENERIC or token.isdigit():
            break
        words.append(token)
    brand = " ".join(words)
    return brand if len(brand) >= MIN_SEC_NAME_CHARS else ""


def _search_other_advisers(client: "SecClient", matched_crd: str, missing: List[Dict[str, Any]], funds_at_filing: int,
                           notes: List[str]) -> List[Dict[str, Any]]:
    """Advisers other than the matched one whose latest Form ADV lists the missing funds, each with the Carta fund
    names it lists (a fund goes to the adviser that lists the most). Searches the SEC by the sponsor brand of the
    missing funds, never by a fund name, on its own request budget."""
    brands = {}  # type: Dict[str, int]
    for fund in missing:
        brand = fund_brand(fund["name"])
        if brand:
            brands[brand] = brands.get(brand, 0) + 1
    ranked = [b for b, _ in sorted(brands.items(), key=lambda kv: (-kv[1], kv[0]))][:OTHER_MAX_BRANDS]
    if not ranked:
        return []
    names = [f["name"] for f in missing]
    limit = client.max_requests
    client.max_requests = client.count + OTHER_MAX_REQUESTS
    try:
        try:
            found = [c for c in _collect(client, ranked) if c["crd"] != matched_crd][:OTHER_MAX_CANDIDATES]
        except CapReached:
            notes.append("other_adviser_search_incomplete")
            return []
        except LookupFailed as exc:
            if exc.blocked:
                raise
            notes.append("other_adviser_search_incomplete")
            return []
        verified, _ = read_candidates(client, found, names, lambda m: other_adviser_lists(m, len(missing)), notes)
    finally:
        client.max_requests = limit
    out = []  # type: List[Dict[str, Any]]
    assigned = set()  # type: set
    for cand, detail, matched, _ in sorted(verified, key=lambda v: len(v[2]), reverse=True)[:MAX_OTHER_ADVISERS]:
        listed = [n for n in names if n not in assigned and carta_funds_matched(matched, [n])]
        assigned.update(listed)
        if listed:
            out.append({"crd": cand["crd"], "legal_name": detail["legal_name"] or cand["name"], "status": detail["status"],
                        "funds": listed})
    return out


def search(client: SecClient, name: str, carta_funds: List[Any], reporting_date: Optional[str] = None,
           other_advisers: bool = False) -> Dict[str, Any]:
    """`carta_funds` are the firm's funds: names, or objects `fund_records` reads. `other_advisers` allows the search for
    another adviser listing the missing funds, which sends sponsor-brand words to the SEC; without it only the firm's name goes."""
    funds = fund_records(carta_funds)
    carta_names = [f["name"] for f in funds]
    result = {"confirmed": False, "carta_fund_count": len(carta_names)}  # type: Dict[str, Any]
    notes = []  # type: List[str]
    candidates = []  # type: List[Dict[str, Any]]
    try:
        candidates = collect_candidates(client, name)
    except CapReached:
        notes.append("request_cap_reached")
    verified, unverified = read_candidates(client, candidates, carta_names, lambda m: is_confirmed(m, len(carta_names)), notes)
    verified.sort(key=lambda v: len(v[2]), reverse=True)
    # confirm only an adviser strictly ahead of every other verified one
    if len(verified) == 1 or (len(verified) > 1 and len(verified[0][2]) > len(verified[1][2])):
        cand, detail, matched, cover = verified[0]
        filed = cover["date"] or detail["latest_filing_date"]
        # A fund the filing does not list and Carta formed after the filing's date cannot be in it: neither matched nor
        # missing. A fund the filing lists is matched whatever Carta's date says.
        later = [f for f in funds if formed_after(f, filed) and not carta_funds_matched(matched, [f["name"]])]
        existing = [f for f in funds if f not in later]
        # Counted per Carta fund: a main vehicle and its feeder can both match one Carta fund, and that is one fund.
        carta_hit = carta_funds_matched(matched, [f["name"] for f in existing])
        missing = [f for f in existing if not carta_funds_matched(matched, [f["name"]])]
        result.update({
            "confirmed": True,
            "crd": cand["crd"],
            "legal_name": detail["legal_name"] or cand["name"],
            "status": detail["status"],
            "sec_file_number": detail["sec_file_number"] or cand["sec_file_number"],
            "latest_filing_date": filed,
            "latest_filing_type": cover["type"],
            "filing_use": filing_use(cover["type"], filed, reporting_date),
            "evidence": {"matched_fund_names": len(matched), "matched_carta_funds": carta_hit},
            "funds_at_filing": len(existing),
            "funds_not_found": [],
            "funds_formed_after_filing": [{"name": f["name"], "formation_date": f["formation_date"]} for f in later],
            "all_funds_matched": len(verified) == 1 and carta_hit == len(existing),
            "settled_without_asking": settled_without_asking(len(verified), detail["status"], carta_hit, len(existing)),
        })
        for other, _, other_matched, _ in verified[1:]:
            unverified.append(_unconfirmed(other, other_matched))
        active = [f for f in missing if not f["no_value"]]
        result["funds_without_data"] = [f["name"] for f in missing if f["no_value"]]
        result["other_adviser_search"] = other_advisers and other_adviser_wanted(len(active), len(existing))
        result["listed_elsewhere"] = (_search_other_advisers(client, cand["crd"], active, len(existing), notes)
                                      if result["other_adviser_search"] else [])
        elsewhere = {n for a in result["listed_elsewhere"] for n in a["funds"]}
        result["funds_not_found"] = [{"name": f["name"], "formation_date": f["formation_date"]} for f in active
                                     if f["name"] not in elsewhere]
    else:
        if len(verified) > 1:
            notes.append("several_advisers_match_equally")
            for other, _, other_matched, _ in verified:
                unverified.append(_unconfirmed(other, other_matched))
        elif not candidates:
            notes.append("no_candidates")
    result["unconfirmed_candidates"] = unverified
    if result["confirmed"]:
        # Another active adviser the SEC lists under a similar name, whose filing was read and holds none of the
        # firm's funds: the user hears once that it exists and which adviser was used.
        result["other_advisers"] = [{"crd": u["crd"], "name": u["name"]} for u in unverified
                                    if u.get("matched_fund_names") == 0][:MAX_OTHER_ADVISERS]
    result["notes"] = notes
    result["requests_made"] = client.count
    return result


def status(client: SecClient, crd: str) -> Dict[str, Any]:
    detail = adviser_detail(client, crd)
    if detail is None:
        return {"crd": crd, "found": False, "requests_made": client.count}
    out = {"crd": crd, "found": True}  # type: Dict[str, Any]
    for key in ("legal_name", "status", "sec_file_number", "latest_filing_date", "active"):
        out[key] = detail[key]
    out["requests_made"] = client.count
    return out


# -- command line -------------------------------------------------------------

def read_funds(path: str) -> List[Dict[str, Any]]:
    """The firm's funds (`fund_records`) from a JSON list of names or objects, or a text file with one name per line."""
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except (OSError, UnicodeDecodeError) as exc:
        raise BadInput("cannot read the fund names file %s: %s" % (path, exc))
    if text.lstrip().startswith("["):
        try:
            raw = json.loads(text)
        except ValueError:
            raise BadInput("the fund names file is not valid JSON")
        if not isinstance(raw, list) or not all(isinstance(x, (str, dict)) for x in raw):
            raise BadInput("the fund names file must be a JSON list of names or objects")
    else:
        raw = text.splitlines()
    funds = fund_records(raw)
    if not funds:
        raise BadInput("the fund names file holds no fund names")
    return funds


def read_fund_names(path: str) -> List[str]:
    return [f["name"] for f in read_funds(path)]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("search", help="find the firm's SEC filing and verify it against its fund names")
    s.add_argument("--name", required=True, help="the firm's name, sent to the SEC search")
    s.add_argument("--reporting-date", help="YYYY-MM-DD; says whether the latest filing can stand in for last year's")
    s.add_argument("--funds", required=True, help="file of the firm's Carta funds: names one per line, or a JSON list of names or {name, formation_date, no_value} objects")
    s.add_argument("--out", help="also write the JSON result to this file")
    s.add_argument("--other-advisers", action="store_true",
                   help="when funds are missing from the matched filing, also search the SEC by their sponsor-brand words for another adviser that lists them")
    t = sub.add_parser("status", help="read one adviser's live status by CRD number")
    t.add_argument("--crd", required=True, help="the adviser's CRD number")
    return parser


def run(argv: Optional[List[str]] = None, client: Optional[SecClient] = None) -> Tuple[int, Optional[Dict[str, Any]], str]:
    """(exit code, JSON result or None, message for stderr)."""
    args = _parser().parse_args(argv)
    client = client or SecClient()
    try:
        if args.command == "search":
            if not args.name.strip():
                raise BadInput("--name is empty")
            if args.reporting_date and not _DATE.match(args.reporting_date):
                raise BadInput("--reporting-date must be YYYY-MM-DD, got %r" % args.reporting_date)
            result = search(client, args.name, read_funds(args.funds), args.reporting_date, args.other_advisers)
            if args.out:
                try:
                    with open(args.out, "w", encoding="utf-8") as fh:
                        json.dump(result, fh, indent=1)
                except OSError as exc:
                    raise BadInput("cannot write %s: %s" % (args.out, exc))
            return 0, result, ""
        crd = args.crd.strip()
        if not _CRD.match(crd):
            raise BadInput("--crd must be the numeric CRD number, got %r" % args.crd)
        return 0, status(client, crd), ""
    except (BadInput, PdfReaderUnavailable) as exc:
        return 2, None, str(exc)
    except LookupFailed as exc:
        marker = " " + UNREACHABLE_MARKER if exc.unreachable else ""
        return (3 if exc.blocked else 1), None, "SEC lookup failed:%s %s" % (marker, exc)
    except CapReached:
        return 1, None, "SEC lookup failed: stopped at the request limit of %d" % client.max_requests


def main(argv: Optional[List[str]] = None) -> int:
    code, result, message = run(argv)
    if message:
        print(message, file=sys.stderr)
    if result is not None:
        print(json.dumps(result, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main())
