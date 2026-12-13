#!/usr/bin/env python3
"""2132 补丁记录器全链路干跑:2127补丁版+2128单次计数分区重跑2123的12信号。
只干跑:构造信号/构造价(复用2123构造),非真实行情;不联网、不真抓取、不装工作流、不下单。
链路:2123同12信号 -> 2127 recorder_patched.build_leg入账20字段(HF源,默认end,
  bars含09:30竞价bar+09:31首分钟bar,验不误取竞价bar)
     -> 2128分区终类(事前失败=不可执行;封死/停牌/不可核实=尝试未填充;其余填充)
     -> 三指标(可执行/填充/滑点,分腿+ALL仅描述) -> 2117判停表(两率各按自身分母里程碑)。
对照:2128口径预期可执行10/12、填充7/10;2123旧读法8/12、7/8;滑点中位+0.1000%(n=6)不变。
判停fixture与2123/2128同界;分歧场景沿2128。真实率未核实,不报过线。
"""
import ast, importlib.util, math, os, statistics, warnings

HERE = os.path.dirname(os.path.abspath(__file__))
# 补丁版定位:仓库布局 ../2127_任务/ 优先;本地hidden布局回退(不复制补丁本体)
CANDS = [os.path.join(HERE, "..", "2127_任务", "recorder_patched.py"),
         os.path.join(HERE, "..", "..", "helper-0207-1214", "2127_任务", "recorder_patched.py")]
REC_PATH = next((p for p in CANDS if os.path.exists(p)), None)
assert REC_PATH, f"recorder_patched.py not found in {CANDS}"
spec = importlib.util.spec_from_file_location("recorder_patched2127", REC_PATH)
rec = importlib.util.module_from_spec(spec); spec.loader.exec_module(rec)

DAY = "2026-12-14"  # 构造模拟日,非真实交易记录

# ---- 2123同12信号构造 + 2128分区标注(pre_fail/fill_fail) ----
# slip目标(%):买 first=auction*(1+slip/100);卖 first=auction*(1-slip/100),auction统一10.00
def leg(sid, stratum, side, code, pre_fail, fill_fail, reason,
        status=None, auction=10.0, first=None):
    return dict(sid=sid, stratum=stratum, side=side, code=code, pre_fail=pre_fail,
                fill_fail=fill_fail, reason=reason, status=status,
                auction=auction, first=first)

SIGNALS = [
    leg("S01","62_entry","buy","600001",None,None,"filled",first=10.008),                    # +0.08
    leg("S02","62_entry","buy","600002",None,"sealed_limit_up","sealed_limit",status="sealed_limit",first=10.0),
    leg("S03","62_entry","buy","600003","ineligible_ST",None,"ineligible_ST_misinclusion",status="not_executed"),
    leg("S04","W4","buy","600004",None,None,"filled",first=10.02),                           # +0.20
    leg("S05","W4","buy","600005",None,None,"filled",first=9.995),                           # -0.05
    leg("S06","W4","buy","600006",None,None,"filled_missing_first_min",first=None),          # 填充但首分钟缺失
    leg("S07","W4","buy","600007","band_outside",None,"band_outside_0.96_0.97",status="not_executed"),
    leg("S08","PANIC_entry","buy","600008",None,None,"filled",first=10.018),                 # +0.18
    leg("S09","PANIC_entry","buy","600009",None,"suspended","suspended",status="suspended",auction=None),
    leg("S10","formal0932","buy","600010",None,None,"filled",first=10.004),                  # +0.04
    leg("S11","formal0932","buy","600011",None,"unverifiable","unverifiable_missing_auction",auction=None,first=10.01),
    leg("S12","62_exit","sell","600012",None,None,"filled",first=9.988),                     # 卖 +0.12
]

def terminal(s):  # 2128单次计数分区:事前优先,不双计
    if s["pre_fail"]: return "non_executable"
    if s["fill_fail"]: return "attempted_unfilled"
    return "filled"

