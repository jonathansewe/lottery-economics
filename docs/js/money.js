/* v3: "Where the money goes". Reads docs/data/money/*.json (precomputed by
 * `python -m lottery.money`). Every value from a data file goes into the page as
 * text (esc() or textContent), never as markup. */
(function (root) {
  "use strict";
  var BASE = "data/money/";
  var S = null;                      // summary.json
  var mapData = null;                // {tracts, csd, points} once loaded

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; });
  }
  function getJSON(u) { return fetch(BASE + u).then(function (r) { if (!r.ok) throw new Error(u); return r.json(); }); }
  function $(id) { return document.getElementById(id); }
  function usd(x, dp) { return x == null ? "n/a" : "$" + Number(x).toLocaleString("en-US", { minimumFractionDigits: dp || 0, maximumFractionDigits: dp || 0 }); }
  function bn(x) { return "$" + (x / 1e9).toFixed(2) + " billion"; }
  function mn(x) { return "$" + Math.round(x / 1e6).toLocaleString("en-US") + " million"; }
  function pct(x, dp) { return x == null ? "n/a" : (x * 100).toFixed(dp == null ? 1 : dp) + "%"; }
  function cents(x) { return Math.round(x * 100) + "¢"; }
  var hasD3 = function () { return !!root.d3; };

  // ------------------------------------------------------------------ cards
  function renderCards() {
    var st = S.who_buys.state.quintiles, fq = S.flow.quintiles, a = S.audit;
    var fell = a.lottery_fell, otherUp = fell.filter(function (d) { return d.d_other > 0; }).length;
    var cards = [
      { big: pct(st[4].share_of_income, 2) + " vs " + pct(st[0].share_of_income, 2),
        sub: "of household income spent on lottery tickets: poorest fifth of New York neighbourhoods vs richest fifth (sales where tickets are sold, last 12 months)." },
      { big: usd(fq[4].aid_per_edu_dollar, 2) + " vs " + usd(fq[0].aid_per_edu_dollar, 2),
        sub: "of lottery school aid paid back per $1 of education money a district's own ticket sales raise: poorest fifth of school districts vs richest fifth (outside New York City)." },
      { big: otherUp + " of " + fell.length,
        sub: "years in which lottery aid fell but the rest of state school aid rose anyway. Total aid is set by formula; lottery money is one way of paying for it." }
    ];
    $("money-cards").innerHTML = cards.map(function (c) {
      return '<div class="hero-card"><p class="big money-big">' + esc(c.big) + '</p><p class="sub">' + esc(c.sub) + "</p></div>";
    }).join("");
  }

  // ------------------------------------------------------------------ split
  function renderSplit() {
    var ar = S.annual_report, cls = ["prizes", "education", "retailers", "contractors", "operations"];
    var bar = ar.split.map(function (s, i) {
      return '<span class="seg seg-' + cls[i] + '" style="width:' + (s.share * 100) + '%" title="' + esc(s.label + ": " + pct(s.share)) + '"></span>';
    }).join("");
    var keys = ar.split.map(function (s, i) {
      return '<li><i class="swatch seg-' + cls[i] + '"></i>' + esc(s.label) + " <strong>" + cents(s.share) + "</strong></li>";
    }).join("");
    $("split-bar").innerHTML = '<div class="stack-bar" role="img" aria-label="' +
      esc(ar.split.map(function (s) { return s.label + " " + pct(s.share); }).join(", ")) + '">' + bar + '</div><ul class="stack-key">' + keys + "</ul>";
    var e = S.education_share;
    var rows = [["Daily games (Numbers, Win 4, Take 5, Lotto, Pick 10)", e.numbers], ["Jackpot games (Powerball, Mega Millions, Millionaire for Life)", e.powerball],
                ["Quick Draw", e.quick_draw], ["Scratch-offs", e.instant_settled]];
    $("edu-by-game").innerHTML = rows.map(function (r) {
      return '<div class="mrow"><span class="mlabel">' + esc(r[0]) + '</span><span class="mtrack"><span class="mfill" style="width:' + (r[1] * 100 / 0.6) + '%"></span></span><span class="mval">' + cents(r[1]) + "</span></div>";
    }).join("");
    var ss = S.statewide_sales;
    $("split-note").textContent = "Fiscal year " + ar.fiscal_year + ": " + bn(ar.traditional_sales) + " of ticket sales. Schools also got " +
      bn(ar.vlt_education) + " from video lottery terminals, for " + bn(ar.total_education) + " in all. Retailer data, last 12 months: " +
      bn(ss.total) + " (" + bn(ss.draw) + " draw games, " + bn(ss.instant) + " scratch-off packs settled). " +
      "Of that, " + mn(S.retailers_located.non_local.sales) + " was sold by " + S.retailers_located.non_local.agents +
      " online couriers and lottery-run outlets; it counts in these totals but not in any neighbourhood or district figure below.";
  }

  // ------------------------------------------------------------------ who buys
  var whoScope = "state";
  function renderWho() {
    var w = S.who_buys[whoScope], q = w.quintiles;
    var maxShare = Math.max.apply(null, q.map(function (r) { return r.share_of_income; }));
    var label = ["Richest fifth", "2nd", "Middle", "4th", "Poorest fifth"];
    $("who-chart").innerHTML = q.map(function (r, i) {
      return '<div class="mrow"><span class="mlabel">' + label[i] + ' <span class="fineprint">(' + pct(r.poverty_rate, 0) + ' in poverty)</span></span>' +
        '<span class="mtrack"><span class="mfill' + (i === 4 ? " hot" : "") + '" style="width:' + (r.share_of_income / maxShare * 100) + '%"></span></span>' +
        '<span class="mval">' + pct(r.share_of_income, 2) + "</span></div>";
    }).join("");
    var rows = q.map(function (r, i) {
      return "<tr><td>" + label[i] + '</td><td class="num">' + pct(r.poverty_range[0], 1) + "–" + pct(r.poverty_range[1], 1) + '</td><td class="num">' +
        usd(r.sales_per_adult) + '</td><td class="num">' + usd(r.draw_per_adult) + '</td><td class="num">' + usd(r.instant_per_adult) +
        '</td><td class="num">' + pct(r.share_of_income, 2) + '</td><td class="num">' + r.retailers_per_10k.toFixed(1) + '</td><td class="num">' +
        r.liquor_per_10k.toFixed(1) + '</td><td class="num">' + r.tracts.toLocaleString("en-US") + "</td></tr>";
    }).join("");
    $("who-table").innerHTML = '<table><caption>' + esc(w.label) + ": census tracts grouped so each fifth holds the same number of adults</caption><thead><tr><th>Neighbourhoods</th>" +
      '<th class="num">Poverty rate</th><th class="num">Sales per adult</th><th class="num">Draw games</th><th class="num">Scratch-offs</th>' +
      '<th class="num">Share of income</th><th class="num">Lottery retailers per 10k adults</th><th class="num">Liquor stores per 10k adults</th><th class="num">Tracts</th></tr></thead><tbody>' + rows + "</tbody></table>";
    var o = S.overlap;
    $("who-note").textContent = "Per adult, the poorest fifth buys " + w.ratio_top_to_bottom.toFixed(2) + "× as much as the richest fifth, out of much smaller incomes. " +
      "Lottery retailers are denser in poorer areas (" + q[4].retailers_per_10k.toFixed(1) + " vs " + q[0].retailers_per_10k.toFixed(1) +
      " per 10,000 adults); liquor stores are not (" + q[4].liquor_per_10k.toFixed(1) + " vs " + q[0].liquor_per_10k.toFixed(1) + "). " +
      pct(o.any_alcohol, 0) + " of lottery retailers stand within " + o.radius_m + " m of an off-premises alcohol licence (mostly delis and groceries selling beer); " +
      pct(o.liquor_store, 0) + " are at or next to a liquor store.";
  }

  // ------------------------------------------------------------------ NYC map
  var METRICS = {
    spa: { label: "Lottery sales per adult", fmt: function (v) { return usd(v); }, get: function (p) { return p.spa; } },
    share: { label: "Lottery retailers per 10,000 adults", fmt: function (v) { return v.toFixed(1); },
             get: function (p) { return p.ad >= 200 ? p.nr / p.ad * 1e4 : null; } },
    pov: { label: "Poverty rate", fmt: function (v) { return pct(v, 0); }, get: function (p) { return p.pov; } },
    inc: { label: "Median household income", fmt: function (v) { return usd(v); }, get: function (p) { return p.inc; } },
    home: { label: "Median home value (owner estimate)", fmt: function (v) { return usd(v); }, get: function (p) { return p.home; } }
  };
  // On a phone the retailer dots would hide the colours, so they start switched off there.
  var mapState = { metric: "spa", retailers: !(root.matchMedia && root.matchMedia("(max-width: 600px)").matches),
                   liquor: false, districts: true, selected: null };

  function loadMap() {
    if (mapData) return Promise.resolve(mapData);
    return Promise.all([getJSON("nyc_tracts.geojson"), getJSON("nyc_school_districts.geojson"), getJSON("nyc_points.json")])
      .then(function (r) { mapData = { tracts: r[0], csd: r[1], points: r[2] }; return mapData; });
  }

  function drawMap() {
    var el = $("nyc-map");
    if (!hasD3()) { el.innerHTML = '<p class="fineprint">Map unavailable: the charting library did not load.</p>'; return; }
    var w = Math.max(300, el.clientWidth), h = Math.round(Math.min(720, w * 0.95));
    el.innerHTML = "";
    el.style.height = h + "px";
    var proj = d3.geoMercator().fitSize([w, h], mapData.tracts);
    var path = d3.geoPath(proj);
    var m = METRICS[mapState.metric];
    var vals = mapData.tracts.features.map(function (f) { return m.get(f.properties); }).filter(function (v) { return v != null && isFinite(v); });
    // Many tracts have no lottery retailer at all: give exact zeros their own class so the
    // five colour classes split the tracts that do have a value.
    var zeros = vals.filter(function (v) { return v === 0; }).length, ZERO = "#eef2f7";
    var pos = zeros > vals.length * 0.05 ? vals.filter(function (v) { return v > 0; }) : vals;
    var quant = d3.scaleQuantile().domain(pos).range(["#dbe9fb", "#b7d3f6", "#7fb0ec", "#3e85d8", "#1c5cab"]);
    var color = function (v) { return (pos !== vals && v === 0) ? ZERO : quant(v); };
    var svg = d3.select(el).append("svg").attr("width", w).attr("height", h).attr("class", "nycmap")
      .attr("role", "img").attr("aria-label", "Map of New York City census tracts coloured by " + m.label + ". Data table above.");
    svg.append("g").selectAll("path").data(mapData.tracts.features).enter().append("path")
      .attr("class", "tract").attr("d", path)
      .attr("fill", function (f) { var v = m.get(f.properties); return v == null || !isFinite(v) ? "var(--map-none)" : color(v); })
      .on("mousemove", function (e, f) {
        var v = m.get(f.properties);
        Charts.showTip(e, "<strong>" + esc(f.properties.b) + ", tract " + esc(f.properties.n) + "</strong><br>" + esc(m.label) + ": " + esc(v == null ? "n/a" : m.fmt(v)));
      })
      .on("mouseleave", Charts.hideTip)
      .on("click", function (e, f) { mapState.selected = f.properties.id; showTract(f.properties); svg.selectAll("path.tract").classed("sel", function (g) { return g.properties.id === mapState.selected; }); })
      .classed("sel", function (f) { return f.properties.id === mapState.selected; });
    if (mapState.districts) {
      var dg = svg.append("g").attr("class", "csd");
      dg.selectAll("path").data(mapData.csd.features).enter().append("path").attr("d", path);
      dg.selectAll("text").data(mapData.csd.features).enter().append("text")
        .attr("transform", function (f) { var c = path.centroid(f); return "translate(" + c[0] + "," + c[1] + ")"; })
        .text(function (f) { return f.properties.district; });
    }
    // dots on a canvas above the SVG (thousands of points), clicks pass through to the tracts
    var cv = d3.select(el).append("canvas").attr("class", "dots").node();
    var dpr = window.devicePixelRatio || 1;
    cv.width = w * dpr; cv.height = h * dpr; cv.style.width = w + "px"; cv.style.height = h + "px";
    var ctx = cv.getContext("2d");
    ctx.scale(dpr, dpr);
    var cs = getComputedStyle(document.documentElement);
    function dots(list, fill, rfn) {
      ctx.fillStyle = fill;
      ctx.globalAlpha = 0.75;
      list.forEach(function (p) { var xy = proj([p[0], p[1]]); ctx.beginPath(); ctx.arc(xy[0], xy[1], rfn(p), 0, 6.2832); ctx.fill(); });
    }
    var k = w < 520 ? 0.7 : 1;
    if (mapState.retailers) dots(mapData.points.retailers, cs.getPropertyValue("--series-2").trim() || "#eb6834",
      function (p) { return k * Math.max(0.8, Math.min(4, Math.sqrt(p[2] / 2e5))); });
    if (mapState.liquor) dots(mapData.points.liquor_stores, cs.getPropertyValue("--series-3").trim() || "#1baf7a", function () { return k * 1.8; });
    // legend
    var q = quant.quantiles(), lo = d3.min(pos), hi = d3.max(pos);
    var edges = [lo].concat(q).concat([hi]);
    $("nyc-legend").innerHTML = '<span class="leg-title">' + esc(m.label) + "</span>" +
      (pos !== vals ? '<span><i class="swatch" style="background:' + ZERO + '"></i>' + esc(m.fmt(0)) + " (" + zeros + " tracts)</span>" : "") +
      quant.range().map(function (c, i) {
        return '<span><i class="swatch" style="background:' + c + '"></i>' + esc(m.fmt(edges[i])) + "–" + esc(m.fmt(edges[i + 1])) + "</span>";
      }).join("") + '<span><i class="swatch" style="background:var(--map-none)"></i>no estimate</span>' +
      (mapState.retailers ? '<span><i class="dot" style="background:var(--series-2)"></i>lottery retailer (size = sales)</span>' : "") +
      (mapState.liquor ? '<span><i class="dot" style="background:var(--series-3)"></i>liquor or wine store</span>' : "");
  }

  function showTract(p) {
    var rows = [["Adults", p.ad == null ? "n/a" : p.ad.toLocaleString("en-US")], ["Poverty rate", pct(p.pov, 1)],
      ["Median household income", usd(p.inc)], ["Median home value", usd(p.home)],
      ["Lottery retailers", String(p.nr)], ["Liquor and wine stores", String(p.nl)],
      ["Lottery sales, last 12 months", usd(p.s)], ["…draw games", usd(p.dr)], ["…scratch-off packs settled", usd(p.ig)],
      ["Sales per adult", p.spa == null ? "n/a (too few residents)" : usd(p.spa)]];
    $("tract-info").innerHTML = "<h4>" + esc(p.b) + ", census tract " + esc(p.n) + '</h4><dl class="kv">' +
      rows.map(function (r) { return "<dt>" + esc(r[0]) + "</dt><dd>" + esc(r[1]) + "</dd>"; }).join("") +
      '</dl><p class="fineprint">Sales are counted where tickets are sold, so business districts (Midtown, downtown Brooklyn, airports) show high sales per resident.</p>';
  }

  function setupMap() {
    var sel = $("map-metric");
    sel.innerHTML = Object.keys(METRICS).map(function (k) { return '<option value="' + k + '">' + esc(METRICS[k].label) + "</option>"; }).join("");
    sel.value = mapState.metric;
    sel.addEventListener("change", function () { mapState.metric = sel.value; drawMap(); });
    ["retailers", "liquor", "districts"].forEach(function (k) {
      var cb = $("map-" + k);
      cb.checked = mapState[k];
      cb.addEventListener("change", function () { mapState[k] = cb.checked; drawMap(); });
    });
    var el = $("nyc-map");
    el.innerHTML = '<p class="fineprint">Loading map…</p>';
    var start = function () {
      loadMap().then(function () { drawMap(); var last = el.clientWidth;
        window.addEventListener("resize", function () { if (el.clientWidth !== last) { last = el.clientWidth; drawMap(); } }); })
        .catch(function () { el.innerHTML = '<p class="fineprint">Map data could not be loaded.</p>'; });
    };
    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) { io.disconnect(); start(); } }, { rootMargin: "400px" });
      io.observe(el);
    } else start();
  }

  // ------------------------------------------------------------------ audit
  function renderAudit() {
    var a = S.audit, sh = S.aid_share;
    if (hasD3()) {
      Charts.lines($("audit-chart"), [
        { name: "All other formula aid", points: a.series.map(function (r) { return { x: new Date(r.year, 6, 1), y: r.other_aid / 1e9, label: r.year + "–" + String(r.year + 1).slice(2) }; }) },
        { name: "Lottery aid to education", points: a.series.map(function (r) { return { x: new Date(r.year, 6, 1), y: r.lottery_aid / 1e9, label: r.year + "–" + String(r.year + 1).slice(2) }; }) }
      ], { ariaLabel: "State school aid by school year, lottery and other, in billions of dollars",
           yFormat: function (v) { return "$" + v + "B"; }, tipValue: function (v) { return "$" + v.toFixed(2) + " billion"; } });
    } else $("audit-chart").innerHTML = '<p class="fineprint">Chart unavailable: the charting library did not load.</p>';
    var f = a.first, l = a.last;
    $("audit-lead").textContent = "Lottery aid grew from " + bn(f.lottery_aid) + " in " + f.year + "–" + String(f.year + 1).slice(2) + " to " + bn(l.lottery_aid) +
      " in " + l.year + "–" + String(l.year + 1).slice(2) + ", but its share of formula school aid fell from " + pct(f.share) + " to " + pct(l.share) + ".";
    $("fell-table").innerHTML = "<table><caption>Every year lottery aid fell</caption><thead><tr><th>School year</th>" +
      '<th class="num">Lottery aid</th><th class="num">All other aid</th><th class="num">Total</th></tr></thead><tbody>' +
      a.lottery_fell.map(function (d) {
        function s(x) { return (x >= 0 ? "+" : "−") + mn(Math.abs(x)).replace("$", "$"); }
        return "<tr><td>" + d.year + "–" + String(d.year + 1).slice(2) + '</td><td class="num">' + s(d.d_lottery) + '</td><td class="num">' + s(d.d_other) +
          '</td><td class="num">' + s(d.d_total) + "</td></tr>";
      }).join("") + "</tbody></table>";
    var fit = a.offset_fit;
    $("audit-fit").textContent = "Across the " + fit.n + " consecutive pairs of years, each extra $1 of lottery aid came with " +
      (fit.slope < 0 ? "$" + Math.abs(fit.slope).toFixed(2) + " less" : "$" + fit.slope.toFixed(2) + " more") +
      " of other aid (95% interval " + fit.slope_ci95[0].toFixed(2) + " to " + fit.slope_ci95[1].toFixed(2) +
      "). Pure substitution would be −1, pure addition 0. The interval includes both, so the year-to-year data alone cannot settle it.";
    var qq = sh.quantiles;
    $("share-note").textContent = "In " + sh.year + "–" + String(sh.year + 1).slice(2) + ", lottery aid was " + pct(sh.statewide_share) + " of formula aid statewide. " +
      "For half of all districts it was between " + pct(qq["0.25"]) + " and " + pct(qq["0.75"]) + ": lottery money arrives as a slice of the same formula aid, not as a separate grant. " +
      "(" + sh.n + " districts matched; " + pct(sh.matched_aid_share) + " of lottery aid dollars.)";
    if (hasD3()) {
      Charts.histogram($("share-hist"), { counts: sh.hist, x0: 0, binWidth: 0.01, xmin: 0, xmax: 0.3, fmt: d3.format(".0%"),
        xLabel: "lottery aid as a share of the district's formula aid", unit: "districts",
        marker: sh.statewide_share, markerLabel: "statewide " + pct(sh.statewide_share) },
        { ariaLabel: "Number of school districts by lottery aid as a share of formula aid" });
    }
  }

  // ------------------------------------------------------------------ flow scatter
  function renderFlow() {
    var F = S.flow, el = $("flow-chart");
    var label = ["Richest fifth", "2nd", "Middle", "4th", "Poorest fifth"];
    $("flow-table").innerHTML = "<table><caption>School districts outside New York City, grouped by poverty, each fifth holding the same number of adults (" + F.year + "–" + String(F.year + 1).slice(2) +
      " aid)</caption><thead><tr><th>Districts</th><th class=\"num\">Poverty</th><th class=\"num\">Ticket sales per adult</th><th class=\"num\">Lottery aid per adult</th><th class=\"num\">Aid per $1 of education money raised</th><th class=\"num\">Districts</th></tr></thead><tbody>" +
      F.quintiles.map(function (r, i) {
        return "<tr><td>" + label[i] + '</td><td class="num">' + pct(r.poverty_rate, 1) + '</td><td class="num">' + usd(r.sales_per_adult) +
          '</td><td class="num">' + usd(r.aid_per_adult) + '</td><td class="num">' + usd(r.aid_per_edu_dollar, 2) + '</td><td class="num">' + r.districts + "</td></tr>";
      }).join("") + "</tbody></table>";
    var n = F.nyc;
    if (n) $("flow-nyc").textContent = "New York City is one school district for state aid. It has " + pct(n.share_of_adults) + " of the state's adults, makes " +
      pct(n.share_of_sales) + " of lottery ticket sales, and receives " + pct(n.share_of_aid) + " of lottery aid.";
    if (!hasD3()) { el.innerHTML = '<p class="fineprint">Chart unavailable: the charting library did not load.</p>'; return; }
    var pts = F.districts.filter(function (d) { return d.aid_per_edu_dollar > 0 && d.poverty_rate != null; });
    function draw() {
      var w = Math.max(300, el.clientWidth), h = 340, m = { top: 12, right: 16, bottom: 40, left: 56 };
      el.innerHTML = "";
      var svg = d3.select(el).append("svg").attr("width", w).attr("height", h).attr("role", "img")
        .attr("aria-label", "Scatter plot: each school district's poverty rate against lottery aid received per dollar of education money its ticket sales raised. Table above.");
      var g = svg.append("g").attr("transform", "translate(" + m.left + "," + m.top + ")");
      var iw = w - m.left - m.right, ih = h - m.top - m.bottom;
      var x = d3.scaleLinear().domain([0, Math.min(0.5, d3.max(pts, function (d) { return d.poverty_rate; }) * 1.05)]).range([0, iw]);
      var y = d3.scaleLog().domain([0.1, 50]).range([ih, 0]).clamp(true);
      var rr = d3.scaleSqrt().domain([0, d3.max(pts, function (d) { return d.adults; })]).range([1.5, w < 520 ? 14 : 22]);
      g.append("g").attr("class", "grid").call(d3.axisLeft(y).tickValues([0.25, 0.5, 1, 2, 5, 10, 25]).tickSize(-iw).tickFormat("")).call(function (a) { a.select(".domain").remove(); });
      g.append("g").attr("class", "axis").attr("transform", "translate(0," + ih + ")").call(d3.axisBottom(x).ticks(w < 520 ? 4 : 6).tickFormat(d3.format(".0%")));
      g.append("g").attr("class", "axis").call(d3.axisLeft(y).tickValues([0.25, 0.5, 1, 2, 5, 10, 25]).tickFormat(function (v) { return "$" + v; }));
      g.append("line").attr("class", "ref").attr("x1", 0).attr("x2", iw).attr("y1", y(1)).attr("y2", y(1));
      g.append("text").attr("class", "label muted").attr("x", iw).attr("y", y(1) - 6).attr("text-anchor", "end").text("$1 back per $1 raised");
      g.append("text").attr("class", "label muted").attr("x", iw / 2).attr("y", ih + 34).attr("text-anchor", "middle").text("district poverty rate");
      g.selectAll("circle").data(pts.slice().sort(function (a, b) { return b.adults - a.adults; })).enter().append("circle")
        .attr("cx", function (d) { return x(d.poverty_rate); }).attr("cy", function (d) { return y(d.aid_per_edu_dollar); })
        .attr("r", function (d) { return rr(d.adults); })
        .attr("class", function (d) { return d.geoid === "3620580" ? "pt nyc" : "pt"; })
        .on("mousemove", function (e, d) {
          Charts.showTip(e, "<strong>" + esc(d.name) + "</strong><br>Poverty " + pct(d.poverty_rate, 1) + "<br>Sales per adult " + usd(d.sales_per_adult) +
            "<br>Lottery aid " + usd(d.lottery_aid) + "<br>" + usd(d.aid_per_edu_dollar, 2) + " back per $1 raised");
        })
        .on("mouseleave", Charts.hideTip);
    }
    draw();
    var last = el.clientWidth;
    window.addEventListener("resize", function () { if (el.clientWidth !== last) { last = el.clientWidth; draw(); } });
  }

  function renderSources() {
    var ar = S.annual_report, m = S.meta;
    $("money-sources").innerHTML = "Sources: " +
      '<a href="https://data.ny.gov/d/xyvi-fbb9">Lottery Daily Retailer Sales</a> (' + esc(m.sales_window[0]) + " to " + esc(m.sales_window[1]) + "), " +
      '<a href="https://data.ny.gov/d/9ypc-vjiq">Lottery Aid to Education</a>, ' +
      '<a href="https://data.ny.gov/d/9pb8-dg53">New York State School Aid</a>, ' +
      '<a href="https://data.ny.gov/d/9s3h-dpkz">Liquor Authority active licences</a>, ' +
      '<a href="https://www.census.gov/programs-surveys/acs">' + esc(S.acs_vintage) + "</a>, Census TIGER/Line 2023, " +
      '<a href="https://data.cityofnewyork.us/d/8ugf-3d8u">NYC school districts</a>, and the <a href="' + esc(ar.url) + '">Gaming Commission ' + esc(ar.fiscal_year) + " annual report</a>. " +
      "Everything here is a correlation or an accounting identity, not a measured cause.";
  }

  function init() {
    getJSON("summary.json").catch(function () { return null; }).then(function (s) {
      if (!s) {
        $("money-cards").innerHTML = '<p class="notice">The money data has not been built yet. Run <code>python -m lottery.retail</code> then <code>python -m lottery.money</code>.</p>';
        return;
      }
      S = s;
      // Each part renders on its own, so one failure cannot blank the rest.
      [renderCards, renderSplit, renderWho, renderAudit, renderFlow, renderSources, setupMap].forEach(function (fn) {
        try { fn(); } catch (err) { if (root.console) console.error("money.js " + fn.name + ":", err); }
      });
      document.querySelectorAll("[data-who]").forEach(function (b) {
        b.addEventListener("click", function () {
          whoScope = b.getAttribute("data-who");
          document.querySelectorAll("[data-who]").forEach(function (o) { o.setAttribute("aria-pressed", String(o === b)); });
          renderWho();
        });
      });
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})(this);
