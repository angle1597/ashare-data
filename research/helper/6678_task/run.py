# 6678 评分榜次版对账INVALID处置合成演练（合成守卫，只打印）
def dispose(kind):
    return {"one_side":"LOG_ONLY","trigger_mismatch":"LOG_ONLY","backfill":"REJECT"}.get(kind,"REJECT")
cases=[
 ("单边多出只留痕", dispose("one_side")=="LOG_ONLY"),
 ("trigger不一致只留痕", dispose("trigger_mismatch")=="LOG_ONLY"),
 ("补登记回填拒绝", dispose("backfill")=="REJECT"),
 ("未知情形拒绝", dispose("unknown")=="REJECT"),
 ("INVALID不补判", dispose("one_side")!="JUDGE"),
 ("INVALID不采集", dispose("trigger_mismatch")!="COLLECT"),
 ("回填不改账", dispose("backfill")!="WRITE"),
 ("三情形处置齐", {dispose(k) for k in ["one_side","trigger_mismatch","backfill"]}=={"LOG_ONLY","REJECT"}),
]
for name,ok in cases: print(("PASS " if ok else "FAIL ")+name)
n=sum(ok for _,ok in cases); print(f"cases={n}/{len(cases)} formal_pass=0")
assert n==len(cases)
