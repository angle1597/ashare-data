import statistics
def summarize(rows):  # rows: (triggered, net_return_or_None)
    trig=[r for t,r in rows if t]
    if not trig: return {"triggered":0,"mean":None,"median":None,"note":"无触发不算均值"}
    return {"triggered":len(trig),"mean":round(statistics.mean(trig),6),
            "median":round(statistics.median(trig),6)}
cases=[
 ([(True,0.02),(True,-0.01)]+[(False,None)]*14,2),   # 未触发不入分母
 ([(False,None)]*16,0),                              # 0触发不算均值
 ([(True,0.03)]+[(False,None)]*15,1),
 ([(True,0.01),(True,0.03),(True,-0.02)]+[(False,9.99)]*13,3),  # 未触发杂值不入
]
ok=0
for rows,exp in cases:
    s=summarize(rows); good=s["triggered"]==exp and (exp>0 or s["mean"] is None)
    ok+=good; print(s,"OK" if good else "FAIL")
print(f"synthetic {ok}/{len(cases)} formal_pass=0 paper_only=1")
