#!/usr/bin/env python3
"""4060 市值分层: 62基线(3071变体冻结引擎,0.5%成本)交易按入场市值小/中/大三档分别结果与t值.
机制: 冷门低成交额池天然偏小市值, 收益若集中于最小档则容量/滑点风险更高; 只描述分层不选层、不改规则.
市值=信号日收盘价x总股本(totalShare, fin_bs PIT pubDate<=信号日), 分位=信号日elig宇宙内百分位三档.
先复现0.5%全期终值中位2.7307 assert. formal_pass=0 诊断项不报过线. 试验=1冻结规则x3档描述.
周t=30种子交易净收益按入场ISO周均值t(描述性, 同4050口径). 终值贡献=sum(cap_ent*net)恒等分解.
"""
import sys, os, time, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0=time.time(); W=pathlib.Path.home()/"workspace"
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV'); ISST=bs['isST'].astype(float).copy(); T,N=C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
print(f"DATA_KEYS cache={list(d.files)} bs={list(bs.files)}")
# ---------- 冷门引擎信号层 (4005/3071 verbatim) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())}")
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} share={len(burst_sig)/len(sig):.4f}")

# ---------- 组合引擎 (4005 verbatim, Hd=10) ----------
def cand_lists(s_, e_, keep=None):
    out = {}
    for t in range(s_, e_):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        if keep is not None: mm = mm & keep
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, Hd=10):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, cap_ent[j]))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    return eq, trades

# ---------- 4060 市值分层 (描述性, 不选层) ----------
# 市值口径写死: 信号日t-1收盘价Cf[t-1] x totalShare(PIT: fin_bs中pubDate<=信号日的最新一期总股本),
# 分位=信号日elig宇宙内市值百分位; 三档: 小<=1/3, 中(1/3,2/3], 大>2/3. 市值缺失单列unknown.
# 终值贡献: 每种子 sum(cap_ent*net) 按档加总, 档间加总=已实现增益, 与终值-1差为期末未平仓浮盈残差(单列), 报30种子均值与占总增益份额.
import datetime, gzip, csv
from collections import defaultdict
fin_path = W/"18w-work/data/fin_bs.csv.gz"
print(f"FIN_SRC {fin_path} fields=code,pubDate,statDate,totalShare,liqaShare")
sym_idx = {s: i for i, s in enumerate(syms)}
recs = defaultdict(list)
with gzip.open(fin_path, "rt") as f:
    for row in csv.DictReader(f):
        code = row["code"].replace(".", "")  # fin_bs sh.600000 -> 面板 sh600000
        if code in sym_idx and row["totalShare"]:
            try: ts = float(row["totalShare"])
            except ValueError: continue
            if ts > 0: recs[code].append((row["pubDate"], ts))
TS = np.full((T, N), np.nan)
day_arr = np.array(days)
for code, lst in recs.items():
    lst.sort(); pubs = np.array([x[0] for x in lst]); vals = np.array([x[1] for x in lst])
    k = np.searchsorted(pubs, day_arr, side="right") - 1
    ok = k >= 0
    TS[ok, sym_idx[code]] = vals[k[ok]]
print(f"FIN codes_in_panel={len(recs)}/{N} totalShare_coverage_cells={np.isfinite(TS).mean():.4f}")
MKTCAP = Cf * TS  # 元
pct_mkt = np.full((T, N), np.nan); cuts = []
for t in range(s-1, e):
    ii = np.where(elig[t] & np.isfinite(MKTCAP[t]) & (MKTCAP[t] > 0))[0]
    if len(ii) < 300: continue
    o = np.argsort(np.argsort(MKTCAP[t, ii])); pct_mkt[t, ii] = (o+0.5)/len(ii)
    cuts.append(np.percentile(MKTCAP[t, ii]/1e8, [100/3, 200/3]))
cuts = np.array(cuts)
print(f"ELIG_MKTCAP_CUTS_YI median_tercile1={np.median(cuts[:,0]):.2f} median_tercile2={np.median(cuts[:,1]):.2f} days={len(cuts)}")
elig_cov = np.isfinite(MKTCAP[s:e][elig[s:e]]).mean()
print(f"ELIG_MKTCAP_COVERAGE {elig_cov:.4f}")

def tier_of(p):
    if not np.isfinite(p): return "unknown"
    return "small" if p <= 1/3 else ("mid" if p <= 2/3 else "large")

