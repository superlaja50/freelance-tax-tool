#!/usr/bin/env python3
"""Independent Decimal oracle (part 2) for the expanded 2027 Freelance Tax Tool.

Covers the four new calculators and the 51 state-page estimates, written as a second
implementation of the published rules (it does not call the JavaScript engine):
  * 1099 vs W-2: employee FICA 6.2% SS (up to $192,300) + 1.45% Medicare + 0.9% additional Medicare
  * S-corp salary vs sole proprietor: employer + employee FICA on salary only, 2027 brackets & std deduction
  * late fee + processor gross-up: progressive fee formula with ACH cap, 30-day month
  * quarterly safe harbor: smaller of 90% of 2027 tax and 100% (110% if prior-year AGI > $150,000) of 2026 tax
  * state income tax: brackets & deductions from data/states-2027.json (Tax Foundation 2026 schedules)

Usage:
  python3 tests/oracle_v2.py            -> prints JSON to stdout
  python3 tests/oracle_v2.py --write    -> writes tests/oracle_v2_expected.json and tests/state_expected.json
"""
import json
import math
import sys
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from oracle import r2, bracket_tax, tax_case, D, STD, SS_BASE, ADDL_THRESHOLD  # noqa: E402

STATES = json.loads((ROOT / "data" / "states-2027.json").read_text(encoding="utf-8"))["states"]

EMP_SS = D("0.062")
EMP_MED = D("0.0145")
ADDL = D("0.009")
STATE_MAX = D("13")


def d(v):
    return D(str(v))


# ---------------------------------------------------------------- 1099 vs W-2
def calc_w2(salary, status="single", state_rate="5"):
    salary = r2(max(D("0"), d(salary)))
    rate = min(STATE_MAX, max(D("0"), d(state_rate)))
    ss_base = min(salary, SS_BASE)
    ss = r2(ss_base * EMP_SS)
    med = r2(salary * EMP_MED)
    addl = r2(max(D("0"), salary - ADDL_THRESHOLD[status]) * ADDL)
    fica = r2(ss + med + addl)
    taxable = r2(max(D("0"), salary - STD[status]))
    fed = r2(bracket_tax(status, taxable))
    state = r2(salary * rate / D("100"))
    total = r2(fica + fed + state)
    take = r2(salary - total)
    employer_fica = r2(ss_base * EMP_SS + salary * EMP_MED)
    return {
        "salary": float(salary), "stateRate": float(rate), "ssTax": float(ss), "medicareTax": float(med),
        "addlMedicareTax": float(addl), "fica": float(fica), "taxableIncome": float(taxable),
        "federalIncomeTax": float(fed), "stateTax": float(state), "totalTax": float(total),
        "takeHome": float(take), "employerFica": float(employer_fica),
        "employerCost": float(r2(salary + employer_fica)),
        "effectiveRate": float(total / salary) if salary > 0 else 0.0,
        "ssWageBaseCapped": bool(salary > SS_BASE),
    }


def tax_1099(gross, expenses, status, state):
    return tax_case("x", status=status, gross=str(gross), expenses=str(expenses), state=str(state))["expected"]


def compare_1099_w2(contract, expenses, salary, status="single", state="5"):
    r1099 = tax_1099(contract, expenses, status, state)
    w2 = calc_w2(salary, status, state)
    diff = r2(d(r1099["takeHome"]) - d(w2["takeHome"]))
    return {
        "takeHome1099": r1099["takeHome"], "totalTax1099": r1099["totalTax"],
        "takeHomeW2": w2["takeHome"], "totalTaxW2": w2["totalTax"],
        "takeHomeDiff": float(diff),
        "w2SalaryToMatch1099": solve_cents(lambda s: d(calc_w2(s, status, state)["takeHome"]), d(r1099["takeHome"])),
        "contractGrossToMatchW2": solve_cents(lambda g: d(tax_1099(g, expenses, status, state)["takeHome"]), d(w2["takeHome"])),
    }


def solve_cents(fn, target):
    """Smallest cent amount whose take-home is >= target (mirrors the JS bisection result)."""
    if target <= 0:
        return 0.0
    lo = 0
    hi = int(max(10_000_000, float(target) * 400) * 100)  # cents
    if fn(D(hi) / D(100)) < target:
        return hi / 100.0
    while lo < hi:
        mid = (lo + hi) // 2
        if fn(D(mid) / D(100)) >= target:
            hi = mid
        else:
            lo = mid + 1
    return lo / 100.0


