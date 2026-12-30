#!/usr/bin/env python3
"""Regenerate tests/calc.test.js from tests/oracle_expected.json.

Run: python3 tests/oracle.py > tests/oracle_expected.json && python3 tests/build_test_file.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
o = json.loads((HERE / "oracle_expected.json").read_text())


def js_val(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return json.dumps(v)
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return repr(v)
    return json.dumps(v)


L = []
L.append("'use strict';")
L.append("/*")
L.append(" * Node test suite for the Newwave Pick 2027 Freelance Tax Tool.")
L.append(" * Expected values come from tests/oracle.py — an independent Decimal implementation")
L.append(" * of the published 2027 IRS / SSA rules and the Dec 2026 PayPal / Stripe / Wise fee schedules.")
L.append(" * Run: node tests/calc.test.js")
L.append(" */")
L.append("const assert = require('assert');")
L.append("const path = require('path');")
L.append("const C = require(path.join(__dirname, '..', 'assets', 'calc.js'));")
L.append("")
L.append("let passed = 0;")
L.append("let failed = 0;")
L.append("const failures = [];")
L.append("function test(name, fn) {")
L.append("  try { fn(); passed++; console.log('  ok   ' + name); }")
L.append("  catch (err) { failed++; failures.push({ name: name, error: err.message }); console.log('  FAIL ' + name + ' — ' + err.message); }")
L.append("}")
L.append("function near(actual, expected, eps, label) {")
L.append("  if (typeof actual !== 'number' || !isFinite(actual)) throw new Error((label || 'value') + ': not a finite number (' + actual + ')');")
L.append("  if (Math.abs(actual - expected) > eps) throw new Error((label || 'value') + ': expected ' + expected + ', got ' + actual);")
L.append("}")
L.append("const MONEY_EPS = 0.000001;")
L.append("const RATE_EPS = 1e-9;")
L.append("")
L.append("/* ---------- 1. Tax cases (manual Decimal oracle) ---------- */")
L.append("const TAX_CASES = [")
for idx, c in enumerate(o["tax"]):
    L.append("  {")
    L.append("    name: %s," % js_val(c["name"]))
    L.append("    input: %s," % json.dumps(c["input"], ensure_ascii=False, separators=(", ", ": ")))
    L.append("    expected: {")
    keys = list(c["expected"].keys())
    L.append("      " + ", ".join("%s: %s" % (k, js_val(c["expected"][k])) for k in keys))
    L.append("    }")
    L.append("  }" + ("," if idx < len(o["tax"]) - 1 else ""))
L.append("];")
L.append("")
L.append("TAX_CASES.forEach(function (tc) {")
L.append("  test('tax / ' + tc.name, function () {")
L.append("    const r = C.calculateTax(tc.input);")
L.append("    Object.keys(tc.expected).forEach(function (key) {")
L.append("      const want = tc.expected[key];")
L.append("      if (typeof want === 'number') {")
L.append("        near(r[key], want, key === 'effectiveRate' ? RATE_EPS : MONEY_EPS, key);")
L.append("      } else {")
L.append("        assert.strictEqual(r[key], want, key + ': expected ' + want + ', got ' + r[key]);")
L.append("      }")
L.append("    });")
L.append("  });")
L.append("});")
L.append("")
L.append("/* ---------- 2. Fee cases (absorb + gross-up) ---------- */")
L.append("const FEE_CASES = [")
for idx, c in enumerate(o["fees"]):
    e = c["expected"]
    L.append("  { name: %s, provider: %s, amount: %s, paymentType: %s, mode: %s, expected: { invoice: %s, fee: %s, net: %s } }%s" % (
        js_val(c["name"]), js_val(c["provider"]), js_val(c["amount"]), js_val(c["paymentType"]), js_val(c["mode"]),
        js_val(e["invoice"]), js_val(e["fee"]), js_val(e["net"]), "," if idx < len(o["fees"]) - 1 else ""))
L.append("];")
L.append("")
L.append("FEE_CASES.forEach(function (tc) {")
L.append("  test('fee / ' + tc.name, function () {")
L.append("    const r = C.calculateFee(tc.provider, { amount: tc.amount, paymentType: tc.paymentType, mode: tc.mode });")
L.append("    assert.ok(r && r.available !== false, 'result should be available');")
L.append("    near(r.invoice, tc.expected.invoice, MONEY_EPS, 'invoice');")
L.append("    near(r.fee, tc.expected.fee, MONEY_EPS, 'fee');")
L.append("    near(r.net, tc.expected.net, MONEY_EPS, 'net');")
L.append("  });")
L.append("});")
L.append("")

EXTRA = r"""
/* ---------- 3. 2027 bracket table boundaries (IRS Rev. Proc. 2026-35) ---------- */
test('brackets / single boundaries', function () {
  near(C.bracketTax('single', 0), 0, 1e-9);
  near(C.bracketTax('single', 12800), 1280, 1e-9);
  near(C.bracketTax('single', 52025), 5987, 1e-9);
  near(C.bracketTax('single', 109125), 18549, 1e-9);
  near(C.bracketTax('single', 208325), 42357, 1e-9);
  near(C.bracketTax('single', 264550), 60349, 1e-9);
  near(C.bracketTax('single', 661375), 199237.75, 1e-9);
  near(C.bracketTax('single', 700000), 199237.75 + (700000 - 661375) * 0.37, 1e-9);
});
test('brackets / mfj boundaries', function () {
  near(C.bracketTax('mfj', 25600), 2560, 1e-9);
  near(C.bracketTax('mfj', 104050), 11974, 1e-9);
  near(C.bracketTax('mfj', 218050), 11974 + (218050 - 104050) * 0.22, 1e-9);
  near(C.bracketTax('mfj', 218250), 37098, 1e-9);
  near(C.bracketTax('mfj', 416650), 84714, 1e-9);
  near(C.bracketTax('mfj', 529100), 120698, 1e-9);
  near(C.bracketTax('mfj', 793650), 213290.5, 1e-9);
  near(C.bracketTax('mfj', 1000000), 213290.5 + (1000000 - 793650) * 0.37, 1e-9);
});

