#!/usr/bin/env python3
"""939 多重检验校正: 解析 HELPER_TODO.md 计数 + Bonferroni/BH 校正。
口径: 工单数 != 参数试验数。15000/17366 为 TODO 既有结论转引(见锚点行), 非本脚本重数。
显式 p/t 仅为打勾结论中明写者, 是有偏子集(未报告者不可见), BH 精确值未核实,
仅给'未报告 p 按 1 填充'情景。t->p 用正态近似(自由度未核实)。
"""
import math, re
from pathlib import Path
from statistics import NormalDist

BASE = Path(__file__).resolve().parents[2]  # helper-loop/
TODO = BASE / "HELPER_TODO.md"
text = TODO.read_text(errors="ignore")
lines = text.splitlines()

items = []  # (num, checked, line)
for l in lines:
    m = re.match(r"\s*(\d{1,4})[\.、]\s", l)
    if m:
        items.append((int(m.group(1)), "✅" in l, l))
checked = [x for x in items if x[1]]
print(f"todo_lines={len(lines)} chars={len(text)} checkmarks_total={text.count('✅')}")
print(f"numbered_lines={len(items)} unique_nums={len({n for n,_,_ in items})} "
      f"num_range={min(n for n,_,_ in items)}-{max(n for n,_,_ in items)}")
print(f"checked_numbered_lines={len(checked)} unique_checked_nums={len({n for n,_,_ in checked})} "
      f"unchecked_lines={len(items)-len(checked)}")
from collections import Counter
dups = sorted(k for k, v in Counter(n for n, _, _ in items).items() if v > 1)
print(f"duplicate_nums={dups}")
print(f"stage_report_md_local={len(list((BASE/'stage').glob('*/report.md')))}")

# 锚点行(既有 trials 数字来源, 原样摘结论尾)
for n in (31, 98, 115, 252, 281, 365, 407, 429, 484, 923):
    for nn, c, l in items:
        if nn == n:
            print(f"anchor_{n}: {l[l.find('✅'):][:180] if '✅' in l else l[:180]}")

# 显式 p / t(仅打勾结论明写)
ps, ts = [], []
for n, c, l in checked:
    for m in re.finditer(r"(?<![A-Za-z0-9])p\s*([=<])\s*(0?\.\d+)", l):
        ps.append((float(m.group(2)), m.group(1), n))
    for m in re.finditer(r"(?<![A-Za-z])t\s*=\s*([+-]?\d+\.\d+)", l):
        ts.append((float(m.group(1)), n))
ps_sorted = sorted(ps)
print(f"explicit_p_in_checked={len(ps)} explicit_t_eq_in_checked={len(ts)}")
print("explicit_p_sorted=" + ",".join(f"{p:g}({s},#{n})" for p, s, n in ps_sorted))
print("top_positive_t=" + ",".join(f"{t:g}(#{n})" for t, n in sorted(ts, reverse=True)[:8]))
print("most_negative_t=" + ",".join(f"{t:g}(#{n})" for t, n in sorted(ts)[:5]))

def bh_adj(pvals):
    """BH adjusted p-values (step-up), input list -> adj list same order."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj = [1.0] * m
    run = 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        run = min(run, pvals[i] * m / rank)
        adj[i] = min(1.0, run)
    return adj

# 候选(明写 t/p, 来源工单号); t->p 正态近似双侧
nd = NormalDist()
def p_from_t(t):
    return 2 * (1 - nd.cdf(abs(t)))
cands = [
    ("cold62_t(115)", p_from_t(1.11)),
    ("W4_t(115)", p_from_t(3.0)),
    ("W4_cond_t(251)", p_from_t(3.12)),
    ("W4_with_cash_weeks_t(251)", p_from_t(1.38)),
    ("41_hold60_t(382,overlap)", p_from_t(4.171)),
    ("38_Q5-Q1_t(38)", p_from_t(3.988)),
    ("min_explicit_p_perm(245/280/334/360)", 0.001),
]
for name, p in cands:
    print(f"cand {name} raw_p={p:.6g} max_m_bonf_survive={int(0.05//p) if p>0 else 'inf'}")

# 分母情景: 显式p子集 / 已打勾工单行(下限族,非trials) / 15000下限 / 17366上限(252)
explicit_vals = [p for p, s, n in ps_sorted if s == "="]  # p<0.05 为界非点值, 剔除
print(f"explicit_p_point_values={len(explicit_vals)} (p<.. bounds excluded)")
for m, label in [(len(explicit_vals), "explicit_p_subset_BIASED"),
                 (len(checked), "checked_workorder_lines_LOWERBOUND_not_trials"),
                 (15000, "trials_lower_15000_TODO31_98_115"),
                 (17366, "trials_upper_17366_TODO252")]:
    alpha_b = 0.05 / m
    zthr = nd.inv_cdf(1 - alpha_b / 2)
    # BH情景: 显式点p + 其余(m-len)个按1填充
    filled = explicit_vals + [1.0] * max(0, m - len(explicit_vals))
    bh = bh_adj(filled[:m]) if m >= len(explicit_vals) else bh_adj(explicit_vals)
    bh_surv = sum(1 for a in bh if a <= 0.05)
    bonf_surv_explicit = sum(1 for p in explicit_vals if p <= alpha_b)
    print(f"m={m} [{label}] bonf_alpha={alpha_b:.4g} |z|_thr={zthr:.3f} "
          f"expected_FP_at_0.05={m*0.05:.1f} bonf_surv_explicit={bonf_surv_explicit} "
          f"BH_surv_filled_with_1={bh_surv}")
    for name, p in cands:
        print(f"  m={m} {name} bonf_adj_p={min(1.0, m*p):.4g}")

# 484 时点对照: 已✅470/496(484行明写) -> 现在
print(f"since_484: checked_lines 470 -> {len(checked)} (+{len(checked)-470}); "
      "trials增量未核实(工单增量不可加到参数试验数, 单位不同/重叠未知)")
print("verdict: at m=15000/17366 no listed candidate survives Bonferroni (min adj=0.4549, #382-41) "
      "and BH(filled-with-1, explicit p only) survivors=0; at m=917 only #382-41 t-derived "
      "survives Bonferroni (adj=0.02781) but 917 is workorders not trials; "
      "exact BH on full trial family unverified (full p vector not reported)")