# ---------------------------------------------------------------- S-corp
def calc_scorp(profit, salary, state_rate="5", admin="1500", status="single"):
    profit = r2(max(D("0"), d(profit)))
    admin = r2(max(D("0"), d(admin)))
    rate = min(STATE_MAX, max(D("0"), d(state_rate)))
    req = max(D("0"), d(salary))

    def employer_tax_on(s):
        return r2(min(s, SS_BASE) * EMP_SS + s * EMP_MED)

    affordable = profit
    if req + employer_tax_on(req) > profit:
        # JS: floats bisection then floor to cent
        lo_f, hi_f = 0.0, float(profit)
        for _ in range(100):
            mid = (lo_f + hi_f) / 2

            def e_tax_float(x):
                return round(min(x, float(SS_BASE)) * 0.062 + x * 0.0145, 2)

            if mid + e_tax_float(mid) <= float(profit):
                lo_f = mid
            else:
                hi_f = mid
        affordable = d(math.floor(lo_f * 100 + 1e-7) / 100)
    sal = r2(min(req, affordable))
    clamped = sal < req

    ss_base = min(sal, SS_BASE)
    e_ss = r2(ss_base * EMP_SS)
    e_med = r2(sal * EMP_MED)
    e_tax = r2(e_ss + e_med)
    w_ss = r2(ss_base * EMP_SS)
    w_med = r2(sal * EMP_MED)
    w_addl = r2(max(D("0"), sal - ADDL_THRESHOLD[status]) * ADDL)
    w_tax = r2(w_ss + w_med + w_addl)
    payroll = r2(e_tax + w_tax)
    dist = r2(max(D("0"), profit - sal - e_tax))
    ordinary = r2(sal + dist)
    taxable = r2(max(D("0"), ordinary - STD[status]))
    fed = r2(bracket_tax(status, taxable))
    state_tax = r2(ordinary * rate / D("100"))
    scorp_total = r2(payroll + fed + state_tax)
    scorp_take = r2(profit - scorp_total - admin)
    sole = tax_1099(profit, 0, status, state_rate)
    tax_savings = r2(d(sole["totalTax"]) - scorp_total)
    net_savings = r2(tax_savings - admin)
    ratio = float(sal / profit) if profit > 0 else 0.0
    if profit <= 0:
        risk = "no-profit"
    elif sal <= 0:
        risk = "no-salary"
    elif dist <= 0:
        risk = "all-wages"
    elif ratio < 0.35:
        risk = "low-salary"
    elif ratio < 0.5:
        risk = "check-comp"
    else:
        risk = "ok"
    return {
        "salary": float(sal), "salaryClamped": bool(clamped), "employerTax": float(e_tax), "employeeTax": float(w_tax),
        "payrollTax": float(payroll), "distribution": float(dist), "ordinaryIncome": float(ordinary),
        "taxableIncome": float(taxable), "federalIncomeTax": float(fed), "stateTax": float(state_tax),
        "scorpTotalTax": float(scorp_total), "scorpTakeHome": float(scorp_take),
        "soleSeTax": sole["seTax"], "soleFederalIncomeTax": sole["federalIncomeTax"], "soleStateTax": sole["stateTax"],
        "soleTotalTax": sole["totalTax"], "soleTakeHome": sole["takeHome"],
        "taxSavings": float(tax_savings), "netSavings": float(net_savings), "salaryRatio": ratio, "risk": risk,
    }


# ---------------------------------------------------------------- late fee + gross-up
RATES = {
    ("paypal-invoice", "domestic"): ("0.0349", "0.49", None),
    ("paypal-invoice", "international"): ("0.0499", "0.49", None),
    ("stripe-card", "domestic"): ("0.029", "0.30", None),
    ("stripe-card", "international"): ("0.044", "0.30", None),
    ("stripe-ach", "domestic"): ("0.008", "0", "5"),
    ("stripe-ach", "international"): None,
    ("wise-card", "domestic"): ("0.029", "0.30", None),
    ("wise-card", "international"): ("0.042", "0.30", None),
    ("wise-bank", "domestic"): ("0", "0", None),
    ("wise-bank", "international"): ("0", "6.11", None),
    ("upwork", "domestic"): ("0.10", "0", None),
    ("upwork", "international"): ("0.10", "0", None),
    ("fiverr", "domestic"): ("0.20", "0", None),
    ("fiverr", "international"): ("0.20", "0", None),
}


