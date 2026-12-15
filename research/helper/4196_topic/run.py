#!/usr/bin/env python3
"""4196 isST启用门槛G1-G9逐项证据缺口清单(只列清单,不启用信号)。

源: ~/workspace/helper-work/4191_topic/{report.md,run.py,output.txt}
真实检查: 源文件存在性/大小; 从4191 report门槛表与output门槛段各提取G1-G9行并逐门比对
门名与未满足标记; 提取4191关键数字(观察类40条/候选141与140/面板isST全空4天/
缓冲区过滤4/4/G满足0/9/formal_pass=0)并核对report与output一致。
证据缺口表: 每门 需何证据(验收物)/谁产出(建议责任方,本项建议非既定分工)/当前状态(复制4191)。
不联网、不读PDF、不回填面板、不启用信号、不测收益 formal_pass=0。
"""
import os, re, sys

SRC = os.path.expanduser("~/workspace/helper-work/4191_topic")
FILES = ["report.md", "run.py", "output.txt"]

def funnel(s, m): print(f"[漏斗] {s}: {m}", flush=True)

texts = {}
for fn in FILES:
    p = os.path.join(SRC, fn)
    ok = os.path.exists(p)
    funnel("1-源文件", f"{fn} 存在={ok} 大小={os.path.getsize(p) if ok else '未核实'}")
    texts[fn] = open(p, encoding="utf-8").read() if ok else ""
if not all(texts.values()):
    funnel("0-源文件缺失", "缺源文件,后续提取未核实"); print("formal_pass=0"); sys.exit(0)

# ---- 提取 G1-G9: report 门槛表行 | Gx 名称 | 要求 | 现状 | ; output 行 Gx 名称: ... [未满足: ...] ----
rep_gates = {}
for line in texts["report.md"].splitlines():
    m = re.match(r"\|\s*(G[1-9])\s+([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|", line)
    if m:
        rep_gates[m.group(1)] = {"name": m.group(2).strip(), "req": m.group(3).strip(), "status": m.group(4).strip()}
out_gates = {}
for line in texts["output.txt"].splitlines():
    m = re.match(r"(G[1-9])\s+([^:：]+)[:：]\s*(.*?)\s*\[(未满足[^\]]*)\]", line)
    if m:
        out_gates[m.group(1)] = {"name": m.group(2).strip(), "req": m.group(3).strip(), "status": m.group(4).strip()}
funnel("2-G行提取", f"report门槛表={len(rep_gates)}门 {sorted(rep_gates)} output门槛段={len(out_gates)}门 {sorted(out_gates)}")
name_match = {g: rep_gates[g]["name"] == out_gates[g]["name"] for g in sorted(rep_gates) if g in out_gates}
unsat_rep = sum(1 for v in rep_gates.values() if v["status"].startswith("未满足"))
unsat_out = sum(1 for v in out_gates.values() if v["status"].startswith("未满足"))
funnel("2-双源比对", f"门名一致={name_match} report未满足={unsat_rep}/9 output未满足={unsat_out}/9")

# ---- 关键数字提取(只复制4191,双源核对) ----
def find(pat, text):
    m = re.search(pat, text)
    return m.group(0) if m else "未核实(未提取到)"
keys = {
    "观察类条数": (r"观察类40条", r"观察类40条"),
    "候选141/140": (r"候选12-09~12-11=141只、12-14起=140只", r"12-09~12-11候选=141 12-14起候选=140"),
    "面板isST全空": (r"12-09起面板isST全空", r"基线后isST全空日=\['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14'\]"),
    "缓冲区过滤": (r"缓冲区4条生效日全≤基线日过滤4/4", r"缓冲区4条生效日全<=基线日过滤4/4"),
    "G满足数": (r"启用前门槛G1–G9满足0/9", r"G1-G9无一满足\(0/9\)"),
    "formal_pass": (r"formal_pass=0", r"formal_pass=0"),
    "扫描冻结日": (r"4181扫描至2026-12-15", r"4181扫描至2026-12-15"),
}
for k, (pr, po) in keys.items():
    funnel("3-关键数字", f"{k}: report[{find(pr, texts['report.md'])}] output/run[{find(po, texts['output.txt'] + texts['run.py'])}]")

