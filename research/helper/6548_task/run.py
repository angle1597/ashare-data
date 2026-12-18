#!/usr/bin/env python3
"""6548: freeze score-board collection-failure trace format. Synthetic only, print only.

Distinguishes 未采 (never attempted) from 采失败 (attempted, failed) from
缺版 (terminal missing-edition decision -> missing ledger row). No collection,
no ledger write, no cron change. Wiring refs are 6538 S1-S8; dry-run guard
behaviour refs 6543.
"""
from dataclasses import dataclass

# --- frozen enums ---
STATES = {"未采": "NOT_ATTEMPTED", "采失败": "COLLECT_FAILED",
          "缺版": "MISSING_EDITION", "在册": "ON_FILE"}  # 在册 only to close retry-success
REASON_CODES = {"none", "not_yet_due", "scheduler_not_run", "board_not_updated",
                "stale_edition", "network_error", "http_403_429_stop",
                "parse_error", "empty_board", "unknown"}
DECISIONS = {"pending", "write_missing_row", "no_missing_row_onfile"}
LEDGER_ACTIONS = {"none", "append_missing", "append_onfile", "reject_backfill"}
# frozen fields, in order (one trace record per attempt/decision; append-only)
FIELDS = ["edition_date", "attempt_no", "attempt_time", "state", "reason_code",
          "reason_detail", "retry_count", "max_retries", "next_retry_at",
          "retry_exhausted", "missing_decision", "decision_time",
          "decision_basis", "ledger_action", "exclusion_line"]

@dataclass
class Rec:
    edition_date: str; attempt_no: int; attempt_time: str; state: str
    reason_code: str; reason_detail: str; retry_count: int; max_retries: int
    next_retry_at: str; retry_exhausted: bool; missing_decision: str
    decision_time: str; decision_basis: str; ledger_action: str; exclusion_line: str

def validate(r: Rec, missing_row_already_written: bool = False) -> str:
    """Return OK or REJECT:<why>. Rules freeze the 未采/采失败/缺版 distinction."""
    if r.state not in STATES: return "REJECT:bad_state"
    if r.reason_code not in REASON_CODES: return "REJECT:bad_reason_code"
    if r.missing_decision not in DECISIONS: return "REJECT:bad_decision"
    if r.ledger_action not in LEDGER_ACTIONS: return "REJECT:bad_ledger_action"
    if missing_row_already_written and r.state in ("在册", "采失败", "未采"):
        return "REJECT:backfill_after_missing_row(S5/S6,6543)"
    if r.state == "未采":  # never attempted: no attempt facts may be fabricated
        if r.attempt_no != 0 or r.attempt_time or r.retry_count != 0:
            return "REJECT:未采_must_have_attempt_no=0,no_attempt_time,retry_count=0"
        if r.reason_code not in ("not_yet_due", "scheduler_not_run"):
            return "REJECT:未采_reason_must_be_not_yet_due|scheduler_not_run"
    if r.state == "采失败":  # attempted: time+reason mandatory (S7)
        if r.attempt_no < 1 or not r.attempt_time:
            return "REJECT:采失败_requires_attempt_no>=1_and_attempt_time(S7)"
        if r.reason_code in ("none", "not_yet_due", "scheduler_not_run"):
            return "REJECT:采失败_reason_must_be_a_real_failure_code"
        if r.reason_code == "http_403_429_stop" and not r.retry_exhausted:
            return "REJECT:403/429_stop_no_retry_storm(retry_exhausted=true)"
        if r.retry_exhausted and r.next_retry_at:
            return "REJECT:exhausted_must_have_no_next_retry_at"
        if not r.retry_exhausted and r.missing_decision == "write_missing_row":
            return "REJECT:retry_still_open_cannot_decide_缺版_yet"
    if r.state == "缺版":  # terminal decision, not an attempt state
        if r.missing_decision != "write_missing_row" or r.ledger_action != "append_missing":
            return "REJECT:缺版_requires_write_missing_row+append_missing(S5)"
        if not r.decision_time or not r.decision_basis:
            return "REJECT:缺版_requires_decision_time+basis"
        if r.exclusion_line != "HOLD":
            return "REJECT:缺版_exclusion_line_must_be_HOLD(S7/S8)"
    if r.state == "在册" and (r.missing_decision != "no_missing_row_onfile"
                              or r.ledger_action != "append_onfile"):
        return "REJECT:在册_requires_no_missing_row+append_onfile(S3/S4)"
    if r.missing_decision == "pending" and r.ledger_action != "none":
        return "REJECT:pending_decision_writes_no_ledger_row_yet"
    return "OK"

def decide(state, *, past_cutoff, retry_exhausted):
    """缺版行判定: only terminal (past cutoff, or retries exhausted/stopped)
    未采/采失败 becomes 缺版; before that it stays pending, no row, no stale use."""
    if state == "在册": return "no_missing_row_onfile"
    if state in ("未采", "采失败") and (past_cutoff or retry_exhausted):
        return "write_missing_row"
    return "pending"

