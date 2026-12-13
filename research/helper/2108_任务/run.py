#!/usr/bin/env python3
"""2108 一页总览: extract & verify key numbers from source reports/TODO. No new backtest, trials=0."""
import hashlib, os, sys
HOME=os.path.expanduser("~")
B=f"{HOME}/workspace/goals/goal-4/hidden_files/helper-0117-1214"
SRC={
 "TODO":f"{B}/HELPER_TODO_new2.md",
 "2085":f"{HOME}/workspace/2085_task/report.md","2086":f"{HOME}/workspace/2086_task/report.md",
 "2087":f"{HOME}/workspace/2087_task/report.md","2088":f"{HOME}/workspace/2088_task/report.md",
 "2089":f"{HOME}/workspace/2089_task/report.md","2090":f"{HOME}/workspace/2089_task/report.md",
 "2091":f"{HOME}/workspace/2091_task/report.md","2092":f"{HOME}/workspace/2092_task/report.md",
}
for n in range(2093,2103): SRC[str(n)]=f"{B}/{n}_任务/report.md"
SRC["2090"]=f"{HOME}/workspace/2090_task/report.md"
# (source, substring that must appear verbatim, label)
CHECKS=[
 ("2086","3.0055（2.1804/3.7015）","组合终值中位(p10/p90) 0.5%"),
 ("2086","-20.45%（-29.45%）","组合最大回撤中位(最差种子)"),
 ("2086","2.3442（1.1194/4.0664）","62终值中位(p10/p90)"),
 ("2086","-42.15%（-60.58%）","62最大回撤"),
 ("2086","3.7996（2.8857/4.7325）","W4终值中位(p10/p90)"),
 ("2086","-33.38%（-47.16%）","W4最大回撤"),
 ("2086","2.0441（2.0441/2.0441）","恐慌终值(确定性)"),
 ("2086","-36.72%","恐慌最大回撤"),
 ("2086","1.8516/1.6209","组合两段2021-23/2024-26"),
 ("2086","0.9274","组合2026(1-11月)因子"),
 ("2085","已平仓0笔","纸面正式已平仓0"),
 ("2085","W4已完成23笔净均值-0.7447%/-0.9947%/-1.4947%","W4纸面23笔净均(0.5%=-0.9947%)"),
 ("2087","组合-13.29%","近60日组合"),("2088","命中0","一字涨停命中0"),
 ("2089","62=92.60、W4=100.00、恐慌=90.30、组合=100.00","同换手随机1000次分位"),
 ("2091","相对等权基准未衰减","2026相对未衰减"),("2092","最差20日中位-13.79%","最差连续20日"),
 ("2096","18 格中仅 4 格终值中位 ≥2","W4孤峰:仅4/18格≥2"),
 ("2096","单步邻格中位只有 1.9914","W4邻格中位"),
 ("2097","p=0.4815","2097 Bonferroni下限m=482校正p"),
 ("2097","p=1.0000","2097 Bonferroni上限m=2086校正p"),
 ("2098","62=2.3442/W4=3.7996/PANIC=2.0441/组合=3.0055","退市归零终值不变"),
 ("2100","0.2208%","K1随机命中率"),("2100","1.4140","K2 FILT等权终值"),
 ("TODO","正式过线0","正式过线0(TODO节标题)"),
 ("TODO","2108. 一页总览","2108工单行"),
 ("TODO","组合终值3.0055回撤-20.45%","2019三腿组合(TODO结论)"),
 ("TODO","100万62全成交仅16.50%(2%上限)终值1.4591","2101容量瓶颈62"),
 ("TODO","平衡成本(终值=等权):62=1.0545%/W4=1.2396%/恐慌=1.5490%*/组合=1.3694%","2090平衡成本"),
 ("TODO","延迟一日终值3.7996→1.6089","2095 W4延迟一日"),
 ("TODO","镜像追高净均-5.12%中位-9.03%","2028追高镜像证伪"),
 ("TODO","近60日组合-13.29%居历史1.0分位","2087近60日分位"),
]
texts={}
for k,p in SRC.items():
    if os.path.exists(p):
        d=open(p,'rb').read(); texts[k]=d.decode('utf-8',errors='replace')
        print(f"MANIFEST2108 {k} sha256={hashlib.sha256(d).hexdigest()} bytes={len(d)} path={p}")
    else:
        texts[k]=""; print(f"MISSING2108 {k} path={p}")
ok=0
for src,sub,label in CHECKS:
    hit=sub in texts.get(src,"")
    ok+=hit
    print(f"CHECK2108 {'PASS' if hit else 'FAIL'} src={src} label={label} needle={sub!r}")
print(f"SUMMARY2108 checks {ok}/{len(CHECKS)} trials=0 new_backtest=0")
sys.exit(0 if ok==len(CHECKS) else 1)
