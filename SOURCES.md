# Sources — figures used in the 2027 Freelancer Tax Tool

All figures below were looked up and cross-checked on **December 31, 2026**. The page shows the same list in its "Sources & last checked" section.

## 1. 2027 federal tax (official, published Nov 2026)

| Item | 2027 value used | Official source |
|---|---|---|
| Standard deduction — single / MFS | $16,600 | IRS IR-2026-133 (Nov 5, 2026) https://www.irs.gov/newsroom/irs-releases-tax-inflation-adjustments-for-tax-year-2027-taxpayers-continue-to-benefit-from-the-working-families-tax-cuts · Rev. Proc. 2026-35 §3.15 https://www.irs.gov/pub/irs-drop/rp-26-35.pdf |
| Standard deduction — married filing jointly | $33,200 | same |
| Standard deduction — head of household (shown in text only) | $24,925 | same |

### 2027 tax rate tables (Rev. Proc. 2026-35 §3.01, Tax Rate Tables 1 and 3)

**Single** (Table 3 — unmarried individuals)

| Taxable income over | But not over | Rate | Fixed base |
|---|---|---|---|
| $0 | $12,800 | 10% | $0 |
| $12,800 | $52,025 | 12% | $1,280.00 |
| $52,025 | $109,125 | 22% | $5,987.00 |
| $109,125 | $208,325 | 24% | $18,549.00 |
| $208,325 | $264,550 | 32% | $42,357.00 |
| $264,550 | $661,375 | 35% | $60,349.00 |
| $661,375 | — | 37% | $199,237.75 |

**Married filing jointly** (Table 1)

| Taxable income over | But not over | Rate | Fixed base |
|---|---|---|---|
| $0 | $25,600 | 10% | $0 |
| $25,600 | $104,050 | 12% | $2,560.00 |
| $104,050 | $218,250 | 22% | $11,974.00 |
| $218,250 | $416,650 | 24% | $37,098.00 |
| $416,650 | $529,100 | 32% | $84,714.00 |
| $529,100 | $793,650 | 35% | $120,698.00 |
| $793,650 | — | 37% | $213,290.50 |

## 2. Social Security wage base and self-employment tax (official)

| Item | 2027 value used | Source |
|---|---|---|
| Social Security wage base (OASDI maximum taxable earnings) | **$192,300** (2026: $184,500) | SSA 2027 COLA fact sheet (Oct 14, 2026) https://www.ssa.gov/cola/factsheets/2027.html · SSA Contribution and Benefit Base https://www.ssa.gov/OACT/cola/cbb.html · Federal Register 91 FR 67380 (Oct 26, 2026) https://www.federalregister.gov/documents/2026/10/26/2026-21796/cost-of-living-increase-and-other-determinations-for-2027 |
| Self-employment tax rate | 15.3% = 12.4% Social Security (capped) + 2.9% Medicare (uncapped) | IRS — Self-employment tax https://www.irs.gov/businesses/small-businesses-self-employed/self-employment-tax-social-security-and-medicare-taxes |
| Net earnings factor | 92.35% of net profit | IRS Schedule SE instructions (statutory) |
| Minimum net earnings for SE tax | $400 | IRS — Self-employment tax |
| Additional Medicare tax | 0.9% above $200,000 single / $250,000 MFJ / $125,000 MFS (thresholds not indexed) | IRS Topic no. 560 https://www.irs.gov/taxtopics/tc560 · Form 8959 instructions https://www.irs.gov/instructions/i8959 |
| Half of SE tax deductible | Yes — the employer-equivalent half (we exclude the additional 0.9% Medicare, which is not deductible) | IRS — Self-employment tax; IRC §164(f) |

The IRS "Self-employment tax" page currently shows the 2026 wage base figure ($184,500) in its body text; the 2027 figure ($192,300) comes from the SSA announcement above and is the one the calculator uses.

## 3. 2027 estimated tax due dates

| Installment | Covers | Due date | Source |
|---|---|---|---|
| Q1 | Jan 1 – Mar 31, 2027 | **Thursday, April 15, 2027** | IRS Publication 509 (2027), Tax Calendars https://www.irs.gov/pub/irs-pdf/p509.pdf (rev. Nov 24, 2026) |
| Q2 | Apr 1 – May 31, 2027 | **Tuesday, June 15, 2027** | same |
| Q3 | Jun 1 – Aug 31, 2027 | **Wednesday, September 15, 2027** | same |
| Q4 | Sep 1 – Dec 31, 2027 | **Tuesday, January 18, 2028** | Statutory date Jan 15, 2028 is a Saturday; Monday Jan 17 is Martin Luther King Jr. Day → next business day under IRC §7503. Publication 509 (2027) only covers calendar 2027; date cross-checked against Fidelity's 2027 tax-deadline table (Dec 2, 2026) and IRC §6654(c)(2) |

