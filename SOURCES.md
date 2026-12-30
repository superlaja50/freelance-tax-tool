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
