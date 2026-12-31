/*!
 * Newwave Pick — Freelance Tax Tool (tax year 2027)
 * Pure calculation engine. No dependencies, no network calls.
 * Runs in the browser (window.FreelanceCalc) and in Node (module.exports).
 *
 * Sources (checked December 31, 2026):
 *  - IRS Rev. Proc. 2026-35 (Nov 5, 2026) — 2027 tax brackets & standard deduction
 *  - SSA 2027 COLA fact sheet / Contribution and Benefit Base — $192,300 wage base
 *  - IRS Topic 560 — Additional Medicare Tax (0.9% over $200,000 / $250,000)
 *  - IRS Publication 509 (2027) — estimated tax payment dates
 *  - PayPal US merchant fees (updated Nov 4, 2026), Stripe US pricing, Wise Business fees
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.FreelanceCalc = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var TAX_YEAR = 2027;

  var IRS_2027 = {
    taxYear: 2027,
    standardDeduction: { single: 16600, mfj: 33200 },
    brackets: {
      single: [
        { upTo: 12800, rate: 0.10, base: 0, from: 0 },
        { upTo: 52025, rate: 0.12, base: 1280, from: 12800 },
        { upTo: 109125, rate: 0.22, base: 5987, from: 52025 },
        { upTo: 208325, rate: 0.24, base: 18549, from: 109125 },
        { upTo: 264550, rate: 0.32, base: 42357, from: 208325 },
        { upTo: 661375, rate: 0.35, base: 60349, from: 264550 },
        { upTo: Infinity, rate: 0.37, base: 199237.75, from: 661375 }
      ],
      mfj: [
        { upTo: 25600, rate: 0.10, base: 0, from: 0 },
        { upTo: 104050, rate: 0.12, base: 2560, from: 25600 },
        { upTo: 218250, rate: 0.22, base: 11974, from: 104050 },
        { upTo: 416650, rate: 0.24, base: 37098, from: 218250 },
        { upTo: 529100, rate: 0.32, base: 84714, from: 416650 },
        { upTo: 793650, rate: 0.35, base: 120698, from: 529100 },
        { upTo: Infinity, rate: 0.37, base: 213290.50, from: 793650 }
      ]
    },
    socialSecurityWageBase: 192300,
    socialSecurityRate: 0.124,
    medicareRate: 0.029,
    additionalMedicareRate: 0.009,
    additionalMedicareThreshold: { single: 200000, mfj: 250000 },
    seEarningsFactor: 0.9235,
    seMinimumNetEarnings: 400,
    /* Estimated tax payment due dates for calendar-year filers (IRS Pub. 509 / IRC 6654 & 7503).
       Q4 falls on Sat Jan 15, 2028 -> Mon Jan 17 is MLK Day -> Tue Jan 18, 2028. */
    estimatedTaxDeadlines: [
      { id: 'Q1', period: 'Jan 1 – Mar 31, 2027', iso: '2027-04-15', pretty: 'Thursday, April 15, 2027' },
      { id: 'Q2', period: 'Apr 1 – May 31, 2027', iso: '2027-06-15', pretty: 'Tuesday, June 15, 2027' },
      { id: 'Q3', period: 'Jun 1 – Aug 31, 2027', iso: '2027-09-15', pretty: 'Wednesday, September 15, 2027' },
      { id: 'Q4', period: 'Sep 1 – Dec 31, 2027', iso: '2028-01-18', pretty: 'Tuesday, January 18, 2028' }
    ]
  };

  /* US fee schedules for a US-based freelancer, checked December 31, 2026.
     percent/fixed = fee on the invoice amount; cap = maximum percentage fee (ACH). */
  var FEE_SCHEDULES = [
    {
      id: 'paypal-invoice',
      name: 'PayPal',
      product: 'Invoice / Checkout',
      detail: 'Commercial transaction, PayPal Checkout or PayPal invoice. Card-funded invoices run 2.99% + $0.49.',
      domestic: { percent: 0.0349, fixed: 0.49, cap: null },
      international: { percent: 0.0499, fixed: 0.49, cap: null },
      rateLabelDomestic: '3.49% + $0.49',
      rateLabelInternational: '4.99% + $0.49',
      intlNote: 'Domestic rate + 1.50% cross-border fee: 3.49% + 1.50% + $0.49',
      source: 'https://www.paypal.com/us/business/paypal-business-fees'
    },
    {
      id: 'stripe-card',
      name: 'Stripe',
      product: 'Card payment',
      detail: 'Standard US online card rate (cards, Apple Pay, Google Pay, Link). Currency conversion adds 1%.',
      domestic: { percent: 0.029, fixed: 0.30, cap: null },
      international: { percent: 0.044, fixed: 0.30, cap: null },
      rateLabelDomestic: '2.9% + $0.30',
      rateLabelInternational: '4.4% + $0.30',
      intlNote: 'Domestic rate + 1.5% international card surcharge: 2.9% + 1.5% + $0.30',
      source: 'https://stripe.com/pricing'
    },
    {
      id: 'stripe-ach',
      name: 'Stripe',
      product: 'ACH Direct Debit',
      detail: 'US bank debits. 0.8% with a $5.00 cap per payment (2-day settlement is 1.2%).',
      domestic: { percent: 0.008, fixed: 0, cap: 5 },
      international: null,
      rateLabelDomestic: '0.8% (cap $5.00)',
      rateLabelInternational: 'Not available',
      intlNote: 'ACH pulls from US bank accounts only, so it is not an option for international clients.',
      source: 'https://stripe.com/payments/us-bank-payments'
    },
    {
      id: 'wise-card',
      name: 'Wise',
      product: 'Card payment link',
      detail: 'Wise Business request link paid by card. Business cards are charged the international rate.',
      domestic: { percent: 0.029, fixed: 0.30, cap: null },
      international: { percent: 0.042, fixed: 0.30, cap: null },
      rateLabelDomestic: '2.9% + $0.30',
      rateLabelInternational: '4.2% + $0.30',
      intlNote: 'US business: international consumer cards and all business cards cost 4.2% + $0.30.',
      source: 'https://wise.com/help/articles/2ns36RddtM1kAb5vbWxGMx/getting-paid-to-your-wise-business-by-card-apple-pay-or-google-pay'
    },
    {
      id: 'wise-bank',
      name: 'Wise',
      product: 'Bank / Wise transfer',
      detail: 'Domestic USD bank transfers (ACH) and Wise-to-Wise payments are free to receive.',
      domestic: { percent: 0, fixed: 0, cap: null },
      international: { percent: 0, fixed: 6.11, cap: null },
      rateLabelDomestic: 'Free',
      rateLabelInternational: '$6.11 flat',
      intlNote: 'USD wire / SWIFT received into Wise Business costs a flat $6.11. Wise-to-Wise transfers are free.',
      source: 'https://wise.com/us/pricing/business/receive'
    }
  ];

  /* Freelance marketplace platform fees (not part of the 5-row processor comparison).
     Checked December 31, 2026 against each platform's help centre.
     Upwork: variable 0%–15% freelancer service fee per contract (10% is the common case, shown as default).
     Fiverr: 20% seller fee on every completed order (extras and tips included). */
  var PLATFORM_FEES = [
    {
      id: 'upwork',
      name: 'Upwork',
      product: 'Freelancer service fee',
      detail: 'Variable 0%–15% freelancer service fee set per contract; shown before you submit a proposal or accept an offer. 10% shown by default — enter your contract’s own rate to replace it.',
      domestic: { percent: 0.10, fixed: 0, cap: null },
      international: { percent: 0.10, fixed: 0, cap: null },
      rateLabelDomestic: '0%–15% per contract (10% shown)',
      rateLabelInternational: '0%–15% per contract (10% shown)',
      intlNote: 'The service fee is a share of your earnings and does not change with the client’s country.',
      variable: true,
      source: 'https://support.upwork.com/hc/en-us/articles/211062538-Learn-about-the-Freelancer-Service-Fee'
    },
    {
      id: 'fiverr',
      name: 'Fiverr',
      product: 'Seller fee',
      detail: 'Fiverr keeps 20% of every completed order, including Gig Extras and tips — you earn 80%. No volume tiers.',
      domestic: { percent: 0.20, fixed: 0, cap: null },
      international: { percent: 0.20, fixed: 0, cap: null },
      rateLabelDomestic: '20% of every order',
      rateLabelInternational: '20% of every order',
      intlNote: 'The seller fee does not depend on the buyer’s country.',
      variable: false,
      source: 'https://help.fiverr.com/hc/en-us/articles/9234443621137-Your-earnings-page'
    }
  ];

  var GROSS_PERIOD_MULTIPLIER = { annual: 1, quarterly: 4, monthly: 12 };
  var STATE_RATE_MIN = 0;
  var STATE_RATE_MAX = 13;
  var STATE_RATE_DEFAULT = 5;

  function round2(x) {
    if (!isFinite(x)) return 0;
    var eps = x >= 0 ? 1e-9 : -1e-9;
    return Math.round((x + eps) * 100) / 100;
  }

  function num(value, fallback) {
    if (typeof value === 'number') return isFinite(value) ? value : (fallback || 0);
    if (value === null || value === undefined) return fallback || 0;
    var cleaned = String(value).replace(/[^0-9.\-]/g, '');
    if (cleaned === '' || cleaned === '-' || cleaned === '.' || cleaned === '-.') return fallback || 0;
    var n = parseFloat(cleaned);
    return isFinite(n) ? n : (fallback || 0);
  }

  function clamp(value, lo, hi) {
    return Math.min(hi, Math.max(lo, value));
  }

  function bracketTax(filingStatus, taxableIncome) {
    var table = IRS_2027.brackets[filingStatus === 'mfj' ? 'mfj' : 'single'];
    var income = Math.max(0, taxableIncome);
    for (var i = 0; i < table.length; i++) {
      var b = table[i];
      if (income <= b.upTo) {
        return b.base + (income - b.from) * b.rate;
      }
    }
    return 0;
  }

  /**
   * 2027 US freelancer tax reserve estimate.
   * Accepts numbers or raw input strings; unknown values fall back to safe defaults.
   */
  function calculateTax(input) {
    input = input || {};
    var filingStatus = input.filingStatus === 'mfj' ? 'mfj' : 'single';
    var period = Object.prototype.hasOwnProperty.call(GROSS_PERIOD_MULTIPLIER, input.grossPeriod) ? input.grossPeriod : 'annual';
    var periodMultiplier = GROSS_PERIOD_MULTIPLIER[period];

    var grossEntered = Math.max(0, num(input.gross, 0));
    var annualGross = round2(grossEntered * periodMultiplier);
    var expenses = round2(Math.max(0, num(input.expenses, 0)));
    var stateRate = clamp(num(input.stateRate, STATE_RATE_DEFAULT), STATE_RATE_MIN, STATE_RATE_MAX);

    var netProfitRaw = round2(annualGross - expenses);
    var hasLoss = netProfitRaw < 0;
    var netProfit = Math.max(0, netProfitRaw);

    var seEarnings = netProfit * IRS_2027.seEarningsFactor;
    var ssTax = 0;
    var medicareTax = 0;
    var addlMedicareTax = 0;
    var ssWageBaseCapped = false;
    var belowSeThreshold = false;

    if (netProfit > 0 && seEarnings < IRS_2027.seMinimumNetEarnings) {
      belowSeThreshold = true;
    }
    if (seEarnings >= IRS_2027.seMinimumNetEarnings) {
      ssWageBaseCapped = seEarnings > IRS_2027.socialSecurityWageBase;
      ssTax = round2(Math.min(seEarnings, IRS_2027.socialSecurityWageBase) * IRS_2027.socialSecurityRate);
      medicareTax = round2(seEarnings * IRS_2027.medicareRate);
      var threshold = IRS_2027.additionalMedicareThreshold[filingStatus];
      addlMedicareTax = round2(Math.max(0, seEarnings - threshold) * IRS_2027.additionalMedicareRate);
    }

    var seTax = round2(ssTax + medicareTax + addlMedicareTax);
    var halfSeDeduction = round2((ssTax + medicareTax) * 0.5);
    var agi = round2(netProfit - halfSeDeduction);

    var standardDeduction = IRS_2027.standardDeduction[filingStatus];
    var standardDeductionApplied = round2(Math.min(standardDeduction, Math.max(0, agi)));
    var taxableIncome = round2(Math.max(0, agi - standardDeduction));
    var federalIncomeTax = round2(bracketTax(filingStatus, taxableIncome));
    var stateTax = round2(netProfit * stateRate / 100);

    var totalTax = round2(seTax + federalIncomeTax + stateTax);
    var effectiveRate = annualGross > 0 ? totalTax / annualGross : 0;
    var takeHome = round2(netProfit - totalTax);
    var quarterlyPayment = round2(totalTax / 4);

    var custom = null;
    if (input.customSetAside !== null && input.customSetAside !== undefined && String(input.customSetAside).trim() !== '') {
      var parsedCustom = num(input.customSetAside, NaN);
      if (isFinite(parsedCustom)) custom = clamp(parsedCustom, 0, 100);
    }
    var setAsideRate = custom !== null ? custom / 100 : effectiveRate;
    var setAsideAnnual = custom !== null ? round2(annualGross * setAsideRate) : totalTax;
    var monthlySetAside = round2(setAsideAnnual / 12);
    var perPaycheck = round2(setAsideAnnual / 26);

    return {
      taxYear: 2027,
      filingStatus: filingStatus,
      grossPeriod: period,
      periodMultiplier: periodMultiplier,
      grossEntered: grossEntered,
      annualGross: annualGross,
      expenses: expenses,
      netProfitRaw: netProfitRaw,
      netProfit: netProfit,
      hasLoss: hasLoss,
      seEarnings: seEarnings,
      ssTax: ssTax,
      medicareTax: medicareTax,
      addlMedicareTax: addlMedicareTax,
      seTax: seTax,
      halfSeDeduction: halfSeDeduction,
      agi: agi,
      standardDeduction: standardDeduction,
      standardDeductionApplied: standardDeductionApplied,
      taxableIncome: taxableIncome,
      federalIncomeTax: federalIncomeTax,
      stateRate: stateRate,
      stateTax: stateTax,
      totalTax: totalTax,
      effectiveRate: effectiveRate,
      takeHome: takeHome,
      quarterlyPayment: quarterlyPayment,
      customOverride: custom !== null,
      customSetAsideRate: custom,
      setAsideRate: setAsideRate,
      setAsideAnnual: setAsideAnnual,
      monthlySetAside: monthlySetAside,
      perPaycheck: perPaycheck,
      ssWageBaseCapped: ssWageBaseCapped,
      belowSeThreshold: belowSeThreshold
    };
  }

  function feeScheduleById(id) {
    for (var i = 0; i < FEE_SCHEDULES.length; i++) {
      if (FEE_SCHEDULES[i].id === id) return FEE_SCHEDULES[i];
    }
    for (var j = 0; j < PLATFORM_FEES.length; j++) {
      if (PLATFORM_FEES[j].id === id) return PLATFORM_FEES[j];
    }
    return null;
  }

  function feeOn(rate, amount) {
    var fee = rate.percent * amount + rate.fixed;
    if (rate.cap !== null && rate.cap !== undefined && fee > rate.cap) fee = rate.cap;
    return round2(fee);
  }

  /**
   * One processor's result for an invoice.
   *  mode 'absorb'  — invoice = amount; fee is deducted; net = what lands in your account.
   *  mode 'grossup' — amount is what you want to NET; invoice = what to charge the client (rounded up to the cent).
   */
  function calculateFee(scheduleId, input) {
    input = input || {};
    var schedule = feeScheduleById(scheduleId);
    if (!schedule) return null;
    var paymentType = input.paymentType === 'international' ? 'international' : 'domestic';
    var mode = input.mode === 'grossup' ? 'grossup' : 'absorb';
    var amount = round2(Math.max(0, num(input.amount, 0)));
    var rate = schedule[paymentType];

    var base = {
      id: schedule.id,
      name: schedule.name,
      product: schedule.product,
      detail: schedule.detail,
      paymentType: paymentType,
      mode: mode,
      source: schedule.source,
      intlNote: schedule.intlNote,
      target: amount
    };

    if (!rate) {
      base.available = false;
      base.rateLabel = schedule.rateLabelInternational;
      base.invoice = null;
      base.fee = null;
      base.net = null;
      base.effectiveRate = null;
      return base;
    }

    base.available = true;
    base.rateLabel = paymentType === 'international' ? schedule.rateLabelInternational : schedule.rateLabelDomestic;

    if (mode === 'absorb') {
      var fee = feeOn(rate, amount);
      base.invoice = amount;
      base.fee = fee;
      base.net = round2(amount - fee);
      base.effectiveRate = amount > 0 ? fee / amount : 0;
      return base;
    }

    var invoiceRaw;
    if (rate.cap !== null && rate.cap !== undefined) {
      var uncapped = amount / (1 - rate.percent);
      if (rate.percent * uncapped <= rate.cap) invoiceRaw = uncapped;
      else invoiceRaw = amount + rate.cap;
    } else {
      invoiceRaw = (amount + rate.fixed) / (1 - rate.percent);
    }
    var invoice = Math.ceil(invoiceRaw * 100 - 1e-6) / 100;
    base.invoice = invoice;
    base.fee = round2(invoice - amount);
    base.net = amount;
    base.effectiveRate = invoice > 0 ? base.fee / invoice : 0;
    return base;
  }

  /** All processors ranked for one invoice. */
  function compareFees(input) {
    input = input || {};
    var mode = input.mode === 'grossup' ? 'grossup' : 'absorb';
    var paymentType = input.paymentType === 'international' ? 'international' : 'domestic';
    var amount = round2(Math.max(0, num(input.amount, 0)));
    var rows = FEE_SCHEDULES.map(function (s) {
      return calculateFee(s.id, { amount: amount, paymentType: paymentType, mode: mode });
    });
    var available = rows.filter(function (r) { return r.available; });
    var best = null;
    var worst = null;
    available.forEach(function (r) {
      if (!best) { best = r; return; }
      if (mode === 'absorb' ? r.net > best.net : r.invoice < best.invoice) best = r;
    });
    available.forEach(function (r) {
      if (!worst) { worst = r; return; }
      if (mode === 'absorb' ? r.net < worst.net : r.invoice > worst.invoice) worst = r;
    });
    rows.forEach(function (r) { r.isBest = best ? r.id === best.id : false; });
    var swing = null;
    if (best && worst && best.id !== worst.id) {
      swing = mode === 'absorb' ? round2(best.net - worst.net) : round2(worst.invoice - best.invoice);
    }
    return {
      mode: mode,
      paymentType: paymentType,
      amount: amount,
      rows: rows,
      best: best,
      worst: worst,
      swing: swing
    };
  }

  /* ---------- .ics calendar (RFC 5545) ---------- */

  function moneyPlain(n) {
    var v = Math.round((Number(n) || 0) * 100) / 100;
    var parts = v.toFixed(2).split('.');
    parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    return parts.join('.');
  }

  function icsEscape(text) {
    return String(text)
      .replace(/\\/g, '\\\\')
      .replace(/;/g, '\\;')
      .replace(/,/g, '\\,')
      .replace(/\r?\n/g, '\\n');
  }

  function utf8Len(ch) {
    var c = ch.codePointAt(0);
    return c < 0x80 ? 1 : c < 0x800 ? 2 : c < 0x10000 ? 3 : 4;
  }

  /* Fold content lines at 75 octets, continuation lines start with a space. */
  function foldLine(line) {
    var out = [];
    var cur = '';
    var curLen = 0;
    var chars = Array.from(line);
    for (var i = 0; i < chars.length; i++) {
      var ch = chars[i];
      var l = utf8Len(ch);
      if (curLen + l > 75) {
        out.push(cur);
        cur = ' ' + ch;
        curLen = 1 + l;
      } else {
        cur += ch;
        curLen += l;
      }
    }
    out.push(cur);
    return out.join('\r\n');
  }

  function icsDate(iso) {
    return iso.replace(/-/g, '');
  }

  function addOneDay(iso) {
    var p = iso.split('-');
    var d = new Date(Date.UTC(Number(p[0]), Number(p[1]) - 1, Number(p[2])));
    d.setUTCDate(d.getUTCDate() + 1);
    var y = d.getUTCFullYear();
    var m = d.getUTCMonth() + 1;
    var day = d.getUTCDate();
    return y + (m < 10 ? '0' + m : '' + m) + (day < 10 ? '0' + day : '' + day);
  }

  function utcStamp(date) {
    var d = date || new Date();
    function p2(n) { return n < 10 ? '0' + n : '' + n; }
    return d.getUTCFullYear() + p2(d.getUTCMonth() + 1) + p2(d.getUTCDate()) +
      'T' + p2(d.getUTCHours()) + p2(d.getUTCMinutes()) + p2(d.getUTCSeconds()) + 'Z';
  }

  /**
   * 2027 quarterly estimated tax deadlines as an .ics calendar file (string, CRLF line endings).
   * Each event gets a 7-day-before display alarm and carries that quarter's amount.
   */
  function buildICS(options) {
    options = options || {};
    var totalTax = round2(Math.max(0, num(options.totalTax, 0)));
    var quarter = round2(totalTax / 4);
    var stamp = options.dtstamp || utcStamp(new Date());
    var lines = [
      'BEGIN:VCALENDAR',
      'VERSION:2.0',
      'PRODID:-//Newwave Pick//Freelancer Tax Tool 2027//EN',
      'CALSCALE:GREGORIAN',
      'METHOD:PUBLISH',
      'X-WR-CALNAME:2027 US Estimated Taxes (Freelancer)'
    ];

    IRS_2027.estimatedTaxDeadlines.forEach(function (d, index) {
      var amount = index === 3 ? round2(totalTax - quarter * 3) : quarter;
      var summary = d.id + ' 2027 estimated tax due (Form 1040-ES)';
      var description = amount > 0
        ? 'Covers ' + d.period + '. Estimated payment: $' + moneyPlain(amount) + ' of $' + moneyPlain(totalTax) + ' for 2027. From the Newwave Pick Freelancer Tax Calculator. Educational reminder, not tax advice.'
        : 'Covers ' + d.period + '. Pay your 2027 estimated tax online at IRS Direct Pay or EFTPS. Educational reminder, not tax advice.';
      lines.push('BEGIN:VEVENT');
      lines.push('UID:2027-' + d.id.toLowerCase() + '-estimated-tax@newwavepick.github.io');
      lines.push('DTSTAMP:' + stamp);
      lines.push('DTSTART;VALUE=DATE:' + icsDate(d.iso));
      lines.push('DTEND;VALUE=DATE:' + addOneDay(d.iso));
      lines.push('SUMMARY:' + icsEscape(summary));
      lines.push('DESCRIPTION:' + icsEscape(description));
      lines.push('URL:https://www.irs.gov/payments');
      lines.push('TRANSP:TRANSPARENT');
      lines.push('BEGIN:VALARM');
      lines.push('ACTION:DISPLAY');
      lines.push('DESCRIPTION:' + icsEscape(summary));
      lines.push('TRIGGER:-P7D');
      lines.push('END:VALARM');
      lines.push('END:VEVENT');
    });

    lines.push('END:VCALENDAR');
    return lines.map(foldLine).join('\r\n') + '\r\n';
  }

  /* ---------- 1099 vs W-2 (2027) ----------
     W-2 side: employee FICA (6.2% Social Security up to the $192,300 wage base + 1.45% Medicare + 0.9% additional Medicare),
     the 2027 standard deduction and brackets, and the same flat state rate as the main calculator.
     Employer-side FICA (7.65%) is reported as the employer's extra cost, not taken out of the employee. */
  function calcW2(input) {
    input = input || {};
    var filingStatus = input.filingStatus === 'mfj' ? 'mfj' : 'single';
    var salary = round2(Math.max(0, num(input.salary, 0)));
    var stateRate = clamp(num(input.stateRate, STATE_RATE_DEFAULT), STATE_RATE_MIN, STATE_RATE_MAX);
    var ssBase = Math.min(salary, IRS_2027.socialSecurityWageBase);
    var ssTax = round2(ssBase * 0.062);
    var medicareTax = round2(salary * 0.0145);
    var threshold = IRS_2027.additionalMedicareThreshold[filingStatus];
    var addlMedicareTax = round2(Math.max(0, salary - threshold) * IRS_2027.additionalMedicareRate);
    var fica = round2(ssTax + medicareTax + addlMedicareTax);
    var taxableIncome = round2(Math.max(0, salary - IRS_2027.standardDeduction[filingStatus]));
    var federalIncomeTax = round2(bracketTax(filingStatus, taxableIncome));
    var stateTax = round2(salary * stateRate / 100);
    var totalTax = round2(fica + federalIncomeTax + stateTax);
    var takeHome = round2(salary - totalTax);
    var employerFica = round2(ssBase * 0.062 + salary * 0.0145);
    return {
      salary: salary,
      filingStatus: filingStatus,
      stateRate: stateRate,
      ssTax: ssTax,
      medicareTax: medicareTax,
      addlMedicareTax: addlMedicareTax,
      fica: fica,
      taxableIncome: taxableIncome,
      federalIncomeTax: federalIncomeTax,
      stateTax: stateTax,
      totalTax: totalTax,
      effectiveRate: salary > 0 ? totalTax / salary : 0,
      takeHome: takeHome,
      employerFica: employerFica,
      employerCost: round2(salary + employerFica),
      ssWageBaseCapped: salary > IRS_2027.socialSecurityWageBase
    };
  }

  /* Smallest x in [lo, hi] for which a non-decreasing fn(x) reaches target (to the cent, rounded up). */
  function solveMonotonic(fn, target, lo, hi) {
    lo = lo || 0;
    hi = hi || 1e7;
    if (target <= 0) return 0;
    if (fn(hi) < target) return hi;
    for (var i = 0; i < 100; i++) {
      var mid = (lo + hi) / 2;
      if (fn(mid) >= target) hi = mid;
      else lo = mid;
    }
    return Math.ceil(hi * 100 - 1e-7) / 100;
  }

  /**
   * Side-by-side: a 1099 contract vs a W-2 salary, plus the two equivalences:
   *  - w2SalaryToMatch1099: the W-2 salary that leaves the same take-home as this 1099 contract
   *  - contractGrossToMatchW2: the 1099 gross that leaves the same take-home as this W-2 salary
   */
  function compare1099W2(input) {
    input = input || {};
    var filingStatus = input.filingStatus === 'mfj' ? 'mfj' : 'single';
    var r1099 = calculateTax({
      filingStatus: filingStatus, grossPeriod: 'annual', gross: input.contractGross,
      expenses: input.expenses, stateRate: input.stateRate, customSetAside: null
    });
    var w2 = calcW2({ salary: input.salary, filingStatus: filingStatus, stateRate: input.stateRate });
    var stateRateVal = r1099.stateRate;
    var maxX = Math.max(1e7, r1099.annualGross * 4, w2.salary * 4);
    var w2SalaryToMatch = solveMonotonic(function (s) {
      return calcW2({ salary: s, filingStatus: filingStatus, stateRate: stateRateVal }).takeHome;
    }, r1099.takeHome, 0, maxX);
    var contractToMatch = solveMonotonic(function (g) {
      return calculateTax({
        filingStatus: filingStatus, grossPeriod: 'annual', gross: g,
        expenses: input.expenses, stateRate: stateRateVal, customSetAside: null
      }).takeHome;
    }, w2.takeHome, 0, maxX);
    return {
      filingStatus: filingStatus,
      stateRate: stateRateVal,
      contract1099: r1099,
      w2: w2,
      takeHomeDiff: round2(r1099.takeHome - w2.takeHome),
      w2SalaryToMatch1099: w2SalaryToMatch,
      contractGrossToMatchW2: contractToMatch,
      markupPct: w2.salary > 0 ? (contractToMatch / w2.salary - 1) : null,
      w2DiscountPct: r1099.annualGross > 0 ? (1 - w2SalaryToMatch / r1099.annualGross) : null
    };
  }

  /* ---------- S-corp salary vs sole proprietor (2027) ----------
     S-corp: owner takes a W-2 salary S out of profit P. The S-corp pays the employer half of FICA on S (deductible),
     the owner-employee pays the employee half (withheld), and the remaining profit after employer payroll tax is a
     distribution with no payroll tax. Federal income tax uses the 2027 single/MFJ brackets and standard deduction;
     state tax is the same flat rate on wages + distributions. QBI, credits and the extra 1120-S/payroll admin are
     handled only through the admin-cost input. */
  function employerPayrollTaxOn(salary) {
    var s = Math.max(0, salary);
    return round2(Math.min(s, IRS_2027.socialSecurityWageBase) * 0.062 + s * 0.0145);
  }

  function calcSCorp(input) {
    input = input || {};
    var filingStatus = input.filingStatus === 'mfj' ? 'mfj' : 'single';
    var profit = round2(Math.max(0, num(input.profit, 0)));
    var adminCosts = round2(Math.max(0, num(input.adminCosts, 0)));
    var stateRate = clamp(num(input.stateRate, STATE_RATE_DEFAULT), STATE_RATE_MIN, STATE_RATE_MAX);
    var requestedSalary = Math.max(0, num(input.salary, 0));

    /* Salary + the employer payroll tax on it has to fit inside the profit. */
    var affordable = profit;
    if (requestedSalary + employerPayrollTaxOn(requestedSalary) > profit) {
      var lo = 0, hi = profit;
      for (var i = 0; i < 100; i++) {
        var mid = (lo + hi) / 2;
        if (mid + employerPayrollTaxOn(mid) <= profit) lo = mid; else hi = mid;
      }
      affordable = Math.floor(lo * 100 + 1e-7) / 100;
    }
    var salary = round2(Math.min(requestedSalary, affordable));
    var clamped = salary < requestedSalary;

    var ssBase = Math.min(salary, IRS_2027.socialSecurityWageBase);
    var employerSs = round2(ssBase * 0.062);
    var employerMedicare = round2(salary * 0.0145);
    var employerTax = round2(employerSs + employerMedicare);
    var employeeSs = round2(ssBase * 0.062);
    var employeeMedicare = round2(salary * 0.0145);
    var threshold = IRS_2027.additionalMedicareThreshold[filingStatus];
    var employeeAddl = round2(Math.max(0, salary - threshold) * IRS_2027.additionalMedicareRate);
    var employeeTax = round2(employeeSs + employeeMedicare + employeeAddl);
    var payrollTax = round2(employerTax + employeeTax);

    var distribution = round2(Math.max(0, profit - salary - employerTax));
    var ordinaryIncome = round2(salary + distribution);
    var standardDeduction = IRS_2027.standardDeduction[filingStatus];
    var taxableIncome = round2(Math.max(0, ordinaryIncome - standardDeduction));
    var federalIncomeTax = round2(bracketTax(filingStatus, taxableIncome));
    var stateTax = round2(ordinaryIncome * stateRate / 100);
    var scorpTotalTax = round2(payrollTax + federalIncomeTax + stateTax);
    var scorpTakeHome = round2(profit - scorpTotalTax - adminCosts);

    var sole = calculateTax({
      filingStatus: filingStatus, grossPeriod: 'annual', gross: profit, expenses: 0,
      stateRate: stateRate, customSetAside: null
    });
    var taxSavings = round2(sole.totalTax - scorpTotalTax);
    var netSavings = round2(taxSavings - adminCosts);
    var salaryRatio = profit > 0 ? salary / profit : 0;
    var risk = 'ok';
    if (profit <= 0) risk = 'no-profit';
    else if (salary <= 0) risk = 'no-salary';
    else if (distribution <= 0) risk = 'all-wages';
    else if (salaryRatio < 0.35) risk = 'low-salary';
    else if (salaryRatio < 0.5) risk = 'check-comp';

    return {
      filingStatus: filingStatus,
      profit: profit,
      requestedSalary: requestedSalary,
      salary: salary,
      salaryClamped: clamped,
      employerTax: employerTax,
      employeeTax: employeeTax,
      payrollTax: payrollTax,
      distribution: distribution,
      ordinaryIncome: ordinaryIncome,
      standardDeduction: standardDeduction,
      taxableIncome: taxableIncome,
      federalIncomeTax: federalIncomeTax,
      stateRate: stateRate,
      stateTax: stateTax,
      scorpTotalTax: scorpTotalTax,
      scorpTakeHome: scorpTakeHome,
      adminCosts: adminCosts,
      soleSeTax: sole.seTax,
      soleFederalIncomeTax: sole.federalIncomeTax,
      soleStateTax: sole.stateTax,
      soleTotalTax: sole.totalTax,
      soleTakeHome: sole.takeHome,
      taxSavings: taxSavings,
      netSavings: netSavings,
      salaryRatio: salaryRatio,
      risk: risk
    };
  }

  /* ---------- invoice late fee + gross-up ---------- */
  function lateFee(input) {
    input = input || {};
    var principal = round2(Math.max(0, num(input.principal, 0)));
    var ratePct = clamp(num(input.ratePctPerMonth, 1.5), 0, 100);
    var daysLate = Math.max(0, num(input.daysLate, 0));
    var graceDays = Math.max(0, num(input.graceDays, 0));
    var billableDays = Math.max(0, daysLate - graceDays);
    var months = billableDays / 30;
    var compound = !!input.compound;
    var raw = compound ? principal * (Math.pow(1 + ratePct / 100, months) - 1) : principal * (ratePct / 100) * months;
    var fee = round2(raw);
    return {
      principal: principal,
      ratePctPerMonth: ratePct,
      daysLate: daysLate,
      graceDays: graceDays,
      billableDays: billableDays,
      months: months,
      compound: compound,
      fee: fee,
      total: round2(principal + fee),
      dailyAccrual: round2(principal * ratePct / 100 / 30),
      annualSimplePct: round2(ratePct * 12)
    };
  }

  /**
   * Full invoice reverse-calculation:
   *  - gross the net amount you want up to the base invoice (so the processor fee is covered)
   *  - add the late fee on that base invoice
   *  - report the total invoice and what actually lands after the fee on the whole total
   */
  function lateFeeGrossUp(input) {
    input = input || {};
    var schedule = feeScheduleById(input.scheduleId) || feeScheduleById('stripe-card');
    var paymentType = input.paymentType === 'international' ? 'international' : 'domestic';
    var rate = schedule[paymentType];
    var custom = null;
    if (rate && input.customPercent !== undefined && input.customPercent !== null && String(input.customPercent).trim() !== '') {
      var cp = num(input.customPercent, NaN);
      if (isFinite(cp)) custom = clamp(cp, 0, 100);
    }
    if (rate && custom !== null) rate = { percent: custom / 100, fixed: 0, cap: null };
    var netTarget = round2(Math.max(0, num(input.netTarget, 0)));
    var base = {
      id: schedule.id, name: schedule.name, product: schedule.product,
      paymentType: paymentType, rateLabel: custom !== null ? (moneyPlain(custom) + '% (custom)') : (paymentType === 'international' ? schedule.rateLabelInternational : schedule.rateLabelDomestic),
      customPercent: custom, netTarget: netTarget, source: schedule.source
    };
    if (!rate) {
      base.available = false;
      return base;
    }
    base.available = true;
    var invoiceRaw;
    if (rate.cap !== null && rate.cap !== undefined) {
      var uncapped = netTarget / (1 - rate.percent);
      invoiceRaw = (rate.percent * uncapped <= rate.cap) ? uncapped : netTarget + rate.cap;
    } else {
      invoiceRaw = (netTarget + rate.fixed) / (1 - rate.percent);
    }
    var baseInvoice = Math.ceil(invoiceRaw * 100 - 1e-6) / 100;
    var late = lateFee({
      principal: baseInvoice, ratePctPerMonth: input.ratePctPerMonth,
      daysLate: input.daysLate, graceDays: input.graceDays, compound: input.compound
    });
    var totalInvoice = round2(baseInvoice + late.fee);
    var feeOnTotal = feeOn(rate, totalInvoice);
    var received = round2(totalInvoice - feeOnTotal);
    base.baseInvoice = baseInvoice;
    base.lateFee = late.fee;
    base.late = late;
    base.totalInvoice = totalInvoice;
    base.feeOnTotal = feeOnTotal;
    base.received = received;
    base.lateFeeKept = round2(received - netTarget);
    return base;
  }

  /* ---------- quarterly estimated tax safe harbor (2027) ----------
     Required annual payment = smaller of 90% of this year's tax and 100% of last year's tax
     (110% when prior-year AGI is over $150,000 — $75,000 if married filing separately). */
  function safeHarbor(input) {
    input = input || {};
    var filingStatus = input.filingStatus === 'mfs' ? 'mfs' : (input.filingStatus === 'mfj' ? 'mfj' : 'single');
    var priorYearTax = round2(Math.max(0, num(input.priorYearTax, 0)));
    var priorYearAgi = Math.max(0, num(input.priorYearAgi, 0));
    var currentYearTax = round2(Math.max(0, num(input.currentYearTax, 0)));
    var threshold = filingStatus === 'mfs' ? 75000 : 150000;
    var highIncome = priorYearAgi > threshold;
    var priorPct = highIncome ? 1.10 : 1.00;
    var priorRequired = round2(priorYearTax * priorPct);
    var currentRequired = round2(currentYearTax * 0.90);
    var requiredAnnual, binding;
    if (priorYearTax <= 0) {
      requiredAnnual = 0;
      binding = 'prior-zero';
    } else if (priorRequired <= currentRequired) {
      requiredAnnual = priorRequired;
      binding = 'prior-year';
    } else {
      requiredAnnual = currentRequired;
      binding = 'current-year';
    }
    var perQuarter = round2(requiredAnnual / 4);
    var lastQuarter = round2(requiredAnnual - perQuarter * 3);
    var schedule = IRS_2027.estimatedTaxDeadlines.map(function (d, index) {
      return {
        id: d.id, iso: d.iso, pretty: d.pretty, period: d.period,
        amount: index === 3 ? lastQuarter : perQuarter
      };
    });
    return {
      filingStatus: filingStatus,
      priorYearTax: priorYearTax,
      priorYearAgi: priorYearAgi,
      currentYearTax: currentYearTax,
      highIncome: highIncome,
      highIncomeThreshold: threshold,
      priorPct: priorPct,
      priorRequired: priorRequired,
      currentRequired: currentRequired,
      requiredAnnual: requiredAnnual,
      binding: binding,
      perQuarter: perQuarter,
      lastQuarter: lastQuarter,
      schedule: schedule,
      currentYearGap: round2(Math.max(0, currentYearTax - requiredAnnual)),
      underDeMinimis: currentYearTax < 1000,
      priorZero: priorYearTax <= 0,
      safeHarborShareOfCurrent: currentYearTax > 0 ? requiredAnnual / currentYearTax : 0
    };
  }

  /** Federal income tax + self-employment tax (no state) for a given 2027 net profit. */
  function federalTaxFromProfit(profit, filingStatus) {
    var r = calculateTax({
      filingStatus: filingStatus === 'mfj' ? 'mfj' : 'single', grossPeriod: 'annual',
      gross: profit, expenses: 0, stateRate: 0, customSetAside: null
    });
    return {
      netProfit: r.netProfit, seTax: r.seTax, federalIncomeTax: r.federalIncomeTax,
      totalFederal: r.totalTax, effectiveRate: r.effectiveRate
    };
  }

  /* ---------- state income tax from published brackets ---------- */
  function stateTaxFromBrackets(income, brackets) {
    var x = Math.max(0, Number(income) || 0);
    if (!brackets || !brackets.length) return 0;
    var tax = 0;
    for (var i = 0; i < brackets.length; i++) {
      var lower = brackets[i].over || 0;
      var upper = (i + 1 < brackets.length) ? brackets[i + 1].over : Infinity;
      if (x > lower) tax += (Math.min(x, upper) - lower) * (brackets[i].ratePct / 100);
    }
    return round2(tax);
  }

  /**
   * Approximate state income tax for a state record from data/states-2027.json.
   * State taxable income ≈ net profit − half SE tax deduction (federal AGI) − state standard deduction − state personal exemption.
   * Credits, phase-outs and local taxes are not modeled (see states-2027.json meta.modelNote).
   */
  function stateTaxEstimate(state, netProfit, halfSeDeduction, filingStatus) {
    var fkey = filingStatus === 'mfj' ? 'mfj' : 'single';
    var sKey = fkey === 'mfj' ? 'couple' : 'single';
    var out = { agi: 0, std: 0, exemption: 0, taxable: 0, tax: 0, brackets: [] };
    if (!state || state.type === 'none' || state.type === 'capital_gains_only') return out;
    var agi = Math.max(0, round2(Math.max(0, num(netProfit, 0)) - Math.max(0, num(halfSeDeduction, 0))));
    var std = state.standardDeduction && typeof state.standardDeduction[sKey] === 'number' ? state.standardDeduction[sKey] : 0;
    var pe = state.personalExemption && typeof state.personalExemption[sKey] === 'number' ? state.personalExemption[sKey] : 0;
    var taxable = Math.max(0, round2(agi - std - pe));
    var brackets = fkey === 'mfj' ? state.mfj : state.single;
    out.agi = agi; out.std = std; out.exemption = pe; out.taxable = taxable; out.brackets = brackets;
    out.tax = stateTaxFromBrackets(taxable, brackets);
    return out;
  }

  return {
    TAX_YEAR: TAX_YEAR,
    IRS_2027: IRS_2027,
    FEE_SCHEDULES: FEE_SCHEDULES,
    PLATFORM_FEES: PLATFORM_FEES,
    STATE_RATE_MIN: STATE_RATE_MIN,
    STATE_RATE_MAX: STATE_RATE_MAX,
    STATE_RATE_DEFAULT: STATE_RATE_DEFAULT,
    round2: round2,
    bracketTax: bracketTax,
    calculateTax: calculateTax,
    calculateFee: calculateFee,
    compareFees: compareFees,
    buildICS: buildICS,
    moneyPlain: moneyPlain,
    calcW2: calcW2,
    compare1099W2: compare1099W2,
    calcSCorp: calcSCorp,
    lateFee: lateFee,
    lateFeeGrossUp: lateFeeGrossUp,
    safeHarbor: safeHarbor,
    federalTaxFromProfit: federalTaxFromProfit,
    stateTaxFromBrackets: stateTaxFromBrackets,
    stateTaxEstimate: stateTaxEstimate
  };
});
