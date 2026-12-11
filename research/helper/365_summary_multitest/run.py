#!/usr/bin/env python3
"""第365项: 已✅条目结论层 p 值抽取 + Holm/BH 校正.

口径(重要): 只解析 HELPER_TODO.md 中带✅的行里明写的 p 值
(p=0.001 / p<0.05 / p=0.012/0.074/0.033 斜杠续列).
这是"条目结论层抽取", 不是全量检验分母: 绝大多数条目只写 t 值/
"不显著"/终值, 不写 p; 同一假设(62身份)在多项重复出现.
故 m=抽取到的 p 总数做 Holm/BH 只是下限分母演示, 不能替代
281/252 的搜索分母校正(N>=1866 全灭). Holm 已校正值单列不入分母.
用法: python3 run.py [HELPER_TODO.md路径]  (同时在脚本目录生成 summary_multitest.md)
"""
import re, sys
from pathlib import Path

CANDIDATES = [
    Path.home() / "workspace/goals/goal-4/hidden_files/helper-20261212-0507/HELPER_TODO.md",
    Path("research/HELPER_TODO.md"),
    Path(__file__).resolve().parents[2] / "HELPER_TODO.md",
]
todo = Path(sys.argv[1]) if len(sys.argv) > 1 else next(p for p in CANDIDATES if p.exists())
lines = todo.read_text(encoding="utf-8").splitlines()

done = [ln for ln in lines if "✅" in ln]
# p=0.012/0.074/0.033 : 首值 + 斜杠续列; p<0.05 / p≤x 按上界值记并标注
P_RE = re.compile(r"(?<![A-Za-z])p\s*([=<≤>])\s*(0?\.\d+)((?:/0?\.\d+)*)", re.I)
HOLM_RE = re.compile(r"Holm(?:后| p)?\s*(?:全)?\s*(0?\.\d+(?:/0?\.\d+)*|1\.0)", re.I)
ITEM_RE = re.compile(r"^\s*(?:[-*]\s*)?(\d+|K\d+|R\d+)[.、\s]")

rows, holm_rows = [], []
for ln in done:
    m_item = ITEM_RE.match(ln)
    item = m_item.group(1) if m_item else "?"
    # 只取✅之后的结论段, 避免题目里预写的 p<0.05 等被当结果
    concl = ln.split("✅", 1)[1]
    for m in P_RE.finditer(concl):
        vals = [m.group(2)] + [v for v in m.group(3).split("/") if v]
        for i, v in enumerate(vals):
            rows.append(dict(item=item, op=m.group(1) if i == 0 else "=",
                             p=float(v), raw=("p" + m.group(1) + v) if i == 0 else "p=" + v + "(斜杠续列)",
                             ctx=concl.strip()[:90]))
    for m in HOLM_RE.finditer(concl):
        holm_rows.append((item, m.group(0)))

m = len(rows)
order = sorted(range(m), key=lambda i: rows[i]["p"])
# Holm adjusted p (step-down, 单调化)
run_max = 0.0
for rank, i in enumerate(order, 1):
    run_max = max(run_max, min(1.0, (m - rank + 1) * rows[i]["p"]))
    rows[i]["holm"] = run_max
# BH q (step-up, 单调化)
run_min = 1.0
for rank, i in reversed(list(enumerate(order, 1))):
    run_min = min(run_min, min(1.0, m / rank * rows[i]["p"]))
    rows[i]["bh"] = run_min
for r in rows:
    r["bonf"] = min(1.0, m * r["p"])

sig = [r for r in rows if r["p"] < 0.05]
holm_ok = [r for r in rows if r["holm"] <= 0.05]
bh_ok = [r for r in rows if r["bh"] <= 0.05]
items_with_p = sorted({r["item"] for r in rows}, key=lambda x: (len(x), x))
no_p_sig_word = [ln for ln in done if "显著" in ln.split("✅", 1)[1]
                 and not P_RE.search(ln.split("✅", 1)[1])]

out = []
out.append(f"source={todo}")
out.append(f"done_lines_with_check={len(done)} extracted_p_total_m={m} "
           f"items_with_p={len(items_with_p)}:{','.join(items_with_p)}")
