#!/usr/bin/env python3
"""Independent Decimal oracle for the 2027 Freelance Tax Tool.

This is a second implementation of the published rules (not a call into the JS engine):
  * 2027 brackets / standard deduction: IRS Rev. Proc. 2026-35
  * 2027 Social Security wage base: $192,300 (SSA)
  * SE tax: 92.35% of net profit x 15.3% (12.4% capped at the wage base + 2.9% uncapped)
  * Additional Medicare: 0.9% of SE earnings above $200,000 single / $250,000 MFJ
  * Estimated tax dates: Apr 15 2027, Jun 15 2027, Sep 15 2027, Jan 18 2028
  * Fees: PayPal / Stripe / Wise published US rates (Dec 2026)

Usage: python3 tests/oracle.py            -> prints JSON cases
"""
import json
from decimal import Decimal, ROUND_HALF_UP

D = Decimal


def r2(x: Decimal) -> Decimal:
    return x.quantize(D("0.01"), rounding=ROUND_HALF_UP)


STD = {"single": D("16600"), "mfj": D("33200")}
BRACKETS = {
    "single": [
        (D("12800"), D("0.10"), D("0")),
        (D("52025"), D("0.12"), D("1280")),
        (D("109125"), D("0.22"), D("5987")),
        (D("208325"), D("0.24"), D("18549")),
        (D("264550"), D("0.32"), D("42357")),
        (D("661375"), D("0.35"), D("60349")),
        (None, D("0.37"), D("199237.75")),
    ],
    "mfj": [
        (D("25600"), D("0.10"), D("0")),
        (D("104050"), D("0.12"), D("2560")),
        (D("218250"), D("0.22"), D("11974")),
        (D("416650"), D("0.24"), D("37098")),
        (D("529100"), D("0.32"), D("84714")),
        (D("793650"), D("0.35"), D("120698")),
        (None, D("0.37"), D("213290.50")),
    ],
}
FROM = {
    "single": [D("0"), D("12800"), D("52025"), D("109125"), D("208325"), D("264550"), D("661375")],
    "mfj": [D("0"), D("25600"), D("104050"), D("218250"), D("416650"), D("529100"), D("793650")],
}
SS_BASE = D("192300")
ADDL_THRESHOLD = {"single": D("200000"), "mfj": D("250000")}
SE_FACTOR = D("0.9235")
PERIOD = {"annual": D("1"), "quarterly": D("4"), "monthly": D("12")}


def bracket_tax(status, taxable):
    if taxable <= 0:
        return D("0")
    for (up, rate, base), lo in zip(BRACKETS[status], FROM[status]):
        if up is None or taxable <= up:
            return base + (taxable - lo) * rate
    return D("0")


def tax_case(name, status="single", period="annual", gross="0", expenses="0", state="5", custom=None):
    gross = D(gross)
    annual_gross = r2(gross * PERIOD[period])
    expenses = r2(max(D("0"), D(expenses)))
    net_raw = r2(annual_gross - expenses)
    net = max(D("0"), net_raw)
    se_earn = net * SE_FACTOR
    ss = med = addl = D("0")
    capped = False
    below = net > 0 and se_earn < D("400")
    if se_earn >= D("400"):
        capped = se_earn > SS_BASE
        ss = r2(min(se_earn, SS_BASE) * D("0.124"))
        med = r2(se_earn * D("0.029"))
        addl = r2(max(D("0"), se_earn - ADDL_THRESHOLD[status]) * D("0.009"))
    se_tax = r2(ss + med + addl)
    half = r2((ss + med) * D("0.5"))
    agi = r2(net - half)
    std = STD[status]
    std_applied = r2(min(std, max(D("0"), agi)))
    taxable = r2(max(D("0"), agi - std))
    fed = r2(bracket_tax(status, taxable))
    state_rate = min(D("13"), max(D("0"), D(state)))
    state_tax = r2(net * state_rate / D("100"))
    total = r2(se_tax + fed + state_tax)
    eff = total / annual_gross if annual_gross > 0 else D("0")
    take = r2(net - total)
    quarterly = r2(total / D("4"))
    if custom is not None:
        rate = D(custom) / D("100")
        set_annual = r2(annual_gross * rate)
    else:
        rate = eff
        set_annual = total
    monthly = r2(set_annual / D("12"))
    per_paycheck = r2(set_annual / D("26"))
    return {
        "name": name,
        "input": {"filingStatus": status, "grossPeriod": period, "gross": str(gross),
                  "expenses": str(expenses), "stateRate": str(state), "customSetAside": custom},
        "expected": {
            "annualGross": float(annual_gross),
            "netProfit": float(net),
            "seEarnings": float(se_earn),
            "ssTax": float(ss),
            "medicareTax": float(med),
            "addlMedicareTax": float(addl),
            "seTax": float(se_tax),
            "halfSeDeduction": float(half),
            "taxableIncome": float(taxable),
            "federalIncomeTax": float(fed),
            "stateTax": float(state_tax),
            "totalTax": float(total),
            "takeHome": float(take),
            "quarterlyPayment": float(quarterly),
            "monthlySetAside": float(monthly),
            "perPaycheck": float(per_paycheck),
            "setAsideAnnual": float(set_annual),
            "effectiveRate": float(eff),
            "hasLoss": bool(net_raw < 0),
            "ssWageBaseCapped": capped,
            "belowSeThreshold": bool(below),
        },
    }


