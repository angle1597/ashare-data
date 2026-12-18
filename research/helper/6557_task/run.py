# 6557 评分榜判定点合成验证：6552冻结钟点 × 6548留痕15字段对账，只打印不采集
FIELDS="edition_date,attempt_no,attempt_time,state,reason_code,reason_detail,retry_count,max_retries,next_retry_at,retry_exhausted,missing_decision,decision_time,decision_basis,ledger_action,exclusion_line".split(",")
ED="2026-12-21"; MAXR=2; CUTOFF="15:00"
def rec(**kw):
    r={f:"" for f in FIELDS}; r.update(edition_date=ED,max_retries=MAXR,exclusion_line="HOLD"); r.update(kw); return r
def check(name,recs,expect_decision):
    ok=True; notes=[]
    for r in recs:
        missing=[f for f in FIELDS if f not in r]
        if missing: ok=False; notes.append(f"missing_fields={missing}")
        if int(r["retry_count"])>MAXR: ok=False; notes.append("retry_over_cap")
        if r["reason_code"]=="http_403_429_stop" and not (r["retry_exhausted"] is True and r["next_retry_at"]==""):
            ok=False; notes.append("403_must_stop_no_retry")
    final=recs[-1]
    if final["missing_decision"]!=expect_decision: ok=False; notes.append(f"decision!={expect_decision}")
    if expect_decision=="write_missing_row":
        if CUTOFF not in final["decision_basis"] or not final["decision_time"].endswith("15:00"):
            ok=False; notes.append("missing_row_must_at_cutoff_with_basis")
    print(f"case {name} attempts={len(recs)} final_state={final['state']} reason={final['reason_code']} retry={final['retry_count']}/{MAXR} exhausted={final['retry_exhausted']} decision={final['missing_decision']} ledger={final['ledger_action']} fields15={'OK' if all(f in final for f in FIELDS) else 'MISS'} validate={'OK' if ok else 'FAIL:'+','.join(notes)}")
    return ok