def late_fee(principal, rate_pct="1.5", days=30, grace=0, compound=False):
    principal = r2(max(D("0"), d(principal)))
    rate = min(D("100"), max(D("0"), d(rate_pct)))
    billable = max(0, int(days) - int(grace))
    months = D(billable) / D("30")
    if compound:
        raw = float(principal) * (math.pow(1 + float(rate) / 100, float(months)) - 1)
        fee = r2(d(repr(round(raw, 10))))
    else:
        fee = r2(principal * rate / D("100") * months)
    return {"fee": float(fee), "total": float(r2(principal + fee)), "billableDays": billable,
            "months": float(months), "dailyAccrual": float(r2(principal * rate / D("100") / D("30")))}


def fee_on(rate_spec, amount):
    p, f, cap = rate_spec
    fee = amount * d(p) + d(f)
    if cap is not None and fee > d(cap):
        fee = d(cap)
    return r2(fee)


def late_fee_grossup(net_target, schedule_id, payment_type="domestic", rate_pct="1.5", days=30, grace=0,
                     compound=False, custom_percent=None):
    spec = RATES.get((schedule_id, payment_type))
    if spec is None:
        return {"available": False}
    if custom_percent is not None:
        spec = (str(d(custom_percent) / D("100")), "0", None)
    p, f, cap = spec
    target = r2(max(D("0"), d(net_target)))
    if cap is not None:
        uncapped = target / (D("1") - d(p))
        raw = uncapped if d(p) * uncapped <= d(cap) else target + d(cap)
    else:
        raw = (target + d(f)) / (D("1") - d(p))
    cents = (raw * D("100") - D("0.000001")).to_integral_value(rounding=ROUND_CEILING)
    base_invoice = r2(cents / D("100"))
    lf = late_fee(base_invoice, rate_pct, days, grace, compound)
    fee_l = d(lf["fee"])
    total_invoice = r2(base_invoice + fee_l)
    fee_total = fee_on(spec, total_invoice)
    received = r2(total_invoice - fee_total)
    return {
        "available": True, "baseInvoice": float(base_invoice), "lateFee": float(fee_l),
        "totalInvoice": float(total_invoice), "feeOnTotal": float(fee_total), "received": float(received),
        "lateFeeKept": float(r2(received - target)),
    }


# ---------------------------------------------------------------- safe harbor
def safe_harbor(prior_tax, prior_agi, current_tax, status="single"):
    prior_tax = r2(max(D("0"), d(prior_tax)))
    prior_agi = max(D("0"), d(prior_agi))
    cy = r2(max(D("0"), d(current_tax)))
    threshold = D("75000") if status == "mfs" else D("150000")
    high = prior_agi > threshold
    prior_pct = d("1.10") if high else d("1.00")
    prior_req = r2(prior_tax * prior_pct)
    cur_req = r2(cy * D("0.90"))
    if prior_tax <= 0:
        req, binding = D("0"), "prior-zero"
    elif prior_req <= cur_req:
        req, binding = prior_req, "prior-year"
    else:
        req, binding = cur_req, "current-year"
    q = r2(req / D("4"))
    last = r2(req - q * D("3"))
    return {
        "highIncome": bool(high), "priorPct": float(prior_pct), "priorRequired": float(prior_req),
        "currentRequired": float(cur_req), "requiredAnnual": float(req), "binding": binding,
        "perQuarter": float(q), "lastQuarter": float(last),
        "currentYearGap": float(r2(max(D("0"), cy - req))), "underDeMinimis": bool(cy < D("1000")),
        "safeHarborShareOfCurrent": float(req / cy) if cy > 0 else 0.0,
    }


# ---------------------------------------------------------------- state income tax
def state_tax_from_brackets(income, brackets):
    x = max(D("0"), d(income))
    tax = D("0")
    for i, b in enumerate(brackets):
        lower = d(b["over"])
        upper = d(brackets[i + 1]["over"]) if i + 1 < len(brackets) else None
        if upper is None or x <= upper:
            portion = x - lower
        else:
            portion = upper - lower
        if x > lower and portion > 0:
            tax += portion * d(b["ratePct"]) / D("100")
    return r2(tax)


