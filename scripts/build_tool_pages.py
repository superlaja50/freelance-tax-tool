#!/usr/bin/env python3
"""Generate the four standalone 2027 calculators in tools/ plus the tools hub page.

Run: python3 scripts/build_tool_pages.py
Outputs: tools/1099-vs-w2.html, tools/s-corp-salary.html, tools/late-fee-gross-up.html,
         tools/safe-harbor.html, tools/index.html
"""
from pathlib import Path

from common_html import (SITE, app_ld, breadcrumb, esc, faq_ld, faq_section, footer, head, header,
                         lead_form, pass_cta, related_tools, source_section)

ROOT = Path(__file__).resolve().parent.parent
PREFIX = "../"

IRS_SOURCES = [
    ("IRS IR-2026-133 — 2027 inflation adjustments", "https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2027-taxpayers-continue-to-benefit-from-the-working-families-tax-cuts", "Nov 5, 2026"),
    ("IRS Rev. Proc. 2026-35 (PDF) — 2027 rate tables, standard deduction", "https://www.irs.gov/pub/irs-drop/rp-26-35.pdf", "Nov 2026"),
    ("SSA — 2027 COLA fact sheet ($192,300 wage base)", "https://www.ssa.gov/cola/factsheets/2027.html", "Oct 14, 2026"),
    ("IRS Topic no. 560 — Additional Medicare Tax", "https://www.irs.gov/taxtopics/tc560", ""),
    ("IRS — Self-employment tax (Social Security and Medicare taxes)", "https://www.irs.gov/businesses/small-businesses-self-employed/self-employment-tax-social-security-and-medicare-taxes", ""),
]
FEE_SOURCES = [
    ("PayPal — Merchant and Business Fees (US)", "https://www.paypal.com/us/business/paypal-business-fees", "updated Nov 4, 2026"),
    ("Stripe — Pricing (US cards 2.9% + $0.30)", "https://stripe.com/pricing", "checked Dec 31, 2026"),
    ("Stripe — ACH Direct Debit (0.8%, $5.00 cap)", "https://stripe.com/payments/us-bank-payments", "checked Dec 31, 2026"),
    ("Wise Business — Receiving fees", "https://wise.com/us/pricing/business/receive", "checked Dec 31, 2026"),
    ("Wise Business — Card payment link fees", "https://wise.com/help/articles/2ns36RddtM1kAb5vbWxGMx/getting-paid-to-your-wise-business-by-card-apple-pay-or-google-pay", "checked Dec 31, 2026"),
]
PLATFORM_SOURCES = [
    ("Upwork Help — Learn about the Freelancer Service Fee (0%–15% per contract)", "https://support.upwork.com/hc/en-us/articles/211062538-Learn-about-the-Freelancer-Service-Fee", "checked Dec 31, 2026"),
    ("Fiverr Help — Your earnings page (you earn 80% of the purchase amount)", "https://help.fiverr.com/hc/en-us/articles/9234443621137-Your-earnings-page", "checked Dec 31, 2026"),
]
SAFE_HARBOR_SOURCES = [
    ("IRS FAQ — Estimated tax for individuals (90% / 100% / 110% safe harbor)", "https://www.irs.gov/faqs/estimated-tax/individuals/individuals", "updated Sep 29, 2026"),
    ("IRS Topic no. 306 — Penalty for underpayment of estimated tax", "https://www.irs.gov/taxtopics/tc306", "updated Sep 24, 2026"),
    ("Form 1040-ES, Estimated Tax for Individuals (PDF)", "https://www.irs.gov/pub/irs-pdf/f1040es.pdf", ""),
    ("IRS Publication 509 (2027) — Tax Calendars", "https://www.irs.gov/pub/irs-pdf/p509.pdf", "Nov 24, 2026"),
]


def page(slug, title, desc, app_name, features, faq_items, body, sources, disclaimer, breadcrumb_label):
    path = f"tools/{slug}.html"
    url = SITE + "/" + path
    ld = {"@context": "https://schema.org", "@graph": [
        app_ld(app_name, url, desc, features),
        faq_ld(faq_items, url),
    ]}
    nav = [
        ("Home", PREFIX + "index.html"),
        ("Free tools", PREFIX + "tools/index.html"),
        (breadcrumb_label, None),
    ]
    html_doc = (
        head(title, desc, path, ld, PREFIX)
        + f'<body data-tool="{slug}">\n'
        + '<a class="skip-link" href="#calc">Skip to the calculator</a>\n'
        + header(PREFIX)
        + breadcrumb(nav)
        + "<main>\n"
        + body
        + source_section(sources, disclaimer)
        + "</main>\n"
        + footer(PREFIX)
        + '\n<noscript><div class="wrap noscript-note">This calculator needs JavaScript to run. All of the math happens in your browser — nothing is sent to a server.</div></noscript>\n'
        + f'<script src="{PREFIX}assets/calc.js"></script>\n<script src="{PREFIX}assets/tools.js"></script>\n<script src="{PREFIX}assets/lead-form.js" defer></script>\n</body>\n</html>\n'
    )
    (ROOT / "tools" / f"{slug}.html").write_text(html_doc, encoding="utf-8")
    return path


