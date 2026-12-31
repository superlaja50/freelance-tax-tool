#!/usr/bin/env python3
"""Build data/states-2027.json from the Tax Foundation 2026 state-rate sheet dump.

Input : data/raw/taxfoundation-2026-sheet.txt
        (rows of the '2026' sheet in 2026-State-Individual-Income-Tax-Rates-Brackets.xlsx,
         https://taxfoundation.org/wp-content/uploads/2026/02/2026-State-Individual-Income-Tax-Rates-Brackets.xlsx)
Output: data/states-2027.json

The values are the statutory state individual income tax schedules as of January 1, 2026
(Tax Foundation, "State Individual Income Tax Rates and Brackets, 2026", published 2026-02-17).
No state had published a separate tax-year-2027 schedule on 2026-12-31, so the latest published
statutory schedule is carried into the planning file and labelled with its data year.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "taxfoundation-2026-sheet.txt"
OUT = ROOT / "data" / "states-2027.json"

SOURCE_URL = "https://taxfoundation.org/data/all/state/state-income-tax-rates-2026/"
SOURCE_XLSX = "https://taxfoundation.org/wp-content/uploads/2026/02/2026-State-Individual-Income-Tax-Rates-Brackets.xlsx"

# Tax Foundation short label -> (full name, USPS abbreviation, slug)
NAMES = {
    "Ala.": ("Alabama", "AL", "alabama"),
    "Alaska": ("Alaska", "AK", "alaska"),
    "Ariz.": ("Arizona", "AZ", "arizona"),
    "Ark.": ("Arkansas", "AR", "arkansas"),
    "Calif.": ("California", "CA", "california"),
    "Colo.": ("Colorado", "CO", "colorado"),
    "Conn.": ("Connecticut", "CT", "connecticut"),
    "Del.": ("Delaware", "DE", "delaware"),
    "Fla.": ("Florida", "FL", "florida"),
    "Ga.": ("Georgia", "GA", "georgia"),
    "Hawaii": ("Hawaii", "HI", "hawaii"),
    "Idaho": ("Idaho", "ID", "idaho"),
    "Ill.": ("Illinois", "IL", "illinois"),
    "Ind.": ("Indiana", "IN", "indiana"),
    "Iowa": ("Iowa", "IA", "iowa"),
    "Kans.": ("Kansas", "KS", "kansas"),
    "Ky.": ("Kentucky", "KY", "kentucky"),
    "La.": ("Louisiana", "LA", "louisiana"),
    "Maine": ("Maine", "ME", "maine"),
    "Md.": ("Maryland", "MD", "maryland"),
    "Mass.": ("Massachusetts", "MA", "massachusetts"),
    "Mich.": ("Michigan", "MI", "michigan"),
    "Minn.": ("Minnesota", "MN", "minnesota"),
    "Miss.": ("Mississippi", "MS", "mississippi"),
    "Mo.": ("Missouri", "MO", "missouri"),
    "Mont.": ("Montana", "MT", "montana"),
    "Nebr.": ("Nebraska", "NE", "nebraska"),
    "Nev.": ("Nevada", "NV", "nevada"),
    "N.H.": ("New Hampshire", "NH", "new-hampshire"),
    "N.J.": ("New Jersey", "NJ", "new-jersey"),
    "N.M.": ("New Mexico", "NM", "new-mexico"),
    "N.Y.": ("New York", "NY", "new-york"),
    "N.C.": ("North Carolina", "NC", "north-carolina"),
    "N.D.": ("North Dakota", "ND", "north-dakota"),
    "Ohio": ("Ohio", "OH", "ohio"),
    "Okla.": ("Oklahoma", "OK", "oklahoma"),
    "Ore.": ("Oregon", "OR", "oregon"),
    "Pa.": ("Pennsylvania", "PA", "pennsylvania"),
    "R.I.": ("Rhode Island", "RI", "rhode-island"),
    "S.C.": ("South Carolina", "SC", "south-carolina"),
    "S.D.": ("South Dakota", "SD", "south-dakota"),
    "Tenn.": ("Tennessee", "TN", "tennessee"),
    "Tex.": ("Texas", "TX", "texas"),
    "Utah": ("Utah", "UT", "utah"),
    "Vt.": ("Vermont", "VT", "vermont"),
    "Va.": ("Virginia", "VA", "virginia"),
    "Wash.": ("Washington", "WA", "washington"),
    "W.Va.": ("West Virginia", "WV", "west-virginia"),
    "Wis.": ("Wisconsin", "WI", "wisconsin"),
    "Wyo.": ("Wyoming", "WY", "wyoming"),
    "D.C.": ("District of Columbia", "DC", "district-of-columbia"),
}

# Footnote (a) of the Tax Foundation sheet: average local income tax as % of AGI, by state.
LOCAL_TAX_AVG = {
    "AL": 0.07, "IN": 0.35, "IA": 0.08, "KY": 0.93, "MD": 2.40, "MI": 0.16,
    "MO": 0.18, "NY": 1.60, "OH": 1.20, "OR": 0.18, "PA": 0.99,
}
LOCAL_PAYROLL_ONLY = {"CA", "CO", "DE", "KS", "NJ", "OR", "WV"}


def clean(v):
    return (v or "").strip()


def parse_money(v):
    """'3000' -> 3000 ; 'n.a.' / '$153 credit' -> None (non-numeric or a credit)."""
    v = clean(v).replace(",", "")
    if not v or v.lower() == "n.a" or v.lower() == "n.a.":
        return None
    if re.fullmatch(r"\d+(\.\d+)?", v):
        return float(v) if "." in v else int(v)
    return None


def is_credit(v):
    return "credit" in clean(v).lower()


def main():
    lines = RAW.read_text(encoding="utf-8").splitlines()
    rows = []
    for ln in lines:
        if ":" not in ln:
            continue
        n, rest = ln.split(":", 1)
        cells = [c.strip() for c in rest.split("|")]
        cells += [""] * (12 - len(cells))
        rows.append((int(n), cells))

    states = []
    footnotes = {}
    cur = None
    in_footnotes = False
    for n, cells in rows:
        first = cells[0]
        if n <= 2:
            continue
        # Footnotes block starts at the row whose first cell is "(a) Local income taxes..."
        if first.startswith("(a)") and "Local income taxes" in first:
            in_footnotes = True
        if in_footnotes:
            if not first:
                continue
            m = re.match(r"^\(([a-z]+)\)\s*(.*)$", first)
            if m:
                footnotes[m.group(1)] = m.group(2).strip()
            continue

        # New state row: first cell has a state label (not empty, not a parenthetical-only continuation).
        label = first
        if label and not label.startswith("("):
            key = re.sub(r"\s*\(.*\)\s*$", "", label).strip()
            refs = []
            m = re.search(r"\(([^)]*)\)", label)
            if m:
                refs = [r.strip() for r in m.group(1).split(",") if r.strip()]
            if key not in NAMES:
                raise SystemExit(f"unknown state label {key!r} on row {n}")
            full, abbr, slug = NAMES[key]
            cur = {
                "abbr": abbr, "name": full, "slug": slug,
                "rawLabel": key, "footnoteRefs": refs,
                "single": [], "mfj": [],
                "standardDeduction": {"single": None, "couple": None},
                "personalExemption": {"single": None, "couple": None, "dependent": None},
                "creditsOrNotes": {},
            }
            states.append(cur)
            b = clean(cells[1])
            if b.lower() == "none":
                cur["type"] = "none"
                cur["rawNone"] = True
                cur["rawStd"] = {"single": clean(cells[7]), "couple": clean(cells[8])}
                continue
            if "Capital gains" in b:
                cur["type"] = "capital_gains_only"
                cur["rawStd"] = {"single": clean(cells[7]), "couple": clean(cells[8])}
                # Washington's only bracket row (capital gains) is kept as info but not used for earned income.
                cur["capitalGainsBrackets"] = []
                if cells[3]:
                    cur["capitalGainsBrackets"].append({"ratePct": round(float(cells[1]) * 100, 4), "over": float(cells[3].replace(",", ""))})
                cur["_pendingCG"] = True
                continue
            # regular state first bracket row
            cur["type"] = "pending"
            cur["_firstRow"] = cells
            cur["rawStd"] = {"single": clean(cells[7]), "couple": clean(cells[8])}
            cur["standardDeduction"]["single"] = parse_money(cells[7])
            cur["standardDeduction"]["couple"] = parse_money(cells[8])
            cur["personalExemption"]["single"] = parse_money(cells[9])
            cur["personalExemption"]["couple"] = parse_money(cells[10])
            cur["personalExemption"]["dependent"] = parse_money(cells[11])
            if is_credit(cells[9]):
                cur["creditsOrNotes"]["personalExemptionSingle"] = clean(cells[9])
            if is_credit(cells[10]):
                cur["creditsOrNotes"]["personalExemptionCouple"] = clean(cells[10])
            if is_credit(cells[7]):
                cur["creditsOrNotes"]["standardDeductionSingle"] = clean(cells[7])
            if is_credit(cells[8]):
                cur["creditsOrNotes"]["standardDeductionCouple"] = clean(cells[8])
            cur["single"].append({"ratePct": round(float(cells[1]) * 100, 4), "over": float(cells[3].replace(",", ""))})
            cur["mfj"].append({"ratePct": round(float(cells[4]) * 100, 4), "over": float(cells[6].replace(",", ""))})
            continue

        # continuation / footnote-only row belonging to current state
        if cur is None:
            continue
        # continuation row that begins with a footnote list, e.g. "(a, h, o)" in col 0
        if first.startswith("("):
            m = re.search(r"\(([^)]*)\)", first)
            if m and not cur.get("footnoteRefs"):
                cur["footnoteRefs"] = [r.strip() for r in m.group(1).split(",") if r.strip()]
            if not any(clean(c) for c in cells[1:7]):
                continue
        if cur.get("_pendingCG"):
            # extra capital-gains bracket rows for Washington
            if cells[1]:
                cur["capitalGainsBrackets"].append({"ratePct": round(float(cells[1]) * 100, 4), "over": float(cells[3].replace(",", ""))})
            continue
        if cells[1]:
            cur["single"].append({"ratePct": round(float(cells[1]) * 100, 4), "over": float(cells[3].replace(",", ""))})
        if cells[4]:
            cur["mfj"].append({"ratePct": round(float(cells[4]) * 100, 4), "over": float(cells[6].replace(",", ""))})

    # finalise
    for s in states:
        s.pop("_pendingCG", None)
        s.pop("_firstRow", None)
        s.pop("rawNone", None)
        if s["type"] == "pending":
            s["type"] = "flat" if len(s["single"]) == 1 else "graduated"
        if s["type"] == "none":
            s["single"] = []
            s["mfj"] = []
            s["standardDeduction"] = {"single": None, "couple": None}
            s["personalExemption"] = {"single": None, "couple": None, "dependent": None}
            s["rawStd"] = {"single": "n.a.", "couple": "n.a."}
        for k in ("single", "mfj"):
            s[k].sort(key=lambda b: b["over"])
        s["bracketCount"] = len(s["single"])
        if s["single"]:
            s["bottomRatePct"] = s["single"][0]["ratePct"]
            s["topRatePct"] = max(b["ratePct"] for b in s["single"])
        else:
            s["bottomRatePct"] = 0.0
            s["topRatePct"] = 0.0
        if s["abbr"] in LOCAL_TAX_AVG:
            s["localTaxAvgPct"] = LOCAL_TAX_AVG[s["abbr"]]
            s["localTaxNote"] = "Local city/county income taxes apply in some places (not included in the estimate)."
        elif s["abbr"] in LOCAL_PAYROLL_ONLY:
            s["localTaxAvgPct"] = None
            s["localTaxNote"] = "Some local jurisdictions levy payroll or flat-rate wage taxes (not included)."
        else:
            s["localTaxAvgPct"] = None
            s["localTaxNote"] = None
        s["source"] = SOURCE_URL

    meta = {
        "title": "US state individual income tax schedules — 2027 planning file",
        "dataTaxYear": 2026,
        "sourcePublished": "2026-02-17",
        "source": SOURCE_URL,
        "sourceSpreadsheet": SOURCE_XLSX,
        "verified": "2026-12-31",
        "count": len(states),
        "note": (
            "No state had published a separate tax-year-2027 individual income tax schedule as of December 31, 2026. "
            "The rates, brackets, standard deductions and personal exemptions below are the latest published statutory schedules "
            "for tax year 2026 (as of January 1, 2026), compiled by the Tax Foundation from state statutes, forms and instructions. "
            "States that index brackets for inflation will adjust them for 2027 when their revenue departments publish the 2027 figures. "
            "Local city and county income taxes are excluded. Brackets are single-filer and married-filing-jointly marginal rates."
        ),
        "modelNote": (
            "The estimator approximates state taxable income as net self-employment profit minus half of self-employment tax "
            "(the federal AGI starting point most states use), minus the state standard deduction and the state personal exemption "
            "where the state publishes a dollar amount. State credits, phase-outs, special starting points (e.g. states that allow "
            "a federal tax deduction), local taxes and recapture provisions are not modeled."
        ),
        "localTaxesFootnote": "Average local income tax as a share of AGI (Tax Foundation footnote a, data year 2023): " + ", ".join(
            f"{k} {v}%" for k, v in LOCAL_TAX_AVG.items()),
        "footnotes": footnotes,
    }

    OUT.write_text(json.dumps({"meta": meta, "states": states}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {OUT} — {len(states)} states, {len(footnotes)} footnotes")
    for s in states:
        print(f"{s['abbr']:>2} {s['name']:<20} {s['type']:<17} brackets={s['bracketCount']:>2} top={s['topRatePct']:<6} std={s['standardDeduction']['single']} pe={s['personalExemption']['single']} refs={','.join(s['footnoteRefs'])}")


if __name__ == "__main__":
    main()
