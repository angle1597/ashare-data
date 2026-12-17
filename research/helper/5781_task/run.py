#!/usr/bin/env python3
"""5781 62联合震荡档随机对照: 5778震荡档(flat60)156笔/87入场日同口径随机分布与去top5分位。
引擎/联合池逐字复用5765/5778(6258->322,微盘剔除+成交额A20>=5000万,容量A=100万r=2%截断0%),
状态档逐字复用5757/5778(主板等权代理指数未核实,信号日ret60 in [-5%,+5%]为震荡档)。
随机逐字复用5772口径: 同入场日/同每日笔数(合计156笔),broad主板池与joint_elig池各1000次
seed固定,同日不重复/跨日可重复,入场日收盘买持10日跌停封死/停牌顺延,成本主臂总1.0%
(0.5%冻结+0.5%滑点)敏感性0.5%。统计量=池事件等权mean_net(5778震荡档+2.2399%@1.0%);
去top5=实际151笔mean_net(-0.1306%@1.0%,5778)对每rep内同样去最大5笔的151笔mean分布(同统计量),
另报去top5实际值对未修剪156笔分布的错配敏感性。只报分位不立过滤不扫阈值,formal_pass=0。"""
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

# ================= 5781 flat60 random control =================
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

# --- random control (5772 pools / draw logic verbatim caliber) ---
sellable = traded & ~dnS
next_sell = np.full((T+1, N), e+1, dtype=int)
for t in range(T-1, -1, -1): next_sell[t] = np.where(sellable[t], t, next_sell[t+1])
def pool_mask(t, kind):
    if kind == 'broad':  # 5755/5772 main pool
        return main & traded[t] & (ISST[t] < 0.5) & (Cf[t] >= 3) & ~luS[t]
    if kind == 'joint_elig':  # elig + mcap>entry q20 + amt20(t-1)>=5000w, not sealed
        return elig_base[t] & ~luS[t] & np.isfinite(MCAP[t]) & (MCAP[t] > thr_entry_q20[t]) & (100.0*amt20[t-1] >= 5e7)
    raise ValueError(kind)

def run_random_flat(reps, seed, kind):
    """Same 87 entry days, same k per day (156 draws/rep), same-day dedup whole-row
    resample (5772), entry close buy, hold10 defer, sample-end cap. Returns gross (reps,156)
    in flat event order (day blocks) + pool sizes."""
    rng = np.random.default_rng(seed)
    cols_by_day = {}
    for c, x in enumerate(flat): cols_by_day.setdefault(x[0], []).append(c)
    gross = np.empty((reps, len(flat))); pool_sizes = []
    for t in sorted(cols_by_day):
        cols = cols_by_day[t]; k = len(cols)
        pool = np.where(pool_mask(t, kind))[0]; pool_sizes.append(len(pool))
        assert len(pool) >= k, (t, len(pool), k)
        idx = rng.integers(0, len(pool), size=(reps, k))
        if k > 1:
            for _ in range(100):
                srt = np.sort(idx, axis=1); badrows = np.where((srt[:, 1:] == srt[:, :-1]).any(axis=1))[0]
                if len(badrows) == 0: break
                idx[badrows] = rng.integers(0, len(pool), size=(len(badrows), k))
            else: raise RuntimeError('dedup not converged')
        picks = pool[idx]
        ex = np.minimum(next_sell[min(t+10, e+1), picks], e)
        gross[:, cols] = P_coarse[ex, picks]/P_coarse[t, picks] - 1
    return gross, pool_sizes

