#!/usr/bin/env python3
"""5069 退市前60日收益分布(消失股口径,formal_pass=0)。

数据源(5066_task/run.py引用的9年日线缓存):
  ~/workspace/18w-work/data/cache_full5_9y.npz (2167x3446, 2018-01-02..2026-12-08, O/C/H/L/V)
  ~/workspace/18w-work/bs_aligned_9y.npz       (同时点 isST, days/syms 断言一致)

口径(双锚点并报,因C无内部NaN、末端有冻结尾巴):
- 宇宙:沪深主板前缀 600/601/603/605/000/001/002/003(3446只全过),含退市,不按现名删史。
- A锚(5066/5003对照口径):末次有价日(last finite C>0)距样本末>=250个交易日。
- B锚(真实最后成交):末次成交日(last V>0且C>0)距样本末>=250个交易日。
  A锚末端常有零量冻结段(停牌/整理期价格前填),故A的5/20日中位被压向0;B锚更接近
  "最后交易日"。两锚都只是"消失",不等于交易所退市名单:含吸收合并/代码变更/长停等。
- 收益:R_k = C[锚]/C[锚-k]-1,k=60/20/5,为市场交易日行距(C已前填,无内部NaN,
  故与该股自身有价观测距等价;A/B锚均要求锚>=k且两端C>0,不足者计入漏斗剔除)。
- 对照组:存续股(末次有价距样本末<20个交易日)以样本末为锚的同窗拖尾收益。
- 分位数为numpy默认线性插值。成本行仅为假设单边离场成本变换 (1+R)*(1-费率)-1。
formal_pass=0(描述性分布测算,非策略过线判定)。
"""
import hashlib, os
import numpy as np

P1 = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")
P2 = os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