out.append(f"done_lines_mention_significance_without_numeric_p={len(no_p_sig_word)}")
out.append(f"p<0.05_count={len(sig)} holm_survivors_m{m}={len(holm_ok)} bh_survivors_m{m}={len(bh_ok)}")
out.append("")
out.append("== extracted p values (conclusion-layer only, NOT full trial denominator) ==")
out.append("item | raw | p | bonf_p | Holm_p | BH_q | p<0.05 | Holm<=0.05 | BH<=0.05")
for i in order:
    r = rows[i]
    out.append(f"{r['item']} | {r['raw']} | {r['p']:.4f} | {r['bonf']:.4f} | {r['holm']:.4f} | "
               f"{r['bh']:.4f} | {r['p'] < 0.05} | {r['holm'] <= 0.05} | {r['bh'] <= 0.05}")
out.append("")
out.append("== already-Holm-adjusted values in conclusions (excluded from m, do not re-correct) ==")
for item, txt in holm_rows:
    out.append(f"{item} | {txt}")
out.append("")
out.append("== large-N contrast (281/252: rank-1 BH q = Bonferroni p = min(1,N*p)) ==")
pmin = min(r["p"] for r in rows)
for N in (124, 1866, 2366, 15000, 17366):
    out.append(f"N={N} bonf_alpha={0.05/N:.3e} min_extracted_p={pmin:.4f} "
               f"rank1_adj={min(1.0, N*pmin):.4f} survives={N*pmin <= 0.05} "
               f"max_N_for_min_p={0.05/pmin:.1f}")
out.append("")
out.append("NOTE extraction bias: most done items report t/terminal values without numeric p; "
           "same hypothesis repeats across items (62 identity in 245/280/333, G2 in 334); "
           "p-values are conditional/permutation/placebo, not search-corrected. "
           "m above is a lower-bound denominator only.")
out.append("CONCLUSION: at extracted m, Holm/BH survivors are listed above; under 281 search "
           "denominator N>=1866 even the smallest extracted p fails rank-1 BH/Bonferroni "
           "(all wiped out), so no conclusion is upgraded by this summary.")
text = "\n".join(out)
print(text)

# summary_multitest.md (父级推 research/helper/summary_multitest.md)
def tbl(rs):
    s = ["| 条目 | 原文 | p | Holm p | BH q |", "|---|---|---|---|---|"]
    for r in sorted(rs, key=lambda x: x["p"]):
        s.append(f"| {r['item']} | {r['raw']} | {r['p']:.4f} | {r['holm']:.4f} | {r['bh']:.4f} |")
    return s

summary = "\n".join([
    "# 已过 p<0.05 结论汇总与多重检验校正（第365项）", "",
    f"抽取口径：HELPER_TODO.md 带✅行结论段中明写的 p 值（含斜杠续列），共 m={m} 个，"
    f"来自 {len(items_with_p)} 项（{','.join(items_with_p)}）；✅行共 {len(done)} 行，"
    f"另有 {len(no_p_sig_word)} 行只写「显著/不显著」无数值 p，未入分母。", "",
    "**这是条目结论层抽取、非全量检验分母**：多数条目只报 t 值/终值不报 p，"
    "同一假设跨项重复（如 62 身份见 245/280/333），p 多为条件置换/安慰剂口径、未校正规则搜索。"
    "下表 Holm/BH 以 m 为分母只是下限演示；按 281/252 搜索分母 N≥1866，"
    f"最小 p={pmin:.4f} 的名次1 BH/Bonferroni 校正值={min(1.0,1866*pmin):.4f}，全灭，无结论因此升级。", "",
    f"## p<0.05 项（{len(sig)} 个）", "", *tbl(sig), "",
    f"## Holm 校正后 ≤0.05（m={m}，{len(holm_ok)} 个）", "", *tbl(holm_ok), "",
    f"## BH 校正后 q≤0.05（m={m}，{len(bh_ok)} 个）", "", *tbl(bh_ok), "",
    "## 已是 Holm 校正值的结论（不重复校正、未入 m）", "",
    *[f"- 第{item}项：{txt}" for item, txt in holm_rows], "",
    "未核实：全量检验的完整 p 值向量无记录（281 同结论）；抽取外条目的真实 p 未核实，"
    "不得用本表分母替代搜索分母记账。明细与可复跑脚本见 research/helper/365_summary_multitest/。", "",
])
(Path(__file__).resolve().parent / "summary_multitest.md").write_text(summary, encoding="utf-8")
