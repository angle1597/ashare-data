#!/usr/bin/env python3
"""469 合并模板: 按464规则 459正账(v2核心39列序不变)+455 COLD62事件层扩展(schema v3).
判别以442为准; COLD62 count_for_judge恒0; 442判别字段不由455填充. paper only, no orders, no repo push."""
import csv, os
HERE=os.path.dirname(os.path.abspath(__file__))
HIDDEN=os.path.abspath(os.path.join(HERE,"..",".."))
SRC459=os.path.join(HIDDEN,"helper-0717","459_ledger_v2")
SRC455=os.path.join(HIDDEN,"helper-20261212-0707","455_cold_1slot_ledger")
SRC464=os.path.join(HIDDEN,"helper-0727","464_ledger_v2_align")

def read_csv(path):
    with open(path,newline="") as f:
        r=list(csv.DictReader(f)); return (list(r[0].keys()) if r else []),r
def header(path):
    with open(path,newline="") as f: return next(csv.reader(f))

CORE=header(os.path.join(SRC459,"trades_v2_template.csv"))          # 39, order preserved
WEEKLY=header(os.path.join(SRC459,"weekly_v2_template.csv"))       # 13 unchanged
JUDGE=header(os.path.join(SRC459,"judge_snapshot_v2_template.csv")) # 20 unchanged
F455,ROWS455=read_csv(os.path.join(SRC455,"ledger_template.csv"))   # 40 fields, 8 example rows
_,ALIGN=read_csv(os.path.join(SRC464,"alignment.csv"))              # 66 rows

# 464 alignment relation=ext 的23列原样保留; 另4+1列为alignment冲突行merge_rule明示的保全列
# (signal_date仅作legacy信号日扩展列 / sell_notional标sell_assumed / nav_*扩展列保留 / stock_return_pct交叉校验源)
EXT23=[a["field_455"] for a in ALIGN if a["relation"]=="ext"]
EXT_KEEP=["legacy_signal_date","sell_notional_assumed","nav_return_cash_pct","nav_return_econ_pct","stock_return_pct"]
MERGED=CORE+EXT23+EXT_KEEP
# 442判别字段: 冷门行一律留空, 禁由455 nav/total换算 (464 H2/H8)
JUDGE_FIELDS_442=["net_ret_025","net_ret_05","net_ret_1","prev_close","open_ratio","rp60",
                  "is_st_tminus1","lu_def","seed","in_band","lu_date","signal_id"]
STATUS_MAP_455={"filled":None,"pending_entry":"candidate","occupied_skip":"skipped_busy",
                "dedup_skip":"candidate","unfilled_lot":"candidate"}  # filled看exit_price: 有->closed 无->open

def import_455(r):
    """455行 -> 合并行 (464规则2-6). 不猜entry_date, 代理价入signal_close, 假设卖出额只标assumed."""
    m={c:"" for c in MERGED}
    proxy = r["price_kind"]=="signal_close_proxy_pending_entry"
    m.update(trade_id="COLD62_"+r["ledger_id"], arm="", code=r["code"], name=r["name"],
             entry_date=r["entry_date"],  # 示例留空: price_kind内嵌日期禁解析猜填(S6)
             entry_price="" if proxy else r["entry_price"],
             signal_close=r["entry_price"] if proxy else "",
             selected=0, shared_signal=0, a95_only=0, exact_only=0,
             shares=r["shares"], notional=r["buy_notional"],
             exit_price=r["exit_price"], planned_exit_date=r["exit_date_plan"],
             raw_status=r["status"], legacy_strategy="COLD62", ledger_layer="event",
             count_for_judge=0, schema_version="v3",
             legacy_signal_date=r["signal_date"], sell_notional_assumed=r["sell_notional"],
             nav_return_cash_pct=r["nav_return_cash_pct"], nav_return_econ_pct=r["nav_return_econ_pct"],
             stock_return_pct=r["stock_return_pct"])
    if r["entry_date"] and r["code"]: m["signal_id"]=f"{r['entry_date']}_{r['code']}"
    if r["status"]=="filled":
        m["status"]="closed" if r["exit_price"] else "open"  # 禁默认closed(H1/H9)
    else:
        m["status"]=STATUS_MAP_455[r["status"]]
    if r["status"] in ("dedup_skip","unfilled_lot","occupied_skip"):
        m["skip_reason"]=r["status"]  # 禁映射not_selected(专指随机抽选未中)
    for c in EXT23: m[c]=r[c]
    m["raw_source"]=f"455:{r['ledger_id']}|note={r['note']}|cold62_exempt_exact_checks=1"
    if r["exit_price"] and m["entry_price"]:  # gross只由真实双价全精度重算; net_*冷门恒空
        m["gross_ret"]=repr(float(r["exit_price"])/float(m["entry_price"])-1)
    return m

def derive_count(r):
    return int(r.get("ledger_layer")=="single" and r.get("arm")=="EXACT"
               and str(r.get("selected"))=="1" and r.get("status")=="closed")