def pct_report(name, rand, strat):
    rand = np.asarray(rand, float); n_ge = int((rand >= strat).sum()); n = len(rand)
    pctile = (n-n_ge)/n*100; p_raw = n_ge/n; p_adj = (n_ge+1)/(n+1)
    se_pp = math.sqrt(p_adj*(1-p_adj)/n)*100
    from math import comb, log
    def cdf_le(k, n, p):
        if p <= 0: return 1.0
        if p >= 1: return 0.0 if k < n else 1.0
        ts = [log(comb(n, i))+i*log(p)+(n-i)*log(1-p) for i in range(k+1)]; mx = max(ts)
        return math.exp(mx)*sum(math.exp(x-mx) for x in ts)
    if n_ge == 0: p_lo = 0.0
    else:
        lo, hi = 0.0, 1.0
        for _ in range(50):
            mid = (lo+hi)/2
            if cdf_le(n_ge-1, n, mid) > 0.975: lo = mid
            else: hi = mid
        p_lo = (lo+hi)/2
    lo, hi = 0.0, 1.0
    for _ in range(50):
        mid = (lo+hi)/2
        if cdf_le(n_ge, n, mid) > 0.025: lo = mid
        else: hi = mid
    p_hi = (lo+hi)/2; half = n//2
    ph = [float((rand[:half] < strat).mean()*100), float((rand[half:] < strat).mean()*100)]
    print(f'PCT {name} strat={strat:.6f} rand_med={np.median(rand):.6f} rand_mean={rand.mean():.6f} '
          f'p10={np.percentile(rand,10):.6f} p90={np.percentile(rand,90):.6f} p99={np.percentile(rand,99):.6f} '
          f'max={rand.max():.6f} n_ge={n_ge}/{n} pctile={pctile:.2f} p_raw={p_raw:.5f} p_adj={p_adj:.5f} '
          f'mc_se_pp={se_pp:.3f} cp95_p=[{p_lo:.5f},{p_hi:.5f}] pctile_halves={ph[0]:.2f}/{ph[1]:.2f}', flush=True)
    return pctile

REPS = 1000
year_col = np.array([yrs[x[0]] for x in flat])
day_col = np.array([x[0] for x in flat])
for kind, seed in (('broad', 57810101), ('joint_elig', 57810201)):
    G, ps = run_random_flat(REPS, seed, kind)
    print(f'RAND {kind} reps={REPS} seed={seed} pool_size_med={np.median(ps):.0f} min={min(ps)} max={max(ps)} '
          f'draws_per_rep=156 entry_days=87', flush=True)
    # per-rep statistics, cost 1.0% main (0.5% = +0.005 shift, percentile identical, still printed)
    mean10 = G.mean(axis=1) - 0.01
    srt = np.sort(G, axis=1)
    mean10_ex5 = srt[:, :-5].mean(axis=1) - 0.01          # drop rep's own top5 -> 151
    med10 = np.median(G, axis=1) - 0.01
    win10 = np.mean(G - 0.01 > 0, axis=1)
    dm_rand = np.array([np.mean([np.mean(G[r, day_col == t] - 0.01) for t in flat_days]) for r in range(REPS)])
    pct_report(f'{kind}_flat156_mean_net10', mean10, g_flat.mean()-0.01)
    pct_report(f'{kind}_flat156_mean_net05', mean10+0.005, g_flat.mean()-0.005)
    pct_report(f'{kind}_flat151exTop5_mean_net10_vs_trimmedRand', mean10_ex5, g_flat[keep151].mean()-0.01)
    pct_report(f'{kind}_flat151exTop5_mean_net10_vs_untrimmedRand_MISMATCHED', mean10, g_flat[keep151].mean()-0.01)
    pct_report(f'{kind}_flat156_median_net10', med10, np.median(g_flat)-0.01)
    pct_report(f'{kind}_flat156_win10', win10, float(np.mean(g_flat-0.01 > 0)))
    pct_report(f'{kind}_flat87day_daymean_net10', dm_rand, dm)
    for y in (2025, 2026):
        m = year_col == y
        pct_report(f'{kind}_flat_year{y}_mean_net10_n{int(m.sum())}', G[:, m].mean(axis=1)-0.01,
                   float(g_flat[m].mean()-0.01))
print('NOTE percentile only; raw p not multiple-testing corrected here; background 62 Bonferroni p=1 (4019, not recomputed); '
      'random pools include flat/joint candidates themselves (5772 caliber); regime is proxy-index bin, unverified; '
      'pool-event mean is not a slot terminal; no filter/threshold scan')
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5781')