def state_estimate(state, net, half, status="single"):
    if state["type"] in ("none", "capital_gains_only"):
        return {"agi": D("0"), "std": D("0"), "exemption": D("0"), "taxable": D("0"), "tax": D("0")}
    key = "couple" if status == "mfj" else "single"
    agi = max(D("0"), r2(max(D("0"), net) - max(D("0"), half)))
    std = d(state["standardDeduction"][key]) if isinstance(state["standardDeduction"][key], (int, float)) else D("0")
    pe = d(state["personalExemption"][key]) if isinstance(state["personalExemption"][key], (int, float)) else D("0")
    taxable = max(D("0"), r2(agi - std - pe))
    tax = state_tax_from_brackets(taxable, state["mfj"] if status == "mfj" else state["single"])
    return {"agi": agi, "std": std, "exemption": pe, "taxable": taxable, "tax": tax}


def state_page(state, gross="60000", expenses="5000", status="single"):
    base = tax_1099(gross, expenses, status, "0")
    net = d(base["netProfit"])
    half = d(base["halfSeDeduction"])
    est = state_estimate(state, net, half, status)
    rate = (est["tax"] / net * D("100")) if net > 0 else D("0")
    rate = min(STATE_MAX, max(D("0"), rate))
    state_tax = r2(net * rate / D("100"))
    se = d(base["seTax"])
    fed = d(base["federalIncomeTax"])
    total = r2(se + fed + state_tax)
    annual = d(base["annualGross"])
    return {
        "stateRate": float(rate), "stateTaxable": float(est["taxable"]), "stateTaxEstimate": float(est["tax"]),
        "stateTax": float(state_tax), "totalTax": float(total), "effectiveRate": float(total / annual),
        "monthlySetAside": float(r2(total / D("12"))), "quarterlyPayment": float(r2(total / D("4"))),
        "takeHome": float(r2(net - total)),
    }


