#!/usr/bin/env python3
"""5533 62候选池容量细测: 单票日成交额5%上限下可容纳资金规模 (续5405, 只62池).
口径逐字复用5405 (~/workspace/5405_task/run.py 的62段): 主板3446只
cache_full5_v2+bs_aligned_v2, PIT isST, 价>=3, 信号t-1冷门三过滤
(r20分位>0.6 & amt20分位<=0.2 & off60分位<=0.2, elig内分位), 入场t收盘,
持10日, 8槽, 爆发日候选>20不进槽, 30种子复现中位终值2.7307断言.
成交额=入场日 bs amt 实额(元), 缺失回退C*V*100并计数; 入场窗<=2026-11-30,
面板至2026-12-08, 不触2026-12-09后amount缺口.
本项更细: 单票容量(=5%*入场日成交额)与八槽总容量(=8*单票)分布
p10/p25/中位/p75/p90; 逐年中位容量; 八槽组合100/500/1000/5000万下
唯一事件可成交比例 + 30种子pooled槽位受限占比 + 入场日层面受限;
瓶颈(受限)事件构成: 逐年/成交额桶/入场日候选数/重复个股集中.
只审计 formal_pass=0. 复跑: python3 run.py > output.txt
"""
from pathlib import Path
import warnings
from collections import Counter
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

