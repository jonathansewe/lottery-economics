"""Check date-specific rules and archived matches against served game and draw data."""
from test_archive_js import run


def test_rule_boundaries_years_launch_and_retirement():
    got = run("""const G=require("./docs/data/games.json");
       console.log(JSON.stringify([
         ["powerball","2012-01-14"],["powerball","2012-01-15"],
         ["powerball","2015-10-06"],["powerball","2015-10-07"],
         ["mega_millions","2025-04-07"],["mega_millions","2025-04-08"],
         ["cash4life","2026-02-21"],["cash4life","2026-02-22"],
         ["millionaire_for_life","2026-02-21"],["millionaire_for_life","2026-02-22"],
         ["quick_draw","2012-12-31"],["quick_draw","2026-02-30"]
       ].map(([g,d])=>A.eraOn(G[g],d)?.special_pool ?? A.eraOn(G[g],d)?.era_id ?? null)));""")
    assert got == [39, 35, 35, 26, 25, 24, 4, None, None, 5, None, None]


def test_single_archive_period_or_exact_state_query_with_no_guessing():
    got = run("""const I=require("./docs/data/draws/index.json").games;
       console.log(JSON.stringify([
         A.daySource(I.powerball,"powerball","2010-02-03"),
         A.daySource(I.quick_draw,"quick_draw","2025-01-17"),
         new URL(A.daySource(I.quick_draw,"quick_draw","2013-01-01").url).searchParams.get("$where"),
         A.daySource(I.powerball,"powerball","2010-02-02"),
         A.daySource(I.quick_draw,"quick_draw","2026-13-01")
       ]));""")
    assert got == [
        {"file": "powerball/2010.json"},
        {"file": "quick_draw/2025-01.json"},
        "draw_date = '2013-01-01T00:00:00.000'", None, None,
    ]


def test_historical_matches_and_strict_pick_validation():
    exact, partial, wrong_day, straight, box, invalid = run("""
       const G=require("./docs/data/games.json"), r=require("./docs/data/draws/powerball/2010.json").rows[0];
       const d=r[0], e=A.eraOn(G.powerball,d), n=r[2].join(" "), sp=String(r[3]);
       const compare=(p,s,d2=d)=>A.dayMatch(r,d2,e,A.dayPick(e,"powerball",p,s,"straight"));
       const digits=A.eraOn(G.ny_numbers,d);
       const dig=mode=>A.dayMatch([d,"midday","401"],d,digits,A.dayPick(digits,"ny_numbers","014","",mode));
       const invalid=[["-17 22 36 37 52","24"],[n,"24z"],["17 17 36 37 52","24"],
                      ["17 22 36 37 69","24"],[n,"40"]].map(([a,b])=>{
         try{A.dayPick(e,"powerball",a,b,"straight");return false;}catch{return true;}
       });
       console.log(JSON.stringify([compare(n,sp),compare(n,"39"),compare(n,sp,"2010-02-04"),
                                  dig("straight"),dig("box"),invalid]));""")
    assert exact == {"all": True, "label": "5 of 5 selected numbers + special ball"}
    assert partial == {"all": False, "label": "5 of 5 selected numbers (no special ball)"}
    assert wrong_day is None
    assert straight == {"all": False, "label": "No straight match"}
    assert box == {"all": True, "label": "Box match"}
    assert invalid == [True] * 5


def test_actual_draws_either_side_of_sourced_multistate_changes():
    got = run("""const G = require("./docs/data/games.json"), I = require("./docs/data/draws/index.json").games;
        const dates = {
            powerball: ["2012-01-14","2012-01-18","2015-10-03","2015-10-07"],
            mega_millions: ["2005-06-21","2005-06-24","2013-10-18","2013-10-22",
                            "2017-10-27","2017-10-31","2025-04-04","2025-04-08"],
            cash4life: ["2026-02-21"], millionaire_for_life: ["2026-02-22"]
        };
        const outcomes = Object.entries(dates).flatMap(([g, ds])=>ds.map(d=>{
            const source = A.daySource(I[g],g,d);
            const rows = require("./docs/data/draws/" + source.file).rows.filter(row=>row[0]===d);
            const e = A.eraOn(G[g],d), r = rows[0];
            const pick = A.dayPick(e,g,r[2].join(" "), String(r[3]), "straight");
            return [e.white_pool,e.special_pool,e.price,rows.length,A.dayMatch(r,d,e,pick).all];
        }));
        console.log(JSON.stringify(outcomes));""")
    expected = [
        (59, 39, 1), (59, 35, 2), (59, 35, 2), (69, 26, 2),
        (52, 52, 1), (56, 46, 1), (56, 46, 1), (75, 15, 1),
        (75, 15, 1), (70, 25, 2), (70, 25, 2), (70, 24, 5),
        (60, 4, 2), (58, 5, 5),
    ]
    assert got == [[*rules, 1, True] for rules in expected]


def test_verified_launch_metadata_matches_exporter():
    import json
    from pathlib import Path

    from lottery import export, rules

    index_path = Path(__file__).resolve().parents[1] / "docs" / "data" / "draws" / "index.json"
    index = json.loads(index_path.read_bytes())["games"]
    for game in ("mega_millions", "quick_draw", "cash4life"):
        launch, verified, _ = rules.GAME_LAUNCH[game]
        assert index[game]["launch_verified"] is verified is True
        assert index[game]["launch"] == str(launch)
    assert index["mega_millions"]["coverage"] == export.coverage_note("mega_millions", "2002-05-17")
    assert "1996" not in index["mega_millions"]["coverage"]
