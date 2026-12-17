#!/usr/bin/env python3
"""5786 62震荡top5极端笔可成交性复核: 5781震荡档156笔top5逐笔审计,只审计不立过滤。
引擎/联合池/状态档逐字复用5781(5765/5778口径,6258->322->震荡156,top5占105.64%去top5 mean_net10=-0.1306% assert复现)。
逐笔核top5: 入场开盘/前收与封板(luS收盘封死口径+开盘近涨停近似)、入场日及信号日前20日成交额近似(100*Cf*V,未核实)、
整手/容量(A=100万8槽单槽12.5万名义,r=2%入场日成交额截断)、单笔滑点容忍(收益归零额外成本)、删top5后联合8槽终值
(候选池剔除该5个事件后同引擎30种子,空槽可被同日其他候选补位,非池事件简单删除)。
formal_pass=0,只审计不立过滤不扫阈值不报过线。"""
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

# ================= 5760 小市值剔除检验 (appended; 62 engine above verbatim from 5607) =================
# 机制: 62冷门池87.1%落在elig市值最小三分位(5607); 若终值靠最小微盘, 流动性/冲击成本下不可捕获=微盘幻觉。
# 检验: 冻结候选池(爆发日门/信号不变)事后剔除市值后20%再跑同一8槽/持10日/30种子引擎, 看终值剩多少。
# 口径A(主, 与5607同口径): 入场日 elig_base 横截面(全主板合格宇宙, 非候选池内)总市值20分位, 候选市值<=阈值剔除。
# 口径B(时点敏感性): 信号日(t-1) elig_base 横截面20分位, 入场前可知, PIT干净。
# 口径C(候选池内分位, 描述性): 全样本6258候选入场市值20分位为固定线剔除后20%; 阈值含未来信息, 只作对照不可交易。
# 市值=收盘价Cf x fin_bs totalShare(pubDate<=当日最新披露,PIT前向填充), 同5607; 非成交额代理。
# 只诊断不改冻结不立过滤不选优; formal_pass=0。
import csv, gzip
from collections import defaultdict

fin = defaultdict(list)
with gzip.open(DATA/'fin_bs.csv.gz','rt') as f:
    for row in csv.DictReader(f):
        code = row['code'].replace('.','')
        try: ts = float(row['totalShare'])
        except Exception: continue
        if ts > 0 and row['pubDate']:
            fin[code].append((row['pubDate'], ts))
for k in fin: fin[k].sort()
print(f'FIN codes_with_totalShare={len(fin)} syms={N} syms_without_fin={sum(1 for x in syms if x not in fin)}', flush=True)
TS = np.full((T,N), np.nan)
for i,x in enumerate(syms):
    rec = fin.get(x)
    if not rec: continue
    pubs = [r[0] for r in rec]; vals = [r[1] for r in rec]
    idx = np.searchsorted(np.array(pubs), np.array(days), side='right') - 1
    ok = idx >= 0
    TS[ok,i] = np.array(vals)[idx[ok]]
MCAP = Cf * TS
print(f'MCAP elig_coverage={np.isfinite(MCAP[s:e][elig_base[s:e]]).mean():.4f} '
      f'elig_mcap_med_yi={np.nanmedian(MCAP[s:e][elig_base[s:e]])/1e8:.1f}', flush=True)
assert pool_count(cands_base) == 6258

# 复现5607小盘占比(入场日elig三分位)作锚
small_n = 0
thr_entry_q20 = {}; thr_signal_q20 = {}
for t in cands_base:
    v = MCAP[t][elig_base[t]]; v = v[np.isfinite(v)]
    thr_entry_q20[t] = float(np.percentile(v, 20))
    lo33 = float(np.percentile(v, 100/3))
    small_n += int(sum(1 for i in cands_base[t] if np.isfinite(MCAP[t,i]) and MCAP[t,i] <= lo33))
    v1 = MCAP[t-1][elig_base[t-1]]; v1 = v1[np.isfinite(v1)]
    thr_signal_q20[t] = float(np.percentile(v1, 20))
