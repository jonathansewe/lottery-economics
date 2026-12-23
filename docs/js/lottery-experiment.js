(function (root) {
"use strict";
const N=2635, TRAIN=2431, DEV=105, LAST="2026-12-12";
function split(rows) {
  const dates=rows.filter(r=>r[0]<=LAST).sort((a,b)=>a[0].localeCompare(b[0]));
  if(dates.length!==N || dates[0][0]!=="2001-09-12" || dates.at(-1)[0]!==LAST ||
     new Set(dates.map(r=>r[0])).size!==N || dates.some(r=>!Array.isArray(r[2]) || r[2].length!==6 || new Set(r[2]).size!==6 || r[2].some(n=>!Number.isInteger(n)||n<1||n>59))) throw Error("Pinned archive unavailable or changed");
  return [dates.slice(0,TRAIN),dates.slice(TRAIN,TRAIN+DEV),dates.slice(TRAIN+DEV)];
}
function random(rng=Math.random) {
  const a=Array.from({length:59},(_,i)=>i+1);
  for(let i=0;i<6;i++){const j=i+Math.floor(rng()*(59-i));[a[i],a[j]]=[a[j],a[i]];}
  return a.slice(0,6).sort((a,b)=>a-b);
}
function history(rows) {
  const w=Array.from({length:60},()=>Array(60).fill(0));
  for(const r of rows) for(const a of r[2]) for(const b of r[2]) if(a!==b)w[a][b]++;
  let seed=[1,2];
  for(let a=1;a<59;a++)for(let b=a+1;b<=59;b++)if(w[a][b]>w[seed[0]][seed[1]])seed=[a,b];
  const pick=seed.slice();
  while(pick.length<6){let best=0,weight=-1;for(let n=1;n<=59;n++)if(!pick.includes(n)){
    const q=pick.reduce((acc,x)=>acc+w[x][n],0);if(q>weight){best=n;weight=q;}
  }pick.push(best);}
  return {pick:pick.sort((a,b)=>a-b),seed,count:w[seed[0]][seed[1]]};
}
function score(pick, rows){const counts=Array(7).fill(0);for(const r of rows)counts[r[2].filter(n=>pick.includes(n)).length]++;return counts;}
function fixedRandom() {
  let seed = 20261212;
  return random(() => {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
  });
}
function matches(pick, row) { return row[2].filter(n => pick.includes(n)).length; }
function compare(randomPick, historicPick, rows) {
  const pairs = rows.map(row => [matches(randomPick, row), matches(historicPick, row)]);
  const randomTotal = pairs.reduce((sum, p) => sum + p[0], 0);
  const historyTotal = pairs.reduce((sum, p) => sum + p[1], 0);
  const mean = (historyTotal - randomTotal) / pairs.length;
  const spread = Math.sqrt(pairs.reduce((sum, p) => sum + (p[1] - p[0] - mean) ** 2, 0) / (pairs.length - 1));
  const width = 1.96 * spread / Math.sqrt(pairs.length);
  return {randomTotal, historyTotal, mean, lower: mean - width, upper: mean + width};
}
function freshHistory(rows, rng = Math.random) {
  if (!rows.length) throw Error("Training unavailable");
  const observed = rows[Math.floor(rng() * rows.length)][2].slice();
  for (let i = 0; i < 2; i++) {
    const k = i + Math.floor(rng() * (observed.length - i));
    [observed[i], observed[k]] = [observed[k], observed[i]];
  }
  const pick = observed.slice(0,2);
  const pool = Array.from({length:59}, (_,i) => i+1).filter(n => !pick.includes(n));
  for (let i = 0; i < 4; i++) {
    const k = i + Math.floor(rng() * (pool.length-i));
    [pool[i],pool[k]] = [pool[k],pool[i]];
    pick.push(pool[i]);
  }
  return pick.sort((a,b) => a-b);
}
function intervalExplanation(lower, upper) {
  if (lower > 0) return "Both bounds are above zero for this fixed comparison.";
  if (upper < 0) return "Both bounds are below zero for this fixed comparison.";
  return "This range includes zero.";
}
function frozenRows(snapshot) {
  if (snapshot.revision !== "ny-lotto-72406b4-v1" ||
      snapshot.source_commit !== "72406b4a96dc7bacb959f76cc5cf8541f49e188c" ||
      !Array.isArray(snapshot.rows)) throw Error("Fixed benchmark revision unavailable");
  return split(snapshot.rows.map(([day, numbers]) => [day, null, numbers]));
}
if(typeof module==="object"){module.exports={split,random,history,score,fixedRandom,compare,intervalExplanation,frozenRows,freshHistory};return;}
const $=id=>document.getElementById(id);
const read=async u=>{const r=await fetch(u);if(!r.ok)throw Error("Archive unavailable");return r.json();};
const tabs=Array.from(document.querySelectorAll("[role=tab]"));
function select(index,focus){tabs.forEach((t,i)=>{t.tabIndex=i===index?0:-1;t.setAttribute("aria-selected",String(i===index));$(t.getAttribute("aria-controls")).hidden=i!==index;});if(focus)tabs[index].focus();}
tabs.forEach((t,i)=>{t.onclick=()=>select(i);t.onkeydown=e=>{const n={ArrowRight:(i+1)%5,ArrowLeft:(i+4)%5,Home:0,End:4}[e.key];if(n!==undefined){e.preventDefault();select(n,true);}};});
let task;
function data() {
  if (!task) task = read("data/benchmarks/ny-lotto-72406b4-v1.json").then(frozenRows).catch(e => { task = null; throw e; });
  return task;
}
let session = null;
let budget = 20;
const budgetField = $("budget");
const normalizeBudget = (n) => Number.isInteger(n) && n >= 1 && n <= 99 ? n : 20;
try { budget = normalizeBudget(Number(localStorage.getItem("lottery-demo-budget"))); } catch (_) {}
budgetField.value = budget;

function renderDemo() {
  const done = session ? session.done : 0;
  const disabled = !session || done >= budget;
  $("step").disabled = $("replay").disabled = disabled;
  if (!session) {
    $("demo").textContent = "Generate both samples to start the demo.";
    return;
  }
  const rows = session.held.slice(0, done);
  const recent = rows.length ? " Last shared draw: " + explainDraw(rows.at(-1)) : "";
  $("demo").textContent = "Completed " + done + " of " + budget + " shared draws." + recent +
    " Each method spent $" + done + " and kept $" + (budget - done) + ". No prize credits." +
    " Match counts for 0–6 main numbers: Random " + score(session.random, rows).join(", ") +
    "; History " + score(session.history, rows).join(", ") + ".";
}

$("step").onclick = () => { if (session && session.done < budget) session.done++; renderDemo(); };
$("replay").onclick = () => { if (session) session.done = budget; renderDemo(); };
$("reset").onclick = () => { if (session) session.done = 0; renderDemo(); };
budgetField.onchange = () => {
  budget = normalizeBudget(Number(budgetField.value));
  budgetField.value = budget;
  try { localStorage.setItem("lottery-demo-budget", String(budget)); } catch (_) {}
  $("reset").onclick();
};

function matchLabel(n) { return n + (n === 1 ? " match" : " matches"); }
function explainDraw(row) {
  return row[0] + ". Official main numbers: " + row[2].join(", ") + ". Random pick: " + session.random.join(", ") + " (" + matchLabel(matches(session.random,row)) + "). History pick: " + session.history.join(", ") + " (" + matchLabel(matches(session.history,row)) + ").";
}
$("inspect-date").onchange = () => { if (session) $("official-row").textContent = explainDraw(session.held[Number($("inspect-date").value)]); };
async function loadComparison() {
  const buttons = [$("generate"), $("start")];
  buttons.forEach(button => { button.disabled = true; });
  $("inspect-date").disabled = true;
  $("official-row").textContent = "";
  $("sample").textContent = "Loading the shared archive…";
  $("random-pick").textContent = $("history-pick").textContent = "No sample yet.";
  $("results").textContent = "";
  session = null;
  renderDemo();
  try {
    const [train, dev, held] = await data();
    const r = fixedRandom(), h = history(train);
    $("random-pick").textContent = r.join(", ");
    $("history-pick").textContent = h.pick.join(", ");
    $("training").textContent = "Training: " + train[0][0] + " to " + train.at(-1)[0] +
      ". Starting pair: " + h.seed.join(" and ") + " (" + h.count + " draws together).";
    $("results").textContent = "Same " + held.length + " held-out dates (" + held[0][0] + " to " + held.at(-1)[0] +
      "). Number of draws with 0, 1, 2, 3, 4, 5 or 6 main-number matches: Random " + score(r, held).join(", ") +
      "; History " + score(h.pick, held).join(", ") + ". Development dates reserved: " + dev.length +
      "; not used here. No bonus-ball or payout calculations.";
    session = { random: r, history: h.pick, held, done: 0 };
    const paired = compare(r, h.pick, held);
    $("results").textContent += " Total main-number matches: Random " + paired.randomTotal + "; History " +
      paired.historyTotal + ". History minus Random: " + (paired.mean >= 0 ? "+" : "") + paired.mean.toFixed(2) +
      " matches per draw. Approximate paired 95% interval: " + paired.lower.toFixed(2) + " to " +
      (paired.upper >= 0 ? "+" : "") + paired.upper.toFixed(2) +
      " matches per draw. " + intervalExplanation(paired.lower, paired.upper) +
      " This interval describes one fixed benchmark (revision 72406b4-v1), not a prediction or evidence of better odds.";
    $("inspect-date").replaceChildren(...held.map((row,i) => new Option(row[0],i)));
    $("inspect-date").disabled = false;
    $("official-row").textContent = explainDraw(held[0]);
    renderDemo();
    $("sample").textContent = "Both educational samples are ready. Play (Demo) and Results use the same archived dates.";
  } catch (e) {
    $("sample").textContent = $("demo").textContent = e.message;
  } finally {
    buttons.forEach(button => { button.disabled = false; });
  }
}
$("generate").onclick = $("start").onclick = loadComparison;
$("fresh").onclick = async () => {
  const button = $("fresh");
  button.disabled = true;
  try {
    const [train] = await data();
    $("fresh-random").textContent = random().join(", ");
    $("fresh-history").textContent = freshHistory(train).join(", ");
    $("fresh-status").textContent = "Unscored examples only. Not a prediction. No better odds.";
  } catch (e) {
    $("fresh-status").textContent = e.message;
  } finally {
    button.disabled = false;
  }
};
})(this);
