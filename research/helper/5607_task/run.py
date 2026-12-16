#!/usr/bin/env python3
"""5607 62按市值三分位分段表现(只报告不改冻结)。
引擎逐字复用5601_task/run.py前段(SHA门/62引擎/30种子,assert复现2.7307),不改冻结;仅追加市值分段段。
市值=入场日收盘价Cf x fin_bs totalShare(pubDate<=入场日的最新披露,PIT);三分位按入场当日elig_base横截面。
formal_pass=0,不立过滤不选优。"""
import datetime as dt, hashlib, math, pathlib, time
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
COSTS = (0.0025, 0.005, 0.01)
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(WORK/'bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED v2', flush=True)
d = np.load(DATA/'cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
bs = np.load(WORK/'bs_aligned_v2.npz', allow_pickle=False)
isST = bs['isST'].astype(bool); ISST = bs['isST'].astype(float)
assert list(bs['days']) == days and list(bs['syms']) == syms
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
s = days.index('2021-01-04'); e = days.index('2026-11-30')
print(f'v2 T={T} N={N} window {days[s]}..{days[e]}', flush=True)

# ================= 62 (verbatim 5540) =================
main = np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig_base = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig_np = main & traded & (nhist >= 120) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, elig):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
def make_mask(elig):
    return elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
mask_base, mask_np = make_mask(elig_base), make_mask(elig_np)
P_coarse = np.cumprod(1+Rc, axis=0)
def cand_lists62(mask, elig, sealed_excl=True):
    out = {}
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t]
        if sealed_excl: mm = mm & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out
def pool_count(c): return sum(len(v) for v in c.values())
def exit62(t, i):
    for u in range(t+10, e+1):
        if traded[u, i] and not dnS[u, i]: return u
    return e