print(f'ANCHOR5607 small_tercile_n={small_n} share={small_n/6258:.4f}', flush=True)
assert small_n == 5448
pool_mcaps = np.array([MCAP[t,i] for t,ii in cands_base.items() for i in ii], float)
assert np.isfinite(pool_mcaps).all()
thr_pool_q20 = float(np.percentile(pool_mcaps, 20))
print(f'THRESH entry_elig_q20_med_yi={np.median(list(thr_entry_q20.values()))/1e8:.1f} '
      f'signal_elig_q20_med_yi={np.median(list(thr_signal_q20.values()))/1e8:.1f} '
      f'pool_pooled_q20_yi={thr_pool_q20/1e8:.1f} pool_mcap_med_yi={np.median(pool_mcaps)/1e8:.1f}', flush=True)

def filt(pred):
    out = {}
    for t, ii in cands_base.items():
        keep = np.array([i for i in ii if pred(t, int(i))], dtype=int)
        if len(keep): out[t] = keep
    return out

ARMS = {
 'BASE': cands_base,
 'A_elig_entry_q20': filt(lambda t,i: np.isfinite(MCAP[t,i]) and MCAP[t,i] > thr_entry_q20[t]),
 'B_elig_signal_q20': filt(lambda t,i: np.isfinite(MCAP[t-1,i]) and MCAP[t-1,i] > thr_signal_q20[t]),
 'C_pool_pooled_q20': filt(lambda t,i: MCAP[t,i] > thr_pool_q20),
}


# ================= 5765 joint constraints =================
# predicates (5760 A / 5761 A20 verbatim calibers)
def keep_mcap(t,i): return bool(np.isfinite(MCAP[t,i]) and MCAP[t,i] > thr_entry_q20[t])
def keep_amt(t,i,thr=5e7): return bool(100.0*amt20[t-1,i] >= thr)
cands_mcap = ARMS['A_elig_entry_q20']
cands_amt  = filt(lambda t,i: keep_amt(t,i))
cands_joint = filt(lambda t,i: keep_mcap(t,i) and keep_amt(t,i))
cands_joint_1e8 = filt(lambda t,i: keep_mcap(t,i) and keep_amt(t,i,1e8))
# funnel + overlap (each candidate counted once)
n_base=pool_count(cands_base); n_m=pool_count(cands_mcap); n_a=pool_count(cands_amt); n_j=pool_count(cands_joint)
both_fail=only_m_fail=only_a_fail=both_pass=0
for t,ii in cands_base.items():
    for i in ii:
        km,ka=keep_mcap(t,int(i)),keep_amt(t,int(i))
        both_pass+= km and ka; only_m_fail+= (not km) and ka; only_a_fail+= km and (not ka); both_fail+= (not km) and (not ka)
print(f'FUNNEL stage0_base n={n_base} entry_days={len(cands_base)}',flush=True)
print(f'FUNNEL stage1_+mcap5760A n={n_m} keep_vs_base={n_m/n_base:.4f} removed={n_base-n_m} entry_days={len(cands_mcap)}',flush=True)
print(f'FUNNEL stage2_+amt5761A20_5000w n={n_j} keep_vs_stage1={n_j/n_m:.4f} keep_vs_base={n_j/n_base:.4f} removed_at_stage2={n_m-n_j} entry_days={len(cands_joint)}',flush=True)
print(f'FUNNEL alt_order_amt_first n={n_a} keep_vs_base={n_a/n_base:.4f} then_mcap_n={n_j} removed_at_mcap={n_a-n_j}',flush=True)
print(f'OVERLAP both_pass={both_pass} only_mcap_fail={only_m_fail} only_amt_fail={only_a_fail} both_fail={both_fail} sum={both_pass+only_m_fail+only_a_fail+both_fail}',flush=True)
print(f'FUNNEL amt_1e8_joint n={pool_count(cands_joint_1e8)} (5761 A20>=1e8 alone=0, joint also empty check)',flush=True)
assert both_pass==n_j and both_pass+only_m_fail+only_a_fail+both_fail==n_base

