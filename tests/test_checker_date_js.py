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
