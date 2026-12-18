# 6683 评分榜次版登记去重守卫合成校验（合成守卫，只打印）
def register(reg,key): return "REJECT_DUP" if key in reg else "OK"
reg={"2026-12-19"}
cases=[("新date登记OK",register(reg,"2026-12-20")=="OK"),("重复登记拒绝",register(reg,"2026-12-19")=="REJECT_DUP"),
("有登记次版有效","2026-12-19" in reg),("缺登记次版无效","2026-12-20" not in reg),
("重放同键不双计",register(reg,"2026-12-19")=="REJECT_DUP" and len(reg)==1),
("空登记首登OK",register(set(),"2026-12-19")=="OK"),("不同date互不冲突",register(reg,"2026-12-21")=="OK"),
("登记集不变异",len(reg)==1)]
for name,ok in cases: print(("PASS " if ok else "FAIL ")+name)
n=sum(ok for _,ok in cases); print(f"cases={n}/{len(cases)} formal_pass=0")
assert n==len(cases)
