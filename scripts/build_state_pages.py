#!/usr/bin/env python3
"""Generate the 51 state + DC pSEO pages from data/states-2027.json.

Output: states/{slug}-1099-tax-calculator-2027.html  (51 files)
Each page embeds its own state record (window.NW_STATE) and shares assets/calc.js + assets/state-page.js,
so the calculator runs entirely in the browser with no network calls.

Run: python3 scripts/build_state_pages.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tests"))

from common_html import (SITE, app_ld, breadcrumb, esc, faq_ld, faq_section, footer, head, header,  # noqa: E402
                         lead_form, pass_cta, related_tools, source_section)
import oracle_v2  # noqa: E402  (Decimal oracle: doubles as an independent check of the static default numbers)

PREFIX = "../"
DATA = json.loads((ROOT / "data" / "states-2027.json").read_text(encoding="utf-8"))
STATES = DATA["states"]
META = DATA["meta"]

TF_URL = META["source"]
TF_XLSX = META["sourceSpreadsheet"]


def fname(slug):
    return f"{slug}-1099-tax-calculator-2027.html"


def money(x):
    return "${:,.2f}".format(float(x))


def pct(x, digits=2):
    s = f"{float(x):.{digits}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s + "%"


def state_type_text(s):
    if s["type"] == "none":
        return "No individual income tax"
    if s["type"] == "capital_gains_only":
        return "No tax on earned income (capital gains only)"
    if s["type"] == "flat":
        return f"Flat {pct(s['topRatePct'])}"
    return f"Graduated, {pct(s['bottomRatePct'])} to {pct(s['topRatePct'])}"


def range_text(s):
    if s["type"] == "none":
        return "no state income tax"
    if s["type"] == "capital_gains_only":
        return "no Washington tax on earned income"
    if s["type"] == "flat":
        return f"a flat {pct(s['topRatePct'])} state income tax"
    return f"{s['bracketCount']} state brackets from {pct(s['bottomRatePct'])} to {pct(s['topRatePct'])}"


def brackets_sentence(s):
    if s["type"] in ("none", "capital_gains_only"):
        return "—"
    br = s["single"]
    parts = []
    for i, b in enumerate(br):
        rate = pct(b["ratePct"], 3)
        over = b["over"]
        nxt = br[i + 1]["over"] if i + 1 < len(br) else None
        if nxt is None:
            parts.append(f"{rate} on income over ${over:,.0f}" if over > 0 else f"{rate} on all taxable income")
        elif i == 0 and over == 0:
            parts.append(f"{rate} on the first ${nxt:,.0f}")
        else:
            parts.append(f"{rate} from ${over:,.0f} to ${nxt:,.0f}")
    return "; ".join(parts) + "."


def fact_value(v, fallback="None published"):
    if isinstance(v, (int, float)):
        return f"${v:,.0f}"
    if v is None:
        return fallback
    return str(v)


def faq_for(s, d):
    """Return 4 (question, answer) pairs; the JSON-LD is built from the same list."""
    name = s["name"]
    q1 = f"Does {name} have a state income tax for freelancers in 2027?"
    if s["type"] == "none":
        a1 = (f"No. {name} levies no individual income tax, so a {name} freelancer pays only federal income tax and the 15.3% "
              f"self-employment tax (plus any local taxes — none are included in this dataset for {name}).")
    elif s["type"] == "capital_gains_only":
        a1 = ("Not on earned income. Washington taxes only long-term capital gains above a threshold (7% above $278,000, 9% above "
              "$1,000,000); freelance earned income is not subject to Washington individual income tax. Federal income tax and "
              "the 15.3% self-employment tax still apply.")
    elif s["type"] == "flat":
        a1 = (f"Yes. {name} applies a flat {pct(s['topRatePct'])} individual income tax. That is the latest published statutory "
              f"rate (tax year 2026 schedule as of January 1, 2026); no separate 2027 state schedule had been published as of "
              f"December 31, 2026. This estimate applies it to state taxable income: net profit minus half of the self-employment "
              f"tax and the state standard deduction and personal exemption where {name} publishes dollar amounts.")
    else:
        a1 = (f"Yes. {name} uses {s['bracketCount']} graduated brackets from {pct(s['bottomRatePct'])} to {pct(s['topRatePct'])} "
              f"(latest published statutory schedule: tax year 2026, as of January 1, 2026; no separate 2027 state schedule had "
              f"been published as of December 31, 2026). This estimate applies those brackets to state taxable income: net "
              f"profit minus half of the self-employment tax and the state standard deduction and personal exemption where "
              f"{name} publishes dollar amounts.")

    q2 = f"How much should a {name} freelancer set aside for taxes in 2027?"
    a2 = (f"On $60,000 of freelance income with $5,000 of business expenses, a single {name} freelancer can expect to set aside "
          f"about {money(d['totalTax'])} for 2027 — {pct(d['effectiveRate'] * 100, 1)} of gross, or about {money(d['monthlySetAside'])} "
          f"a month. That is {money(d['stateTax'])} of {name} state income tax on top of federal income tax and the 15.3% "
          f"self-employment tax. Enter your own numbers in the calculator above.")

    q3 = f"What are the {name} income tax brackets for 2027?"
    if s["type"] == "none":
        a3 = f"{name} has no individual income tax brackets. The 2027 federal brackets (10% to 37%, standard deduction $16,600 single / $33,200 married filing jointly) still apply."
    elif s["type"] == "capital_gains_only":
        a3 = ("Washington has no earned-income brackets. Its capital gains tax is 7% on long-term capital gains above $278,000 "
              "and 9% above $1,000,000 (2026 schedule). Freelance profit is not capital gain.")
    else:
        a3 = (f"{name} single-filer brackets (tax year 2026 schedule, latest published): {brackets_sentence(s)} "
              f"Married filing jointly thresholds differ — see the bracket table on this page.")

    q4 = f"When are the 2027 quarterly estimated tax deadlines in {name}?"
    a4 = ("Federal estimated tax payments for 2027 are due Thursday, April 15, 2027; Tuesday, June 15, 2027; Wednesday, "
          "September 15, 2027; and Tuesday, January 18, 2028. State estimated tax dates can differ — confirm them with "
          f"{name}'s revenue department. The main calculator has a .ics download with all four federal dates.")
    return [(q1, a1), (q2, a2), (q3, a3), (q4, a4)]


def build_state(s):
    slug = s["slug"]
    path = f"states/{fname(slug)}"
    url = SITE + "/" + path
    name = s["name"]
    abbr = s["abbr"]
    d = oracle_v2.state_page(s, "60000", "5000", "single")

    title = f"{name} 1099 Tax Calculator 2027 — Self-Employment & State Tax | Newwave Pick"
    desc = (f"Free 2027 {name} 1099 tax calculator: federal income tax, 15.3% self-employment tax and "
            f"{range_text(s)}. See what to set aside each month and quarter.")
    if len(desc) > 200:
        desc = desc[:197].rstrip() + "…"

    faq = faq_for(s, d)
    ld = {"@context": "https://schema.org", "@graph": [
        app_ld(f"{name} 1099 Tax Calculator (2027)", url, desc,
               ["2027 federal income tax brackets and standard deduction",
                "15.3% self-employment tax with the $192,300 Social Security wage base",
                f"{name} state income tax: {state_type_text(s)}",
                "Monthly and quarterly set-aside for 2027"]),
        faq_ld(faq, url),
    ]}

    # hero copy
    if s["type"] == "none":
        lede = (f"Freelancers in {name} pay no state individual income tax. This 2027 calculator shows what you still owe — "
                f"federal income tax and the 15.3% self-employment tax — and the monthly amount to set aside for the four "
                f"quarterly deadlines.")
    elif s["type"] == "capital_gains_only":
        lede = ("Washington has no income tax on earned freelance income (the 7% capital gains tax above $278,000 is separate). "
                "This 2027 calculator shows the federal income tax and 15.3% self-employment tax a Washington freelancer "
                "still owes, and what to set aside each month and quarter.")
    elif s["type"] == "flat":
        lede = (f"{name} taxes freelance profit at a flat {pct(s['topRatePct'])} rate. This free 2027 calculator combines it with "
                f"federal income tax and the 15.3% self-employment tax, pre-filled for {name}, and shows what to set aside "
                f"each month and quarter.")
    else:
        lede = (f"{name} taxes freelance profit on {range_text(s)}. This free 2027 calculator combines {name} state income tax "
                f"with federal income tax and the 15.3% self-employment tax, and shows what to set aside each month and quarter.")

    facts = [
        ("State income tax", state_type_text(s)),
        ("Top marginal rate", pct(s["topRatePct"]) if s["type"] not in ("none", "capital_gains_only") else "—"),
        ("Brackets (single filer)", str(s["bracketCount"]) if s["type"] not in ("none", "capital_gains_only") else "—"),
        ("Standard deduction (single)", fact_value(s["standardDeduction"]["single"])),
        ("Personal exemption (single)", fact_value(s["personalExemption"]["single"], "None published" if s["type"] not in ("none", "capital_gains_only") else "—")),
        ("Local income taxes", s.get("localTaxNote") or "No local income taxes in the source data"),
    ]
    fact_html = "\n".join(
        f'        <div class="fact"><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in facts)

    if s["type"] in ("flat", "graduated"):
        rows = []
        for i, b in enumerate(s["single"]):
            nxt = s["single"][i + 1]["over"] if i + 1 < len(s["single"]) else None
            span = (f"${b['over']:,.0f} – ${nxt:,.0f}" if nxt is not None and b["over"] > 0 else
                    (f"First ${nxt:,.0f}" if nxt is not None else f"Over ${b['over']:,.0f}"))
            mj = s["mfj"][i] if i < len(s["mfj"]) else None
            mj_span = ""
            if mj is not None:
                mnext = s["mfj"][i + 1]["over"] if i + 1 < len(s["mfj"]) else None
                mj_span = (f"${mj['over']:,.0f} – ${mnext:,.0f}" if mnext is not None and mj["over"] > 0 else
                           (f"First ${mnext:,.0f}" if mnext is not None else f"Over ${mj['over']:,.0f}"))
            rows.append(f'          <tr><th scope="row">{pct(b["ratePct"], 3)}</th><td>{span}</td><td>{mj_span}</td></tr>')
        bracket_table = f"""      <div class="table-scroll">
        <table class="bracket-table">
          <thead><tr><th scope="col">Rate</th><th scope="col">Single: taxable income</th><th scope="col">Married filing jointly</th></tr></thead>
          <tbody>
{chr(10).join(rows)}
          </tbody>
        </table>
      </div>"""
    elif s["type"] == "capital_gains_only":
        cg = s.get("capitalGainsBrackets", [])
        rows = "".join(
            f'          <tr><th scope="row">{pct(b["ratePct"], 3)}</th><td>{"First $" + format(b["over"], ",.0f") if i == 0 else "Over $" + format(b["over"], ",.0f")}</td></tr>'
            for i, b in enumerate(cg))
        bracket_table = f"""      <div class="table-scroll">
        <table class="bracket-table">
          <thead><tr><th scope="col">Rate</th><th scope="col">Capital gains income (not earned income)</th></tr></thead>
          <tbody>
{rows}
          </tbody>
        </table>
      </div>"""
    else:
        bracket_table = '      <p class="hint">No state income tax brackets apply in this jurisdiction.</p>'

    # footnotes
    fnotes = []
    for ref in s.get("footnoteRefs", []) or []:
        txt = META["footnotes"].get(ref)
        if not txt:
            continue
        if len(txt) > 520:
            txt = txt[:517].rstrip() + "… (full note in the Tax Foundation source)"
        fnotes.append(f'          <li><span class="fn-ref">({esc(ref)})</span> {esc(txt)}</li>')
    fn_html = "\n".join(fnotes) if fnotes else '          <li>No special notes for this jurisdiction in the source table.</li>'

    # all-jurisdictions list for internal linking
    all_links = "\n".join(
        f'          <li><a href="{fname(x["slug"])}"{" aria-current=\"page\"" if x["abbr"] == abbr else ""}>{esc(x["name"])}</a></li>'
        for x in sorted(STATES, key=lambda z: z["name"]))

    if s["type"] == "none":
        state_hint = f"{esc(name)} levies no individual income tax, so the state line is $0. The calculator still applies the 2027 federal brackets and the 15.3% self-employment tax."
    elif s["type"] == "capital_gains_only":
        state_hint = "Washington taxes capital gains only (7% over $278,000, 9% over $1M) — not a freelancer&rsquo;s earned income — so the state line is $0 here. The calculator still applies the 2027 federal brackets and the 15.3% self-employment tax."
    else:
        state_hint = f"State tax is calculated automatically from {esc(name)}&rsquo;s published 2026 schedule ({esc(state_type_text(s))}) on an approximate state taxable income: net profit minus half the SE tax, the state standard deduction and personal exemption (tax year 2026 schedule — no separate 2027 state schedule was published as of Dec 31, 2026)."

    body = f"""  <section class="hero hero-compact">
    <div class="wrap hero-inner">
      <p class="kicker">Free tool · Tax year 2027 · {esc(abbr)}</p>
      <h1>{esc(name)} 1099 tax calculator <em>(2027)</em></h1>
      <p class="lede">{esc(lede)}</p>
      <ul class="hero-facts">
        <li>{esc(name)}: {esc(state_type_text(s))}</li>
        <li>2027 federal brackets &amp; $16,600 standard deduction</li>
        <li>$192,300 Social Security wage base</li>
      </ul>
    </div>
  </section>

  <section class="tool wrap" id="calc">
    <div class="tool-grid">
      <form class="card form-card" id="stateForm" novalidate autocomplete="off" onsubmit="return false">
        <p class="card-kicker">Step 1</p>
        <h2 class="card-title">Your 2027 {esc(name)} numbers</h2>

        <fieldset class="field">
          <legend class="label">Filing status</legend>
          <div class="seg" id="filingSeg" role="group" aria-label="Filing status">
            <button type="button" class="seg-btn is-active" data-value="single" aria-pressed="true">Single</button>
            <button type="button" class="seg-btn" data-value="mfj" aria-pressed="false">Married filing jointly</button>
          </div>
        </fieldset>

        <div class="field">
          <label class="label" for="grossInput">Gross freelance income <span class="label-soft">per year</span></label>
          <div class="money-input">
            <span class="prefix" aria-hidden="true">$</span>
            <input id="grossInput" name="gross" type="text" inputmode="decimal" value="60,000" spellcheck="false" aria-describedby="grossHint">
          </div>
          <p class="hint" id="grossHint">Revenue before business expenses.</p>
        </div>

        <div class="field field-last">
          <label class="label" for="expensesInput">Deductible business expenses <span class="label-soft">per year</span></label>
          <div class="money-input">
            <span class="prefix" aria-hidden="true">$</span>
            <input id="expensesInput" name="expenses" type="text" inputmode="decimal" value="5,000" spellcheck="false" aria-describedby="expensesHint">
          </div>
          <p class="hint" id="expensesHint">Software, home office, mileage, contractor pay — what goes on Schedule C.</p>
        </div>

        <p class="hint notice" id="stateModelHint">{state_hint} <a href="{TF_URL}" target="_blank" rel="noopener">Source</a></p>
      </form>

      <div class="result-col">
        <section class="result-card" aria-live="polite">
          <div class="result-top">
            <div>
              <p class="result-kicker">Estimated 2027 tax bill · {esc(name)}</p>
              <p class="result-total" id="stTotal" data-testid="stTotal">{money(d['totalTax'])}</p>
              <p class="result-sub"><span class="pill" id="stPill">{pct(d['effectiveRate'] * 100, 1)} effective rate</span></p>
            </div>
            <div class="donut-wrap" aria-hidden="true">
              <svg class="donut" viewBox="0 0 120 120" width="120" height="120">
                <circle class="donut-track" cx="60" cy="60" r="50"></circle>
                <circle class="donut-arc" cx="60" cy="60" r="50" stroke-dasharray="67.75 314.16"></circle>
              </svg>
              <span class="donut-label">{pct(d['effectiveRate'] * 100, 1)}</span>
            </div>
          </div>
          <dl class="stat-row">
            <div class="stat"><dt>Monthly set-aside</dt><dd id="stMonthly">{money(d['monthlySetAside'])}</dd></div>
            <div class="stat"><dt>Per quarter</dt><dd id="stQuarterly">{money(d['quarterlyPayment'])}</dd></div>
            <div class="stat"><dt>{esc(name)} income tax</dt><dd id="stStateTax">{money(d['stateTax'])}</dd></div>
          </dl>
          <dl class="stat-row stat-row-2">
            <div class="stat"><dt>Take-home after tax</dt><dd id="stTakeHome">{money(d['takeHome'])}</dd></div>
            <div class="stat"><dt>State taxable income</dt><dd id="stStateTaxable">{money(d['stateTaxable'])}</dd></div>
            <div class="stat"><dt>State effective rate</dt><dd id="stStateRate">{pct(d['stateRate'], 2)}</dd></div>
          </dl>
          <p class="result-note" id="stateTaxNote"></p>
        </section>

        <section class="card math-card">
          <p class="card-kicker">Where the money goes</p>
          <h2 class="card-title">The math, line by line</h2>
          <table class="math-table">
            <tbody>
              <tr><th scope="row">Gross income</th><td id="bGross">{money(60000)}</td></tr>
              <tr><th scope="row">Net profit <span class="soft">after expenses</span></th><td id="bNet">{money(55000)}</td></tr>
              <tr><th scope="row">Self-employment tax <span class="soft">15.3% × 92.35%</span></th><td id="bSE">{money(7771.25)}</td></tr>
              <tr><th scope="row">Federal income tax <span class="soft">2027 brackets</span></th><td id="bFed">{money(3885.72)}</td></tr>
              <tr><th scope="row">{esc(name)} income tax <span class="soft" id="bStateRate"></span></th><td id="bState">{money(d['stateTax'])}</td></tr>
              <tr class="row-total"><th scope="row">Total estimated tax</th><td id="bTotal">{money(d['totalTax'])}</td></tr>
              <tr><th scope="row">Take-home after tax</th><td id="bTake">{money(d['takeHome'])}</td></tr>
            </tbody>
          </table>
        </section>

        <section class="card deadline-card">
          <p class="card-kicker">Stay out of the penalty</p>
          <h2 class="card-title">2027 federal estimated tax deadlines</h2>
          <p class="card-lede">The IRS wants four payments during the year, not one big check in April. Each date below carries a quarter of this estimate.</p>
          <ol class="deadline-list">
            <li><span class="dl-q">Q1</span><span class="dl-date">Thursday, April 15, 2027</span><span class="dl-amt" id="qAmt0">{money(d['quarterlyPayment'])}</span></li>
            <li><span class="dl-q">Q2</span><span class="dl-date">Tuesday, June 15, 2027</span><span class="dl-amt" id="qAmt1">{money(d['quarterlyPayment'])}</span></li>
            <li><span class="dl-q">Q3</span><span class="dl-date">Wednesday, September 15, 2027</span><span class="dl-amt" id="qAmt2">{money(d['quarterlyPayment'])}</span></li>
            <li><span class="dl-q">Q4</span><span class="dl-date">Tuesday, January 18, 2028</span><span class="dl-amt" id="qAmt3">{money(d['quarterlyPayment'])}</span></li>
          </ol>
          <a class="btn btn-outline btn-block" href="{PREFIX}index.html#tool">Download the four 2027 dates (.ics) on the main calculator →</a>
        </section>