def main():
    cases = {"w2": [], "compare": [], "scorp": [], "late": [], "lateGrossup": [], "safeHarbor": [], "brackets": []}

    for name, salary, status, state in [
        ("w2-80k-single-5pct", "80000", "single", "5"),
        ("w2-18k-single-0pct", "18000", "single", "0"),
        ("w2-250k-single-0pct-ss-cap-addl", "250000", "single", "0"),
        ("w2-400k-mfj-5pct-ss-cap", "400000", "mfj", "5"),
        ("w2-zero", "0", "single", "5"),
    ]:
        cases["w2"].append({"name": name, "input": {"salary": salary, "filingStatus": status, "stateRate": state},
                            "expected": calc_w2(salary, status, state)})

    for name, contract, expenses, salary, status, state in [
        ("compare-80k-vs-80k-single-5pct", "80000", "0", "80000", "single", "5"),
        ("compare-60k-5k-vs-80k-single-5pct", "60000", "5000", "80000", "single", "5"),
        ("compare-120k-10k-vs-100k-mfj-0pct", "120000", "10000", "100000", "mfj", "0"),
        ("compare-150k-vs-110k-single-9pct", "150000", "0", "110000", "single", "9"),
    ]:
        cases["compare"].append({"name": name, "input": {
            "contractGross": contract, "expenses": expenses, "salary": salary,
            "filingStatus": status, "stateRate": state}, "expected": compare_1099_w2(contract, expenses, salary, status, state)})

    for name, profit, salary, state, admin, status in [
        ("scorp-150k-salary80k-single-5pct", "150000", "80000", "5", "1500", "single"),
        ("scorp-150k-salary40k-single-5pct-lowcomp", "150000", "40000", "5", "1500", "single"),
        ("scorp-90k-salary90k-0pct-allwages", "90000", "90000", "0", "0", "single"),
        ("scorp-300k-salary120k-mfj-5pct", "300000", "120000", "5", "2000", "mfj"),
        ("scorp-60k-salary20k-0pct", "60000", "20000", "0", "1500", "single"),
        ("scorp-150k-salary200k-clamped", "150000", "200000", "5", "1500", "single"),
        ("scorp-500k-salary200k-single-0pct-sscap", "500000", "200000", "0", "2500", "single"),
    ]:
        cases["scorp"].append({"name": name, "input": {
            "profit": profit, "salary": salary, "stateRate": state, "adminCosts": admin,
            "filingStatus": status}, "expected": calc_scorp(profit, salary, state, admin, status)})

    for name, principal, rate, days, grace, comp in [
        ("late-1000-1.5pct-45d-grace5-simple", "1000", "1.5", 45, 5, False),
        ("late-1000-1.5pct-60d-compound", "1000", "1.5", 60, 0, True),
        ("late-2500-2pct-15d-simple", "2500", "2", 15, 0, False),
        ("late-zero-days", "1000", "1.5", 0, 0, False),
        ("late-grace-covers-all", "1000", "1.5", 10, 15, False),
    ]:
        cases["late"].append({"name": name, "input": {
            "principal": principal, "ratePctPerMonth": rate, "daysLate": days, "graceDays": grace,
            "compound": comp}, "expected": late_fee(principal, rate, days, grace, comp)})

    for name, net, sid, kind, rate, days, grace, comp, custom in [
        ("lg-paypal-domestic-1000-30d", "1000", "paypal-invoice", "domestic", "1.5", 30, 0, False, None),
        ("lg-stripe-card-intl-2500-45d", "2500", "stripe-card", "international", "1.5", 45, 0, False, None),
        ("lg-stripe-ach-domestic-2000-30d-cap", "2000", "stripe-ach", "domestic", "1.5", 30, 0, False, None),
        ("lg-wise-bank-intl-1000-30d", "1000", "wise-bank", "international", "1.5", 30, 0, False, None),
        ("lg-upwork-3000-10pct-30d", "3000", "upwork", "domestic", "1.5", 30, 0, False, None),
        ("lg-upwork-3000-custom12-60d-compound", "3000", "upwork", "domestic", "1.5", 60, 0, True, "12"),
        ("lg-fiverr-500-30d", "500", "fiverr", "domestic", "1.5", 30, 0, False, None),
        ("lg-stripe-ach-intl-unavailable", "1000", "stripe-ach", "international", "1.5", 30, 0, False, None),
    ]:
        cases["lateGrossup"].append({"name": name, "input": {
            "netTarget": net, "scheduleId": sid, "paymentType": kind, "ratePctPerMonth": rate,
            "daysLate": days, "graceDays": grace, "compound": comp, "customPercent": custom},
            "expected": late_fee_grossup(net, sid, kind, rate, days, grace, comp, custom)})

    for name, prior, agi, cur, status in [
        ("sh-prior-9k-agi120k-cy16k", "9000", "120000", "16000", "single"),
        ("sh-prior-9k-agi180k-cy16k-110pct", "9000", "180000", "16000", "single"),
        ("sh-cy-8k-prior-9k-current-binds", "9000", "120000", "8000", "single"),
        ("sh-mfj-prior-12k-agi200k-cy20k", "12000", "200000", "20000", "mfj"),
        ("sh-prior-zero", "0", "50000", "15000", "single"),
        ("sh-under-1000", "900", "40000", "800", "single"),
        ("sh-mfs-agi80k-110pct", "5000", "80000", "12000", "mfs"),
        ("sh-odd-cent-split", "9001.50", "100000", "50000", "single"),
        ("sh-agi-exactly-150k-not-high", "10000", "150000", "11000", "single"),
    ]:
        cases["safeHarbor"].append({"name": name, "input": {
            "priorYearTax": prior, "priorYearAgi": agi, "currentYearTax": cur, "filingStatus": status},
            "expected": safe_harbor(prior, agi, cur, status)})

    # bracket-level checks against the real data file
    for abbr, income, status in [("CA", "60000", "single"), ("CA", "1500000", "single"), ("AL", "10000", "single"),
                                 ("ND", "30000", "single"), ("ND", "60000", "single"), ("SC", "10000", "single"),
                                 ("NY", "500000", "mfj"), ("DC", "120000", "single")]:
        st = next(s for s in STATES if s["abbr"] == abbr)
        br = st["mfj"] if status == "mfj" else st["single"]
        cases["brackets"].append({"name": f"brackets-{abbr}-{income}-{status}", "abbr": abbr, "income": income,
                                  "filingStatus": status, "expected": {"tax": float(state_tax_from_brackets(income, br))}})

    # every state page: default (60k / 5k) + second scenario (120k / 10k), single
    state_expected = {}
    for st in STATES:
        state_expected[st["slug"]] = {
            "abbr": st["abbr"], "name": st["name"],
            "default": state_page(st, "60000", "5000", "single"),
            "scenario2": state_page(st, "120000", "10000", "single"),
        }

    out = {"cases": cases, "counts": {k: len(v) for k, v in cases.items()}}
    if "--write" in sys.argv:
        (HERE / "oracle_v2_expected.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
        (HERE / "state_expected.json").write_text(json.dumps(state_expected, indent=1) + "\n", encoding="utf-8")
        print("wrote tests/oracle_v2_expected.json and tests/state_expected.json", out["counts"])
    else:
        print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