def weekly_t(trs):
    g = defaultdict(list)
    for ent, rn in trs:
        g[datetime.date.fromisoformat(days[ent]).isocalendar()[:2]].append(rn)
    wm = np.array([np.mean(v) for v in g.values()])
    t_ = float(wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm)))) if len(wm) > 1 else float("nan")
    return len(wm), float(wm.mean()), t_

cands = cand_lists(s, e)
seeds = list(range(30)); cost = 0.005
terms, dds, per_seed = [], [], []
all_tr = []  # (seed, ent, exit, i, net, cap_ent, tier, pct, mktcap_yi)
for sd in seeds:
    eq, tr = run(sd, cost, s, e, cands, P_coarse)
    terms.append(eq[-1]); dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    rows = []
    for ent, ex, i, r, rn, ce in tr:
        p = pct_mkt[ent-1, i]; mc = MKTCAP[ent-1, i]/1e8
        row = (sd, ent, ex, i, rn, ce, tier_of(p), p, mc)
        rows.append(row); all_tr.append(row)
    per_seed.append(rows)
terms = np.array(terms)
med = float(np.median(terms))
print(f"FULL cost=0.0050 med={med:.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} dd_med={np.median(dds):.4f} trades_med={np.median([len(x) for x in per_seed]):.0f} trades_pooled={len(all_tr)} mean_term={terms.mean():.4f}")
assert abs(med-2.7307) < 0.00005, "replica failed"
print("REPLICA_OK med=2.7307")
nw, wm, wt = weekly_t([(x[1], x[4]) for x in all_tr])
print(f"ALL weeks={nw} wk_mean={wm:.5f} wk_t={wt:.3f} net_mean={np.mean([x[4] for x in all_tr]):.5f}")

for lab, lo, hi in [("FULL", "2021-01-04", "2026-11-30"), ("2021-23", "2021-01-04", "2023-12-31"), ("2024-26", "2024-01-01", "2026-11-30")]:
    sub = [x for x in all_tr if lo <= days[x[1]] <= hi]
    print(f"SEG {lab} n={len(sub)}")
    for tier in ("small", "mid", "large", "unknown"):
        trs = [x for x in sub if x[6] == tier]
        if not trs:
            print(f"TIER {lab} {tier} n=0"); continue
        rn = np.array([x[4] for x in trs]); mc = np.array([x[8] for x in trs]); pc = np.array([x[7] for x in trs])
        nw, wm, wt = weekly_t([(x[1], x[4]) for x in trs])
        trade_t = float(rn.mean()/(rn.std(ddof=1)/np.sqrt(len(rn)))) if len(rn) > 1 else float("nan")
        contrib_seed = [sum(x[5]*x[4] for x in rows if x[6] == tier and lo <= days[x[1]] <= hi) for rows in per_seed]
        print(f"TIER {lab} {tier} n={len(trs)} share={len(trs)/len(sub):.4f} net_mean={rn.mean():.5f} net_med={np.median(rn):.5f} win={np.mean(rn>0):.4f} trade_t={trade_t:.3f} weeks={nw} wk_mean={wm:.5f} wk_t={wt:.3f} contrib_mean={np.mean(contrib_seed):.4f} contrib_med={np.median(contrib_seed):.4f} mktcap_yi_med={np.nanmedian(mc):.2f} mktcap_yi_p25={np.nanpercentile(mc,25):.2f} mktcap_yi_p75={np.nanpercentile(mc,75):.2f} pct_med={np.nanmedian(pc):.4f}")
# 贡献恒等式校验 (FULL)
tot_contrib = np.mean([sum(x[5]*x[4] for x in rows) for rows in per_seed])
# 期末未平仓(入场后未满10日)按市值计入终值但未实现/未扣成本, 故已实现贡献与终值-1差=未平仓浮盈残差
print(f"CONTRIB_CHECK realized_sum_mean={tot_contrib:.4f} mean_term_minus1={terms.mean()-1:.4f} open_residual={terms.mean()-1-tot_contrib:.4f}")
for tier in ("small", "mid", "large", "unknown"):
    c = np.mean([sum(x[5]*x[4] for x in rows if x[6] == tier) for rows in per_seed])
    print(f"CONTRIB_SHARE {tier} contrib_mean={c:.4f} share_of_gain={c/(terms.mean()-1):.4f}")
print("TRIALS configs=1 frozen rule x 3 mktcap tiers descriptive, no tier selection")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
