#!/usr/bin/env python3
"""1588 DAILY仓库版并入缺口审计: 1485-1569逐号在/缺 (只审计不补推)."""
import json, re, subprocess, pathlib
HERE = pathlib.Path(__file__).resolve().parent
GH = pathlib.Path.home()/"workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
def get(path):
    r = subprocess.run(["python3", str(GH), "get-file", "angle1597", "ashare-data", path],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, (path, r.returncode, r.stderr[:500])
    d = json.loads(r.stdout); assert d["status"] == 200, (path, d.get("status"))
    return d
daily = get("research/helper/DAILY_2026-12-13.md")
r1583 = get("research/helper/1583_task/report.md")
C, R = daily["content"], r1583["content"]
lines = C.splitlines()
headings = [l for l in lines if l.startswith("## ")]
def status(n):
    concl = bool(re.search(rf"^- \*\*{n}\*\*：", C, re.M))          # 结论条目
    pend  = bool(re.search(rf"^- \*\*{n} 待填", C, re.M))           # 待填条目
    head  = any(re.search(rf"(?<![\d.]){n}(?!\d)", h) for h in headings)
    mention = len(re.findall(rf"(?<![\d.]){n}(?!\d)", C))
    return concl, pend, head, mention
# 负/正对照: 1475-1479 应结论在5/5; 1480-1483 应待填4/4非结论
ctrl_in = [n for n in range(1475,1480) if status(n)[0]]
ctrl_pend = [n for n in range(1480,1484) if status(n)[1] and not status(n)[0]]
assert ctrl_in == list(range(1475,1480)), ctrl_in
assert ctrl_pend == list(range(1480,1484)), ctrl_pend
rows = [(n,)+status(n) for n in range(1485,1570)]
present = [n for n,c,p,h,m in rows if c]
pending = [n for n,c,p,h,m in rows if p and not c]
mention_only = [n for n,c,p,h,m in rows if m>0 and not c and not p]
missing = [n for n,c,p,h,m in rows if not c]
absent = [n for n,c,p,h,m in rows if m==0]
groups = []
for s in range(1485,1570,5):
    g = [r for r in rows if s <= r[0] <= s+4]
    groups.append((s, s+4, sum(1 for r in g if r[1]), sum(1 for r in g if not r[1])))
gap_lines = [l for l in R.splitlines() if "1485" in l]
out = []
out.append(f"daily_status={daily['status']} daily_sha={daily['sha']} daily_chars={len(C)} daily_lines={len(lines)}")
out.append(f"r1583_status={r1583['status']} r1583_sha={r1583['sha']} r1583_chars={len(R)} r1583_lines={len(R.splitlines())}")
out.append(f"last_h2={headings[-1]}")
out.append(f"control_1475_1479_conclusion_present={len(ctrl_in)}/5 {ctrl_in}")
out.append(f"control_1480_1483_pending_not_conclusion={len(ctrl_pend)}/4 {ctrl_pend}")
out.append(f"range=1485-1569 total={len(rows)} conclusion_present={len(present)} pending={len(pending)} mention_only={len(mention_only)} missing_conclusion={len(missing)} absent_any_mention={len(absent)}")
out.append(f"present={present}")
out.append(f"pending={pending}")
out.append(f"mention_only={mention_only}")
out.append(f"missing_conclusion={missing}")
out.append("groups_of_5(start-end present/5 missing): " + "; ".join(f"{s}-{e} {p}/5缺{ms}" for s,e,p,ms in groups))
out.append("per_number(n conclusion pending heading mentions):")
for n,c,p,h,m in rows:
    out.append(f"{n} {'在' if c else '缺'} pending={int(p)} heading={int(h)} mentions={m}")
out.append(f"r1583_gap_lines={len(gap_lines)}")
for l in gap_lines: out.append("1583> "+l)
text = "\n".join(out)+"\n"
print(text, end="")
(HERE/"output.txt").write_text(text, encoding="utf-8")

def rng(ns):
    if not ns: return "无"
    parts=[]; s=pr=ns[0]
    for n in ns[1:]:
        if n==pr+1: pr=n
        else: parts.append(f"{s}" if s==pr else f"{s}–{pr}"); s=pr=n
    parts.append(f"{s}" if s==pr else f"{s}–{pr}")
    return "、".join(parts)
gtable = "\n".join(f"| {s}–{e} | {p}/5 | {ms} | {'在' if p==5 else '缺'} |" for s,e,p,ms in groups)
per = "\n".join(f"| {n} | {'在' if c else '缺'} | {int(p)} | {int(h)} | {m} |" for n,c,p,h,m in rows)
report = f"""# 第1588项：DAILY仓库版并入缺口审计（1485–1569在/缺清单，22:00终版前，只审计不补推全文）

## P2 固定表（数字全部来自 output.txt）

| 项目 | DAILY并入缺口审计1485–1569 |
|---|---|
| 样本数 | 核查{len(rows)}号（1485–1569）；结论条目在{len(present)}、缺{len(missing)}；待填{len(pending)}、仅提及{len(mention_only)}、全无提及{len(absent)} |
| 区间 | DAILY日期2026-12-13；仓库版{len(C)}字/{len(lines)}行，末节「{headings[-1]}」 |
| 宇宙与ST/退市口径 | 不适用（审计类：只核文本在/缺，不跑选股，无宇宙/ST口径） |
| 入场/离场/T+1 | 不适用（审计类：不实抓、不下单） |
| 成本三档 | 不适用（审计类：非回测，无成本） |
| 终值中位/p10/p90 | 不适用（审计类：非回测） |
| 最大回撤 | 不适用（审计类：非回测） |
| 两段 | 不适用（审计类：非回测；此处两段仅指编号分组，见下表） |
| 逐年 | 不适用（审计类：非回测） |
| 按周t | 不适用（审计类：非回测） |
| 对照组及差t | 不适用差t（审计类）；正/负对照见下：1475–1479结论在{len(ctrl_in)}/5、1480–1483待填非结论{len(ctrl_pend)}/4 |
| 滚动样本外 | 不适用（审计类：非回测） |
| 结论一句 | **1485–1569共{len(rows)}号在仓库版DAILY_2026-12-13中结论条目在{len(present)}、缺{len(missing)}（{rng(missing)}），22:00终版须整段补并入，本项只审计不补推全文，无过线候选。** |

可复跑命令：`python3 ~/workspace/goals/goal-4/hidden_files/helper-1247-1213/1588_task/run.py`（脚本经 gh_pat.py get-file 拉仓库版DAILY与1583报告，输出同目录 output.txt 并重写本 report.md）

**口径：** 「在」=仓库版DAILY中存在结论条目行 `- **编号**：`；「待填」=`- **编号 待填`（不算在）；「仅提及」=编号以独立数字出现但无结论/待填条目（不算在）；其余为缺。路径经1583报告确认：`research/helper/DAILY_2026-12-13.md`（status={daily['status']}，sha={daily['sha']}）、`research/helper/1583_task/report.md`（status={r1583['status']}，sha={r1583['sha']}）；1583报告中含1485的缺口行{len(gap_lines)}行（原文见 output.txt）。对照校验：1475–1479结论在{len(ctrl_in)}/5、1480–1483待填非结论{len(ctrl_pend)}/4，判据可区分结论/待填。trials=0，无新参数。

## 在/缺清单（汇总）

- 在（结论条目）：{len(present)}号，{rng(present)}
- 缺（无结论条目）：{len(missing)}号，{rng(missing)}
- 其中待填：{len(pending)}号，{rng(pending)}；仅提及：{len(mention_only)}号，{rng(mention_only)}；全无提及：{len(absent)}号，{rng(absent)}

## 按5号增量节分组

| 增量节 | 在 | 缺 | 判定 |
|---|---|---|---|
{gtable}

## 逐号清单（pending/heading为0/1，mentions为独立数字出现次数）

| 编号 | 结论条目 | pending | heading | mentions |
|---|---|---|---|---|
{per}

## 22:00终版前处置（只列清单，不补推）

缺失{len(missing)}号（{rng(missing)}）须在22:00终版时按各增量节结论逐号补并入并复核正式过线计数；本项未推送DAILY全文、未改HELPER_TODO。**无过线候选**（审计类，只写文件不打扰）。
"""
(HERE/"report.md").write_text(report, encoding="utf-8")
