/* Newwave Pick — Freelance Tax Tool (2027) — DOM wiring.
   All math lives in calc.js; this file only reads inputs, renders results and handles the .ics download. */
(function () {
  'use strict';

  var Calc = window.FreelanceCalc;
  if (!Calc) return;

  var $ = function (id) { return document.getElementById(id); };
  var moneyFmt = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', minimumFractionDigits: 2, maximumFractionDigits: 2 });
  var moneyFmt0 = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', minimumFractionDigits: 0, maximumFractionDigits: 0 });
  var numFmt = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 });

  function fmtMoney(n, cents) {
    var v = Number(n) || 0;
    if (cents === false) return moneyFmt0.format(v);
    return moneyFmt.format(v);
  }
  function fmtNeg(n) {
    var v = Number(n) || 0;
    if (v === 0) return '$0.00';
    return '\u2212' + fmtMoney(Math.abs(v));
  }
  function fmtPct(rate, digits) {
    return ((Number(rate) || 0) * 100).toFixed(digits === undefined ? 1 : digits) + '%';
  }
  function trimNum(n) {
    return numFmt.format(Math.round((Number(n) || 0) * 100) / 100);
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  var state = {
    tab: 'tax',
    tax: { filingStatus: 'single', grossPeriod: 'annual' },
    fees: { paymentType: 'domestic', mode: 'absorb' }
  };
  window.__freelanceTaxTool = window.__freelanceTaxTool || {};
  var debug = window.__freelanceTaxTool;

  /* ---------- tabs ---------- */
  function setTab(name, opts) {
    var isFees = name === 'fees';
    state.tab = isFees ? 'fees' : 'tax';
    var taxTab = $('tab-tax');
    var feeTab = $('tab-fees');
    taxTab.classList.toggle('is-active', !isFees);
    feeTab.classList.toggle('is-active', isFees);
    taxTab.setAttribute('aria-selected', isFees ? 'false' : 'true');
    feeTab.setAttribute('aria-selected', isFees ? 'true' : 'false');
    taxTab.tabIndex = isFees ? -1 : 0;
    feeTab.tabIndex = isFees ? 0 : -1;
    $('panel-tax').hidden = isFees;
    $('panel-fees').hidden = !isFees;
    if (opts && opts.updateHash) {
      try { history.replaceState(null, '', isFees ? '#fees' : '#tax'); } catch (err) { /* file:// in some browsers */ }
    }
  }

  $('tab-tax').addEventListener('click', function () { setTab('tax', { updateHash: true }); });
  $('tab-fees').addEventListener('click', function () { setTab('fees', { updateHash: true }); });
  [$('tab-tax'), $('tab-fees')].forEach(function (tab) {
    tab.addEventListener('keydown', function (ev) {
      if (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft') {
        ev.preventDefault();
        var next = state.tab === 'tax' ? 'fees' : 'tax';
        setTab(next, { updateHash: true });
        (next === 'tax' ? $('tab-tax') : $('tab-fees')).focus();
      }
    });
  });

  /* ---------- segmented controls ---------- */
  function bindSeg(containerId, onChange) {
    var el = $(containerId);
    if (!el) return;
    el.addEventListener('click', function (ev) {
      var btn = ev.target.closest('button[data-value]');
      if (!btn || !el.contains(btn)) return;
      var value = btn.getAttribute('data-value');
      Array.prototype.forEach.call(el.querySelectorAll('button[data-value]'), function (b) {
        var active = b === btn;
        b.classList.toggle('is-active', active);
        b.setAttribute('aria-pressed', active ? 'true' : 'false');
      });
      onChange(value);
    });
  }

  bindSeg('filingSeg', function (v) { state.tax.filingStatus = v; renderTax(); });
  bindSeg('periodSeg', function (v) { state.tax.grossPeriod = v; renderTax(); });
  bindSeg('paymentSeg', function (v) { state.fees.paymentType = v; renderFees(); });
  bindSeg('feeModeSeg', function (v) { state.fees.mode = v; renderFees(); });

  /* ---------- tax calculator ---------- */
  function readTaxInput() {
    return {
      filingStatus: state.tax.filingStatus,
      grossPeriod: state.tax.grossPeriod,
      gross: $('grossInput').value,
      expenses: $('expensesInput').value,
      stateRate: $('stateInput').value,
      customSetAside: $('customInput').value
    };
  }

  function renderTax() {
    var r = Calc.calculateTax(readTaxInput());
    debug.tax = r;

    $('totalTax').textContent = fmtMoney(r.totalTax);
    $('ratePill').textContent = fmtPct(r.effectiveRate, 1) + ' effective rate';
    $('donutLabel').textContent = fmtPct(r.effectiveRate, 1);
    var circumference = 2 * Math.PI * 50;
    var share = Math.min(1, Math.max(0, r.effectiveRate));
    $('donutArc').setAttribute('stroke-dasharray', (share * circumference).toFixed(2) + ' ' + circumference.toFixed(2));

    $('monthlySetAside').textContent = fmtMoney(r.monthlySetAside);
    $('perPaycheck').textContent = fmtMoney(r.perPaycheck);
    $('takeHome').textContent = fmtMoney(r.takeHome);

    if (r.customOverride) {
      $('setAsideNote').textContent = 'Using your custom ' + trimNum(r.customSetAsideRate) + '% rate: ' + fmtMoney(r.setAsideAnnual) + ' a year (' + fmtMoney(r.monthlySetAside) + ' a month) instead of the calculated ' + fmtPct(r.effectiveRate, 1) + '.';
    } else if (r.annualGross <= 0) {
      $('setAsideNote').textContent = 'Enter your gross income above and we will split it into taxes, expenses and what is left for you.';
    } else {
      $('setAsideNote').textContent = 'Setting aside at your calculated ' + fmtPct(r.effectiveRate, 1) + ' effective rate — about ' + Math.round(r.effectiveRate * 100) + ' cents of every dollar you invoice.';
    }

    /* stacked bar over gross income */
    var gross = r.annualGross;
    var segments = [
      { bar: 'barTake', val: 'legTake', pct: 'legTakePct', amount: Math.max(0, r.takeHome), label: 'Take-home' },
      { bar: 'barFed', val: 'legFed', pct: 'legFedPct', amount: r.federalIncomeTax, label: 'Federal income tax' },
      { bar: 'barSE', val: 'legSE', pct: 'legSEPct', amount: r.seTax, label: 'Self-employment tax' },
      { bar: 'barState', val: 'legState', pct: 'legStatePct', amount: r.stateTax, label: 'State tax' },
      { bar: 'barExp', val: 'legExp', pct: 'legExpPct', amount: r.expenses, label: 'Business expenses' }
    ];
    var ariaParts = [];
    segments.forEach(function (s) {
      var p = gross > 0 ? (Math.max(0, s.amount) / gross) * 100 : 0;
      $(s.bar).style.width = p.toFixed(2) + '%';
      $(s.val).textContent = fmtMoney(s.amount);
      $(s.pct).textContent = Math.round(p) + '%';
      if (gross > 0) ariaParts.push(s.label + ' ' + fmtMoney(s.amount));
    });
    $('stackBar').setAttribute('aria-label', gross > 0 ? 'Breakdown of gross income: ' + ariaParts.join(', ') : 'Breakdown of gross income — enter income to see the split');

    /* line-by-line table */
    $('bdGross').textContent = fmtMoney(r.annualGross);
    $('bdExpenses').textContent = fmtNeg(r.expenses);
    $('bdNet').textContent = fmtMoney(r.netProfit);
    $('bdSE').textContent = fmtMoney(r.seTax);
    if (r.seTax > 0) {
      $('bdSEDetail').textContent = 'Social Security ' + fmtMoney(r.ssTax) + ' + Medicare ' + fmtMoney(r.medicareTax);
    } else if (r.hasLoss) {
      $('bdSEDetail').textContent = 'Net loss — nothing to tax';
    } else if (r.belowSeThreshold) {
      $('bdSEDetail').textContent = 'Net earnings under $400 — exempt';
    } else {
      $('bdSEDetail').textContent = 'Enter income to estimate';
    }
    $('rowAddlMedicare').hidden = !(r.addlMedicareTax > 0);
    $('bdAddlMedicare').textContent = fmtMoney(r.addlMedicareTax);
    $('bdHalfSE').textContent = fmtNeg(r.halfSeDeduction);
    $('bdStdLabel').textContent = (r.filingStatus === 'mfj' ? 'Married filing jointly' : 'Single') + ', 2027';
    $('bdStd').textContent = fmtNeg(r.standardDeductionApplied);
    $('bdTaxable').textContent = fmtMoney(r.taxableIncome);
    $('bdFederal').textContent = fmtMoney(r.federalIncomeTax);
    $('bdStateLabel').innerHTML = 'State tax <span class="soft">' + trimNum(r.stateRate) + '% flat</span>';
    $('bdState').textContent = fmtMoney(r.stateTax);
    $('bdTotal').textContent = fmtMoney(r.totalTax);

    $('ssCapNote').hidden = !r.ssWageBaseCapped;
    $('seThresholdNote').hidden = !r.belowSeThreshold;
    $('lossNote').hidden = !r.hasLoss;

    /* quarterly deadlines */
    var quarter = r.quarterlyPayment;
    var lastQuarter = Calc.round2(r.totalTax - quarter * 3);
    $('qAmt0').textContent = fmtMoney(quarter);
    $('qAmt1').textContent = fmtMoney(quarter);
    $('qAmt2').textContent = fmtMoney(quarter);
    $('qAmt3').textContent = fmtMoney(lastQuarter);

    /* contextual CTA */
    $('ctaHeadline').textContent = r.annualGross > 0
      ? 'Tracking ' + fmtMoney(r.annualGross, false) + ' in 2027 income? Stop recalculating by hand.'
      : 'Running the numbers for 2027? Stop recalculating by hand.';
  }

  /* ---------- invoice fee calculator ---------- */
  function feeRowHtml(row, mode, paymentType) {
    var grossup = mode === 'grossup';
    if (!row.available) {
      return '<div class="fee-row unavailable" data-provider="' + esc(row.id) + '">' +
        '<div class="fee-who"><span class="fee-name">' + esc(row.name) + '</span><span class="fee-product">' + esc(row.product) + '</span><p class="fee-detail">' + esc(row.intlNote) + '</p></div>' +
        '<div class="fee-rate">' + esc(row.rateLabel) + '</div>' +
        '<div class="fee-num"><span class="m-label">Fee</span><span class="m-val">—</span></div>' +
        '<div class="fee-num fee-net"><span class="m-label">' + (grossup ? 'Invoice this' : 'You receive') + '</span><span class="m-val">Not available</span></div>' +
        '</div>';
    }
    var badge = row.isBest ? ' <span class="fee-best">' + (grossup ? 'Lowest invoice' : 'Best net') + '</span>' : '';
    var detail = row.detail + (paymentType === 'international' ? ' ' + row.intlNote : '');
    return '<div class="fee-row' + (row.isBest ? ' is-best' : '') + '" data-provider="' + esc(row.id) + '">' +
      '<div class="fee-who"><span class="fee-name">' + esc(row.name) + badge + '</span>' +
      '<span class="fee-product">' + esc(row.product) + '</span>' +
      '<p class="fee-detail">' + esc(detail) + '</p></div>' +
      '<div class="fee-rate">' + esc(row.rateLabel) + '</div>' +
      '<div class="fee-num"><span class="m-label">' + (grossup ? 'Fee you add' : 'Fee') + '</span><span class="m-val">' + fmtMoney(row.fee) + '</span></div>' +
      '<div class="fee-num fee-net"><span class="m-label">' + (grossup ? 'Invoice this' : 'You receive') + '</span><span class="m-val">' + fmtMoney(grossup ? row.invoice : row.net) + '</span></div>' +
      '</div>';
  }

  function renderFees() {
    var c = Calc.compareFees({
      amount: $('invoiceInput').value,
      paymentType: state.fees.paymentType,
      mode: state.fees.mode
    });
    debug.fees = c;

    var grossup = c.mode === 'grossup';
    var intl = c.paymentType === 'international';
    var amtText = fmtMoney(c.amount, false);

    if (grossup) {
      $('invoiceLabel').textContent = 'Amount you want to receive';
      $('invoiceHint').textContent = 'What you need to land in your account after the processor takes its fee. We work backward to the invoice amount.';
      $('modeHint').textContent = 'We add the fee on top so the full amount reaches you — the client sees a slightly bigger invoice.';
      $('feeKicker').textContent = 'Lowest invoice to net ' + fmtMoney(c.amount) + ' · ' + (intl ? 'international' : 'domestic') + ' client';
    } else {
      $('invoiceLabel').textContent = 'Invoice amount';
      $('invoiceHint').textContent = 'What you bill the client for this invoice.';
      $('modeHint').textContent = 'You invoice this amount and the processor takes its cut. We show what actually lands in your account.';
      $('feeKicker').textContent = 'Best net on a ' + amtText + ' ' + (intl ? 'international' : 'domestic') + ' invoice';
    }

    if (c.best) {
      $('feeBig').textContent = fmtMoney(grossup ? c.best.invoice : c.best.net);
      $('feeBestName').textContent = c.best.name + ' · ' + c.best.product;
      if (c.amount <= 0) {
        $('feeNote').textContent = 'Enter an invoice amount above to see the fee each processor keeps.';
      } else if (c.swing !== null) {
        if (grossup) {
          $('feeNote').textContent = 'Add ' + fmtMoney(c.best.fee) + ' to the invoice — ' + fmtMoney(c.swing) + ' less than ' + c.worst.name + ' ' + c.worst.product + ' (' + fmtMoney(c.worst.invoice) + ').';
        } else {
          $('feeNote').textContent = 'Fee ' + fmtMoney(c.best.fee) + ' — ' + fmtMoney(c.swing) + ' more in your pocket than ' + c.worst.name + ' ' + c.worst.product + ' on the same invoice.';
        }
      } else {
        $('feeNote').textContent = 'Fee ' + fmtMoney(c.best.fee) + '.';
      }
    } else {
      $('feeBig').textContent = '—';
      $('feeBestName').textContent = 'No processor available';
      $('feeNote').textContent = '';
    }

    $('feeHead').innerHTML = '<span>Processor</span><span>Rate</span><span>' + (grossup ? 'Fee you add' : 'Fee') + '</span><span>' + (grossup ? 'Invoice this' : 'You receive') + '</span>';
    $('feeRows').innerHTML = c.rows.map(function (row) { return feeRowHtml(row, c.mode, c.paymentType); }).join('');

    $('feeCtaHeadline').textContent = c.amount > 0
      ? 'Invoicing ' + amtText + ' at a time? Track the fee math on every one.'
      : 'Invoicing freelance work? Track the fee math on every invoice.';
  }

  /* ---------- inputs ---------- */
  ['grossInput', 'expensesInput', 'stateInput', 'customInput'].forEach(function (id) {
    var el = $(id);
    el.addEventListener('input', renderTax);
    el.addEventListener('change', renderTax);
    el.addEventListener('blur', function () {
      var raw = el.value.trim();
      if (raw === '') { if (id === 'customInput') renderTax(); return; }
      var cleaned = raw.replace(/[^0-9.\-]/g, '');
      var n = parseFloat(cleaned);
      if (!isFinite(n)) return;
      if (id === 'grossInput' || id === 'expensesInput') {
        el.value = numFmt.format(n);
      } else {
        el.value = trimNum(n);
      }
      renderTax();
    });
  });

  ['invoiceInput'].forEach(function (id) {
    var el = $(id);
    el.addEventListener('input', renderFees);
    el.addEventListener('change', renderFees);
    el.addEventListener('blur', function () {
      var cleaned = el.value.replace(/[^0-9.\-]/g, '');
      var n = parseFloat(cleaned);
      if (!isFinite(n)) return;
      el.value = numFmt.format(n);
      renderFees();
    });
  });

  /* ---------- .ics download ---------- */
  $('icsBtn').addEventListener('click', function () {
    var r = debug.tax || Calc.calculateTax(readTaxInput());
    var ics = Calc.buildICS({ totalTax: r.totalTax });
    debug.lastICS = ics;
    var blob = new Blob([ics], { type: 'text/calendar;charset=utf-8' });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = '2027-estimated-tax-deadlines.ics';
    a.style.display = 'none';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 4000);

    var btn = $('icsBtn');
    if (!btn.dataset.label) btn.dataset.label = btn.innerHTML;
    btn.textContent = 'Saved — 2027-estimated-tax-deadlines.ics is in your downloads';
    clearTimeout(btn._t);
    btn._t = setTimeout(function () { btn.innerHTML = btn.dataset.label; }, 3200);
  });

  /* ---------- init ---------- */
  renderTax();
  renderFees();
  if (location.hash === '#fees') setTab('fees');
})();