## 4. Payment processor fees (US, as published)

### PayPal — Merchant and Business Fees (US), page last updated Nov 4, 2026
https://www.paypal.com/us/business/paypal-business-fees

| Payment type | Domestic rate | Notes |
|---|---|---|
| Standard rate — PayPal Checkout / Guest Checkout / Pay with Venmo | 3.49% + fixed fee | fixed fee in USD: **$0.49** |
| Standard credit and debit card payments | 2.99% + fixed fee | card-funded invoices |
| International commercial transactions | +1.50% on top of domestic | → 3.49% + 1.50% + $0.49 = 4.99% + $0.49 (modeled) |
| Invoicing transactions — PayPal Checkout / Venmo / Guest Checkout | 3.49% + fixed fee | invoicing schedule |
| Invoicing transactions — standard cards / Apple Pay / third-party wallets | 2.99% + fixed fee | mentioned in the row detail |
| Invoicing transactions — international | +1.50% | |

### Stripe — US pricing (checked Dec 31, 2026)
https://stripe.com/pricing · https://stripe.com/payments/us-bank-payments

| Payment type | Rate | Notes |
|---|---|---|
| Online card payments, US cards & wallets | 2.9% + $0.30 | Apple Pay / Google Pay / Link same rate |
| International cards | +1.5% | → 4.4% + $0.30 (modeled) |
| Currency conversion required | +1% | mentioned in row detail, not modeled |
| Manually entered cards | +0.5% | not modeled |
| ACH Direct Debit (standard settlement) | 0.8%, capped at $5.00 per payment | 1.2% for two-day settlement; US bank accounts only |

### Wise Business — US fees (checked Dec 31, 2026)
https://wise.com/us/pricing/business/receive · https://wise.com/help/articles/2ns36RddtM1kAb5vbWxGMx/getting-paid-to-your-wise-business-by-card-apple-pay-or-google-pay

| Payment type | Rate | Notes |
|---|---|---|
| Receiving domestic payments (non-Swift / non-wire), incl. USD | Free | "It's free to receive money into your Wise Account" |
| Receiving USD wire and SWIFT payments | $6.11 flat per payment | used as the international bank-transfer case; Wise-to-Wise payments are free |
| Card payment link — US domestic consumer card | 2.9% + $0.30 | |
| Card payment link — international consumer card | 4.2% + $0.30 | |
| Card payment link — all business cards | 4.2% + $0.30 | treated as the international rate in the row detail |
| One-time fee to unlock local account details (22 currencies) | $31 one-time | not a per-invoice fee, so excluded from the comparison |

### What is derived vs published

- **Published directly:** every individual rate above.
- **Derived by adding published components:** PayPal international 4.99% + $0.49 (3.49% + 1.50%); Stripe international card 4.4% + $0.30 (2.9% + 1.5%); Wise international bank transfer modeled as the $6.11 USD wire fee.
- **Modeled by us:** flat state tax (% of net profit), single flat "per paycheck" definition (26 paychecks a year), per-quarter split of the annual estimate (1/4 each; the last quarter absorbs the rounding cent), and gross-up invoices rounded up to the cent.
- **Not included:** QBI deduction, credits, other household income, W-2 wages, capital gains, local taxes, underpayment penalties and interest. See the disclaimer on the page: "Educational estimate, not tax advice — check IRS.gov or a CPA."

## 5. Verification trail