def run_joint(seed,cands,cost,A_wan=None,r=None,slip_open=None):
    """5751 run_cap + 5750 open-slip multiplier em. slip_open=None: close buy, em=1,
    cost is total round-trip (incl. slip add-on in close arm). slip_open=x: buy open*(1+x),
    fac_inv=gross*Cf[ent]/(O[ent]*(1+x))-cost. Capacity truncation on invested yuan only."""
    rng=np.random.default_rng(seed); K,Hd=8,10
    A=(A_wan*1e4) if A_wan else 0.0
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    frac=np.ones(K); em=np.ones(K); eq=np.zeros(e-s+1); trades=[]
    for t in range(s,e+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                fac_inv=P_coarse[t,i]/P_coarse[ent[j],i]*em[j]-cost
                f=frac[j]; fac_eff=(1-f)+f*fac_inv
                cap[j]*=fac_eff
                trades.append((int(ent[j]),int(i),float(fac_eff),int(t),float(f)))
                hold[j]=-1; frac[j]=1.0; em[j]=1.0
        if t<e and t in cands:
            free=[j for j in range(K) if hold[j]<0]
            held=set(h for h in hold if h>=0)
            cl=[i for i in cands[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
                    em[j]=Cf[t,i]/(O[t,i]*(1+slip_open)) if slip_open is not None else 1.0
                    if r is None: frac[j]=1.0
                    else:
                        slot=A*cap[j]
                        frac[j]=min(1.0,r*100.0*AMT[t,i]/slot) if slot>0 else 0.0
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0:
                v[j]=cap[j]*((1-frac[j])+frac[j]*P_coarse[t,hold[j]]/P_coarse[ent[j],hold[j]]*em[j])
        eq[t-s]=v.sum()
    return eq,trades

# ================= 5786 flat60 top5 executability audit =================
from collections import Counter
assert n_base == 6258 and n_j == 322 and len(cands_joint) == 197

# --- 5757/5778 proxy index / regime, verbatim caliber ---
mkt_ret = np.zeros(T); mkt_n = np.zeros(T, int)
for t in range(1, T):
    mm = main & traded[t] & traded[t-1] & ~bad[t]
    mkt_n[t] = int(mm.sum()); mkt_ret[t] = float(np.mean(R[t, mm])) if mm.any() else 0.0
mkt_lvl = np.cumprod(1 + mkt_ret)
ret60 = np.full(T, np.nan); ret60[60:] = mkt_lvl[60:]/mkt_lvl[:-60]-1
def regime(t):
    r = ret60[t]
    return 'up60' if r > 0.05 else ('down60' if r < -0.05 else 'flat60')
print(f'PROXY mainboard_EW_index n_stocks_med={np.median(mkt_n[s:e+1]):.0f} '
      f'lvl_start={mkt_lvl[s]:.4f} lvl_end={mkt_lvl[e]:.4f} HS300_local=NOT_FOUND proxy_only_unverified', flush=True)
print('REGIME_DEF signal_day_ret60=lvl[t-1]/lvl[t-61]-1 up60:>+0.05 down60:<-0.05 flat60:[-0.05,+0.05] descriptive_bins_not_scanned', flush=True)
base_cnt = Counter(regime(t-1) for t, ii in cands_base.items() for _ in ii)
print(f'ANCHOR5757 base_pool_regime_n up60={base_cnt["up60"]} flat60={base_cnt["flat60"]} down60={base_cnt["down60"]}', flush=True)
assert (base_cnt['up60'], base_cnt['flat60'], base_cnt['down60']) == (1920, 2965, 1373)

def maxdd(eq): return float(np.min(eq/np.maximum.accumulate(eq)-1))
def last_idx(year): return max(t for t in range(s, e+1) if yrs[t] <= year)-s
# joint anchors (5765/5772/5778): 30 seeds, A=100wan r=2%
for label, cost, anchor in (('JOINT_close_cost0.0025', 0.0025, 1.1396),
                            ('JOINT_close_cost0.005_noslip', 0.005, 1.0970),
                            ('JOINT_close_cost0.010_withslip_MAIN', 0.01, 1.0177)):
    eqs, terms, dds, ntr = [], [], [], []
    for sd in range(30):
        eq, tr = run_joint(sd, cands_joint, cost, 100.0, 0.02)
        eqs.append(eq); terms.append(eq[-1]); dds.append(maxdd(eq)); ntr.append(len(tr))
    terms = np.array(terms); ms = int(np.argsort(terms)[15]); wk = {}
    eq_ms, tr_ms = run_joint(ms, cands_joint, cost, 100.0, 0.02)
    for en, i, fac, ex, f in tr_ms:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + (math.log(fac) if fac > 0 else 0.0)
    x = np.array(list(wk.values()))
    wt = float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else float('nan')
    i23 = last_idx(2023)
    print(f'STAT {label} pool_n=322 entry_days=197 cost={cost:.4f} term_med={np.median(terms):.4f} '
          f'p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} trades_med={np.median(ntr):.0f} '
          f'dd_med={np.median(dds):.4f} seg21-23={np.median([eq[i23] for eq in eqs]):.4f} '
          f'seg24-26={np.median([eq[-1]/eq[i23] for eq in eqs]):.4f} weeks={len(x)} weekly_t={wt:.2f} median_seed={ms}', flush=True)
    assert abs(float(np.median(terms)) - anchor) < 5e-5, (label, np.median(terms), anchor)
print('ASSERT joint anchors reproduce 5765/5778: cost0.25=1.1396 cost0.5=1.0970 cost1.0=1.0177 OK', flush=True)

# --- pool events (322) and flat60 subset (156) ---
ev = []
for t in sorted(cands_joint):
    for i in cands_joint[t]:
        u = exit62(t, int(i))
        ev.append((t, int(i), float(P_coarse[u, i]/P_coarse[t, i]-1), regime(t-1), u))
assert len(ev) == 322
cnt322 = Counter(x[3] for x in ev)
print(f'JOINT_REGIME_N up60={cnt322["up60"]} flat60={cnt322["flat60"]} down60={cnt322["down60"]}', flush=True)
assert (cnt322['up60'], cnt322['flat60'], cnt322['down60']) == (140, 156, 26)
flat = [x for x in ev if x[3] == 'flat60']           # entry-day order preserved
flat_days = sorted(set(x[0] for x in flat))
k_by_day = {t: sum(1 for x in flat if x[0] == t) for t in flat_days}
g_flat = np.array([x[2] for x in flat], float)        # gross ret, entry close -> exit
order = np.argsort(-g_flat)
top5_idx = order[:5]; keep151 = np.ones(len(flat), bool); keep151[top5_idx] = False
def summ(tag, g):
    n10 = g - 0.01
    print(f'{tag} n={len(g)} mean_net05={g.mean()-0.005:.6f} mean_net10={n10.mean():.6f} '
          f'median_net10={np.median(n10):.6f} win10={np.mean(n10>0):.4f} sd={g.std(ddof=1):.6f} '
          f'p10_net10={np.percentile(n10,10):.6f} p90_net10={np.percentile(n10,90):.6f} sum_net10={n10.sum():.6f}', flush=True)
print(f'FLAT entry_days={len(flat_days)} events_per_day={len(flat)/len(flat_days):.2f} '
      f'k_per_day_min={min(k_by_day.values())} k_per_day_max={max(k_by_day.values())} '
      f'first_entry={days[flat_days[0]]} last_entry={days[flat_days[-1]]} '
      f'years={dict(sorted(Counter(yrs[x[0]] for x in flat).items()))}', flush=True)
summ('FLAT156 actual', g_flat)
summ('FLAT151 actual_ex_top5', g_flat[keep151])
assert len(flat) == 156 and len(flat_days) == 87
assert abs((g_flat.mean()-0.01) - 0.022399) < 5e-6 and abs((g_flat[keep151].mean()-0.01) - (-0.001306)) < 5e-6
print('ASSERT flat156 mean_net10=+0.022399 ex_top5_151 mean_net10=-0.001306 reproduce 5778 OK', flush=True)
for r, j in enumerate(top5_idx, 1):
    print(f'TOP5 rank={r} entry={days[flat[j][0]]} exit={days[flat[j][4]]} net10={g_flat[j]-0.01:.6f}', flush=True)
print(f'TOP5 sum_net10={(g_flat[top5_idx]-0.01).sum():.6f} share_of_flat156_sum_net10='
      f'{(g_flat[top5_idx]-0.01).sum()/(g_flat-0.01).sum():.4f}', flush=True)
# day-level (87 days equal weight) actual, and ex-top5 day-level
def daymean(g, mask=None):
    vals = []
    for t in flat_days:
        idx = [j for j, x in enumerate(flat) if x[0] == t and (mask is None or mask[j])]
        if idx: vals.append(np.mean(g[idx] - 0.01))
    return float(np.mean(vals)), len(vals)
dm, nd = daymean(g_flat); dm151, nd151 = daymean(g_flat, keep151)
print(f'FLAT_DAYMEAN actual days={nd} mean_net10={dm:.6f} ex_top5_days={nd151} mean_net10_ex_top5={dm151:.6f}', flush=True)
assert abs(dm - 0.021663) < 5e-6
for y in (2025, 2026):
    gy = np.array([x[2] for x in flat if yrs[x[0]] == y], float)
    summ(f'FLAT_YEAR actual year={y}', gy)

# ================= 5786 audit =================
print('REF5781 flat156_pctile_broad=99.70 joint_elig=100.00 top5_share=1.0564 ex_top5_mean_net10=-0.001306 '
      'source=5781_report_output_not_recomputed_here', flush=True)

# independent weeks / weekly equal-weight t (pool-event caliber, net@1.0%)
def week_stats(tag, idxs):
    wk = {}
    for j in idxs:
        y, w, _ = dt.date.fromisoformat(days[flat[j][0]]).isocalendar()
        wk.setdefault((y, w), []).append(g_flat[j] - 0.01)
    x = np.array([np.mean(v) for v in wk.values()], float)
    tstat = float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else float('nan')
    print(f'WEEK {tag} n={len(idxs)} weeks={len(x)} weekmean_net10={x.mean():.6f} weekly_t={tstat:.3f}', flush=True)
    return len(x)
week_stats('flat156', list(range(len(flat))))
week_stats('flat151_ex_top5', [j for j in range(len(flat)) if keep151[j]])
week_stats('top5_only', list(top5_idx))

# cost sensitivity of pool-event means (additive cost caliber, as engine)
for cost in (0.0025, 0.005, 0.01):
    print(f'COSTPOOL cost={cost:.4f} flat156_mean_net={g_flat.mean()-cost:.6f} '
          f'flat151_ex_top5_mean_net={g_flat[keep151].mean()-cost:.6f} '
          f'top5_mean_net={g_flat[top5_idx].mean()-cost:.6f}', flush=True)
# segments / yearly ex-top5
for nm, cond in (('2021-23', lambda y: y <= 2023), ('2024-26', lambda y: y >= 2024)):
    idx = [j for j in range(len(flat)) if cond(yrs[flat[j][0]])]
    idx151 = [j for j in idx if keep151[j]]
    print(f'SEG seg={nm} flat_n={len(idx)} mean_net10={(g_flat[idx].mean()-0.01) if idx else float("nan"):.6f} '
          f'ex_top5_n={len(idx151)} mean_net10_ex={(g_flat[idx151].mean()-0.01) if idx151 else float("nan"):.6f}', flush=True)
for y in range(2021, 2027):
    idx = [j for j in range(len(flat)) if yrs[flat[j][0]] == y]
    idx151 = [j for j in idx if keep151[j]]
    ntop = sum(1 for j in top5_idx if yrs[flat[j][0]] == y)
    print(f'YEAR_AUDIT year={y} flat_n={len(idx)} top5_n={ntop} '
          f'mean_net10={(g_flat[idx].mean()-0.01) if idx else float("nan"):.6f} '
          f'ex_top5_n={len(idx151)} mean_net10_ex={(g_flat[idx151].mean()-0.01) if idx151 else float("nan"):.6f} '
          f'median_net10_ex={(np.median(g_flat[idx151])-0.01) if idx151 else float("nan"):.6f}', flush=True)

# ---- per-trade top5 audit ----
# amount approx: 100*Cf*V yuan (V in lots; 5761 caliber, unverified vs exchange amount)
SLOT_YUAN = 100.0e4/8          # A=100wan, 8 slots, nominal initial slot
top5_events = [(int(flat[j][0]), int(flat[j][1])) for j in top5_idx]
print(f'AUDIT_DEF slot_yuan_nominal={SLOT_YUAN:.0f} capacity_r=0.02 amount_approx=100*Cf*V_unverified '
      f'entry_buy=entry_close exit=hold10_defer_if_dnS_or_suspended', flush=True)
for r, j in enumerate(top5_idx, 1):
    t, i, gross, rg, u = flat[j]; t = int(t); i = int(i); u = int(u)
    prev_c = Cf[t-1, i]; o, h, l, c = O[t, i], H[t, i], L[t, i], Cf[t, i]
    open_ret = o/prev_c - 1; close_ret = c/prev_c - 1
    open_sealed_approx = bool(open_ret >= 0.095)          # open at/near +10% limit (approx, tick unverified)
    one_word = bool(np.isfinite(o) and abs(h-l) < 1e-9 and abs(o-c) < 1e-9)
    amt_entry = 100.0*AMT[t, i]
    amt20_sig = 100.0*amt20[t-1, i]                       # signal-day trailing20 mean (joint gate caliber)
    prior20 = 100.0*AMT[t-20:t, i]                        # 20 days before entry (incl signal day)
    prior20_traded = prior20[traded[t-20:t, i]]
    amt_exit = 100.0*AMT[u, i]
    lot_cost = 100.0*c
    lots_slot = int(SLOT_YUAN//lot_cost); invested = lots_slot*lot_cost
    cap_yuan = 0.02*amt_entry
    net10 = gross - 0.01
    # extra additive cost (pp of entry notional) that zeroes net10 == net10 itself;
    # entry-price slippage x with (1+gross)/(1+x)-1-0.01=0; exit-price haircut y with (1+gross)*(1-y)-1-0.01=0
    slip_entry_x = (1+gross)/1.01 - 1
    slip_exit_y = 1 - 1.01/(1+gross)
    hold_lu = int(luS[t+1:u+1, i].sum()); hold_dn = int(dnS[t+1:u+1, i].sum())
    defer = u - (t+10)
    same_day_cands = len(cands_joint[t]); same_day_flat = k_by_day.get(t, 0)
    print(f'TOP5AUDIT rank={r} code={syms[i]} signal={days[t-1]} entry={days[t]} exit={days[u]} defer_days={defer} '
          f'gross={gross:.6f} net10={net10:.6f} net05={gross-0.005:.6f} net025={gross-0.0025:.6f}', flush=True)
    print(f'TOP5AUDIT_PRICE rank={r} code={syms[i]} prev_close={prev_c:.4f} open={o:.4f} high={h:.4f} low={l:.4f} close={c:.4f} '
          f'open_vs_prev={open_ret:.6f} close_vs_prev={close_ret:.6f} luS_entry_close_sealed={int(luS[t,i])} '
          f'open_near_limit_approx={int(open_sealed_approx)} one_word_entry={int(one_word)} '
          f'entry_range_pct={(h/l-1) if l>0 else float("nan"):.6f} close_vs_open={(c/o-1) if o>0 else float("nan"):.6f} '
          f'isST_entry={int(isST[t,i])} traded_entry={int(traded[t,i])}', flush=True)
    print(f'TOP5AUDIT_AMT rank={r} code={syms[i]} amt_entry_yi={amt_entry/1e8:.4f} amt20_signal_yi={amt20_sig/1e8:.4f} '
          f'prior20_mean_yi={prior20_traded.mean()/1e8:.4f} prior20_median_yi={np.median(prior20_traded)/1e8:.4f} '
          f'prior20_min_yi={prior20_traded.min()/1e8:.4f} prior20_max_yi={prior20_traded.max()/1e8:.4f} '
          f'prior20_traded_days={len(prior20_traded)} amt_exit_yi={amt_exit/1e8:.4f} '
          f'mcap_entry_yi={MCAP[t,i]/1e8:.4f} vol_entry_lots={V[t,i]:.0f}', flush=True)
    print(f'TOP5AUDIT_CAP rank={r} code={syms[i]} lot_cost_yuan={lot_cost:.2f} lots_in_slot125k={lots_slot} '
          f'invested_yuan={invested:.2f} leftover_yuan={SLOT_YUAN-invested:.2f} '
          f'slot_over_amt_entry={SLOT_YUAN/amt_entry:.6f} slot_over_amt20_signal={SLOT_YUAN/amt20_sig:.6f} '
          f'cap_r2pct_yuan={cap_yuan:.2f} cap_over_slot={cap_yuan/SLOT_YUAN:.4f} '
          f'same_day_joint_cands={same_day_cands} same_day_flat_cands={same_day_flat}', flush=True)
    print(f'TOP5AUDIT_SLIP rank={r} code={syms[i]} extra_additive_cost_to_zero={net10:.6f} '
          f'entry_price_slip_to_zero={slip_entry_x:.6f} exit_haircut_to_zero={slip_exit_y:.6f} '
          f'hold_lu_sealed_days={hold_lu} hold_dn_sealed_days={hold_dn} '
          f'exit_close={Cf[u,i]:.4f} exit_open={O[u,i]:.4f} exit_dnS={int(dnS[u,i])}', flush=True)
# overlap among top5 holding windows / same code check
codes = [syms[i] for _, i in top5_events]
print(f'TOP5_CODES codes={",".join(codes)} distinct_codes={len(set(codes))}', flush=True)
for a in range(5):
    for b in range(a+1, 5):
        ta, ia = top5_events[a]; tb, ib = top5_events[b]
        ua, ub = int(flat[top5_idx[a]][4]), int(flat[top5_idx[b]][4])
        ov = max(0, min(ua, ub) - max(ta, tb) + 1)
        print(f'TOP5_OVERLAP pair={a+1}-{b+1} same_code={int(ia==ib)} entry_gap_days={abs(ta-tb)} hold_overlap_days={ov}', flush=True)

# ---- slot-system selection frequency of top5 (30 seeds, main arm cost1.0%) ----
sel = Counter(); traded_net = defaultdict(list)
for sd in range(30):
    eq, tr = run_joint(sd, cands_joint, 0.01, 100.0, 0.02)
    for en, i, fac, ex, f in tr:
        if (en, i) in top5_events:
            sel[(en, i)] += 1; traded_net[(en, i)].append(fac-1)
for r, (t, i) in enumerate(top5_events, 1):
    v = traded_net.get((t, i), [])
    print(f'TOP5_SLOT rank={r} code={syms[i]} entry={days[t]} selected_seeds={sel.get((t,i),0)}/30 '
          f'traded_fac_minus1_med={(np.median(v) if v else float("nan")):.6f}', flush=True)

# ---- delete top5 (and leave-one-out) from candidate pool, rerun joint 8-slot ----
def cands_without(drop):
    drop = set(drop); out = {}
    for t, ii in cands_joint.items():
        keep = np.array([int(i) for i in ii if (t, int(i)) not in drop], dtype=int)
        if len(keep): out[t] = keep
    return out
def term_stats(tag, cands, cost):
    eqs, terms, dds, ntr = [], [], [], []
    for sd in range(30):
        eq, tr = run_joint(sd, cands, cost, 100.0, 0.02)
        eqs.append(eq); terms.append(eq[-1]); dds.append(maxdd(eq)); ntr.append(len(tr))
    terms = np.array(terms); ms = int(np.argsort(terms)[15])
    eq_ms, tr_ms = run_joint(ms, cands, cost, 100.0, 0.02)
    wk = {}
    for en, i, fac, ex, f in tr_ms:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + (math.log(fac) if fac > 0 else 0.0)
    x = np.array(list(wk.values()))
    wt = float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else float('nan')
    i23 = last_idx(2023)
    yr = {}
    for y in range(2021, 2027):
        a = last_idx(y-1) if y > 2021 else None; b = last_idx(y)
        yr[y] = float(np.median([eq[b]/(eq[a] if a is not None else 1.0) for eq in eqs]))
    print(f'TERM {tag} pool_n={pool_count(cands)} entry_days={len(cands)} cost={cost:.4f} '
          f'term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} '
          f'trades_med={np.median(ntr):.0f} dd_med={np.median(dds):.4f} seg21-23={np.median([eq[i23] for eq in eqs]):.4f} '
          f'seg24-26={np.median([eq[-1]/eq[i23] for eq in eqs]):.4f} weeks={len(x)} weekly_t={wt:.2f} median_seed={ms}', flush=True)
    print(f'TERM_YEAR {tag} cost={cost:.4f} ' + ' '.join(f'y{y}={yr[y]:.4f}' for y in range(2021, 2027)), flush=True)
    return float(np.median(terms))
anchors = {0.0025: 1.1396, 0.005: 1.0970, 0.01: 1.0177}
cands_ex5 = cands_without(top5_events)
for cost in (0.0025, 0.005, 0.01):
    m = term_stats('JOINT_ex_top5', cands_ex5, cost)
    print(f'TERM_DIFF ex_top5_minus_anchor cost={cost:.4f} ex_top5_med={m:.4f} anchor5781={anchors[cost]:.4f} '
          f'diff={m-anchors[cost]:.4f} ratio={m/anchors[cost]:.4f}', flush=True)
for r, ev5 in enumerate(top5_events, 1):
    m = term_stats(f'JOINT_ex_rank{r}_only', cands_without([ev5]), 0.01)
    print(f'TERM_DIFF ex_rank{r}_only_minus_anchor cost=0.0100 med={m:.4f} anchor5781=1.0177 diff={m-1.0177:.4f}', flush=True)
print('NOTE audit only; amount approx 100*Cf*V unverified; open near-limit approx tick unverified; '
      'delete-top5 terminal allows same-day substitute candidates into freed slots (not pool-mean deletion); '
      'no filter/threshold scan; regime proxy unverified; rolling OOS not run')
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5786')
