/* Newwave Pick — Freelance Tax Tool (2027) — DOM wiring for the four standalone calculators.
   All math lives in assets/calc.js; this file reads inputs, renders results and handles the .ics download. */
(function () {
  'use strict';

  var C = window.FreelanceCalc;
  if (!C) return;
  var $ = function (id) { return document.getElementById(id); };
  var moneyFmt = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', minimumFractionDigits: 2, maximumFractionDigits: 2 });
  var moneyFmt0 = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', minimumFractionDigits: 0, maximumFractionDigits: 0 });
  var numFmt = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 });

  function fmtMoney(n, cents) { return cents === false ? moneyFmt0.format(Number(n) || 0) : moneyFmt.format(Number(n) || 0); }
  function fmtPct(rate, digits) { return ((Number(rate) || 0) * 100).toFixed(digits === undefined ? 1 : digits) + '%'; }
  function trimNum(n) { return numFmt.format(Math.round((Number(n) || 0) * 100) / 100); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function setText(id, text) { var el = $(id); if (el) el.textContent = text; }
  function setHTML(id, html) { var el = $(id); if (el) el.innerHTML = html; }
  function val(id) { var el = $(id); return el ? el.value : ''; }

  function bindSeg(containerId, onChange) {
    var el = $(containerId);
    if (!el) return;
    el.addEventListener('click', function (ev) {
      var btn = ev.target.closest('button[data-value]');
      if (!btn || !el.contains(btn)) return;
      Array.prototype.forEach.call(el.querySelectorAll('button[data-value]'), function (b) {
        var active = b === btn;
        b.classList.toggle('is-active', active);
        b.setAttribute('aria-pressed', active ? 'true' : 'false');
      });
      onChange(btn.getAttribute('data-value'));
    });
  }

  function bindInputs(ids, render) {
    ids.forEach(function (id) {
      var el = $(id);
      if (!el) return;
      el.addEventListener('input', render);
      el.addEventListener('change', render);
      if (el.tagName === 'INPUT' && el.type !== 'checkbox') {
        el.addEventListener('blur', function () {
          var raw = el.value.trim();
          if (raw === '') { render(); return; }
          var n = parseFloat(raw.replace(/[^0-9.\-]/g, ''));
          if (!isFinite(n)) return;
          el.value = (id === 'stateRate' || id === 'lateRate' || id === 'customPercent') ? trimNum(n) : numFmt.format(n);
          render();
        });
      }
    });
  }

  function segValue(containerId, fallback) {
    var el = $(containerId);
    if (!el) return fallback;
    var active = el.querySelector('button[data-value].is-active');
    return active ? active.getAttribute('data-value') : fallback;
  }

  var debug = {};
  window.__freelanceTaxTool = window.__freelanceTaxTool || {};
  Object.keys(window.__freelanceTaxTool).forEach(function (k) { debug[k] = window.__freelanceTaxTool[k]; });
  window.__freelanceTaxTool.tools = debug;
  function expose(name, value) { window.__freelanceTaxTool[name] = value; }

  /* ======================= 1099 vs W-2 ======================= */
  function initCompare() {
    var state = { filingStatus: 'single' };
    bindSeg('filingSeg', function (v) { state.filingStatus = v; render(); });

    function render() {
      var r = C.compare1099W2({
        filingStatus: state.filingStatus,
        contractGross: val('contractGross'),
        expenses: val('expenses'),
        salary: val('salary'),
        stateRate: val('stateRate')
      });
      expose('compare', r);
      var r9 = r.contract1099, w2 = r.w2;
      var diff = r.takeHomeDiff;
      var who = diff === 0 ? 'Both pay the same' : (diff > 0 ? '1099 pays more' : 'W-2 pays more');

      setText('cmpBig', fmtMoney(Math.abs(diff)));
      setText('cmpPill', diff === 0 ? 'Same take-home' : (diff > 0 ? '1099 contract leaves ' + fmtMoney(diff) + ' more' : 'W-2 salary leaves ' + fmtMoney(-diff) + ' more'));
      setText('cmpKicker', 'Same-Gross Take-Home · ' + (state.filingStatus === 'mfj' ? 'Married filing jointly' : 'Single') + ' · ' + trimNum(r.stateRate) + '% state');
      setText('cmpNote', diff === 0
        ? 'Both sides land on the same take-home once federal, FICA/self-employment tax and state tax are counted.'
        : (diff > 0
          ? 'On these numbers the 1099 contract keeps ' + fmtMoney(diff) + ' more than the W-2 salary — before health insurance, retirement match and paid leave, which the employer normally pays on top of a W-2.'
          : 'On these numbers the W-2 salary keeps ' + fmtMoney(-diff) + ' more. As a W-2 employee your employer also pays half of FICA, health insurance and other benefits on top of the salary.'));

      setText('stat1099Take', fmtMoney(r9.takeHome));
      setText('statW2Take', fmtMoney(w2.takeHome));
      setText('statDiff', (diff >= 0 ? '+' : '\u2212') + fmtMoney(Math.abs(diff)));

      var rows = [
        ['gross1099', '1099 contract income', fmtMoney(r9.annualGross)],
        ['expenses1099', 'Deductible business expenses', '\u2212' + fmtMoney(r9.expenses)],
        ['net1099', 'Net profit (Schedule C)', fmtMoney(r9.netProfit)],
        ['se1099', 'Self-employment tax (15.3% × 92.35%)', fmtMoney(r9.seTax)],
        ['halfSE1099', 'Half SE-tax deduction', '\u2212' + fmtMoney(r9.halfSeDeduction)],
        ['taxable1099', 'Federal taxable income', fmtMoney(r9.taxableIncome)],
        ['fed1099', 'Federal income tax', fmtMoney(r9.federalIncomeTax)],
        ['state1099', 'State income tax (' + trimNum(r9.stateRate) + '%)', fmtMoney(r9.stateTax)],
        ['total1099', 'Total tax', fmtMoney(r9.totalTax)],
        ['take1099', 'Take-home', fmtMoney(r9.takeHome)],
        ['salaryW2', 'W-2 salary', fmtMoney(w2.salary)],
        ['ficaW2', 'Employee FICA (SS + Medicare)', fmtMoney(w2.fica)],
        ['taxableW2', 'Federal taxable income', fmtMoney(w2.taxableIncome)],
        ['fedW2', 'Federal income tax', fmtMoney(w2.federalIncomeTax)],
        ['stateW2', 'State income tax (' + trimNum(w2.stateRate) + '%)', fmtMoney(w2.stateTax)],
        ['totalW2', 'Total tax withheld / owed', fmtMoney(w2.totalTax)],
        ['takeW2', 'Take-home', fmtMoney(w2.takeHome)],
        ['employerW2', 'Employer pays on top (FICA 7.65% + benefits)', fmtMoney(w2.employerFica) + ' FICA']
      ];
      setHTML('cmpTable', rows.map(function (row) {
        return '<tr data-row="' + row[0] + '"><th scope="row">' + esc(row[1]) + '</th><td data-k="' + row[0] + '">' + esc(row[2]) + '</td></tr>';
      }).join(''));

      setText('eqW2', fmtMoney(r.w2SalaryToMatch1099, false));
      setText('eqGross', fmtMoney(r.contractGrossToMatchW2, false));
      setText('eqMarkup', r.markupPct === null ? '—' : (r.markupPct >= 0 ? '+' : '\u2212') + fmtPct(Math.abs(r.markupPct), 1) + ' on the W-2 salary');
      setText('eqW2Note', r9.annualGross > 0
        ? 'A 1099 contract that nets ' + fmtMoney(r9.takeHome, false) + ' a year feels like a W-2 salary of about ' + fmtMoney(r.w2SalaryToMatch1099, false) + ' — because a W-2 employee splits FICA with the employer and gets benefits.'
        : 'Enter a 1099 contract amount to see its W-2 salary equivalent.');
      setText('eqGrossNote', w2.salary > 0
        ? 'To keep the same take-home as a ' + fmtMoney(w2.salary, false) + ' W-2 salary, this 1099 contract needs to bill about ' + fmtMoney(r.contractGrossToMatchW2, false) + '.'
        : 'Enter a W-2 salary to see the 1099 rate that matches it.');
    }

    bindInputs(['contractGross', 'expenses', 'salary', 'stateRate'], render);
    render();
  }

  /* ======================= S-corp salary ======================= */
  function initSCorp() {
    var state = { filingStatus: 'single' };
    bindSeg('filingSeg', function (v) { state.filingStatus = v; render(); });

    function render() {
      var r = C.calcSCorp({
        filingStatus: state.filingStatus,
        profit: val('profit'),
        salary: val('salary'),
        stateRate: val('stateRate'),
        adminCosts: val('adminCosts')
      });
      expose('scorp', r);

      var positive = r.netSavings > 0;
      setText('scorpBig', (positive ? '+' : (r.netSavings < 0 ? '\u2212' : '')) + fmtMoney(Math.abs(r.netSavings)));
      setText('scorpPill', positive ? 'Estimated net savings after ' + fmtMoney(r.adminCosts, false) + ' of admin costs' : 'No savings after admin costs on these numbers');
      setText('scorpNote', positive
        ? 'An S-corp with a ' + fmtMoney(r.salary, false) + ' salary lowers payroll tax by ' + fmtMoney(r.taxSavings, false) + ' a year compared with a sole proprietor on ' + fmtMoney(r.profit, false) + ' of profit. After ' + fmtMoney(r.adminCosts, false) + ' of extra tax-prep and payroll costs you keep about ' + fmtMoney(r.netSavings, false) + '.'
        : 'On these numbers the S-corp does not beat a sole proprietor once ' + fmtMoney(r.adminCosts, false) + ' of admin costs is counted. Try a lower reasonable salary or a higher profit.');

      setText('statSoleTax', fmtMoney(r.soleTotalTax));
      setText('statScorpTax', fmtMoney(r.scorpTotalTax));
      setText('statNetSavings', fmtMoney(r.netSavings));

      var rows = [
        ['seSole', 'Self-employment tax (15.3% × 92.35% of profit)', fmtMoney(r.soleSeTax)],
        ['fedSole', 'Federal income tax', fmtMoney(r.soleFederalIncomeTax)],
        ['stateSole', 'State income tax', fmtMoney(r.soleStateTax)],
        ['totalSole', 'Sole proprietor total tax', fmtMoney(r.soleTotalTax)],
        ['takeSole', 'Sole proprietor take-home', fmtMoney(r.soleTakeHome)],
        ['salaryScorp', 'S-corp W-2 salary', fmtMoney(r.salary)],
        ['employerTax', 'Employer payroll tax (SS 6.2% + Medicare 1.45%)', fmtMoney(r.employerTax)],
        ['employeeTax', 'Employee payroll tax withheld', fmtMoney(r.employeeTax)],
        ['payrollScorp', 'Total payroll tax', fmtMoney(r.payrollTax)],
        ['distribution', 'Distribution to you (no payroll tax)', fmtMoney(r.distribution)],
        ['fedScorp', 'Federal income tax', fmtMoney(r.federalIncomeTax)],
        ['stateScorp', 'State income tax', fmtMoney(r.stateTax)],
        ['totalScorp', 'S-corp total tax (payroll + income)', fmtMoney(r.scorpTotalTax)],
        ['admin', 'Extra admin costs you entered', fmtMoney(r.adminCosts)],
        ['takeScorp', 'S-corp take-home after admin costs', fmtMoney(r.scorpTakeHome)],
        ['savings', 'Net annual savings vs sole proprietor', (r.netSavings >= 0 ? '' : '\u2212') + fmtMoney(Math.abs(r.netSavings))]
      ];
      setHTML('scorpTable', rows.map(function (row) {
        return '<tr data-row="' + row[0] + '"><th scope="row">' + esc(row[1]) + '</th><td data-k="' + row[0] + '">' + esc(row[2]) + '</td></tr>';
      }).join(''));

      var notices = [];
      if (r.salaryClamped) {
        notices.push('Your salary was capped at ' + fmtMoney(r.salary) + '. A salary at that level uses up the whole profit once the employer payroll tax on it is paid — there is nothing left to take as a distribution.');
      }
      if (r.risk === 'low-salary' || r.risk === 'check-comp') {
        notices.push('Reasonable-compensation check: this salary is ' + fmtPct(r.salaryRatio, 0) + ' of profit. The IRS requires an S-corp owner to take a reasonable salary before distributions; a salary far below what the job would pay raises reclassification risk and back payroll taxes. Benchmark the salary against what you would pay someone else to do the work.');
      } else if (r.risk === 'all-wages') {
        notices.push('With little or no profit left after the salary, there are no distributions to save payroll tax on.');
      } else if (r.risk === 'no-salary') {
        notices.push('An S-corp owner-employee needs a reasonable W-2 salary. Enter a salary to compare.');
      } else if (r.risk === 'no-profit') {
        notices.push('Enter your net profit to run the comparison.');
      } else {
        notices.push('Reasonable-compensation check: the salary is ' + fmtPct(r.salaryRatio, 0) + ' of profit. That is a planning heuristic, not a legal standard — your salary should be defensible as reasonable pay for the work you do.');
      }
      if (r.taxSavings > 0) {
        notices.push('Break-even: the S-corp stops saving money once extra admin costs pass ' + fmtMoney(r.taxSavings, false) + ' a year.');
      }
      setHTML('scorpNotice', notices.map(function (n) { return '<p class="hint notice">' + esc(n) + '</p>'; }).join(''));
    }

    bindInputs(['profit', 'salary', 'stateRate', 'adminCosts'], render);
    render();
  }

  /* ======================= late fee + gross-up ======================= */
  function initLateFee() {
    var state = { paymentType: 'domestic' };
    bindSeg('paymentSeg', function (v) { state.paymentType = v; render(); });

    var sel = $('processor');
    if (sel) {
      sel.addEventListener('change', function () {
        var isUpwork = sel.value === 'upwork';
        var wrap = $('customWrap');
        if (wrap) wrap.hidden = !isUpwork;
        render();
      });
    }
    var cmp = $('compound');

    function render() {
      var scheduleId = sel ? sel.value : 'paypal-invoice';
      var r = C.lateFeeGrossUp({
        netTarget: val('netTarget'),
        scheduleId: scheduleId,
        paymentType: state.paymentType,
        ratePctPerMonth: val('lateRate'),
        daysLate: val('daysLate'),
        graceDays: val('graceDays'),
        compound: cmp ? cmp.checked : false,
        customPercent: scheduleId === 'upwork' ? val('customPercent') : ''
      });
      expose('late', r);

      var unavail = $('lgUnavailable');
      var content = $('lgContent');
      if (!r.available) {
        if (unavail) { unavail.hidden = false; unavail.textContent = r.name + ' · ' + r.product + ' is not available for ' + (state.paymentType === 'international' ? 'international' : 'domestic') + ' clients. Choose another processor — ACH pulls from US bank accounts only.'; }
        if (content) content.hidden = true;
        setText('lgBig', '—');
        setText('lgPill', r.name + ' · ' + r.rateLabel);
        setText('lgNote', r.name + ' ' + r.product + ' cannot be used for this client type. Pick another processor above.');
        return;
      }
      if (unavail) unavail.hidden = true;
      if (content) content.hidden = false;

      setText('lgBig', fmtMoney(r.totalInvoice));
      setText('lgPill', r.name + ' · ' + r.product + ' · ' + r.rateLabel);
      setText('lgKicker', 'Total invoice to send after ' + (r.late.daysLate || 0) + ' days late');
      setText('lgNote', 'Base invoice ' + fmtMoney(r.baseInvoice) + ' + late fee ' + fmtMoney(r.lateFee) + ' = ' + fmtMoney(r.totalInvoice) + ' to send. After the ' + r.name + ' fee of ' + fmtMoney(r.feeOnTotal) + ' you keep ' + fmtMoney(r.received) + ' — your ' + fmtMoney(r.netTarget) + ' target plus ' + fmtMoney(r.lateFeeKept) + ' of the late fee.');

      setText('statBase', fmtMoney(r.baseInvoice));
      setText('statLate', fmtMoney(r.lateFee));
      setText('statReceived', fmtMoney(r.received));

      var late = r.late;
      var rows = [
        ['target', 'Amount you want to land in your bank', fmtMoney(r.netTarget)],
        ['base', 'Gross-up base invoice (covers the ' + r.name + ' fee)', fmtMoney(r.baseInvoice)],
        ['lateFee', 'Late fee · ' + trimNum(late.ratePctPerMonth) + '%/month' + (late.compound ? ', compounded' : ', simple') + ' · ' + late.billableDays + ' billable days', fmtMoney(r.lateFee)],
        ['totalInvoice', 'Total invoice to send the client', fmtMoney(r.totalInvoice)],
        ['feeOnTotal', r.name + ' fee on the total (' + r.rateLabel + ')', '\u2212' + fmtMoney(r.feeOnTotal)],
        ['received', 'Actually lands in your bank', fmtMoney(r.received)],
        ['lateFeeKept', 'Late fee you keep after the fee', fmtMoney(r.lateFeeKept)]
      ];
      setHTML('lgTable', rows.map(function (row) {
        return '<tr data-row="' + row[0] + '"><th scope="row">' + esc(row[1]) + '</th><td data-k="' + row[0] + '">' + esc(row[2]) + '</td></tr>';
      }).join(''));

      /* late-fee ladder on the base invoice: 30 / 60 / 90 days */
      var ladder = [30, 60, 90].map(function (d) {
        var lf = C.lateFee({ principal: r.baseInvoice, ratePctPerMonth: late.ratePctPerMonth, daysLate: d, graceDays: late.graceDays, compound: late.compound });
        return '<tr data-days="' + d + '"><th scope="row">' + d + ' days late</th><td>' + esc(fmtMoney(lf.fee)) + '</td><td>' + esc(fmtMoney(lf.total)) + '</td></tr>';
      }).join('');
      setHTML('lateLadder', ladder);
      setText('lateDaily', 'That is ' + fmtMoney(late.dailyAccrual) + ' per day on the base invoice (' + trimNum(late.annualSimplePct) + '% a year simple). Your contract and state law cap what you can charge — check both before adding a late fee.');
    }

    bindInputs(['netTarget', 'customPercent', 'lateRate', 'daysLate', 'graceDays'], render);
    if (cmp) cmp.addEventListener('change', render);
    var sel0 = $('processor');
    if (sel0) { var w = $('customWrap'); if (w) w.hidden = sel0.value !== 'upwork'; }
    render();
  }

  /* ======================= safe harbor ======================= */
  function initSafeHarbor() {
    var state = { filingStatus: 'single' };
    bindSeg('filingSeg', function (v) { state.filingStatus = v; render(); });

    function render() {
      var profit = val('profit');
      var est = C.federalTaxFromProfit(profit, state.filingStatus === 'mfj' ? 'mfj' : 'single');
      var override = val('currentTaxOverride').trim();
      var currentTax = override !== '' ? override : est.totalFederal;
      var r = C.safeHarbor({
        filingStatus: state.filingStatus,
        priorYearTax: val('priorTax'),
        priorYearAgi: val('priorAgi'),
        currentYearTax: currentTax
      });
      expose('safeHarbor', r);
      setText('shCurrentEstimate', 'Estimated 2027 federal tax (income + self-employment) on ' + fmtMoney(Math.max(0, parseFloat(String(profit).replace(/[^0-9.]/g, '')) || 0), false) + ' of net profit: ' + fmtMoney(est.totalFederal) + '.');

      setText('shBig', fmtMoney(r.requiredAnnual));
      var pillText;
      if (r.binding === 'prior-year') pillText = 'Prior-year safe harbor: ' + Math.round(r.priorPct * 100) + '% of your 2026 tax';
      else if (r.binding === 'current-year') pillText = '90% of your 2027 tax is the smaller number';
      else pillText = 'No prior-year tax on file: no installment required';
      setText('shPill', pillText);

      var note;
      if (r.binding === 'prior-zero') {
        note = 'Your 2026 federal tax was zero (or you filed no return), so the prior-year safe harbor is $0. If you were a US citizen or resident for all of 2026 with no tax liability, you had no estimated tax requirement — but you still owe whatever 2027 tax is left in April 2028.';
      } else if (r.underDeMinimis) {
        note = 'Your estimated 2027 federal tax is under $1,000, so you are not required to make estimated payments — paying in April with your return is fine.';
      } else {
        note = 'That is ' + fmtPct(r.safeHarborShareOfCurrent, 0) + ' of your estimated ' + fmtMoney(r.currentYearTax) + ' federal tax for 2027. Pay this much in four installments and you owe no underpayment penalty — even if the rest, about ' + fmtMoney(r.currentYearGap) + ', is still due with your April 2028 return.';
      }
      setText('shNote', note);

      setText('stat90', fmtMoney(r.currentRequired));
      setText('statPrior', fmtMoney(r.priorRequired));
      setText('statQuarter', fmtMoney(r.perQuarter));

      var rows = [
        ['current', 'Expected 2027 federal tax (income + SE tax)', fmtMoney(r.currentYearTax)],
        ['current90', '90% of 2027 tax', fmtMoney(r.currentRequired)],
        ['prior', '2026 federal tax (Form 1040 line 24)', fmtMoney(r.priorYearTax)],
        ['priorPct', r.highIncome ? '110% of 2026 tax (2026 AGI over ' + fmtMoney(r.highIncomeThreshold, false) + ')' : '100% of 2026 tax (2026 AGI ' + fmtMoney(r.highIncomeThreshold, false) + ' or less)', fmtMoney(r.priorRequired)],
        ['required', 'Required annual payment (the smaller of the two)', fmtMoney(r.requiredAnnual)],
        ['perQuarter', 'Each quarterly installment (÷ 4)', fmtMoney(r.perQuarter)],
        ['q4', 'Q4 installment (absorbs the rounding cent)', fmtMoney(r.lastQuarter)],
        ['remaining', 'Still due in April 2028 after the safe harbor', fmtMoney(r.currentYearGap)]
      ];
      setHTML('shTable', rows.map(function (row) {
        return '<tr data-row="' + row[0] + '"><th scope="row">' + esc(row[1]) + '</th><td data-k="' + row[0] + '">' + esc(row[2]) + '</td></tr>';
      }).join(''));

      for (var i = 0; i < 4; i++) setText('shAmt' + i, fmtMoney(r.schedule[i].amount));

      var notices = [];
      if (r.highIncome) notices.push('Your 2026 AGI is over ' + fmtMoney(r.highIncomeThreshold, false) + ', so the prior-year safe harbor is 110% of your 2026 tax rather than 100%.');
      if (r.binding === 'current-year' && r.priorYearTax > 0) notices.push('90% of this year\'s tax is less than your prior-year safe harbor, so this year\'s number sets your required payment.');
      if (r.priorZero) notices.push('Zero prior-year tax: the safe-harbor rule gives you $0 of required installments for 2027. Pay what you can quarterly to avoid a big April bill.');
      notices.push('This covers federal income tax and self-employment tax only. Most states run their own estimated tax system with different thresholds and due dates — check your state\'s revenue department.');
      notices.push('Regular installment method only: if your income arrives unevenly, the annualized income installment method (Form 2210 Schedule AI) can lower early-quarter payments. Not modeled here.');
      setHTML('shNotice', notices.map(function (n) { return '<p class="hint notice">' + esc(n) + '</p>'; }).join(''));

      var btn = $('icsBtn');
      if (btn) btn.dataset.amount = String(r.requiredAnnual);
    }

    var btn = $('icsBtn');
    if (btn) {
      btn.addEventListener('click', function () {
        var amount = Number(btn.dataset.amount) || 0;
        var ics = C.buildICS({ totalTax: amount });
        expose('lastICS', ics);
        var blob = new Blob([ics], { type: 'text/calendar;charset=utf-8' });
        var url = URL.createObjectURL(blob);
        var a = document.createElement('a');
        a.href = url;
        a.download = '2027-safe-harbor-quarterly-payments.ics';
        a.style.display = 'none';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
        if (!btn.dataset.label) btn.dataset.label = btn.innerHTML;
        btn.textContent = 'Saved — 2027-safe-harbor-quarterly-payments.ics is in your downloads';
        clearTimeout(btn._t);
        btn._t = setTimeout(function () { btn.innerHTML = btn.dataset.label; }, 3200);
      });
    }

    bindInputs(['priorTax', 'priorAgi', 'profit', 'currentTaxOverride'], render);
    render();
  }

  var tool = document.body.getAttribute('data-tool');
  if (tool === '1099-vs-w2') initCompare();
  else if (tool === 's-corp-salary' || tool === 's-corp') initSCorp();
  else if (tool === 'late-fee-gross-up' || tool === 'late-fee') initLateFee();
  else if (tool === 'safe-harbor') initSafeHarbor();
})();
