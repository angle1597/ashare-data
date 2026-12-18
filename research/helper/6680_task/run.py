# 6680 双时点对账INVALID处置合成演练（合成守卫，只打印）
def dispose(kind):
    return {"reg_only":"LOG_ONLY","exe_only":"LOG_ONLY","backfill":"REJECT"}.get(kind,"REJECT")
cases=[("登记单边只留痕",dispose("reg_only")=="LOG_ONLY"),("执行单边只留痕",dispose("exe_only")=="LOG_ONLY"),
("补登记回填拒绝",dispose("backfill")=="REJECT"),("未知情形拒绝",dispose("x")=="REJECT"),
("INVALID不补登记",dispose("reg_only")!="WRITE"),("INVALID不预判",dispose("exe_only")!="JUDGE"),
("回填不改账",dispose("backfill")!="WRITE"),("三情形处置齐",{dispose(k) for k in ["reg_only","exe_only","backfill"]}=={"LOG_ONLY","REJECT"})]
for name,ok in cases: print(("PASS " if ok else "FAIL ")+name)
n=sum(ok for _,ok in cases); print(f"cases={n}/{len(cases)} formal_pass=0")
assert n==len(cases)