# ---- 2127补丁版入账:HF源默认end,bars含09:30竞价bar(收=竞价价)+09:31bar ----
rows, warn_count = [], 0
for s in SIGNALS:
    inp = dict(trade_id=f"SIM2132-{s['sid']}", leg_id=f"SIM2132-{s['sid']}-{s['side']}",
               strategy_id=s["stratum"], signal_date="2026-12-11", leg_date=DAY,
               side=s["side"], code=s["code"], signal_price=10.0,
               auction_price=s["auction"], auction_source="sim_snapshot 09:25:00",
               close_price=10.05, price_source="sim_daily_raw",
               notes=f"simulated dry-run only; stratum={s['stratum']} reason={s['reason']}")
    if s["first"] is not None:
        auc = s["auction"] if s["auction"] is not None else 10.0
        inp["first_min"] = {"definition":"bar_close","source":"hf_1min",  # 不声明bar_label=默认end
                            "bars":[{"time":"09:30","close":auc},
                                    {"time":"09:31","close":s["first"]}]}
    elif s["sid"] == "S06":  # HF只有09:30竞价bar:记missing,不拿竞价bar冒充首分钟
        inp["first_min"] = {"definition":"bar_close","source":"hf_1min",
                            "bars":[{"time":"09:30","close":10.0}]}
    if s["status"]: inp["status"] = s["status"]
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always"); rows.append(rec.build_leg(inp)); warn_count += len(w)

print("== 2132 patched-recorder full-chain dry run (2127 patch + 2128 partition, 2123 12 signals) ==")
print(f"day={DAY} signals={len(SIGNALS)} recorder=2127 recorder_patched build_leg 20fields "
      f"first_min=hf_1min default bar_label=end metrics=2128 canonical partition")
print("\n[LEDGER signal -> 2128 terminal -> patched recorder]")
for s, r in zip(SIGNALS, rows):
    slip = f"{float(r['slippage_pct']):+.4f}" if r["slippage_pct"] != "" else "  blank"
    print(f"{s['sid']} {s['stratum']:<12} {s['side']:<4} code={s['code']} terminal={terminal(s):<20} "
          f"pre_fail={str(s['pre_fail']):<15} fill_fail={str(s['fill_fail']):<18} "
          f"valid_flag={r['valid_flag']} missing_reason={r['missing_reason']:<18} slippage_pct={slip}")

# ---- 三指标(2128口径;分腿判定层,ALL仅描述) ----
def metrics(sub):
    issued=len(sub); cats=[terminal(s) for s in sub]
    exe=sum(c!="non_executable" for c in cats); filled=sum(c=="filled" for c in cats)
    slips=sorted(float(r["slippage_pct"]) for s,r in zip(SIGNALS,rows)
                 if s in sub and r["slippage_pct"]!="")
    unver=sum(1 for s in sub if terminal(s)!="non_executable" and
              s["reason"].startswith(("unverifiable","filled_missing")))
    return dict(issued=issued,executable=exe,attempted=exe,filled=filled,
                unfilled=sum(c=="attempted_unfilled" for c in cats),non_exe=issued-exe,
                exec_rate=exe/issued if issued else None,
                fill_rate=filled/exe if exe else None,slips=slips,
                slip_median=statistics.median(slips) if slips else None,
                slip_gt015=sum(1 for x in slips if x>0.15),unverifiable=unver,
                unverifiable_rate=unver/exe if exe else None)

strata=["62_entry","W4","PANIC_entry","formal0932","62_exit"]
print("\n[METRICS 2128 partition, per stratum; ALL descriptive only]")
M={}
for st in strata+["ALL"]:
    sub=SIGNALS if st=="ALL" else [s for s in SIGNALS if s["stratum"]==st]
    m=metrics(sub); M[st]=m
    med=f"{m['slip_median']:+.4f}" if m["slip_median"] is not None else "n/a"
    print(f"{st:<12} issued={m['issued']} non_exe={m['non_exe']} executable/attempted={m['executable']} "
          f"exec_rate={m['exec_rate']:.4f} unfilled={m['unfilled']} filled={m['filled']} "
          f"fill_rate={m['fill_rate']:.4f} filled/issued={m['filled']/m['issued']:.4f} "
          f"slip_n={len(m['slips'])} slip_median%={med} slip_gt0.15={m['slip_gt015']} "
          f"unverifiable={m['unverifiable']}/{m['attempted']}={m['unverifiable_rate']:.4f}")
summ=rec.summarize(rows)
print(f"recorder_summarize n_legs={summ['n_legs']} n_valid={summ['n_valid']} "
      f"missing_rate={summ['missing_rate']:.4f} slippage_median={summ['slippage_median']:.4f} verdict={summ['verdict']}")