results=[]
# 1 未采：调度未跑，15:00前pending不落行，过点判缺版
results.append(check("1_未采_scheduler_not_run",[
 rec(attempt_no=0,attempt_time="",state="NOT_ATTEMPTED",reason_code="scheduler_not_run",reason_detail="调度未跑",retry_count=0,next_retry_at="",retry_exhausted=False,missing_decision="pending",decision_time="",decision_basis="",ledger_action="none"),
 rec(attempt_no=0,attempt_time="",state="NOT_ATTEMPTED",reason_code="scheduler_not_run",reason_detail="调度未跑过判定点",retry_count=0,next_retry_at="",retry_exhausted=False,missing_decision="write_missing_row",decision_time=f"{ED} 15:00",decision_basis="cutoff=15:00 attempts=0 retry_count=0 reason=scheduler_not_run",ledger_action="append_missing"),
],"write_missing_row"))
# 2 采失败：09:00首采+10:30/13:30重试共2次耗尽，15:00判缺版
results.append(check("2_采失败_重试耗尽",[
 rec(attempt_no=1,attempt_time=f"{ED} 09:00",state="COLLECT_FAILED",reason_code="network_error",reason_detail="首采失败",retry_count=0,next_retry_at=f"{ED} 10:30",retry_exhausted=False,missing_decision="pending",decision_time="",decision_basis="",ledger_action="none"),
 rec(attempt_no=2,attempt_time=f"{ED} 10:30",state="COLLECT_FAILED",reason_code="network_error",reason_detail="重试1失败",retry_count=1,next_retry_at=f"{ED} 13:30",retry_exhausted=False,missing_decision="pending",decision_time="",decision_basis="",ledger_action="none"),
 rec(attempt_no=3,attempt_time=f"{ED} 13:30",state="COLLECT_FAILED",reason_code="network_error",reason_detail="重试2失败耗尽",retry_count=2,next_retry_at="",retry_exhausted=True,missing_decision="pending",decision_time="",decision_basis="",ledger_action="none"),
 rec(attempt_no=3,attempt_time=f"{ED} 13:30",state="MISSING_EDITION",reason_code="network_error",reason_detail="过判定点落缺版",retry_count=2,next_retry_at="",retry_exhausted=True,missing_decision="write_missing_row",decision_time=f"{ED} 15:00",decision_basis="cutoff=15:00 attempts=3 retry_count=2 reason=network_error",ledger_action="append_missing"),
],"write_missing_row"))
# 3 403停：首采403立即停不重试，15:00判缺版（不因停提前落行）
results.append(check("3_403停_不重试",[
 rec(attempt_no=1,attempt_time=f"{ED} 09:00",state="COLLECT_FAILED",reason_code="http_403_429_stop",reason_detail="403立即停不绕过",retry_count=0,next_retry_at="",retry_exhausted=True,missing_decision="pending",decision_time="",decision_basis="",ledger_action="none"),
 rec(attempt_no=1,attempt_time=f"{ED} 09:00",state="MISSING_EDITION",reason_code="http_403_429_stop",reason_detail="过判定点落缺版",retry_count=0,next_retry_at="",retry_exhausted=True,missing_decision="write_missing_row",decision_time=f"{ED} 15:00",decision_basis="cutoff=15:00 attempts=1 retry_count=0 reason=http_403_429_stop",ledger_action="append_missing"),
],"write_missing_row"))
# 4 在册：10:30重试成功，15:00前在册不落缺版
results.append(check("4_在册_重试成功",[
 rec(attempt_no=1,attempt_time=f"{ED} 09:00",state="COLLECT_FAILED",reason_code="board_not_updated",reason_detail="榜未更新不采旧版",retry_count=0,next_retry_at=f"{ED} 10:30",retry_exhausted=False,missing_decision="pending",decision_time="",decision_basis="",ledger_action="none"),
 rec(attempt_no=2,attempt_time=f"{ED} 10:30",state="ON_FILE",reason_code="none",reason_detail="重试成功在册",retry_count=1,next_retry_at="",retry_exhausted=False,missing_decision="no_missing_row_onfile",decision_time=f"{ED} 10:30",decision_basis="cutoff=15:00 attempts=2 retry_count=1 reason=none onfile_before_cutoff",ledger_action="append_onfile",exclusion_line="ACTIVE_EXCLUSION_ONLY"),
],"no_missing_row_onfile"))
# 5 过点：15:00后才采到且缺版行已落→回填REJECT；未落行late_collect未核实
results.append(check("5_过点_缺版后回填拒绝",[
 rec(attempt_no=0,attempt_time="",state="MISSING_EDITION",reason_code="scheduler_not_run",reason_detail="过判定点落缺版",retry_count=0,next_retry_at="",retry_exhausted=False,missing_decision="write_missing_row",decision_time=f"{ED} 15:00",decision_basis="cutoff=15:00 attempts=0 retry_count=0 reason=scheduler_not_run",ledger_action="append_missing"),
 rec(attempt_no=1,attempt_time=f"{ED} 15:30",state="ON_FILE",reason_code="none",reason_detail="过点采到回填拒绝S6",retry_count=0,next_retry_at="",retry_exhausted=False,missing_decision="write_missing_row",decision_time=f"{ED} 15:00",decision_basis="cutoff=15:00 late_collect_after_missing_row=REJECT(S6)",ledger_action="reject_backfill"),
],"write_missing_row"))
print(f"clock=09:00首采/10:30,13:30重试(max_retries=2)/15:00判定 Asia/Shanghai (6552冻结)")
print(f"fields15={','.join(FIELDS)}")
print(f"summary cases=5 pass={sum(results)}/5 retry_cap=2 403_stop_no_retry=True pending_before_1500_no_row=True")
print("late_collect_unfiled=未核实(6552边缘:未落行时处置接线时定) synthetic_only=True collection_not_run=True")
print("formal_pass=0")
