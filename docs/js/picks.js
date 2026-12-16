/* Number generator engine (v4): suggested picks, a virtual-wallet replay over real past
 * draws, and the true odds next to the "odds" counted from past draws.
 * Pure functions only (no DOM), so Node can test them.
 *
 * Honesty rule that replaced "never suggest numbers" (PLAN.md, v4): the site may suggest
 * picks, but it never claims a pick changes the chance of winning. Every combination has
 * the same odds; a less-popular pick only changes how often a shared prize is split. */
(function (root) {
  "use strict";

  // Games the generator covers: pick-k-numbers games with a current rules era.
  var GAMES = ["powerball", "mega_millions", "ny_lotto", "take5", "millionaire_for_life"];
  var SIMPLE_GAMES = ["ny_numbers", "win4", "pick10", "quick_draw"];

  function choose(n, k) {
    var r = 1;
    for (var j = 1; j <= k; j++) r = r * (n - j + 1) / j;
    return Math.round(r);
  }

  // Ordered digits repeat and preserve zeros. Keno matches an unordered selection
  // against a larger draw, so the chance of matching all spots is C(20,k)/C(80,k).
  function simplePick(game, era, spots, rand) {
    if (SIMPLE_GAMES.indexOf(game) < 0 || !era) throw new Error("Unsupported game.");
    if (game === "ny_numbers" || game === "win4") {
      var digits = "";
      for (var i = 0; i < era.white_drawn; i++) digits += Math.floor(rand() * era.white_pool);
      return { digits: digits, oneIn: Math.pow(era.white_pool, era.white_drawn) };
    }
    var k = game === "pick10" ? 10 : spots;
    if (!Number.isInteger(k) || k < 1 || k > 10) throw new Error("Select 1 to 10 spots.");
    return { numbers: sample(era.white_pool, k, rand), oneIn: choose(era.white_pool, k) / choose(era.white_drawn, k) };
  }

  /* Seeded PRNG for tests and reproducible runs (mulberry32). Returns floats in [0, 1). */
  function seeded(seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function asc(a, b) { return a - b; }

  /* k distinct numbers from 1..pool, sorted; every set equally likely. */
  function sample(pool, k, rand) {
    var bag = [];
    for (var i = 1; i <= pool; i++) bag.push(i);
    for (var j = 0; j < k; j++) {               // partial Fisher-Yates
      var r = j + Math.floor(rand() * (pool - j));
      var t = bag[j]; bag[j] = bag[r]; bag[r] = t;
    }
    return bag.slice(0, k).sort(asc);
  }

  /* Patterns many players use (same rules as the number checker's warnings). */
  function popularPatterns(nums, pool) {
    var s = nums.slice().sort(asc), out = [];
    if (pool > 31 && s.length >= 3 && s[s.length - 1] <= 31) out.push("birthdays");
    var run = 1, best = 1;
    for (var i = 1; i < s.length; i++) { run = s[i] === s[i - 1] + 1 ? run + 1 : 1; best = Math.max(best, run); }
    if (best >= 3) out.push("run");
    if (s.length >= 4) {
      var d = s[1] - s[0];
      if (d > 1 && s.every(function (x, j) { return j === 0 || x - s[j - 1] === d; })) out.push("evenly-spaced");
    }
    if (s.length >= 3 && s.every(function (x) { return x % 10 === s[0] % 10; })) out.push("same-last-digit");
    if (s.length >= 3 && s.every(function (x) { return x % 5 === 0; })) out.push("multiples-of-5");
    return out;
  }

  /* How many of the given draws contain each number. counts[n-1] is for number n. */
  function ballCounts(draws, pool, which) {
    var c = new Array(pool).fill(0);
    draws.forEach(function (d) {
      if (which === "special") { if (d.special >= 1 && d.special <= pool) c[d.special - 1]++; }
      else d.numbers.forEach(function (n) { if (n >= 1 && n <= pool) c[n - 1]++; });
    });
    return c;
  }

  /* The k numbers with the highest (hot) or lowest (cold) counts; ties broken at random. */
  function extremes(counts, k, hot, rand) {
    var idx = counts.map(function (c, i) { return { n: i + 1, c: c, r: rand() }; });
    idx.sort(function (a, b) { return hot ? (b.c - a.c) || (a.r - b.r) : (a.c - b.c) || (a.r - b.r); });
    return idx.slice(0, k).map(function (x) { return x.n; }).sort(asc);
  }

  /* spec: {pool, drawn, special_pool (0/null if none or bonus), bonus}.
   * strategy: "random" | "uncommon" | "hot" | "cold". history: draws known before play starts.
   * Returns {numbers, special, strategy}. */
  function suggest(spec, strategy, history, rand) {
    var sp = spec.special_pool && !spec.bonus ? spec.special_pool : 0;
    var nums, special = null;
    if ((strategy === "hot" || strategy === "cold") && history && history.length) {
      nums = extremes(ballCounts(history, spec.pool, "white"), spec.drawn, strategy === "hot", rand);
      if (sp) special = extremes(ballCounts(history, sp, "special"), 1, strategy === "hot", rand)[0];
    } else {
      if (strategy === "hot" || strategy === "cold") strategy = "random";   // no history to count
      for (var tries = 0; tries < 1000; tries++) {
        nums = sample(spec.pool, spec.drawn, rand);
        if (strategy !== "uncommon" || !popularPatterns(nums, spec.pool).length) break;
      }
      if (sp) special = sample(sp, 1, rand)[0];
    }
    return { numbers: nums, special: special, strategy: strategy };
  }

  /* Matches between a ticket and one draw. For bonus-ball games (NY Lotto) the bonus counts
   * as matched when it is one of the ticket's numbers. */
  function match(ticket, draw, spec) {
    var w = 0;
    ticket.numbers.forEach(function (n) { if (draw.numbers.indexOf(n) >= 0) w++; });
    var s = 0;
    if (spec.bonus) s = ticket.numbers.indexOf(draw.special) >= 0 ? 1 : 0;
    else if (spec.special_pool) s = ticket.special === draw.special ? 1 : 0;
    return { white: w, special: s };
  }

  function tierFor(tiers, m) {
    for (var i = 0; i < tiers.length; i++) {
      var t = tiers[i];
      if (t.white === m.white && (t.special == null || t.special === m.special)) return t;
    }
    return null;
  }

  /* Dollar value of a tier for one play. {value, approx, jackpot}. A jackpot's size changes
   * every draw and isn't in the data, so it is flagged rather than given a made-up amount. */
  function prizeValue(t, price) {
    if (t.prize === "JACKPOT") return { value: 0, approx: false, jackpot: true };
    if (t.prize === "FREE_PLAY") return { value: 0, approx: false, jackpot: false, freePlay: true };
    if (t.prize === "PARIMUTUEL") {
      if (t.typical_prize != null) return { value: t.typical_prize, approx: true, jackpot: false };
      var m = /~\$([\d,]+)/.exec(t.label || "");
      return { value: m ? Number(m[1].replace(/,/g, "")) : 0, approx: true, jackpot: false };
    }
    return { value: Number(t.prize), approx: !!(t.label && /varies|valued|~/.test(t.label)), jackpot: false };
  }

  /* Average of a built-in multiplier's distribution [[factor, probability], ...]; 1 if none. */
  function meanMultiplier(dist) {
    if (!dist || !dist.length) return 1;
    return dist.reduce(function (s, fq) { return s + fq[0] * fq[1]; }, 0);
  }

  /* Play one ticket in every draw (sorted oldest first) with a virtual wallet.
   * opts: {price, budget (null = unlimited), multiplier (built-in multiplier's average,
   * used for non-jackpot fixed prizes when the draw doesn't record its own)}. Winnings go back into the wallet.
   * Returns totals, wins by tier, the date the wallet couldn't buy another play, and a
   * balance series. */
  function replay(ticket, draws, spec, tiers, opts) {
    var price = opts.price, mult = opts.multiplier || 1, budget = opts.budget == null ? null : Number(opts.budget);
    var balance = budget == null ? 0 : budget, spent = 0, won = 0, plays = 0, jackpots = 0, approx = false;
    var wins = {}, best = null, brokeOn = null, jackpotOn = null, freePlays = 0, series = [];
    for (var i = 0; i < draws.length; i++) {
      var d = draws[i];
      if (budget != null && balance + 1e-9 < price) { brokeOn = d.date; break; }
      balance -= price; spent += price; plays++;
      var t = tierFor(tiers, match(ticket, d, spec));
      if (t) {
        var v = prizeValue(t, price), key = t.white + (t.special == null ? "" : "+" + t.special);
        wins[key] = (wins[key] || 0) + 1;
        if (v.jackpot) { jackpots++; jackpotOn = d.date; }
        if (v.freePlay) freePlays++;
        if (mult !== 1 && !v.jackpot && typeof t.prize === "number") {
          if (d.multiplier) v.value *= d.multiplier;
          else { v.value *= mult; v.approx = true; }
        }
        if (v.approx) approx = true;
        balance += v.value; won += v.value;
        if (!best || v.value > best.value) best = { value: v.value, date: d.date, tier: key, jackpot: v.jackpot };
      }
      series.push({ date: d.date, balance: balance, spent: spent, won: won });
      if (jackpotOn) break; // no invented amount to fund later plays
    }
    return { plays: plays, spent: spent, won: won, net: won - spent, perDollar: spent ? won / spent : null,
             wins: wins, jackpots: jackpots, jackpotOn: jackpotOn, freePlays: freePlays, best: best, approx: approx, brokeOn: brokeOn,
             balance: balance, series: series };
  }

  /* The "imaginary odds": share of past draws that contained each number, next to the true
   * chance that any one draw contains it (drawn / pool). */
  function pastVsTrue(nums, history, pool, drawn, which) {
    var c = ballCounts(history, pool, which), n = history.length;
    var trueP = which === "special" ? 1 / pool : drawn / pool;
    return nums.map(function (x) { return { number: x, count: c[x - 1], past: n ? c[x - 1] / n : null, true: trueP }; });
  }

  /* Walk-forward test of "play the hot (or cold) numbers": before each draw, take the
   * numbers drawn most (least) often in the previous `window` draws, then count how many
   * of them the next draw contains. Chance alone gives drawn * drawn / pool per draw. */
  function walkForward(draws, spec, window, hot, rand) {
    var total = 0, n = 0;
    var c = new Array(spec.pool).fill(0);
    for (var i = 0; i < draws.length; i++) {
      if (i >= window) {
        var pick = extremes(c, spec.drawn, hot, rand);
        pick.forEach(function (x) { if (draws[i].numbers.indexOf(x) >= 0) total++; });
        n++;
        draws[i - window].numbers.forEach(function (x) { c[x - 1]--; });
      }
      draws[i].numbers.forEach(function (x) { c[x - 1]++; });
    }
    var expected = spec.drawn * spec.drawn / spec.pool;
    // Under fair draws the matches per draw are hypergeometric; its variance gives the
    // standard error of the average, so the page can say whether the gap is just luck.
    var N = spec.pool, K = spec.drawn;
    var variance = K * (K / N) * ((N - K) / N) * ((N - K) / (N - 1));
    return { draws: n, matches: total, perDraw: n ? total / n : null, expected: expected,
             se: n ? Math.sqrt(variance / n) : null };
  }

  /* Draw-file rows [date, time, numbers, special, ...] to {date, time, numbers, special},
   * restricted to dates on or after `from` (the current rules era), oldest first. */
  function fromRows(rows, from, to) {
    return rows.filter(function (r) { return r[0] >= from && (!to || r[0] <= to) && Array.isArray(r[2]); })
      .map(function (r) { return { date: r[0], time: r[1], numbers: r[2], special: r[3], multiplier: r[4] }; })
      .sort(function (a, b) { return a.date < b.date ? -1 : a.date > b.date ? 1 : (a.time === "midday" ? -1 : b.time === "midday" ? 1 : 0); });
  }

  var api = { GAMES: GAMES, SIMPLE_GAMES: SIMPLE_GAMES, simplePick: simplePick, seeded: seeded, sample: sample, popularPatterns: popularPatterns, ballCounts: ballCounts,
              extremes: extremes, suggest: suggest, match: match, tierFor: tierFor, prizeValue: prizeValue, meanMultiplier: meanMultiplier,
              replay: replay, pastVsTrue: pastVsTrue, walkForward: walkForward, fromRows: fromRows };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.Picks = api;
})(this);