print("SHA cache_full5_9y", sha(P1))
print("SHA bs_aligned_9y ", sha(P2))
d = np.load(P1); b = np.load(P2)
C = d["C"].astype(float); V = d["V"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
ISST = b["isST"].astype(bool)
assert b["days"].tolist() == days and b["syms"].tolist() == syms
T, N = C.shape
print(f"shape=({T},{N}) days {days[0]}..{days[-1]}")
main = np.array([x[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for x in syms])
print("FUNNEL mainboard_prefix_pass", int(main.sum()), "/", N)

last_fin = np.full(N, -1); last_vol = np.full(N, -1)
for j in range(N):
    f = np.where(main[j] & np.isfinite(C[:, j]) & (C[:, j] > 0))[0]
    v = np.where(main[j] & np.isfinite(C[:, j]) & (C[:, j] > 0)
                 & np.isfinite(V[:, j]) & (V[:, j] > 0))[0]
    if len(f): last_fin[j] = f[-1]
    if len(v): last_vol[j] = v[-1]
# internal NaN check (C forward-filled?)
internal_nan = 0
for j in range(N):
    f = np.where(np.isfinite(C[:, j]))[0]
    if len(f): internal_nan += int((np.diff(f) - 1).sum())
print("FUNNEL never_finite", int((last_fin < 0).sum()),
      "ever_finite", int((last_fin >= 0).sum()),
      "internal_nan_cells_between_first_last", internal_nan)


def pick(last, gap):
    return {j: int(last[j]) for j in range(N) if last[j] >= 0 and last[j] < T - gap}


for gap in (60, 120, 250):
    print(f"FUNNEL gap>={gap} A_last_finite n={len(pick(last_fin, gap))} "
          f"B_last_vol n={len(pick(last_vol, gap))} cutoff_last<={days[T-gap-1]}")
A = pick(last_fin, 250); B = pick(last_vol, 250)
print(f"MAIN A n={len(A)} anchor_range {min(days[t] for t in A.values())}..{max(days[t] for t in A.values())}")
print(f"MAIN B n={len(B)} anchor_range {min(days[t] for t in B.values())}..{max(days[t] for t in B.values())}")
print("overlap", len(set(A) & set(B)),
      "A_only", [(syms[j], days[A[j]]) for j in A if j not in B],
      "B_only", [(syms[j], days[B[j]]) for j in B if j not in A])


def rets(S, k):
    out, dropped = [], 0
    for j, t in S.items():
        if t >= k and C[t - k, j] > 0 and np.isfinite(C[t - k, j]):
            out.append(C[t, j] / C[t - k, j] - 1)
        else:
            dropped += 1
    return np.array(out), dropped


def desc(tag, r, dropped=0):
    print(f"{tag} n={len(r)} dropped={dropped} median={np.median(r):.4f} "
          f"p10={np.percentile(r,10):.4f} p25={np.percentile(r,25):.4f} "
          f"p75={np.percentile(r,75):.4f} p90={np.percentile(r,90):.4f} "
          f"mean={r.mean():.4f} share_lt_-50={(r<-0.5).mean():.4f}({int((r<-0.5).sum())}) "
          f"share_lt_-30={(r<-0.3).mean():.4f} share_lt_0={(r<0).mean():.4f} "
          f"exact0={int((r==0).sum())} min={r.min():.4f} max={r.max():.4f}")
    return r


res = {}
for name, S in (("A_last_finite", A), ("B_last_vol", B)):
    for k in (60, 20, 5):
        r, dr = rets(S, k)
        res[(name, k)] = desc(f"{name} R{k}", r, dr)

print("\n-- sensitivity: 60d median by gap threshold --")
for gap in (60, 120, 250):
    for name, last in (("A", last_fin), ("B", last_vol)):
        r, dr = rets(pick(last, gap), 60)
        print(f"gap>={gap} {name} n={len(r)} median60={np.median(r):.4f} "
              f"p10={np.percentile(r,10):.4f} share_lt_-50={(r<-0.5).mean():.4f}")

print("\n-- frozen tail (A set): last_finite - last_vol gap in trading days --")
gaps = np.array([last_fin[j] - last_vol[j] for j in A if last_vol[j] >= 0])
print(f"n={len(gaps)} median={np.median(gaps):.1f} p90={np.percentile(gaps,90):.1f} "
      f"max={gaps.max()} share>=5={(gaps>=5).mean():.4f}({int((gaps>=5).sum())}) "
      f"share>=20={(gaps>=20).mean():.4f}({int((gaps>=20).sum())}) share>=60={int((gaps>=60).sum())}")

print("\n-- composition (disappearance != delisting evidence) --")
for name, S in (("A", A), ("B", B)):
    st_anchor = sum(bool(ISST[t, j]) for j, t in S.items())
    st_m60 = sum(bool(ISST[t - 60, j]) for j, t in S.items() if t >= 60)
    ever_st = sum(bool(ISST[:t + 1, j].any()) for j, t in S.items())
    px = np.array([C[t, j] for j, t in S.items()])
    print(f"{name} n={len(S)} ST@anchor={st_anchor} ST@anchor-60={st_m60} everST={ever_st} "
          f"neverST={len(S)-ever_st} last_px<1={int((px<1).sum())} last_px>=3={int((px>=3).sum())} "
          f"last_px_median={np.median(px):.4f}")
top = sorted(((C[t, j], syms[j], days[t]) for j, t in A.items()), reverse=True)[:5]
print("A highest last prices (merger/code-change-like, unverified cause):",
      [(s, dt, round(float(p), 2)) for p, s, dt in top])

print("\n-- by anchor year (A / B, 60d) --")
for y in range(2018, 2027):
    line = []
    for S in (A, B):
        sub = {j: t for j, t in S.items() if days[t][:4] == str(y)}
        if sub:
            r, _ = rets(sub, 60)
            line.append(f"n={len(r)} med60={np.median(r):.4f} lt-50={(r<-0.5).mean():.3f}")
        else:
            line.append("n=0")
    print(y, " | ".join(line))

print("\n-- two segments by anchor year <=2022 / >=2023 (60d) --")
for name, S in (("A", A), ("B", B)):
    for lab, cond in (("<=2022", lambda t: days[t] < "2023"), (">=2023", lambda t: days[t] >= "2023")):
        sub = {j: t for j, t in S.items() if cond(t)}
        r, _ = rets(sub, 60)
        print(f"{name} {lab} n={len(r)} median60={np.median(r):.4f} p10={np.percentile(r,10):.4f} "
              f"share_lt_-50={(r<-0.5).mean():.4f}")

print("\n-- aligned equal-weight path -60..0 (descriptive, not a portfolio) --")
for name, S in (("A", A), ("B", B)):
    rel = np.array([[C[t - 60 + i, j] / C[t - 60, j] for i in range(61)]
                    for j, t in S.items() if t >= 60])
    path = rel.mean(0)
    dd = float((path / np.maximum.accumulate(path) - 1).min())
    print(f"{name} n={len(rel)} ew_terminal={path[-1]:.4f} ew_max_dd={dd:.4f} "
          f"median_terminal={np.median(rel[:, -1]):.4f}")

print("\n-- hypothetical single exit cost on 60d median --")
for name in ("A_last_finite", "B_last_vol"):
    med = float(np.median(res[(name, 60)]))
    print(name, " ".join(f"cost{rate}:{(1+med)*(1-rate)-1:.4f}" for rate in (0.0025, 0.005, 0.01)))

print("\n-- survivors control (last finite within 20d of sample end, anchor=last finite) --")
SURV = {j: int(last_fin[j]) for j in range(N) if last_fin[j] >= T - 20}
print("survivors n=", len(SURV))
for k in (60, 20, 5):
    r, dr = rets(SURV, k)
    desc(f"SURV R{k}", r, dr)
    if k == 60:
        surv60 = r
for name in ("A_last_finite", "B_last_vol"):
    r = res[(name, 60)]
    # Welch t for mean difference (descriptive; distributions skewed/clustered)
    se = np.sqrt(r.var(ddof=1) / len(r) + surv60.var(ddof=1) / len(surv60))
    print(f"Welch mean diff {name}-SURV 60d: diff={r.mean()-surv60.mean():.4f} t={(r.mean()-surv60.mean())/se:.2f} "
          f"median_diff={np.median(r)-np.median(surv60):.4f}")

print("\n-- anchor-week clustering diagnostic (60d, A) --")
from datetime import date
wk_rets = {}
for j, t in A.items():
    key = date.fromisoformat(days[t]).strftime("%G-W%V")
    wk_rets.setdefault(key, []).append(C[t, j] / C[t - 60, j] - 1)
wm = np.array([np.mean(v) for v in wk_rets.values()])
print(f"anchor_weeks={len(wm)} weekly_mean_of_60d mean={wm.mean():.4f} "
      f"t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f} (diagnostic only, overlapping windows)")

print("formal_pass=0  DONE")
