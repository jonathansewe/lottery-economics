"""Validate the browser's bounded older-Quick-Draw request and response handling."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

JS = Path(__file__).resolve().parents[1] / "docs/js/nygames.js"
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


def run(script):
    return json.loads(subprocess.check_output(
        ["node", "-e", f"const A = require({json.dumps(str(JS))}).NYGames.util; {script}"], text=True
    ))


def test_historical_lookup_is_a_bounded_single_day_query():
    have = run("""const u = new URL(A.quickDrawQuery("2013-01-01", "2025-01-01"));
        console.log(JSON.stringify([u.origin, u.pathname, u.searchParams.get("$where"),
        u.searchParams.get("$limit"), ...["2012-12-31", "2025-01-01", "2023-02-29", "2023-1-01", "' or 1=1"].map(
        d => A.quickDrawQuery(d, "2025-01-01"))]));""")
    assert have == ["https://data.ny.gov", "/resource/7sqk-ycpk.json",
                    "draw_date = '2013-01-01T00:00:00.000'", "500", *[None] * 5]


def test_historical_result_keeps_exact_records_and_rejects_invalid_responses():
    rows, bad, empty = run("""const d = "2013-01-01";
        const r = {draw_date:d+"T00:00:00.000",draw_time:"4:04",draw_number:"1253842",
        winning_numbers:Array.from({length:20},(_,i)=>i+1).join(" ")};
        const rejected = [[r,r], [Array(500).fill(r)], [{...r,draw_date:"2014-01-01T00:00:00.000"}],
        [{...r,winning_numbers:r.winning_numbers.replace("20","21x")}]].map(input=>{
          try { A.quickDrawRows(input.length === 1 && Array.isArray(input[0]) ? input[0] : input, d); return false; }
          catch { return true; }
        });
        console.log(JSON.stringify([A.quickDrawRows([r],d),rejected,A.quickDrawRows([],d)]));""")
    assert rows == [["2013-01-01", "4:04", list(range(1, 21)), None, None, 1253842]]
    assert bad == [True] * 4
    assert empty == []
