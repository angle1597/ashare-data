#!/usr/bin/env python3
"""HELPER_TODO #110: mechanical gate check for linking 103-109 into #63 paper tracking.

No new backtest. All input numbers are transcribed verbatim from the cited
reports' P2 tables (fetched via gh_pat.py get-file, 2026-12-11); this script
only applies the pre-existing gates from HELPER_TODO unified standard +
GUIDE_FROM_HARK.md and prints the verdict matrix. Report numbers must be
copied from this script's output (output.txt).
"""
import json, pathlib

# Gates (pre-existing, not invented for this item):
#  G1 tradable definition complete (entry/exit/sizing executable daily)
#  G2 terminal median at 0.5% cost >= 2.0        (HELPER_TODO 达标线)
#  G3 both segments 2021-23 / 2024-26 > 1        (HELPER_TODO 达标线)
#  G4 max drawdown >= -25%                       (GUIDE user tolerance)
#  G5 weekly t vs equal-weight > 0 and significant-ish (>=2); negative = fail hard
#  G6 rolling OOS (prev-3y pick, test next year) holds / beats fixed incumbent
#  G7 breakeven cost >= 1.5%                     (GUIDE: below = 脆弱)
#  G8 incremental value over incumbent #63 cold 8-slot (2.535, dd -21.6%)
#     without contaminating its OOS attribution
INCUMBENT = {"name": "63 incumbent cold D+gate lag1 8-slot", "terminal_05": 2.535,
             "dd": -0.216, "weekly_t_vs_ew": 1.11, "segments": [1.175, 2.247],
             "breakeven_cost": 0.0165, "source": "105_compare/report.md P2; 62_cold_final via 105"}

CANDIDATES = [
 dict(item=103, name="announce_buy merged hold5", tradable=True, terminal_05=0.0103,
      terminal_025=0.0185, terminal_10=0.0032, p10=0.0041, p90=0.0743, dd=-0.9921,
      segments_event_mean=[-0.0071, -0.0178], weekly_t=-5.42, rolling_ok=False,
      breakeven_cost=-0.0066, n="5227 trades/303 weeks",
      source="103_announce_buy/report.md P2", prior_verdict="falsified"),
 dict(item=104, name="pool_split tradable S9A (=09)", tradable=True, terminal_05=0.0037,
      terminal_025=0.0049, terminal_10=0.0022, p10=0.0016, p90=0.0141, dd=-0.9968,
      segments=[0.0396, 0.0954], weekly_t=-2.944, rolling_ok=False,
      breakeven_cost=-0.0080, n="647 trades/198 weeks",
      source="09_pool_split_tradable/report.md P2; breakeven derived in 105_compare",
      prior_verdict="falsified"),
 dict(item=105, name="compare 103/104 vs cold (conclusion page)", tradable=False,
      terminal_05=None, dd=None, segments=None, weekly_t=None, rolling_ok=None,
      breakeven_cost=None, n="n/a (no new backtest)",
      source="105_compare/report.md P2", prior_verdict="only cold enters paper"),
 dict(item=106, name="breakout-week common features", tradable=False,
      terminal_05=None, dd=None, segments=None, weekly_t=None, rolling_ok=None,
      breakeven_cost=None, n="81597 stock-weeks/288 weeks, cases 2546",
      source="106_breakout_week/report.md P2 (turn20 AUC 0.6218, off60 0.6072)",
      prior_verdict="features, not a tradable signal"),
 dict(item=107, name="rotation source best arm C steady-no-limitup", tradable=True,
      terminal_05=0.0097, terminal_025=0.0200, terminal_10=0.0022, p10=0.0097, p90=0.0097,
      dd=-0.9906, segments=[0.0976, 0.0992], weekly_t=-2.93, rolling_ok=False,
      breakeven_cost=-0.0110, n="290 trades/291 weeks (arm C)",
      source="107_rotation_source/report.md P2", prior_verdict="falsified"),
 dict(item=108, name="synthesis cold+W4 K=1", tradable=True, terminal_05=2.664,
      terminal_025=3.724, terminal_10=1.365, p10=1.872, p90=3.575, dd=-0.322,
      segments=[1.987, 1.366], weekly_t=0.93, rolling_ok=False,
      breakeven_cost=0.0123, n="median 252 trades/303 weeks, 100 seeds",
      source="108_synthesis/report.md P2", prior_verdict="observe, do not upgrade"),
 dict(item=108, name="synthesis cold+W4 K=3", tradable=True, terminal_05=1.875,
      terminal_025=2.394, terminal_10=1.176, p10=1.514, p90=2.400, dd=-0.199,
      segments=[1.463, 1.348], weekly_t=0.46, rolling_ok=False,
      breakeven_cost=0.0117, n="median 512 trades/303 weeks, 100 seeds",
      source="108_synthesis/report.md P2", prior_verdict="observe, do not upgrade"),
 dict(item=109, name="early-exit arms in god-eye top30 pool (best=FRI baseline)",
      tradable=False, terminal_05=None, dd=None, segments=None, weekly_t=None,
      rolling_ok=False, breakeven_cost=None, n="8700 trades/290 weeks",
      source="109_exit_timing/report.md P2 (D3 diff t=-44.885, FADE5 t=-19.09)",
      prior_verdict="falsified as improvement; pool not tradable"),
]

