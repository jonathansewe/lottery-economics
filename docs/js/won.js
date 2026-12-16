/* "You won. Now what?" role-play: the page around winnings.js. */
(function (root) {
  "use strict";
  var W = root.Winnings;
  var TAX = 0.51776, CASH = 0.421;   // replaced from data/ev.json when it loads

  var PRIZES = [
    { v: 500, label: "$500", note: "NY Numbers, straight play: 1 in 1,000", jackpot: false },
    { v: 50000, label: "$50,000", note: "Powerball, 4 white balls + Powerball: 1 in 913,129", jackpot: false },
    { v: 1e6, label: "$1 million", note: "Powerball, 5 white balls: 1 in 11,688,054", jackpot: false },
    { v: 2e7, label: "$20 million", note: "A starting Powerball jackpot: 1 in 292,201,338", jackpot: true },
    { v: 5e8, label: "$500 million", note: "A big Powerball jackpot: same 1 in 292,201,338", jackpot: true },
    { v: 1.5e9, label: "$1.5 billion", note: "Record territory, if nobody shares it", jackpot: true }
  ];
  var STEPS = [
    { key: "prize", title: "1. The ticket", ask: "Which prize did you hit?", opts: PRIZES.map(function (p) { return { v: p.v, label: p.label, note: p.note }; }), def: 2e7 },
    { key: "payout", title: "2. The first choice", ask: "Jackpots come as a lump sum now, or 30 yearly payments that rise 5% a year. Which?",
      opts: [{ v: "lump", label: "Lump sum", note: "one payment, using a sample cash amount" },
             { v: "annuity", label: "30 payments", note: "the full advertised figure, spread over 29 years" }], def: "lump", jackpotOnly: true },
    { key: "debt", title: "3. The bills", ask: "What do you pay off on day one?",
      opts: [{ v: 0, label: "Nothing owed" }, { v: 40000, label: "$40,000", note: "car loan and credit cards" },
             { v: 250000, label: "$250,000", note: "student loans and a mortgage" }], def: 40000 },
    { key: "home", title: "4. Where you live", ask: "Do you move?",
      opts: [{ v: 0, label: "Stay put" }, { v: 900000, label: "$900,000 condo", note: "+2.5% a year in tax, insurance, upkeep" },
             { v: 4000000, label: "$4 million house", note: "+$100,000 a year to keep" }], def: 0 },
    { key: "giftShare", title: "5. The phone rings", ask: "Family and friends ask for help. How much of your winnings do you give away?",
      opts: [{ v: 0, label: "None" }, { v: 0.1, label: "10%" }, { v: 0.3, label: "30%" }], def: 0.1 },
    { key: "spend", title: "6. The new normal", ask: "What will you spend each year, in today's dollars?",
      opts: [{ v: 60000, label: "$60,000", note: "what you live on now" }, { v: 150000, label: "$150,000" },
             { v: 500000, label: "$500,000" }, { v: 2000000, label: "$2 million" }], def: 150000 },
    { key: "income", title: "7. The job", ask: "Do you keep working?",
      opts: [{ v: 55000, label: "Keep working", note: "$55,000 a year after tax" }, { v: 0, label: "Quit" }], def: 0 },
    { key: "invest", title: "8. Everything else", ask: "Where does the rest of the money sit?",
      opts: [{ v: "cash", label: "Bank account", note: "0% after inflation" }, { v: "balanced", label: "Mix of bonds and stocks", note: "3% after inflation" },
             { v: "stocks", label: "Stock index fund", note: "5% after inflation, with bad years" }], def: "balanced" }
  ];
  var choice = {};
  STEPS.forEach(function (s) { choice[s.key] = s.def; });

  function money(x) {
    var a = Math.abs(x), s = x < 0 ? "−$" : "$";
    if (a >= 1e9) return s + (a / 1e9).toFixed(2) + " billion";
    if (a >= 1e6) return s + (a / 1e6).toFixed(1) + " million";
    return s + Math.round(a).toLocaleString("en-US");
  }
  function isJackpot() { return PRIZES.filter(function (p) { return p.v === choice.prize; })[0].jackpot; }

  function renderSteps() {
    var el = document.getElementById("won-steps");
    el.innerHTML = STEPS.map(function (s) {
      var off = s.jackpotOnly && !isJackpot();
      return '<fieldset class="won-step' + (off ? " off" : "") + '"><legend>' + s.title + '</legend><p class="won-ask">' +
        (off ? "Prizes under a jackpot are paid as one cash amount. Nothing to choose." : s.ask) + '</p><div class="won-opts">' +
        s.opts.map(function (o, i) {
          var id = "won-" + s.key + "-" + i;
          return '<label class="won-opt" for="' + id + '"><input type="radio" id="' + id + '" name="won-' + s.key + '" value="' + i + '"' +
            (o.v === choice[s.key] ? " checked" : "") + (off ? " disabled" : "") + '><span class="won-label">' + o.label + "</span>" +
            (o.note ? '<span class="won-note">' + o.note + "</span>" : "") + "</label>";
        }).join("") + "</div></fieldset>";
    }).join("");
    STEPS.forEach(function (s) {
      el.querySelectorAll('input[name="won-' + s.key + '"]').forEach(function (inp) {
        inp.addEventListener("change", function () {
          choice[s.key] = s.opts[+inp.value].v;
          if (s.key === "prize") {
            var focused = document.activeElement === inp;
            renderSteps();
            if (focused) document.getElementById(inp.id).focus();
          }
          renderResult();
        });
      });
    });
  }

  function params() {
    return { advertised: choice.prize, payout: isJackpot() ? choice.payout : "lump", cashRatio: isJackpot() ? CASH : 1,
             taxRate: TAX, debt: choice.debt, home: choice.home, giftShare: choice.giftShare, spend: choice.spend,
             income: choice.income, invest: choice.invest };
  }

  function renderResult() {
    var p = params(), r = W.simulate(p), out = document.getElementById("won-result");
    var o = W.outcome(r);
    var head = o.kind === "ok"
      ? "After 30 years you still have " + money(r.final) + " in today's dollars."
      : o.kind === "broke"
        ? "The money runs out in year " + o.brokeYear + "."
        : "You are in debt from year " + o.brokeYear + (o.lastDebtYear > o.brokeYear ? " to year " + o.lastDebtYear : "") +
          ", borrowing at " + Math.round(W.ASSUMPTIONS.borrowRate * 100) + "% to keep spending, then end 30 years with " + money(r.final) + " in today's dollars.";
    var lines = [
      ["Advertised prize", money(p.advertised)],
      [p.payout === "annuity" ? "30 payments, in today's dollars" : (isJackpot() ? "Cash option" : "Paid in cash"), money(r.gross)],
      ["Illustrative tax (flat NYC combined top rate)", "−" + money(r.taxes)],
      ["Given to family and friends", "−" + money(r.gifts)],
      ["Debts and home, day one", "−" + money(r.upfront)],
      ["Living costs over 30 years", "−" + money(r.spent + r.homeCarry)]
    ];
    out.innerHTML = '<p class="calc-big won-big">' + head + "</p>" +
      '<dl class="kv won-kv">' + lines.map(function (l) { return "<dt>" + l[0] + "</dt><dd>" + l[1] + "</dd>"; }).join("") + "</dl>" +
      '<div id="won-chart" class="chart"></div>';
    drawChart(r);
  }

  function drawChart(r) {
    var el = document.getElementById("won-chart");
    if (!root.d3) { el.innerHTML = '<p class="fineprint">Chart unavailable: the charting library did not load.</p>'; return; }
    var w = Math.max(1, el.clientWidth), h = 220, m = { top: 12, right: 12, bottom: 28, left: 64 };
    var iw = w - m.left - m.right, ih = h - m.top - m.bottom;
    var svg = d3.select(el).append("svg").attr("width", w).attr("height", h).attr("role", "img")
      .attr("aria-label", "Money left each year for 30 years, in today's dollars");
    var g = svg.append("g").attr("transform", "translate(" + m.left + "," + m.top + ")");
    var x = d3.scaleLinear().domain([0, 30]).range([0, iw]);
    var ext = d3.extent(r.series, function (d) { return d.wealth; });
    var y = d3.scaleLinear().domain([Math.min(0, ext[0]), Math.max(1, ext[1])]).nice().range([ih, 0]);
    g.append("g").attr("class", "grid").call(d3.axisLeft(y).ticks(4).tickSize(-iw).tickFormat("")).call(function (a) { a.select(".domain").remove(); });
    g.append("g").attr("class", "axis").attr("transform", "translate(0," + ih + ")").call(d3.axisBottom(x).ticks(6).tickFormat(function (v) { return "year " + v; }));
    g.append("g").attr("class", "axis").call(d3.axisLeft(y).ticks(4).tickFormat(d3.format("$.2s")));
    g.append("line").attr("class", "ref").attr("x1", 0).attr("x2", iw).attr("y1", y(0)).attr("y2", y(0));
    g.append("path").datum(r.series).attr("fill", "none").attr("stroke", W.outcome(r).kind === "broke" ? "var(--critical)" : "var(--accent)").attr("stroke-width", 2.5)
      .attr("d", d3.line().x(function (d) { return x(d.year); }).y(function (d) { return y(d.wealth); }));
  }

  function init() {
    var exercise = document.getElementById("won-exercise"), started = false, last = 0;
    if (!exercise || !document.getElementById("won-steps")) return;

    function renderVisible() {
      if (!exercise.open) return;
      last = document.getElementById("won-result").clientWidth;
      renderResult();
    }
    function loadWhenOpen() {
      if (!exercise.open) return;
      if (started) {
        if (document.getElementById("won-chart")) renderVisible();
        return;
      }
      started = true;
      fetch("data/ev.json").then(function (r) { return r.json(); }).then(function (ev) {
        TAX = ev.combined_tax_rate; CASH = ev.games.powerball.cash_ratio;
      }).catch(function () { /* use the sample defaults */ }).then(function () {
        document.getElementById("won-assume").textContent = "Model only: a flat " +
          (TAX * 100).toFixed(1) + "% tax rate for every dollar (not withholding or actual tax), a sample Powerball cash value at " +
          Math.round(CASH * 100) + "% of the advertised jackpot, and " + (W.ASSUMPTIONS.inflation * 100) +
          "% inflation. Actual cash values and investment returns vary.";
        renderSteps();
        // If closed while loading, defer sizing the chart until it reopens.
        if (exercise.open) renderVisible();
      });
    }
    exercise.addEventListener("toggle", function () {
      if (exercise.open && document.querySelector("#won-steps fieldset")) renderVisible();
      else loadWhenOpen();
    });
    loadWhenOpen();
    window.addEventListener("resize", function () {
      if (!exercise.open || !document.getElementById("won-chart")) return;
      if (document.getElementById("won-result").clientWidth !== last) renderVisible();
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})(this);
