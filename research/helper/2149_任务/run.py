#!/usr/bin/env python3
"""2149 三件串联干跑: 2144入账生成器 -> 2145 W4双账记录器 -> 2146 48字段独立校验器.
构造一日(2026-12-14)混合信号, 全链路计数核对, 任一环不一致写明断点.
只干跑: 不真抓取、不联网、不下单. 前置口径源于PAT拉取的2144/2145/2146 report.md+run.py(均200).
适配规则为本项显式定义(上游未定版处标未核实, 不冒充上游规格):
 A1: 2145只接收W4腿terminal in {FILLED,ATTEMPT_UNFILLED}(attempts); PRECHECK_FAIL/NOT_ISSUED不入双账.
 A2: 2146只接收62腿FILLED的离场行(TRADE_EXIT, leg恒62/action恒RECORD_ONLY); 其余腿无合法行型.
"""
import copy
from collections import Counter

checks=[]
def chk(name, ok, detail=""):
    checks.append((name,bool(ok),detail)); print(f"CHECK {name} {'PASS' if ok else 'FAIL'} {detail}")

# ---------- 环1: 2144 classify (口径复述) ----------
def classify(sig):
    if not sig.get("issued",True): return ("NOT_ISSUED",["GATE_CLOSED"])
    reasons=[]
    if sig.get("isst_blank_1209_1211"): reasons.append("ISST_BLANK_1209_1211")
    reasons+=sig.get("precheck_fail_reasons",[])
    if sig.get("recorder")=="C2a": reasons.append("RECORDER_C2A")
    if reasons:
        extra=[sig["fill"]] if sig.get("fill") in ("sealed","suspended") else []
        return ("PRECHECK_FAIL",reasons+extra)
    if sig.get("recorder")=="C2b": return ("ATTEMPT_UNFILLED",["RECORDER_C2B"])
    if sig.get("fill")=="filled": return ("FILLED",[])
    return ("ATTEMPT_UNFILLED",[sig.get("fill") or "UNFILLED"])

# 构造一日混合信号10条: 62腿3 + W4腿5 + 正式09:32腿2; 恐慌腿A零发出(有心跳+评估证据)
S=lambda id,leg,**kw: dict(id=id,leg=leg,**kw)
signals=[
 S("62-1","62",fill="filled",code="600101"),
 S("62-2","62",isst_blank_1209_1211=True,fill="sealed",code="600102"),
 S("62-3","62",fill="sealed",code="600103"),
 S("W4-000001","W4",fill="filled",code="000001",open_ratio=0.962,rp60=0.30,entry=10.0,exit=10.10),
 S("W4-600002","W4",fill="filled",code="600002",open_ratio=0.968,rp60=0.45,entry=10.0,exit=9.90),
 S("W4-600003","W4",fill="sealed",code="600003",open_ratio=0.965,rp60=0.40),
 S("W4-600004","W4",isst_blank_1209_1211=True,code="600004",open_ratio=0.964,rp60=0.20),
 S("W4-600005","W4",issued=False,code="600005",open_ratio=0.963,rp60=0.25),
 S("0932-1","正式09:32",recorder="C2a",code="600201"),
 S("0932-2","正式09:32",fill="filled",code="600202"),
]
panic_day=dict(leg="恐慌",heartbeat=True,evaluated=True,signals=[])  # 2144: A zero_days=1
for s in signals: s["terminal"],s["reasons"]=classify(s); print(f"RING1 {s['id']} leg={s['leg']} terminal={s['terminal']} reasons={s['reasons']}")
term=Counter(s["terminal"] for s in signals)
issued=sum(term[k] for k in ("PRECHECK_FAIL","ATTEMPT_UNFILLED","FILLED"))
attempts=term["ATTEMPT_UNFILLED"]+term["FILLED"]
print(f"RING1 TERMINAL {dict(term)} constructed={len(signals)} issued={issued} attempts={attempts} filled={term['FILLED']} panic_kind=A zero_days=1")
chk("ring1_unique_terminal", sum(term.values())==len(signals)==10 and len({s['id'] for s in signals})==10)
chk("ring1_counts", (term["FILLED"],term["PRECHECK_FAIL"],term["ATTEMPT_UNFILLED"],term["NOT_ISSUED"])==(4,3,2,1), str(dict(term)))
chk("ring1_partition", issued==term["PRECHECK_FAIL"]+attempts and attempts==6 and issued==9, f"issued={issued} attempts={attempts}")
w4=[s for s in signals if s["leg"]=="W4"]; w4_term=Counter(s["terminal"] for s in w4)
print(f"RING1 W4 {dict(w4_term)} issued={len(w4)-w4_term['NOT_ISSUED']} attempts={w4_term['FILLED']+w4_term['ATTEMPT_UNFILLED']}")
chk("ring1_w4_counts",(w4_term["FILLED"],w4_term["ATTEMPT_UNFILLED"],w4_term["PRECHECK_FAIL"],w4_term["NOT_ISSUED"])==(2,1,1,1))