W = Path.home() / "workspace"; DATA = W / "18w-work/data"
d = np.load(DATA / "cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
ISST = bs['isST'].astype(float); BS_AMT = bs['amt'].astype(float); T, N = C.shape
print(f"DATA panel_v2 T={T} N={N} {days[0]}..{days[-1]} amt_field=bs.amt(yuan) fallback=C*V*100(proxy)")
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
nhist = np.cumsum(traded, 0); P = np.cumprod(1+Rc, axis=0)
s = days.index('2021-01-04'); e = days.index('2026-11-30')

def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
elig62 = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig62[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); Pp[t, ii] = (o+0.5)/len(ii)
    return Pp
mask = elig62 & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
cand_v = {}
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: continue
    ii = np.where(mask[t-1] & traded[t] & elig62[t] & ~luS[t])[0]
    if len(ii): cand_v[t] = ii
cand62 = [(t, int(j)) for t in sorted(cand_v) for j in cand_v[t]]
def run62(seed, cost=0.005):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); entries = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                cap[j] *= (1 + P[t, i]/P[ent[j], i]-1-cost); hold[j] = -1
        if t < e and t in cand_v:
            free = [j for j in range(K) if hold[j] < 0]; held = set(h for h in hold if h >= 0)
            cl = [i for i in cand_v[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; entries.append((t, int(i)))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq[-1], entries
terms, pooled = [], []
for sd in range(30):
    term, entries = run62(sd); terms.append(term); pooled += entries
print(f"REPLICA62 median_term={np.median(terms):.4f} target=2.7307 pooled={len(pooled)}")
assert abs(np.median(terms)-2.7307) < 0.00005, "62 replica failed, stop"
uniq62 = sorted(set(pooled))
print(f"FUNNEL62 candidate_instances={len(cand62)} trades_unique={len(uniq62)} trades_pooled={len(pooled)} "
      f"entry_days_unique={len(set(t for t,_ in uniq62))} range={days[min(t for t,_ in uniq62)]}..{days[max(t for t,_ in uniq62)]}")
assert len(cand62) == 6258 and len(uniq62) == 3126 and len(pooled) == 27432, "funnel != 5405, stop"

def amt_at(t, i):
    a = BS_AMT[t, i]
    if np.isfinite(a) and a > 0: return float(a), 0
    return float(Cf[t, i]*np.nan_to_num(V[t, i])*100.0), 1

amts = np.array([amt_at(t, i)[0] for t, i in uniq62])
nproxy = sum(amt_at(t, i)[1] for t, i in uniq62)
print(f"AMT_PROXY_FALLBACK unique={nproxy}")
cap1 = 0.05 * amts          # 单票容量(元)
cap8 = 8 * cap1             # 八槽总资金容量(元)/事件
QS = (10, 25, 50, 75, 90)
def dist(label, x_wan):
    print(f"{label} " + " ".join(f"p{q}={np.percentile(x_wan,q):.1f}" for q in QS)
          + f" min={x_wan.min():.1f} max={x_wan.max():.1f} mean={x_wan.mean():.1f}")
dist("AMT_WAN unique", amts/1e4)
dist("CAP1_WAN single_stock_5pct", cap1/1e4)
dist("CAP8_WAN total_8slot", cap8/1e4)
# 与5405对照断言(5405: amt med3223.0 p10 1438.0 p90 8855.6; cap8 p10 575.2 med1289.2 p90 3542.2)
for got, want in [(np.median(amts)/1e4, 3223.0), (np.percentile(amts,10)/1e4, 1438.0),
                  (np.percentile(amts,90)/1e4, 8855.6), (np.percentile(cap8,10)/1e4, 575.2),
                  (np.median(cap8)/1e4, 1289.2), (np.percentile(cap8,90)/1e4, 3542.2)]:
    assert abs(got - want) < 0.05 + 1e-9, (got, want)
print("CHECK5405 amt/cap8 p10/med/p90 reproduced exactly (same events, same amt field)")

# 逐年中位容量
years = [days[t][:4] for t, _ in uniq62]
for y in sorted(set(years)):
    m = np.array([yy == y for yy in years])
    print(f"YEAR {y} n={int(m.sum())} amt_med_wan={np.median(amts[m])/1e4:.1f} "
          f"cap1_med_wan={np.median(cap1[m])/1e4:.1f} cap8_med_wan={np.median(cap8[m])/1e4:.1f} "
          f"cap8_p10_wan={np.percentile(cap8[m],10)/1e4:.1f} cap8_p90_wan={np.percentile(cap8[m],90)/1e4:.1f}")
for seg, ys in [("2021-23", ("2021","2022","2023")), ("2024-26", ("2024","2025","2026"))]:
    m = np.array([yy in ys for yy in years])
    print(f"SEG {seg} n={int(m.sum())} cap8_med_wan={np.median(cap8[m])/1e4:.1f} cap8_p10_wan={np.percentile(cap8[m],10)/1e4:.1f}")

# 八槽组合四档: 唯一事件可成交 / pooled槽位受限 / 入场日层面
pool_amts = np.array([amt_at(t, i)[0] for t, i in pooled])
cand_amts = np.array([amt_at(t, i)[0] for t, i in cand62])
for tot in (100, 500, 1000, 5000):
    per = tot / 8  # 万/单票
    ok = per * 1e4 <= cap1
    ok_pool = per * 1e4 <= 0.05 * pool_amts
    ok_cand = per * 1e4 <= 0.05 * cand_amts
    # 入场日层面(唯一事件): 当日有>=1受限 / 当日全部受限
    byday = {}
    for (t, _), o in zip(uniq62, ok): byday.setdefault(t, []).append(bool(o))
    nd = len(byday); any_bad = sum(1 for v in byday.values() if not all(v))
    all_bad = sum(1 for v in byday.values() if not any(v))
    print(f"TRADABLE total_wan={tot} per_stock_wan={per:.1f} unique_share={ok.mean():.4f} ok={int(ok.sum())}/{len(ok)} "
          f"restricted_unique={1-ok.mean():.4f} pooled_slot_restricted={1-ok_pool.mean():.4f} "
          f"pooled_ok={int(ok_pool.sum())}/{len(ok_pool)} cand_share={ok_cand.mean():.4f} "
          f"entry_days={nd} days_any_restricted={any_bad}({any_bad/nd:.4f}) days_all_restricted={all_bad}({all_bad/nd:.4f})")
# 5405对照: 100万100% / 500万93.35%(2918) / 1000万65.39%(2044)
assert int((12.5e4 <= cap1).sum()) == 3126
assert int((62.5e4 <= cap1).sum()) == 2918
assert int((125e4 <= cap1).sum()) == 2044
print("CHECK5405 tradable 100/500/1000wan counts 3126/2918/2044 reproduced; 5000wan is new in 5533")

# 瓶颈事件构成: 1000万与5000万受限事件
cand_count = {t: len(v) for t, v in cand_v.items()}
for tot in (500, 1000, 5000):
    per = tot / 8
    bad_m = per * 1e4 > cap1
    nb = int(bad_m.sum())
    if nb == 0:
        print(f"BOTTLENECK total_wan={tot} restricted=0"); continue
    yc = Counter(y for y, b in zip(years, bad_m) if b)
    ya = Counter(years)
    print(f"BOTTLENECK total_wan={tot} restricted={nb}({nb/len(ok):.4f} of unique) "
          f"amt_med_wan={np.median(amts[bad_m])/1e4:.1f} amt_p90_wan={np.percentile(amts[bad_m],90)/1e4:.1f} "
          f"cap8_med_wan={np.median(cap8[bad_m])/1e4:.1f}")
    print(f"BOTTLENECK_YEAR total_wan={tot} " + " ".join(
        f"{y}:{yc[y]}/{ya[y]}={yc[y]/ya[y]:.4f}(share_of_restricted={yc[y]/nb:.4f})" for y in sorted(ya)))
    # 成交额桶(万)
    buckets = [(0,1000),(1000,2000),(2000,3223),(3223,5000),(5000,10000),(10000,1e18)]
    print(f"BOTTLENECK_AMTBUCKET total_wan={tot} " + " ".join(
        f"[{lo},{hi if hi<1e17 else 'inf'}):{int(((amts[bad_m]/1e4>=lo)&(amts[bad_m]/1e4<hi)).sum())}"
        for lo, hi in buckets))
    # 入场日候选数(拥挤度): 受限 vs 全部 中位
    cc_all = np.array([cand_count[t] for t, _ in uniq62], float)
    print(f"BOTTLENECK_CROWD total_wan={tot} candcount_med_restricted={np.median(cc_all[bad_m]):.1f} "
          f"candcount_med_all={np.median(cc_all):.1f} candcount_med_ok={np.median(cc_all[~bad_m]):.1f} "
          f"share_restricted_candcount>=10={np.mean(cc_all[bad_m]>=10):.4f} share_all_candcount>=10={np.mean(cc_all>=10):.4f}")
    # 重复个股集中
    sc = Counter(syms[i] for (t, i), b in zip(uniq62, bad_m) if b)
    top = sc.most_common(5)
    print(f"BOTTLENECK_STOCKS total_wan={tot} distinct_stocks={len(sc)} top5={top} "
          f"top5_share={sum(v for _,v in top)/nb:.4f} singletons={sum(1 for v in sc.values() if v==1)}")
    # 价格桶(入场日收盘)
    pr = np.array([Cf[t, i] for t, i in uniq62])
    print(f"BOTTLENECK_PRICE total_wan={tot} price_med_restricted={np.median(pr[bad_m]):.2f} "
          f"price_med_all={np.median(pr):.2f} share_restricted_price<5={np.mean(pr[bad_m]<5):.4f} "
          f"share_all_price<5={np.mean(pr<5):.4f}")
print("NOTE capacity=entry-day full-day amount only (upper bound; 62 enters at close); "
      "exit-day capacity/impact unverified; 5% is task-given cap, not measured slippage; "
      "entry window <=2026-11-30 avoids post-2026-12-09 amount gap")
print("formal_pass=0")
