#!/usr/bin/env python3
"""459 记录器v2: 按454冲突清单修449模板. 合成自测 only, paper only, no orders, no repo push."""
import csv, math, os, statistics
HERE=os.path.dirname(os.path.abspath(__file__))
SCHEMA="v2"

# ---- 449 core (order preserved; 454 C01: measured 28, not claimed 29) ----
TRADES_CORE="trade_id,arm,signal_id,entry_date,code,prev_close,open_ratio,entry_price,rp60,is_st_tminus1,lu_def,seed,n_candidates,selected,skip_reason,shared_signal,a95_only,exact_only,shares,notional,exit_date,exit_price,exit_deferred_days,gross_ret,net_ret_025,net_ret_05,net_ret_1,status".split(",")
# ---- v2 extensions (454 G01/C02/C03/C04/C06/C10/C11): appended, judge core untouched ----
TRADES_EXT="lu_date,name,planned_exit_date,in_band,raw_status,raw_source,legacy_strategy,signal_close,ledger_layer,count_for_judge,schema_version".split(",")
TRADES=TRADES_CORE+TRADES_EXT
WEEKLY_CORE="week_end,arm,nav_025,nav_05,nav_1,weekly_ret_05,ew_weekly_ret,weekly_excess_05,n_closed_cum,n_open".split(",")
WEEKLY_EXT="n_event_cum,n_single_closed_cum,schema_version".split(",")  # C04 separation
WEEKLY=WEEKLY_CORE+WEEKLY_EXT
JUDGE_CORE="read_stage,read_date,n_exact_closed,n_a95_closed,exact_net_mean_05,exact_weekly_t_vs_ew,n_weeks,exact_nav_05,a95_nav_05,nav_ratio_exact_a95,net_mean_diff_exact_a95,weekly_excess_diff_t,a95_only_n,a95_only_net_mean_05,verdict,disadvantage_flag".split(",")
JUDGE_EXT="n_exact_event_cum,n_a95_event_cum,count_basis,schema_version".split(",")
JUDGE=JUDGE_CORE+JUDGE_EXT
COUNT_BASIS="single_selected_closed_only"  # event layer never counts toward 50

# C06 unified status enum + legacy mapping (raw kept in raw_status)
STATUS_V2={"candidate","selected","open","closed","skipped_busy","not_selected"}
LEGACY_STATUS_MAP={"closed":"closed","pending_exit":"open","pending_entry":"candidate",
                   "not_in_band":"candidate","unfilled":"candidate"}  # 418/437 -> v2
ARMS={"EXACT","A95"}; LAYERS={"event","single"}

def write_template(fn, fields):
    with open(os.path.join(HERE,fn),"w",newline="") as f:
        csv.writer(f).writerow(fields)
    with open(os.path.join(HERE,fn)) as f:
        hdr=next(csv.reader(f))
    assert hdr==fields, (fn,hdr)
    return len(hdr)

def canonical_code(code):
    c=str(code).strip().lower()
    if c.startswith(("sh","sz")): return c
    assert c.isdigit() and len(c)==6, c
    return ("sh" if c[0] in "69" else "sz")+c  # R01: canonical carries prefix

def map_legacy(row):
    """418/437 row -> v2 fields. W4=A95 forced (C02); COLD62 excluded from judge ledger."""
    r=dict(row); legacy=r.get("legacy_strategy","")
    if legacy=="COLD62":
        r.update(arm="",ledger_layer="event",count_for_judge=0)
    elif legacy=="W4":
        assert r.get("arm") in ("",None,"A95"), "W4 must be arm=A95, never EXACT (C02)"
        r.update(arm="A95",lu_def="A95_R>=9.5%",ledger_layer="event",count_for_judge=0)
    raw=r.get("raw_status") or r.get("status","")
    if raw in LEGACY_STATUS_MAP:
        r["raw_status"]=raw; r["status"]=LEGACY_STATUS_MAP[raw]
        if raw=="not_in_band": r["in_band"]=0
        if raw=="unfilled" and not r.get("skip_reason"): r["skip_reason"]="unfilled_legacy"
    r["code"]=canonical_code(r["code"]) if r.get("code") else ""
    if r.get("entry_date") and r["code"]: r["signal_id"]=f"{r['entry_date']}_{r['code']}"
    r["schema_version"]=SCHEMA
    return r

def derive_count_for_judge(r):
    """C04: only single-layer, selected, closed, EXACT rows count toward full-50."""
    return int(r.get("ledger_layer")=="single" and r.get("arm")=="EXACT"
               and str(r.get("selected"))=="1" and r.get("status")=="closed")