# ---------- 环2: 2145 双账记录器 (20字段, spec 2145-v1) ----------
def run_recorder(rows, primary):
    assert primary in ("band","seq",None)
    rows=sorted(rows,key=lambda r:(r["date"],r["code"])); seen=False
    for r in rows:
        in_band=0.96<=r["open_ratio"]<=0.97 and r["rp60"]<=0.5
        r["band_recorded"]=in_band; r["band_counted"]=in_band and r["fill_status"]=="filled"
        r["seq_candidate"]=r["seq_recorded"]=r["seq_counted"]=False; r["seq_skip_reason"]=None
        if not in_band: r["seq_skip_reason"]="out_of_band"
        elif seen: r["seq_skip_reason"]="same_day_not_first"
        else:
            r["seq_candidate"]=r["seq_recorded"]=True; seen=True
            if r["fill_status"]=="filled": r["seq_counted"]=True
            else: r["seq_skip_reason"]="unfilled_no_promotion"
        r["is_primary_counted"]= r["band_counted"] if primary=="band" else r["seq_counted"] if primary=="seq" else False
        r["primary_ledger"]=primary; r["spec_version"]="2145-v1"
        r["net_return"]=(r["exit_price"]/r["entry_price"]-1-0.005) if r["fill_status"]=="filled" and r.get("entry_price") and r.get("exit_price") else None
    return rows
def to_recorder(s):
    return dict(signal_id=f"2026-12-14_{s['code']}",date="2026-12-14",day_index=0,code=s["code"],
        open_ratio=s["open_ratio"],rp60=s["rp60"],sort_key=("2026-12-14",s["code"]),
        fill_status="filled" if s["terminal"]=="FILLED" else "sealed",
        entry_price=s.get("entry"),exit_price=s.get("exit"))
feed=[to_recorder(s) for s in w4 if s["terminal"] in ("FILLED","ATTEMPT_UNFILLED")]  # 适配A1
print(f"RING2 adapter_A1 feed={len(feed)} excluded_precheck={w4_term['PRECHECK_FAIL']} excluded_not_issued={w4_term['NOT_ISSUED']}")
for primary in (None,"seq","band"):
    rows=run_recorder(copy.deepcopy(feed),primary)
    c=dict(band_recorded=sum(r["band_recorded"] for r in rows),band_counted=sum(r["band_counted"] for r in rows),
           seq_candidate=sum(r["seq_candidate"] for r in rows),seq_counted=sum(r["seq_counted"] for r in rows),
           primary_counted=sum(r["is_primary_counted"] for r in rows))
    print(f"RING2 primary={primary} rows={len(rows)} {c} seq_pick={[r['code'] for r in rows if r['seq_candidate']]}")
    if primary is None: base=rows; base_c=c
    chk(f"ring2_primary_{primary}", c["band_recorded"]==3 and c["band_counted"]==2 and c["seq_candidate"]==1 and c["seq_counted"]==1
        and c["primary_counted"]=={None:0,"seq":1,"band":2}[primary], str(c))
