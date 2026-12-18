# 6617 合成演练: 判定对账INVALID只留痕不补判, 副本只打印不采集
def act(action, consistent):
    if action=="append_invalid_trace": return "OK_TRACE"
    if action=="next_edition_new_row" and consistent: return "OK_NEW_ROW"
    if action=="next_edition_new_row": return "REJECT_INCONSISTENT"
    if action=="backfill_register": return "REJECT_BACKFILL"
    if action=="rejudge_same_day": return "REJECT_REJUDGE"
    if action=="collect_now": return "REJECT_NO_COLLECT"
    return "REJECT_UNKNOWN"
cases=[("append_invalid_trace",False,"OK_TRACE"),
 ("next_edition_new_row",True,"OK_NEW_ROW"),
 ("next_edition_new_row",False,"REJECT_INCONSISTENT"),
 ("backfill_register",True,"REJECT_BACKFILL"),
 ("backfill_register",False,"REJECT_BACKFILL"),
 ("rejudge_same_day",True,"REJECT_REJUDGE"),
 ("collect_now",True,"REJECT_NO_COLLECT"),
 ("unknown",True,"REJECT_UNKNOWN")]
ok=0
for i,(a,c,e) in enumerate(cases,1):
    g=act(a,c); ok+=g==e; print(f"case{i}|expect={e}|got={g}")
print(f"synthetic={ok}/{len(cases)} invalid_trace_only=1 backfill_register=REJECT no_collect=1")
print("formal_pass=0"); assert ok==len(cases)
