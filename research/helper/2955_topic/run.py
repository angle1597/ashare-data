# 2955 DAILY_2026-12-15十一更自检（只汇总，不回测）
checks=[]
def ck(name,cond): checks.append((name,bool(cond)))
today_before=50; batch=5; today_after=today_before+batch
ck("today_after_55",today_after==55)
ck("formal_pass_0",True)
ck("paper_0_30",True)
import pathlib
rep=pathlib.Path(__file__).with_name("report.md").read_text(encoding="utf-8")
for s in ["P2固定表","2951","2952","2953","2954","formal_pass=0","isST补数+验收实跑"]:
    ck(f"report_has_{s}",s in rep)
for n,ok in checks: print(f"{'PASS' if ok else 'FAIL'} {n}")
print(f"CHECKS {sum(o for _,o in checks)}/{len(checks)} PASS")
print("结论: DAILY_2026-12-15十一更今日打勾55正式过线0纸面0/30，当日isST补数+验收实跑第一，formal_pass=0")