{lead_form(PREFIX, "states/" + fname(slug))}
{pass_cta(PREFIX)}
      </div>
    </div>
  </section>

  <section class="explainer wrap" aria-labelledby="facts-title">
    <p class="kicker">State facts</p>
    <h2 class="section-title" id="facts-title">How {esc(name)} taxes 1099 income in 2027</h2>
    <dl class="fact-grid">
{fact_html}
    </dl>
{bracket_table}
    <h3 class="sub-title">Notes from the source table</h3>
    <ul class="footnote-list">
{fn_html}
    </ul>
    <p class="hint notice">State figure version: <strong>tax year 2026 schedule, as of January 1, 2026</strong> (Tax Foundation, published February 17, 2026). As of December 31, 2026 no state had published a separate tax-year-2027 schedule; states that index brackets for inflation will adjust the 2027 figures when their revenue departments publish them. {esc(META['modelNote'])}</p>
  </section>

{faq_section(faq, f"{name} freelancer tax questions, answered plainly")}
{related_tools(PREFIX, '')}
  <section class="explainer wrap" aria-labelledby="all-states-title">
    <p class="kicker">50 states + DC</p>
    <h2 class="section-title" id="all-states-title">Compare another state&rsquo;s 1099 tax guide</h2>
    <details class="all-states">
      <summary>All 51 state 1099 tax calculators (2027)</summary>
      <ul class="state-grid state-grid-compact">
{all_links}
      </ul>
    </details>
  </section>
