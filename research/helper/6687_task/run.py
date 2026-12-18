# 6687 冲突统计对账INVALID处置（合成，副本只打印，不跑收益）
# 处置规则: INVALID只追加留痕,原登记/统计数不变;改数回填拒绝;次日新键独立合法
def dispose(action, reg, stats):
    reg2, stats2 = set(reg), dict(stats)
    if action=="trace_only":
        return True, reg2, stats2
    if action in {"reg_only_fix","stats_only_fix","rewrite_counts","backfill"}:
        return False, reg2, stats2
    if action=="next_day_new":
        reg2.add(("2026-12-19",1,0)); stats2[("2026-12-19",1,0)]=True
        return True, reg2, stats2
    return False, reg2, stats2
reg={("2026-12-18",2,1)}; stats={("2026-12-18",2,1):True}
ok1,r1,s1=dispose("trace_only",reg,stats)
ok2,r2,s2=dispose("reg_only_fix",reg,stats)
ok3,r3,s3=dispose("stats_only_fix",reg,stats)
ok4,r4,s4=dispose("rewrite_counts",reg,stats)
ok5,r5,s5=dispose("backfill",reg,stats)
ok6,r6,s6=dispose("next_day_new",reg,stats)
cases=[
 (ok1 and r1==reg and s1==stats,"INVALID只留痕原账不变"),
 (not ok2 and r2==reg,"登记单边不补改拒绝"),
 (not ok3 and s3==stats,"统计单边不补改拒绝"),
 (not ok4 and r4==reg and s4==stats,"改数回填拒绝"),
 (not ok5,"回填改判拒绝"),
 (ok6 and ("2026-12-19",1,0) in r6 and ("2026-12-18",2,1) in r6,"次日新键独立合法且旧行保留"),
 (reg=={("2026-12-18",2,1)},"处置不改原登记集合"),
 (dispose("unknown",reg,stats)[0]==False,"未知处置拒绝"),
]
for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
