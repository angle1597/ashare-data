def commit(row,current=2):
    need={"date","open_segment_qualified","close_segment_state","count_after"}
    if not need.issubset(row): return (current,"整批不落盘维持2/20")
    if not row["open_segment_qualified"]: return (current,"开盘段不合格不计日只标注")
    if row["count_after"]!=current+1: return (current,"计日数不一致整批不落盘")
    return (row["count_after"],"计日行与收盘段标注同写落盘")
cases=[({"date":"2026-12-21","open_segment_qualified":True,"count_after":3},2),
       ({"date":"2026-12-21","open_segment_qualified":True,"close_segment_state":"missing","count_after":3},3),
       ({"date":"2026-12-21","open_segment_qualified":False,"close_segment_state":"missing","count_after":3},2),
       ({"date":"2026-12-21","open_segment_qualified":True,"close_segment_state":"present","count_after":4},2)]
ok=sum(commit(r)[0]==e for r,e in cases)
for r,e in cases: print(commit(r))
print(f"synthetic {ok}/{len(cases)} formal_pass=0 count=2/20")
