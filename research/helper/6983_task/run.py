def qualified(asset, today="2026-12-21"):
    if asset["segment"]!="open": return "NOT_COUNT_segment"
    if asset["date"]!=today: return "NOT_COUNT_date_stamp"
    if asset["rows"] is None or asset["manifest_rows"] is None or asset["rows"]!=asset["manifest_rows"] or asset["rows"]<=0:
        return "NOT_COUNT_rows"
    return "COUNT_DAY3"
cases=[
 ({"segment":"open","date":"2026-12-21","rows":3000,"manifest_rows":3000},"COUNT_DAY3"),
 ({"segment":"close","date":"2026-12-21","rows":3000,"manifest_rows":3000},"NOT_COUNT_segment"),
 ({"segment":"open","date":"2026-12-18","rows":3000,"manifest_rows":3000},"NOT_COUNT_date_stamp"),
 ({"segment":"open","date":"2026-12-21","rows":2999,"manifest_rows":3000},"NOT_COUNT_rows"),
 ({"segment":"open","date":"2026-12-21","rows":3000,"manifest_rows":None},"NOT_COUNT_rows"),
]
ok=0
for a,exp in cases:
    got=qualified(a); ok+=got==exp; print(a,"->",got,"expected",exp)
print(f"synthetic={ok}/{len(cases)} checks=segment,date_stamp,rows_vs_manifest current_auc96=2/20 formal_pass=0")
assert ok==len(cases)