/* ---------- 4. Constants ---------- */
test('constants / 2027 official figures', function () {
  assert.strictEqual(C.IRS_2027.socialSecurityWageBase, 192300);
  assert.strictEqual(C.IRS_2027.standardDeduction.single, 16600);
  assert.strictEqual(C.IRS_2027.standardDeduction.mfj, 33200);
  assert.strictEqual(C.IRS_2027.seEarningsFactor, 0.9235);
  assert.deepStrictEqual(C.IRS_2027.estimatedTaxDeadlines.map(function (d) { return d.iso; }),
    ['2027-04-15', '2027-06-15', '2027-09-15', '2028-01-18']);
});

/* ---------- 5. Input handling ---------- */
test('inputs / comma strings and negative values', function () {
  const a = C.calculateTax({ gross: '60,000', expenses: '5,000', stateRate: '5', filingStatus: 'single' });
  const b = C.calculateTax({ gross: 60000, expenses: 5000, stateRate: 5, filingStatus: 'single' });
  assert.strictEqual(a.totalTax, b.totalTax);
  const neg = C.calculateTax({ gross: -5000, expenses: -20, stateRate: 5 });
  assert.strictEqual(neg.totalTax, 0);
  assert.strictEqual(neg.annualGross, 0);
});
test('inputs / state rate clamps to 0..13', function () {
  const hi = C.calculateTax({ gross: 60000, expenses: 0, stateRate: 50 });
  assert.strictEqual(hi.stateRate, 13);
  const lo = C.calculateTax({ gross: 60000, expenses: 0, stateRate: -4 });
  assert.strictEqual(lo.stateRate, 0);
});
test('inputs / custom set-aside 0 is a real override', function () {
  const r = C.calculateTax({ gross: 60000, expenses: 0, stateRate: 5, customSetAside: '0' });
  assert.strictEqual(r.customOverride, true);
  assert.strictEqual(r.setAsideAnnual, 0);
  assert.strictEqual(r.monthlySetAside, 0);
  assert.strictEqual(r.totalTax, 15921.07);
});
test('inputs / empty custom set-aside falls back to effective rate', function () {
  const r = C.calculateTax({ gross: 60000, expenses: 0, stateRate: 5, customSetAside: '' });
  assert.strictEqual(r.customOverride, false);
  near(r.setAsideRate, 15921.07 / 60000, 1e-9);
  near(r.monthlySetAside, 1326.76, MONEY_EPS);
});