def validate_merged(r):
    e=[]
    if r.get("legacy_strategy")=="COLD62":
        if str(r.get("count_for_judge"))!="0": e.append("cold62_count_for_judge_not_0")
        if r.get("arm"): e.append("cold62_arm_not_blank")
        if r.get("ledger_layer")!="event": e.append("cold62_not_event_layer")
        if str(r.get("selected"))!="0": e.append("cold62_selected_not_0")
        if not str(r.get("trade_id","")).startswith("COLD62_"): e.append("cold62_trade_id_prefix")
        for c in JUDGE_FIELDS_442:  # signal_id仅entry_date核实后可有, 其余恒空
            if c=="signal_id":
                if r.get(c) and not r.get("entry_date"): e.append("signal_id_without_entry_date")
            elif r.get(c) not in ("",None): e.append(f"judge_field_filled_from_455:{c}")
        if r.get("status")=="closed" and not r.get("exit_price"): e.append("closed_without_exit_price")
        if r.get("gross_ret") not in ("",None):
            if not (r.get("entry_price") and r.get("exit_price")): e.append("gross_without_real_prices")
            elif abs(float(r["gross_ret"])-(float(r["exit_price"])/float(r["entry_price"])-1))>1e-12:
                e.append("gross_mismatch")
        # EXACT校验(开盘带/rp60/前收/ST/notional<=10000)对COLD62整行豁免, 豁免须标注(464规则6)
        if "cold62_exempt_exact_checks=1" not in str(r.get("raw_source","")): e.append("exempt_not_marked")
    if int(r.get("count_for_judge") or 0)!=derive_count(r): e.append("count_for_judge_mismatch")
    return e

def judge442(n,net_mean,weekly_t,stage=50):
    """442 verbatim (沿459): 维持 net>=+0.40% & t>=1.00; 退役 net<=0或t<=0; 其余延长/100退役."""
    if n<stage: return "RECORD_ONLY"
    if net_mean is None or weekly_t is None: return "INSUFFICIENT_DATA_NO_READ"
    if net_mean>=0.0040 and weekly_t>=1.00: return "MAINTAIN_TO_100" if stage==50 else "MAINTAIN"
    if net_mean<=0.0 or weekly_t<=0.0: return "RETIRE"
    return "INCONCLUSIVE_EXTEND_100" if stage==50 else "RETIRE"

