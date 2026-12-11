#!/usr/bin/env python3
"""101: audit 10 randomly drawn checked backtests (items 1-100).

Pre-declared BEFORE draw (2026-12-11): seed=20261211.
Pool = items 1-100 marked checked in HELPER_TODO.md whose primary deliverable
is a backtest; excluded as non-backtest: 1,2,4 (data), 6 (slippage estimate),
21,61 (summaries), 59 (literature), 60,63,64 (paper/system).
Draw = random.Random(20261211).sample(pool,10), reported sorted.

Verification levels (per item, printed):
 A = original run.py copied to /tmp/audit101/<n>/ and re-executed there
     (original dirs untouched); rerun results.json flattened and compared
     leaf-by-leaf against original results.json.
 B = independent recomputation from trades/events/csv artefacts
     (n, mean, median, win, weekly t, compounding) vs reported claim.
 C = cross-artefact consistency (results.json vs summary/scan/rules csv,
     and shared cold-pool BASE across items).
Reported claims are copied from HELPER_TODO.md check lines / report P2 tables.
Diff% = (recomputed-reported)/|reported|*100; flag if |diff%|>5.
For near-zero means, pp difference is also printed (relative % is unstable).
Local artefacts root overridable: HELPER_ROOT; rerun root: RERUN_ROOT.
"""
import csv, json, math, os, random, statistics as st
from collections import defaultdict
from datetime import date

SEED = 20261211
CHECKED = [1,2,4,6,7,8,9,10,11,12,13,14,15,16,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,40,42,43,44,45,46,47,48,49,50,52,53,54,55,56,57,58,59,60,61,62,63,64,65,66,67,68,69,70,71,72,73,74,75,76,77,78,79,80,81,82,84,86,87,88,89]
EXCLUDE_NON_BACKTEST = {1,2,4,6,21,59,60,61,63,64}
POOL = [x for x in CHECKED if x not in EXCLUDE_NON_BACKTEST]
DRAW = sorted(random.Random(SEED).sample(POOL, 10))

ROOT = os.environ.get("HELPER_ROOT", os.path.expanduser("~/workspace/goals/goal-4/hidden_files"))
RERUN = os.environ.get("RERUN_ROOT", "/tmp/audit101")
DIRS = {22:"helper-22",25:"helper-25/25_cold_definition",27:"helper-27deep/27_deep",
        48:"helper-48/48_sentiment_timing",53:"helper-53",68:"helper-68/68_cold_2026",
        69:"helper-69/69_style_timing",78:"helper-78/78_range_breakout",
        81:"helper-81/81_pledge",86:"helper-86/86_crash30_exclude"}
ROWS = []

def check(item, level, metric, reported, recomputed, note=""):
    if reported is None or recomputed is None or (isinstance(recomputed,float) and math.isnan(recomputed)):
        diff = None; flag = "UNVERIFIED"
    else:
        diff = (recomputed-reported)/abs(reported)*100 if reported != 0 else (0.0 if recomputed==0 else float('inf'))
        flag = "FLAG>5%" if abs(diff) > 5 else "ok"
    ROWS.append(dict(item=item, level=level, metric=metric, reported=reported,
                     recomputed=recomputed, diff_pct=diff, flag=flag, note=note))
    print(f"[{item}][{level}] {metric}: reported={reported} recomputed={recomputed} "
          f"diff%={None if diff is None else round(diff,4)} {flag} {note}")

def read_csv(path):
    with open(path, newline="", errors="ignore") as f: return list(csv.DictReader(f))

def weekly_t(pairs):
    """pairs: (week_key, value); equal-weight by week, t of weekly means."""
    by = defaultdict(list)
    for w,v in pairs: by[w].append(v)
    means = [st.mean(v) for v in by.values()]
    if len(means) < 3: return len(means), None
    sd = st.stdev(means)
    return len(means), (st.mean(means)/(sd/math.sqrt(len(means))) if sd>0 else None)

