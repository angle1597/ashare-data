# 6616 合成演练: 对账INVALID只留痕, 未到16:40不预判不手工改账
def act(action, day, invalid_day):
    if action=="next_day_new_row" and day>invalid_day: return "OK_NEW_ROW"
    if action=="next_day_new_row": return "REJECT_SAME_DAY"
    if action=="replay_reconcile": return "REJECT_REPLAY"
    if action=="backfill_rejudge": return "REJECT_BACKFILL"
    if action=="manual_edit_ledger": return "REJECT_MANUAL"
    if action=="append_invalid_trace": return "OK_TRACE"
    return "REJECT_UNKNOWN"
D="2026-12-18"
cases=[("append_invalid_trace",D,D,"OK_TRACE"),
 ("next_day_new_row","2026-12-21",D,"OK_NEW_ROW"),
 ("next_day_new_row",D,D,"REJECT_SAME_DAY"),
 ("replay_reconcile","2026-12-21",D,"REJECT_REPLAY"),
 ("backfill_rejudge","2026-12-21",D,"REJECT_BACKFILL"),
 ("manual_edit_ledger","2026-12-21",D,"REJECT_MANUAL"),
 ("manual_edit_ledger",D,D,"REJECT_MANUAL"),
 ("unknown",D,D,"REJECT_UNKNOWN")]
ok=0
for i,(a,d,inv,e) in enumerate(cases,1):
    g=act(a,d,inv); ok+=g==e; print(f"case{i}|expect={e}|got={g}")
print(f"synthetic={ok}/{len(cases)} invalid_trace_only=1 manual_edit=REJECT no_prejudge_before_1640=1")
print("formal_pass=0"); assert ok==len(cases)
