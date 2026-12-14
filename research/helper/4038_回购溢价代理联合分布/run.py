#!/usr/bin/env python3
"""4038 回购溢价与金额代理联合分布：只描述，不测收益不分档选优。
读 4032 premium_detail.csv，both 子集（premium 与 proxy_amt20 均有限、proxy>0）。
中位切分仅描述性四象限，非分档选优；极端代理剔 top1% 仅对照双报，主口径不删样本。
"""
import csv, math, os
from collections import Counter, defaultdict

SRC = os.path.expanduser("~/workspace/4032_task/premium_detail.csv")
OUT_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "joint_detail.csv")

def median(xs):
    s = sorted(xs); n = len(s)
    return s[n//2] if n % 2 else (s[n//2-1] + s[n//2]) / 2

def pearson(x, y):
    n = len(x); mx = sum(x)/n; my = sum(y)/n
    num = sum((a-mx)*(b-my) for a, b in zip(x, y))
    den = math.sqrt(sum((a-mx)**2 for a in x) * sum((b-my)**2 for b in y))
    return num/den if den else float("nan")

def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0]*len(xs); i = 0
    while i < len(order):
        j = i
        while j+1 < len(order) and xs[order[j+1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1  # average rank, 1-based
        for k in range(i, j+1):
            r[order[k]] = avg
        i = j+1
    return r

def spearman(x, y):
    return pearson(ranks(x), ranks(y))

def quadrants(rows, med_p, med_x):
    """H: > median, L: <= median. Keys HH/HL/LH/LL = premium/proxy."""
    c = Counter()
    for r in rows:
        c[("H" if r["premium"] > med_p else "L") + ("H" if r["proxy"] > med_x else "L")] += 1
    return c

rows_all = list(csv.DictReader(open(SRC, encoding="utf-8")))
rows = []
for r in rows_all:
    try:
        p = float(r["premium"]); x = float(r["proxy_amt20"])
    except (TypeError, ValueError):
        continue
    if math.isfinite(p) and math.isfinite(x) and x > 0:
        rows.append({"date": r["announce_date"], "year": r["announce_date"][:4],
                     "code": r["code"], "name": r["name"], "premium": p, "proxy": x,
                     "log_proxy": math.log(x)})

n = len(rows)
prem = [r["premium"] for r in rows]; prox = [r["proxy"] for r in rows]
logp = [r["log_proxy"] for r in rows]
med_p, med_x = median(prem), median(prox)
print(f"FUNNEL total_rows={len(rows_all)} both={n}")
print(f"MEDIAN premium_both={med_p:.4f} proxy_both={med_x:.4f} log_proxy_med={median(logp):.4f}")
print(f"CORR_ALL n={n} pearson_premium_vs_logproxy={pearson(prem, logp):.4f} "
      f"spearman_premium_vs_logproxy={spearman(prem, logp):.4f} "
      f"pearson_premium_vs_proxy_raw={pearson(prem, prox):.4f}")

q = quadrants(rows, med_p, med_x)
for k in ["HH", "HL", "LH", "LL"]:
    print(f"QUADRANT {k} count={q[k]} share={q[k]/n:.4f}")
print(f"QUADRANT_SUM count={sum(q.values())} diag_HH_LL={q['HH']+q['LL']} share={(q['HH']+q['LL'])/n:.4f} "
      f"offdiag_HL_LH={q['HL']+q['LH']} share={(q['HL']+q['LH'])/n:.4f}")

# 极端代理影响：剔 top1%（ceil）仅对照，主口径不删
k_top = math.ceil(0.01 * n)
thr = sorted(prox, reverse=True)[k_top-1]
kept = [r for r in rows if r["proxy"] < thr]  # 严格小于第k大，确保恰剔k_top（无并列时）
# 若有并列导致剔除数 != k_top，按排序位置精确剔除
if len(rows) - len(kept) != k_top:
    kept = sorted(rows, key=lambda r: r["proxy"])[:n-k_top]
top = sorted(rows, key=lambda r: r["proxy"], reverse=True)[:k_top]
print(f"EXTREME_PROXY top1pct_k={k_top} threshold_min_top={thr:.4f} "
      f"top_values={[round(r['proxy'],4) for r in top]}")
kp = [r["premium"] for r in kept]; kl = [r["log_proxy"] for r in kept]; kx = [r["proxy"] for r in kept]
print(f"CORR_EX_TOP1PCT n={len(kept)} pearson_premium_vs_logproxy={pearson(kp, kl):.4f} "
      f"spearman_premium_vs_logproxy={spearman(kp, kl):.4f} "
      f"pearson_premium_vs_proxy_raw={pearson(kp, kx):.4f}")
print(f"CORR_DELTA pearson_log={pearson(kp,kl)-pearson(prem,logp):+.4f} "
      f"spearman={spearman(kp,kl)-spearman(prem,logp):+.4f} "
      f"pearson_raw={pearson(kp,kx)-pearson(prem,prox):+.4f}")

# 逐年：相关 + 以全样本中位为切点的四象限（可比口径，仅描述）
by_year = defaultdict(list)
for r in rows:
    by_year[r["year"]].append(r)
for y in sorted(by_year):
    yr = by_year[y]; yp = [r["premium"] for r in yr]; yl = [r["log_proxy"] for r in yr]
    yx = [r["proxy"] for r in yr]; yq = quadrants(yr, med_p, med_x)
    print(f"YEAR {y} n={len(yr)} premium_med={median(yp):.4f} proxy_med={median(yx):.4f} "
          f"pearson_log={pearson(yp, yl):.4f} spearman={spearman(yp, yl):.4f} "
          f"HH={yq['HH']} HL={yq['HL']} LH={yq['LH']} LL={yq['LL']}")

with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["announce_date", "code", "name", "premium", "proxy_amt20", "log_proxy", "quadrant"])
    for r in rows:
        quad = ("H" if r["premium"] > med_p else "L") + ("H" if r["proxy"] > med_x else "L")
        w.writerow([r["date"], r["code"], r["name"], f"{r['premium']:.6f}",
                    f"{r['proxy']:.6f}", f"{r['log_proxy']:.6f}", quad])
print(f"WROTE joint_detail.csv rows={n}")
print("NOTE median split descriptive only, not tier selection; no returns tested; formal_pass=0")