def validate(r):
    e=[]
    if r.get("status") not in STATUS_V2: e.append("status_enum")
    if r.get("ledger_layer") not in LAYERS: e.append("ledger_layer")
    if r.get("legacy_strategy")=="W4" and r.get("arm")!="A95": e.append("w4_must_be_a95")
    if r.get("legacy_strategy")=="COLD62" and int(r.get("count_for_judge") or 0): e.append("cold62_in_judge")
    if r.get("ledger_layer")=="event" and int(r.get("count_for_judge") or 0): e.append("event_counts_for_judge")
    if int(r.get("count_for_judge") or 0)!=derive_count_for_judge(r): e.append("count_for_judge_mismatch")
    # C07: candidate/funnel rows exempt from band & lot checks; selected/open/closed strict
    if r.get("status") in ("selected","open","closed") and r.get("ledger_layer")=="single":
        if not (0.96<=float(r["open_ratio"])<=0.97): e.append("open_ratio_band")
        if float(r["rp60"])>0.5: e.append("rp60")
        if float(r["prev_close"])<3: e.append("prev_close_lt3")
        if str(r["is_st_tminus1"])=="1": e.append("st_tminus1")
        if int(r["shares"])<=0 or int(r["shares"])%100: e.append("lot100")
        if float(r["notional"])>10000: e.append("notional_gt_10000")
    if r.get("status")=="closed" and r.get("entry_price") and r.get("exit_price"):
        g=float(r["exit_price"])/float(r["entry_price"])-1  # R03 recompute from prices
        for k,c in (("net_ret_025",.0025),("net_ret_05",.005),("net_ret_1",.01)):
            if r.get(k) not in (None,"") and abs(float(r[k])-(g-c))>1e-9: e.append(f"net_mismatch_{k}")
    return e

def judge(n, net_mean, weekly_t, stage=50):
    """442 verbatim: maintain net>=+0.40% & t>=1.00; retire net<=0 or t<=0; else extend/retire@100."""
    if n<stage: return "RECORD_ONLY"
    if net_mean is None or weekly_t is None: return "INSUFFICIENT_DATA_NO_READ"
    if net_mean>=0.0040 and weekly_t>=1.00: return "MAINTAIN_TO_100" if stage==50 else "MAINTAIN"
    if net_mean<=0.0 or weekly_t<=0.0: return "RETIRE"
    return "INCONCLUSIVE_EXTEND_100" if stage==50 else "RETIRE"