chk("ring2_feed_eq_w4_attempts", len(feed)==w4_term["FILLED"]+w4_term["ATTEMPT_UNFILLED"]==3)
chk("ring2_band_counted_eq_w4_filled", base_c["band_counted"]==w4_term["FILLED"]==2)
chk("ring2_seq_pick_code_asc_first", [r["code"] for r in base if r["seq_candidate"]]==["000001"])
# 负探针: 若天真把W4全部issued(含事前失败)喂入, band_recorded=4 != attempts=3 -> 断点1(适配A1必要性)
naive=run_recorder([to_recorder({**s,"terminal":"FILLED" if s["terminal"]=="PRECHECK_FAIL" else s["terminal"]}) if False else
    dict(signal_id=f"2026-12-14_{s['code']}",date="2026-12-14",day_index=0,code=s["code"],open_ratio=s["open_ratio"],rp60=s["rp60"],
         sort_key=("2026-12-14",s["code"]),fill_status="filled" if s["terminal"]=="FILLED" else "sealed",
         entry_price=s.get("entry"),exit_price=s.get("exit")) for s in w4 if s["terminal"]!="NOT_ISSUED"],None)
print(f"BREAKPOINT1 naive_feed_all_issued rows={len(naive)} band_recorded={sum(r['band_recorded'] for r in naive)} vs ring1_w4_attempts=3 -> 事前失败被band账误记, 必须A1过滤(上游未定版,未核实)")
chk("breakpoint1_naive_mismatch_detected", sum(r["band_recorded"] for r in naive)==4!=3)

# ---------- 环3: 2146 48字段独立校验器 (字段名转录2146 run.py) ----------
F2129=["check_month","check_date","ind_through","leg","sel126","sel252","f_act126","prev_state","state","w_full","w_half","w_nostop","counted","shadow_month_factor","nav_leg_full","nav_leg_half","nav_leg_nostop","nav_combo_full","nav_combo_half","nav_combo_nostop","episode_id","episode_shadow_factor","verdict","forgone_full","forgone_half","exec_executable","exec_filled","exec_slippage","half_lot_feasible","data_status","notes"]
F2135=["trade_seq","exit_date","net_ret","nav","peak_nav","consec_loss","dd_from_peak","trigger_k3","trigger_k4","trigger_k5","trigger_k6","trigger_dd10","trigger_dd15","trigger_dd20","first_trigger_any","action"]
MERGED=["row_kind"]+F2129+F2135; MONTH_ONLY=set(F2129)-{"leg","data_status","notes"}; TRADE_ONLY=set(F2135)
def validate(rows):
    errs=[]; seen=set()
    for i,r in enumerate(rows):
        if not isinstance(r,dict): errs.append(f"row{i}:NOT_A_DICT"); continue
        for f in sorted(set(MERGED)-set(r)): errs.append(f"row{i}:MISSING_FIELD:{f}")
        for f in sorted(set(r)-set(MERGED)): errs.append(f"row{i}:EXTRA_FIELD:{f}")
        kind=r.get("row_kind")
        if kind not in ("MONTH_CHECK","TRADE_EXIT"): errs.append(f"row{i}:BAD_ROW_KIND:{kind!r}"); continue
        for f in sorted(TRADE_ONLY if kind=="MONTH_CHECK" else MONTH_ONLY):
            if r.get(f) is not None: errs.append(f"row{i}:CROSS_FILL:{kind}:{f}")
        if r.get("leg") is None: errs.append(f"row{i}:SHARED_NULL:leg")
        if r.get("data_status") is None: errs.append(f"row{i}:SHARED_NULL:data_status")
        if kind=="TRADE_EXIT":
            if r.get("leg")!="62": errs.append(f"row{i}:BREAKER_LEG_NOT_62:{r.get('leg')!r}")
            if r.get("action")!="RECORD_ONLY": errs.append(f"row{i}:ACTION_NOT_RECORD_ONLY")
            key=("TRADE_EXIT",r.get("trade_seq"))
        else:
            if r.get("check_month")=="2026-12" and r.get("counted")!=0: errs.append(f"row{i}:DEC2026_COUNTED_NOT_0")
            key=("MONTH_CHECK",r.get("check_month"),r.get("leg"))
        if key in seen: errs.append(f"row{i}:DUPLICATE_KEY:{key}")
        seen.add(key)
    return errs
