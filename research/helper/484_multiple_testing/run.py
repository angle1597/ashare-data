#!/usr/bin/env python3
"""484 多重检验折扣: 文本层审计 /tmp/HELPER_TODO.md
只抽 ✅ 结论层明写的原始 p 与精确 t; 已校正 p 单列不重校正;
t 无自由度不换算 p, 只与 Bonferroni 正态近似 |z| 门槛比大小(标注近似)。
试验总数: 报告多个分母下限/情景, 不把重叠口径相加, 不编未明写试验数。
"""
import re, hashlib, statistics
from pathlib import Path

SRC = Path("/tmp/HELPER_TODO.md")
text = SRC.read_text(encoding="utf-8", errors="replace")
lines = text.splitlines()
print(f"source={SRC} bytes={len(text.encode())} sha256={hashlib.sha256(text.encode()).hexdigest()}")
print(f"lines={len(lines)}")

items = []
for ln in lines:
    m = re.match(r"^(\d+)\.\s", ln)
    if m:
        items.append((int(m.group(1)), ln))
done = [(i, l) for i, l in items if "✅" in l]
notdone = [i for i, l in items if "✅" not in l]
print(f"funnel numbered_items={len(items)} unique={len(set(i for i,_ in items))} "
      f"range={min(i for i,_ in items)}-{max(i for i,_ in items)}")
print(f"funnel done_check_items={len(done)} not_done={len(notdone)} not_done_ids={notdone}")
print("note done_items含审计/索引/工作流等非策略项, 不是策略试验数本身; 每项内部参数格数多未明写=未核实")

# ---- 原始 p 抽取 (仅 ✅ 后结论层) ----
# p=0.012/0.074/0.033 斜杠续列展开; Holm/Bonferroni/BH 已校正值不进原始族
raw_p = []          # (item, raw_str, value)
adjusted_mentions = []
ineq_p = []
for i, l in done:
    c = l.split("✅", 1)[1]
    for m in re.finditer(r"(?<!Holm)(?<!Holm后)(?<![A-Za-z])p\s*=\s*(0?\.\d+|1\.0+|0)((?:\s*/\s*0?\.\d+)*)", c):
        vals = [m.group(1)] + re.findall(r"0?\.\d+", m.group(2) or "")
        for k, v in enumerate(vals):
            raw_p.append((i, m.group(0) if k == 0 else f"{m.group(0)}[续列{k}]", float(v)))
    for m in re.finditer(r"Holm\s*(?:p全|后)?\s*(0?\.\d+(?:\s*/\s*0?\.\d+)*|1\.0)", c):
        adjusted_mentions.append((i, m.group(0)))
    for m in re.finditer(r"(?<![A-Za-z])p\s*[<>≤≥]\s*0?\.\d+", c):
        ineq_p.append((i, m.group(0)))

def bh_q(ps, N=None):
    """BH q; N>m 时假设未报告 p 全部 >= 已报告且按 null 填充(407敏感性口径), 仅作情景。"""
    m = len(ps); N = N or m
    order = sorted(range(m), key=lambda k: ps[k])
    q = [0.0] * m; prev = 1.0
    for rank in range(m, 0, -1):
        k = order[rank - 1]
        prev = min(prev, ps[k] * N / rank)
        q[k] = min(1.0, prev)
    return q

ps = [v for _, _, v in raw_p]
qs = bh_q(ps)
print(f"\nraw_p_extracted m_p={len(raw_p)} items={sorted(set(i for i,_,_ in raw_p))}")
print(f"raw_p<0.05={sum(v<0.05 for v in ps)} raw_p<0.01={sum(v<0.01 for v in ps)} min_p={min(ps)}")
print(f"already_adjusted_mentions_excluded={adjusted_mentions}")
print(f"inequality_p_mentions_not_numeric_family={ineq_p}")
print("item | raw_text | p | Bonf_p(m_p) | BH_q(m_p) | Bonf_surv | BH_surv")
for (i, raw, v), q in sorted(zip(raw_p, qs), key=lambda x: x[0][2]):
    print(f"{i} | {raw} | {v:.4f} | {min(1,v*len(ps)):.4f} | {q:.4f} | {v*len(ps)<=0.05} | {q<=0.05}")
