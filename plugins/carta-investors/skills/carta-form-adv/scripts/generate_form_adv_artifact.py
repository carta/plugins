# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""
generate_form_adv_artifact.py — combine Form ADV JSON data with the HTML template.

Usage:
    uv run generate_form_adv_artifact.py --data form_adv_data.json \
                                         --title "Acme Capital — Form ADV 2024" \
                                         --out carta-form-adv/FormADV_AcmeCapital_2024.html

Prints the absolute path of the HTML file it wrote, then the fill-in-either, guide-and-Excel and client-responsibility lines the acknowledgment says.
"""

import argparse
import json
import sys
from pathlib import Path
import actions
import saved_answers
from data_checks import NO_NAV_TEXTS
from form_adv_ledger_gate import no_ledger_data_message
from schedule_d_answers import ANSWER_CARTA, BEFORE_YOU_FILE, CLIENT_RESPONSIBILITY


def _lowercase_keys(obj):
    if isinstance(obj, dict):
        return {k.lower(): _lowercase_keys(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_lowercase_keys(item) for item in obj]
    return obj


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate Form ADV interactive HTML artifact from a JSON data file."
    )
    parser.add_argument("--data", required=True, help="Path to the JSON data file")
    parser.add_argument("--title", required=True, help="Page title, e.g. 'Acme Capital — Form ADV 2024'")
    parser.add_argument("--out", required=True, help="Output HTML file path")
    args = parser.parse_args()

    script_dir = Path(__file__).parent

    template_path = script_dir / "artifact-template.html"
    if not template_path.exists():
        print(f"ERROR: Template not found at {template_path}", file=sys.stderr)
        sys.exit(1)
    template = template_path.read_text(encoding="utf-8")

    data_path = Path(args.data)
    if not data_path.exists():
        print(f"ERROR: Data file not found at {data_path}", file=sys.stderr)
        sys.exit(1)
    data = _lowercase_keys(json.loads(data_path.read_text(encoding="utf-8")))

    message = no_ledger_data_message(data.get("funds") or [], data.get("reporting_date"))
    if message:
        print(f"ERROR: {message}", file=sys.stderr)
        sys.exit(2)

    # The guide shows these texts (the two sentences and the Carta tag), held in schedule_d_answers.py, the no-NAV sentence's pieces, held in data_checks.py, and the saved answers file's format and words,
    # held in saved_answers.py, so a data file never carries an older copy.
    data["client_responsibility"] = CLIENT_RESPONSIBILITY
    data["before_you_file"] = BEFORE_YOU_FILE
    data["carta_tag"] = ANSWER_CARTA
    data["no_nav_texts"] = NO_NAV_TEXTS
    actions.ensure(data)
    saved_answers.attach_spec(data)

    # Compact JSON; escape </ so </script> in values can't break out of the script block
    data_json = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")

    html = template.replace("{{TITLE}}", args.title).replace("{{DATA}}", data_json)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    print(f"Artifact written to {out_path.resolve()}")
    print(f"fill_in_either_note: {saved_answers.FILL_IN_EITHER_NOTE}")
    print(f"guide_excel_note: {saved_answers.GUIDE_EXCEL_NOTE}")
    print(f"client_responsibility: {CLIENT_RESPONSIBILITY}")


if __name__ == "__main__":
    main()
