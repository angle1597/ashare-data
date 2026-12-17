#!/usr/bin/env python3
"""5778 62联合322笔逐年与状态分解: 5765联合池(6258->322)逐年子乘积 + 市场状态档(5757口径)。
联合池逐字复用5765: 微盘剔除(5760A入场日elig市值20分位)+成交额A20>=5000万(5761)取交集,
容量A=100万r=2%截断(5751,本池截断0%),滑点只计一次:主臂close总成本1.0%(0.5%冻结+0.5%滑点,5750A),
对照open滑点0.5%+成本0.5%(5750B),另报close总成本0.5%(未加滑点)。
状态档逐字复用5757: 主板等权代理指数(本地无沪深300/大盘指数,代理未核实),信号日ret60=lvl[t-1]/lvl[t-61]-1,
上涨>+5%/震荡[-5%,+5%]/下跌<-5%,描述性分箱不扫描。逐年子乘积=逐种子年内权益比值(连乘=终值,逐种子精确;
报中位,中位连乘不等于终值中位)。状态子乘积=槽位对数子乘积exp(sum log(fac_eff)/8)逐种子中位(5757 SEGMENT口径,
近似归因,连乘不精确等于终值)。只报告不立过滤不扫阈值不改冻结,formal_pass=0。"""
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

# ================= 5778 yearly + regime decomposition of joint 322 =================
from collections import Counter
assert n_base == 6258 and n_j == 322 and len(cands_joint) == 197

# --- 5757 proxy index / regime, verbatim caliber ---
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
sig_days_all = list(range(s-1, e)); cnt = Counter(regime(t) for t in sig_days_all)
r60sig = np.array([ret60[t] for t in sig_days_all])
print(f'STATE_DAYS signal_days={len(sig_days_all)} up60={cnt["up60"]} flat60={cnt["flat60"]} down60={cnt["down60"]} '
      f'shares={cnt["up60"]/len(sig_days_all):.4f}/{cnt["flat60"]/len(sig_days_all):.4f}/{cnt["down60"]/len(sig_days_all):.4f} '
      f'ret60_p10={np.percentile(r60sig,10):.4f} p50={np.percentile(r60sig,50):.4f} p90={np.percentile(r60sig,90):.4f}', flush=True)
# anchor 5757 base-pool regime counts
base_cnt = Counter(regime(t-1) for t, ii in cands_base.items() for _ in ii)
print(f'ANCHOR5757 base_pool_regime_n up60={base_cnt["up60"]} flat60={base_cnt["flat60"]} down60={base_cnt["down60"]}', flush=True)
assert (base_cnt['up60'], base_cnt['flat60'], base_cnt['down60']) == (1920, 2965, 1373)

def maxdd(eq): return float(np.min(eq/np.maximum.accumulate(eq)-1))
def last_idx(year): return max(t for t in range(s, e+1) if yrs[t] <= year)-s
def run_arm(label, cost, slip_open=None):
    eqs, trs, terms, dds = [], [], [], []
    for sd in range(30):
        eq, tr = run_joint(sd, cands_joint, cost, 100.0, 0.02, slip_open)
        eqs.append(eq); trs.append(tr); terms.append(eq[-1]); dds.append(maxdd(eq))
    terms = np.array(terms); ms = int(np.argsort(terms)[15]); wk = {}
    for en, i, fac, ex, f in trs[ms]:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + (math.log(fac) if fac > 0 else 0.0)
    x = np.array(list(wk.values()))
    wt = float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else float('nan')
    i23 = last_idx(2023)
    print(f'STAT {label} pool_n=322 entry_days=197 cost={cost:.4f} slip_open={slip_open} '
          f'term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} '
          f'trades_med={np.median([len(t) for t in trs]):.0f} dd_med={np.median(dds):.4f} '
          f'seg21-23={np.median([eq[i23] for eq in eqs]):.4f} '
          f'seg24-26={np.median([eq[-1]/eq[i23] for eq in eqs]):.4f} weeks={len(x)} weekly_t={wt:.2f} median_seed={ms}', flush=True)
    # yearly equity subproducts: per-seed year ratio, product over years == terminal per seed
    bounds = [(2021, None, last_idx(2021))] + [(y, last_idx(y-1), last_idx(y)) for y in range(2022, 2027)]
    meds = []
    for y, a, b in bounds:
        vals = np.array([eq[b]/(eq[a] if a is not None else 1.0) for eq in eqs]); meds.append(float(np.median(vals)))
        print(f'YEAR_EQUITY {label} year={y} subprod_med={np.median(vals):.4f} p10={np.percentile(vals,10):.4f} '
              f'p90={np.percentile(vals,90):.4f}', flush=True)
    print(f'YEAR_EQUITY_PRODUCT {label} product_of_year_medians={np.prod(meds):.4f} term_med={np.median(terms):.4f} '
          f'note=medians_need_not_multiply_to_median_terminal', flush=True)
    return eqs, trs, terms