# ---- 证据缺口清单: (门, 需何证据=验收物, 谁产出=建议责任方, 依赖) 当前状态/要求原文取自4191 report ----
GAPS = {
    "G1": ("40条逐条判定表(announcementId/代码/标题/PDF生效日/判定/出处),未核实计数=0的复核行",
           "HELPER后续逐条读PDF项", "无前置;为G4/G7输入"),
    "G2": ("漏检率实测报告(三关键词外标题变体全集或抽样口径/分母/漏检数/漏检率/变体清单)",
           "HELPER后续扫描实测项", "与G6规则冻结互为输入"),
    "G3": ("口径对照表(*ST/ST/摘牌逐类映射baostock isST取值+边界样本逐只核对结果)",
           "HELPER口径核对项+面板口径维护方确认", "G4/G5前置"),
    "G4": ("独立PIT源说明(来源/日期/口径)及候选141/140逐只比对表,差异计数=0",
           "PIT源提供方供数+HELPER对账项", "依赖G1/G3"),
    "G5": ("历史回放报告(真值窗/真值版本/precision/recall/逐只差异表)",
           "HELPER后续回放项", "依赖G3/G6"),
    "G6": ("书面冻结的扫描规则(版本/起点/三关键词去重/摘牌单列/7天重叠窗采否决定+逐条PDF生效日过滤),且不再以4/4样本外推",
           "规则决策者定版+HELPER落文", "依赖G2结论;G5/G7前置"),
    "G7": ("增量日更影子运行日志(每日扫描窗衔接/announcementId去重幂等证明/摘牌停牌无行处理/与G4源逐日对账表),覆盖4181扫描冻结日2026-12-15之后公告",
           "日更维护方建管线+HELPER影子对账项", "依赖G4/G6"),
    "G8": ("事前书面定死的影子期门槛(连续N个交易日数值/差异容忍度),定版日期早于影子期判定",
           "决策者(4191明示本项不擅定,本项亦不擅定)", "须在G7影子期判定前定死"),
    "G9": ("G1-G8全过证据包索引+另行启用决策记录(启用日/已fail-closed日不回填声明)",
           "决策者", "依赖G1-G8全过"),
}
print("\n证据缺口清单(只列清单不启用信号;要求/现状原文复制4191 report门槛表):")
print("门|门名|4191要求|需何证据(验收物)|谁产出(建议)|依赖|当前状态(4191)")
for g in [f"G{i}" for i in range(1, 10)]:
    r = rep_gates.get(g, {"name": "未核实", "req": "未核实", "status": "未核实"})
    ev, who, dep = GAPS[g]
    print(f"{g}|{r['name']}|{r['req']}|{ev}|{who}|{dep}|{r['status']}")

checks = {
    "源文件3/3": all(texts.values()),
    "report提取9门": len(rep_gates) == 9,
    "output提取9门": len(out_gates) == 9,
    "门名双源一致9/9": len(name_match) == 9 and all(name_match.values()),
    "未满足9/9双源": unsat_rep == 9 and unsat_out == 9,
    "缺口表9门齐": len(GAPS) == 9,
    "formal_pass=0双源": "formal_pass=0" in texts["report.md"] and "formal_pass=0" in texts["output.txt"],
}
funnel("4-自检", f"{checks} all_pass={all(checks.values())}")
print(f"""
结论: G1-G9证据缺口9/9未满足(满足0/9,与4191一致),每门验收物/建议产出方/依赖已逐项列明;
本项未新增任何门槛证据、不启用信号、fail-closed不变。谁产出为本项建议分工,非既定指派,未核实。
停止记录: 无联网(本地只读4191三文件), 无403/429。
只列清单、不回填面板、不启用信号、不测收益、不做五线/分半、trials=0、paper only、不动真钱、不下单
formal_pass=0""")
