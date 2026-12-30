'use strict';
/*
 * Node test suite for the Newwave Pick 2027 Freelance Tax Tool.
 * Expected values come from tests/oracle.py — an independent Decimal implementation
 * of the published 2027 IRS / SSA rules and the Dec 2026 PayPal / Stripe / Wise fee schedules.
 * Run: node tests/calc.test.js
 */
const assert = require('assert');
const path = require('path');
const C = require(path.join(__dirname, '..', 'assets', 'calc.js'));

let passed = 0;
let failed = 0;
const failures = [];
function test(name, fn) {
  try { fn(); passed++; console.log('  ok   ' + name); }
  catch (err) { failed++; failures.push({ name: name, error: err.message }); console.log('  FAIL ' + name + ' — ' + err.message); }
}
function near(actual, expected, eps, label) {
  if (typeof actual !== 'number' || !isFinite(actual)) throw new Error((label || 'value') + ': not a finite number (' + actual + ')');
  if (Math.abs(actual - expected) > eps) throw new Error((label || 'value') + ': expected ' + expected + ', got ' + actual);
}
const MONEY_EPS = 0.000001;
const RATE_EPS = 1e-9;

/* ---------- 1. Tax cases (manual Decimal oracle) ---------- */
const TAX_CASES = [
  {
    name: "low-income-single",
    input: {"filingStatus": "single", "grossPeriod": "annual", "gross": "15000", "expenses": "0.00", "stateRate": "0", "customSetAside": null},
    expected: {
      annualGross: 15000.0, netProfit: 15000.0, seEarnings: 13852.5, ssTax: 1717.71, medicareTax: 401.72, addlMedicareTax: 0.0, seTax: 2119.43, halfSeDeduction: 1059.72, taxableIncome: 0.0, federalIncomeTax: 0.0, stateTax: 0.0, totalTax: 2119.43, takeHome: 12880.57, quarterlyPayment: 529.86, monthlySetAside: 176.62, perPaycheck: 81.52, setAsideAnnual: 2119.43, effectiveRate: 0.14129533333333333, hasLoss: false, ssWageBaseCapped: false, belowSeThreshold: false
    }
  },
  {
    name: "mid-single-60k-no-expenses",
    input: {"filingStatus": "single", "grossPeriod": "annual", "gross": "60000", "expenses": "0.00", "stateRate": "5", "customSetAside": null},
    expected: {
      annualGross: 60000.0, netProfit: 60000.0, seEarnings: 55410.0, ssTax: 6870.84, medicareTax: 1606.89, addlMedicareTax: 0.0, seTax: 8477.73, halfSeDeduction: 4238.87, taxableIncome: 39161.13, federalIncomeTax: 4443.34, stateTax: 3000.0, totalTax: 15921.07, takeHome: 44078.93, quarterlyPayment: 3980.27, monthlySetAside: 1326.76, perPaycheck: 612.35, setAsideAnnual: 15921.07, effectiveRate: 0.2653511666666667, hasLoss: false, ssWageBaseCapped: false, belowSeThreshold: false
    }
  },
  {
    name: "single-100k-10k-expenses",
    input: {"filingStatus": "single", "grossPeriod": "annual", "gross": "100000", "expenses": "10000.00", "stateRate": "5", "customSetAside": null},
    expected: {
      annualGross: 100000.0, netProfit: 90000.0, seEarnings: 83115.0, ssTax: 10306.26, medicareTax: 2410.34, addlMedicareTax: 0.0, seTax: 12716.6, halfSeDeduction: 6358.3, taxableIncome: 67041.7, federalIncomeTax: 9290.67, stateTax: 4500.0, totalTax: 26507.27, takeHome: 63492.73, quarterlyPayment: 6626.82, monthlySetAside: 2208.94, perPaycheck: 1019.51, setAsideAnnual: 26507.27, effectiveRate: 0.2650727, hasLoss: false, ssWageBaseCapped: false, belowSeThreshold: false
    }
  },
  {
    name: "high-single-250k-above-ss-cap",
    input: {"filingStatus": "single", "grossPeriod": "annual", "gross": "250000", "expenses": "0.00", "stateRate": "5", "customSetAside": null},
    expected: {
      annualGross: 250000.0, netProfit: 250000.0, seEarnings: 230875.0, ssTax: 23845.2, medicareTax: 6695.38, addlMedicareTax: 277.88, seTax: 30818.46, halfSeDeduction: 15270.29, taxableIncome: 218129.71, federalIncomeTax: 45494.51, stateTax: 12500.0, totalTax: 88812.97, takeHome: 161187.03, quarterlyPayment: 22203.24, monthlySetAside: 7401.08, perPaycheck: 3415.88, setAsideAnnual: 88812.97, effectiveRate: 0.35525188, hasLoss: false, ssWageBaseCapped: true, belowSeThreshold: false
    }
  },
  {
    name: "mfj-400k-20k-expenses",
    input: {"filingStatus": "mfj", "grossPeriod": "annual", "gross": "400000", "expenses": "20000.00", "stateRate": "0", "customSetAside": null},
    expected: {
      annualGross: 400000.0, netProfit: 380000.0, seEarnings: 350930.0, ssTax: 23845.2, medicareTax: 10176.97, addlMedicareTax: 908.37, seTax: 34930.54, halfSeDeduction: 17011.09, taxableIncome: 329788.91, federalIncomeTax: 63867.34, stateTax: 0.0, totalTax: 98797.88, takeHome: 281202.12, quarterlyPayment: 24699.47, monthlySetAside: 8233.16, perPaycheck: 3799.92, setAsideAnnual: 98797.88, effectiveRate: 0.2469947, hasLoss: false, ssWageBaseCapped: true, belowSeThreshold: false
    }
  },
  {
    name: "loss-20k-gross-30k-expenses",
    input: {"filingStatus": "single", "grossPeriod": "annual", "gross": "20000", "expenses": "30000.00", "stateRate": "5", "customSetAside": null},
    expected: {
      annualGross: 20000.0, netProfit: 0.0, seEarnings: 0.0, ssTax: 0.0, medicareTax: 0.0, addlMedicareTax: 0.0, seTax: 0.0, halfSeDeduction: 0.0, taxableIncome: 0.0, federalIncomeTax: 0.0, stateTax: 0.0, totalTax: 0.0, takeHome: 0.0, quarterlyPayment: 0.0, monthlySetAside: 0.0, perPaycheck: 0.0, setAsideAnnual: 0.0, effectiveRate: 0.0, hasLoss: true, ssWageBaseCapped: false, belowSeThreshold: false
    }
  },
  {
    name: "monthly-5000-equals-60k",
    input: {"filingStatus": "single", "grossPeriod": "monthly", "gross": "5000", "expenses": "0.00", "stateRate": "5", "customSetAside": null},
    expected: {
      annualGross: 60000.0, netProfit: 60000.0, seEarnings: 55410.0, ssTax: 6870.84, medicareTax: 1606.89, addlMedicareTax: 0.0, seTax: 8477.73, halfSeDeduction: 4238.87, taxableIncome: 39161.13, federalIncomeTax: 4443.34, stateTax: 3000.0, totalTax: 15921.07, takeHome: 44078.93, quarterlyPayment: 3980.27, monthlySetAside: 1326.76, perPaycheck: 612.35, setAsideAnnual: 15921.07, effectiveRate: 0.2653511666666667, hasLoss: false, ssWageBaseCapped: false, belowSeThreshold: false
    }
  },
  {
    name: "quarterly-15000-equals-60k",
    input: {"filingStatus": "single", "grossPeriod": "quarterly", "gross": "15000", "expenses": "0.00", "stateRate": "5", "customSetAside": null},
    expected: {
      annualGross: 60000.0, netProfit: 60000.0, seEarnings: 55410.0, ssTax: 6870.84, medicareTax: 1606.89, addlMedicareTax: 0.0, seTax: 8477.73, halfSeDeduction: 4238.87, taxableIncome: 39161.13, federalIncomeTax: 4443.34, stateTax: 3000.0, totalTax: 15921.07, takeHome: 44078.93, quarterlyPayment: 3980.27, monthlySetAside: 1326.76, perPaycheck: 612.35, setAsideAnnual: 15921.07, effectiveRate: 0.2653511666666667, hasLoss: false, ssWageBaseCapped: false, belowSeThreshold: false
    }
  },
  {
    name: "custom-30pct-set-aside",
    input: {"filingStatus": "single", "grossPeriod": "annual", "gross": "60000", "expenses": "0.00", "stateRate": "5", "customSetAside": 30},
    expected: {
      annualGross: 60000.0, netProfit: 60000.0, seEarnings: 55410.0, ssTax: 6870.84, medicareTax: 1606.89, addlMedicareTax: 0.0, seTax: 8477.73, halfSeDeduction: 4238.87, taxableIncome: 39161.13, federalIncomeTax: 4443.34, stateTax: 3000.0, totalTax: 15921.07, takeHome: 44078.93, quarterlyPayment: 3980.27, monthlySetAside: 1500.0, perPaycheck: 692.31, setAsideAnnual: 18000.0, effectiveRate: 0.2653511666666667, hasLoss: false, ssWageBaseCapped: false, belowSeThreshold: false
    }
  },
  {
    name: "below-400-se-threshold",
    input: {"filingStatus": "single", "grossPeriod": "annual", "gross": "400", "expenses": "0.00", "stateRate": "0", "customSetAside": null},
    expected: {
      annualGross: 400.0, netProfit: 400.0, seEarnings: 369.4, ssTax: 0.0, medicareTax: 0.0, addlMedicareTax: 0.0, seTax: 0.0, halfSeDeduction: 0.0, taxableIncome: 0.0, federalIncomeTax: 0.0, stateTax: 0.0, totalTax: 0.0, takeHome: 400.0, quarterlyPayment: 0.0, monthlySetAside: 0.0, perPaycheck: 0.0, setAsideAnnual: 0.0, effectiveRate: 0.0, hasLoss: false, ssWageBaseCapped: false, belowSeThreshold: true
    }
  },
  {
    name: "just-over-400-se-threshold",
    input: {"filingStatus": "single", "grossPeriod": "annual", "gross": "500", "expenses": "0.00", "stateRate": "0", "customSetAside": null},
    expected: {
      annualGross: 500.0, netProfit: 500.0, seEarnings: 461.75, ssTax: 57.26, medicareTax: 13.39, addlMedicareTax: 0.0, seTax: 70.65, halfSeDeduction: 35.33, taxableIncome: 0.0, federalIncomeTax: 0.0, stateTax: 0.0, totalTax: 70.65, takeHome: 429.35, quarterlyPayment: 17.66, monthlySetAside: 5.89, perPaycheck: 2.72, setAsideAnnual: 70.65, effectiveRate: 0.1413, hasLoss: false, ssWageBaseCapped: false, belowSeThreshold: false
    }
  },
  {
    name: "single-80k-state-13pct",
    input: {"filingStatus": "single", "grossPeriod": "annual", "gross": "80000", "expenses": "0.00", "stateRate": "13", "customSetAside": null},
    expected: {
      annualGross: 80000.0, netProfit: 80000.0, seEarnings: 73880.0, ssTax: 9161.12, medicareTax: 2142.52, addlMedicareTax: 0.0, seTax: 11303.64, halfSeDeduction: 5651.82, taxableIncome: 57748.18, federalIncomeTax: 7246.1, stateTax: 10400.0, totalTax: 28949.74, takeHome: 51050.26, quarterlyPayment: 7237.44, monthlySetAside: 2412.48, perPaycheck: 1113.45, setAsideAnnual: 28949.74, effectiveRate: 0.36187175, hasLoss: false, ssWageBaseCapped: false, belowSeThreshold: false
    }
  },
  {
    name: "single-700k-top-bracket",
    input: {"filingStatus": "single", "grossPeriod": "annual", "gross": "700000", "expenses": "0.00", "stateRate": "0", "customSetAside": null},
    expected: {
      annualGross: 700000.0, netProfit: 700000.0, seEarnings: 646450.0, ssTax: 23845.2, medicareTax: 18747.05, addlMedicareTax: 4018.05, seTax: 46610.3, halfSeDeduction: 21296.13, taxableIncome: 662103.87, federalIncomeTax: 199507.43, stateTax: 0.0, totalTax: 246117.73, takeHome: 453882.27, quarterlyPayment: 61529.43, monthlySetAside: 20509.81, perPaycheck: 9466.07, setAsideAnnual: 246117.73, effectiveRate: 0.35159675714285715, hasLoss: false, ssWageBaseCapped: true, belowSeThreshold: false
    }
  },
  {
    name: "single-18k-standard-deduction-eats-most",
    input: {"filingStatus": "single", "grossPeriod": "annual", "gross": "18000", "expenses": "0.00", "stateRate": "0", "customSetAside": null},
    expected: {
      annualGross: 18000.0, netProfit: 18000.0, seEarnings: 16623.0, ssTax: 2061.25, medicareTax: 482.07, addlMedicareTax: 0.0, seTax: 2543.32, halfSeDeduction: 1271.66, taxableIncome: 128.34, federalIncomeTax: 12.83, stateTax: 0.0, totalTax: 2556.15, takeHome: 15443.85, quarterlyPayment: 639.04, monthlySetAside: 213.01, perPaycheck: 98.31, setAsideAnnual: 2556.15, effectiveRate: 0.14200833333333332, hasLoss: false, ssWageBaseCapped: false, belowSeThreshold: false
    }
  },
  {
    name: "default-demo-60k-5k-expenses",
    input: {"filingStatus": "single", "grossPeriod": "annual", "gross": "60000", "expenses": "5000.00", "stateRate": "5", "customSetAside": null},
    expected: {
      annualGross: 60000.0, netProfit: 55000.0, seEarnings: 50792.5, ssTax: 6298.27, medicareTax: 1472.98, addlMedicareTax: 0.0, seTax: 7771.25, halfSeDeduction: 3885.63, taxableIncome: 34514.37, federalIncomeTax: 3885.72, stateTax: 2750.0, totalTax: 14406.97, takeHome: 40593.03, quarterlyPayment: 3601.74, monthlySetAside: 1200.58, perPaycheck: 554.11, setAsideAnnual: 14406.97, effectiveRate: 0.24011616666666666, hasLoss: false, ssWageBaseCapped: false, belowSeThreshold: false
    }
  },
  {
    name: "mfj-100k-10k-expenses",
    input: {"filingStatus": "mfj", "grossPeriod": "annual", "gross": "100000", "expenses": "10000.00", "stateRate": "5", "customSetAside": null},
    expected: {
      annualGross: 100000.0, netProfit: 90000.0, seEarnings: 83115.0, ssTax: 10306.26, medicareTax: 2410.34, addlMedicareTax: 0.0, seTax: 12716.6, halfSeDeduction: 6358.3, taxableIncome: 50441.7, federalIncomeTax: 5541.0, stateTax: 4500.0, totalTax: 22757.6, takeHome: 67242.4, quarterlyPayment: 5689.4, monthlySetAside: 1896.47, perPaycheck: 875.29, setAsideAnnual: 22757.6, effectiveRate: 0.227576, hasLoss: false, ssWageBaseCapped: false, belowSeThreshold: false
    }
  },
  {
    name: "single-96k-monthly-8000",
    input: {"filingStatus": "single", "grossPeriod": "monthly", "gross": "8000", "expenses": "0.00", "stateRate": "5", "customSetAside": null},
    expected: {
      annualGross: 96000.0, netProfit: 96000.0, seEarnings: 88656.0, ssTax: 10993.34, medicareTax: 2571.02, addlMedicareTax: 0.0, seTax: 13564.36, halfSeDeduction: 6782.18, taxableIncome: 72617.82, federalIncomeTax: 10517.42, stateTax: 4800.0, totalTax: 28881.78, takeHome: 67118.22, quarterlyPayment: 7220.45, monthlySetAside: 2406.82, perPaycheck: 1110.84, setAsideAnnual: 28881.78, effectiveRate: 0.300851875, hasLoss: false, ssWageBaseCapped: false, belowSeThreshold: false
    }
  },
  {
    name: "zero-income",
    input: {"filingStatus": "single", "grossPeriod": "annual", "gross": "0", "expenses": "0.00", "stateRate": "5", "customSetAside": null},
    expected: {
      annualGross: 0.0, netProfit: 0.0, seEarnings: 0.0, ssTax: 0.0, medicareTax: 0.0, addlMedicareTax: 0.0, seTax: 0.0, halfSeDeduction: 0.0, taxableIncome: 0.0, federalIncomeTax: 0.0, stateTax: 0.0, totalTax: 0.0, takeHome: 0.0, quarterlyPayment: 0.0, monthlySetAside: 0.0, perPaycheck: 0.0, setAsideAnnual: 0.0, effectiveRate: 0.0, hasLoss: false, ssWageBaseCapped: false, belowSeThreshold: false
    }
  }
];