# =====================================================================================
# 1. 1099 vs W-2
# =====================================================================================
def build_1099_vs_w2():
    faq = [
        ("Is a 1099 contract worth more than a W-2 salary in 2027?",
         "Not at the same gross. A 1099 contractor pays the full <strong>15.3% self-employment tax</strong> on 92.35% of net profit, while a W-2 employee pays only the <strong>7.65% employee share</strong> of FICA — the employer pays the other 7.65% on top of the salary. On top of that a W-2 job usually carries health insurance, a retirement match and paid leave. Enter both numbers above: the calculator shows the exact take-home gap and the two equivalent rates."),
        ("Why does a 1099 contractor pay more Social Security and Medicare tax?",
         "A sole proprietor is both employer and employee, so the 15.3% self-employment tax covers both halves: 12.4% Social Security on net earnings up to the 2027 wage base of <strong>$192,300</strong> plus 2.9% Medicare with no cap (and 0.9% additional Medicare above $200,000 single / $250,000 married filing jointly). You get to deduct half of the self-employment tax against income tax, which this calculator applies automatically."),
        ("How much more should I charge as a 1099 to match a W-2 salary?",
         "Use the &ldquo;1099 contract to match this W-2&rdquo; figure above. It is the gross a 1099 contract needs to bill to leave the same take-home after federal income tax, self-employment tax and state tax. It does not include health insurance, retirement match or unpaid time off — add those on top when you set your rate."),
        ("Does the 2027 Social Security wage base change the comparison?",
         "Yes, at high incomes. Social Security tax stops at <strong>$192,300</strong> of 2027 wages / net earnings, and above that only the 2.9% Medicare part (plus 0.9% additional Medicare over the threshold) keeps going. The 1099-vs-W-2 gap therefore shrinks once earnings pass the wage base."),
        ("Do business expenses change the answer?",
         "For a 1099 contractor, yes: ordinary business expenses come off gross income first, lowering net profit, self-employment tax and income tax. A W-2 employee is paid on salary with no deduction for ordinary job costs. Enter your deductible expenses in the 1099 column to see the effect."),
        ("Is this 1099 vs W-2 calculator tax advice?",
         "No. It is an educational estimate using the 2027 federal brackets and standard deduction (IRS Rev. Proc. 2026-35), the 2027 Social Security wage base and a flat state rate you enter. It does not include credits, the QBI deduction, other household income, benefits or local taxes. Check IRS.gov or a CPA for your situation."),
    ]
    body = f"""  <section class="hero hero-compact">
    <div class="wrap hero-inner">
      <p class="kicker">Free tool · Tax year 2027</p>
      <h1>1099 vs W-2: which one actually pays more in 2027?</h1>
      <p class="lede">Same gross, two ways to be paid. Put a 1099 contract next to a W-2 salary offer and see federal income tax, FICA or the 15.3% self-employment tax, and state tax side by side &mdash; then the W-2 salary a 1099 contract really matches, and the 1099 rate a salary really needs. No sign-up, nothing leaves your browser.</p>
      <ul class="hero-facts">
        <li>2027 IRS brackets &amp; $16,600 standard deduction</li>
        <li>$192,300 Social Security wage base</li>
        <li>SE tax 15.3% vs employee FICA 7.65%</li>
      </ul>
    </div>
  </section>

  <section class="tool wrap" id="calc">
    <div class="tool-grid">
      <form class="card form-card" id="compareForm" novalidate autocomplete="off" onsubmit="return false">
        <p class="card-kicker">Step 1</p>
        <h2 class="card-title">Your two options</h2>

        <fieldset class="field">
          <legend class="label">Filing status</legend>
          <div class="seg" id="filingSeg" role="group" aria-label="Filing status">
            <button type="button" class="seg-btn is-active" data-value="single" aria-pressed="true">Single</button>
            <button type="button" class="seg-btn" data-value="mfj" aria-pressed="false">Married filing jointly</button>
          </div>
        </fieldset>

        <div class="field">
          <label class="label" for="contractGross">1099 contract income <span class="label-soft">gross, per year</span></label>
          <div class="money-input">
            <span class="prefix" aria-hidden="true">$</span>
            <input id="contractGross" name="contractGross" type="text" inputmode="decimal" value="80,000" spellcheck="false" aria-describedby="contractHint">
          </div>
          <p class="hint" id="contractHint">Everything the client pays you before business expenses.</p>
        </div>

        <div class="field">
          <label class="label" for="expenses">Deductible business expenses <span class="label-soft">1099 only, per year</span></label>
          <div class="money-input">
            <span class="prefix" aria-hidden="true">$</span>
            <input id="expenses" name="expenses" type="text" inputmode="decimal" value="0" spellcheck="false" aria-describedby="expensesHint">
          </div>
          <p class="hint" id="expensesHint">Software, home office, mileage, contractor pay &mdash; what goes on Schedule C.</p>
        </div>

        <div class="field">
          <label class="label" for="salary">W-2 salary offer <span class="label-soft">per year</span></label>
          <div class="money-input">
            <span class="prefix" aria-hidden="true">$</span>
            <input id="salary" name="salary" type="text" inputmode="decimal" value="80,000" spellcheck="false" aria-describedby="salaryHint">
          </div>
          <p class="hint" id="salaryHint">Gross salary before withholding. The employer pays its own 7.65% FICA on top.</p>
        </div>

        <div class="field field-last">
          <label class="label" for="stateRate">State income tax <span class="label-soft">flat estimate</span></label>
          <div class="pct-input">
            <input id="stateRate" name="stateRate" type="text" inputmode="decimal" value="5" spellcheck="false" aria-describedby="stateHint">
            <span class="suffix" aria-hidden="true">%</span>
          </div>
          <p class="hint" id="stateHint">Applied to net profit (1099) or salary (W-2). Enter 0 for TX, FL, WA, NV, TN, SD, WY, NH, AK. <a href="../index.html#states">State guides &rarr;</a></p>
        </div>
      </form>

      <div class="result-col">
        <section class="result-card" aria-live="polite">
          <div class="result-top">
            <div>
              <p class="result-kicker" id="cmpKicker">Same-Gross Take-Home</p>
              <p class="result-total" id="cmpBig">$3,940.24</p>
              <p class="result-sub"><span class="pill" id="cmpPill">W-2 salary leaves $3,940.24 more</span></p>
            </div>
          </div>
          <dl class="stat-row">
            <div class="stat"><dt>1099 take-home</dt><dd id="stat1099Take">$57,450.26</dd></div>
            <div class="stat"><dt>W-2 take-home</dt><dd id="statW2Take">$61,390.50</dd></div>
            <div class="stat"><dt>Difference</dt><dd id="statDiff">−$3,940.24</dd></div>
          </dl>
          <p class="result-note" id="cmpNote">On these numbers the W-2 salary keeps more.</p>
        </section>

        <section class="card equiv-card" aria-labelledby="equiv-title">
          <p class="card-kicker">What the other side has to pay</p>
          <h2 class="card-title" id="equiv-title">The equivalent salary and rate</h2>
          <div class="equiv-grid">
            <div class="equiv-item">
              <p class="equiv-label">W-2 salary that matches this 1099 contract</p>
              <p class="equiv-value" id="eqW2">$73,971</p>
              <p class="hint" id="eqW2Note"></p>
            </div>
            <div class="equiv-item">
              <p class="equiv-label">1099 contract that matches this W-2 salary</p>
              <p class="equiv-value" id="eqGross">$86,521</p>
              <p class="equiv-mark" id="eqMarkup">+8.2% on the W-2 salary</p>
              <p class="hint" id="eqGrossNote"></p>
            </div>
          </div>
        </section>

        <section class="card math-card">
          <p class="card-kicker">Line by line</p>
          <h2 class="card-title">Same gross, two tax bills</h2>
          <table class="math-table">
            <tbody id="cmpTable"></tbody>
          </table>
          <p class="hint">Employee FICA is 6.2% Social Security up to $192,300 plus 1.45% Medicare (and 0.9% additional Medicare above $200,000 single / $250,000 married). The 1099 side pays 15.3% &times; 92.35% of net profit and deducts half of it. Not modeled: QBI, credits, health insurance, retirement match, paid leave, local taxes, other household income.</p>
        </section>

{lead_form(PREFIX, "tools/1099-vs-w2.html")}
{pass_cta(PREFIX)}
      </div>
    </div>
  </section>

{faq_section(faq, "1099 vs W-2, answered plainly")}
{related_tools(PREFIX, "1099-vs-w2")}
"""
    return page(
        "1099-vs-w2",
        "1099 vs W-2 Calculator 2027 — Take-Home Pay Comparison | Newwave Pick",
        "Free 2027 1099 vs W-2 calculator: compare take-home pay after federal tax, 15.3% self-employment tax or 7.65% employee FICA, and state tax. See the W-2 salary a 1099 contract matches.",
        "1099 vs W-2 Take-Home Calculator (2027)",
        ["1099 vs W-2 take-home comparison on the same gross", "2027 federal brackets and standard deduction",
         "Employee FICA vs self-employment tax with the $192,300 wage base", "W-2 salary equivalent of a 1099 contract and 1099 rate equivalent of a salary"],
        faq, body, IRS_SOURCES,
        "Educational estimate, not tax advice — check IRS.gov or a CPA. Figures verified December 31, 2026 and can change.",
        "1099 vs W-2 calculator",
    )