# synthetic examples only (times illustrative, edition 2026-12-21 = first wiring day per 6538)
D = "2026-12-21"
CASES = [
    ("A_未采_未到时点", Rec(D,0,"","未采","not_yet_due","before ~09:00 update(S1)",0,2,"",False,"pending","","cutoff未到","none","HOLD"), False, "OK"),
    ("B_未采_调度未跑_过判定点", Rec(D,0,"","未采","scheduler_not_run","collector never ran",0,2,"",False,"pending","","","none","HOLD"), False, "OK"),  # decide()->write_missing below
    ("C_采失败_可同日重试", Rec(D,1,f"{D}T09:05+08:00","采失败","network_error","timeout",0,2,f"{D}T09:20+08:00",False,"pending","","retry open","none","HOLD"), False, "OK"),
    ("D_采失败_重试耗尽", Rec(D,3,f"{D}T09:50+08:00","采失败","network_error","timeout x3",2,2,"",True,"pending","","exhausted","none","HOLD"), False, "OK"),
    ("E_采失败_403停", Rec(D,1,f"{D}T09:05+08:00","采失败","http_403_429_stop","stop,record,no bypass",0,2,"",True,"pending","","terminal stop","none","HOLD"), False, "OK"),
    ("F_采失败_旧版冒充拒绝", Rec(D,1,f"{D}T09:05+08:00","采失败","stale_edition","board still prior edition,not today(S1)",0,2,f"{D}T09:20+08:00",False,"pending","","retry open","none","HOLD"), False, "OK"),
    ("G_缺版_终局落行", Rec(D,3,f"{D}T09:50+08:00","缺版","network_error","retries exhausted",2,2,"",True,"write_missing_row",f"{D}T10:00+08:00","past cutoff+exhausted(S5/S7)","append_missing","HOLD"), False, "OK"),
    ("H_重试成功在册", Rec(D,2,f"{D}T09:20+08:00","在册","none","collected,counts computed S3",1,2,"",False,"no_missing_row_onfile",f"{D}T09:20+08:00","on file","append_onfile","use_exclusion_only"), False, "OK"),
    ("I_缺版后回填拒绝", Rec(D,4,f"{D}T15:00+08:00","在册","none","late collect",3,2,"",False,"no_missing_row_onfile","","","append_onfile","use_exclusion_only"), True, "REJECT:backfill_after_missing_row(S5/S6,6543)"),
    ("J_采失败缺时点拒绝", Rec(D,1,"","采失败","network_error","",0,2,"",False,"pending","","","none","HOLD"), False, "REJECT:采失败_requires_attempt_no>=1_and_attempt_time(S7)"),
    ("K_未采伪造尝试拒绝", Rec(D,1,f"{D}T09:05+08:00","未采","scheduler_not_run","",0,2,"",False,"pending","","","none","HOLD"), False, "REJECT:未采_must_have_attempt_no=0,no_attempt_time,retry_count=0"),
    ("L_重试未尽先判缺版拒绝", Rec(D,1,f"{D}T09:05+08:00","采失败","network_error","timeout",0,2,f"{D}T09:20+08:00",False,"write_missing_row",f"{D}T09:06+08:00","too early","append_missing","HOLD"), False, "REJECT:retry_still_open_cannot_decide_缺版_yet"),
]

def main():
    print("format_fields=" + ",".join(FIELDS))
    print("states=" + " ".join(f"{k}={v}" for k, v in STATES.items()))
    print("reason_codes=" + ",".join(sorted(REASON_CODES)))
    print("decisions=" + ",".join(sorted(DECISIONS)) + " ledger_actions=" + ",".join(sorted(LEDGER_ACTIONS)))
    print("rule_未采=attempt_no0+no_attempt_time+reason(not_yet_due|scheduler_not_run);未过判定点=pending不落行,过判定点才判缺版")
    print("rule_采失败=attempt_no>=1+attempt_time+真实原因(S7);同版次日内可有界重试,403/429立即停(retry_exhausted,no bypass)")
    print("rule_缺版=终局判定非尝试态:write_missing_row+append_missing+decision_time/basis+排除线HOLD(S5/S7);落行后回填REJECT(S6,6543)")
    print("rule_旧版=stale_edition/board_not_updated记采失败,绝不以旧版冒充当日版(S1);排除线全程HOLD直至在册(S8只排除)")
    print("cutoff_note=缺版判定点(decision cutoff)具体时刻未核实,须接线落地时冻结为配置并写入decision_basis;本项不采集不落行")
    for name, r, written, expect in CASES:
        got = validate(r, written)
        assert got == expect, (name, got, expect)
        print(f"case {name} state={r.state} reason={r.reason_code} retry={r.retry_count}/{r.max_retries} exhausted={r.retry_exhausted} decision={r.missing_decision} ledger={r.ledger_action} validate={got}")
    # 缺版行判定 transitions
    for label, state, past, exh in [("未采_未过点","未采",False,False),("未采_过点","未采",True,False),
                                    ("采失败_重试中","采失败",False,False),("采失败_耗尽","采失败",False,True),
                                    ("采失败_过点","采失败",True,False),("在册","在册",True,False)]:
        print(f"decide {label} -> {decide(state, past_cutoff=past, retry_exhausted=exh)}")
    assert decide("未采", past_cutoff=False, retry_exhausted=False) == "pending"
    assert decide("未采", past_cutoff=True, retry_exhausted=False) == "write_missing_row"
    assert decide("采失败", past_cutoff=False, retry_exhausted=False) == "pending"
    assert decide("采失败", past_cutoff=False, retry_exhausted=True) == "write_missing_row"
    print("wiring=6538 S1时点/S2采集/S5缺版/S6守卫拒绝/S7失败留痕/S8只排除;6543二情形dry-run守卫为落行侧证据")
    print("synthetic_only=True collection_not_run=True ledger_not_written=True cron_not_changed=True")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
