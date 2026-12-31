'use strict';
/*
 * Node test suite (part 2) for the expanded 2027 Freelance Tax Tool.
 * Expected values come from tests/oracle_v2.py — an independent Decimal implementation.
 * Covers: 1099 vs W-2, S-corp salary, late fee + gross-up, safe harbor, state brackets,
 * and the default numbers every one of the 51 state pages must render (tests/state_expected.json).
 * Run: node tests/calc_v2.test.js
 */
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const C = require(path.join(__dirname, '..', 'assets', 'calc.js'));

const ORACLE = JSON.parse(fs.readFileSync(path.join(__dirname, 'oracle_v2_expected.json'), 'utf8')).cases;
const STATE_EXPECTED = JSON.parse(fs.readFileSync(path.join(__dirname, 'state_expected.json'), 'utf8'));
const STATES = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'data', 'states-2027.json'), 'utf8')).states;

let passed = 0, failed = 0;
const failures = [];
function test(name, fn) {
  try { fn(); passed++; }
  catch (err) { failed++; failures.push({ name, error: err.message }); console.log('  FAIL ' + name + ' — ' + err.message); }
}
function near(actual, expected, eps, label) {
  if (typeof actual !== 'number' || !isFinite(actual)) throw new Error((label || 'value') + ': not a finite number (' + actual + ')');
  if (Math.abs(actual - expected) > eps) throw new Error((label || 'value') + ': expected ' + expected + ', got ' + actual);
}
const EPS = 1e-6;

function checkFields(actual, expected, skip) {
  Object.keys(expected).forEach(function (k) {
    if (skip && skip.indexOf(k) !== -1) return;
    const e = expected[k], a = actual[k];
    if (typeof e === 'number') near(a, e, EPS, k);
    else assert.strictEqual(a, e, k + ': expected ' + JSON.stringify(e) + ', got ' + JSON.stringify(a));
  });
}

/* ---------- 1. W-2 ---------- */
ORACLE.w2.forEach(function (c) {
  test('w2 / ' + c.name, function () {
    const r = C.calcW2({ salary: c.input.salary, filingStatus: c.input.filingStatus, stateRate: c.input.stateRate });
    checkFields(r, c.expected);
  });
});

/* ---------- 2. 1099 vs W-2 ---------- */
ORACLE.compare.forEach(function (c) {
  test('compare1099W2 / ' + c.name, function () {
    const r = C.compare1099W2(c.input);
    near(r.contract1099.takeHome, c.expected.takeHome1099, EPS, 'takeHome1099');
    near(r.contract1099.totalTax, c.expected.totalTax1099, EPS, 'totalTax1099');
    near(r.w2.takeHome, c.expected.takeHomeW2, EPS, 'takeHomeW2');
    near(r.w2.totalTax, c.expected.totalTaxW2, EPS, 'totalTaxW2');
    near(r.takeHomeDiff, c.expected.takeHomeDiff, EPS, 'takeHomeDiff');
    // Solved amounts: rounding at the cent makes take-home wiggle by one cent, so the two
    // independent solvers can land a few cents apart — both must reach the target.
    near(r.w2SalaryToMatch1099, c.expected.w2SalaryToMatch1099, 0.05, 'w2SalaryToMatch1099');
    near(r.contractGrossToMatchW2, c.expected.contractGrossToMatchW2, 0.05, 'contractGrossToMatchW2');
    const s = r.w2SalaryToMatch1099;
    const atS = C.calcW2({ salary: s, filingStatus: c.input.filingStatus, stateRate: c.input.stateRate }).takeHome;
    const belowS = C.calcW2({ salary: s - 0.05, filingStatus: c.input.filingStatus, stateRate: c.input.stateRate }).takeHome;
    assert.ok(atS >= c.expected.takeHome1099 - EPS, 'salary ' + s + ' reaches take-home ' + atS);
    assert.ok(belowS < c.expected.takeHome1099, 'salary ' + (s - 0.05) + ' falls short: ' + belowS);
    const g = r.contractGrossToMatchW2;
    const mk = function (x) { return C.calculateTax({ filingStatus: c.input.filingStatus, gross: x, expenses: c.input.expenses, stateRate: c.input.stateRate, customSetAside: null }).takeHome; };
    assert.ok(mk(g) >= c.expected.takeHomeW2 - EPS, 'contract ' + g + ' reaches ' + mk(g));
    assert.ok(mk(g - 0.05) < c.expected.takeHomeW2, 'contract ' + (g - 0.05) + ' falls short: ' + mk(g - 0.05));
  });
});

/* ---------- 3. S-corp ---------- */
ORACLE.scorp.forEach(function (c) {
  test('scorp / ' + c.name, function () {
    const r = C.calcSCorp(c.input);
    checkFields(r, c.expected);
  });
});

/* ---------- 4. late fee ---------- */
ORACLE.late.forEach(function (c) {
  test('lateFee / ' + c.name, function () {
    const r = C.lateFee(c.input);
    checkFields(r, c.expected, c.input.compound ? ['fee', 'total'] : []);
    if (c.input.compound) {
      near(r.fee, c.expected.fee, 0.011, 'fee');
      near(r.total, c.expected.total, 0.011, 'total');
    }
  });
});