# =====================================================================================
# 2. S-corp salary
# =====================================================================================
def build_s_corp():
    faq = [
        ("How much salary should an S-corp owner take in 2027?",
         "The IRS requires <strong>reasonable compensation</strong> &mdash; the salary an owner would be paid for the same work by another employer. There is no fixed percentage or dollar rule. A common planning approach is to set the salary at what it would cost to replace yourself (a market salary for the role, in your area), take the rest as a distribution, and document how you picked it. The ratio check on this page is a rough flag, not a legal standard."),
        ("How much does an S-corp save on taxes in 2027?",
         "Only payroll tax on the profit you leave in the business as a distribution. A sole proprietor pays 15.3% &times; 92.35% &asymp; 14.13% self-employment tax on all net profit. An S-corp pays Social Security and Medicare (15.3% combined, employer + employee) on the W-2 salary only, and nothing on the distribution. So a $150,000 profit with an $80,000 salary saves roughly $8,000 a year before admin costs &mdash; the calculator above gives your exact figure and the state and federal income-tax side."),
        ("Why did the calculator lower my salary?",
         "The salary plus the employer payroll tax on it has to fit inside the profit. If you enter a salary close to or above profit, the tool caps it at the largest salary that fits and shows a notice. A salary at that level leaves nothing to take as a distribution, which deletes the saving."),
        ("Do S-corp distributions pay self-employment tax?",
         "No. Distributions to an S-corp shareholder are not subject to self-employment tax, provided the salary is reasonable. They are still taxable income to you (reported on Schedule K-1) and are included in the federal and state income tax lines here."),
        ("What extra costs does an S-corp add?",
         "Form 1120-S and a state S-corp return (often $800&ndash;$2,000 a year from a CPA), payroll processing, bookkeeping, and annual state report or franchise fees. Enter your own estimate in &ldquo;Extra S-corp admin costs&rdquo; &mdash; the default is $1,500. The S-corp only pays off when the payroll-tax saving beats those costs."),
        ("What does this S-corp calculator leave out?",
         "The QBI deduction (applies to sole proprietors on net profit and to S-corp shareholders on the distribution), credits, retirement plan contributions, the additional 0.9% Medicare surtax details, state PTE or minimum taxes, and reasonable-compensation penalties. It is an educational estimate, not tax advice &mdash; review an S-corp election with a CPA."),
    ]
    body = f"""  <section class="hero hero-compact">
    <div class="wrap hero-inner">
      <p class="kicker">Free tool · Tax year 2027</p>
      <h1>S-corp salary vs sole proprietor: how much payroll tax can you really save in 2027?</h1>
      <p class="lede">Type your net profit and the W-2 salary you would take from an S-corp. The calculator compares payroll taxes on the salary alone (employer + employee FICA) with the 15.3% self-employment tax a sole proprietor pays on the whole profit, adds federal and state income tax, subtracts the extra S-corp admin costs &mdash; and flags when the salary looks too low to be &ldquo;reasonable compensation&rdquo;. No sign-up.</p>
      <ul class="hero-facts">
        <li>2027 brackets &amp; $16,600 standard deduction</li>
        <li>$192,300 Social Security wage base</li>
        <li>Reasonable-compensation sanity check</li>
      </ul>
    </div>
  </section>

  <section class="tool wrap" id="calc">
    <div class="tool-grid">
      <form class="card form-card" id="scorpForm" novalidate autocomplete="off" onsubmit="return false">
        <p class="card-kicker">Step 1</p>
        <h2 class="card-title">Your numbers</h2>

        <fieldset class="field">
          <legend class="label">Filing status</legend>
          <div class="seg" id="filingSeg" role="group" aria-label="Filing status">
            <button type="button" class="seg-btn is-active" data-value="single" aria-pressed="true">Single</button>
            <button type="button" class="seg-btn" data-value="mfj" aria-pressed="false">Married filing jointly</button>
          </div>
        </fieldset>

        <div class="field">
          <label class="label" for="profit">Net profit before your salary <span class="label-soft">per year</span></label>
          <div class="money-input">
            <span class="prefix" aria-hidden="true">$</span>
            <input id="profit" name="profit" type="text" inputmode="decimal" value="150,000" spellcheck="false" aria-describedby="profitHint">
          </div>
          <p class="hint" id="profitHint">Gross income minus ordinary business expenses. This is the whole pie: salary + employer payroll tax + distribution.</p>
        </div>

        <div class="field">
          <label class="label" for="salary">W-2 salary from the S-corp <span class="label-soft">reasonable compensation</span></label>
          <div class="money-input">
            <span class="prefix" aria-hidden="true">$</span>
            <input id="salary" name="salary" type="text" inputmode="decimal" value="80,000" spellcheck="false" aria-describedby="salaryHint">
          </div>
          <p class="hint" id="salaryHint">What you would pay someone else to do your job. The rest of profit comes out as a distribution with no payroll tax.</p>
        </div>

        <div class="field">
          <label class="label" for="stateRate">State income tax <span class="label-soft">flat estimate</span></label>
          <div class="pct-input">
            <input id="stateRate" name="stateRate" type="text" inputmode="decimal" value="5" spellcheck="false" aria-describedby="stateHint">
            <span class="suffix" aria-hidden="true">%</span>
          </div>
          <p class="hint" id="stateHint">Applied to wages + distributions (the sole-proprietor side applies it to net profit). <a href="../index.html#states">State guides &rarr;</a></p>
        </div>

        <div class="field field-last">
          <label class="label" for="adminCosts">Extra S-corp admin costs <span class="label-soft">per year</span></label>
          <div class="money-input">
            <span class="prefix" aria-hidden="true">$</span>
            <input id="adminCosts" name="adminCosts" type="text" inputmode="decimal" value="1,500" spellcheck="false" aria-describedby="adminHint">
          </div>
          <p class="hint" id="adminHint">1120-S return, payroll service, bookkeeping, state annual report or franchise fee. Typical: $1,000&ndash;$2,500.</p>
        </div>
      </form>

      <div class="result-col">
        <section class="result-card" aria-live="polite">
          <div class="result-top">
            <div>
              <p class="result-kicker">Estimated annual saving vs sole proprietor</p>
              <p class="result-total" id="scorpBig">+$6,685.81</p>
              <p class="result-sub"><span class="pill" id="scorpPill">Net after $1,500 admin costs</span></p>
            </div>
          </div>
          <dl class="stat-row">
            <div class="stat"><dt>Sole proprietor total tax</dt><dd id="statSoleTax">$50,526.01</dd></div>
            <div class="stat"><dt>S-corp total tax</dt><dd id="statScorpTax">$42,340.20</dd></div>
            <div class="stat"><dt>Net annual saving</dt><dd id="statNetSavings">$6,685.81</dd></div>
          </dl>
          <p class="result-note" id="scorpNote"></p>
        </section>

        <section class="card math-card">
          <p class="card-kicker">Side by side</p>
          <h2 class="card-title">Sole proprietor vs S-corp with this salary</h2>
          <table class="math-table">
            <tbody id="scorpTable"></tbody>
          </table>
        </section>

        <section class="card notice-card" aria-label="Reasonable compensation check">
          <p class="card-kicker">Reasonable-compensation check</p>
          <h2 class="card-title">Things to check before electing S-corp</h2>
          <div id="scorpNotice"></div>
        </section>

{lead_form(PREFIX, "tools/s-corp-salary.html")}
{pass_cta(PREFIX)}
      </div>
    </div>
  </section>

{faq_section(faq, "S-corp salary questions, answered plainly")}
{related_tools(PREFIX, "s-corp-salary")}
"""
    return page(
        "s-corp-salary",
        "S-Corp Salary Calculator 2027 — Payroll Tax vs Sole Proprietor | Newwave Pick",
        "Free 2027 S-corp salary calculator: compare reasonable salary payroll tax with the 15.3% self-employment tax a sole proprietor pays, add federal and state income tax and admin costs, and see the net annual saving.",
        "S-Corp Salary vs Sole Proprietor Calculator (2027)",
        ["S-corp salary vs sole proprietor comparison for 2027", "Employer + employee FICA on the salary only",
         "2027 federal brackets, standard deduction and $192,300 wage base", "Reasonable-compensation ratio check and admin-cost break-even"],
        faq, body, IRS_SOURCES + [
            ("IRS — S-corporations (Shareholder's reasonable compensation)", "https://www.irs.gov/businesses/small-businesses-self-employed/s-corporations", ""),
            ("IRS Form 2553 — electing S-corporation status", "https://www.irs.gov/forms-pubs/about-form-2553", ""),
        ],
        "Educational estimate, not tax advice — S-corp elections, reasonable compensation and QBI rules are fact-specific; review them with a CPA. Figures verified December 31, 2026 and can change.",
        "S-corp salary calculator",
    )


