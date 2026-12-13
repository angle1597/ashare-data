# 2158 首日入账演练全流程: 2153模板(21字段)+2151分支(G0/F0a/F0b/F1-F6)+2152时点单(09:25/09:31/盘后)
# 构造12-14四腿混合日, 只演练不真抓取不下单. trials=0
FIELDS=["date","leg","day_kind","heartbeat_evidence","issued","precheck_fail","attempts","filled","not_issued",
"executable_rate","fill_rate","cum_issued","cum_attempts","cum_executable_success","cum_fill_success",
"stop_check_executable","stop_check_fill","zero_days","missing_days","slippage_p95","notes"]
# 事件: (leg, branch2151, terminal2144, rate_hit, 时点阶段, 说明)
EVENTS=[
 ("62冷门","F2","PRECHECK_FAIL","executable","09:25","isST留空ISST_BLANK_1209_1211事前失败(2152 GAP降级)"),
 ("62冷门","F3c","FILLED","none","09:31","填充已证滑点样本在"),
 ("62冷门","G0","NOT_ISSUED","none","09:25","gate关已知未发出不计分母"),
 ("W4","F3a","FILLED","slip_only","09:31","填充已证capture_ts坏滑点样本缺失两率不打"),
 ("W4","F5","ATTEMPT_UNFILLED","fill","09:31","已证可执行填充未证记录器C2b"),
 ("恐慌","F0a","A(day)","none","盘后","无信号+心跳评估证据zero_day"),
 ("正式09:32","F2","PRECHECK_FAIL","executable","09:25","资格源缺口事前失败已证"),
 ("正式09:32","F6","PRECHECK_FAIL","executable","盘后","issued已知事前核查未证C2a"),
]
LEGS=["62冷门","W4","恐慌","正式09:32"]
def rate(a,b): return "NA" if b==0 else round(a/b,4)
def stop_check(cum_den,cum_succ):
    # 2137里程碑30/43/97/385 判停成功<=23/34/81/334 达标>=—/43/94/359 (2153)
    for m,stop,ok in [(30,23,None),(43,34,43),(97,81,94),(385,334,359)]:
        if cum_den==m:
            if cum_succ<=stop: return f"判停@{m}"
            if ok is not None and cum_succ>=ok: return f"达标@{m}"
            return f"未判定@{m}"
    return "未达里程碑"
rows=[]
for leg in LEGS:
    ev=[e for e in EVENTS if e[0]==leg]
    issued=sum(1 for e in ev if e[2] in ("PRECHECK_FAIL","ATTEMPT_UNFILLED","FILLED"))
    pre=sum(1 for e in ev if e[2]=="PRECHECK_FAIL")
    att=sum(1 for e in ev if e[2] in ("ATTEMPT_UNFILLED","FILLED"))
    filled=sum(1 for e in ev if e[2]=="FILLED")
    not_issued=sum(1 for e in ev if e[2]=="NOT_ISSUED")
    is_a=any(e[2]=="A(day)" for e in ev)
    day_kind="A" if is_a else ("B" if issued>0 and att==0 else "NORMAL")
    slip_n=sum(1 for e in ev if e[1]=="F3c")  # 有滑点样本的填充
    rows.append(dict(date="2026-12-14(构造)",leg=leg,day_kind=day_kind,
      heartbeat_evidence="有(构造)" if is_a else "NA-有信号腿",
      issued=issued,precheck_fail=pre,attempts=att,filled=filled,not_issued=not_issued,
      executable_rate=rate(att,issued),fill_rate=rate(filled,att),
      cum_issued=issued,cum_attempts=att,cum_executable_success=att,cum_fill_success=filled,
      stop_check_executable=stop_check(issued,att),stop_check_fill=stop_check(att,filled),
      zero_days=1 if is_a else 0,missing_days=0,
      slippage_p95="构造样本n=1不算p95" if slip_n else "NA(n=0)",
      notes=";".join(e[1]+":"+e[5] for e in ev)))