def main():
    n_tr=write_template("trades_v2_template.csv",TRADES)
    n_wk=write_template("weekly_v2_template.csv",WEEKLY)
    n_jd=write_template("judge_snapshot_v2_template.csv",JUDGE)
    print(f"FIELD_COUNT trades_core={len(TRADES_CORE)} trades_ext={len(TRADES_EXT)} trades_v2={n_tr} "
          f"weekly_core={len(WEEKLY_CORE)} weekly_v2={n_wk} judge_core={len(JUDGE_CORE)} judge_v2={n_jd}")
    assert len(TRADES_CORE)==28, "454 C01: 449 core measured 28 (claimed 29 void)"
    assert (n_tr,n_wk,n_jd)==(39,13,20)
    print("TEST field_count PASS core28_not_29 ext11 trades39 weekly13 judge20 schema=v2")

    # status mapping: all 418/437 legacy values
    for raw,exp in LEGACY_STATUS_MAP.items():
        r=map_legacy({"code":"sz001318","entry_date":"2026-12-02","status":raw})
        assert r["status"]==exp and r["raw_status"]==raw and r["status"] in STATUS_V2
    r=map_legacy({"code":"001318","entry_date":"2026-12-02","status":"not_in_band"})
    assert r["in_band"]==0 and r["code"]=="sz001318" and r["signal_id"]=="2026-12-02_sz001318"
    print(f"TEST status_map PASS legacy5->{sorted(set(LEGACY_STATUS_MAP.values()))} raw_status_kept=1 funnel_in_band0=1 canonical_prefix=1")

    # W4=A95 annotation enforcement
    w4=map_legacy({"code":"sz002809","entry_date":"2026-12-04","status":"closed","legacy_strategy":"W4"})
    assert w4["arm"]=="A95" and w4["count_for_judge"]==0 and w4["ledger_layer"]=="event"
    try:
        map_legacy({"code":"sz002809","entry_date":"2026-12-04","status":"closed","legacy_strategy":"W4","arm":"EXACT"})
        raise AssertionError("W4+EXACT accepted")
    except AssertionError as ex:
        assert "W4" in str(ex)
    cold=map_legacy({"code":"sz000001","entry_date":"2026-12-04","status":"pending_entry","legacy_strategy":"COLD62"})
    assert cold["count_for_judge"]==0 and cold["arm"]==""
    print("TEST w4_a95 PASS w4_arm=A95 count_for_judge=0 w4_exact_rejected=1 cold62_excluded=1")

    # event vs single counting separation (synthetic): event rows never inflate n
    base=dict(prev_close=10.0,open_ratio=0.965,entry_price=9.65,rp60=0.3,is_st_tminus1=0,
              shares=1000,notional=9650,exit_price=9.80,net_ret_025=9.80/9.65-1-0.0025,
              net_ret_05=9.80/9.65-1-0.005,net_ret_1=9.80/9.65-1-0.01,legacy_strategy="")
    rows=[]
    for i in range(13):  # event layer, like 418 in-band unique rows
        rows.append({**base,"arm":"A95","status":"closed","selected":0,"ledger_layer":"event","count_for_judge":0})
    for i in range(3):   # single EXACT selected closed -> counts
        rows.append({**base,"arm":"EXACT","status":"closed","selected":1,"ledger_layer":"single","count_for_judge":1})
    rows.append({**base,"arm":"A95","status":"closed","selected":1,"ledger_layer":"single","count_for_judge":0})
    rows.append({**base,"arm":"EXACT","status":"not_selected","selected":0,"ledger_layer":"single","count_for_judge":0})
    rows.append({**base,"arm":"EXACT","status":"skipped_busy","selected":0,"ledger_layer":"single","count_for_judge":0})
    rows.append({**base,"arm":"EXACT","status":"open","selected":1,"ledger_layer":"single","count_for_judge":0})
    for r in rows: assert validate(r)==[], validate(r)
    n_event=sum(r["ledger_layer"]=="event" for r in rows)
    n_judge=sum(int(r["count_for_judge"]) for r in rows)
    assert (n_event,n_judge)==(13,3)
    bad={**base,"arm":"EXACT","status":"closed","selected":1,"ledger_layer":"event","count_for_judge":1}
    assert "event_counts_for_judge" in validate(bad)
    print(f"TEST count_separation PASS event_n={n_event} judge_n={n_judge} a95_single_closed_not_counted=1 not_selected/skipped_busy/open_not_counted=1")

    # C07 candidate exemption vs selected strictness
    cand={**base,"arm":"EXACT","status":"candidate","selected":0,"ledger_layer":"single","count_for_judge":0,
          "open_ratio":0.99,"shares":0,"notional":0,"in_band":0}
    assert validate(cand)==[]
    sel={**cand,"status":"selected","selected":1}
    assert {"open_ratio_band","lot100"}<=set(validate(sel))
    print("TEST candidate_exempt PASS candidate_errors=0 selected_errors=open_ratio_band,lot100")

    # judge alignment with 442 incl. boundaries (synthetic)
    cases=[(49,0.01,2.0,50,"RECORD_ONLY"),(50,0.0040,1.00,50,"MAINTAIN_TO_100"),
           (50,0.0040,0.99,50,"INCONCLUSIVE_EXTEND_100"),(50,0.0039,1.00,50,"INCONCLUSIVE_EXTEND_100"),
           (50,0.0,2.0,50,"RETIRE"),(50,0.01,0.0,50,"RETIRE"),(50,-0.001,2.0,50,"RETIRE"),
           (50,0.01,-0.5,50,"RETIRE"),(50,None,1.0,50,"INSUFFICIENT_DATA_NO_READ"),
           (100,0.0040,1.00,100,"MAINTAIN"),(100,0.002,0.5,100,"RETIRE"),(100,0.0,1.0,100,"RETIRE")]
    for n,m,t,s,exp in cases: assert judge(n,m,t,s)==exp,(n,m,t,s,judge(n,m,t,s))
    print(f"TEST judge_442 PASS branches={len(cases)}/{len(cases)} maintain=net>=+0.40%&t>=1.00 retire=net<=0|t<=0 boundary_inclusive=1")

    # end-to-end synthetic 50 single EXACT closed: net mean from prices, weekly t
    nets=[0.006 if i%2==0 else 0.004 for i in range(50)]  # mean +0.50%
    excess=[0.01,-0.005,0.012,0.002,0.008,-0.002,0.009,0.004]
    wt=statistics.mean(excess)/(statistics.stdev(excess)/math.sqrt(len(excess)))
    verdict=judge(50,statistics.mean(nets),wt,50)
    print(f"SYNTH50 n=50 net_mean_05={statistics.mean(nets):+.4%} weekly_t={wt:.4f} verdict={verdict} synthetic_only=1")
    assert verdict=="MAINTAIN_TO_100"
    print(f"COUNT_BASIS {COUNT_BASIS} event_layer_counts_toward_50=0")
    print("ALL_TESTS PASS synthetic_only=1 paper_only=1 no_orders=1 no_repo_push=1")

if __name__=="__main__":
    main()