- `tests/oracle.py` — independent Decimal implementation of sections 1–4; its output (`tests/oracle_expected.json`) feeds `tests/calc.test.js`.
- `node tests/calc.test.js` → **50 passed, 0 failed** (18 tax scenarios incl. low income, $60k, $100k, $250k above the SS cap, MFJ $400k, $700k top bracket, loss, $400 SE threshold edge, state 13%, monthly/quarterly periods, custom set-aside; 19 fee scenarios incl. ACH cap and six gross-up cases; bracket boundary checks; .ics structure checks).
- `python3 tests/e2e.py` → **105 passed, 0 failed** (headless Chromium 1280×900 and 390×844, real `.ics` download validated, CTA hrefs, 0 console errors, 0 failed responses, 0 external requests, no horizontal overflow; screenshots in `screenshots/`).
- `tests/oracle_v2.py` → independent Decimal oracle for sections 6–9 (`tests/oracle_v2_expected.json`, `tests/state_expected.json`).
- `node tests/calc_v2.test.js` → **151 passed, 0 failed** (5 W-2 cases, 4 1099-vs-W-2 equivalences, 7 S-corp cases, 5 late-fee cases incl. compound, 8 late-fee + gross-up cases incl. Upwork custom rate and ACH cap, 9 safe-harbor cases incl. 110% and odd-cent split, 8 bracket checks, 51×2 state-page default/scenario-2 checks, planning-file consistency checks).
- `python3 tests/validate_site.py` → **757 passed, 0 failed** across all 57 sitemap URLs: HTTP 200, title/description/canonical, JSON-LD (SoftwareApplication + FAQPage on every tool and state page), 0 console errors / failed responses / external requests, 0 broken internal links (file + anchor ids) across all pages, 0 duplicate element ids, default + live-edit numbers for the four new tools against the Decimal oracle, real `.ics` safe-harbor download (4 events carrying the quarter amounts), all 51 state page calculators against the Decimal oracle, the $19 Pass card state (`data-pro-checkout="pending"`, no checkout link), and mobile 390×844 overflow checks. Report: `tests/validate_report.json`; screenshots in `screenshots/`.

## 6. State individual income tax (added 2026-12-31)

| Item | Value used | Source |
|---|---|---|
| Source table | State Individual Income Tax Rates and Brackets, 2026 — published **2026-02-17**, data as of **2026-01-01** | Tax Foundation https://taxfoundation.org/data/all/state/state-income-tax-rates-2026/ |
| Source spreadsheet | `2026-State-Individual-Income-Tax-Rates-Brackets.xlsx`, sheet `2026` | https://taxfoundation.org/wp-content/uploads/2026/02/2026-State-Individual-Income-Tax-Rates-Brackets.xlsx |
| Jurisdictions | 51 (50 states + DC): 8 no income tax (AK, FL, NV, NH, SD, TN, TX, WY), 15 flat-rate, 26 graduated + DC, 1 capital-gains-only (WA) | same |
| Tax year used for 2027 planning | **2026 statutory schedule** — as of 2026-12-31 no state had published a separate tax-year-2027 individual income tax schedule. States that index brackets for inflation will adjust the 2027 figures when their revenue departments publish them. | `data/states-2027.json` → `meta.note` |
| Structure carried | single + married-filing-jointly brackets (rate % and threshold $), standard deduction (single/couple), personal exemption (single/couple/dependent), 49 source footnotes | `data/states-2027.json` (parsed by `scripts/parse_taxfoundation_states.py` from `data/raw/taxfoundation-2026-sheet.txt`) |

- Examples of published figures used: California 10 brackets 1%–13.3% (top over $1,000,000, standard deduction $5,540 single); Texas/Florida/etc. none; Illinois flat 4.95% + $2,925 personal exemption; Alabama 2%/4%/5% over $0/$500/$3,000; North Dakota 1.95% over $48,475 and 2.5% over $244,825 (so $0 tax below $48,475); Washington capital gains only 7% over $278,000 / 9% over $1,000,000 (no earned-income tax).
- **Modeled by us (approximation, stated on every state page):** state taxable income = net profit − half of the self-employment tax (federal AGI starting point) − the state standard deduction − the state personal exemption, where the state publishes dollar amounts. Then the state's published brackets are applied. The resulting state tax is divided by net profit and passed into the same engine as the flat "state rate" (capped at 13% by the engine — California's top marginal rate is 13.3%, so very high California incomes are slightly underestimated).
- **Not modeled:** state credits and phase-outs, states that allow a federal tax deduction or use a different starting point, payer/local payroll taxes, local city/county income taxes (Tax Foundation footnote (a) lists average local rates for AL 0.07%, IN 0.35%, IA 0.08%, KY 0.93%, MD 2.40%, MI 0.16%, MO 0.18%, NY 1.60%, OH 1.20%, OR 0.18%, PA 0.99%; the note is shown on those state pages), state estimated-tax due dates, and any 2027 legislative changes after 2026-01-01.

## 7. Freelance marketplace platform fees (added 2026-12-31)

| Platform | Fee used | Notes | Source |
|---|---|---|---|
| Upwork | **0%–15% per contract** (10% shown as default; the user can type their own contract rate) | Variable freelancer service fee shown before proposal/offer, fixed once the contract starts; applies to all earnings including bonuses | https://support.upwork.com/hc/en-us/articles/211062538-Learn-about-the-Freelancer-Service-Fee |
| Fiverr | **20% of every completed order** (seller keeps 80%, extras and tips included) | No volume tiers; buyer pays a separate service fee at checkout that does not reduce the seller's 80% | https://help.fiverr.com/hc/en-us/articles/9234443621137-Your-earnings-page |

