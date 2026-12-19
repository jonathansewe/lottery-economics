"""Check frozen map provenance and empty/zero legend-domain selection."""
import json
from pathlib import Path
import shutil
import subprocess

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data" / "money"


def test_displayed_acs_rows_preserve_missing_estimates_and_true_zeroes():
    tracts = json.loads((DATA / "nyc_tracts.geojson").read_bytes())["features"]
    props = [x["properties"] for x in tracts]
    acs = pd.read_csv(ROOT / "data" / "geo" / "acs_ny.csv", dtype={"geoid": str}).set_index("geoid")
    joined = acs.loc[[p["id"] for p in props]]
    assert joined.index.is_unique and joined.level.eq("tract").all()
    for p, row in zip(props, joined.itertuples()):
        assert p["ad"] == row.adults
        for k, v, decimals in (
            ("pov", row.poverty_rate, 4), ("inc", row.median_income, 0),
            ("home", row.median_home_value, 0),
        ):
            if pd.isna(v):
                assert p[k] is None
            else:
                assert p[k] == round(v, decimals)
        assert (p["spa"] is None) == (p["ad"] < 200)
    license_by_tract = json.loads((DATA / "nyc_alcohol_counts.json").read_bytes())
    sample, = [p for p in props if p["id"] == "36081003400"]
    assert (sample["b"], sample["n"], sample["nr"], sample["nl"]) == ("Queens", "34", 3, 1)
    assert license_by_tract[sample["id"]] == 6


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_all_zero_and_no_data_have_no_synthetic_color_bands():
    path = ROOT / "docs" / "js" / "money.js"
    script = r"""
      const fs = require("fs"), vm = require("vm");
      const source = fs.readFileSync(process.argv[1], "utf8");
      const marker = /  if \(document\.readyState === "loading"\) document\.addEventListener\("DOMContentLoaded", init\); else init\(\);/;
      if (!marker.test(source)) throw Error("module init marker not found");
      const scope = {};
      vm.runInNewContext(source.replace(marker, "  root.metricValues = metricValues;"), scope);
      console.log(JSON.stringify([[null, NaN], [0, 0, null], [null, 0, 3, 9]].map(scope.metricValues)));
    """
    data = json.loads(subprocess.check_output(["node", "-e", script, str(path)], text=True))
    assert data == [
        {"domain": [], "zeros": 0, "separated": False},
        {"domain": [], "zeros": 2, "separated": True},
        {"domain": [3, 9], "zeros": 1, "separated": True},
    ]