/* ---------- 6. Fee comparison ranking ---------- */
test('compare / domestic absorb picks Wise bank transfer as best, PayPal worst', function () {
  const c = C.compareFees({ amount: 1000, paymentType: 'domestic', mode: 'absorb' });
  assert.strictEqual(c.rows.length, 5);
  assert.strictEqual(c.best.id, 'wise-bank');
  near(c.best.net, 1000, MONEY_EPS);
  const ach = c.rows.filter(function (r) { return r.id === 'stripe-ach'; })[0];
  near(ach.net, 995, MONEY_EPS);
  assert.strictEqual(c.worst.id, 'paypal-invoice');
  near(c.worst.net, 964.61, MONEY_EPS);
  near(c.swing, 35.39, MONEY_EPS);
});
test('compare / international absorb picks Wise bank transfer as best and ACH is unavailable', function () {
  const c = C.compareFees({ amount: 1000, paymentType: 'international', mode: 'absorb' });
  const ach = c.rows.filter(function (r) { return r.id === 'stripe-ach'; })[0];
  assert.strictEqual(ach.available, false);
  assert.strictEqual(c.best.id, 'wise-bank');
  near(c.best.net, 993.89, MONEY_EPS);
  assert.strictEqual(c.worst.id, 'paypal-invoice');
  near(c.worst.net, 949.61, MONEY_EPS);
});
test('compare / grossup domestic ranks by lowest invoice', function () {
  const c = C.compareFees({ amount: 1000, paymentType: 'domestic', mode: 'grossup' });
  assert.strictEqual(c.best.id, 'wise-bank');
  near(c.best.invoice, 1000, MONEY_EPS);
  const ach = c.rows.filter(function (r) { return r.id === 'stripe-ach'; })[0];
  near(ach.invoice, 1005, MONEY_EPS);
  assert.strictEqual(c.worst.id, 'paypal-invoice');
  near(c.worst.invoice, 1036.67, MONEY_EPS);
});
test('compare / grossup international ranks by lowest invoice', function () {
  const c = C.compareFees({ amount: 1000, paymentType: 'international', mode: 'grossup' });
  assert.strictEqual(c.best.id, 'wise-bank');
  near(c.best.invoice, 1006.11, MONEY_EPS);
});

/* ---------- 7. .ics calendar file ---------- */
test('ics / builds a valid 2027 estimated-tax calendar', function () {
  const ics = C.buildICS({ totalTax: 15921.07, dtstamp: '20261231T000000Z' });
  assert.ok(ics.startsWith('BEGIN:VCALENDAR\r\n'), 'starts with VCALENDAR');
  assert.ok(ics.endsWith('END:VCALENDAR\r\n'), 'ends with VCALENDAR + CRLF');
  assert.strictEqual((ics.match(/BEGIN:VEVENT/g) || []).length, 4, '4 events');
  assert.strictEqual((ics.match(/END:VEVENT/g) || []).length, 4, '4 event ends');
  assert.strictEqual((ics.match(/BEGIN:VALARM/g) || []).length, 4, '4 alarms');
  ['DTSTART;VALUE=DATE:20270415', 'DTSTART;VALUE=DATE:20270615', 'DTSTART;VALUE=DATE:20270915', 'DTSTART;VALUE=DATE:20280118'].forEach(function (s) {
    assert.ok(ics.indexOf(s) !== -1, 'missing ' + s);
  });
  ['DTEND;VALUE=DATE:20270416', 'DTEND;VALUE=DATE:20280119'].forEach(function (s) {
    assert.ok(ics.indexOf(s) !== -1, 'missing ' + s);
  });
  assert.strictEqual((ics.match(/TRIGGER:-P7D/g) || []).length, 4, 'one week reminder on each');
  assert.ok(ics.indexOf('DTSTAMP:20261231T000000Z') !== -1, 'dtstamp honored');
  assert.ok(ics.indexOf('Q1 2027 estimated tax due (Form 1040-ES)') !== -1);
  const unfolded = ics.replace(/\r\n /g, '');
  assert.ok(unfolded.indexOf('$3\\,980.27 of $15\\,921.07') !== -1, 'quarter amount 15921.07 / 4 = 3980.27 sits in DESCRIPTION (commas escaped)');
  assert.ok(ics.split('\r\n').every(function (line) { return Buffer.byteLength(line, 'utf8') <= 75; }), 'every line <= 75 octets');
  assert.ok(ics.indexOf('\n\n') === -1, 'CRLF only, no blank lines');
  assert.ok(/\r\n [A-Za-z0-9$]/.test(ics), 'long lines are folded');
});
test('ics / zero tax still produces date-only reminders without amounts', function () {
  const ics = C.buildICS({ totalTax: 0, dtstamp: '20261231T000000Z' });
  assert.strictEqual((ics.match(/BEGIN:VEVENT/g) || []).length, 4);
  assert.ok(ics.indexOf('IRS Direct Pay') !== -1);
});
"""
L.append(EXTRA)
L.append("")
L.append("console.log('');")
L.append("console.log(passed + ' passed, ' + failed + ' failed');")
L.append("if (failed > 0) { console.error(JSON.stringify(failures, null, 2)); process.exit(1); }")
L.append("")

(HERE / "calc.test.js").write_text("\n".join(L))
print("wrote tests/calc.test.js")