# =====================================================================================
# 3. Late fee + gross-up
# =====================================================================================
def build_late_fee():
    faq = [
        ("How do I charge a client the credit card fee (gross-up)?",
         "Work backward from the amount you want to keep. For a percentage fee, invoice = (amount you want + fixed fee) &divide; (1 &minus; percentage). For example, a processor at 2.9% + $0.30 on a $1,000 target needs $1,030.18 on the invoice. This calculator does that division for PayPal, Stripe card, Stripe ACH (with its $5 cap), Wise card and Wise bank transfer, plus Upwork and Fiverr, and rounds the invoice up to the cent."),
        ("What is a fair late fee on an invoice?",
         "Many freelance contracts use <strong>1%&ndash;1.5% per month</strong> (12%&ndash;18% a year) on an unpaid balance, often after a short grace period. A late fee is only enforceable if your contract or invoice terms put the client on notice, and some states cap late charges on business invoices &mdash; check your contract and your state&rsquo;s limits before you bill one. The default here is 1.5% per month, simple interest, which you can change."),
        ("Why does the fee show up twice: on the base invoice and on the total?",
         "Processors charge their percentage on the whole amount the client sends, including the late fee. So the tool first grosses up the base invoice so the fee is covered, adds the late fee on top, then applies the processor fee to the final total. The table shows both the fee on the total and the late fee you actually keep."),
        ("How much do Upwork and Fiverr take?",
         "Fiverr keeps <strong>20%</strong> of every completed order (Gig Extras and tips included) &mdash; you earn 80%. Upwork charges a <strong>variable 0%&ndash;15% freelancer service fee</strong> set per contract; 10% is common, so the tool shows 10% by default and lets you type your contract&rsquo;s own rate. Their fees come out of what the client pays through the platform, so gross up your price there the same way."),
        ("Can I use Stripe ACH for an international client?",
         "No. ACH Direct Debit pulls from US bank accounts only, so the calculator marks it unavailable for international clients. For international clients compare Stripe card (4.4% + $0.30), PayPal (4.99% + $0.49), Wise card (4.2% + $0.30) or a Wise bank transfer ($6.11 flat per USD wire)."),
        ("Is a late fee taxable income?",
         "Yes &mdash; a late fee you keep is ordinary freelance income reported on Schedule C, just like the invoice itself. This tool only works out the invoice amount; the main calculator estimates the tax to set aside on it."),
    ]
    processor_options = """<option value="paypal-invoice" selected>PayPal · Invoice / Checkout — 3.49% + $0.49 (intl 4.99% + $0.49)</option>
            <option value="stripe-card">Stripe · Card payment — 2.9% + $0.30 (intl 4.4% + $0.30)</option>
            <option value="stripe-ach">Stripe · ACH Direct Debit — 0.8%, $5.00 cap (US only)</option>
            <option value="wise-card">Wise · Card payment link — 2.9% + $0.30 (intl 4.2% + $0.30)</option>
            <option value="wise-bank">Wise · Bank / Wise transfer — free domestic, $6.11 intl wire</option>
            <option value="upwork">Upwork · Freelancer service fee — 0%–15% per contract (10% shown)</option>
            <option value="fiverr">Fiverr · Seller fee — 20% of every order</option>"""
    body = f"""  <section class="hero hero-compact">
    <div class="wrap hero-inner">
      <p class="kicker">Free tool · Tax year 2027</p>
      <h1>Invoice late fee + processor fee gross-up calculator</h1>
      <p class="lede">The client is late and paying by card, PayPal, Stripe, Wise &mdash; or through Upwork or Fiverr. Type the amount you want to actually land in your bank. This calculator grosses the invoice up so the processor fee is covered, adds your late fee on top, and tells you exactly what to send. No sign-up, nothing leaves your browser.</p>
      <ul class="hero-facts">
        <li>PayPal · Stripe · Stripe ACH · Wise</li>
        <li>Upwork 0%&ndash;15% · Fiverr 20%</li>
        <li>Simple or monthly-compounded late fee</li>
      </ul>
    </div>
  </section>

  <section class="tool wrap" id="calc">
    <div class="tool-grid">
      <form class="card form-card" id="lateForm" novalidate autocomplete="off" onsubmit="return false">
        <p class="card-kicker">Step 1</p>
        <h2 class="card-title">Your invoice</h2>

        <fieldset class="field">
          <legend class="label">Client location</legend>
          <div class="seg" id="paymentSeg" role="group" aria-label="Client location">
            <button type="button" class="seg-btn is-active" data-value="domestic" aria-pressed="true">Domestic (US)</button>
            <button type="button" class="seg-btn" data-value="international" aria-pressed="false">International</button>
          </div>
        </fieldset>

        <div class="field">
          <label class="label" for="netTarget">Amount you want to land in your bank</label>
          <div class="money-input">
            <span class="prefix" aria-hidden="true">$</span>
            <input id="netTarget" name="netTarget" type="text" inputmode="decimal" value="1,000" spellcheck="false" aria-describedby="netHint">
          </div>
          <p class="hint" id="netHint">What you need to keep after the processor takes its cut. The invoice is worked backward from this number.</p>
        </div>

        <div class="field">
          <label class="label" for="processor">How the client pays you</label>
          <select id="processor" name="processor" class="select-input" aria-describedby="processorHint">
            {processor_options}
          </select>
          <p class="hint" id="processorHint">Rates checked December 31, 2026 against each provider&rsquo;s published US fee page.</p>
        </div>

        <div class="field" id="customWrap" hidden>
          <label class="label" for="customPercent">Your Upwork contract fee <span class="label-soft">% shown on your offer</span></label>
          <div class="pct-input">
            <input id="customPercent" name="customPercent" type="text" inputmode="decimal" value="" placeholder="e.g. 10" spellcheck="false" aria-describedby="customHint">
            <span class="suffix" aria-hidden="true">%</span>
          </div>
          <p class="hint" id="customHint">Upwork sets a rate between 0% and 15% per contract. Leave blank to use 10%.</p>
        </div>

        <div class="field-row">
          <div class="field">
            <label class="label" for="lateRate">Late fee <span class="label-soft">% per month</span></label>
            <div class="pct-input">
              <input id="lateRate" name="lateRate" type="text" inputmode="decimal" value="1.5" spellcheck="false" aria-describedby="lateHint">
              <span class="suffix" aria-hidden="true">%</span>
            </div>
            <p class="hint" id="lateHint">1%&ndash;1.5% a month is common (12%&ndash;18% a year).</p>
          </div>
          <div class="field">
            <label class="label" for="daysLate">Days late</label>
            <input id="daysLate" name="daysLate" class="text-input" type="text" inputmode="numeric" value="30" spellcheck="false">
            <p class="hint">Days past the due date.</p>
          </div>
          <div class="field">
            <label class="label" for="graceDays">Grace period <span class="label-soft">days</span></label>
            <input id="graceDays" name="graceDays" class="text-input" type="text" inputmode="numeric" value="0" spellcheck="false">
            <p class="hint">No fee for the first few days.</p>
          </div>
        </div>

        <div class="field field-last">
          <label class="check-label" for="compound">
            <input id="compound" name="compound" type="checkbox">
            <span>Compound the late fee monthly (interest on the late fee)</span>
          </label>
          <p class="hint">Left unchecked the late fee is simple interest: principal &times; monthly rate &times; months (a 30-day month).</p>
        </div>
      </form>

      <div class="result-col">
        <section class="result-card" aria-live="polite">
          <div class="result-top">
            <div>
              <p class="result-kicker" id="lgKicker">Total invoice to send</p>
              <p class="result-total" id="lgBig">$1,052.22</p>
              <p class="result-sub"><span class="pill" id="lgPill">PayPal · Invoice / Checkout · 3.49% + $0.49</span></p>
            </div>
          </div>
          <dl class="stat-row">
            <div class="stat"><dt>Gross-up base invoice</dt><dd id="statBase">$1,036.67</dd></div>
            <div class="stat"><dt>Late fee</dt><dd id="statLate">$15.55</dd></div>
            <div class="stat"><dt>Lands in your bank</dt><dd id="statReceived">$1,015.01</dd></div>
          </dl>
          <p class="result-note" id="lgNote"></p>
        </section>

        <p class="hint notice" id="lgUnavailable" hidden></p>

        <div id="lgContent" class="result-col">
          <section class="card math-card">
            <p class="card-kicker">Where every cent goes</p>
            <h2 class="card-title">Reverse-calculated invoice</h2>
            <table class="math-table">
              <tbody id="lgTable"></tbody>
            </table>
          </section>

          <section class="card math-card">
            <p class="card-kicker">If the client waits longer</p>
            <h2 class="card-title">Late-fee ladder on the base invoice</h2>
            <table class="math-table">
              <thead>
                <tr><th scope="col">Days past due</th><th scope="col">Late fee</th><th scope="col">Total invoice</th></tr>
              </thead>
              <tbody id="lateLadder"></tbody>
            </table>
            <p class="hint" id="lateDaily"></p>
          </section>
        </div>

{lead_form(PREFIX, "tools/late-fee-gross-up.html")}
{pass_cta(PREFIX)}
      </div>
    </div>
  </section>

{faq_section(faq, "Late fee and gross-up questions, answered plainly")}
{related_tools(PREFIX, "late-fee-gross-up")}
"""
    return page(
        "late-fee-gross-up",
        "Late Fee & Invoice Gross-Up Calculator 2027 — Paypal, Stripe, Wise, Upwork, Fiverr | Newwave Pick",
        "Free invoice gross-up and late fee calculator: add a 1.5%/month late fee and pass PayPal, Stripe, Wise, Upwork or Fiverr fees to the client. Enter the amount you want to land in your bank and get the exact invoice to send.",
        "Invoice Late Fee & Processor Fee Gross-Up Calculator",
        ["Reverse gross-up so the PayPal, Stripe, Stripe ACH, Wise, Upwork or Fiverr fee is covered by the client",
         "Late fee calculator: % per month, grace days, simple or monthly compounding",
         "Total invoice to send and what actually lands after the fee",
         "30 / 60 / 90-day late fee ladder"],
        faq, body, FEE_SOURCES + PLATFORM_SOURCES,
        "Educational estimate, not tax or legal advice. Processor and platform fees were verified December 31, 2026 and change; confirm your rate in your dashboard and check your contract and state law before charging a late fee.",
        "Late fee & gross-up calculator",
    )