def blank(kind): r={f:None for f in MERGED}; r["row_kind"]=kind; return r
chk("ring3_field_counts",(len(F2129),len(F2135),len(MERGED))==(31,16,48) and len(set(MERGED))==48)
# 适配A2: 信号日当日无离场 -> 合法TRADE_EXIT=0行(空表结构合法,2146口径); 62填充1笔须待离场日才入
filled=[s for s in signals if s["terminal"]=="FILLED"]
legal_day0=[]; errs0=validate(legal_day0)
print(f"RING3 signal_day legal_rows={len(legal_day0)} errs={errs0} filled_total={len(filled)} filled_by_leg={dict(Counter(s['leg'] for s in filled))}")
chk("ring3_empty_table_legal", errs0==[])
# 离场探针: 62-1构造离场行(合成net_ret/nav, 非真实)应通过
t=blank("TRADE_EXIT"); t.update(leg="62",trade_seq=1,exit_date="2026-12-21",net_ret=0.01,nav=1.01,peak_nav=1.01,
    consec_loss=0,dd_from_peak=0.0,trigger_k3=0,trigger_k4=0,trigger_k5=0,trigger_k6=0,trigger_dd10=0,
    trigger_dd15=0,trigger_dd20=0,first_trigger_any=None,action="RECORD_ONLY",
    data_status="CONSTRUCTED_DRYRUN",notes="2149构造离场探针")
errs_t=validate([t]); print(f"RING3 62_exit_probe errs={errs_t}")
chk("ring3_62_exit_probe_pass", errs_t==[])
# 断点2: W4/正式填充3笔无合法行型: leg=W4的TRADE_EXIT被校验器拒绝; 带signal_id等双账字段=EXTRA_FIELD
bad=copy.deepcopy(t); bad.update(leg="W4",trade_seq=2)
errs_bad=validate([bad]); print(f"BREAKPOINT2 w4_as_trade_exit errs={errs_bad}")
chk("breakpoint2_w4_leg_rejected", any("BREAKER_LEG_NOT_62" in e for e in errs_bad))
bad2=copy.deepcopy(t); bad2.update(trade_seq=3,signal_id="2026-12-14_000001",band_counted=True,seq_counted=True,terminal="FILLED")
errs_bad2=validate([bad2]); print(f"BREAKPOINT2 dual_ledger_fields errs={errs_bad2}")
chk("breakpoint2_extra_fields_rejected", sum("EXTRA_FIELD" in e for e in errs_bad2)==4)
unenterable=[s["id"] for s in filled if s["leg"]!="62"]
print(f"BREAKPOINT2 filled_total=4 enterable_62_exit=1 unenterable={unenterable} count={len(unenterable)} -> 48字段表为62影子账, W4双账/正式腿填充无损入账不可能(须新row_kind或独立W4账, 上游未定版未核实)")
chk("breakpoint2_unenterable_count", len(unenterable)==3 and len(filled)==4)

# ---------- 全链路计数核对 ----------
print(f"CHAIN constructed=10 issued=9 attempts=6 filled=4 | ring2_feed=3 band_recorded=3 band_counted=2 seq_counted=1 primary(None)=0 | ring3_day0_rows=0 exit_probe_rows=1 unenterable_filled=3")
chk("chain_reconcile_ring1_ring2", attempts==6 and len(feed)==3 and base_c["band_counted"]==2)
chk("chain_breakpoint_ring3_documented", len(unenterable)==3)  # 不一致已定位, 非静默丢弃
p=sum(1 for _,ok,_ in checks if ok)
print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p}")
assert p==len(checks)