print("contrast 2123 old reading: exec=8/12=0.6667 fill=7/8=0.8750 (sealed/suspended hit exec); "
      "2128 canonical: exec=10/12 fill=7/10 (hit fill only); filled/issued=7/12 invariant")

# ---- 判停表(2117阈值不变,2128:两率各按自身分母里程碑) ----
def wilson(k,n,z=1.96):
    if n==0: return (0.0,1.0)
    ph=k/n; d=1+z*z/n; c=(ph+z*z/(2*n))/d
    h=z*math.sqrt(ph*(1-ph)/n+z*z/(4*n*n))/d
    return (max(0.0,c-h),min(1.0,c+h))
MILESTONES=(30,43,97,385)
def judge_rate(k,n,thr=0.90):
    if n not in MILESTONES: return "not_milestone_no_verdict"
    lo,hi=wilson(k,n)
    if hi<thr: return "STOP_wilson_upper_lt_0.90"
    if lo>=thr: return "EXEC_OK_wilson_lower_ge_0.90"
    return "inconclusive_continue"
def audit_rate(k,n): return "AUDIT_point_lt_0.95" if n and k/n<0.95 else "no_audit"
def judge_slippage(slips,n_buy,n_sell,unverifiable_rate=0.0):
    if unverifiable_rate>0.30: return "NO_JUDGMENT_missing_gt_0.30"
    if len(slips)<30 or n_buy<10 or n_sell<10: return "not_enough_valid_legs_no_verdict"
    med=statistics.median(slips)
    if med>0.15: return "DOWNGRADE_median_gt_0.15"
    if med>0.10: return "WARNING_median_in_0.10_0.15"
    return "CONSISTENT_median_le_0.10_proxy_only"

print("\n[STOP-LINE CHECK on simulated day: own denominators, below milestone 30]")
for st in strata:
    m=M[st]
    print(f"{st:<12} exec {m['executable']}/{m['issued']} judge={judge_rate(m['executable'],m['issued'])} "
          f"audit={audit_rate(m['executable'],m['issued'])} | fill {m['filled']}/{m['attempted']} "
          f"judge={judge_rate(m['filled'],m['attempted'])} audit={audit_rate(m['filled'],m['attempted'])}")
allm=M["ALL"]
day_slip=judge_slippage(allm["slips"],5,1,allm["unverifiable_rate"])
print(f"ALL(descriptive) exec {allm['executable']}/{allm['issued']}={allm['exec_rate']:.4f} "
      f"fill {allm['filled']}/{allm['attempted']}={allm['fill_rate']:.4f} "
      f"unverifiable_rate={allm['unverifiable_rate']:.4f} (audit>0.10, no-judgment>0.30; denominator=attempted per 2128 inference, unverified)")
print(f"slippage day verdict={day_slip} (valid={len(allm['slips'])}<30, buy=5 sell=1)")

print("\n[JUDGE-TABLE fixtures: synthetic cumulative counters, separate from day ledger]")
fixtures=[(23,30),(24,30),(34,43),(43,43),(81,97),(82,97),(94,97),(334,385),(359,385),(0,29),(29,29)]
F={}
for k,n in fixtures:
    lo,hi=wilson(k,n); F[(k,n)]=judge_rate(k,n)
    print(f"k={k} n={n} rate={k/n:.4f} wilson95=[{lo:.4f},{hi:.4f}] judge={F[(k,n)]} audit={audit_rate(k,n)}")
print("divergence scen1 sealed16/issued97 filled81: canonical exec97/97 "
      f"judge={judge_rate(97,97)} | fill81/97 judge={judge_rate(81,97)} -> STOP fill only")
print("divergence scen2 ST16/issued97 filled81: canonical exec81/97 "
      f"judge={judge_rate(81,97)} | fill81/81 judge={judge_rate(81,81)} -> STOP exec only")
print("divergence scen3 pre8+sealed8/issued97 filled81: exec89/97 "
      f"judge={judge_rate(89,97)} audit={audit_rate(89,97)} | fill81/89 judge={judge_rate(81,89)} audit={audit_rate(81,89)}")