# =====================================================================================
# 4. Safe harbor
# =====================================================================================
def build_safe_harbor():
    faq = [
        ("What is the safe harbor for 2027 estimated taxes?",
         "You avoid the underpayment penalty if your withholding plus estimated tax payments reach the <strong>smaller of 90% of the 2027 tax</strong> shown on your return or <strong>100% of the 2026 tax</strong> shown on your prior-year return (110% if your 2026 adjusted gross income was more than $150,000, or $75,000 if married filing separately for 2027). Paid on time in four installments, that amount is your &ldquo;required annual payment&rdquo; for 2027."),
        ("How much do I pay each quarter in 2027?",
         "A quarter of the required annual payment on each due date: <strong>April 15, 2027</strong>, <strong>June 15, 2027</strong>, <strong>September 15, 2027</strong> and <strong>January 18, 2028</strong>. The calculator rounds to the cent and lets the last quarter absorb the rounding difference. If your income arrives unevenly you can use the annualized income installment method on Form 2210 Schedule AI to lower early payments &mdash; that method is not modeled here."),
        ("What if my 2026 AGI was over $150,000?",
         "Then the prior-year safe harbor is <strong>110%</strong> of your 2026 tax, not 100%. The threshold is $75,000 for married filing separately. The calculator switches to 110% automatically when you enter a 2026 AGI above the threshold."),
        ("Is &ldquo;2026 federal tax&rdquo; the amount I paid or the amount on the return?",
         "Use your <strong>total tax</strong> from the 2026 Form 1040 or 1040-SR — line 24 (Form 1040 line 24 is &ldquo;this is your total tax&rdquo;, before payments and refundable credits). Do not use the refund or the balance you owed. If your 2026 total tax was zero and you were a US citizen or resident for the full year, there is no estimated-tax requirement for 2027."),
        ("Do state estimated taxes use the same safe harbor?",
         "Usually a similar 90% current-year / 100% prior-year rule, but thresholds, due dates and percentages vary by state and some states (like California) use different rules or penalty calculations. This calculator covers <strong>federal income tax and self-employment tax only</strong>. Check your state&rsquo;s revenue department."),
        ("I expect to owe less than $1,000 in 2027. Do I need to pay quarterly?",
         "No. If you expect to owe less than <strong>$1,000</strong> for 2027 after subtracting withholding and refundable credits, you are not required to make estimated tax payments &mdash; pay the balance with your return. The calculator shows a notice when your estimate is under that line."),
    ]
    body = f"""  <section class="hero hero-compact">
    <div class="wrap hero-inner">
      <p class="kicker">Free tool · Tax year 2027</p>
      <h1>2027 quarterly safe harbor calculator &mdash; pay the smallest amount that avoids the penalty</h1>
      <p class="lede">The IRS underpayment penalty is avoided if your payments reach the smaller of <strong>90% of this year&rsquo;s tax</strong> or <strong>100% of last year&rsquo;s tax</strong> (110% if last year&rsquo;s AGI was over $150,000). Enter your 2026 tax and an estimate of your 2027 profit; this tool picks the safe-harbor amount, splits it across the four 2027 due dates and downloads them as a calendar file with each amount inside. No sign-up.</p>
      <ul class="hero-facts">
        <li>90% / 100% / 110% rule</li>
        <li>Apr 15 · Jun 15 · Sep 15 · Jan 18, 2028</li>
        <li>.ics calendar download with amounts</li>
      </ul>
    </div>
  </section>

  <section class="tool wrap" id="calc">
    <div class="tool-grid">
      <form class="card form-card" id="safeHarborForm" novalidate autocomplete="off" onsubmit="return false">
        <p class="card-kicker">Step 1</p>
        <h2 class="card-title">This year and last year</h2>

        <fieldset class="field">
          <legend class="label">Filing status for 2027</legend>
          <div class="seg" id="filingSeg" role="group" aria-label="Filing status">
            <button type="button" class="seg-btn is-active" data-value="single" aria-pressed="true">Single</button>
            <button type="button" class="seg-btn" data-value="mfj" aria-pressed="false">Married filing jointly</button>
            <button type="button" class="seg-btn" data-value="mfs" aria-pressed="false">Married filing separately</button>
          </div>
        </fieldset>

        <div class="field">
          <label class="label" for="priorTax">2026 total federal tax <span class="label-soft">Form 1040 line 24</span></label>
          <div class="money-input">
            <span class="prefix" aria-hidden="true">$</span>
            <input id="priorTax" name="priorTax" type="text" inputmode="decimal" value="9,000" spellcheck="false" aria-describedby="priorTaxHint">
          </div>
          <p class="hint" id="priorTaxHint">Total tax on your 2026 return &mdash; not the refund and not the balance due. Enter 0 if your 2026 tax was zero.</p>
        </div>

        <div class="field">
          <label class="label" for="priorAgi">2026 adjusted gross income <span class="label-soft">AGI</span></label>
          <div class="money-input">
            <span class="prefix" aria-hidden="true">$</span>
            <input id="priorAgi" name="priorAgi" type="text" inputmode="decimal" value="120,000" spellcheck="false" aria-describedby="priorAgiHint">
          </div>
          <p class="hint" id="priorAgiHint">Line 11 of your 2026 Form 1040. Over $150,000 ($75,000 married filing separately) the prior-year rule is 110%.</p>
        </div>

        <div class="field">
          <label class="label" for="profit">Expected 2027 net profit <span class="label-soft">before tax</span></label>
          <div class="money-input">
            <span class="prefix" aria-hidden="true">$</span>
            <input id="profit" name="profit" type="text" inputmode="decimal" value="90,000" spellcheck="false" aria-describedby="profitHint">
          </div>
          <p class="hint" id="profitHint">Used to estimate your 2027 federal income tax + self-employment tax. <span id="shCurrentEstimate"></span></p>
        </div>

        <div class="field field-last">
          <label class="label" for="currentTaxOverride">Or enter your own 2027 federal tax estimate <span class="label-soft">optional</span></label>
          <div class="money-input">
            <span class="prefix" aria-hidden="true">$</span>
            <input id="currentTaxOverride" name="currentTaxOverride" type="text" inputmode="decimal" value="" placeholder="auto from profit" spellcheck="false" aria-describedby="overrideHint">
          </div>
          <p class="hint" id="overrideHint">Leave blank to use the profit estimate above. Enter a number to replace it (for example from Form 1040-ES).</p>
        </div>
      </form>

      <div class="result-col">
        <section class="result-card" aria-live="polite">
          <div class="result-top">
            <div>
              <p class="result-kicker">Required annual payment to avoid the penalty</p>
              <p class="result-total" id="shBig">$9,000.00</p>
              <p class="result-sub"><span class="pill" id="shPill">Prior-year safe harbor: 100% of your 2026 tax</span></p>
            </div>
          </div>
          <dl class="stat-row">
            <div class="stat"><dt>90% of 2027 tax</dt><dd id="stat90">$19,806.54</dd></div>
            <div class="stat"><dt>100% of 2026 tax</dt><dd id="statPrior">$9,000.00</dd></div>
            <div class="stat"><dt>Pay each quarter</dt><dd id="statQuarter">$2,250.00</dd></div>
          </dl>
          <p class="result-note" id="shNote"></p>
        </section>

        <section class="card deadline-card">
          <p class="card-kicker">Put it in the calendar</p>
          <h2 class="card-title">Your four 2027 safe-harbor payments</h2>
          <ol class="deadline-list">
            <li><span class="dl-q">Q1</span><span class="dl-date">Thursday, April 15, 2027</span><span class="dl-amt" id="shAmt0">$2,250.00</span></li>
            <li><span class="dl-q">Q2</span><span class="dl-date">Tuesday, June 15, 2027</span><span class="dl-amt" id="shAmt1">$2,250.00</span></li>
            <li><span class="dl-q">Q3</span><span class="dl-date">Wednesday, September 15, 2027</span><span class="dl-amt" id="shAmt2">$2,250.00</span></li>
            <li><span class="dl-q">Q4</span><span class="dl-date">Tuesday, January 18, 2028</span><span class="dl-amt" id="shAmt3">$2,250.00</span></li>
          </ol>
          <button type="button" class="btn btn-primary btn-block" id="icsBtn">
            <span aria-hidden="true" class="btn-ico">▾</span> Add all four safe-harbor payments to your calendar (.ics)
          </button>
          <p class="hint">Each event carries that quarter&rsquo;s amount and a 7-day reminder. Q4 lands on January 18, 2028 because January 15 is a Saturday and the 17th is MLK Day. Pay at IRS Direct Pay or EFTPS.</p>
        </section>

        <section class="card math-card">
          <p class="card-kicker">The rule, line by line</p>
          <h2 class="card-title">How the safe harbor is picked</h2>
          <table class="math-table">
            <tbody id="shTable"></tbody>
          </table>
        </section>

        <section class="card notice-card" aria-label="Safe harbor notes">
          <p class="card-kicker">Read this</p>
          <h2 class="card-title">Notes on the safe harbor</h2>
          <div id="shNotice"></div>
        </section>

{lead_form(PREFIX, "tools/safe-harbor.html")}
{pass_cta(PREFIX)}
      </div>
    </div>
  </section>

{faq_section(faq, "Estimated tax safe harbor questions, answered plainly")}
{related_tools(PREFIX, "safe-harbor")}
"""
    return page(
        "safe-harbor",
        "Quarterly Estimated Tax Safe Harbor Calculator 2027 + .ics Calendar | Newwave Pick",
        "Free 2027 safe harbor calculator for US freelancers: 90% of this year's tax vs 100%/110% of last year's tax, the required annual payment, four equal quarterly amounts and a calendar (.ics) download for Apr 15, Jun 15, Sep 15, 2027 and Jan 18, 2028.",
        "2027 Quarterly Estimated Tax Safe Harbor Calculator",
        ["Smaller-of rule: 90% of 2027 tax vs 100% of 2026 tax (110% over $150,000 AGI)",
         "Four quarterly installment amounts for the 2027 due dates",
         ".ics calendar download with each quarter's amount and a 7-day reminder",
         "Zero prior-year tax and under-$1,000 exceptions flagged"],
        faq, body, SAFE_HARBOR_SOURCES + IRS_SOURCES[:3],
        "Educational estimate, not tax advice — check IRS.gov or a CPA. Prior-year figures come from your 2026 return; the 2027 Form 1040-ES and state estimated tax systems have their own details. Sources verified December 31, 2026.",
        "Quarterly safe harbor calculator",
    )