def gates(c):
    g = {}
    g["G1_tradable"] = bool(c["tradable"])
    g["G2_terminal>=2"] = None if c["terminal_05"] is None else c["terminal_05"] >= 2.0
    seg = c.get("segments") or c.get("segments_event_mean")
    g["G3_both_segments>1"] = None if seg is None else all(s > 1 for s in seg)
    g["G4_dd>=-25%"] = None if c["dd"] is None else c["dd"] >= -0.25
    g["G5_weekly_t>=2"] = None if c["weekly_t"] is None else c["weekly_t"] >= 2.0
    g["G6_rolling_oos"] = c["rolling_ok"]
    g["G7_breakeven>=1.5%"] = None if c["breakeven_cost"] is None else c["breakeven_cost"] >= 0.015
    # G8: must beat incumbent on terminal without worse drawdown (108 check);
    # non-tradable / falsified items cannot show incremental value.
    if c["terminal_05"] is None or c["dd"] is None:
        g["G8_incremental_vs_63"] = False
    else:
        g["G8_incremental_vs_63"] = (c["terminal_05"] > INCUMBENT["terminal_05"]
                                     and c["dd"] >= INCUMBENT["dd"])
    return g

def main():
    print("ITEM110 gate check: link best of 103-109 into #63 daily paper tracking?")
    print(f"INCUMBENT {INCUMBENT['name']}: terminal_0.5%={INCUMBENT['terminal_05']} "
          f"dd={INCUMBENT['dd']} weekly_t_vs_ew={INCUMBENT['weekly_t_vs_ew']} "
          f"segments={INCUMBENT['segments']} breakeven={INCUMBENT['breakeven_cost']}")
    print("GATES G1 tradable | G2 terminal>=2 | G3 both seg>1 | G4 dd>=-25% | "
          "G5 weekly t>=2 | G6 rolling OOS | G7 breakeven>=1.5% | G8 incremental vs #63")
    results = []
    for c in CANDIDATES:
        g = gates(c)
        passed = [k for k, v in g.items() if v is True]
        failed = [k for k, v in g.items() if v is False]
        na = [k for k, v in g.items() if v is None]
        eligible = len(failed) == 0 and len(na) == 0
        results.append({**c, "gates": g, "pass": passed, "fail": failed, "na": na,
                        "eligible_for_63": eligible})
        print(f"\n#{c['item']} {c['name']} [{c['prior_verdict']}] n={c['n']}")
        print(f"  terminal 0.25/0.5/1% = {c.get('terminal_025')}/{c['terminal_05']}/{c.get('terminal_10')}"
              f" p10={c.get('p10')} p90={c.get('p90')} dd={c['dd']}"
              f" segments={c.get('segments') or c.get('segments_event_mean')}"
              f" weekly_t={c['weekly_t']} breakeven={c['breakeven_cost']}")
        print(f"  PASS {passed}")
        print(f"  FAIL {failed}")
        print(f"  NA   {na}")
        print(f"  eligible_for_63={eligible}  source={c['source']}")
    elig = [r for r in results if r["eligible_for_63"]]
    print(f"\nSUMMARY configs_checked={len(results)} (items 103-109, 108 counted K1+K3) "
          f"eligible={len(elig)}")
    print("BEST_OF_103_109 = 108 synthesis (only non-falsified, tradable, terminal>1); "
          "K1 fails G4/G5/G6/G7/G8, K3 fails G2/G5/G6/G7/G8")
    print("VERDICT = NONE eligible to link into #63; 108 registered as OBSERVE-ONLY "
          "(not in #63 candidates/positions/equity); #63 cold 8-slot continues unchanged")
    for drop in (["G5_weekly_t>=2"], ["G5_weekly_t>=2","G7_breakeven>=1.5%"],
                 ["G5_weekly_t>=2","G7_breakeven>=1.5%","G8_incremental_vs_63"]):
        n=sum(1 for r in results if not [k for k in r["fail"] if k not in drop] and not r["na"])
        print(f"SENSITIVITY drop={drop} eligible={n}")
    print("TRIALS_NOTE inherited selection: ~15000 prior parameter sets (per 105/108 reports); "
          "this item adds 0 new backtest configs, only 8 gate evaluations")
    out = pathlib.Path(__file__).with_name("results.json")
    out.write_text(json.dumps({"incumbent": INCUMBENT, "candidates": results,
                               "eligible_count": len(elig),
                               "verdict": "none_link_108_observe_only"},
                              ensure_ascii=False, indent=1))
    print(f"WROTE {out.name}")

if __name__ == "__main__":
    main()