print(f"survivors_at_m_p Bonferroni={sum(v*len(ps)<=0.05 for v in ps)} BH={sum(q<=0.05 for q in qs)}")

# ---- 分母情景 (重叠口径, 不相加) ----
print("\n== denominator scenarios (overlapping definitions, do NOT sum) ==")
print(f"done_items={len(done)} (item count only, incl non-strategy; internal grids unverified)")
for i, l in items:
    if i in (115, 252, 281, 365, 407, 429):
        print(f"ref_item_{i}: {l.split('✅',1)[1].strip() if '✅' in l else l.strip()}")
scenarios = [("m_p_extracted_only", len(ps)), ("done_items", len(done)),
             ("407_main_family_p_reported", 482), ("281_N_lower", 1866),
             ("252_trials_low", 15000), ("252_trials_high", 17366)]
nd = statistics.NormalDist()
for name, N in scenarios:
    qN = bh_q(ps, N=N)
    bonf_surv = sum(v * N <= 0.05 for v in ps)
    bh_surv = sum(q <= 0.05 for q in qN)
    zthr = nd.inv_cdf(1 - 0.05 / (2 * N))
    print(f"{name} N={N} bonf_alpha={0.05/N:.3e} min_p_bonf_adj={min(1,min(ps)*N):.4f} "
          f"Bonf_survivors={bonf_surv} BH_survivors_nullfill={bh_surv} |z|_thr_normalapprox={zthr:.3f} "
          f"max_N_for_min_p_bonf={0.05/min(ps):.1f}")

# ---- 精确 t 抽取 (不换算 p) ----
exact_t, bound_t = [], []
for i, l in done:
    c = l.split("✅", 1)[1]
    for m in re.finditer(r"(?<![A-Za-z])t\s*(=|≈|约)\s*([+-]?\d+(?:\.\d+)?)", c):
        exact_t.append((i, m.group(0), float(m.group(2))))
    for m in re.finditer(r"周t\s*(-\d+(?:\.\d+)?)", c):   # 周t-6.414 式
        exact_t.append((i, m.group(0), float(m.group(1))))
    for m in re.finditer(r"(?<![A-Za-z])t\s*([<>≤≥])\s*([+-]?\d+(?:\.\d+)?)", c):
        bound_t.append((i, m.group(0)))
# 去掉 |t|= 这类最大值口径? 保留但标注: 320 两两最大|t|=1.10
print(f"\nexact_t_extracted={len(exact_t)} items={len(set(i for i,_,_ in exact_t))} bound_t_mentions={len(bound_t)} {bound_t}")
print(f"exact_t |t|>=1.96: {sum(abs(v)>=1.96 for _,_,v in exact_t)} "
      f"(pos>={1.96}: {sum(v>=1.96 for _,_,v in exact_t)}, neg<=-1.96: {sum(v<=-1.96 for _,_,v in exact_t)})")
for name, N in scenarios:
    zthr = nd.inv_cdf(1 - 0.05 / (2 * N))
    over = [(i, raw, v) for i, raw, v in exact_t if abs(v) >= zthr]
    print(f"t_over_bonf_zthr {name} N={N} thr={zthr:.3f} n={len(over)} pos={sum(v>0 for _,_,v in over)} neg={sum(v<0 for _,_,v in over)} {over}")
print("top_abs_exact_t:")
for i, raw, v in sorted(exact_t, key=lambda x: -abs(x[2]))[:15]:
    print(f"  item{i} {raw} t={v}")
print("\nNOTE t语义异质(周t/差值t/事件t/最大值|t|)且自由度未明写, 不换算p; 同一结果跨项重复报告(如103/105同值)未去重=未核实。")
print("NOTE 未明写p的已✅项占绝大多数, m_p只是结论层下限; 真实试验总数未核实, 校正只会更严。")
print("CONCLUSION extracted-m下存活见上; 任一更大分母(done_items起)Bonf/BH存活均为0, 无可交易显著性升级。")