def run62(seed, cands, cost, force_lt3_10d=False):
    """verbatim 5540 run62; force_lt3_10d=True is diagnostic C only (non-executable)."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e
                                           or (force_lt3_10d and Cf[ent[j], i] < 3)):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; fac = 1 + r - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac), int(t))); hold[j] = -1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, trades

cands_base = cand_lists62(mask_base, elig_base)
cands_np = cand_lists62(mask_np, elig_np)
# diagnostic D: noprice universe/mask/burst unchanged, drop lt3 at entry only
print(f'62 pool baseline={pool_count(cands_base)} noprice={pool_count(cands_np)}', flush=True)

# ================= 5607 市值三分位分段 (appended; engine above verbatim) =================
# 市值口径: fin_bs.csv.gz 有 totalShare/liqaShare(股)+pubDate -> 总市值=Cf[入场日]*totalShare(最新 pubDate<=入场日,PIT)。
# bs_aligned_v2.npz 只有 isST/amt/close_bs, cache_full5_v2 只有 OHLCV, 无市值字段; 故用股本x价, 非成交额代理。
# 三分位: 入场当日 elig_base 横截面(主板/PIT非ST/价>=3等冻结资格)的总市值 1/3,2/3 分位; 段=小/中/大。
# 只报告不改冻结, 不立过滤不选优。formal_pass=0。
import csv, gzip, bisect
from collections import defaultdict

fin = defaultdict(list)  # sym -> sorted [(pubDate,totalShare)]
with gzip.open(DATA/'fin_bs.csv.gz','rt') as f:
    for row in csv.DictReader(f):
        code = row['code'].replace('.','')  # sh.600000 -> sh600000
        try: ts = float(row['totalShare'])
        except Exception: continue
        if ts > 0 and row['pubDate']:
            fin[code].append((row['pubDate'], ts))
for k in fin: fin[k].sort()
print(f'FIN codes_with_totalShare={len(fin)} syms={N} syms_without_fin={sum(1 for x in syms if x not in fin)}', flush=True)

# 每股 totalShare PIT 矩阵: 对每股按 pubDate 前向填充到 days
TS = np.full((T,N), np.nan)
for i,x in enumerate(syms):
    rec = fin.get(x)
    if not rec: continue
    pubs = [r[0] for r in rec]; vals = [r[1] for r in rec]
    idx = np.searchsorted(np.array(pubs), np.array(days), side='right') - 1
    ok = idx >= 0
    TS[ok,i] = np.array(vals)[idx[ok]]
MCAP = Cf * TS  # 元; 入场/elig 日 traded, Cf=当日收盘
print(f'MCAP elig_coverage={np.isfinite(MCAP[s:e][elig_base[s:e]]).mean():.4f} '
      f'elig_mcap_med_yi={np.nanmedian(MCAP[s:e][elig_base[s:e]])/1e8:.1f}', flush=True)

# 入场当日 elig 横截面三分位阈值(仅算有候选/成交的入场日)
thr = {}
for t in cands_base:
    v = MCAP[t][elig_base[t]]; v = v[np.isfinite(v)]
    thr[t] = (float(np.percentile(v,100/3)), float(np.percentile(v,200/3)), len(v))
def seg_of(t,i):
    m = MCAP[t,i]
    if not np.isfinite(m): return -1
    lo,hi,_ = thr[t]
    return 0 if m <= lo else (1 if m <= hi else 2)
SEG = ('small','mid','large')

def stats(facs):
    facs = np.asarray(facs, float); r = facs - 1
    if len(r) == 0: return dict(n=0)
    t = r.mean()/(r.std(ddof=1)/math.sqrt(len(r))) if len(r)>2 and r.std(ddof=1)>0 else float('nan')
    return dict(n=len(r), mean=float(r.mean()), med=float(np.median(r)),
                win=float((r>0).mean()), t=float(t),
                p10=float(np.percentile(r,10)), p90=float(np.percentile(r,90)))

# --- 候选池层(6258笔, 与种子抽样无关): 10日净收益@0.5%, 离场 exit62 顺延口径 ---
pool_by = defaultdict(list); pool_mcap = defaultdict(list)
for t, ii in cands_base.items():
    for i in ii:
        g = seg_of(t,int(i)); u = exit62(t,int(i))
        fac = P_coarse[u,i]/P_coarse[t,i] - 0.005
        pool_by[g].append(fac); pool_mcap[g].append(MCAP[t,i]/1e8)
print('POOL candidates by mcap tercile (elig cross-section, entry day):', flush=True)
for g in (-1,0,1,2):
    st = stats(pool_by[g])
    if st['n']==0: print(f'POOL seg={g} n=0', flush=True); continue
    print(f"POOL seg={SEG[g] if g>=0 else 'unknown'} n={st['n']} share={st['n']/pool_count(cands_base):.3f} "
          f"mcap_med_yi={np.median(pool_mcap[g]):.1f} mean_net@0.5%={st['mean']:+.4f} med={st['med']:+.4f} "
          f"win={st['win']:.3f} t_naive={st['t']:+.2f} p10={st['p10']:+.4f} p90={st['p90']:+.4f}", flush=True)

# --- 成交层: 30种子 run62 @0.5%, assert 复现 2.7307 ---
terms=[]; trades_by_seed=[]
for sd in range(30):
    eq, trades = run62(sd, cands_base, 0.005)
    terms.append(eq[-1]); trades_by_seed.append(trades)
terms=np.array(terms)
print(f'TERMINAL@0.5% med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} '
      f'trades_med={np.median([len(t) for t in trades_by_seed]):.0f}', flush=True)
assert abs(float(np.median(terms)) - 2.7307) < 5e-5, np.median(terms)
print('ASSERT reproduce_5601_baseline_med@0.5%=2.7307 OK', flush=True)

# 周 t(中位种子, 与5601同口径核对)
ms = int(np.argsort(terms)[15]); wk={}
for en,i,fac,ex in trades_by_seed[ms]:
    y,w,_ = dt.date.fromisoformat(days[en]).isocalendar()
    wk[(y,w)] = wk.get((y,w),0.0)+math.log(fac)
x=np.array(list(wk.values())); wt=x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))
print(f'WEEKLY median_seed={ms} weeks={len(x)} weekly_t={wt:.2f}', flush=True)

print('TRADES 30seeds pooled by mcap tercile (seeds overlap, t naive not independent):', flush=True)
for g in (-1,0,1,2):
    facs=[]; mcaps=[]; per_seed_n=[]; per_seed_contrib=[]; per_seed_mean=[]
    for trades in trades_by_seed:
        gf=[fac for en,i,fac,ex in trades if seg_of(en,i)==g]
        facs += gf; per_seed_n.append(len(gf))
        # 槽权终值贡献: exp(sum log(fac)/8) 逐种子; 三段逐种子连乘=槽权对数近似终值(非eq终值)
        per_seed_contrib.append(math.exp(sum(math.log(f) for f in gf)/8) if gf else 1.0)
        if gf: per_seed_mean.append(float(np.mean(np.array(gf)-1)))
    mcaps=[MCAP[en,i]/1e8 for trades in trades_by_seed for en,i,fac,ex in trades if seg_of(en,i)==g]
    st=stats(facs)
    if st['n']==0: print(f'TRADE seg={g} n=0', flush=True); continue
    print(f"TRADE seg={SEG[g] if g>=0 else 'unknown'} n_pooled={st['n']} n_per_seed_med={np.median(per_seed_n):.0f} "
          f"share={st['n']/sum(len(t) for t in trades_by_seed):.3f} mcap_med_yi={np.median(mcaps):.1f} "
          f"mean_net@0.5%={st['mean']:+.4f} med={st['med']:+.4f} win={st['win']:.3f} t_naive={st['t']:+.2f} "
          f"p10={st['p10']:+.4f} p90={st['p90']:+.4f} "
          f"slotlog_contrib_med={np.median(per_seed_contrib):.4f} contrib_p10={np.percentile(per_seed_contrib,10):.4f} "
          f"contrib_p90={np.percentile(per_seed_contrib,90):.4f} per_seed_mean_med={np.median(per_seed_mean):+.4f}", flush=True)

# 三段槽权贡献逐种子连乘 vs eq终值(说明不可直接连乘中位/与eq差)
prod=[]
for trades in trades_by_seed:
    prod.append(math.exp(sum(math.log(fac) for en,i,fac,ex in trades)/8))
print(f'SLOTLOG allseg_product_per_seed_med={np.median(prod):.4f} vs eq_terminal_med={np.median(terms):.4f} '
      f'(slot-log approx ignores idle cash/slot compounding; segment medians need not multiply to either)', flush=True)
# 阈值量级(入场日 elig 三分位阈值的中位, 亿元)
lo_med=np.median([v[0] for v in thr.values()])/1e8; hi_med=np.median([v[1] for v in thr.values()])/1e8
elig_n_med=np.median([v[2] for v in thr.values()])
print(f'THRESH elig_cross_section_n_med={elig_n_med:.0f} tercile_lo_med_yi={lo_med:.1f} tercile_hi_med_yi={hi_med:.1f} entry_days={len(thr)}', flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5607')
