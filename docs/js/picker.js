/* "Number generator" tab (v4): suggests a pick, replays it through real past draws with a
 * virtual wallet, and puts the true odds next to the "odds" you'd read off past draws.
 * The maths is in picks.js; this file is the page. No copy here may claim that a pick
 * changes the chance of winning: it doesn't. */
(function (root) {
  "use strict";

  var P = root.Picks;
  var STRATS = [
    ["random", "Random (like a Quick Pick)"],
    ["uncommon", "Random, no popular patterns"],
    ["hot", "Hot numbers (drawn most)"],
    ["cold", "Cold numbers (drawn least)"],
    ["mine", "My own numbers"]
  ];
  var PERIODS = [["6", "Last 6 months"], ["12", "Last 12 months"], ["60", "Last 5 years"], ["era", "All draws, current rules"]];
  var SHARED = { powerball: true, mega_millions: true, ny_lotto: true, take5: true };  // prizes split between winners
  var BALL = { powerball: "Powerball", mega_millions: "Mega Ball", millionaire_for_life: "Millionaire Ball" };
  var PATTERN = { birthdays: "all 31 or under, like birthdays", run: "a run of consecutive numbers", "evenly-spaced": "evenly spaced",
                  "same-last-digit": "all end in the same digit", "multiples-of-5": "all multiples of 5" };
  var WINDOW = 50;   // draws looked back over in the hot/cold test

  function rand() {
    if (root.crypto && root.crypto.getRandomValues) {
      var b = new Uint32Array(1);
      root.crypto.getRandomValues(b);
      return b[0] / 4294967296;
    }
    return Math.random();
  }
  function monthsBefore(iso, m) {
    var d = new Date(iso + "T00:00:00Z");
    d.setUTCMonth(d.getUTCMonth() - m);
    return d.toISOString().slice(0, 10);
  }
  function spec(e) { return { pool: e.white_pool, drawn: e.white_drawn, special_pool: e.special_pool, bonus: e.bonus }; }
  function usd(x) { return "$" + Number(x).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function n0(x) { return Math.round(x).toLocaleString("en-US"); }

  function tab(el, D) {
    var U = root.NYGames.util, esc = U.esc;
    var gs = P.GAMES.concat(P.SIMPLE_GAMES).filter(function (g) { return D.games[g] && !D.games[g].retired; });
    el.innerHTML = '<p class="muted">Generate a sample pick for current New York draw games. No pick method improves your odds. Compare like-for-like plays in the same game and play type. No tickets are purchased.</p>' +
      '<form class="calc" id="pk-form">' +
      '<label>Game<select id="pk-game">' + gs.map(function (g) { return '<option value="' + g + '">' + esc(D.games[g].label) + "</option>"; }).join("") + "</select></label>" +
      '<label id="pk-spots-l" hidden>Quick Draw spots<select id="pk-spots">' + Array.from({length: 10}, function (_, i) { return '<option' + (i === 4 ? ' selected' : '') + '>' + (i + 1) + '</option>'; }).join('') + '</select></label>' +
      '<label id="pk-strat-l">How to pick<select id="pk-strat">' + STRATS.map(function (s) { return '<option value="' + s[0] + '">' + s[1] + "</option>"; }).join("") + "</select></label>" +
      '<label id="pk-mine-l" hidden>Your numbers<input id="pk-mine" autocomplete="off"></label>' +
      '<label id="pk-sp-l" hidden>Special ball<input id="pk-sp" inputmode="numeric" autocomplete="off"></label>' +
      '<label id="pk-period-l">Play every draw in<select id="pk-period">' + PERIODS.map(function (p, i) { return '<option value="' + p[0] + '"' + (i === 1 ? " selected" : "") + ">" + p[1] + "</option>"; }).join("") + "</select></label>" +
      '<label id="pk-budget-l">Simulated budget ($)<input id="pk-budget" type="number" min="0" max="1000000" step="0.01" value="100" inputmode="decimal"></label>' +
      '<div><button type="submit" class="close" id="pk-go">Suggest numbers</button></div></form>' +
      '<div id="pk-ticket" aria-live="polite"></div><div id="pk-wallet"></div><div class="chart" id="pk-chart"></div><div id="pk-odds"></div><div id="pk-test"></div>';
    var q = function (c) { return el.querySelector(c); };
    var ticket = null, ticketKey = null, attempt = 0;

    function setup() {
      var g = q("#pk-game").value, e = U.era(D, g), simple = P.SIMPLE_GAMES.indexOf(g) >= 0;
      var mine = !simple && q("#pk-strat").value === "mine";
      ["strat", "period", "budget"].forEach(function (id) { q("#pk-" + id + "-l").hidden = simple; });
      q("#pk-spots-l").hidden = g !== "quick_draw";
      q("#pk-mine-l").hidden = !mine;
      q("#pk-sp-l").hidden = !(mine && e.special_pool && !e.bonus);
      q("#pk-mine").placeholder = e.white_drawn + " numbers from 1–" + e.white_pool;
      q("#pk-mine-l").firstChild.textContent = "Your numbers (" + e.white_drawn + " from 1–" + e.white_pool + ")";
      q("#pk-sp").placeholder = e.special_pool ? "1–" + e.special_pool : "";
      q("#pk-go").textContent = mine ? "Replay my numbers" : "Suggest numbers";
      q("#pk-budget").disabled = simple;
    }

    function load(g) {
      var idx = D.draws && D.draws.games[g];
      if (!idx || !idx.available) return Promise.resolve([]);
      return Promise.all(idx.files.map(function (f) { return U.loadFile(f.file); }))
        .then(function (parts) { return [].concat.apply([], parts.map(function (p) { return p.rows; })); });
    }

    function showSimple(g) {
      var e = U.era(D, g), pick = P.simplePick(g, e, +q("#pk-spots").value, rand);
      var example = pick.digits !== undefined ? pick.digits : pick.numbers.join(" · ");
      q("#pk-ticket").innerHTML = '<h3>Sample pick</h3><p class="pk-balls"><strong>' + esc(example) + "</strong></p><p>" +
        (pick.digits !== undefined ? "Straight (exact order), including any leading zero. Chance of an exact match: " :
          "Chance all selected numbers match in one draw: ") + "<strong>" + U.oneIn(pick.oneIn) +
        "</strong>. Every pick of this type has the same chance.</p><p>Historical wallet replay isn’t available for this game here.</p>";
    }

    function run(fresh) {
      var token = ++attempt;
      clear();
      var g = q("#pk-game").value;
      if (P.SIMPLE_GAMES.indexOf(g) >= 0) { showSimple(g); return; }
      var target = q("#pk-ticket");
      var strat = q("#pk-strat").value, period = q("#pk-period").value;
      var G = D.games[g], e = U.era(D, g), S = spec(e), O = G.odds[G.current_era];
      var amount = q("#pk-budget");
      if (amount.value === "" || !amount.validity.valid) {
        target.innerHTML = '<p class="notice">Enter a simulated budget from $0 to $1,000,000, in dollars and cents.</p>';
        return;
      }
      var budget = Number(amount.value);
      q("#pk-ticket").innerHTML = '<p class="muted">Loading draws…</p>';
      load(g).then(function (rows) {
        if (token !== attempt || target !== q("#pk-ticket")) return;
        var draws = P.fromRows(rows, e.first_draw);
        if (!draws.length) { q("#pk-ticket").innerHTML = '<p class="notice">No draws on file for the current rules.</p>'; return; }
        var last = draws[draws.length - 1].date;
        var start = period === "era" ? e.first_draw : monthsBefore(last, +period);
        var history = draws.filter(function (d) { return d.date <= start && period !== "era"; });
        var play = draws.filter(function (d) { return period === "era" ? true : d.date > start; });
        if (start < e.first_draw) start = e.first_draw;

        var key = [g, strat, period].join("|");
        if (strat === "mine") {
          if (!q("#pk-mine").value.trim()) { q("#pk-ticket").innerHTML = '<p class="muted">Type your numbers above, then press Replay my numbers.</p>'; clear(); return; }
          var t = parseMine(g, q("#pk-mine").value, q("#pk-sp").value, e);
          if (t.error) { q("#pk-ticket").innerHTML = '<div class="notice"><strong>Not a valid ' + esc(G.label) + " pick:</strong> " + t.error + "</div>"; clear(); return; }
          ticket = t; ticketKey = key;
        } else if (fresh || !ticket || ticketKey !== key) {
          ticket = P.suggest(S, strat, history, rand); ticketKey = key;
        }

        q("#pk-ticket").innerHTML = ticketHtml(g, G, e, O, ticket, strat, history, start);
        var mult = P.meanMultiplier(O.multiplier);
        var r = P.replay(ticket, play, S, O.tiers, { price: e.price, budget: budget, multiplier: mult });
        q("#pk-wallet").innerHTML = walletHtml(g, G, e, O, r, play, budget, mult);
        chart(q("#pk-chart"), r);
        q("#pk-odds").innerHTML = oddsHtml(g, e, ticket, history, start);
        q("#pk-test").innerHTML = testHtml(G, S, draws);
      }).catch(function (err) {
        if (token !== attempt || target !== q("#pk-ticket")) return;
        q("#pk-ticket").innerHTML = '<p class="notice">Could not load the draws (' + esc(err.message) + ").</p>";
      });
    }
    function clear() { ["#pk-wallet", "#pk-chart", "#pk-odds", "#pk-test"].forEach(function (c) { q(c).innerHTML = ""; }); }

    function parseMine(g, mainStr, spStr, e) {
      try {
        var pick = U.dayPick(e, g, mainStr, spStr, "straight");
        return { numbers: pick.nums.sort(function (a, b) { return a - b; }), special: pick.special, strategy: "mine" };
      } catch (error) { return { error: esc(error.message) }; }
    }

    function ticketHtml(g, G, e, O, t, strat, history, start) {
      var balls = "<strong>" + t.numbers.join(" · ") + "</strong>" + (t.special != null ? " + " + (BALL[g] || "special ball") + " <strong>" + t.special + "</strong>" : "");
      var why = {
        random: "Chosen at random by your browser, the same way a Quick Pick is.",
        uncommon: "Chosen at random, then re-drawn if it matched a pattern lots of people play (all birthdays, a run, evenly spaced, the same last digit). " +
          (SHARED[g] ? "That can't make it win more often. It only means that if it does win a shared prize, fewer people are likely to be splitting it."
                     : "This game pays fixed prizes, so for " + esc(G.label) + " it makes no difference at all."),
        hot: "The numbers drawn most often in the " + n0(history.length) + " draws before " + start + ". Past counts don't change the next draw. The test at the bottom checks that on real data.",
        cold: "The numbers drawn least often in the " + n0(history.length) + " draws before " + start + ". \"Due\" numbers aren't a thing: the balls don't remember. The test at the bottom checks that.",
        mine: "Your own numbers."
      }[t.strategy];
      if ((strat === "hot" || strat === "cold") && t.strategy === "random")
        why = "There are no draws under the current rules before this period starts, so there is nothing to count. This is a random pick instead. Choose a shorter period to get a hot or cold pick.";
      var top = O.tiers[0];
      var pats = P.popularPatterns(t.numbers, e.white_pool);
      return "<h3>Your pick</h3><p class=\"pk-balls\">" + balls + "</p><p>" + why + "</p>" +
        "<p>Chance of the top prize in one draw: <strong>" + U.oneIn(top.one_in) + "</strong>. Chance of any prize: " + U.oneIn(O.overall_one_in) +
        ". These are the same for every possible ticket.</p>" +
        (pats.length && strat === "mine" ? '<p class="fineprint">This pick follows a popular pattern (' + pats.map(function (p) { return PATTERN[p]; }).join("; ") + ")" +
          (SHARED[g] ? ", so a shared prize would likely be split more ways." : ". Fixed prizes, so it doesn't matter here.") + "</p>" : "");
    }

    function walletHtml(g, G, e, O, r, play, budget, mult) {
      if (!play.length) return '<p class="notice">No draws in this period.</p>';
      var span = play[0].date + " to " + play[play.length - 1].date;
      var head = "<h3>Virtual wallet</h3><p class=\"muted\">No real money. This replay tests one " + usd(e.price) + " base play per archived " +
        esc(G.label) + " draw, " + span + " (" + n0(play.length) + " available draws). It stops when virtual funds cannot cover the next play.</p>";
      var facts = '<div class="facts">' +
        '<div class="fact">Starting budget<strong>' + usd(budget) + "</strong></div>" +
        '<div class="fact">Simulated plays<strong>' + n0(r.plays) + "</strong></div>" +
        '<div class="fact">Simulated spend<strong>' + usd(r.spent) + "</strong></div>" +
        '<div class="fact">Modeled cash credited<strong>' + usd(r.won) + "</strong></div>" +
        '<div class="fact">Modeled balance<strong>' + usd(r.balance) + "</strong></div>" +
        '<div class="fact">Free plays (not cash)<strong>' + n0(r.freePlays) + "</strong></div></div>";
      if (r.brokeOn) facts += "<p>Stopped on " + r.brokeOn + ": not enough in the budget for the next play.</p>";
      if (r.jackpotOn) facts += "<p>Stopped on " + r.jackpotOn + ": the jackpot matched, but its payout is unavailable. All totals exclude it.</p>";
      var rows = O.tiers.map(function (t) {
        var k = t.white + (t.special == null ? "" : "+" + t.special);
        return [U.matchText(g, t, e), prizeLabel(t, e, mult), n0(r.wins[k] || 0)];
      });
      var notes = ["This is an illustration, not actual historical payouts. Balances are before tax. Free plays aren’t cashed out or replayed. No paid add-ons."];
      if (O.tiers.some(function (t) { return t.prize === "PARIMUTUEL"; })) notes.push("Shared prizes use modeled typical amounts, not the amounts paid on those dates.");
      if (mult !== 1) notes.push("When a play-specific Mega Millions multiplier is unavailable, the model uses the average (" + mult.toFixed(1) + "×).");
      if (e.plays_per_dollar > 1) notes.push("NY Lotto is sold two plays for $1; this model prices one play at $0.50.");
      return head + facts + '<p class="fineprint">' + notes.join(" ") + "</p>" +
        "<details><summary>Prize tiers for the plays simulated</summary>" + U.tbl(["Match", "Modeled prize", "Matches"], rows, [false, true, true]) + "</details>";
    }

    function prizeLabel(t, e, mult) {
      if (t.prize === "JACKPOT") return "Jackpot (varies)";
      var v = P.prizeValue(t, e.price), approx = v.approx;
      var x = v.value;
      if (mult !== 1 && typeof t.prize === "number") { x *= mult; approx = true; }
      return (t.prize === "FREE_PLAY" ? "Free play (not cash)" : (approx ? "≈ " : "") + usd(x));
    }

    function chart(box, r) {
      box.innerHTML = "";
      if (!r.series.length || !root.Charts) return;
      var step = Math.max(1, Math.ceil(r.series.length / 120));
      var pts = r.series.filter(function (p, i) { return i % step === 0 || i === r.series.length - 1; });
      var mk = function (f) { return pts.map(function (p) { return { x: new Date(p.date + "T12:00:00Z"), y: f(p), label: p.date }; }); };
      var series = [{ name: "Modeled balance", points: mk(function (p) { return p.balance; }) }];
      root.Charts.lines(box, series, { ariaLabel: "Simulated cash balance over time",
        yFormat: function (v) { return "$" + root.d3.format(",.0f")(v); }, tipValue: usd });
    }

    function oddsHtml(g, e, t, history, start) {
      if (!history.length) return "<h3>True odds vs. odds from past draws</h3><p class=\"muted\">This period starts when the current rules began, so there are no earlier draws to count. Pick a shorter period to compare.</p>";
      var rows = P.pastVsTrue(t.numbers, history, e.white_pool, e.white_drawn, "white").map(function (x) {
        return [String(x.number), n0(x.count), x.count ? U.oneIn(1 / x.past) : "never", U.oneIn(1 / x.true)];
      });
      if (t.special != null) {
        var s = P.pastVsTrue([t.special], history, e.special_pool, 1, "special")[0];
        rows.push([(BALL[g] || "Special") + " " + s.number, n0(s.count), s.count ? U.oneIn(1 / s.past) : "never", U.oneIn(1 / s.true)]);
      }
      return "<h3>True odds vs. odds from past draws</h3><p class=\"muted\">How often each of your numbers turned up in the " + n0(history.length) +
        " draws before " + start + ", written as if it were the odds, next to the real chance that a draw contains it.</p>" +
        U.tbl(["Number", "Times drawn", "\"Odds\" from past draws", "True odds, every draw"], rows, [false, true, true, true]) +
        "<p>The left column is only a count of what already happened. Every number has the true odds on the right in every draw, " +
        "whatever its history. The gap is luck, and it shrinks as more draws pile up.</p>";
    }

    function testHtml(G, S, draws) {
      if (draws.length < WINDOW + 30) return "";
      var hot = P.walkForward(draws, S, WINDOW, true, rand), cold = P.walkForward(draws, S, WINDOW, false, rand);
      function line(name, r) {
        var z = (r.perDraw - r.expected) / r.se;
        var verdict = Math.abs(z) < 2 ? "within what luck alone produces" : "further from chance than usual, which happens about 1 time in 20 by luck alone";
        return "<li><strong>" + name + ":</strong> " + r.perDraw.toFixed(3) + " of their numbers per draw came up, against " + r.expected.toFixed(3) +
          " expected by chance (" + verdict + ").</li>";
      }
      return "<h3>Do hot or cold numbers work? Tested on " + n0(hot.draws) + " real draws</h3>" +
        "<p class=\"muted\">Before each " + esc(G.label) + " draw under the current rules, take the " + S.drawn + " numbers drawn most often (hot) and least often (cold) in the previous " +
        WINDOW + " draws, then count how many the next draw contained. If past draws predicted anything, one of them would beat chance.</p>" +
        '<ul class="plain">' + line("Hot numbers", hot) + line("Cold numbers", cold) + "</ul>" +
        '<p class="fineprint">Chance alone: ' + S.drawn + " × " + S.drawn + " ÷ " + S.pool + " = " + hot.expected.toFixed(3) +
        " matches per draw. \"Within luck\" means within two standard errors (±" + (2 * hot.se).toFixed(3) + "). Ties between equal counts are broken at random, so the figures move slightly each time.</p>";
    }

    q("#pk-game").addEventListener("change", function () {
      setup();
      if (P.SIMPLE_GAMES.indexOf(q("#pk-game").value) < 0) run(true);
      else { attempt++; clear(); q("#pk-ticket").replaceChildren(); }
    });
    q("#pk-spots").addEventListener("change", function () { q("#pk-ticket").replaceChildren(); });
    q("#pk-strat").addEventListener("change", function () { setup(); run(true); });
    q("#pk-period").addEventListener("change", function () { run(false); });
    q("#pk-budget").addEventListener("change", function () { run(false); });
    q("#pk-form").addEventListener("submit", function (event) { event.preventDefault(); run(true); });
    setup();
  }

  root.Picker = { tab: tab };
})(this);