print('== arms (A=100wan r=2%, capacity truncates amount only) ==', flush=True)
_, trs_025, t025 = run_arm('JOINT_close_cost0.0025', 0.0025)
_, trs_05, t05 = run_arm('JOINT_close_cost0.005_noslip', 0.005)
eqs_10, trs_10, t10 = run_arm('JOINT_close_cost0.010_withslip_MAIN', 0.01)
_, trs_15, t15 = run_arm('JOINT_close_cost0.015', 0.015)
_, trs_open, topen = run_arm('JOINT_open_slip0.005+cost0.005', 0.005, slip_open=0.005)
assert abs(float(np.median(t05))-1.0970) < 5e-5 and abs(float(np.median(t10))-1.0177) < 5e-5
assert abs(float(np.median(topen))-1.0277) < 5e-5
print('ASSERT joint anchors reproduce 5765: cost0.5=1.0970 cost1.0=1.0177 open=1.0277 OK', flush=True)

# --- pool events (322): gross ratio, net at cost 0.5 / 1.0 ---
ev = []  # entry_t, sym, gross_ret, regime(signal), exit_t
for t in sorted(cands_joint):
    for i in cands_joint[t]:
        u = exit62(t, int(i))
        ev.append((t, int(i), float(P_coarse[u, i]/P_coarse[t, i]-1), regime(t-1), u))
assert len(ev) == 322
def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 2 or len(b) < 2: return float('nan')
    va, vb = a.var(ddof=1)/len(a), b.var(ddof=1)/len(b)
    return float((a.mean()-b.mean())/math.sqrt(va+vb)) if va+vb > 0 else float('nan')
def grp(tag, gross):
    g = np.asarray(gross, float)
    if len(g) == 0:
        print(f'{tag} n=0 mean_net05=nan mean_net10=nan median_net10=nan win10=nan sd=nan', flush=True); return g
    n10 = g-0.01
    print(f'{tag} n={len(g)} mean_net05={g.mean()-0.005:.6f} mean_net10={n10.mean():.6f} '
          f'median_net10={np.median(n10):.6f} win10={np.mean(n10>0):.4f} sd={g.std(ddof=1) if len(g)>1 else float("nan"):.6f} '
          f'p10_net10={np.percentile(n10,10):.6f} p90_net10={np.percentile(n10,90):.6f}', flush=True)
    return g

print('== yearly pool + traded decomposition (main arm close cost1.0) ==', flush=True)
for y in range(2021, 2027):
    sub = [x for x in ev if yrs[x[0]] == y]
    print(f'YEAR_POOL year={y} entry_days={len(set(x[0] for x in sub))} share_of_322={len(sub)/322:.4f}', flush=True)
    grp(f'YEAR_POOL_NET year={y}', [x[2] for x in sub])
    ns, means, wins, subs = [], [], [], []
    for tr in trs_10:
        x = [fac-1 for en, i, fac, ex, f in tr if yrs[en] == y]
        ns.append(len(x)); means.append(np.mean(x) if x else np.nan); wins.append(np.mean(np.array(x)>0) if x else np.nan)
        subs.append(math.exp(sum(math.log(fac)/8 for en, i, fac, ex, f in tr if yrs[en] == y and fac > 0)))
    print(f'YEAR_TRADES year={y} n_med={np.median(ns):.0f} mean_med={np.nanmedian(means) if not np.all(np.isnan(means)) else float("nan"):.6f} '
          f'win_med={np.nanmedian(wins) if not np.all(np.isnan(wins)) else float("nan"):.4f} slotlog_subprod_med={np.median(subs):.4f}', flush=True)

print('== regime pool decomposition (5757 bins, signal day) ==', flush=True)
G = {}; ed = {}
for lab in ('up60', 'flat60', 'down60'):
    sub = [x for x in ev if x[3] == lab]; ed[lab] = sorted(set(x[0] for x in sub))
    print(f'REGIME_POOL regime={lab} entry_days={len(ed[lab])} share_of_322={len(sub)/322:.4f} '
          f'events_per_day={len(sub)/max(len(ed[lab]),1):.2f}', flush=True)
    G[lab] = grp(f'REGIME_POOL_NET regime={lab}', [x[2] for x in sub])