/* ---------- 5. late fee + gross-up ---------- */
ORACLE.lateGrossup.forEach(function (c) {
  test('lateFeeGrossUp / ' + c.name, function () {
    const r = C.lateFeeGrossUp(c.input);
    if (c.expected.available === false) {
      assert.strictEqual(r.available, false);
      return;
    }
    checkFields(r, c.expected, c.input.compound ? ['lateFee', 'totalInvoice', 'received', 'lateFeeKept'] : []);
    if (c.input.compound) {
      near(r.lateFee, c.expected.lateFee, 0.011, 'lateFee');
      near(r.totalInvoice, c.expected.totalInvoice, 0.011, 'totalInvoice');
      near(r.received, c.expected.received, 0.011, 'received');
    }
  });
});

/* ---------- 6. safe harbor ---------- */
ORACLE.safeHarbor.forEach(function (c) {
  test('safeHarbor / ' + c.name, function () {
    const r = C.safeHarbor(c.input);
    checkFields(r, c.expected);
    // schedule: 4 dates, amounts sum to the required annual payment
    assert.strictEqual(r.schedule.length, 4);
    const sum = r.schedule.reduce(function (a, q) { return a + q.amount; }, 0);
    near(sum, c.expected.requiredAnnual, 1e-6, 'schedule sum');
    assert.deepStrictEqual(r.schedule.map(function (q) { return q.iso; }), ['2027-04-15', '2027-06-15', '2027-09-15', '2028-01-18']);
  });
});

/* ---------- 7. state brackets from the real data file ---------- */
ORACLE.brackets.forEach(function (c) {
  test('brackets / ' + c.name, function () {
    const st = STATES.find(function (s) { return s.abbr === c.abbr; });
    const br = c.filingStatus === 'mfj' ? st.mfj : st.single;
    near(C.stateTaxFromBrackets(c.income, br), c.expected.tax, EPS, 'tax');
  });
});

/* ---------- 8. all 51 state pages: default & scenario-2 numbers ---------- */
const statePage = function (state, gross, expenses, filingStatus) {
  const base = C.calculateTax({ filingStatus: filingStatus, grossPeriod: 'annual', gross: gross, expenses: expenses, stateRate: 0, customSetAside: null });
  const est = C.stateTaxEstimate(state, base.netProfit, base.halfSeDeduction, filingStatus);
  const rate = base.netProfit > 0 ? (est.tax / base.netProfit * 100) : 0;
  const r = C.calculateTax({ filingStatus: filingStatus, grossPeriod: 'annual', gross: gross, expenses: expenses, stateRate: rate, customSetAside: null });
  return {
    stateRate: r.stateRate, stateTaxable: est.taxable, stateTaxEstimate: est.tax, stateTax: r.stateTax,
    totalTax: r.totalTax, effectiveRate: r.effectiveRate, monthlySetAside: r.monthlySetAside,
    quarterlyPayment: r.quarterlyPayment, takeHome: r.takeHome
  };
};

STATES.forEach(function (st) {
  test('state page / ' + st.abbr + ' ' + st.name + ' default 60k/5k', function () {
    const exp = STATE_EXPECTED[st.slug].default;
    const got = statePage(st, '60000', '5000', 'single');
    near(got.stateRate, exp.stateRate, 1e-6, 'stateRate');
    near(got.stateTaxable, exp.stateTaxable, EPS, 'stateTaxable');
    near(got.stateTaxEstimate, exp.stateTaxEstimate, EPS, 'stateTaxEstimate');
    near(got.stateTax, exp.stateTax, EPS, 'stateTax');
    near(got.totalTax, exp.totalTax, EPS, 'totalTax');
    near(got.effectiveRate, exp.effectiveRate, 1e-9, 'effectiveRate');
    near(got.monthlySetAside, exp.monthlySetAside, EPS, 'monthlySetAside');
    near(got.quarterlyPayment, exp.quarterlyPayment, EPS, 'quarterlyPayment');
    near(got.takeHome, exp.takeHome, EPS, 'takeHome');
  });
  test('state page / ' + st.abbr + ' ' + st.name + ' scenario 120k/10k', function () {
    const exp = STATE_EXPECTED[st.slug].scenario2;
    const got = statePage(st, '120000', '10000', 'single');
    near(got.stateTax, exp.stateTax, EPS, 'stateTax');
    near(got.totalTax, exp.totalTax, EPS, 'totalTax');
    near(got.monthlySetAside, exp.monthlySetAside, EPS, 'monthlySetAside');
  });
});