def write_csv(fn,fields,rows):
    with open(os.path.join(HERE,fn),"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    assert header(os.path.join(HERE,fn))==fields

def main():
    assert (len(CORE),len(WEEKLY),len(JUDGE),len(F455),len(ALIGN))==(39,13,20,40,66)
    assert len(EXT23)==23 and len(MERGED)==39+23+5==67 and len(set(MERGED))==67
    assert MERGED[:39]==CORE  # v2核心39列序不变(464规则7)
    print(f"FIELD_COUNT core459={len(CORE)} weekly459={len(WEEKLY)} judge459={len(JUDGE)} "
          f"ledger455={len(F455)} ext23={len(EXT23)} ext_keep={len(EXT_KEEP)} merged_trades={len(MERGED)} schema=v3")
    print("TEST core_order PASS merged[:39]==trades_v2_39 weekly13_unchanged=1 judge20_unchanged=1")

    merged=[import_455(r) for r in ROWS455]
    write_csv("trades_merged_v3_template.csv",MERGED,merged)
    write_csv("weekly_merged_template.csv",WEEKLY,[])
    write_csv("judge_snapshot_merged_template.csv",JUDGE,[])
    for m in merged: assert validate_merged(m)==[],(m["trade_id"],validate_merged(m))
    assert all(str(m["count_for_judge"])=="0" for m in merged)
    st={}
    for m in merged: st[m["status"]]=st.get(m["status"],0)+1
    proxy=sum(1 for m in merged if m["signal_close"] and not m["entry_price"])
    print(f"IMPORT455 rows={len(merged)} status={dict(sorted(st.items()))} proxy_to_signal_close={proxy} "
          f"entry_date_blank={sum(1 for m in merged if not m['entry_date'])} "
          f"sell_assumed_kept={sum(1 for m in merged if m['sell_notional_assumed'])} gross_blank={sum(1 for m in merged if not m['gross_ret'])}")
    print(f"TEST cold62_count0 PASS rows={len(merged)} count_for_judge_all_0=1 arm_blank=1 ledger_layer=event selected=0")

    # 双计防护: 同信号A/B双行保留但judge计数恒0; trade_id唯一; 混入合成EXACT单仓计数不受冷门影响
    groups={}
    for m in merged: groups.setdefault((m["legacy_signal_date"],m["code"]),[]).append(m)
    assert len(groups)==4 and all(len(v)==2 for v in groups.values())
    assert len({m["trade_id"] for m in merged})==len(merged)
    synth_exact=[dict(ledger_layer="single",arm="EXACT",selected=1,status="closed",count_for_judge=1) for _ in range(3)]
    n_judge=sum(int(r["count_for_judge"]) for r in merged+synth_exact)
    assert n_judge==3
    print(f"TEST double_count_guard PASS signal_groups={len(groups)}x2books trade_id_unique={len(merged)} "
          f"judge_n_with_8cold_plus_3exact={n_judge} cold_contrib=0")

    # 442判别字段不由455填充: 示例行全空 + 合成满值455行(nav/total/stock_return齐全)导入后仍全空
    for m in merged:
        for c in JUDGE_FIELDS_442: assert m[c]=="",(m["trade_id"],c,m[c])
    full=dict(ROWS455[0]); full.update(status="filled",exit_price="22.00",stock_return_pct="8.75",
             nav_return_cash_pct="7.00",nav_return_econ_pct="6.80",total_per_notional_pct="0.2325")
    mf=import_455(full)
    assert mf["status"]=="closed" and abs(float(mf["gross_ret"])-(22.00/20.23-1))<1e-12
    assert all(mf[c]=="" for c in JUDGE_FIELDS_442 if c!="signal_id") and str(mf["count_for_judge"])=="0"
    assert validate_merged(mf)==[]
    print(f"TEST judge_fields_not_from_455 PASS fields={','.join(JUDGE_FIELDS_442)} all_blank_on_cold=1 "
          f"synthetic_closed_gross_recomputed={float(mf['gross_ret']):.6f} net_ret_05_still_blank=1")

    # 状态映射5: 合成455五状态全覆盖, raw_status保留, dedup禁not_selected, filled无exit禁closed
    cases=[("filled","","open",""),("filled","22.00","closed",""),("pending_entry","","candidate",""),
           ("occupied_skip","","skipped_busy","occupied_skip"),("dedup_skip","","candidate","dedup_skip"),
           ("unfilled_lot","","candidate","unfilled_lot")]
    for raw,exitp,exp,skip in cases:
        r=dict(ROWS455[0]); r.update(status=raw,exit_price=exitp)
        m=import_455(r)
        assert (m["status"],m["raw_status"],m["skip_reason"])==(exp,raw,skip),(raw,m["status"],m["skip_reason"])
        assert m["status"]!="not_selected" and validate_merged(m)==[]
    print("TEST status_map_455 PASS cases=6/6 filled_no_exit->open filled_exit->closed pending->candidate "
          "occupied->skipped_busy dedup->candidate+skip_reason unfilled->candidate+skip_reason raw_status_kept=1")

    # 篡改拒绝: count=1 / net由nav填充 / arm=EXACT / 假设额冒充closed / 豁免未标注
    tampers=[("count_for_judge","1","cold62_count_for_judge_not_0"),
             ("net_ret_05","0.07","judge_field_filled_from_455:net_ret_05"),
             ("arm","EXACT","cold62_arm_not_blank"),
             ("status","closed","closed_without_exit_price"),
             ("raw_source","455:x","exempt_not_marked")]
    for k,v,err in tampers:
        m=dict(merged[0]); m[k]=v
        assert err in validate_merged(m),(k,validate_merged(m))
    print(f"TEST tamper_reject PASS cases={len(tampers)}/{len(tampers)} count1/net_from_nav/arm_exact/fake_closed/unmarked_exempt all_rejected=1")

    # B账notional>10000豁免标注下通过, EXACT行不放宽(derive/校验分离)
    bmax=max(float(m["notional"]) for m in merged)
    assert bmax==12282.00 and all(validate_merged(m)==[] for m in merged)
    print(f"TEST exempt_marked PASS cold_notional_max={bmax:.2f} gt_10000_exempt_with_mark=1 exact_checks_not_relaxed=1")

    # 判别对齐442: 12分支含边界(沿459)
    jc=[(49,0.01,2.0,50,"RECORD_ONLY"),(50,0.0040,1.00,50,"MAINTAIN_TO_100"),
        (50,0.0040,0.99,50,"INCONCLUSIVE_EXTEND_100"),(50,0.0039,1.00,50,"INCONCLUSIVE_EXTEND_100"),
        (50,0.0,2.0,50,"RETIRE"),(50,0.01,0.0,50,"RETIRE"),(50,-0.001,2.0,50,"RETIRE"),
        (50,0.01,-0.5,50,"RETIRE"),(50,None,1.0,50,"INSUFFICIENT_DATA_NO_READ"),
        (100,0.0040,1.00,100,"MAINTAIN"),(100,0.002,0.5,100,"RETIRE"),(100,0.0,1.0,100,"RETIRE")]
    for n,mm,t,s,exp in jc: assert judge442(n,mm,t,s)==exp
    print(f"TEST judge_442 PASS branches={len(jc)}/{len(jc)} maintain=net>=+0.40%&t>=1.00 retire=net<=0|t<=0 count_basis=single_selected_closed_only cold62_count_for_judge=0")
    print("ALL_TESTS PASS merged_rows=8 paper_only=1 no_orders=1 no_repo_push=1")

if __name__=="__main__":
    main()
