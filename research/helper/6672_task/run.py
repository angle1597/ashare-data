# 6672 冲突统计INVALID次日新行与统计行衔接（合成，只打印不跑收益）
def add_stat(rows, date, valid_n, invalid_n, backfill=False):
    if backfill: return "REJECT_BACKFILL"
    k=(date,valid_n,invalid_n)
    if any(r[0]==date for r in rows): return "REJECT_SAME_DATE_REWRITE"
    rows.append(k); return "OK"
cases=[]; rows=[("2026-12-18",0,1)]  # INVALID日只留痕
cases.append(("次日新行放行", add_stat(rows,"2026-12-21",2,0)=="OK"))
cases.append(("同日改数拒绝", add_stat(rows,"2026-12-21",3,0)=="REJECT_SAME_DATE_REWRITE"))
cases.append(("INVALID日回填改判拒绝", add_stat(rows,"2026-12-18",1,0,backfill=True)=="REJECT_BACKFILL"))
cases.append(("键含valid与invalid计数", rows[-1]==("2026-12-21",2,0)))
cases.append(("INVALID日行原样保留", rows[0]==("2026-12-18",0,1)))
cases.append(("次日键与INVALID日隔离", rows[0][0]!=rows[1][0]))
cases.append(("异日同计数放行", add_stat(rows,"2026-12-22",2,0)=="OK"))
cases.append(("不跑收益无收益字段", all(len(r)==3 for r in rows)))
for name,ok in cases: print(("PASS " if ok else "FAIL ")+name)
n=sum(ok for _,ok in cases); print(f"cases={n}/{len(cases)} formal_pass=0")
assert n==len(cases)
