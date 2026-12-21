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
if(typeof module==="object"){module.exports={split,random,history,score};return;}
const $=id=>document.getElementById(id);
const read=async u=>{const r=await fetch(u);if(!r.ok)throw Error("Archive unavailable");return r.json();};
const tabs=Array.from(document.querySelectorAll("[role=tab]"));
function select(index,focus){tabs.forEach((t,i)=>{t.tabIndex=i===index?0:-1;t.setAttribute("aria-selected",String(i===index));$(t.getAttribute("aria-controls")).hidden=i!==index;});if(focus)tabs[index].focus();}
tabs.forEach((t,i)=>{t.onclick=()=>select(i);t.onkeydown=e=>{const n={ArrowRight:(i+1)%5,ArrowLeft:(i+4)%5,Home:0,End:4}[e.key];if(n!==undefined){e.preventDefault();select(n,true);}};});
let task;
function data(){if(!task)task=read("data/draws/index.json").then(i=>Promise.all(i.games.ny_lotto.files.filter(f=>/^ny_lotto\/20\d\d\.json$/.test(f.file)&&f.period<="2026").map(f=>read("data/draws/"+f.file)))).then(parts=>split(parts.flatMap(x=>x.rows))).catch(e=>{task=null;throw e;});return task;}
$("generate").onclick=async()=>{
 const button=$("generate");button.disabled=true;$("sample").textContent="Loading the shared archive…";$("results").textContent="";
 try{const [train,dev,held]=await data();const r=random(), h=history(train), mode=$("method").value;
 $("sample").textContent=(mode==="random"?r:h.pick).join(", ")+". History starts from "+h.seed.join(" and ")+" ("+h.count+" appearances together), then adds numbers with the strongest combined pair counts. Training: "+train[0][0]+" to "+train.at(-1)[0]+".";
 $("results").textContent="Same 99 held-out dates ("+held[0][0]+" to "+held.at(-1)[0]+"). Number of draws with 0, 1, 2, 3, 4, 5 or 6 main-number matches: Random "+score(r,held).join(", ")+"; History "+score(h.pick,held).join(", ")+". Development dates reserved: "+dev.length+"; not used here. No bonus-ball or payout calculations.";
 const demo=held.slice(0,20);
 $("demo").textContent="Same first 20 held-out draws for both: twenty fictional $1 rounds cost $20 each, leaving $0. No prizes are credited. This is a budget example, separate from the 99-draw match counts. Random: "+score(r,demo).join(", ")+"; History: "+score(h.pick,demo).join(", ")+" (counts for 0–6 matches).";
 }catch(e){$("sample").textContent=e.message;}finally{button.disabled=false;}
};
const method=$("method");
try{const saved=localStorage.getItem("lottery-example-method");if(saved==="random"||saved==="history")method.value=saved;method.onchange=()=>{if($("remember").checked)localStorage.setItem("lottery-example-method",method.value);};$("remember").checked=Boolean(saved);$("remember").onchange=()=>{$("remember").checked?localStorage.setItem("lottery-example-method",method.value):localStorage.removeItem("lottery-example-method");};}catch(_){$("remember").disabled=true;}
})(this);