Card/bank processors on the late-fee page = the same five schedules as section 4 (PayPal, Stripe card, Stripe ACH, Wise card, Wise bank transfer), sourced from `data/fees-2027.json` (a machine copy of `FEE_SCHEDULES` in `assets/calc.js`, checked for equality by `tests/calc_v2.test.js`).

- **Derived by us:** gross-up invoice = (target + fixed) ÷ (1 − percent), rounded **up** to the cent; ACH gross-up adds the $5.00 cap when the uncapped percentage would exceed it; late fee = principal × monthly rate × (days − grace) ÷ 30 (simple) or principal × ((1 + rate)^months − 1) (monthly compound); the fee is then applied to the invoice total including the late fee. A 30-day month is used.
- **Not included:** platform withdrawal fees, currency conversion, Connect/proposal costs, taxes withheld by marketplaces, and state-law caps on late fees (the page tells the reader to check their contract and state law).

## 8. Quarterly estimated tax safe harbor (added 2026-12-31)

| Item | Value used | Source |
|---|---|---|
| Current-year test | 90% of the tax shown on the 2027 return | IRS FAQ — Estimated tax for individuals (updated Sep 29, 2026) https://www.irs.gov/faqs/estimated-tax/individuals/individuals |
| Prior-year test | 100% of the tax shown on the 2026 return; **110%** if 2026 AGI was more than $150,000 ($75,000 if married filing separately for 2027) | same; IRS Topic no. 306 (updated Sep 24, 2026) https://www.irs.gov/taxtopics/tc306 |
| Required annual payment | smaller of the two (line 12c of Form 1040-ES) | Form 1040-ES https://www.irs.gov/pub/irs-pdf/f1040es.pdf |
| De minimis | no estimated payments required if 2027 tax after withholding is under $1,000 | IRS Topic no. 306 |
| Prior-year zero tax | no penalty if you had no 2026 tax liability and were a US citizen/resident for the full year | Form 1040-ES instructions |
| Installments | four equal payments (each 25%); our engine rounds each quarter to the cent and the Q4 amount absorbs the rounding cent | Form 1040-ES; IRS Pub. 509 (2027) |
| Due dates | Apr 15, 2027 · Jun 15, 2027 · Sep 15, 2027 · Jan 18, 2028 | section 3 above |
| 2027 federal tax estimate | when no manual estimate is entered, 2027 federal income tax + self-employment tax from the main engine's 2027 figures (no state tax) | sections 1–2 |

- **Not modeled:** the annualized income installment method (Form 2210 Schedule AI), farming/fishing 66⅔% rules, withholding timing, penalties and interest calculations, and state estimated-tax safe harbors (which vary by state).

## 9. S-corp salary model (added 2026-12-31)

- Sole proprietor side = the main engine (15.3% × 92.35% self-employment tax on net profit, half SE-tax deduction, 2027 brackets/standard deduction, flat state rate on net profit).
- S-corp side: salary S is capped at the largest amount where S + employer payroll tax ≤ profit; employer tax = 6.2% Social Security up to $192,300 + 1.45% Medicare on S; employee tax = same + 0.9% additional Medicare above $200,000 single / $250,000 MFJ; distribution = profit − S − employer tax; federal income tax on (S + distribution − standard deduction) with 2027 brackets; state tax at the flat rate on (S + distribution); admin costs entered by the user (default $1,500) subtracted from the take-home; "reasonable compensation" ratio flags are a planning heuristic (no salary below 35% = low, under 50% = check, no distribution = all wages), not a legal standard.
- **Not modeled:** QBI deduction, retirement plans, S-corp state taxes/fees beyond the admin input, the cost of the extra return by state, payroll tax credits, and prior-year wages counted toward the Social Security wage base.

## 10. 1099 vs W-2 model (added 2026-12-31)

- W-2 side: employee FICA 6.2% Social Security on salary up to $192,300 + 1.45% Medicare + 0.9% additional Medicare above $200,000 single / $250,000 MFJ; 2027 standard deduction and brackets; flat state rate on salary. Employer FICA (7.65%) is reported separately as the employer's cost, not deducted from the salary.
- Equivalences ("W-2 salary that matches this 1099 contract", "1099 contract that matches this W-2 salary") are solved numerically (bisection, rounded up to the cent) so the take-home reaches the target.
- **Not modeled:** benefits (health insurance, 401(k) match, paid leave), QBI deduction, credits, other household income, local taxes.
