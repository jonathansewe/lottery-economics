"""Verify the classroom experiment uses the shared pinned archive split."""
import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.skipif(not shutil.which("node"), reason="Node is not installed")
def test_pinned_archive_and_pair_method():
    subprocess.run(["node", "-e", """
      const a=require("node:assert/strict"), fs=require("node:fs");
      const m=require("./docs/js/lottery-experiment.js");
      const root="docs/data/draws/ny_lotto/";
      const rows=fs.readdirSync(root).flatMap(f=>JSON.parse(fs.readFileSync(root+f)).rows);
      const snapshot=JSON.parse(fs.readFileSync("./docs/data/benchmarks/ny-lotto-72406b4-v1.json"));
      const s=m.frozenRows(snapshot);
      const correction=rows.map(r=>r===rows[0]?[r[0],r[1],[7,8,9,10,11,12]]:r);
      a.notDeepEqual(m.split(correction)[0][0][2],s[0][0][2]);
      a.deepEqual(m.frozenRows(snapshot),s);
      a.deepEqual(m.split(rows.concat([["2099-01-01"]]))[2].map(r=>r[2]),s[2].map(r=>r[2]));
      a.match(m.intervalExplanation(.01,.4),/above zero/);
      a.match(m.intervalExplanation(-.4,-.01),/below zero/);
      a.match(m.intervalExplanation(-.4,.2),/includes zero/);
      a.deepEqual(s.map(x=>x.length),[2431,105,99]);
      a.deepEqual(s.map(x=>x.at(-1)[0]),["2024-12-28","2025-12-31","2026-12-12"]);
      a.deepEqual(m.split(rows.concat([["2099-01-01"]])).map(x=>x.length),[2431,105,99]);
      const h=m.history(s[0]);
      a.equal(new Set(h.pick).size,6);
      a.equal(new Set(m.random(()=>0)).size,6);
      a.equal(m.score(h.pick,s[2]).reduce((x,y)=>x+y,0),99);
      const r=m.fixedRandom(), paired=m.compare(r,h.pick,s[2]);
      a.deepEqual(r,[6,9,19,30,31,33]);
      a.deepEqual(h.pick,[15,23,31,52,53,57]);
      a.equal(paired.randomTotal,67);
      a.equal(paired.historyTotal,71);
      a.equal(paired.mean.toFixed(2),"0.04");
      a.equal(paired.lower.toFixed(2),"-0.15");
      a.equal(paired.upper.toFixed(2),"0.23");
      a.equal(m.score(m.random(()=>0),s[2]).reduce((x,y)=>x+y,0),99);
    """], cwd=Path(__file__).resolve().parents[1], check=True)

def test_demo_and_homepage_routes_connect():
    root = Path(__file__).resolve().parents[1] / "docs"
    home = (root / "index.html").read_text()
    demo = (root / "lottery-experiment.html").read_text()
    assert 'href="lottery-experiment.html"' in home
    assert 'href="./#nyc-map-disclosure"' in demo
    assert 'id="nyc-map-disclosure"' in home
    assert 'href="./#state=NY"' in demo
    assert 'data-open="NY"' in home
    assert "Not a prediction. No better odds." in demo
    assert "No prize credits or real purchases." in demo

def test_experiment_styles_and_unscored_generator():
    root = Path(__file__).resolve().parents[1] / "docs"
    html = (root / "lottery-experiment.html").read_text()
    css = (root / "css" / "lottery-experiment.css").read_text()
    assert 'href="css/lottery-experiment.css"' in html
    assert '<button id="fresh"' in html
    assert "never replayed or added to the benchmark score" in html
    assert "min-height:44px" in css and ":focus-visible" in css
    assert '@media(max-width:620px)' in css
    if shutil.which("node"):
        subprocess.run(["node", "-e", """
          const a=require("node:assert/strict"), m=require("./docs/js/lottery-experiment.js");
          const rows=[["2020-01-01",null,[40,41,42,43,44,45]]];
          const sample=m.freshHistory(rows,()=>0);
          a.deepEqual(sample,[1,2,3,4,40,41]);
          a.equal(new Set(m.freshHistory(rows,()=>.99999)).size,6);
          a.deepEqual(m.fixedRandom(),[6,9,19,30,31,33]);
        """], cwd=root.parent,check=True)
