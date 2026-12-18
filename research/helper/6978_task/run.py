def count_days(assets):
    # assets: (date, segment, qualified)
    days={d for d,seg,q in assets if seg=="open" and q}
    dup=len([1 for d,seg,q in assets if seg=="open" and q])-len(days)
    return len(days), dup
cases=[
 ([("2026-12-17","open",1),("2026-12-18","open",1)],(2,0)),
 ([("2026-12-17","open",1),("2026-12-17","close",1)],(1,0)),
 ([("2026-12-17","open",1),("2026-12-18","open",0)],(1,0)),
 ([("2026-12-17","open",1),("2026-12-17","open",1)],(1,1)),
]
ok=0
for a,exp in cases:
    got=count_days(a); ok+=got==exp
    print(a,"-> days,dup=",got,"expected",exp)
print(f"synthetic={ok}/{len(cases)} current_auc96=2/20 close_segment_not_counted formal_pass=0")
assert ok==len(cases)