slip_fix={"median0.16_30legs":judge_slippage([0.16]*30,15,15),
          "median0.12_30legs":judge_slippage([0.12]*30,15,15),
          "median0.09_30legs":judge_slippage([0.09]*30,15,15),
          "29legs":judge_slippage([0.16]*29,15,14),
          "buy9":judge_slippage([0.16]*30,9,21),
          "missing0.31":judge_slippage([0.16]*30,15,15,unverifiable_rate=0.31)}
for k,v in slip_fix.items(): print(f"slippage_fixture {k} -> {v}")

# 补丁硬闸在全链路中仍生效(额外探针,不计入12信号)
def raises(fn):
    try: fn()
    except ValueError as e: return str(e)
    return None
probe_err=raises(lambda: rec.build_leg(dict(
    trade_id="PROBE",leg_id="PROBE-1",strategy_id="W4",signal_date="2026-12-11",leg_date=DAY,
    side="buy",code="600099",signal_price=10.0,auction_price=10.0,close_price=10.05,
    first_min={"definition":"bar_close","source":"hf_1min","bar_label":"start",
               "bars":[{"time":"09:30","close":10.0},{"time":"09:31","close":10.02}]})))
print(f"\npatch_probe hf_start_in_chain -> {'REFUSED: '+probe_err[:70] if probe_err else 'NOT REFUSED'}")

# ---- checks(手算写死;对照2128预期10/12、7/10) ----
checks=[]
def chk(name,cond,detail=""):
    checks.append(bool(cond)); print(f"CHECK {name} {'PASS' if cond else 'FAIL'} {detail}")

chk("patched_recorder_20fields_all_rows",all(list(r.keys())==rec.FIELDS for r in rows),f"rows={len(rows)}")
chk("default_end_picks_0931_not_auction_bar",
    all(float(rows[i]["first_min_price"])==SIGNALS[i]["first"] for i in (0,3,4,7,9,10,11))
    and "bar_label=end" in rows[0]["first_min_source"] and warn_count==0,
    "HF bars含09:30竞价bar仍取09:31;HF end无警告")
chk("hf_only_auction_bar_missing_S06",rows[5]["missing_reason"]=="missing_first_min"
    and "not_found" in rows[5]["first_min_source"],"不拿09:30竞价bar冒充首分钟")
chk("patch_hf_start_refused_in_chain",probe_err is not None and "forbidden" in probe_err)
chk("partition_counts_handcalc",(allm["non_exe"],allm["unfilled"],allm["filled"])==(2,3,7),
    "non_exe2=S03/S07 unfilled3=S02/S09/S11 filled7")
chk("exec_10of12_fill_7of10_2128",(allm["executable"],allm["attempted"],allm["filled"])==(10,10,7)
    and abs(allm["exec_rate"]-10/12)<1e-12 and abs(allm["fill_rate"]-7/10)<1e-12,
    f"exec={allm['exec_rate']:.4f} fill={allm['fill_rate']:.4f} (2123 old 8/12,7/8)")
chk("invariant_and_product",all(M[st]["filled"]<=M[st]["attempted"]==M[st]["executable"]<=M[st]["issued"]
    for st in strata+["ALL"]) and abs(allm["exec_rate"]*allm["fill_rate"]-7/12)<1e-12,
    "filled<=attempted=executable<=issued; exec*fill=filled/issued=7/12")
chk("per_stratum_2128_handcalc",
    (M["62_entry"]["executable"],M["62_entry"]["issued"],M["62_entry"]["filled"],M["62_entry"]["attempted"])==(2,3,1,2)
    and (M["W4"]["executable"],M["W4"]["filled"],M["W4"]["issued"])==(3,3,4)
    and (M["PANIC_entry"]["executable"],M["PANIC_entry"]["filled"],M["PANIC_entry"]["attempted"])==(2,1,2)
    and (M["formal0932"]["executable"],M["formal0932"]["filled"])==(2,1)
    and (M["62_exit"]["executable"],M["62_exit"]["filled"])==(1,1),
    "62e exe2/3 fill1/2; W4 3/4,3/3; PANIC 2/2,1/2; formal 2/2,1/2; exit 1/1,1/1")
exp_slips=[-0.05,0.04,0.08,0.12,0.18,0.20]
chk("slippage_values_median_unchanged",len(allm["slips"])==6
    and all(abs(a-b)<1e-9 for a,b in zip(allm["slips"],exp_slips))
    and abs(allm["slip_median"]-0.10)<1e-9 and allm["slip_gt015"]==2,
    f"slips={[round(x,4) for x in allm['slips']]} median=+0.1000 gt0.15=2/6")
