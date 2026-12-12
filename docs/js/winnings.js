/* "You won. Now what?": the money side of a lottery win, year by year.
 * Pure functions only (no DOM), so Node can test them. Everything is in today's
 * dollars: returns are real (after inflation) and the annuity's 5% yearly raise is
 * deflated by the assumed inflation rate. These are assumptions, shown on the page. */
(function (root) {
  "use strict";

  var ASSUMPTIONS = {
    years: 30,
    inflation: 0.025,           // deflates the annuity's nominal 5% raise
    annuityGrowth: 0.05,        // Powerball / Mega Millions: 30 payments, each 5% bigger than the last
    annuityPayments: 30,
    homeCarry: 0.025,           // property tax + insurance + upkeep per year, share of home value (NYC-ish)
    borrowRate: 0.07,           // real interest on a negative balance (you borrowed to keep spending)
    returns: { cash: 0.0, balanced: 0.03, stocks: 0.05 }  // long-run real returns, not guarantees
  };

  /* First annuity payment so that 30 payments growing 5% a year add up to the advertised jackpot. */
  function firstAnnuityPayment(advertised, a) {
    a = a || ASSUMPTIONS;
    var g = a.annuityGrowth, n = a.annuityPayments;
    return advertised * g / (Math.pow(1 + g, n) - 1);
  }

  /* p: { advertised, payout: "lump"|"annuity", cashRatio, taxRate, debt, home, giftShare,
   *      spend, income, invest: "cash"|"balanced"|"stocks" }
   * Returns { series: [{year, wealth}], takeHome, taxes, gifts, brokeYear, ... }. */
  function simulate(p, a) {
    a = a || ASSUMPTIONS;
    var r = a.returns[p.invest] != null ? a.returns[p.invest] : 0;
    var t = p.taxRate, n = a.years;
    var payments = [];
    if (p.payout === "lump") {
      payments.push(p.advertised * p.cashRatio);
    } else {
      var first = firstAnnuityPayment(p.advertised, a);
      for (var k = 0; k < a.annuityPayments; k++) {
        payments.push(first * Math.pow(1 + a.annuityGrowth, k) / Math.pow(1 + a.inflation, k));
      }
    }
    var gross = 0, taxes = 0, gifts = 0, spent = 0, carry = 0;
    var wealth = 0, series = [{ year: 0, wealth: 0 }], brokeYear = null;
    for (var y = 0; y < n; y++) {
      var pay = payments[y] || 0;
      var tax = pay * t, net = pay - tax, gift = net * p.giftShare;
      gross += pay; taxes += tax; gifts += gift;
      var outflow = p.spend + p.home * a.homeCarry;
      if (y === 0) outflow += p.debt + p.home;
      spent += p.spend; carry += p.home * a.homeCarry;
      var growth = wealth * (wealth >= 0 ? r : a.borrowRate);
      wealth = wealth + growth + net - gift + p.income - outflow;
      series.push({ year: y + 1, wealth: wealth });
      if (wealth < 0 && brokeYear === null) brokeYear = y + 1;
    }
    return {
      series: series, gross: gross, taxes: taxes, takeHome: gross - taxes, gifts: gifts,
      spent: spent, homeCarry: carry, upfront: p.debt + p.home, brokeYear: brokeYear,
      final: wealth, firstPayment: payments[0] || 0, payments: payments.length
    };
  }

  /* How a simulate() result ended: "ok" (never below zero), "broke" (below zero at the end),
   * or "recovered" (borrowed for a while, then climbed back above zero). */
  function outcome(r) {
    var lastDebtYear = null;
    r.series.forEach(function (s) { if (s.wealth < 0) lastDebtYear = s.year; });
    var kind = r.brokeYear === null ? "ok" : (r.final < 0 ? "broke" : "recovered");
    return { kind: kind, brokeYear: r.brokeYear, lastDebtYear: lastDebtYear, final: r.final };
  }

  var api = { ASSUMPTIONS: ASSUMPTIONS, firstAnnuityPayment: firstAnnuityPayment, simulate: simulate, outcome: outcome };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Winnings = api;
})(this);
