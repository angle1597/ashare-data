"""4962 batch summary: verify 4958-4961 deliverables exist locally, print conclusions."""
import os
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
items={
 "4958_62_regime_30seeds":"62三段均有样本净均值中位全正牛段最高+0.0249熊段最弱+0.0074跨种子可翻负,formal_pass=0",
 "4959_632_bear_concentration":"632熊段13笔mean+0.1043由2022-04+2024-02两簇撑起(top5占83.97%),formal_pass=0",
 "4960_548_sideways_weekly_robust":"548震荡留一周t区间[+2.84,+3.56]无单周主导但簇化重有效周13.62/30,formal_pass=0",
 "4961_top20_exclusion_weekly_stability":"Top20排除提升为正114/141周median+6.78%幅度逐周极散,只作排除,formal_pass=0",
}
for d,c in items.items():
    for f in ("report.md","run.py","output.txt"):
        p=os.path.join(base,d,f); assert os.path.getsize(p)>0,(d,f)
    print(d,"OK",c)
print("new_formal_pass=0 paper_62_548_632=0/30")
print("assertions=all_pass")