def flatten(obj, prefix=""):
    out = {}
    if isinstance(obj, dict):
        for k,v in obj.items(): out.update(flatten(v, f"{prefix}.{k}"))
    elif isinstance(obj, list):
        for i,v in enumerate(obj): out.update(flatten(v, f"{prefix}[{i}]"))
    elif isinstance(obj, (int,float)) and not isinstance(obj,bool):
        out[prefix] = float(obj)
    return out

def rerun_compare(item):
    orig_p = os.path.join(ROOT, DIRS[item], "results.json")
    new_p = os.path.join(RERUN, str(item), "results.json")
    if item == 22:  # no results.json; compare grid.csv row count/status
        new_g = os.path.join(RERUN, "22", "grid.csv")
        if not os.path.exists(new_g):
            check(item,"A","rerun grid.csv",119,None,"rerun output absent"); return
        rows = read_csv(new_g)
        check(item,"A","rerun grid computed cells",119,sum(1 for r in rows if r.get("status")=="ok"))
        return
    if not (os.path.exists(orig_p) and os.path.exists(new_p)):
        check(item,"A","rerun results.json present",1,None,f"orig={os.path.exists(orig_p)} rerun={os.path.exists(new_p)}"); return
    a = flatten(json.load(open(orig_p))); b = flatten(json.load(open(new_p)))
    common = sorted(set(a)&set(b))
    worst = (0.0,"")
    nflag = 0
    for k in common:
        if a[k] == 0: continue
        d = abs((b[k]-a[k])/abs(a[k])*100)
        if d > worst[0]: worst = (d,k)
        if d > 5: nflag += 1
    check(item,"A",f"rerun results.json leaves n={len(common)} worst_rel_diff%",0.0,round(worst[0],6),
          f"worst={worst[1]} leaves>5%={nflag} only_orig={len(set(a)-set(b))} only_rerun={len(set(b)-set(a))}")
    # also register flag count as its own row (reported expectation 0)
    ROWS[-1]["flag"] = "FLAG>5%" if nflag else "ok"