# =====================================================================================
# tools hub
# =====================================================================================
def build_hub():
    path = "tools/index.html"
    url = SITE + "/" + path
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "@id": url + "#page", "name": "Free 2027 freelancer tax calculators", "url": url,
         "description": "Four free 2027 US freelancer calculators: 1099 vs W-2, S-corp salary, invoice late fee gross-up, and quarterly estimated tax safe harbor.",
         "isPartOf": {"@type": "WebSite", "name": "Newwave Pick Freelancer Tax Tool", "url": SITE + "/"},
         "publisher": {"@type": "Organization", "name": "Newwave Pick", "url": "https://payhip.com/newwavepick"}},
        {"@type": "ItemList", "@id": url + "#list", "itemListElement": [
            {"@type": "ListItem", "position": 1, "url": SITE + "/tools/1099-vs-w2.html", "name": "1099 vs W-2 calculator"},
            {"@type": "ListItem", "position": 2, "url": SITE + "/tools/s-corp-salary.html", "name": "S-corp salary calculator"},
            {"@type": "ListItem", "position": 3, "url": SITE + "/tools/late-fee-gross-up.html", "name": "Late fee & gross-up calculator"},
            {"@type": "ListItem", "position": 4, "url": SITE + "/tools/safe-harbor.html", "name": "Quarterly safe harbor calculator"},
        ]},
    ]}
    body = f"""  <section class="hero hero-compact">
    <div class="wrap hero-inner">
      <p class="kicker">Free tools · Tax year 2027</p>
      <h1>Four more calculators for freelancers in 2027</h1>
      <p class="lede">Every calculator runs in your browser: no sign-up, no cookies, no analytics, no figure sent anywhere. The federal numbers are the 2027 IRS and SSA figures, with sources on each page.</p>
    </div>
  </section>

  <section class="hub wrap" id="tools" aria-labelledby="hub-title">
    <p class="kicker">Pick a calculator</p>
    <h2 class="section-title" id="hub-title">Free 2027 freelancer tax tools</h2>
    <div class="hub-grid">
      <a class="hub-card" href="1099-vs-w2.html"><strong>1099 vs W-2 calculator</strong><span>Same gross, two ways to be paid. Compare take-home, get the W-2 salary a 1099 contract matches, and the 1099 rate a salary needs.</span><em>Open &rarr;</em></a>
      <a class="hub-card" href="s-corp-salary.html"><strong>S-corp salary calculator</strong><span>Reasonable salary payroll tax vs the 15.3% self-employment tax on all profit, federal and state income tax, admin costs and the net saving.</span><em>Open &rarr;</em></a>
      <a class="hub-card" href="late-fee-gross-up.html"><strong>Late fee &amp; gross-up calculator</strong><span>Enter the amount you want to keep; get the invoice that covers PayPal, Stripe, Stripe ACH, Wise, Upwork or Fiverr fees plus a late fee.</span><em>Open &rarr;</em></a>
      <a class="hub-card" href="safe-harbor.html"><strong>Quarterly safe harbor + .ics</strong><span>90% of 2027 tax vs 100%/110% of 2026 tax &mdash; the smallest payment that avoids the penalty, split over four dates with calendar download.</span><em>Open &rarr;</em></a>
    </div>
    <div class="hub-foot">
      <a class="btn btn-outline" href="../index.html#tool">Main 2027 tax reserve calculator &rarr;</a>
      <a class="btn btn-outline" href="../index.html#states">51 state 1099 tax guides &rarr;</a>
      <a class="btn btn-outline" href="../payer/">1099-NEC payer check: e-file &amp; IRIS TCC timeline &rarr;</a>
    </div>
  </section>

{lead_form(PREFIX, "tools/index.html")}
{pass_cta(PREFIX)}
"""
    nav = [("Home", PREFIX + "index.html"), ("Free tools", None)]
    doc = (
        head("Free 2027 Freelancer Tax Calculators — 1099 vs W-2, S-corp, Late Fee, Safe Harbor | Newwave Pick",
             "Four free 2027 calculators for US freelancers: 1099 vs W-2 take-home, S-corp reasonable salary, invoice late fee and processor fee gross-up, and quarterly estimated tax safe harbor with .ics download.",
             path, ld, PREFIX)
        + "<body>\n"
        + '<a class="skip-link" href="#tools">Skip to the tools</a>\n'
        + header(PREFIX)
        + breadcrumb(nav)
        + "<main>\n"
        + body
        + "</main>\n"
        + footer(PREFIX)
        + f'\n<script src="{PREFIX}assets/calc.js"></script>\n<script src="{PREFIX}assets/tools.js"></script>\n<script src="{PREFIX}assets/lead-form.js" defer></script>\n</body>\n</html>\n'
    )
    (ROOT / "tools" / "index.html").write_text(doc, encoding="utf-8")
    return path


def main():
    (ROOT / "tools").mkdir(exist_ok=True)
    out = [build_1099_vs_w2(), build_s_corp(), build_late_fee(), build_safe_harbor(), build_hub()]
    for p in out:
        print("wrote", p)


if __name__ == "__main__":
    main()
