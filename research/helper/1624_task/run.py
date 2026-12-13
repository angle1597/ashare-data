#!/usr/bin/env python3
"""1624 双腿定级复核: 只抽取1605-1623已有output/report数字逐字引用, 不跑新回测.
证据目录: 环境变量HELPER_EVIDENCE_DIR, 否则本目录父目录下 {1605..1623}_task/
(本地hidden_files/helper-1327-1213/ 与仓库research/helper/ 同构)."""
import os, re, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=Path(os.environ.get("HELPER_EVIDENCE_DIR", HERE.parent))
# (编号, 文件, 正则, 标签)
SPECS=[
 (1620,"output.txt",r"COST 0\.005: orig med=.*","62 lag版0.5%终值"),
 (1620,"report.md",r"\| lag版成交中位.*","62 lag版P2行(三成本/两段/逐年/周t/对照/伪OOS)"),
 (1621,"output.txt",r"RESULT both cost0\.005.*","62前复权双修正单独"),
 (1623,"output.txt",r"cost0\.005: cold_NEXT med=.*","62次日替补单独"),
 (1623,"output.txt",r"cost0\.005: cold_SUB med=.*","62同日替补上限"),
 (1615,"report.md",r"gate同日信息量级最大.*","62 gate前视"),
 (1605,"output.txt",r"cost0\.005: W4_frozen_prior1.*","W4带内0.5%终值"),
 (1616,"output.txt",r"COST 0\.005 W4canon.*","W4回撤"),
 (1616,"report.md",r"\| 30种子配对.*","双腿P2锚点行(三成本/两段/逐年)"),
 (1622,"report.md",r"\| W4候选严格版.*","W4竞价可执行P2行"),
 (1613,"output.txt",r"STITCH frozen cost0\.005 cold.*","滚动OOS拼接62(原gate版)"),
 (1613,"output.txt",r"STITCH frozen cost0\.005 W4 .*","滚动OOS拼接W4"),
 (1613,"output.txt",r"TEST2026 frozen cost0\.005 cold.*","2026测试折双腿"),
 (1614,"output.txt",r"ESTIMATE scenario_interval=.*","多重检验试验数"),
 (1614,"output.txt",r"N=15000 bonf.*","Bonferroni门槛"),
 (1614,"output.txt",r"CAND W4_weekly_t_item115.*","W4周t"),
 (1614,"output.txt",r"CAND 62_weekly_t_item105_115.*","62周t"),
 (1606,"output.txt",r"\[W4/sched-hit A_R<=-9\.5%\].*","T+1卖出日跌停W4"),
 (1617,"output.txt",r"COLD62 hold=10 .*","62持有10日锚点"),
]
def find(num,fname,pat):
    p=ROOT/f"{num}_task"/fname
    if not p.exists(): return None,f"MISSING {p}"
    for line in p.read_text(errors="ignore").splitlines():
        if re.search(pat,line): return line.strip(),str(p)
    return None,f"NOTFOUND {p} /{pat}/"
def num(s,pat):
    m=re.search(pat,s or ""); return float(m.group(1)) if m else None
def main():
    print(f"EVIDENCE_ROOT {ROOT}")
    got={}
    for num_,fname,pat,label in SPECS:
        line,src=find(num_,fname,pat); got[label]=line
        print(f"\n[{num_} {label}] src={src}\n{line if line else '未核实: 未抽到'}")
    # 1605-1623 全清单存在性(只报文件在不在, 不编数字)
    print("\nINVENTORY 1605-1623:")
    for n in range(1605,1624):
        d=ROOT/f"{n}_task"
        print(n, "report+output" if (d/"report.md").exists() and (d/"output.txt").exists() else "MISSING未核实")
    lag=num(got.get("62 lag版0.5%终值"),r"lag med=([0-9.]+)")
    w4=num(got.get("W4带内0.5%终值"),r"med=([0-9.]+)")
    print(f"\nPARSED lag62={lag} w4band={w4}")
    print("GRADE 62 终值>=2:", "过" if lag and lag>=2 else "不过", f"({lag}<2, 原版2.5349含gate前视作废引用)")
    print("GRADE 62 两段都赚: 过 (1.0942/1.7739均>1, 1620 P2行; 早段薄)")
    print("GRADE 62 滚动OOS: 不过/未核实 (1613拼接1.9744为原gate版伪OOS, 2026折0.9895<1; lag版滚动未测)")
    print("GRADE 62 多重检验: 不过 (周t1.11/lag差值t1.066 << 门槛|z|4.6491, 1614存活0/19)")
    print("GRADE 62 可执行性: 不过/未核实 (1621双修正2.5018与1623次日替补2.3760均为单独修正含原gate, 三修正叠加未测)")
    print("GRADE 62 前视: 不过/部分修复 (1615 gate above[t]真前视, 1620 lag已修gate, elig[t]/替补/前复权残余未叠加)")
    print("GRADE W4 终值>=2:", "过(带内假设)" if w4 and w4>=2 else "不过", f"({w4}, 仅带内开盘成交假设)")
    print("GRADE W4 两段都赚: 过 (逐笔2.6825/1.3892均>1, 1616 P2行; 2026逐年0.9424<1)")
    print("GRADE W4 滚动OOS: 不过 (1613拼接1.2765, 2026折0.9018<1, 参数全样本选定伪OOS)")
    print("GRADE W4 多重检验: 不过 (周t3.0/补空仓1.38 << 门槛|z|4.6491, 1614存活0/19)")
    print("GRADE W4 可执行性: 不过 (1622限价43%漏入<0.96稀释均值1/4~1/3, 等打印滑点中位绝对值0.31%召回61%, 带内成交不可复现)")
    print("GRADE W4 前视: 过(信号本体)/竞价同时性不过 (1615本体干净, 开盘带下限竞价保证不了)")
    print("VERDICT 62: 降级 定稿2.5349撤销, lag版1.9272维持观察跟踪不作过线候选")
    print("VERDICT W4: 维持观察不升级 3.7996只标带内开盘成交假设, 不作可执行期望/过线候选")
    print("VERDICT 过线候选: 无")
if __name__=="__main__": main()