def main():
    print(f"SEED={SEED} POOL({len(POOL)})={POOL}")
    print(f"DRAW(sorted)={DRAW}")
    assert DRAW == [22,25,27,48,53,68,69,78,81,86], DRAW

    # ---- 22: grid recount + curves cross-check (B/C) ----
    d = os.path.join(ROOT, DIRS[22]); grid = read_csv(f"{d}/grid.csv"); curves = read_csv(f"{d}/curves.csv")
    check(22,"B","grid cells total",126,len(grid))
    check(22,"B","grid computed cells",119,sum(1 for r in grid if r["status"]=="ok"))
    check(22,"B","grid unverified cells (item17)",7,sum(1 for r in grid if r["status"]!="ok"))
    cell = {(r["item"],int(r["hold"])):r for r in grid}
    r16 = [r for r in grid if r["item"].startswith("16_") and r["hold"]=="20"][0]
    check(22,"B","16 h20 n",169,int(float(r16["n"])))
    check(22,"B","16 h20 net_mean%",7.41,round(float(r16["net_mean"])*100,4))
    check(22,"B","16 h20 weekly_t_excess",3.67,round(float(r16["weekly_t"]),4))
    neg = [r for r in grid if r["status"]=="ok" and r["item"][:2] in ("07","08","09","14","15","18")
           and float(r["net_mean"])>0 and float(r["excess_mean"])>0]
    check(22,"B","neg items cells net>0 & excess>0 (claim: none)",0,len(neg))
    mism = 0
    for c in curves:
        for h in (1,2,3,5,10,20,40):
            g = cell.get((c["item"],h))
            if g and g["status"]=="ok" and c.get(f"h{h}_net%") not in ("",None):
                if abs(float(c[f"h{h}_net%"]) - float(g["net_mean"])*100) > 0.011: mism += 1
    check(22,"C","curves vs grid net% mismatches>0.011pp",0,mism)
    check(22,"B","terminal/mdd",None,None,"not applicable: event-layer grid, report states unverified")

    # ---- 25: scan.csv vs results.json (C) ----
    d = os.path.join(ROOT, DIRS[25]); scan = {r["config"]:r for r in read_csv(f"{d}/scan.csv")}
    res = json.load(open(f"{d}/results.json"))
    check(25,"C","scan configs",35,len(scan))
    check(25,"C","A_0.20 med05 (baseline)",2.535,float(scan["A_0.20"]["med05"]))
    check(25,"C","A_0.20 mdd",-0.216,float(scan["A_0.20"]["mdd"]))
    check(25,"C","A_0.20 ntr",675,int(float(scan["A_0.20"]["ntr"])))
    check(25,"C","A_0.15 med05 (only flat)",2.102,float(scan["A_0.15"]["med05"]))
    check(25,"C","scan vs results A_0.20 med05",float(scan["A_0.20"]["med05"]),res["rows"]["A_0.20"]["c05"]["med"])
    tmax = max(float(r["med05"]) for k,r in scan.items() if k.startswith("T_"))
    xmax = max(float(r["med05"]) for k,r in scan.items() if k.startswith("X_"))
    check(25,"B","turnover leg max med05 (claim <=1.065)",1.065,tmax)
    check(25,"B","cross leg max med05 (claim <=1.322)",1.322,xmax)

    # ---- 27: trades seed0 recompute (B) + results (C) ----
    d = os.path.join(ROOT, DIRS[27]); res = json.load(open(f"{d}/results.json"))
    for rule, rep_med, rep_mdd in [("fixed10",2.535,-0.216),("trail10",2.762,-0.231)]:
        tr = read_csv(f"{d}/trades_{rule}_seed0.csv")
        net = [float(r["r_net_0p5"]) for r in tr]
        check(27,"B",f"{rule} seed0 trades n",676 if rule=="fixed10" else 680,len(tr))
        check(27,"B",f"{rule} seed0 mean net05",None,round(st.mean(net),6),"no reported seed0 mean; level-B record only")
        check(27,"C",f"{rule} med05 results",rep_med,res["rules"][rule]["cost0.005"]["med"])
        check(27,"C",f"{rule} mdd_med results",rep_mdd,res["rules"][rule]["cost0.005"]["mdd_med"])

    # ---- 48: rules.csv / daily recompute (B/C) ----
    d = os.path.join(ROOT, DIRS[48]); rules = read_csv(f"{d}/rules.csv"); daily = read_csv(f"{d}/daily_indicators.csv")
    res = json.load(open(f"{d}/results.json"))
    check(48,"B","signal days",1428,len(daily))
    main10 = [r for r in rules if not any(s in r[""] for s in ("p30","p10","p90","p70","weekly","hyst","hold5"))]
    terms = sorted(float(r["term_0.005"]) for r in main10)
    check(48,"B","main rules count",10,len(main10),f"names={[r[''] for r in main10]}")
    check(48,"B","main rules term05 min",0.2851,round(terms[0],4))
    check(48,"B","main rules term05 max (COMP_high)",0.7269,round(terms[-1],4))
    check(48,"B","rules beating BH 1.2362",0,sum(1 for t in terms if t>1.2362))
    check(48,"C","BH term05 results",1.2362,round(res["bh_term05"],4))
    check(48,"C","BH dd results",-0.3245,round(res["bh_dd"],4))

    # ---- 53: events recompute (B) ----
    d = os.path.join(ROOT, DIRS[53]); res = json.load(open(f"{d}/results.json"))
    lift = read_csv(f"{d}/events_lift.csv"); nolift = read_csv(f"{d}/events_nolift.csv")
    check(53,"B","lift events n",91,len(lift))
    check(53,"B","lift weeks",44,len({r["week"] for r in lift}))
    check(53,"B","lift mean gross r",0.0034,round(st.mean(float(r["r"]) for r in lift),6))
    wk,t = weekly_t([(r["week"],float(r["excess"])) for r in lift])
    check(53,"B","lift excess weekly t",0.52,round(t,4) if t else None,f"weeks={wk}")
    check(53,"B","nolift events n",3135,len(nolift))
    fol = read_csv(f"{d}/trades_follow_seed0.csv")
    check(53,"B","follow seed0 trades n (med 69)",69,len(fol))
    check(53,"C","follow med05",1.005,res["ports"]["PRIMARY-A follow cold+lift"]["cost0.005"]["med"])
    check(53,"C","follow mdd_med",-0.235,res["ports"]["PRIMARY-A follow cold+lift"]["cost0.005"]["mdd_med"])
    check(53,"C","base med05",2.535,res["base"]["cost0.005"]["med"])

    # ---- 68: monthly compounding (B) ----
    d = os.path.join(ROOT, DIRS[68]); res = json.load(open(f"{d}/results.json"))
    mon = read_csv(f"{d}/monthly_2026.csv")
    m26 = [r for r in mon if r["month"].startswith("2026-")]
    comp = math.prod(1+float(r["strat"]) for r in m26)-1
    check(68,"B","2026 months in monthly file",11,len(m26),f"{m26[0]['month']}..{m26[-1]['month']}")
    check(68,"B","2026 strat compounded from monthly (claim +9.5%)",0.095,round(comp,6))
    mar_nov = [r for r in m26 if r["month"]>="2026-03"]
    comp2 = math.prod(1+float(r["strat"]) for r in mar_nov)-1
    check(68,"B","2026-03..11 strat compounded (claim -7.56%)",-0.0756,round(comp2,6))
    check(68,"C","base med05",2.535,res["base"]["cost05"]["med"])
    check(68,"C","base mdd_med",-0.216,res["base"]["cost05"]["mdd_med"])
    check(68,"C","2026 empty-start med",0.989,res["empty_start"]["2026"]["med"])
    check(68,"C","2026 empty-start ntr",90,res["empty_start"]["2026"]["ntr"])

    # ---- 69: results + cross BASE (C) ----
    d = os.path.join(ROOT, DIRS[69]); res = json.load(open(f"{d}/results.json"))
    check(69,"C","A med05",1.497,res["A_gate+style"]["cost0.005"]["med"])
    check(69,"C","A mdd_med",-0.288,res["A_gate+style"]["cost0.005"]["mdd_med"])
    check(69,"C","A ntr",560,res["A_gate+style"]["cost0.005"]["ntr"])
    check(69,"C","base med05",2.535,res["base"]["cost0.005"]["med"])

    # ---- 78: trades H10 full recompute (B) ----
    d = os.path.join(ROOT, DIRS[78]); res = json.load(open(f"{d}/results.json"))
    tr = read_csv(f"{d}/trades_main_H10.csv"); net = [float(r["net_05"]) for r in tr]
    check(78,"B","H10 trades n",4107,len(tr))
    check(78,"B","H10 mean net05",-0.01427,round(st.mean(net),6))
    check(78,"B","H10 median net05",-0.02068,round(st.median(net),6))
    check(78,"B","H10 win net05",0.3747,round(sum(1 for x in net if x>0)/len(net),6))
    wk,t = weekly_t([((date.fromisoformat(r["signal_day"]).isocalendar()[0],
                        date.fromisoformat(r["signal_day"]).isocalendar()[1]), float(r["net_05"])) for r in tr])
    check(78,"B","H10 weekly t net05 (signal ISO week)",-3.73,round(t,4) if t else None,f"weeks={wk} claim weeks=253; entry-week grouping gives t=-3.139 (definition sensitivity)")
    ev = res["events"]["MAIN_W120_A30_V2_H10"]
    check(78,"C","H10 signals",4502,ev["signals"]); check(78,"C","H10 skip_entry",384,ev["skip_entry"])
    port = res["portfolio"]["MAIN_H10"]["cost0.005"]
    check(78,"C","H10 portfolio med05",0.2875,port["med"])
    check(78,"C","H10 portfolio mdd_med",-0.7536,port["mdd_med"])
    check(78,"C","H10 portfolio ntr_med",849,port["ntr_med"])

    # ---- 81/86: all-seed trades recompute (B) + summary (C) ----
    for item, arm, rep_med, rep_mdd, rep_ntr in [(81,"EXCL30",2.9348,-0.2209,658),(86,"EX_R20HI",2.7438,-0.1957,658)]:
        d = os.path.join(ROOT, DIRS[item]); res = json.load(open(f"{d}/results.json"))
        arms = res if item==81 else res["arms"]
        for a in ("BASE", arm):
            tr = read_csv(f"{d}/trades_{a}.csv")
            byseed = defaultdict(list)
            for r in tr: byseed[r["seed"]].append(float(r["r"])-0.005)
            nmed = st.median(len(v) for v in byseed.values())
            mean_net = st.mean(x for v in byseed.values() for x in v)
            win = st.mean(1.0 if x>0 else 0.0 for v in byseed.values() for x in v)
            # slot reconstruction: 8 slots, each trade 1/8 of equity, sequential compounding
            terms = [math.prod(1+x/8 for x in v) for v in byseed.values()]
            check(item,"B",f"{a} seeds",30,len(byseed))
            check(item,"B",f"{a} median trades/seed",675 if a=="BASE" else rep_ntr,nmed)
            check(item,"B",f"{a} mean net05 all trades",0.0135 if a=="BASE" else None,round(mean_net,6),
                  "" if a=="BASE" else "no TODO claim; record only")
            check(item,"B",f"{a} win net05",0.518 if a=="BASE" else None,round(win,6))
            check(item,"B",f"{a} slot-reconstructed terminal median (1/8/trade) vs reported "
                  f"{2.5349 if a=='BASE' else rep_med}",None,round(st.median(terms),6),
                  "diagnostic only: trades lack daily MTM equity curve; naive compounding "
                  "overstates by ignoring cash drag/overlap, terminal judged at level A rerun")
        check(item,"C",f"{arm} med05 results",rep_med,arms[arm]["cost0.005"]["med"])
        check(item,"C",f"{arm} mdd_med results",rep_mdd,arms[arm]["cost0.005"]["mdd_med"])
        check(item,"C","BASE med05 results",2.5349,arms["BASE"]["cost0.005"]["med"])
        check(item,"C","BASE mdd_med results",-0.2157,arms["BASE"]["cost0.005"]["mdd_med"])
    d86 = os.path.join(ROOT, DIRS[86]); summ = {r["feature"]:r for r in read_csv(f"{d86}/summary.csv")}
    check(86,"C","vol20 AUC summary",0.8184,float(summ["vol20"]["auc"]))
    tr86 = read_csv(f"{d86}/trades_BASE.csv")
    check(86,"B","BASE crash30 trades (claim 0)",0,sum(1 for r in tr86 if str(r["crash30"]).lower()=="true"))

    # ---- A: rerun comparisons ----
    for item in DRAW: rerun_compare(item)

    flags = [r for r in ROWS if r["flag"]=="FLAG>5%"]
    unv = [r for r in ROWS if r["flag"]=="UNVERIFIED"]
    print(f"\nSUMMARY checks={len(ROWS)} ok={sum(1 for r in ROWS if r['flag']=='ok')} "
          f"flag>5%={len(flags)} unverified/record={len(unv)}")
    for r in flags: print(" FLAG", r)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audit.csv")
    with open(out,"w",newline="") as f:
        w = csv.DictWriter(f, fieldnames=["item","level","metric","reported","recomputed","diff_pct","flag","note"])
        w.writeheader(); w.writerows(ROWS)
    print("WROTE", out)

if __name__ == "__main__":
    main()
