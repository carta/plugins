"""
The check both Form ADV generators make before they write a file: does Carta hold any
fund-accounting data for the reporting date? Imports nothing, so the guide generator can use it
without pulling in openpyxl.
"""

# A fund with none of these has no NAV row and no journal entries at the reporting date. When no fund
# has any, Carta holds no fund-accounting data to file from, and no file is written. A real 0 counts
# as data.
LEDGER_KEYS = ("net_asset_value", "fair_market_value", "cash", "other_assets", "total_gross_assets")


def no_ledger_data_message(funds, reporting_date):
    """The stop message when funds exist but none has ledger data at the reporting date, else None."""
    if not funds or any(f.get(k) not in (None, "") for f in funds for k in LEDGER_KEYS):
        return None
    n = len(funds)
    subject = "the 1 fund has no" if n == 1 else f"none of the {n} funds has a"
    return (f"Carta holds no fund-accounting data for {reporting_date or 'the reporting date'}: "
            f"{subject} NAV or balance sheet at that date. Check the reporting date and that the funds "
            "are onboarded to Carta Fund Administration with ledger data for it.")