def fee_absorb(name, pid, amount, kind="domestic", percent="0", fixed="0", cap=None):
    amount = D(amount)
    fee = amount * D(percent) + D(fixed)
    if cap is not None and fee > D(cap):
        fee = D(cap)
    fee = r2(fee)
    return {"name": name, "provider": pid, "amount": str(amount), "paymentType": kind, "mode": "absorb",
            "expected": {"invoice": float(r2(amount)), "fee": float(fee), "net": float(r2(amount - fee))}}


def fee_grossup(name, pid, target, kind="domestic", percent="0", fixed="0", cap=None):
    target = D(target)
    p = D(percent)
    if cap is not None:
        uncapped = target / (D("1") - p)
        invoice = uncapped if p * uncapped <= D(cap) else target + D(cap)
    else:
        invoice = (target + D(fixed)) / (D("1") - p)
    # ceil to the cent
    cents = invoice * D("100")
    if cents != cents.to_integral_value():
        cents = cents.to_integral_value(rounding="ROUND_CEILING")
    invoice = cents / D("100")
    invoice = r2(invoice)
    fee = r2(invoice - target)
    return {"name": name, "provider": pid, "amount": str(target), "paymentType": kind, "mode": "grossup",
            "expected": {"invoice": float(invoice), "fee": float(fee), "net": float(target)}}


if __name__ == "__main__":
    tax_cases = [
        tax_case("low-income-single", gross="15000", expenses="0", state="0"),
        tax_case("mid-single-60k-no-expenses", gross="60000", expenses="0", state="5"),
        tax_case("single-100k-10k-expenses", gross="100000", expenses="10000", state="5"),
        tax_case("high-single-250k-above-ss-cap", gross="250000", expenses="0", state="5"),
        tax_case("mfj-400k-20k-expenses", status="mfj", gross="400000", expenses="20000", state="0"),
        tax_case("loss-20k-gross-30k-expenses", gross="20000", expenses="30000", state="5"),
        tax_case("monthly-5000-equals-60k", period="monthly", gross="5000", expenses="0", state="5"),
        tax_case("quarterly-15000-equals-60k", period="quarterly", gross="15000", expenses="0", state="5"),
        tax_case("custom-30pct-set-aside", gross="60000", expenses="0", state="5", custom=30),
        tax_case("below-400-se-threshold", gross="400", expenses="0", state="0"),
        tax_case("just-over-400-se-threshold", gross="500", expenses="0", state="0"),
        tax_case("single-80k-state-13pct", gross="80000", expenses="0", state="13"),
        tax_case("single-700k-top-bracket", gross="700000", expenses="0", state="0"),
        tax_case("single-18k-standard-deduction-eats-most", gross="18000", expenses="0", state="0"),
        tax_case("default-demo-60k-5k-expenses", gross="60000", expenses="5000", state="5"),
        tax_case("mfj-100k-10k-expenses", status="mfj", gross="100000", expenses="10000", state="5"),
        tax_case("single-96k-monthly-8000", period="monthly", gross="8000", expenses="0", state="5"),
        tax_case("zero-income", gross="0", expenses="0", state="5"),
    ]

    fee_cases = [
        fee_absorb("paypal-domestic-1000", "paypal-invoice", "1000", "domestic", "0.0349", "0.49"),
        fee_absorb("paypal-international-1000", "paypal-invoice", "1000", "international", "0.0499", "0.49"),
        fee_absorb("stripe-card-domestic-1000", "stripe-card", "1000", "domestic", "0.029", "0.30"),
        fee_absorb("stripe-card-international-1000", "stripe-card", "1000", "international", "0.044", "0.30"),
        fee_absorb("stripe-card-international-2500", "stripe-card", "2500", "international", "0.044", "0.30"),
        fee_absorb("stripe-ach-domestic-1000-cap", "stripe-ach", "1000", "domestic", "0.008", "0", cap="5"),
        fee_absorb("stripe-ach-domestic-500-uncapped", "stripe-ach", "500", "domestic", "0.008", "0", cap="5"),
        fee_absorb("wise-card-domestic-1000", "wise-card", "1000", "domestic", "0.029", "0.30"),
        fee_absorb("wise-card-international-1000", "wise-card", "1000", "international", "0.042", "0.30"),
        fee_absorb("wise-bank-domestic-1000", "wise-bank", "1000", "domestic", "0", "0"),
        fee_absorb("wise-bank-international-1000", "wise-bank", "1000", "international", "0", "6.11"),
        fee_absorb("paypal-domestic-25", "paypal-invoice", "25", "domestic", "0.0349", "0.49"),
        fee_grossup("grossup-paypal-domestic-1000", "paypal-invoice", "1000", "domestic", "0.0349", "0.49"),
        fee_grossup("grossup-paypal-international-2000", "paypal-invoice", "2000", "international", "0.0499", "0.49"),
        fee_grossup("grossup-stripe-card-domestic-1000", "stripe-card", "1000", "domestic", "0.029", "0.30"),
        fee_grossup("grossup-stripe-ach-1000-cap", "stripe-ach", "1000", "domestic", "0.008", "0", cap="5"),
        fee_grossup("grossup-stripe-ach-500", "stripe-ach", "500", "domestic", "0.008", "0", cap="5"),
        fee_grossup("grossup-wise-bank-international-1000", "wise-bank", "1000", "international", "0", "6.11"),
        fee_grossup("grossup-wise-card-international-1200", "wise-card", "1200", "international", "0.042", "0.30"),
    ]

    print(json.dumps({"tax": tax_cases, "fees": fee_cases}, indent=2))