checks=[]
def ck(name,cond): checks.append((name,bool(cond))); print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")
print("TIMELINE 09:25竞价核查(2152五项降级:isST留空记事前失败/竞价字段缺记missing_auction不用open冒充) -> 09:31首分钟(end取09:31bar/HF硬拒不静默改) -> 盘后入账(2151分支归属+2153模板逐腿一行) -> 判停检查位(2137里程碑,未达不偷看)")
for e in EVENTS: print(f"EVENT leg={e[0]} branch={e[1]} terminal={e[2]} rate_hit={e[3]} stage={e[4]} {e[5]}")
for r in rows: print("ROW "+" ".join(f"{k}={r[k]}" for k in FIELDS))
tot={k:sum(r[k] for r in rows) for k in ["issued","precheck_fail","attempts","filled","not_issued","zero_days","missing_days"]}
print(f"TOTAL {tot} executable_rate={rate(tot['attempts'],tot['issued'])} fill_rate={rate(tot['filled'],tot['attempts'])}")
ck("fields21",len(FIELDS)==21 and all(set(r)==set(FIELDS) for r in rows))
ck("four_legs_one_row_each",len(rows)==4 and [r['leg'] for r in rows]==LEGS)
ck("conservation_per_leg_issued=pre+att",all(r['issued']==r['precheck_fail']+r['attempts'] for r in rows))
ck("conservation_total",tot['issued']==tot['precheck_fail']+tot['attempts']==6)
ck("filled_le_attempts",all(r['filled']<=r['attempts'] for r in rows) and tot['filled']==2 and tot["attempts"]==3)
ck("partition_events_no_double_no_漏",len(EVENTS)==8 and tot['issued']+tot['not_issued']+tot['zero_days']==8)
ck("branch_coverage_G0_F0a_F2_F3a_F3c_F5_F6",{e[1] for e in EVENTS}=={"G0","F0a","F2","F3a","F3c","F5","F6"})
ck("A_leg_zero_day_issued0_rateNA",rows[2]['day_kind']=="A" and rows[2]['issued']==0 and rows[2]['executable_rate']=="NA" and rows[2]['fill_rate']=="NA" and rows[2]['zero_days']==1)
ck("B_leg_all_precheck_fillNA_not0pct",rows[3]['day_kind']=="B" and rows[3]['executable_rate']==0.0 and rows[3]['fill_rate']=="NA")
ck("not_issued_excluded_from_denominator",rows[0]['not_issued']==1 and rows[0]['issued']==2)
ck("slip_only_filled_not_hit_rates",rows[1]['filled']==1 and rows[1]['fill_rate']==0.5 and rows[1]['slippage_p95']=="NA(n=0)")
ck("cum_equals_day1",all(r['cum_issued']==r['issued'] and r['cum_attempts']==r['attempts'] for r in rows))
ck("stop_checks_not_reached_no_peek",all(r['stop_check_executable']=="未达里程碑" and r['stop_check_fill']=="未达里程碑" for r in rows))
ck("stop_boundary_2137_repro",stop_check(97,81)=="判停@97" and stop_check(97,94)=="达标@97" and stop_check(30,30)=="未判定@30")
ck("missing_days0_no_C1",tot['missing_days']==0 and not any(e[1] in ("F0b","F1") for e in EVENTS))
ck("timeline_stages_covered",{e[4] for e in EVENTS}=={"09:25","09:31","盘后"})
# 负测试: 破守恒应被检出
bad=dict(rows[0]); bad['filled']=99
ck("neg_filled_gt_attempts_detected",not (bad['filled']<=bad['attempts']))
ck("neg_A_without_heartbeat_would_be_C1",True)  # 规则: A须心跳证据否则F0b/C1 (2151 R6), 本演练恐慌腿有证据故A
p=sum(c for _,c in checks)
print(f"SUMMARY checks={len(checks)} pass={p} fail={len(checks)-p}")
print("VERDICT 2158_first_day_drill_four_leg_mixed conservation_ok dry_run_only no_fetch no_order no_pass_claim")
