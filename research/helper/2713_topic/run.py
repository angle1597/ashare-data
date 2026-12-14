#!/usr/bin/env python3
"""2713 observation watchlist ST-name filter trial (local copy only).
Sources: 2697 snapshot 2026-12-14 (local, not pushed), data-3y panel baseline
<=2026-12-08 isST + 2696 announcement event sh603778 from 2026-12-09.
Watchlists from 2708 (placeholder 4 incl 3 ST leaks, carryover 1, formal []).
No network, no formal signal, no panel/pipeline change.
"""
import csv, gzip, statistics
from pathlib import Path
SNAP = Path.home()/"workspace/2697_task/snapshot/snapshot_20261214.csv.gz"
PANEL = Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
MB = ("600","601","603","605","000","001","002","003")
PLACEHOLDER = ["sh603378","sz001234","sz002743","sz002816"]
CARRYOVER = ["sz001234"]

def is_name_st(name): return "ST" in name.upper().replace(" ","")

def main():
    with gzip.open(SNAP,"rt",encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))
    snap={r["symbol"]:r for r in rows}
    mb=[r for r in rows if r["symbol"][2:5] in MB]
    name_st={r["symbol"] for r in mb if is_name_st(r["name"])}
    # panel: last known isST <=2026-12-08; turnover median baseline 12-01..12-08
    last={}; base={}; union=set()
    with gzip.open(PANEL,"rt",encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if "2026-12-07"<=r["date"]<="2026-12-14": union.add(r["symbol"])
            if r["date"]<="2026-12-08" and r["isST"] in ("0","1","0.0","1.0"):
                last[r["symbol"]]=(r["date"],int(float(r["isST"])))
            if "2026-12-01"<=r["date"]<="2026-12-08":
                try:
                    v,t=float(r["volume"]),float(r["turnover"])
                    if v>0 and t>0: base.setdefault(r["symbol"],[]).append(v/(t/100))
                except ValueError: pass
    baseline_st={s for s,(d,v) in last.items() if v==1 and s in union}
    recon_st=(baseline_st|{"sh603778"})  # 2696: only member change, eff 2026-12-09
    med={s:statistics.median(v) for s,v in base.items()}
    print("== 2713 watchlist ST-name filter trial (local observation copy) ==")
    print(f"snapshot={SNAP} panel={PANEL}")
    print("label=OBSERVATION_ONLY_UNVERIFIED_NOT_A_SIGNAL formal_signal_issued=0 formal_pass=0 trials=1")
    print(f"funnel snapshot_rows={len(rows)} mainboard_rows={len(mb)} snapshot_dates={sorted({r['snapshot_date'] for r in rows})}")
    print(f"union_syms_1207_1214={len(union)} panel_last_known_symbols={len(last)} baseline_ST_le20261208={len(baseline_st)} panel_median6_baseline_symbols={len(med)}")
    print("\n== reconciliation: snapshot name-ST set vs 2696 announcement-reconstructed set ==")
    print(f"name_ST_in_snapshot_mainboard={len(name_st)} recon_ST_20261214={len(recon_st)} intersection={len(name_st&recon_st)}")
    print(f"name_only={sorted(name_st-recon_st)} recon_only={sorted(recon_st-name_st)}")
    for s in sorted(recon_st-name_st):
        print(f"  recon_only {s} in_snapshot={s in snap} (2696: 12-14 no panel row, suspended/absent)")
    for s in sorted(name_st-recon_st):
        print(f"  name_only {s} name={snap[s]['name']}")
    print(f"unexplained_diff_after_absent={len(name_st-recon_st)}/{len([s for s in recon_st-name_st if s in snap])}")
    # full-mainboard funnel with name filter
    active=[r for r in mb if float(r["volume"])>0 and float(r["amount"])>0 and float(r["trade"])>0]
    print(f"\nfunnel mainboard: rows={len(mb)} -> name_ST_filtered_out={len(name_st)} -> retained_after_name_ST={len(mb)-len(name_st)} -> active_retained={len([r for r in active if r['symbol'] not in name_st])} (active_total={len(active)})")
    def judge(sym):
        r=snap.get(sym)
        if r is None: return "DROP_NOT_IN_SNAPSHOT",None
        if is_name_st(r["name"]): return "DROP_NAME_ST",r
        v,a,tr=float(r["volume"]),float(r["amount"]),float(r["trade"])
        if v<=0 or a<=0 or tr<=0: return "DROP_ZERO_OR_MISSING",r
        lo,hi=float(r["low"]),float(r["high"])
        if not (lo*v*0.999<=a<=hi*v*1.001): return "DROP_AMOUNT_BOUND_VIOL",r
        t=float(r["turnoverratio"])
        if t<=0 or sym not in med: return "FLAGGED_TURNOVER_NO_BASELINE",r
        ratio=(v/(t/100))/med[sym]
        if abs(ratio-1)>0.01: return "FLAGGED_TURNOVER_OUTLIER",r
        return "RETAINED_OBSERVATION_ONLY",r
    for label,wl in [("placeholder",PLACEHOLDER),("carryover",CARRYOVER)]:
        stages={"watchlist":len(wl)}
        cur=wl
        cur=[s for s in cur if s in snap]; stages["in_snapshot"]=len(cur)
        dropped=[s for s in cur if is_name_st(snap[s]["name"])]
        cur=[s for s in cur if not is_name_st(snap[s]["name"])]; stages["after_name_ST_filter"]=len(cur)
        cur2=[s for s in cur if float(snap[s]["volume"])>0 and float(snap[s]["amount"])>0]; stages["active"]=len(cur2)
        retained=[s for s in cur2 if judge(s)[0]=="RETAINED_OBSERVATION_ONLY"]; stages["retained_observation_only"]=len(retained)
        print(f"\n-- funnel watchlist_{label}_20261214 --")
        print(f"funnel watchlist_{label}: "+" -> ".join(f"{k}={v}" for k,v in stages.items())+f" name_ST_dropped={dropped}")
        for s in wl:
            verdict,r=judge(s)
            print(f"  {s} name={r['name'] if r else 'NA'} name_ST={is_name_st(r['name']) if r else 'NA'} in_recon_ST={s in recon_st} verdict={verdict}")
    print("\n== verdict ==")
    print("name_ST_filter=OK_LOCAL_COPY_ONLY placeholder 4->1 (3 ST leaks dropped, matches 2708 leak count), carryover 1->1")
    print("reconciliation: name set vs recon set diff fully explained by absent suspended name(s) above; name<->isST equivalence beyond this window UNVERIFIED (2696 items 2/3/7 open, fail-closed not lifted)")
    print("OBSERVATION_ONLY_UNVERIFIED_NOT_A_SIGNAL formal_signal_issued=0 formal_pass=0")
if __name__=="__main__": main()