grp('REGIME_POOL_NET regime=all', [x[2] for x in ev])
for a, b in (('up60', 'down60'), ('up60', 'flat60'), ('flat60', 'down60')):
    print(f'DIFF pool_net10 {a}-{b} mean_diff={(G[a].mean()-G[b].mean()) if len(G[a]) and len(G[b]) else float("nan"):.6f} '
          f'welch_t={welch(G[a]-0.01, G[b]-0.01):.3f} n_{a}={len(G[a])} n_{b}={len(G[b])}', flush=True)
day_mean = {}
for t, i, g, rg, u in ev: day_mean.setdefault(t, []).append(g-0.01)
D = {}
for lab in ('up60', 'flat60', 'down60'):
    D[lab] = np.array([np.mean(day_mean[t]) for t in ed[lab]], float)
    print(f'REGIME_DAYMEAN regime={lab} days={len(D[lab])} mean_net10={D[lab].mean() if len(D[lab]) else float("nan"):.6f} '
          f'win_days={np.mean(D[lab]>0) if len(D[lab]) else float("nan"):.4f}', flush=True)
for a, b in (('up60', 'down60'), ('up60', 'flat60'), ('flat60', 'down60')):
    print(f'DIFF daylevel_net10 {a}-{b} mean_diff={(D[a].mean()-D[b].mean()) if len(D[a]) and len(D[b]) else float("nan"):.6f} '
          f'welch_t={welch(D[a], D[b]):.3f} days_{a}={len(D[a])} days_{b}={len(D[b])}', flush=True)

print('== regime traded decomposition (30 seeds, main arm close cost1.0; slotlog approx) ==', flush=True)
sub_meds = {}
for lab in ('up60', 'flat60', 'down60'):
    ns, means, wins, subs = [], [], [], []
    for tr in trs_10:
        x = [fac-1 for en, i, fac, ex, f in tr if regime(en-1) == lab]
        ns.append(len(x)); means.append(np.mean(x) if x else np.nan); wins.append(np.mean(np.array(x)>0) if x else np.nan)
        subs.append(math.exp(sum(math.log(fac)/8 for en, i, fac, ex, f in tr if regime(en-1) == lab and fac > 0)))
    sub_meds[lab] = float(np.median(subs))
    print(f'REGIME_TRADES regime={lab} n_med={np.median(ns):.0f} '
          f'mean_med={np.nanmedian(means) if not np.all(np.isnan(means)) else float("nan"):.6f} '
          f'win_med={np.nanmedian(wins) if not np.all(np.isnan(wins)) else float("nan"):.4f} '
          f'slotlog_subprod_med={sub_meds[lab]:.4f} slotlog_p10={np.percentile(subs,10):.4f} slotlog_p90={np.percentile(subs,90):.4f}', flush=True)
print(f'REGIME_SLOTLOG_PRODUCT product_of_regime_medians={np.prod(list(sub_meds.values())):.4f} term_med={np.median(t10):.4f} '
      f'note=slotlog_div8_approx_attribution_not_exact_terminal', flush=True)

print('== year x regime pool (sparse cells, report only) ==', flush=True)
for y in range(2021, 2027):
    for lab in ('up60', 'flat60', 'down60'):
        sub = [x for x in ev if yrs[x[0]] == y and x[3] == lab]
        grp(f'YEAR_REGIME_POOL year={y} regime={lab}', [x[2] for x in sub])
for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    for lab in ('up60', 'flat60', 'down60'):
        grp(f'SEG_REGIME_POOL seg={nm} regime={lab}', [x[2] for x in ev if x[3] == lab and cond(yrs[x[0]])])
print('== concentration: largest pool events (outlier check, report only) ==', flush=True)
for lab in ('all','up60','flat60','down60'):
    sub=sorted([x for x in ev if lab=='all' or x[3]==lab], key=lambda x:-x[2])
    tot=sum(x[2]-0.01 for x in sub)
    print(f'TOP regime={lab} n={len(sub)} sum_net10={tot:.6f} top1_net10={sub[0][2]-0.01:.6f} top1_date={days[sub[0][0]]} '
          f'top5_sum_net10={sum(x[2]-0.01 for x in sub[:5]):.6f} mean_ex_top1_net10={(tot-(sub[0][2]-0.01))/(len(sub)-1):.6f} '
          f'mean_ex_top5_net10={(tot-sum(x[2]-0.01 for x in sub[:5]))/(len(sub)-5):.6f}', flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5778')