"""
    sources = [
        ("Tax Foundation — State Individual Income Tax Rates and Brackets, 2026", TF_URL, "published Feb 17, 2026 · data as of Jan 1, 2026"),
        ("Tax Foundation — 2026 State Individual Income Tax Rates & Brackets (spreadsheet)", TF_XLSX, ""),
        ("IRS IR-2026-133 — 2027 inflation adjustments", "https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2027-taxpayers-continue-to-benefit-from-the-working-families-tax-cuts", "Nov 5, 2026"),
        ("IRS Rev. Proc. 2026-35 (PDF) — 2027 rate tables, standard deduction", "https://www.irs.gov/pub/irs-drop/rp-26-35.pdf", "Nov 2026"),
        ("SSA — 2027 COLA fact sheet ($192,300 wage base)", "https://www.ssa.gov/cola/factsheets/2027.html", "Oct 14, 2026"),
        ("IRS Publication 509 (2027) — Tax Calendars", "https://www.irs.gov/pub/irs-pdf/p509.pdf", "Nov 24, 2026"),
    ]
    disclaimer = (f"Educational estimate, not tax advice — check IRS.gov, {name}&rsquo;s revenue department or a CPA. State rates come from the "
                  f"Tax Foundation 2026 compilation and can change; {name} credits, phase-outs and local taxes are not modeled. Verified December 31, 2026.")

    nav = [("Home", PREFIX + "index.html"), ("State guides", PREFIX + "index.html#states"), (f"{name} 1099 tax calculator", None)]
    doc = (
        head(title, desc, path, ld, PREFIX)
        + f'<body data-state="{esc(abbr)}" data-state-slug="{esc(slug)}">\n'
        + '<a class="skip-link" href="#calc">Skip to the calculator</a>\n'
        + header(PREFIX)
        + breadcrumb(nav)
        + "<main>\n"
        + body
        + source_section(sources, disclaimer)
        + "</main>\n"
        + footer(PREFIX)
        + f'\n<script>window.NW_STATE = {json.dumps(s, ensure_ascii=False, separators=(",", ":"))};</script>\n'
        + f'<script src="{PREFIX}assets/calc.js"></script>\n<script src="{PREFIX}assets/state-page.js"></script>\n<script src="{PREFIX}assets/lead-form.js" defer></script>\n</body>\n</html>\n'
    )
    (ROOT / "states" / fname(slug)).write_text(doc, encoding="utf-8")
    return path


def main():
    (ROOT / "states").mkdir(exist_ok=True)
    out = [build_state(s) for s in STATES]
    print(f"wrote {len(out)} state pages into states/")


if __name__ == "__main__":
    main()
