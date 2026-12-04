# /// script
# requires-python = ">=3.9"
# ///
"""Gives each formula cell of the saved Form ADV workbook the result it shows, so a viewer that does not recalculate
(macOS Preview and Quick Look, iOS Files, mail and web previews) shows the figures instead of blanks.

openpyxl writes a formula with an empty result (`<v />` or `<v></v>`, by the writer it picked). `store_formula_values` rewrites the worksheet XML of the saved file and
fills in each result the generator worked out in Python; every other byte of the file is copied unchanged. Excel and
LibreOffice still work every formula out when the file opens (`fullCalcOnLoad`), so the stored result only matters to
a viewer that does not.
"""
import re
import zipfile
from typing import Any, Dict, Tuple
from xml.sax.saxutils import escape

# A formula cell as openpyxl writes it: the formula, then an empty result. Its ElementTree writer writes the result as
# `<v />` and its lxml writer (used where lxml can be imported) as `<v></v>`.
_FORMULA_CELL = re.compile(r'<c r="([A-Z]+[0-9]+)"([^>]*)>(<f>.*?</f>)<v(?:\s*/>|>\s*</v>)(</c>)', re.S)
_SHEET_TAG = re.compile(r'<sheet\b[^>]*?\bname="([^"]*)"[^>]*?\br:id="([^"]*)"')
_RELATIONSHIP = re.compile(r'<Relationship\b([^>]*)/>')
WORKBOOK_PART = "xl/workbook.xml"
WORKBOOK_RELS_PART = "xl/_rels/workbook.xml.rels"


def _unescape_attr(text):
    return text.replace("&quot;", '"').replace("&apos;", "'").replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


def _attribute(attrs, name):
    match = re.search(r'\b%s="([^"]*)"' % re.escape(name), attrs)
    return match.group(1) if match else None


def sheet_parts(zf):
    """{sheet name: path of its worksheet XML inside the zip}, from the workbook and its relationships."""
    workbook = zf.read(WORKBOOK_PART).decode("utf-8")
    targets = {}
    for attrs in _RELATIONSHIP.findall(zf.read(WORKBOOK_RELS_PART).decode("utf-8")):
        target = _attribute(attrs, "Target")
        if target:
            targets[_attribute(attrs, "Id")] = target.lstrip("/") if target.startswith("/") else "xl/" + target
    return {_unescape_attr(name): targets[rid] for name, rid in _SHEET_TAG.findall(workbook) if rid in targets}


def _with_result(match, values, tally):
    """The cell with its result, or unchanged when no result is known for it."""
    coordinate, attrs, formula, close = match.groups()
    tally[1] += 1
    if coordinate not in values:
        return match.group(0)
    value = values[coordinate]
    attrs = re.sub(r'\s+t="[^"]*"', "", attrs)
    tally[0] += 1
    if isinstance(value, bool):
        return '<c r="%s"%s t="b">%s<v>%d</v>%s' % (coordinate, attrs, formula, int(value), close)
    if isinstance(value, (int, float)):
        return '<c r="%s"%s>%s<v>%s</v>%s' % (coordinate, attrs, formula, repr(value), close)
    return '<c r="%s"%s t="str">%s<v>%s</v>%s' % (coordinate, attrs, formula, escape(str(value)), close)


def store_formula_values(path, stored):
    # type: (Any, Dict[str, Dict[str, Any]]) -> Tuple[int, int]
    """Add each formula cell's result to the .xlsx at `path`. `stored` is {sheet name: {cell: result}}; a number is
    stored as a number and anything else as text. A formula cell with no entry is left as it is. Returns
    (formula cells given a result, formula cells in the workbook). Raises ValueError, leaving the file as it was, when
    a sheet holds formulas but none is in the form openpyxl writes: a silent zero is not possible."""
    tally = [0, 0]
    with zipfile.ZipFile(path) as zf:
        members = [(info, zf.read(info.filename)) for info in zf.infolist()]
        parts = sheet_parts(zf)
    by_part = {part: (name, stored.get(name, {})) for name, part in parts.items()}
    rewritten = []
    for info, data in members:
        if info.filename in by_part:
            name, values = by_part[info.filename]
            text = data.decode("utf-8")
            before = tally[1]
            text = _FORMULA_CELL.sub(lambda m: _with_result(m, values, tally), text)
            if "<f>" in text and tally[1] == before:
                raise ValueError("sheet %r has formula cells but none in the form this module rewrites" % name)
            data = text.encode("utf-8")
        rewritten.append((info, data))
    with zipfile.ZipFile(path, "w") as out:
        for info, data in rewritten:
            out.writestr(info, data, compress_type=info.compress_type)
    return tally[0], tally[1]
