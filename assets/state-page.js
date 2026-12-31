/* Newwave Pick — 2027 state 1099 tax calculator pages.
   Reads the state record embedded as window.NW_STATE (from data/states-2027.json) and
   combines assets/calc.js federal math with the state's published brackets. */
(function () {
  'use strict';
  var C = window.FreelanceCalc;
  var S = window.NW_STATE;
  if (!C || !S) return;
  var $ = function (id) { return document.getElementById(id); };
  var moneyFmt = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', minimumFractionDigits: 2, maximumFractionDigits: 2 });
  var numFmt = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 });
  function fmtMoney(n) { return moneyFmt.format(Number(n) || 0); }
  function fmtPct(rate, digits) { return ((Number(rate) || 0) * 100).toFixed(digits === undefined ? 1 : digits) + '%'; }
  function trimNum(n) { return numFmt.format(Math.round((Number(n) || 0) * 100) / 100); }
  function setText(id, t) { var el = $(id); if (el) el.textContent = t; }

  var state = { filingStatus: 'single' };

  function baseTax(stateRate) {
    return C.calculateTax({
      filingStatus: state.filingStatus, grossPeriod: 'annual',
      gross: $('grossInput').value, expenses: $('expensesInput').value,
      stateRate: stateRate, customSetAside: null
    });
  }

  function render() {
    var base = baseTax(0);
    var est = C.stateTaxEstimate(S, base.netProfit, base.halfSeDeduction, state.filingStatus);
    var rate = base.netProfit > 0 ? est.tax / base.netProfit * 100 : 0;
    var r = baseTax(rate);
    window.__freelanceTaxTool = window.__freelanceTaxTool || {};
    window.__freelanceTaxTool.statePage = { base: base, estimate: est, derivedRate: rate, result: r, state: S.slug };

    setText('stTotal', fmtMoney(r.totalTax));
    setText('stPill', fmtPct(r.effectiveRate, 1) + ' effective rate');
    setText('stMonthly', fmtMoney(r.monthlySetAside));
    setText('stQuarterly', fmtMoney(r.quarterlyPayment));
    setText('stStateTax', fmtMoney(r.stateTax));
    setText('stStateRate', trimNum(r.stateRate) + '%');
    setText('stTakeHome', fmtMoney(r.takeHome));
    setText('stStateTaxable', fmtMoney(est.taxable));

    setText('bGross', fmtMoney(r.annualGross));
    setText('bNet', fmtMoney(r.netProfit));
    setText('bSE', fmtMoney(r.seTax));
    setText('bFed', fmtMoney(r.federalIncomeTax));
    setText('bState', fmtMoney(r.stateTax));
    setText('bTotal', fmtMoney(r.totalTax));
    setText('bTake', fmtMoney(r.takeHome));

    for (var i = 0; i < 4; i++) {
      var amt = i === 3 ? C.round2(r.totalTax - r.quarterlyPayment * 3) : r.quarterlyPayment;
      setText('qAmt' + i, fmtMoney(amt));
    }

    var noteEl = $('stateTaxNote');
    if (noteEl) {
      if (S.type === 'none') {
        noteEl.textContent = S.name + ' levies no individual income tax, so the state line is $0. Federal income tax and the 15.3% self-employment tax still apply.';
      } else if (S.type === 'capital_gains_only') {
        noteEl.textContent = 'Washington taxes capital gains income only (7% above the threshold, 9% above $1M). Earned freelance income has no Washington income tax, so the state line here is $0.';
      } else {
        noteEl.textContent = 'State estimate uses ' + S.name + '\u2019s ' + (S.type === 'flat' ? 'flat ' + trimNum(S.topRatePct) + '% rate' : 'graduated brackets (' + trimNum(S.bottomRatePct) + '% to ' + trimNum(S.topRatePct) + '%)') + ' on an approximate state taxable income of ' + fmtMoney(est.taxable) + ' (net profit minus half the SE tax, the state standard deduction and the state personal exemption).';
      }
    }
  }

  function bindSeg() {
    var el = $('filingSeg');
    if (!el) return;
    el.addEventListener('click', function (ev) {
      var btn = ev.target.closest('button[data-value]');
      if (!btn) return;
      Array.prototype.forEach.call(el.querySelectorAll('button[data-value]'), function (b) {
        var active = b === btn;
        b.classList.toggle('is-active', active);
        b.setAttribute('aria-pressed', active ? 'true' : 'false');
      });
      state.filingStatus = btn.getAttribute('data-value');
      render();
    });
  }

  ['grossInput', 'expensesInput'].forEach(function (id) {
    var el = $(id);
    if (!el) return;
    el.addEventListener('input', render);
    el.addEventListener('change', render);
    el.addEventListener('blur', function () {
      var n = parseFloat(el.value.replace(/[^0-9.\-]/g, ''));
      if (isFinite(n)) { el.value = numFmt.format(n); render(); }
    });
  });

  bindSeg();
  render();
})();