chk("recorder_valid_missing_same_as_2123",(summ["n_valid"],summ["n_missing"])==(6,6)
    and [r["missing_reason"] for r in rows]==["none","sealed_limit","not_executed","none","none",
    "missing_first_min","not_executed","none","suspended","none","missing_auction","none"])
chk("filled_but_slippage_missing_S06",terminal(SIGNALS[5])=="filled" and rows[5]["slippage_pct"]=="")
chk("unverifiable_unfilled_S11_and_rate",terminal(SIGNALS[10])=="attempted_unfilled"
    and abs(allm["unverifiable_rate"]-2/10)<1e-12,
    "2/10=0.2000 audit>0.10 not>0.30 (2123 was 2/8;分母随尝试数=2128推论未核实)")
chk("day_below_milestone_no_verdict",
    all(judge_rate(M[st]["executable"],M[st]["issued"])=="not_milestone_no_verdict" for st in strata)
    and all(judge_rate(M[st]["filled"],M[st]["attempted"])=="not_milestone_no_verdict" for st in strata)
    and day_slip=="not_enough_valid_legs_no_verdict")
chk("day_audit_attribution_2128",
    audit_rate(2,3)=="AUDIT_point_lt_0.95" and audit_rate(1,2)=="AUDIT_point_lt_0.95"
    and audit_rate(M["PANIC_entry"]["executable"],M["PANIC_entry"]["issued"])=="no_audit"
    and audit_rate(M["PANIC_entry"]["filled"],M["PANIC_entry"]["attempted"])=="AUDIT_point_lt_0.95"
    and audit_rate(3,3)=="no_audit",
    "封死/停牌审计归属由2123可执行侧移至填充侧;62e填充1/2新增审计")
chk("wilson_boundaries_2117_2128_unchanged",
    F[(23,30)].startswith("STOP") and F[(24,30)]=="inconclusive_continue"
    and F[(34,43)].startswith("STOP") and F[(43,43)].startswith("EXEC_OK")
    and F[(81,97)].startswith("STOP") and F[(82,97)]=="inconclusive_continue"
    and F[(94,97)].startswith("EXEC_OK") and F[(334,385)].startswith("STOP")
    and F[(359,385)].startswith("EXEC_OK"))
chk("no_peeking_off_milestone",F[(0,29)]=="not_milestone_no_verdict"
    and F[(29,29)]=="not_milestone_no_verdict" and judge_rate(81,81)=="not_milestone_no_verdict"
    and judge_rate(81,89)=="not_milestone_no_verdict")
chk("divergence_attribution_2128",judge_rate(97,97).startswith("EXEC_OK")
    and judge_rate(81,97).startswith("STOP") and judge_rate(89,97)=="inconclusive_continue")
chk("slippage_gate_fixtures",slip_fix["median0.16_30legs"].startswith("DOWNGRADE")
    and slip_fix["median0.12_30legs"].startswith("WARNING")
    and slip_fix["median0.09_30legs"].startswith("CONSISTENT")
    and slip_fix["29legs"]=="not_enough_valid_legs_no_verdict"
    and slip_fix["buy9"]=="not_enough_valid_legs_no_verdict"
    and slip_fix["missing0.31"]=="NO_JUDGMENT_missing_gt_0.30")
_imports={a.name.split(".")[0] for n in ast.walk(ast.parse(open(os.path.abspath(__file__),encoding="utf-8").read()))
          if isinstance(n,ast.Import) for a in n.names}
chk("no_network_imports",not (_imports&{"requests","urllib","socket","http"}),f"imports={sorted(_imports)}")
chk("recorder_record_only_verdict",summ["verdict"]=="record_only_no_w4_kill_line_in_1665_unverified")

npass=sum(checks)
print(f"\nSUMMARY checks={len(checks)} pass={npass} fail={len(checks)-npass}")
print("VERDICT dry_run_only patched_recorder_2127 partition_2128 exec=10/12 fill=7/10 "
      "slip_median=0.1000%(n=6) judge_table_consistent below_milestone_no_stop_no_pass "
      "audit_attribution_shifted real_fetch=NO workflow=NO unverified=real_rates no_pass_claim")
assert npass==len(checks)
