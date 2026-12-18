rows=[
 ("62冷票0/30","isST源过验收+单写者授权或16:40实际落行","逐轮查isST/手工落行/回填gap行"),
 ("548季报0/30","2027-04-01窗开启+新鲜披露源","窗前逐轮查源/跑收益/回填旧披露"),
 ("632增持0/30","isST解封+日更公告源接通","逐轮查公告源/跑收益"),
 ("W4判别0/50","isST解封后首个可判日","解封前查计数/看收益/调参"),
 ("96项竞价1/20","dispatch接通+fetch修复且dates变厚","16:45前重复查run/手动触发"),
 ("评分榜在册2缺版1","2026-12-21 15:00判定点到","沿用旧版/跨日用排除清单/作买入信号"),
]
auth=["62账本单写者","评分榜账本单写者","W4账本单写者","aucseries改源码"]
assert all(all(r) for r in rows) and len(rows)==6 and len(auth)==4
for r in rows: print("|".join(r))
print(f"lines=6 auth_pending=4 silent_rule=触发事件未出现不实查不重复立项")
print("formal_pass=0")