/* ---------- 9. data consistency: JSON planning files match the engine ---------- */
test('data / irs-2027.json matches calc.js IRS_2027 constants', function () {
  const irs = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'data', 'irs-2027.json'), 'utf8'));
  assert.strictEqual(irs.standardDeduction.single, C.IRS_2027.standardDeduction.single);
  assert.strictEqual(irs.standardDeduction.mfj, C.IRS_2027.standardDeduction.mfj);
  assert.strictEqual(irs.socialSecurityWageBase, C.IRS_2027.socialSecurityWageBase);
  assert.strictEqual(irs.seEarningsFactor, C.IRS_2027.seEarningsFactor);
  assert.strictEqual(irs.additionalMedicareThreshold.single, C.IRS_2027.additionalMedicareThreshold.single);
  assert.strictEqual(irs.brackets.single.length, 7);
  irs.brackets.single.forEach(function (b, i) {
    assert.strictEqual(b.rate, C.IRS_2027.brackets.single[i].rate);
    assert.strictEqual(b.base, C.IRS_2027.brackets.single[i].base);
    assert.strictEqual(b.from, C.IRS_2027.brackets.single[i].from);
    assert.strictEqual(b.upTo === null ? Infinity : b.upTo, C.IRS_2027.brackets.single[i].upTo);
  });
  irs.brackets.mfj.forEach(function (b, i) {
    assert.strictEqual(b.rate, C.IRS_2027.brackets.mfj[i].rate);
    assert.strictEqual(b.base, C.IRS_2027.brackets.mfj[i].base);
    assert.strictEqual(b.upTo === null ? Infinity : b.upTo, C.IRS_2027.brackets.mfj[i].upTo);
  });
  assert.deepStrictEqual(irs.estimatedTaxDeadlines.map(function (d) { return d.iso; }), C.IRS_2027.estimatedTaxDeadlines.map(function (d) { return d.iso; }));
});

test('data / fees-2027.json processors match calc.js FEE_SCHEDULES', function () {
  const fees = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'data', 'fees-2027.json'), 'utf8'));
  assert.strictEqual(fees.processors.length, C.FEE_SCHEDULES.length);
  fees.processors.forEach(function (p, i) {
    const s = C.FEE_SCHEDULES[i];
    assert.strictEqual(p.id, s.id);
    assert.strictEqual(p.domestic.percent, s.domestic.percent);
    assert.strictEqual(p.domestic.fixed, s.domestic.fixed);
    assert.strictEqual(p.domestic.cap, s.domestic.cap);
    if (s.international) {
      assert.strictEqual(p.international.percent, s.international.percent);
      assert.strictEqual(p.international.fixed, s.international.fixed);
    } else {
      assert.strictEqual(p.international, null);
    }
  });
  const up = fees.platforms.find(function (p) { return p.id === 'upwork'; });
  const fi = fees.platforms.find(function (p) { return p.id === 'fiverr'; });
  assert.strictEqual(up.percent, 0.10);
  assert.strictEqual(fi.percent, 0.20);
  const upJs = C.PLATFORM_FEES.find(function (p) { return p.id === 'upwork'; });
  assert.strictEqual(upJs.domestic.percent, up.percent);
  assert.strictEqual(C.PLATFORM_FEES.find(function (p) { return p.id === 'fiverr'; }).domestic.percent, fi.percent);
});

test('data / states-2027.json has 51 jurisdictions with complete data', function () {
  assert.strictEqual(STATES.length, 51);
  assert.strictEqual(new Set(STATES.map(function (s) { return s.abbr; })).size, 51);
  assert.strictEqual(new Set(STATES.map(function (s) { return s.slug; })).size, 51);
  const types = { none: 0, flat: 0, graduated: 0, capital_gains_only: 0 };
  STATES.forEach(function (s) {
    assert.ok(types.hasOwnProperty(s.type), s.abbr + ' type ' + s.type);
    types[s.type]++;
    if (s.type === 'none' || s.type === 'capital_gains_only') {
      assert.strictEqual(s.single.length, 0, s.abbr + ' should have no earned-income brackets');
      assert.strictEqual(s.topRatePct, 0, s.abbr + ' top rate');
    } else {
      assert.ok(s.single.length >= 1 && s.mfj.length >= 1, s.abbr + ' brackets');
      assert.strictEqual(s.bracketCount, s.single.length);
      for (let i = 1; i < s.single.length; i++) assert.ok(s.single[i].over > s.single[i - 1].over, s.abbr + ' single brackets ascending');
      for (let i = 1; i < s.mfj.length; i++) assert.ok(s.mfj[i].over > s.mfj[i - 1].over, s.abbr + ' mfj brackets ascending');
      assert.strictEqual(s.topRatePct, Math.max.apply(null, s.single.map(function (b) { return b.ratePct; })));
    }
    assert.ok(s.source.indexOf('taxfoundation.org') !== -1);
  });
  assert.strictEqual(types.none, 8);
  assert.strictEqual(types.flat, 15);
  assert.strictEqual(types.graduated, 27); // 26 states + DC
  assert.strictEqual(types.capital_gains_only, 1); // Washington
  const meta = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'data', 'states-2027.json'), 'utf8')).meta;
  assert.strictEqual(meta.dataTaxYear, 2026);
  assert.ok(meta.note.indexOf('No state had published a separate tax-year-2027') === 0);
});

console.log('');
if (failed) console.log(JSON.stringify(failures, null, 2));
console.log(passed + ' passed, ' + failed + ' failed');
if (failed > 0) process.exit(1);
