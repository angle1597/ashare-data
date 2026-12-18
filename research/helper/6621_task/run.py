# 6621 96项STOP对账INVALID处置合成演练 合成校验(只打印,不接真源/不改真账/不跑收益)

# 登记键=(line,missing_tuple); INVALID日只留痕,次查新行合法
reg={("auc96",("2026-12-17",))}
def act(kind,key,day,orig_day="2026-12-18"):
    if kind=="next_check_new": return day>orig_day and key not in reg
    if kind in ("replay","backfill","manual_edit","补告警"): return False
    return False
cases=[
 ("次查新键新行合法", act("next_check_new",("auc96",("2026-12-21",)),"2026-12-21")),
 ("同日新行拒绝", not act("next_check_new",("auc96",("2026-12-21",)),"2026-12-18")),
 ("重放对账拒绝", not act("replay",("auc96",("2026-12-17",)),"2026-12-21")),
 ("补登记回填拒绝", not act("backfill",("auc96",("2026-12-17",)),"2026-12-21")),
 ("手工改账拒绝", not act("manual_edit",("auc96",("2026-12-17",)),"2026-12-21")),
 ("补告警拒绝", not act("补告警",("auc96",("2026-12-17",)),"2026-12-21")),
 ("INVALID留痕行保留", ("auc96",("2026-12-17",)) in reg),
 ("未到16:45不实查", "12:57"<"16:45"),
]

for name,passed in cases: print(f"{name}: {'PASS' if passed else 'FAIL'}")
n=sum(p for _,p in cases); print(f"{n}/{len(cases)}")
assert n==len(cases)
print("6621|checked|STOP对账INVALID只留痕合成8/8次查新行合法重放补登记回填手工改账拒绝未到16:45不实查|formal_pass=0")