TAX_CASES.forEach(function (tc) {
  test('tax / ' + tc.name, function () {
    const r = C.calculateTax(tc.input);
    Object.keys(tc.expected).forEach(function (key) {
      const want = tc.expected[key];
      if (typeof want === 'number') {
        near(r[key], want, key === 'effectiveRate' ? RATE_EPS : MONEY_EPS, key);
      } else {
        assert.strictEqual(r[key], want, key + ': expected ' + want + ', got ' + r[key]);
      }
    });
  });
});

/* ---------- 2. Fee cases (absorb + gross-up) ---------- */
const FEE_CASES = [
  { name: "paypal-domestic-1000", provider: "paypal-invoice", amount: "1000", paymentType: "domestic", mode: "absorb", expected: { invoice: 1000.0, fee: 35.39, net: 964.61 } },
  { name: "paypal-international-1000", provider: "paypal-invoice", amount: "1000", paymentType: "international", mode: "absorb", expected: { invoice: 1000.0, fee: 50.39, net: 949.61 } },
  { name: "stripe-card-domestic-1000", provider: "stripe-card", amount: "1000", paymentType: "domestic", mode: "absorb", expected: { invoice: 1000.0, fee: 29.3, net: 970.7 } },
  { name: "stripe-card-international-1000", provider: "stripe-card", amount: "1000", paymentType: "international", mode: "absorb", expected: { invoice: 1000.0, fee: 44.3, net: 955.7 } },
  { name: "stripe-card-international-2500", provider: "stripe-card", amount: "2500", paymentType: "international", mode: "absorb", expected: { invoice: 2500.0, fee: 110.3, net: 2389.7 } },
  { name: "stripe-ach-domestic-1000-cap", provider: "stripe-ach", amount: "1000", paymentType: "domestic", mode: "absorb", expected: { invoice: 1000.0, fee: 5.0, net: 995.0 } },
  { name: "stripe-ach-domestic-500-uncapped", provider: "stripe-ach", amount: "500", paymentType: "domestic", mode: "absorb", expected: { invoice: 500.0, fee: 4.0, net: 496.0 } },
  { name: "wise-card-domestic-1000", provider: "wise-card", amount: "1000", paymentType: "domestic", mode: "absorb", expected: { invoice: 1000.0, fee: 29.3, net: 970.7 } },
  { name: "wise-card-international-1000", provider: "wise-card", amount: "1000", paymentType: "international", mode: "absorb", expected: { invoice: 1000.0, fee: 42.3, net: 957.7 } },
  { name: "wise-bank-domestic-1000", provider: "wise-bank", amount: "1000", paymentType: "domestic", mode: "absorb", expected: { invoice: 1000.0, fee: 0.0, net: 1000.0 } },
  { name: "wise-bank-international-1000", provider: "wise-bank", amount: "1000", paymentType: "international", mode: "absorb", expected: { invoice: 1000.0, fee: 6.11, net: 993.89 } },
  { name: "paypal-domestic-25", provider: "paypal-invoice", amount: "25", paymentType: "domestic", mode: "absorb", expected: { invoice: 25.0, fee: 1.36, net: 23.64 } },
  { name: "grossup-paypal-domestic-1000", provider: "paypal-invoice", amount: "1000", paymentType: "domestic", mode: "grossup", expected: { invoice: 1036.67, fee: 36.67, net: 1000.0 } },
  { name: "grossup-paypal-international-2000", provider: "paypal-invoice", amount: "2000", paymentType: "international", mode: "grossup", expected: { invoice: 2105.56, fee: 105.56, net: 2000.0 } },
  { name: "grossup-stripe-card-domestic-1000", provider: "stripe-card", amount: "1000", paymentType: "domestic", mode: "grossup", expected: { invoice: 1030.18, fee: 30.18, net: 1000.0 } },
  { name: "grossup-stripe-ach-1000-cap", provider: "stripe-ach", amount: "1000", paymentType: "domestic", mode: "grossup", expected: { invoice: 1005.0, fee: 5.0, net: 1000.0 } },
  { name: "grossup-stripe-ach-500", provider: "stripe-ach", amount: "500", paymentType: "domestic", mode: "grossup", expected: { invoice: 504.04, fee: 4.04, net: 500.0 } },
  { name: "grossup-wise-bank-international-1000", provider: "wise-bank", amount: "1000", paymentType: "international", mode: "grossup", expected: { invoice: 1006.11, fee: 6.11, net: 1000.0 } },
  { name: "grossup-wise-card-international-1200", provider: "wise-card", amount: "1200", paymentType: "international", mode: "grossup", expected: { invoice: 1252.93, fee: 52.93, net: 1200.0 } }
];

FEE_CASES.forEach(function (tc) {
  test('fee / ' + tc.name, function () {
    const r = C.calculateFee(tc.provider, { amount: tc.amount, paymentType: tc.paymentType, mode: tc.mode });
    assert.ok(r && r.available !== false, 'result should be available');
    near(r.invoice, tc.expected.invoice, MONEY_EPS, 'invoice');
    near(r.fee, tc.expected.fee, MONEY_EPS, 'fee');
    near(r.net, tc.expected.net, MONEY_EPS, 'net');
  });
});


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


console.log('');
console.log(passed + ' passed, ' + failed + ' failed');
if (failed > 0) { console.error(JSON.stringify(failures, null, 2)); process.exit(1); }
