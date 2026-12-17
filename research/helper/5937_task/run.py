"""5872 (5867 run.py verbatim incl. 5867 section + 5872 section appended at end; orig header:) 5867 (5862 run.py verbatim incl. 5862 section + 5867 section appended at end; orig header:) 5862 (5857 run.py verbatim incl. 5857 section + 5862 section appended at end; orig header:) 5857 (5852 run.py verbatim incl. 5852 section + 5857 section appended at end; orig header:) 5852 (5847 run.py verbatim incl. 5847 section + 5852 section appended at end; orig header:) 5847 (5842 run.py verbatim incl. 5842 section + 5847 section appended at end; orig header:) 5842 (5837 engine verbatim + 5842 section at end; orig header:) 5832 62等每笔收益反事实B构成(基于5827引擎逐字复用)
原5827: 62槽权重因子逐槽构成: 5822的B因子8槽逐槽笔数/权重/贡献与高笔数槽权重来源。
复用5822 run.py逐字引擎(5817同种子随机1000次B主臂),assert复现5822关键数
(B策略均值1.0497/随机broad0.9602/joint_elig0.9549,槽笔数29/24/20/14.7/10/7/5/4,
槽权重与E均值)。逐槽拆:笔数n_j/敏感度S_j/终值权重w_j/E贡献w_j*S_j/
B-1贡献(w_j-1/8)*S_j/meanS/log降幅贡献;高笔数槽权重来源逐项核:
槽定义(引擎free升序优先填槽,重构assert)/入槽时点(首入/均入/候选数/空槽数)/
权重公式w_j=exp(sum log fac_j)/sum_k exp(sum log fac_k)及成本拖累分解。
只报告不立过滤,formal_pass=0。"""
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



# ================= 5812 orig-pool random control (5807 caliber) =================
# PREDEFINED: strat = ORIG joint 322 (5808 unverified percentile), rerun 8-slot basket
# A=100wan r=2% close-buy hold10. Anchors: ORIG med @0.25/0.5/1% 1.1396/1.0970/1.0177,
# POOL_DEL 1.0635/1.0254/0.9544 (assert, cross-check only).
# Random method/seeds identical to 5807 (5775 adapted): A = fixed median-seed (@1% ORIG)
# trade schedule; B (main) = each rep draws 1 of 30 ORIG seed schedules uniformly. Same holdings/turnover:
#  entry dates, trade count and slot assignment copied exactly from drawn schedule;
#  per trade one random stock from that entry day's pool, exit = first sellable day
#  >=entry+10 (traded & not limit-down sealed, cap e; same exit62), fac_eff identical
#  formula (1-frac)+frac*(1+gross-cost), frac=min(1,0.02*100*AMT[en,i]/(100wan*slot_cap)),
#  slot cap path simulated per cost; random exit deferral may overlap next entry in same
#  slot -- product compounding kept to hold turnover fixed, overlap counted/printed.
# Pools (entry day t, BOTH INCLUDE sh605058 -- orig-pool caliber; 5807 excluded it):
#  broad = main & traded[t] & Cf[t]>=3 & ~isST[t](PIT) & ~luS[t](close not sealed limit-up)  # incl target
#  joint_elig = broad & elig_base[t] & MCAP[t]>entry-day elig q20 & 100*amt20[t-1]>=5e7
#  (5775/5807 joint_elig caliber; elig_base uses entry-day close, same limitation).
# Both pools include orig candidates themselves; cross-day repeats allowed (5775/5807 caliber).
# 1000 reps/arm/pool, fixed seeds. Percentile only, no filter, formal_pass=0.
import datetime as dt
from collections import Counter
assert n_base == 6258 and n_j == 322 and len(cands_joint) == 197
TARGET = syms.index('sh605058')
cands_del = {}
for t, ii in cands_joint.items():
    keep = np.array([i for i in ii if int(i) != TARGET], dtype=int)
    if len(keep): cands_del[t] = keep
assert pool_count(cands_del) == 318 and len(cands_del) == 195
print(f'TARGET code=sh605058 idx={TARGET} POOL_DEL pool_n=318 entry_days={len(cands_del)} '
      f'random_pools_exclude_target=0_include_target_orig_caliber=1', flush=True)
print('RANDOM_METHOD 5775_adapted_8slot A_fixed_median_sched B_mixture30sched_main reps=1000/arm/pool '
      'same_entry_dates_count_slot_assignment exit_deferral_overlap_counted_product_kept', flush=True)
print('POOL_DEF broad=main&traded&close>=3&~isST_PIT&~luS_close_sealed_incl_target '
      'joint_elig=broad&elig_base&mcap>entry_elig_q20&amt20_prev>=5000w_incl_target '
      'pools_include_candidates cross_day_repeats_allowed', flush=True)

def maxdd(eq): return float(np.min(eq/np.maximum.accumulate(eq)-1))
def last_idx(year): return max(t for t in range(s, e+1) if yrs[t] <= year)-s

def run_cap(seed, cands, cost):
    """5802 run_cap verbatim + slot index recorded in trades (terminal unchanged, checked)."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    A = 100.0*1e4; r = 0.02
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    frac = np.ones(K); eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                fac_inv = P_coarse[t, i]/P_coarse[ent[j], i] - cost
                f = frac[j]; fac_eff = (1-f) + f*fac_inv
                cap[j] *= fac_eff
                trades.append((int(ent[j]), int(i), float(fac_eff), int(t), float(f), int(j)))
                hold[j] = -1; frac[j] = 1.0
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
                    slot = A*cap[j]
                    frac[j] = min(1.0, r*100.0*AMT[t, i]/slot) if slot > 0 else 0.0
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = cap[j]*((1-frac[j]) + frac[j]*P_coarse[t, hold[j]]/P_coarse[ent[j], hold[j]])
        eq[t-s] = v.sum()
    trades.sort(key=lambda x: (x[0], x[5]))
    return eq, trades

eq_a, tr_a = run_cap(0, cands_joint, 0.01)
eq_b, tr_b = run_joint(0, cands_joint, 0.01, 100.0, 0.02)
assert abs(eq_a[-1]-eq_b[-1]) < 1e-12 and len(tr_a) == len(tr_b)
print(f'ENGINE_CHECK run_cap_eq_run_joint_orig term={eq_a[-1]:.6f} trades={len(tr_a)} OK', flush=True)

def term_stats(tag, cands, pool_n, cost):
    eqs, terms, dds, ntr = [], [], [], []
    for sd in range(30):
        eq, tr = run_cap(sd, cands, cost)
        eqs.append(eq); terms.append(eq[-1]); dds.append(maxdd(eq)); ntr.append(len(tr))
    terms = np.array(terms); ms = int(np.argsort(terms)[15])
    eq_ms, tr_ms = run_cap(ms, cands, cost)
    wk = {}
    for en, i, fac, ex_, f, j in tr_ms:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + (math.log(fac) if fac > 0 else 0.0)
    x = np.array(list(wk.values()))
    wt = float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else float('nan')
    i23 = last_idx(2023); yr = {}
    for y in range(2021, 2027):
        a = last_idx(y-1) if y > 2021 else None; b = last_idx(y)
        yr[y] = float(np.median([eq[b]/(eq[a] if a is not None else 1.0) for eq in eqs]))
    print(f'TERM {tag} pool_n={pool_n} entry_days={len(cands)} cost={cost:.4f} '
          f'term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} '
          f'trades_med={np.median(ntr):.0f} trades_min={min(ntr)} trades_max={max(ntr)} '
          f'dd_med={np.median(dds):.4f} seg21-23={np.median([eq[i23] for eq in eqs]):.4f} '
          f'seg24-26={np.median([eq[-1]/eq[i23] for eq in eqs]):.4f} weeks={len(x)} weekly_t={wt:.2f} '
          f'median_seed={ms}', flush=True)
    print(f'TERM_YEAR {tag} cost={cost:.4f} ' + ' '.join(f'y{y}={yr[y]:.4f}' for y in range(2021, 2027)), flush=True)
    return float(np.median(terms)), ms

anchors = {('ORIG', 0.0025): 1.1396, ('ORIG', 0.005): 1.0970, ('ORIG', 0.01): 1.0177,
           ('POOL_DEL', 0.0025): 1.0635, ('POOL_DEL', 0.005): 1.0254, ('POOL_DEL', 0.01): 0.9544}
med = {}; med_seed = {}
for tag, cands, pn in (('ORIG', cands_joint, 322), ('POOL_DEL', cands_del, 318)):
    for cost in (0.0025, 0.005, 0.01):
        m, ms = term_stats(tag, cands, pn, cost)
        med[(tag, cost)] = m; med_seed[(tag, cost)] = ms
        assert abs(m - anchors[(tag, cost)]) < 5e-5, (tag, cost, m)
print('ASSERT anchors ORIG 1.1396/1.0970/1.0177 POOL_DEL 1.0635/1.0254/0.9544 reproduce 5802 OK', flush=True)

# 30 ORIG schedules + per-cost terminals (picks identical across costs: assert)
scheds = {}; strat_terms = {c: {} for c in (0.0025, 0.005, 0.01)}
for sd in range(30):
    eq10, tr10 = run_cap(sd, cands_joint, 0.01)
    scheds[sd] = tr10; strat_terms[0.01][sd] = float(eq10[-1])
    for c in (0.0025, 0.005):
        eqc, trc = run_cap(sd, cands_joint, c)
        assert [(a, b, j) for a, b, _, _, _, j in trc] == [(a, b, j) for a, b, _, _, _, j in tr10]
        strat_terms[c][sd] = float(eqc[-1])
ms = med_seed[('ORIG', 0.01)]; tr_ms = scheds[ms]
ntr = np.array([len(scheds[i]) for i in range(30)], float)
print(f"SCHED median_seed={ms} trades={len(tr_ms)} entry_days={len(set(x[0] for x in tr_ms))} "
      f"first_entry={days[min(x[0] for x in tr_ms)]} last_entry={days[max(x[0] for x in tr_ms)]} "
      f"median_seed_term10={strat_terms[0.01][ms]:.4f}", flush=True)
print(f"HOLD_TURN 30sched trades min={ntr.min():.0f} med={np.median(ntr):.0f} max={ntr.max():.0f} "
      f"entry_days_med={np.median([len(set(x[0] for x in scheds[i])) for i in range(30)]):.0f} slots=8 hold=10d", flush=True)
# daily holdings of median schedule (entry..exit inclusive)
dh = np.zeros(e-s+1, int)
for en, i, fac, ex_, f, j in tr_ms: dh[en-s:ex_-s+1] += 1
print(f"HOLD_TURN median_sched daily_hold_mean={dh.mean():.3f} max={dh.max()} "
      f"entries_per_year={len(tr_ms)/((e-s+1)/252):.1f}", flush=True)

# next sellable day matrix for random exits (exit62 caliber)
sellable = traded & ~dnS
next_sell = np.full((T+1, N), e+1, dtype=np.int32); nxt = np.full(N, e+1, dtype=np.int32)
for t in range(T-1, -1, -1):
    nxt = np.where(sellable[t], t, nxt); next_sell[t] = nxt
def rand_exit(t, ii):
    if t+10 > e: return np.full(len(ii), e, dtype=int)
    ex = next_sell[t+10, ii].astype(int)
    return np.minimum(ex, e)

entry_days = sorted(set(x[0] for sd in range(30) for x in scheds[sd]))
pools = {'broad': {}, 'joint_elig': {}}
for t in entry_days:
    broad = main & traded[t] & (Cf[t] >= 3) & ~isST[t] & ~luS[t]
    # orig caliber: target NOT excluded from random pools
    joint = broad & elig_base[t] & np.isfinite(MCAP[t]) & (MCAP[t] > thr_entry_q20[t]) \
        & (100.0*amt20[t-1] >= 5e7)
    pools['broad'][t] = np.where(broad)[0]
    pools['joint_elig'][t] = np.where(joint)[0]
for kind in pools:
    ps = [len(pools[kind][t]) for t in entry_days]
    print(f'POOL {kind} entry_days={len(entry_days)} size_med={np.median(ps):.0f} min={min(ps)} max={max(ps)}', flush=True)
# sanity: orig candidates on schedule days are inside joint_elig (except none should miss)
miss = sum(1 for t in entry_days if t in cands_joint
           for i in cands_joint[t] if i not in set(pools['joint_elig'][t].tolist()))
print(f'POOL_CHECK orig_candidates_on_sched_days_missing_from_joint_elig={miss}', flush=True)

RUN_DIAG = []
def run_random(tr, reps, seed, kind, poolmap=None):
    """Fixed schedule tr (entry,slot per trade); one random pick per trade from entry-day pool."""
    rng = np.random.default_rng(seed)
    picks = np.empty((reps, len(tr)), dtype=int)
    for c, x in enumerate(tr):
        pool = (poolmap or pools)[kind][x[0]]
        picks[:, c] = pool[rng.integers(0, len(pool), size=reps)]
    gross = np.empty_like(picks, dtype=float); exx = np.empty_like(picks)
    for c, x in enumerate(tr):
        t = x[0]; ii = picks[:, c]; ex = rand_exit(t, ii); exx[:, c] = ex
        gross[:, c] = P_coarse[ex, ii]/P_coarse[t, ii] - 1
    # overlap: random exit >= next entry in same slot
    overlaps = np.zeros(reps, int); next_en = {}
    for c in range(len(tr)-1, -1, -1):
        j = tr[c][5]
        if j in next_en: overlaps += (exx[:, c] >= next_en[j]).astype(int)
        next_en[j] = tr[c][0]
    out = {}
    for cost in (0.0025, 0.005, 0.01):
        cap_slot = np.full((reps, 8), 1.0/8); fracs = []
        for c, x in enumerate(tr):
            t, j = x[0], x[5]; ii = picks[:, c]
            slot_yuan = 100.0*1e4*cap_slot[:, j]
            frac = np.minimum(1.0, 0.02*100.0*AMT[t, ii]/np.where(slot_yuan > 0, slot_yuan, np.inf))
            fracs.append(frac)
            cap_slot[:, j] *= (1-frac) + frac*(1+gross[:, c]-cost)
        out[cost] = cap_slot.sum(axis=1)
        if cost == 0.01:
            fr = np.array(fracs)  # trades x reps
            RUN_DIAG.append((kind, seed, reps, float(fr.mean()),
                             float((fr >= 0.999).mean()), float(fr.sum(axis=0).mean())))
    return out, overlaps

def pct_report(name, rand, strat):
    rand = np.asarray(rand, float)
    if np.isscalar(strat): n_ge = int((rand >= strat).sum()); ss = f"{strat:.4f}"
    else: n_ge = int((rand >= np.asarray(strat)).sum()); ss = "paired"
    n = len(rand); pctile = (n-n_ge)/n*100; p_raw = n_ge/n; p_adj = (n_ge+1)/(n+1)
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
    if np.isscalar(strat):
        ph = [float((rand[:half] < strat).mean()*100), float((rand[half:] < strat).mean()*100)]
    else:
        st = np.asarray(strat)
        ph = [float((rand[:half] < st[:half]).mean()*100), float((rand[half:] < st[half:]).mean()*100)]
    print(f"PCT {name} strat={ss} rand_med={np.median(rand):.4f} p10={np.percentile(rand,10):.4f} "
          f"p90={np.percentile(rand,90):.4f} p99={np.percentile(rand,99):.4f} max={rand.max():.4f} "
          f"n_ge={n_ge}/{n} pctile={pctile:.2f} p_raw={p_raw:.5f} p_adj={p_adj:.5f} mc_se_pp={se_pp:.3f} "
          f"cp95_p=[{p_lo:.5f},{p_hi:.5f}] pctile_halves={ph[0]:.2f}/{ph[1]:.2f}", flush=True)
    if not np.isscalar(strat):
        dlog = np.log(np.asarray(strat, float))-np.log(rand)
        t_mc = float(dlog.mean()/(dlog.std(ddof=1)/math.sqrt(n))) if dlog.std(ddof=1) > 0 else float('nan')
        print(f"DIFF {name} paired_logdiff_strat_minus_rand mean={dlog.mean():.4f} sd={dlog.std(ddof=1):.4f} "
              f"t_mc_descriptive={t_mc:.2f} (MC reps arbitrary, not a significance t)", flush=True)

REPS = 1000
BRES = {}
for kind, seedA, seedB in (('broad', 58070101, 58070102), ('joint_elig', 58070201, 58070202)):
    out, ov = run_random(tr_ms, REPS, seedA, kind)
    print(f"RAND A_fixed_median_{kind} reps={REPS} seed={seedA} "
          f"term_med_cost0.0025={np.median(out[0.0025]):.4f} term_med_cost0.005={np.median(out[0.005]):.4f} "
          f"term_med_cost0.01={np.median(out[0.01]):.4f} overlap_next_entry_same_slot_med={np.median(ov):.0f} max={ov.max()}",
          flush=True)
    for cost in (0.01, 0.005, 0.0025):
        pct_report(f"A_{kind}_cost{cost:.4f}_vs_orig_med30", out[cost], med[('ORIG', cost)])
    alloc = np.random.default_rng(seedB).integers(0, 30, size=REPS)
    counts = np.bincount(alloc, minlength=30)
    print(f"ALLOC B_{kind} seed={seedB} counts_min={counts.min()} counts_med={np.median(counts):.0f} counts_max={counts.max()}",
          flush=True)
    tb = {c: np.empty(REPS) for c in (0.0025, 0.005, 0.01)}; ovb = np.zeros(REPS, int)
    for sd in range(30):
        pos = np.where(alloc == sd)[0]
        if len(pos) == 0: continue
        o, ov2 = run_random(scheds[sd], len(pos), 58071000+sd+(0 if kind == 'broad' else 1000), kind)
        for c in tb: tb[c][pos] = o[c]
        ovb[pos] = ov2
    print(f"RAND B_mixture_{kind} reps={REPS} term_med_cost0.0025={np.median(tb[0.0025]):.4f} "
          f"term_med_cost0.005={np.median(tb[0.005]):.4f} term_med_cost0.01={np.median(tb[0.01]):.4f} "
          f"overlap_next_entry_same_slot_med={np.median(ovb):.0f} max={ovb.max()}", flush=True)
    for cost in (0.01, 0.005, 0.0025):
        pct_report(f"B_{kind}_cost{cost:.4f}_vs_orig_med30", tb[cost], med[('ORIG', cost)])
        pct_report(f"B_{kind}_cost{cost:.4f}_vs_paired", tb[cost],
                   np.array([strat_terms[cost][i] for i in alloc]))
    BRES[kind] = (tb, alloc)
    # descriptive only: where POOL_DEL median sits in this orig (incl-target) random dist @1%
    pct_report(f"B_{kind}_cost0.0100_vs_POOLDEL_med30_descriptive", tb[0.01], med[('POOL_DEL', 0.01)])


# ================= 5817 decomposition (same draws; accounting only) =================
def pctile_of(rand, thr):
    rand = np.asarray(rand, float)
    return float((rand < thr).mean()*100), int((rand >= thr).sum())

# assert reproduce 5812 B percentiles (vs ORIG median, 3 costs, both pools) + POOL_DEL descriptive
EXP5812 = {('broad',0.0025):70.00,('broad',0.005):69.00,('broad',0.01):67.80,
           ('joint_elig',0.0025):72.80,('joint_elig',0.005):72.00,('joint_elig',0.01):70.30}
EXP5812_DEL = {'broad':45.40,'joint_elig':50.30}
for kind in ('broad','joint_elig'):
    tb, alloc = BRES[kind]
    for c in (0.0025,0.005,0.01):
        pc, nge = pctile_of(tb[c], med[('ORIG',c)])
        assert abs(pc-EXP5812[(kind,c)]) < 1e-9, (kind,c,pc)
    pc, nge = pctile_of(tb[0.01], med[('POOL_DEL',0.01)])
    assert abs(pc-EXP5812_DEL[kind]) < 1e-9, (kind,pc)
print('ASSERT5812 B pctiles broad 70.00/69.00/67.80 joint 72.80/72.00/70.30 '
      'pooldel_descriptive_incl 45.40/50.30 reproduce OK', flush=True)

# ---- Decomposition 1: cost tiers. Same picks/gross per rep across costs (run_random).
# Counterfactual matrix P[dist_cost][thr_cost]; step Shapley = avg of two paths.
print('DECOMP1_COST matrix P[rand_dist_cost][strat_thr_cost] B_vs_orig_med30, pp', flush=True)
for kind in ('broad','joint_elig'):
    tb, alloc = BRES[kind]
    P = {}
    for dc in (0.0025,0.005,0.01):
        row = []
        for tc in (0.0025,0.005,0.01):
            pc, nge = pctile_of(tb[dc], med[('ORIG',tc)])
            P[(dc,tc)] = pc; row.append(f'thr@{tc:.4f}={pc:.2f}(nge{nge})')
        print(f'COSTMATRIX {kind} dist@{dc:.4f} rand_med={np.median(tb[dc]):.4f} ' + ' '.join(row), flush=True)
    for c0, c1 in ((0.0025,0.005),(0.005,0.01),(0.0025,0.01)):
        total = P[(c1,c1)]-P[(c0,c0)]
        # path A: threshold first (dist fixed c0), then distribution
        thrA = P[(c0,c1)]-P[(c0,c0)]; distA = P[(c1,c1)]-P[(c0,c1)]
        # path B: distribution first (thr fixed c0), then threshold
        distB = P[(c1,c0)]-P[(c0,c0)]; thrB = P[(c1,c1)]-P[(c1,c0)]
        thrS, distS = (thrA+thrB)/2, (distA+distB)/2
        assert abs(thrS+distS-total) < 1e-9
        print(f'COSTSTEP {kind} {c0:.4f}->{c1:.4f} pctile {P[(c0,c0)]:.2f}->{P[(c1,c1)]:.2f} '
              f'total_pp={total:+.2f} thr_pathA={thrA:+.2f} dist_pathA={distA:+.2f} '
              f'dist_pathB={distB:+.2f} thr_pathB={thrB:+.2f} '
              f'SHAPLEY thr_strat={thrS:+.2f} dist_rand={distS:+.2f} sum={thrS+distS:+.2f}', flush=True)
    # log accounting per tier: strat median vs random median/quantiles, paired mean logdiff
    for c in (0.0025,0.005,0.01):
        lr = np.log(tb[c]); paired = np.array([strat_terms[c][i] for i in alloc])
        print(f'COSTLOG {kind} cost={c:.4f} strat_med={med[("ORIG",c)]:.4f} log_strat={math.log(med[("ORIG",c)]):+.4f} '
              f'rand_med={np.median(tb[c]):.4f} log_rand_med={np.median(lr):+.4f} '
              f'gap_log_med={math.log(med[("ORIG",c)])-np.median(lr):+.4f} '
              f'rand_log_p10={np.percentile(lr,10):+.4f} rand_log_p90={np.percentile(lr,90):+.4f} '
              f'rand_log_iqr={np.percentile(lr,75)-np.percentile(lr,25):.4f} rand_log_sd={lr.std(ddof=1):.4f} '
              f'paired_logdiff_mean={np.mean(np.log(paired)-lr):+.4f}', flush=True)
    for c0, c1 in ((0.0025,0.005),(0.005,0.01),(0.0025,0.01)):
        ds = math.log(med[('ORIG',c1)])-math.log(med[('ORIG',c0)])
        dr = float(np.median(np.log(tb[c1]))-np.median(np.log(tb[c0])))
        dr_mean = float(np.mean(np.log(tb[c1])-np.log(tb[c0])))  # per-rep same draws
        print(f'COSTLOGSTEP {kind} {c0:.4f}->{c1:.4f} dlog_strat_med={ds:+.4f} dlog_rand_med={dr:+.4f} '
              f'dlog_rand_mean_perrep={dr_mean:+.4f} gap_change_med={ds-dr:+.4f} '
              f'exposure_strat={-ds/(c1-c0):.2f} exposure_rand_med={-dr/(c1-c0):.2f} '
              f'exposure_rand_mean={-dr_mean/(c1-c0):.2f}', flush=True)
    # per-rep exposure distribution (same draws): -(log term@1%-log term@0.25%)/0.0075
    expo = -(np.log(tb[0.01])-np.log(tb[0.0025]))/0.0075
    print(f'COSTEXPO {kind} rand_perrep_exposure mean={expo.mean():.2f} med={np.median(expo):.2f} '
          f'p10={np.percentile(expo,10):.2f} p90={np.percentile(expo,90):.2f}', flush=True)
# strat exposure over 30 seeds (same picks across costs, asserted earlier)
sexpo = np.array([-(math.log(strat_terms[0.01][i])-math.log(strat_terms[0.0025][i]))/0.0075
                  for i in range(30)])
sfrac = np.array([x[4] for i in range(30) for x in scheds[i]])
print(f'COSTEXPO strat30 exposure mean={sexpo.mean():.2f} med={np.median(sexpo):.2f} '
      f'min={sexpo.min():.2f} max={sexpo.max():.2f} trades_per_slot_med={np.median(ntr)/8:.2f} '
      f'strat_frac_mean={sfrac.mean():.4f} strat_frac_full_share={(sfrac>=0.999).mean():.4f}', flush=True)
# random frac diagnostics for B orig-incl calls only (seeds 58071000+sd / +1000), rep-weighted
for kind, off in (('broad',0),('joint_elig',1000)):
    rows = [r for r in RUN_DIAG if r[0]==kind and 58071000+off <= r[1] < 58071030+off]
    w = np.array([r[2] for r in rows], float)
    print(f'FRACDIAG B_orig_incl_{kind} calls={len(rows)} reps={int(w.sum())} '
          f'frac_mean={np.average([r[3] for r in rows],weights=w):.4f} '
          f'frac_full_share={np.average([r[4] for r in rows],weights=w):.4f} '
          f'sum_frac_per_rep={np.average([r[5] for r in rows],weights=w):.2f}', flush=True)

# ---- Decomposition 2: orig vs ex-sh605058 @1% B. 2x2x2 counterfactual, same seeds.
# schedules: orig (scheds) / pool-del; pools: incl (5812) / excl target (5807); thr: orig/del median.
scheds_del = {}; strat_terms_del = {}
for sd in range(30):
    eqd, trd = run_cap(sd, cands_del, 0.01)
    scheds_del[sd] = trd; strat_terms_del[sd] = float(eqd[-1])
print(f"SCHED_DEL trades_med={np.median([len(scheds_del[i]) for i in range(30)]):.0f} "
      f"entry_days_med={np.median([len(set(x[0] for x in scheds_del[i])) for i in range(30)]):.0f} "
      f"term_med={np.median(list(strat_terms_del.values())):.4f}", flush=True)
union_days = sorted(set(entry_days) | set(x[0] for sd in range(30) for x in scheds_del[sd]))
pools_incl = {'broad':{},'joint_elig':{}}; pools_excl = {'broad':{},'joint_elig':{}}
for t in union_days:
    broad = main & traded[t] & (Cf[t] >= 3) & ~isST[t] & ~luS[t]
    joint = broad & elig_base[t] & np.isfinite(MCAP[t]) & (MCAP[t] > thr_entry_q20[t]) \
        & (100.0*amt20[t-1] >= 5e7)
    pools_incl['broad'][t] = np.where(broad)[0]
    pools_incl['joint_elig'][t] = np.where(joint)[0]
    pools_excl['broad'][t] = np.array([i for i in pools_incl['broad'][t] if int(i)!=TARGET], dtype=int)
    pools_excl['joint_elig'][t] = np.array([i for i in pools_incl['joint_elig'][t] if int(i)!=TARGET], dtype=int)
for kind in pools_incl:  # overlapping days identical to 5812 pools
    for t in entry_days:
        assert np.array_equal(pools_incl[kind][t], pools[kind][t])
print(f'POOL_UNION entry_days={len(union_days)} orig_days={len(entry_days)} '
      f'target_in_broad_days={sum(1 for t in union_days if TARGET in set(pools_incl["broad"][t].tolist()))} '
      f'target_in_joint_days={sum(1 for t in union_days if TARGET in set(pools_incl["joint_elig"][t].tolist()))}',
      flush=True)

def run_B(sched_map, poolmap, kind, seed_alloc):
    alloc = np.random.default_rng(seed_alloc).integers(0, 30, size=REPS)
    tb = np.empty(REPS)
    for sd in range(30):
        pos = np.where(alloc == sd)[0]
        if len(pos) == 0: continue
        o, _ = run_random(sched_map[sd], len(pos),
                          58071000+sd+(0 if kind=='broad' else 1000), kind, poolmap=poolmap)
        tb[pos] = o[0.01]
    return tb, alloc

EXP5807 = {'broad':41.10,'joint_elig':48.50}
for kind, seedB in (('broad',58070102),('joint_elig',58070202)):
    cells = {}   # (sched,pool) -> rand array @1%
    cells[('orig','incl')] = BRES[kind][0][0.01]
    cells[('orig','excl')], _ = run_B(scheds, pools_excl, kind, seedB)
    cells[('del','incl')], _ = run_B(scheds_del, pools_incl, kind, seedB)
    cells[('del','excl')], alloc_del = run_B(scheds_del, pools_excl, kind, seedB)
    # assert same alloc as 5812 B (same seed) and reproduce 5807 cells
    assert np.array_equal(alloc_del, BRES[kind][1])
    pc_del_excl, _ = pctile_of(cells[('del','excl')], med[('POOL_DEL',0.01)])
    pc_orig_in_excl, _ = pctile_of(cells[('del','excl')], med[('ORIG',0.01)])
    assert abs(pc_del_excl-EXP5807[kind]) < 1e-9, (kind,pc_del_excl)
    assert abs(pc_orig_in_excl-67.10) < 1e-9, (kind,pc_orig_in_excl)
    print(f'ASSERT5807 {kind} del_excl_vs_delthr={pc_del_excl:.2f} origthr_in_del_excl={pc_orig_in_excl:.2f} reproduce OK',
          flush=True)
    P = {}
    for sk in ('orig','del'):
        for pk in ('incl','excl'):
            r = cells[(sk,pk)]
            for tk, thr in (('orig',med[('ORIG',0.01)]),('del',med[('POOL_DEL',0.01)])):
                pc, nge = pctile_of(r, thr); P[(sk,pk,tk)] = pc
            print(f'CELL {kind} sched={sk} pool={pk} rand_med={np.median(r):.4f} '
                  f'p10={np.percentile(r,10):.4f} p90={np.percentile(r,90):.4f} '
                  f'pctile_vs_origthr1.0177={P[(sk,pk,"orig")]:.2f} pctile_vs_delthr0.9544={P[(sk,pk,"del")]:.2f}',
                  flush=True)
    total = P[('del','excl','del')] - P[('orig','incl','orig')]
    # two-path accounting requested: via 5812 incl-pool del descriptive / via 5807 excl-pool orig descriptive
    thr_via_incl = P[('orig','incl','del')] - P[('orig','incl','orig')]
    dist_via_incl = P[('del','excl','del')] - P[('orig','incl','del')]
    dist_via_excl = P[('del','excl','orig')] - P[('orig','incl','orig')]
    thr_via_excl = P[('del','excl','del')] - P[('del','excl','orig')]
    print(f'DECOMP2 {kind} total_pp={total:+.2f} ({P[("orig","incl","orig")]:.2f}->{P[("del","excl","del")]:.2f}) '
          f'via_incl thr={thr_via_incl:+.2f} dist_bundle={dist_via_incl:+.2f} | '
          f'via_excl dist_bundle={dist_via_excl:+.2f} thr={thr_via_excl:+.2f} | '
          f'SHAPLEY2 thr={(thr_via_incl+thr_via_excl)/2:+.2f} dist_bundle={(dist_via_incl+dist_via_excl)/2:+.2f}',
          flush=True)
    # three-factor Shapley over (sched,pool,thr): all 6 orderings, exact sum
    import itertools
    factors = ['sched','pool','thr']
    start = {'sched':'orig','pool':'incl','thr':'orig'}
    end = {'sched':'del','pool':'excl','thr':'del'}
    contrib = {f:[] for f in factors}
    for order in itertools.permutations(factors):
        state = dict(start); prev = P[(state['sched'],state['pool'],state['thr'])]
        for f in order:
            state[f] = end[f]
            cur = P[(state['sched'],state['pool'],state['thr'])]
            contrib[f].append(cur-prev); prev = cur
    sh = {f: float(np.mean(contrib[f])) for f in factors}
    assert abs(sum(sh.values())-total) < 1e-9
    print(f'SHAPLEY3 {kind} thr={sh["thr"]:+.2f} sched={sh["sched"]:+.2f} pool_excl={sh["pool"]:+.2f} '
          f'dist_bundle_sched_plus_pool={sh["sched"]+sh["pool"]:+.2f} sum={sum(sh.values()):+.2f} total={total:+.2f} '
          f'thr_range_across_orders=[{min(contrib["thr"]):+.2f},{max(contrib["thr"]):+.2f}] '
          f'sched_range=[{min(contrib["sched"]):+.2f},{max(contrib["sched"]):+.2f}] '
          f'pool_range=[{min(contrib["pool"]):+.2f},{max(contrib["pool"]):+.2f}]', flush=True)
    # log-median accounting @1%
    print(f'DECOMP2LOG {kind} thr_orig={med[("ORIG",0.01)]:.4f} thr_del={med[("POOL_DEL",0.01)]:.4f} '
          f'dlog_thr={math.log(med[("POOL_DEL",0.01)])-math.log(med[("ORIG",0.01)]):+.4f} '
          f'rand_med_orig_incl={np.median(cells[("orig","incl")]):.4f} '
          f'rand_med_del_excl={np.median(cells[("del","excl")]):.4f} '
          f'dlog_rand_med={math.log(np.median(cells[("del","excl")]))-math.log(np.median(cells[("orig","incl")])):+.4f}',
          flush=True)


# ================= 5822 per-trade composition of random synchronous shift =================
# Question: 5817 cost-tier percentile barely moves because random median shifts down with
# strategy. Decompose that shift per trade: trade-count distribution, turnover
# (trades/year, holding days), analytic log decline = per-trade cost increment x trades
# per slot, vs actual; strategy 322-pool same-caliber contrast. Report only, no filter.
# Exposure identity (frac held fixed): Term(c)=sum_j (1/8) prod_k fac_eff,k(c),
# fac_eff=(1-f)+f*(1+gross-c); E(c)=-dlogTerm/dc=sum_j w_j sum_k f_k/fac_eff,k,
# w_j=slot terminal weight. Naive benchmark E0=N/8 (f=fac=1, equal slot weights).
# Log decline c0->c1 = integral E dc; checked by midpoint/trapezoid vs actual finite diff.

# ---- assert reproduce 5817 anchors (net percentile decline, ~90% offset, log declines) ----
EXP5817 = {'broad': dict(total=-2.20, thr=-31.80, dist=+29.60, dlog_rand_med=-0.1010),
           'joint_elig': dict(total=-2.50, thr=-28.15, dist=+25.65, dlog_rand_med=-0.1022)}
for kind in ('broad', 'joint_elig'):
    tb, alloc = BRES[kind]
    P = {(dc, tc): pctile_of(tb[dc], med[('ORIG', tc)])[0]
         for dc in (0.0025, 0.01) for tc in (0.0025, 0.01)}
    total = P[(0.01, 0.01)] - P[(0.0025, 0.0025)]
    thrS = ((P[(0.0025, 0.01)] - P[(0.0025, 0.0025)]) + (P[(0.01, 0.01)] - P[(0.01, 0.0025)])) / 2
    distS = ((P[(0.01, 0.01)] - P[(0.0025, 0.01)]) + (P[(0.01, 0.0025)] - P[(0.0025, 0.0025)])) / 2
    dlog_rand = float(np.median(np.log(tb[0.01])) - np.median(np.log(tb[0.0025])))
    ex = EXP5817[kind]
    assert abs(total - ex['total']) < 1e-9 and abs(thrS - ex['thr']) < 1e-9 and abs(distS - ex['dist']) < 1e-9
    assert abs(round(dlog_rand, 4) - ex['dlog_rand_med']) < 5e-5
    print(f'ASSERT5817 {kind} pctile_net_pp={total:+.2f} shapley_thr={thrS:+.2f} shapley_dist={distS:+.2f} '
          f'offset_share={distS/abs(thrS):.4f} dlog_rand_med={dlog_rand:+.4f} reproduce OK', flush=True)
dlog_strat_med = math.log(med[('ORIG', 0.01)]) - math.log(med[('ORIG', 0.0025)])
assert abs(round(dlog_strat_med, 4) - (-0.1131)) < 5e-5
print(f'ASSERT5817 strat dlog_med_0.0025->0.01={dlog_strat_med:+.4f} exposure_med={-dlog_strat_med/0.0075:.2f} reproduce OK',
      flush=True)

# ---- trade-count distribution + turnover: strategy schedules ----
from collections import Counter as _Counter
sched_n = np.array([len(scheds[i]) for i in range(30)])
print(f'COUNT5822 strat30_sched trades_counter={dict(sorted(_Counter(sched_n.tolist()).items()))} '
      f'mean={sched_n.mean():.3f} med={np.median(sched_n):.0f} pool_candidates=322 entry_days_pool=197 '
      f'executed_share_of_pool_med={np.median(sched_n)/322:.4f} A_fixed_median_sched_n={len(tr_ms)}', flush=True)
slot_counts = []; holds = []; gaps = []; spans = []; ent_days_n = []
for sd in range(30):
    tr = scheds[sd]
    ent_days_n.append(len(set(x[0] for x in tr)))
    spans.append(max(x[0] for x in tr) - min(x[0] for x in tr) + 1)
    for j in range(8):
        tj = sorted([x for x in tr if x[5] == j])
        slot_counts.append(len(tj))
        holds += [x[3] - x[0] for x in tj]
        gaps += [tj[k+1][0] - tj[k][3] for k in range(len(tj)-1)]
slot_counts = np.array(slot_counts, float); holds = np.array(holds, float); gaps = np.array(gaps, float)
win_days = e - s + 1; win_years = win_days / 252.0
span_med = float(np.median(spans)); span_years = span_med / 252.0
print(f'TURN5822 strat window_days={win_days} window_years252={win_years:.3f} '
      f'trades_per_year_fullwin_med={np.median(sched_n)/win_years:.2f} per_slot_per_year_fullwin={np.median(sched_n)/win_years/8:.3f} '
      f'active_span_days_med={span_med:.0f} active_years252={span_years:.3f} '
      f'trades_per_year_active_med={np.median(sched_n)/span_years:.2f} per_slot_per_year_active={np.median(sched_n)/span_years/8:.3f} '
      f'entry_days_med={np.median(ent_days_n):.0f} trades_per_entry_day_med={np.median(sched_n)/np.median(ent_days_n):.3f}',
      flush=True)
print(f'TURN5822 strat per_slot_count min={slot_counts.min():.0f} med={np.median(slot_counts):.1f} '
      f'mean={slot_counts.mean():.3f} max={slot_counts.max():.0f} counter={dict(sorted(_Counter(slot_counts.astype(int).tolist()).items()))}',
      flush=True)
print(f'HOLD5822 strat hold_days(exit-entry) mean={holds.mean():.3f} med={np.median(holds):.0f} '
      f'p90={np.percentile(holds,90):.0f} max={holds.max():.0f} share_gt10={(holds>10).mean():.4f} '
      f'share_eq10={(holds==10).mean():.4f} gap_next_entry_minus_exit mean={gaps.mean():.2f} med={np.median(gaps):.0f} '
      f'share_gap_le0={(gaps<=0).mean():.4f}', flush=True)
first_en = min(x[0] for x in tr_ms); last_en = max(x[0] for x in tr_ms)
dh_active = dh[first_en-s:last_en-s+1]
print(f'HOLD5822 median_sched daily_hold_fullwin_mean={dh.mean():.3f} daily_hold_active_mean={dh_active.mean():.3f} '
      f'max={dh.max()} slot_occupancy_active={dh_active.mean()/8:.4f} slot_occupancy_fullwin={dh.mean()/8:.4f}',
      flush=True)

# ---- random detail replication (same RNG/picks as run_random; terminals asserted vs BRES) ----
COSTS4 = (0.0025, 0.005, 0.00625, 0.01)
def run_random_detail(tr, reps, seed, kind):
    rng = np.random.default_rng(seed)
    picks = np.empty((reps, len(tr)), dtype=int)
    for c, x in enumerate(tr):
        pool = pools[kind][x[0]]
        picks[:, c] = pool[rng.integers(0, len(pool), size=reps)]
    gross = np.empty_like(picks, dtype=float); exx = np.empty_like(picks)
    for c, x in enumerate(tr):
        t = x[0]; ii = picks[:, c]; ex = rand_exit(t, ii); exx[:, c] = ex
        gross[:, c] = P_coarse[ex, ii]/P_coarse[t, ii] - 1
    frac_by = {}; term_by = {}
    for cost in COSTS4:
        cap_slot = np.full((reps, 8), 1.0/8); fracs = []
        for c, x in enumerate(tr):
            t, j = x[0], x[5]; ii = picks[:, c]
            slot_yuan = 100.0*1e4*cap_slot[:, j]
            frac = np.minimum(1.0, 0.02*100.0*AMT[t, ii]/np.where(slot_yuan > 0, slot_yuan, np.inf))
            fracs.append(frac)
            cap_slot[:, j] *= (1-frac) + frac*(1+gross[:, c]-cost)
        frac_by[cost] = np.array(fracs).T  # reps x trades
        term_by[cost] = cap_slot.sum(axis=1)
    return gross, exx, frac_by, term_by

def expo_stats(gross, frac, slot, cost):
    """gross/frac: R x n. Returns per-rep exposure E and composition factors."""
    fac = (1-frac) + frac*(1+gross-cost)
    sens = frac/fac
    R, n = gross.shape
    cap_slot = np.full((R, 8), 1.0/8)
    for c in range(n):
        cap_slot[:, slot[c]] *= fac[:, c]
    term = cap_slot.sum(axis=1); w = cap_slot/term[:, None]
    S = np.zeros((R, 8))
    for c in range(n):
        S[:, slot[c]] += sens[:, c]
    E = (w*S).sum(axis=1)
    base = n/8.0
    A_fac = S.mean(axis=1)/base          # mean per-trade sensitivity f/fac
    B_fac = E/S.mean(axis=1)             # slot-weighting factor (w vs 1/8)
    return dict(E=E, base=base, A=A_fac, B=B_fac, term=term, w=w, S=S, fac=fac, sens=sens)

def q(x):
    x = np.asarray(x, float)
    return (f'mean={x.mean():.4f} med={np.median(x):.4f} p10={np.percentile(x,10):.4f} '
            f'p90={np.percentile(x,90):.4f} iqr={np.percentile(x,75)-np.percentile(x,25):.4f}')

# strategy exposure per seed (frac from 1% trades; all full, asserted)
strat_E = {c: [] for c in COSTS4}; strat_A = []; strat_B = []; strat_wmax = []; strat_hhi = []
strat_gross_all = []; strat_sens_all = []; strat_fac_all = []; strat_w_all = []
for sd in range(30):
    tr = scheds[sd]
    gross = np.array([[P_coarse[x[3], x[1]]/P_coarse[x[0], x[1]] - 1 for x in tr]])
    frac = np.array([[x[4] for x in tr]]); slot = np.array([x[5] for x in tr])
    assert (frac >= 0.999).all()
    for c in COSTS4:
        st = expo_stats(gross, frac, slot, c)
        strat_E[c].append(st['E'][0])
        if c in strat_terms:
            assert abs(st['term'][0] - strat_terms[c][sd]) < 1e-12
        if c == 0.00625:
            strat_A.append(st['A'][0]); strat_B.append(st['B'][0])
            strat_wmax.append(st['w'][0].max()); strat_hhi.append((st['w'][0]**2).sum())
            strat_gross_all += gross[0].tolist(); strat_sens_all += st['sens'][0].tolist()
            strat_fac_all += st['fac'][0].tolist(); strat_w_all.append(st['w'][0])
for c in COSTS4:
    strat_E[c] = np.array(strat_E[c])
decl_strat_seed = np.array([math.log(strat_terms[0.01][i]) - math.log(strat_terms[0.0025][i]) for i in range(30)])
pred_mid_strat = -strat_E[0.00625]*0.0075
pred_trap_strat = -(strat_E[0.0025]+strat_E[0.01])/2*0.0075
print(f'EXPO5822 strat30 E@mid0.00625 {q(strat_E[0.00625])} base_Nover8_med={np.median(sched_n)/8:.3f} '
      f'A_sens_factor {q(strat_A)} B_slotweight_factor {q(strat_B)}', flush=True)
print(f'EXPOCHECK5822 strat30 actual_dlog {q(decl_strat_seed)} pred_midpoint {q(pred_mid_strat)} '
      f'mean_abs_err_mid={np.abs(pred_mid_strat-decl_strat_seed).mean():.6f} '
      f'pred_trapezoid_mean={pred_trap_strat.mean():.4f} mean_abs_err_trap={np.abs(pred_trap_strat-decl_strat_seed).mean():.6f}',
      flush=True)
sg = np.array(strat_gross_all); ssens = np.array(strat_sens_all); sfac = np.array(strat_fac_all)
print(f'PERTRADE5822 strat pooled_trades30seed n={len(sg)} gross_mean={sg.mean():.4f} gross_med={np.median(sg):.4f} '
      f'share_gross_pos={(sg>0).mean():.4f} fac_mid_mean={sfac.mean():.4f} sens_f_over_fac_mean={ssens.mean():.4f} '
      f'sens_med={np.median(ssens):.4f} slot_wmax_med={np.median(strat_wmax):.4f} slot_hhi_med={np.median(strat_hhi):.4f} '
      f'(equal-weight hhi=0.1250)', flush=True)

slot_n_by_idx = np.array([[sum(1 for x in scheds[sd] if x[5]==j) for j in range(8)] for sd in range(30)], float)
strat_w_arr = np.array(strat_w_all)
print(f'SLOT5822 strat slot_n_by_idx_mean=' + '/'.join(f'{v:.2f}' for v in slot_n_by_idx.mean(axis=0)) +
      f' slot_w_mid_mean30=' + '/'.join(f'{v:.4f}' for v in strat_w_arr.mean(axis=0)) +
      f' slot_w_mid_med30=' + '/'.join(f'{v:.4f}' for v in np.median(strat_w_arr,axis=0)) +
      f' corr_slotn_slotw_pooled={np.corrcoef(slot_n_by_idx.ravel(), strat_w_arr.ravel())[0,1]:.4f}', flush=True)
# random B detail per pool
for kind in ('broad', 'joint_elig'):
    tb, alloc = BRES[kind]
    n_rep = np.array([len(scheds[i]) for i in alloc])
    print(f'COUNT5822 B_{kind} reps=1000 trades_counter={dict(sorted(_Counter(n_rep.tolist()).items()))} '
          f'mean={n_rep.mean():.3f} med={np.median(n_rep):.0f} base_Nover8_mean={n_rep.mean()/8:.4f}', flush=True)
    E_by = {c: np.empty(REPS) for c in COSTS4}
    A_rep = np.empty(REPS); B_rep = np.empty(REPS); wmax_rep = np.empty(REPS); hhi_rep = np.empty(REPS)
    hold_mean_rep = np.empty(REPS); hold_gt10_rep = np.empty(REPS); overlap_rep = np.zeros(REPS, int)
    gross_sum = 0.0; gross_pos = 0; sens_sum = 0.0; fac_sum = 0.0; trade_total = 0
    gross_med_rep = np.empty(REPS); w_sum = np.zeros(8)
    for sd in range(30):
        pos = np.where(alloc == sd)[0]
        if len(pos) == 0:
            continue
        tr = scheds[sd]; slot = np.array([x[5] for x in tr]); en = np.array([x[0] for x in tr])
        gross, exx, frac_by, term_by = run_random_detail(
            tr, len(pos), 58071000+sd+(0 if kind == 'broad' else 1000), kind)
        for c in (0.0025, 0.005, 0.01):
            assert np.allclose(term_by[c], tb[c][pos], rtol=0, atol=1e-12), (kind, sd, c)
        for c in COSTS4:
            st = expo_stats(gross, frac_by[c], slot, c)
            E_by[c][pos] = st['E']
            if c == 0.00625:
                A_rep[pos] = st['A']; B_rep[pos] = st['B']
                wmax_rep[pos] = st['w'].max(axis=1); hhi_rep[pos] = (st['w']**2).sum(axis=1)
                sens_sum += float(st['sens'].sum()); fac_sum += float(st['fac'].sum()); w_sum += st['w'].sum(axis=0)
        hold = exx - en[None, :]
        hold_mean_rep[pos] = hold.mean(axis=1); hold_gt10_rep[pos] = (hold > 10).mean(axis=1)
        next_en = {}
        ov = np.zeros(len(pos), int)
        for c in range(len(tr)-1, -1, -1):
            j = tr[c][5]
            if j in next_en:
                ov += (exx[:, c] >= next_en[j]).astype(int)
            next_en[j] = tr[c][0]
        overlap_rep[pos] = ov
        gross_sum += float(gross.sum()); gross_pos += int((gross > 0).sum())
        trade_total += gross.size; gross_med_rep[pos] = np.median(gross, axis=1)
    decl_rep = np.log(tb[0.01]) - np.log(tb[0.0025])
    pred_mid = -E_by[0.00625]*0.0075
    pred_trap = -(E_by[0.0025]+E_by[0.01])/2*0.0075
    print(f'EXPO5822 B_{kind} E@mid0.00625 {q(E_by[0.00625])} A_sens_factor {q(A_rep)} B_slotweight_factor {q(B_rep)}',
          flush=True)
    print(f'EXPOCHECK5822 B_{kind} actual_dlog_perrep {q(decl_rep)} pred_midpoint {q(pred_mid)} '
          f'mean_abs_err_mid={np.abs(pred_mid-decl_rep).mean():.6f} pred_trapezoid_mean={pred_trap.mean():.4f} '
          f'mean_abs_err_trap={np.abs(pred_trap-decl_rep).mean():.6f}', flush=True)
    print(f'PERTRADE5822 B_{kind} pooled_rep_trades={trade_total} gross_mean={gross_sum/trade_total:.4f} '
          f'gross_med_of_rep_meds={np.median(gross_med_rep):.4f} share_gross_pos={gross_pos/trade_total:.4f} '
          f'fac_mid_mean={fac_sum/trade_total:.4f} sens_f_over_fac_mean={sens_sum/trade_total:.4f} '
          f'slot_wmax_med={np.median(wmax_rep):.4f} slot_hhi_med={np.median(hhi_rep):.4f}', flush=True)
    print(f'HOLD5822 B_{kind} hold_days_rep_mean {q(hold_mean_rep)} share_gt10_rep_mean={hold_gt10_rep.mean():.4f} '
          f'overlap_next_entry_same_slot med={np.median(overlap_rep):.0f} mean={overlap_rep.mean():.2f} max={overlap_rep.max()}',
          flush=True)
    print(f'SLOT5822 B_{kind} slot_w_mid_mean=' + '/'.join(f'{v:.4f}' for v in w_sum/REPS) +
          f' (equal=0.1250; slot_n_by_idx same schedules as strat)', flush=True)
    # count-only vs actual exposure dispersion; E by N
    for nn in sorted(set(n_rep.tolist())):
        m = n_rep == nn
        print(f'COUNTEXPO5822 B_{kind} N={nn} reps={int(m.sum())} base_Nover8={nn/8:.3f} '
              f'E_mid_mean={E_by[0.00625][m].mean():.4f} E_mid_med={np.median(E_by[0.00625][m]):.4f} '
              f'dlog_mean={decl_rep[m].mean():.4f}', flush=True)
    print(f'COUNTEXPO5822 B_{kind} count_only_E_range_width={(n_rep.max()-n_rep.min())/8:.4f} '
          f'actual_E_iqr={np.percentile(E_by[0.00625],75)-np.percentile(E_by[0.00625],25):.4f} '
          f'corr_E_logterm_mid={np.corrcoef(E_by[0.00625], np.log(tb[0.005]))[0,1]:.4f}', flush=True)
    # analytic step table: naive per-trade increment x trades-per-slot vs actual
    for c0, c1 in ((0.0025, 0.005), (0.005, 0.01), (0.0025, 0.01)):
        dc = c1 - c0
        naive = -dc*n_rep.mean()/8
        actual_mean = float(np.mean(np.log(tb[c1]) - np.log(tb[c0])))
        actual_med = float(np.median(np.log(tb[c1])) - np.median(np.log(tb[c0])))
        print(f'ANALYTIC5822 B_{kind} {c0:.4f}->{c1:.4f} dc={dc:.4f} naive_dlog=-dc*Nmean/8={naive:+.4f} '
              f'actual_mean_perrep={actual_mean:+.4f} ratio_mean={actual_mean/naive:.4f} '
              f'actual_med={actual_med:+.4f} ratio_med={actual_med/naive:.4f} residual_mean={actual_mean-naive:+.4f}',
              flush=True)

# strategy analytic step table + 322-pool contrast (same caliber)
for c0, c1 in ((0.0025, 0.005), (0.005, 0.01), (0.0025, 0.01)):
    dc = c1 - c0
    naive_exec = -dc*sched_n.mean()/8
    naive_pool322 = -dc*322/8
    actual_med = math.log(med[('ORIG', c1)]) - math.log(med[('ORIG', c0)])
    actual_mean30 = float(np.mean([math.log(strat_terms[c1][i]) - math.log(strat_terms[c0][i]) for i in range(30)]))
    print(f'ANALYTIC5822 strat {c0:.4f}->{c1:.4f} dc={dc:.4f} naive_executed_Nmean/8={naive_exec:+.4f} '
          f'actual_med={actual_med:+.4f} ratio_med={actual_med/naive_exec:.4f} actual_mean30={actual_mean30:+.4f} '
          f'ratio_mean30={actual_mean30/naive_exec:.4f} naive_if_322pool_all_executed={naive_pool322:+.4f} '
          f'ratio_actual_med_to_322naive={actual_med/naive_pool322:.4f}', flush=True)
print(f'ANNUAL5822 dc_total=0.0075 naive_annual_log_drag_increment_fullwin='
      f'{0.0075*np.median(sched_n)/win_years/8:.4f}/yr active={0.0075*np.median(sched_n)/span_years/8:.4f}/yr '
      f'strat_actual_dlog_med_annualised_fullwin={-dlog_strat_med/win_years:.4f}/yr '
      f'active={-dlog_strat_med/span_years:.4f}/yr (annualisation descriptive; trades only in active span)',
      flush=True)
print('NOTE5822 composition accounting only (same seeds/draws as 5817, detail terminals asserted equal); '
      'exposure identity holds frac fixed (frac~1 both sides); naive N/8 benchmark is analytic, '
      'residual = per-trade sensitivity f/fac and slot-weight concentration; no filter, no threshold scan')


# ================= 5827 B-factor per-slot composition =================
# B = E / mean_j S_j, E = sum_j w_j S_j, S_j = sum_{k in slot j} f_k/fac_eff,k (cost mid 0.625%),
# w_j = cap_j / sum cap, cap_j = (1/8) prod_k fac_eff,k.
# Per-slot B-1 contribution: (w_j - 1/8) * S_j / mean_j S_j ; sums exactly to B-1 per rep/seed.
# Per-slot E contribution w_j*S_j sums to E; log-decline contribution approx -0.0075*w_j*S_j (midpoint).
# Weight source checks: (i) slot definition = engine free-list ascending priority (reconstructed+asserted);
# (ii) entry timing per slot; (iii) weight formula identity + logprod = n_j * mean log fac,
# split into gross-only logprod (c=0) minus cumulative cost drag. Report only, no filter.
CMID = 0.00625

def slot_arrays(gross, frac, slot):
    """gross/frac: R x n (one schedule). Returns per-rep slot arrays R x 8."""
    fac = (1-frac) + frac*(1+gross-CMID)
    fac0 = (1-frac) + frac*(1+gross)          # gross-only (c=0), same frac path approx
    sens = frac/fac
    R, n = gross.shape
    nj = np.zeros((R, 8)); Sj = np.zeros((R, 8)); logp = np.zeros((R, 8)); logp0 = np.zeros((R, 8))
    gsum = np.zeros((R, 8)); gpos = np.zeros((R, 8))
    for c in range(n):
        j = slot[c]
        nj[:, j] += 1; Sj[:, j] += sens[:, c]
        logp[:, j] += np.log(fac[:, c]); logp0[:, j] += np.log(fac0[:, c])
        gsum[:, j] += gross[:, c]; gpos[:, j] += (gross[:, c] > 0)
    cap = np.exp(logp)/8.0; term = cap.sum(axis=1); w = cap/term[:, None]
    # identity check vs expo_stats terminal/weights
    st = expo_stats(gross, frac, slot, CMID)
    assert np.allclose(term, st['term'], rtol=0, atol=1e-12)
    assert np.allclose(w, st['w'], rtol=0, atol=1e-12)
    assert np.allclose(Sj, st['S'], rtol=0, atol=1e-12)
    E = (w*Sj).sum(axis=1); meanS = Sj.mean(axis=1); B = E/meanS
    return dict(n=nj, S=Sj, w=w, logp=logp, logp0=logp0, gsum=gsum, gpos=gpos,
                E=E, meanS=meanS, B=B, term=term)

SIDES = {}
# --- strategy side: 30 seeds ---
acc = None
for sd in range(30):
    tr = scheds[sd]
    gross = np.array([[P_coarse[x[3], x[1]]/P_coarse[x[0], x[1]] - 1 for x in tr]])
    frac = np.array([[x[4] for x in tr]]); slot = np.array([x[5] for x in tr])
    sa = slot_arrays(gross, frac, slot)
    if acc is None:
        acc = {k: [v] for k, v in sa.items()}
    else:
        for k, v in sa.items(): acc[k].append(v)
SIDES['strat30'] = {k: (np.concatenate(v) if v[0].ndim == 1 else np.vstack(v)) for k, v in acc.items()}
# --- random B sides: 1000 reps each, same draws as 5822 (terminals asserted vs BRES) ---
for kind in ('broad', 'joint_elig'):
    tb, alloc = BRES[kind]
    R = REPS
    store = {k: np.zeros((R, 8)) for k in ('n', 'S', 'w', 'logp', 'logp0', 'gsum', 'gpos')}
    for k in ('E', 'meanS', 'B', 'term'): store[k] = np.zeros(R)
    for sd in range(30):
        pos = np.where(alloc == sd)[0]
        if len(pos) == 0: continue
        tr = scheds[sd]; slot = np.array([x[5] for x in tr])
        gross, exx, frac_by, term_by = run_random_detail(
            tr, len(pos), 58071000+sd+(0 if kind == 'broad' else 1000), kind)
        for c in (0.0025, 0.005, 0.01):
            assert np.allclose(term_by[c], tb[c][pos], rtol=0, atol=1e-12), (kind, sd, c)
        sa = slot_arrays(gross, frac_by[CMID], slot)
        for k in store: store[k][pos] = sa[k]
    SIDES['B_' + kind] = store

# ---- assert reproduce 5822 key numbers ----
EXP5822 = {
 'strat30': dict(Bmean=1.0497, Bmed=1.0591, Emean=14.9129, Emed=15.0856,
                 w=[0.1658, 0.1499, 0.0870, 0.1092, 0.1276, 0.1291, 0.0987, 0.1327]),
 'B_broad': dict(Bmean=0.9602, Bmed=0.9541, Emean=13.7097, Emed=13.6066,
                 w=[0.1203, 0.1087, 0.1176, 0.1266, 0.1262, 0.1404, 0.1298, 0.1304]),
 'B_joint_elig': dict(Bmean=0.9549, Bmed=0.9493, Emean=13.6574, Emed=13.5754,
                 w=[0.1197, 0.1089, 0.1156, 0.1229, 0.1260, 0.1443, 0.1309, 0.1317]),
}
EXP_N = [29.00, 24.00, 20.00, 14.70, 10.00, 7.00, 5.00, 4.00]
for side, d in SIDES.items():
    ex = EXP5822[side]
    assert abs(d['B'].mean() - ex['Bmean']) < 6e-5, (side, d['B'].mean())
    assert abs(np.median(d['B']) - ex['Bmed']) < 6e-5, (side, np.median(d['B']))
    assert abs(d['E'].mean() - ex['Emean']) < 6e-5, (side, d['E'].mean())
    assert abs(np.median(d['E']) - ex['Emed']) < 6e-5, (side, np.median(d['E']))
    assert np.allclose(d['w'].mean(axis=0), ex['w'], rtol=0, atol=6e-5), (side, d['w'].mean(axis=0))
    # slot trade counts: strat exact means; random = same schedules weighted by alloc (slot3 ~14.7)
    print(f"ASSERT5822 {side} B_mean={d['B'].mean():.4f} B_med={np.median(d['B']):.4f} "
          f"E_mean={d['E'].mean():.4f} E_med={np.median(d['E']):.4f} "
          f"slot_n_mean=" + '/'.join(f"{v:.2f}" for v in d['n'].mean(axis=0)) +
          f" slot_w_mean=" + '/'.join(f"{v:.4f}" for v in d['w'].mean(axis=0)) + " reproduce OK", flush=True)
assert np.allclose(SIDES['strat30']['n'].mean(axis=0), EXP_N, rtol=0, atol=1e-9)
# pooled corr slot n vs w strat (5822: +0.4298)
_c = np.corrcoef(SIDES['strat30']['n'].ravel(), SIDES['strat30']['w'].ravel())[0, 1]
assert abs(_c - 0.4298) < 6e-5, _c
print(f'ASSERT5822 strat corr_slotn_slotw_pooled={_c:.4f} reproduce OK', flush=True)

# ---- per-slot table ----
for side, d in SIDES.items():
    R = len(d['E'])
    contribE = d['w']*d['S']                                   # R x 8, sums to E
    contribB = (d['w'] - 1/8)*d['S']/d['meanS'][:, None]      # sums to B-1
    equalE = d['S']/8.0
    assert np.allclose(contribE.sum(axis=1), d['E'], rtol=0, atol=1e-10)
    assert np.allclose(contribB.sum(axis=1), d['B']-1, rtol=0, atol=1e-10)
    assert np.allclose(d['w'].sum(axis=1), 1.0, rtol=0, atol=1e-12)
    print(f"SLOT5827_HEAD {side} R={R} B_mean={d['B'].mean():.4f} Bminus1_mean={d['B'].mean()-1:+.4f} "
          f"E_mean={d['E'].mean():.4f} meanS_mean={d['meanS'].mean():.4f} "
          f"sum_contribE_mean={contribE.mean(axis=0).sum():.4f} sum_contribB_mean={contribB.mean(axis=0).sum():+.4f}",
          flush=True)
    for j in range(8):
        nj = d['n'][:, j]
        print(f"SLOT5827 {side} slot={j} n_mean={nj.mean():.2f} n_min={nj.min():.0f} n_max={nj.max():.0f} "
              f"n_share={nj.mean()/d['n'].sum(axis=1).mean():.4f} "
              f"S_mean={d['S'][:, j].mean():.4f} S_per_trade={(d['S'][:, j].sum()/nj.sum()):.4f} "
              f"w_mean={d['w'][:, j].mean():.4f} w_med={np.median(d['w'][:, j]):.4f} "
              f"w_p10={np.percentile(d['w'][:, j], 10):.4f} w_p90={np.percentile(d['w'][:, j], 90):.4f} "
              f"contribE_mean={contribE[:, j].mean():.4f} contribE_share={contribE[:, j].mean()/d['E'].mean():.4f} "
              f"equalw_contribE_mean={equalE[:, j].mean():.4f} excessE_mean={(contribE[:, j]-equalE[:, j]).mean():+.4f} "
              f"contribBminus1_mean={contribB[:, j].mean():+.4f} contribBminus1_med={np.median(contribB[:, j]):+.4f} "
              f"dlog_contrib_mid={-0.0075*contribE[:, j].mean():+.4f}", flush=True)
    for label, js in (('slots01_highn', [0, 1]), ('slots23', [2, 3]), ('slots47_lown', [4, 5, 6, 7])):
        print(f"SLOT5827_GROUP {side} {label} n_mean={d['n'][:, js].sum(axis=1).mean():.2f} "
              f"n_share={d['n'][:, js].sum(axis=1).mean()/d['n'].sum(axis=1).mean():.4f} "
              f"w_mean_sum={d['w'][:, js].sum(axis=1).mean():.4f} (equal={len(js)/8:.4f}) "
              f"contribE_mean={contribE[:, js].sum(axis=1).mean():.4f} "
              f"contribE_share={contribE[:, js].sum(axis=1).mean()/d['E'].mean():.4f} "
              f"contribBminus1_mean={contribB[:, js].sum(axis=1).mean():+.4f} "
              f"dlog_contrib_mid={-0.0075*contribE[:, js].sum(axis=1).mean():+.4f}", flush=True)
    # 8-point slot-mean correlations (descriptive, 8 points only)
    nm, wm = d['n'].mean(axis=0), d['w'].mean(axis=0)
    print(f"SLOT5827_CORR8 {side} corr_nmean_wmean={np.corrcoef(nm, wm)[0, 1]:+.4f} "
          f"corr_nmean_contribBmean={np.corrcoef(nm, contribB.mean(axis=0))[0, 1]:+.4f} "
          f"corr_pooled_n_w={np.corrcoef(d['n'].ravel(), d['w'].ravel())[0, 1]:+.4f} (8 slot means / pooled, descriptive)",
          flush=True)

# ---- weight source (iii): formula identity + logprod decomposition ----
for side, d in SIDES.items():
    # w_j = exp(logp_j)/sum_k exp(logp_k) exactly (cap=(1/8)exp(logp)); log(8 w_j)=logp_j-log term
    w_id = np.exp(d['logp'])/np.exp(d['logp']).sum(axis=1, keepdims=True)
    err = float(np.abs(w_id - d['w']).max())
    assert err < 1e-12
    print(f"WFORM5827 {side} identity w_j=exp(sum_logfac_j)/sum_k_exp(sum_logfac_k) max_err={err:.2e} "
          f"mean_log_term_mid={np.log(d['term']).mean():+.4f}", flush=True)
    for j in range(8):
        nj_tot = d['n'][:, j].sum()
        print(f"WFORM5827 {side} slot={j} n_mean={d['n'][:, j].mean():.2f} "
              f"logprod_mean={d['logp'][:, j].mean():+.4f} logprod_med={np.median(d['logp'][:, j]):+.4f} "
              f"per_trade_logfac_pooled={d['logp'][:, j].sum()/nj_tot:+.5f} "
              f"grossonly_logprod_mean={d['logp0'][:, j].mean():+.4f} "
              f"per_trade_grossonly_logfac_pooled={d['logp0'][:, j].sum()/nj_tot:+.5f} "
              f"cost_drag_logprod_mean={(d['logp'][:, j]-d['logp0'][:, j]).mean():+.4f} "
              f"cost_drag_per_trade_pooled={(d['logp'][:, j]-d['logp0'][:, j]).sum()/nj_tot:+.5f} "
              f"gross_mean_pooled={d['gsum'][:, j].sum()/nj_tot:+.4f} "
              f"share_gross_pos_pooled={d['gpos'][:, j].sum()/nj_tot:.4f} "
              f"mean_log8w={np.log(8*d['w'][:, j]).mean():+.4f} w_mean={d['w'][:, j].mean():.4f}", flush=True)
    # counterfactual accounting: equal per-trade logfac (=overall pooled) -> logprod_cf = n_j * gbar
    gbar = float(d['logp'].sum()/d['n'].sum())
    logp_cf = d['n']*gbar
    w_cf = np.exp(logp_cf)/np.exp(logp_cf).sum(axis=1, keepdims=True)
    B_cf = ((w_cf*d['S']).sum(axis=1))/d['meanS']
    print(f"WCF5827 {side} pooled_per_trade_logfac_allslots={gbar:+.5f} "
          f"if_same_pertrade_logfac_all_slots w_cf_mean=" + '/'.join(f"{v:.4f}" for v in w_cf.mean(axis=0)) +
          f" B_cf_mean={B_cf.mean():.4f} (actual B_mean={d['B'].mean():.4f}; accounting counterfactual, S held actual)",
          flush=True)

# ---- weight source (i)+(ii): slot definition & entry timing, reconstructed from 30 schedules ----
# Engine (run_cap): each day exits first, then free=[j ascending if empty], cl=candidates not held,
# pick = rng.choice(cl, len(free), replace=False) if len(cl)>len(free) else cl; zip(free, pick).
# Hence chosen slots on a day = lowest len(chosen) free slots; len(chosen)=min(len(free), len(cl)).
viol_slot = viol_count = entry_days_checked = 0
mono_seeds = 0; first_day_slots = []
per_slot_first = {j: [] for j in range(8)}; per_slot_entry_rel = {j: [] for j in range(8)}
per_slot_cand = {j: [] for j in range(8)}; per_slot_cl = {j: [] for j in range(8)}
per_slot_free = {j: [] for j in range(8)}; per_slot_gap = {j: [] for j in range(8)}
per_slot_year = {j: [] for j in range(8)}
for sd in range(30):
    tr = sorted(scheds[sd])  # by entry, slot
    nj = [sum(1 for x in tr if x[5] == j) for j in range(8)]
    if all(nj[j] >= nj[j+1] for j in range(7)): mono_seeds += 1
    first_t = min(x[0] for x in tr)
    first_day_slots.append(tuple(sorted(x[5] for x in tr if x[0] == first_t)))
    by_day = {}
    for x in tr: by_day.setdefault(x[0], []).append(x)
    for t in sorted(by_day):
        held = [x for x in tr if x[0] < t < x[3]]          # still holding at entry time (exit day = free)
        held_slots = set(x[5] for x in held); held_stocks = set(x[1] for x in held)
        free = [j for j in range(8) if j not in held_slots]
        cl = [i for i in cands_joint[t] if int(i) not in held_stocks]
        chosen = sorted(x[5] for x in by_day[t])
        entry_days_checked += 1
        if chosen != free[:len(chosen)]: viol_slot += 1
        if len(chosen) != min(len(free), len(cl)): viol_count += 1
        for x in by_day[t]:
            j = x[5]
            per_slot_entry_rel[j].append(t - s)
            per_slot_cand[j].append(len(cands_joint[t])); per_slot_cl[j].append(len(cl))
            per_slot_free[j].append(len(free)); per_slot_year[j].append(int(days[t][:4]))
    for j in range(8):
        tj = sorted([x for x in tr if x[5] == j])
        if tj: per_slot_first[j].append(tj[0][0] - s)
        per_slot_gap[j] += [tj[k+1][0] - tj[k][3] for k in range(len(tj)-1)]
assert viol_slot == 0 and viol_count == 0
print(f"SLOTDEF5827 engine_free_ascending_priority entry_days_checked_30seed={entry_days_checked} "
      f"violations_chosen_not_lowest_free={viol_slot} violations_count_not_min_free_cl={viol_count} "
      f"seeds_slot_n_monotone_nonincreasing={mono_seeds}/30 "
      f"first_entry_day_slots_counter={dict(sorted(_Counter(first_day_slots).items()))}", flush=True)
for j in range(8):
    fe = np.array(per_slot_first[j], float); er = np.array(per_slot_entry_rel[j], float)
    print(f"ENTRY5827 slot={j} n_mean30={len(er)/30:.2f} first_entry_rel_day_mean={fe.mean():.1f} "
          f"first_entry_date_med={days[s+int(np.median(fe))]} mean_entry_rel_day={er.mean():.1f} "
          f"mean_entry_date_approx={days[s+int(round(er.mean()))]} "
          f"cand_pool_size_at_entry_mean={np.mean(per_slot_cand[j]):.2f} cl_after_held_excl_mean={np.mean(per_slot_cl[j]):.2f} "
          f"free_slots_at_entry_mean={np.mean(per_slot_free[j]):.2f} "
          f"gap_next_entry_minus_exit_mean={np.mean(per_slot_gap[j]):.2f} gap_med={np.median(per_slot_gap[j]):.0f} "
          f"entry_year_shares=" + '/'.join(f"{y}:{(np.array(per_slot_year[j])==y).mean():.3f}" for y in (2024, 2025, 2026)),
          flush=True)
print('NOTE5827 per-slot accounting only (same seeds/draws as 5822, B/E/w asserted reproduced); '
      'slot index is engine fill priority, not an economic label; no slot filter, no threshold scan')
print("NOTE decomposition accounting only (same seeds/draws, counterfactual cells are descriptive); "
      "percentile only, no filter; raw p not multiple-testing corrected; mainboard equal-weight "
      "and rolling OOS not rerun unverified; amount approx 100*Cf*V unverified")
print('DONE 5827_SECTION (5832 section follows)')


# ================= 5832 equal-per-trade counterfactual B composition =================
# 5827 counterfactual (verbatim caliber): per side, ONE pooled scalar
#   gbar = sum(all log fac)/sum(all n)   [pooled over 30 seeds / 1000 reps, CMID=0.625%]
#   logp_cf_j = n_j * gbar ; w_cf_j = exp(logp_cf_j)/sum_k exp(logp_cf_k)
#   B_cf = sum_j w_cf_j*S_j / meanS     [S held actual]
# Anchors asserted first: B_cf mean strat/broad/joint_elig = 1.0195/0.9938/0.9857.
# Per-slot source decomposition (exact per rep/seed, asserted):
#   contrib_cf_j  = (w_cf_j-1/8)*S_j/meanS          ; sum_j = B_cf-1
#   contrib_act_j = (w_j-1/8)*S_j/meanS             ; sum_j = B-1
#   resid_hetero_j = contrib_act_j-contrib_cf_j     ; sum_j = B-B_cf
#   contrib_cf_j = contrib_count_j + contrib_sensresid_j, where
#   contrib_count_j = (w_cf_j-1/8)*(n_j/mean_n), mean_n=N/8 (pure count-ratio part),
#   contrib_sensresid_j = (w_cf_j-1/8)*(S_j/meanS - n_j/mean_n) (sensitivity deviation).
# Weight-deviation source: logp_cf_j-mean_k logp_cf_k = (n_j-mean_n)*gbar exactly.
# Random percentile: existing caliber pctile_of(rand,thr)=100*mean(rand<thr),
# thr = strat 30-seed median, rand = 1000 B-arm reps. Applied to (a) B actual->B_cf,
# (b) terminal @CMID actual->term_cf, term_cf=(1/8)*sum_j exp(n_j*gbar) (extension of
# the same equal-per-trade logfac to terminal; labelled as such). 2x2 cells + Shapley
# split of percentile change into thr-side (strat) vs dist-side (random), as in 5817.
# Because pooled gbar is one scalar per side, CF dispersion across reps comes only from
# n-pattern/S; percentile under pooled CF is therefore near-degenerate BY CONSTRUCTION.
# Sensitivity (labelled, NOT the 5827 anchor): per-rep gbar_rep=sum_j logp_j/N_rep,
# logp_cf_rep_j=n_j*gbar_rep, preserving each rep's own overall per-trade mean; same
# B_cf/term_cf/percentile accounting. Report only, no filter, formal_pass=0.
EXP5827CF = {
 'strat30': dict(gbar=+0.00363, Bcf=1.0195,
                 wcf=[0.1318, 0.1295, 0.1276, 0.1252, 0.1230, 0.1217, 0.1208,  0.1204]),
 'B_broad': dict(gbar=-0.00115, Bcf=0.9938,
                 wcf=[0.1229, 0.1236, 0.1242, 0.1249, 0.1256, 0.1260, 0.1263, 0.1265]),
 'B_joint_elig': dict(gbar=-0.00267, Bcf=0.9857,
                 wcf=[0.1201, 0.1217, 0.1231, 0.1248, 0.1264, 0.1274, 0.1281, 0.1284]),
}
CF = {}
for side, d in SIDES.items():
    gbar = float(d['logp'].sum()/d['n'].sum())
    logp_cf = d['n']*gbar
    w_cf = np.exp(logp_cf)/np.exp(logp_cf).sum(axis=1, keepdims=True)
    B_cf = (w_cf*d['S']).sum(axis=1)/d['meanS']
    term_cf = np.exp(logp_cf).mean(axis=1)          # (1/8) sum_j exp(n_j*gbar)
    assert np.allclose(w_cf, np.exp(logp_cf)/(8*term_cf[:, None]), rtol=0, atol=1e-12)
    # per-rep-gbar sensitivity variant
    gbar_rep = d['logp'].sum(axis=1)/d['n'].sum(axis=1)
    logp_cfr = d['n']*gbar_rep[:, None]
    w_cfr = np.exp(logp_cfr)/np.exp(logp_cfr).sum(axis=1, keepdims=True)
    B_cfr = (w_cfr*d['S']).sum(axis=1)/d['meanS']
    term_cfr = np.exp(logp_cfr).mean(axis=1)
    CF[side] = dict(gbar=gbar, logp_cf=logp_cf, w_cf=w_cf, B_cf=B_cf, term_cf=term_cf,
                    gbar_rep=gbar_rep, w_cfr=w_cfr, B_cfr=B_cfr, term_cfr=term_cfr)
    ex = EXP5827CF[side]
    assert abs(gbar-ex['gbar']) < 6e-6, (side, gbar)
    assert abs(B_cf.mean()-ex['Bcf']) < 6e-5, (side, B_cf.mean())
    assert np.allclose(w_cf.mean(axis=0), ex['wcf'], rtol=0, atol=6e-5), (side, w_cf.mean(axis=0))
    print(f"ASSERT5827CF {side} gbar_pooled={gbar:+.5f} B_cf_mean={B_cf.mean():.4f} "
          f"B_cf_med={np.median(B_cf):.4f} B_actual_mean={d['B'].mean():.4f} "
          f"w_cf_mean=" + '/'.join(f"{v:.4f}" for v in w_cf.mean(axis=0)) + " reproduce OK", flush=True)

def _dist(x):
    return (f"mean={x.mean():.4f} med={np.median(x):.4f} sd={x.std(ddof=1):.4f} "
            f"p10={np.percentile(x,10):.4f} p90={np.percentile(x,90):.4f} "
            f"min={x.min():.4f} max={x.max():.4f}")

for side, d in SIDES.items():
    c = CF[side]; R = len(d['E'])
    mean_n = d['n'].sum(axis=1)/8.0
    contrib_cf = (c['w_cf']-1/8)*d['S']/d['meanS'][:, None]
    contrib_act = (d['w']-1/8)*d['S']/d['meanS'][:, None]
    resid = contrib_act-contrib_cf
    contrib_count = (c['w_cf']-1/8)*(d['n']/mean_n[:, None])
    contrib_sens = contrib_cf-contrib_count
    assert np.allclose(contrib_cf.sum(axis=1), c['B_cf']-1, rtol=0, atol=1e-10)
    assert np.allclose(resid.sum(axis=1), d['B']-c['B_cf'], rtol=0, atol=1e-10)
    assert np.allclose(contrib_count+contrib_sens, contrib_cf, rtol=0, atol=1e-12)
    dlogp_cf = c['logp_cf']-c['logp_cf'].mean(axis=1, keepdims=True)
    assert np.allclose(dlogp_cf, (d['n']-mean_n[:, None])*c['gbar'], rtol=0, atol=1e-12)
    net_cf = c['B_cf'].mean()-1
    print(f"CF5832_HEAD {side} R={R} gbar_pooled={c['gbar']:+.5f} "
          f"B_cf {_dist(c['B_cf'])} Bminus1_cf_mean={net_cf:+.4f} "
          f"B_actual {_dist(d['B'])} B_minus_Bcf_mean={(d['B']-c['B_cf']).mean():+.4f} "
          f"term_cf_pooled {_dist(c['term_cf'])} term_actual_mid {_dist(d['term'])} "
          f"gbar_rep mean={c['gbar_rep'].mean():+.5f} med={np.median(c['gbar_rep']):+.5f} "
          f"sd={c['gbar_rep'].std(ddof=1):.5f} p10={np.percentile(c['gbar_rep'],10):+.5f} "
          f"p90={np.percentile(c['gbar_rep'],90):+.5f} "
          f"B_cf_perrep {_dist(c['B_cfr'])} term_cf_perrep {_dist(c['term_cfr'])}", flush=True)
    for j in range(8):
        print(f"CF5832_SLOT {side} slot={j} n_mean={d['n'][:,j].mean():.2f} "
              f"logp_cf_mean={c['logp_cf'][:,j].mean():+.4f} dlogp_cf_vs_slotmean={dlogp_cf[:,j].mean():+.4f} "
              f"w_cf_mean={c['w_cf'][:,j].mean():.4f} dw_cf_mean={(c['w_cf'][:,j]-1/8).mean():+.4f} "
              f"w_actual_mean={d['w'][:,j].mean():.4f} "
              f"S_ratio_mean={(d['S'][:,j]/d['meanS']).mean():.4f} "
              f"n_ratio_mean={(d['n'][:,j]/mean_n).mean():.4f} "
              f"contrib_cf_mean={contrib_cf[:,j].mean():+.4f} contrib_cf_med={np.median(contrib_cf[:,j]):+.4f} "
              f"contrib_cf_share_of_net={contrib_cf[:,j].mean()/net_cf:+.4f} "
              f"contrib_count_mean={contrib_count[:,j].mean():+.4f} "
              f"contrib_sensresid_mean={contrib_sens[:,j].mean():+.4f} "
              f"contrib_actual_mean={contrib_act[:,j].mean():+.4f} "
              f"resid_hetero_mean={resid[:,j].mean():+.4f}", flush=True)
    for label, js in (('slots01_highn', [0, 1]), ('slots23', [2, 3]), ('slots47_lown', [4, 5, 6, 7])):
        print(f"CF5832_GROUP {side} {label} n_mean={d['n'][:,js].sum(axis=1).mean():.2f} "
              f"w_cf_mean_sum={c['w_cf'][:,js].sum(axis=1).mean():.4f} (equal={len(js)/8:.4f}) "
              f"contrib_cf_mean={contrib_cf[:,js].sum(axis=1).mean():+.4f} "
              f"contrib_cf_share_of_net={contrib_cf[:,js].sum(axis=1).mean()/net_cf:+.4f} "
              f"contrib_count_mean={contrib_count[:,js].sum(axis=1).mean():+.4f} "
              f"contrib_sensresid_mean={contrib_sens[:,js].sum(axis=1).mean():+.4f} "
              f"contrib_actual_mean={contrib_act[:,js].sum(axis=1).mean():+.4f} "
              f"resid_hetero_mean={resid[:,js].sum(axis=1).mean():+.4f}", flush=True)
    print(f"CF5832_SUM {side} sum_contrib_cf_mean={contrib_cf.mean(axis=0).sum():+.4f} "
          f"sum_contrib_count_mean={contrib_count.mean(axis=0).sum():+.4f} "
          f"sum_contrib_sensresid_mean={contrib_sens.mean(axis=0).sum():+.4f} "
          f"sum_resid_hetero_mean={resid.mean(axis=0).sum():+.4f} "
          f"corr8_nmean_contribcfmean={np.corrcoef(d['n'].mean(axis=0), contrib_cf.mean(axis=0))[0,1]:+.4f} "
          f"corr8_nmean_dwcfmean={np.corrcoef(d['n'].mean(axis=0), (c['w_cf']-1/8).mean(axis=0))[0,1]:+.4f} "
          f"(8 slot means, descriptive)", flush=True)

# ---- random percentile change: 2x2 cells + Shapley (existing pctile_of caliber) ----
def pct_cells(tag, strat_act, strat_cf, rand_act, rand_cf, alloc=None):
    thr_act, thr_cf = float(np.median(strat_act)), float(np.median(strat_cf))
    P = {}
    for dn, dist in (('act', rand_act), ('cf', rand_cf)):
        for tn, thr in (('act', thr_act), ('cf', thr_cf)):
            P[(dn, tn)], nge = pctile_of(dist, thr)
    total = P[('cf', 'cf')]-P[('act', 'act')]
    thr_sh = ((P[('act', 'cf')]-P[('act', 'act')])+(P[('cf', 'cf')]-P[('cf', 'act')]))/2
    dist_sh = ((P[('cf', 'act')]-P[('act', 'act')])+(P[('cf', 'cf')]-P[('act', 'cf')]))/2
    assert abs(thr_sh+dist_sh-total) < 1e-9
    extra = ''
    if alloc is not None:
        pa_act = float((rand_act < strat_act[alloc]).mean()*100)
        pa_cf = float((rand_cf < strat_cf[alloc]).mean()*100)
        extra = f" paired_pctile act={pa_act:.2f} cf={pa_cf:.2f} paired_change_pp={pa_cf-pa_act:+.2f}"
    print(f"PCT5832 {tag} thr_strat_med act={thr_act:.4f} cf={thr_cf:.4f} "
          f"rand_med act={np.median(rand_act):.4f} cf={np.median(rand_cf):.4f} "
          f"rand_sd act={rand_act.std(ddof=1):.4f} cf={rand_cf.std(ddof=1):.4f} "
          f"P[dist_act][thr_act]={P[('act','act')]:.2f} P[dist_act][thr_cf]={P[('act','cf')]:.2f} "
          f"P[dist_cf][thr_act]={P[('cf','act')]:.2f} P[dist_cf][thr_cf]={P[('cf','cf')]:.2f} "
          f"total_change_pp={total:+.2f} SHAPLEY thr_strat={thr_sh:+.2f} dist_rand={dist_sh:+.2f}{extra}",
          flush=True)
    return P

for kind in ('broad', 'joint_elig'):
    alloc = BRES[kind][1]
    pct_cells(f"B_pooledgbar_{kind}", SIDES['strat30']['B'], CF['strat30']['B_cf'],
              SIDES['B_'+kind]['B'], CF['B_'+kind]['B_cf'], alloc)
    pct_cells(f"B_perrepgbar_sens_{kind}", SIDES['strat30']['B'], CF['strat30']['B_cfr'],
              SIDES['B_'+kind]['B'], CF['B_'+kind]['B_cfr'], alloc)
    pct_cells(f"TERMmid_pooledgbar_{kind}", SIDES['strat30']['term'], CF['strat30']['term_cf'],
              SIDES['B_'+kind]['term'], CF['B_'+kind]['term_cf'], alloc)
    pct_cells(f"TERMmid_perrepgbar_sens_{kind}", SIDES['strat30']['term'], CF['strat30']['term_cfr'],
              SIDES['B_'+kind]['term'], CF['B_'+kind]['term_cfr'], alloc)
    pc, nge = pctile_of(CF['B_'+kind]['gbar_rep'], float(np.median(CF['strat30']['gbar_rep'])))
    print(f"PCT5832 gbar_rep_{kind} strat_med={np.median(CF['strat30']['gbar_rep']):+.5f} "
          f"rand_med={np.median(CF['B_'+kind]['gbar_rep']):+.5f} pctile={pc:.2f} n_ge={nge}/1000",
          flush=True)
print('NOTE5832 counterfactual accounting only: pooled-gbar CF is the 5827 anchor '
      '(one scalar per side; CF rep dispersion only from n-pattern/S, pooled-CF percentile '
      'near-degenerate by construction); per-rep-gbar variant is a labelled sensitivity '
      'preserving each rep overall per-trade mean; term_cf extends equal-per-trade logfac '
      'to terminal at CMID=0.625%; raw percentile not multiple-testing corrected; '
      'no slot/per-trade filter, no threshold scan; mainboard equal-weight, random drawdown, '
      'rolling OOS not rerun unverified; amount approx 100*Cf*V unverified')


# ================= 5837 per-rep gbar terminal percentile Shapley composition =================
# Question: 5832 per-rep-gbar terminal percentile rose +5.90pp (broad) / +6.90pp
# (joint_elig) at CMID=0.625% despite strat threshold falling, because random median
# fell more. Decompose per cost tier (0.25/0.5/0.625/1.0%): 2x2 percentile cells +
# Shapley thr-side (strat terminal/threshold) vs dist-side (random distribution),
# crossing counts, and random-median downshift source.
# Per-rep CF (5832 sensitivity caliber, extended to each cost): gbar_rep=sum_j logp_j/N,
# logp_cf_j=n_j*gbar_rep, term_cf=(1/8)sum_j exp(logp_cf_j); term_act=(1/8)sum_j exp(logp_j).
# Exact identities (asserted): mean_j logp_cf_j = mean_j logp_j (=N*gbar_rep/8), so
#   log term_cf - log term_act = D_cf - D_act, D=log term - mean_j logp_j (dispersion premium);
#   term_cf - term_act = sum_j (exp(logp_cf_j)-exp(logp_j))/8  (per-slot exact).
# Pooled-gbar CF percentile is degenerate by construction (5832: 100.00, sd~0.0001),
# reported only as labelled non-readable anchor, never as evidence.
# Report only, no filter, formal_pass=0.
COSTS5837 = (0.0025, 0.005, 0.00625, 0.01)

def slot_logp_cost(gross, frac, slot, cost):
    fac = (1-frac) + frac*(1+gross-cost)
    R, n = gross.shape
    nj = np.zeros((R, 8)); logp = np.zeros((R, 8))
    lf = np.log(fac)
    for c in range(n):
        j = slot[c]; nj[:, j] += 1; logp[:, j] += lf[:, c]
    return nj, logp

def pack5837(nj, logp):
    term = np.exp(logp).mean(axis=1)
    N = nj.sum(axis=1); gbar = logp.sum(axis=1)/N
    logp_cf = nj*gbar[:, None]
    term_cf = np.exp(logp_cf).mean(axis=1)
    gbar_pool = float(logp.sum()/nj.sum())
    term_cf_pool = np.exp(nj*gbar_pool).mean(axis=1)
    D_act = np.log(term) - logp.mean(axis=1)
    D_cf = np.log(term_cf) - logp_cf.mean(axis=1)
    assert np.allclose(logp_cf.mean(axis=1), logp.mean(axis=1), rtol=0, atol=1e-12)
    assert np.allclose(np.log(term_cf)-np.log(term), D_cf-D_act, rtol=0, atol=1e-12)
    dslot = (np.exp(logp_cf)-np.exp(logp))/8.0
    assert np.allclose(dslot.sum(axis=1), term_cf-term, rtol=0, atol=1e-12)
    return dict(n=nj, logp=logp, logp_cf=logp_cf, term=term, N=N, gbar=gbar,
                term_cf=term_cf, gbar_pool=gbar_pool, term_cf_pool=term_cf_pool,
                D_act=D_act, D_cf=D_cf, dslot=dslot,
                var_logp=logp.var(axis=1), var_cf=logp_cf.var(axis=1),
                dlog=np.log(term_cf)-np.log(term), dterm=term_cf-term)

D5837 = {c: {} for c in COSTS5837}
# strategy side per cost
for c in COSTS5837:
    njs, lps = [], []
    for sd in range(30):
        tr = scheds[sd]
        gross = np.array([[P_coarse[x[3], x[1]]/P_coarse[x[0], x[1]] - 1 for x in tr]])
        frac = np.array([[x[4] for x in tr]]); slot = np.array([x[5] for x in tr])
        nj, lp = slot_logp_cost(gross, frac, slot, c); njs.append(nj); lps.append(lp)
    D5837[c]['strat30'] = pack5837(np.vstack(njs), np.vstack(lps))
    if c in strat_terms:
        assert np.allclose(D5837[c]['strat30']['term'],
                           [strat_terms[c][i] for i in range(30)], rtol=0, atol=1e-12)
# random sides per cost, same draws
for kind in ('broad', 'joint_elig'):
    tb, alloc = BRES[kind]
    store = {c: (np.zeros((REPS, 8)), np.zeros((REPS, 8))) for c in COSTS5837}
    for sd in range(30):
        pos = np.where(alloc == sd)[0]
        if len(pos) == 0: continue
        tr = scheds[sd]; slot = np.array([x[5] for x in tr])
        gross, exx, frac_by, term_by = run_random_detail(
            tr, len(pos), 58071000+sd+(0 if kind == 'broad' else 1000), kind)
        for c in COSTS5837:
            nj, lp = slot_logp_cost(gross, frac_by[c], slot, c)
            store[c][0][pos] = nj; store[c][1][pos] = lp
    for c in COSTS5837:
        D5837[c]['B_'+kind] = pack5837(store[c][0], store[c][1])
        if c in tb:
            assert np.allclose(D5837[c]['B_'+kind]['term'], tb[c], rtol=0, atol=1e-12), (kind, c)

# ---- assert reproduce 5832 anchors: pooled B_cf (already in 5832 section) + per-rep
# terminal percentile rise +5.90/+6.90pp and Shapley thr/dist at CMID ----
EXP5832_TERM = {'broad': dict(total=+5.90, thr=-6.20, dist=+12.10, p00=68.70, p11=74.60,
                              thr_act=1.0764, thr_cf=1.0538, rand_act=1.0166, rand_cf=0.9801),
                'joint_elig': dict(total=+6.90, thr=-5.40, dist=+12.30, p00=71.50, p11=78.40,
                                   thr_act=1.0764, thr_cf=1.0538, rand_act=1.0033, rand_cf=0.9625)}
assert np.allclose(D5837[CMID]['strat30']['term'], SIDES['strat30']['term'], rtol=0, atol=1e-12)
assert np.allclose(D5837[CMID]['strat30']['term_cf'], CF['strat30']['term_cfr'], rtol=0, atol=1e-12)
for kind in ('broad', 'joint_elig'):
    assert np.allclose(D5837[CMID]['B_'+kind]['term'], SIDES['B_'+kind]['term'], rtol=0, atol=1e-12)
    assert np.allclose(D5837[CMID]['B_'+kind]['term_cf'], CF['B_'+kind]['term_cfr'], rtol=0, atol=1e-12)
    assert abs(CF['B_'+kind]['B_cf'].mean() - (0.9938 if kind == 'broad' else 0.9857)) < 6e-5
assert abs(CF['strat30']['B_cf'].mean() - 1.0195) < 6e-5

def shapley_cells(strat_act, strat_cf, rand_act, rand_cf):
    thr_act, thr_cf = float(np.median(strat_act)), float(np.median(strat_cf))
    P = {}
    for dn, dist in (('act', rand_act), ('cf', rand_cf)):
        for tn, thr in (('act', thr_act), ('cf', thr_cf)):
            P[(dn, tn)] = pctile_of(dist, thr)[0]
    total = P[('cf', 'cf')] - P[('act', 'act')]
    thr_paths = (P[('act', 'cf')] - P[('act', 'act')], P[('cf', 'cf')] - P[('cf', 'act')])
    dist_paths = (P[('cf', 'act')] - P[('act', 'act')], P[('cf', 'cf')] - P[('act', 'cf')])
    thr_sh, dist_sh = float(np.mean(thr_paths)), float(np.mean(dist_paths))
    assert abs(thr_sh + dist_sh - total) < 1e-9
    return thr_act, thr_cf, P, total, thr_sh, dist_sh, thr_paths, dist_paths

for kind in ('broad', 'joint_elig'):
    st, rn = D5837[CMID]['strat30'], D5837[CMID]['B_'+kind]
    thr_act, thr_cf, P, total, thr_sh, dist_sh, _, _ = shapley_cells(
        st['term'], st['term_cf'], rn['term'], rn['term_cf'])
    ex = EXP5832_TERM[kind]
    assert abs(total-ex['total']) < 1e-9 and abs(thr_sh-ex['thr']) < 1e-9 and abs(dist_sh-ex['dist']) < 1e-9
    assert abs(P[('act', 'act')]-ex['p00']) < 1e-9 and abs(P[('cf', 'cf')]-ex['p11']) < 1e-9
    assert abs(thr_act-ex['thr_act']) < 6e-5 and abs(thr_cf-ex['thr_cf']) < 6e-5
    assert abs(np.median(rn['term'])-ex['rand_act']) < 6e-5
    assert abs(np.median(rn['term_cf'])-ex['rand_cf']) < 6e-5
    print(f"ASSERT5832 {kind} term_perrep_pctile {P[('act','act')]:.2f}->{P[('cf','cf')]:.2f} "
          f"total_pp={total:+.2f} shapley_thr={thr_sh:+.2f} shapley_dist={dist_sh:+.2f} "
          f"thr_med {thr_act:.4f}->{thr_cf:.4f} rand_med {np.median(rn['term']):.4f}->"
          f"{np.median(rn['term_cf']):.4f} B_cf_pooled_mean={CF['B_'+kind]['B_cf'].mean():.4f} reproduce OK",
          flush=True)
print(f"ASSERT5832 strat B_cf_pooled_mean={CF['strat30']['B_cf'].mean():.4f} "
      f"gbar_pooled={CF['strat30']['gbar']:+.5f} reproduce OK", flush=True)

GROUPS5837 = (('slots01_highn', [0, 1]), ('slots23', [2, 3]), ('slots47_lown', [4, 5, 6, 7]))
for c in COSTS5837:
    st = D5837[c]['strat30']
    # thr side itemised: strat threshold downshift source
    print(f"THR5837 cost={c:.5f} strat30 thr_act_med={np.median(st['term']):.4f} "
          f"thr_cf_med={np.median(st['term_cf']):.4f} dthr_med={np.median(st['term_cf'])-np.median(st['term']):+.4f} "
          f"dlog_thr_med={math.log(np.median(st['term_cf']))-math.log(np.median(st['term'])):+.4f} "
          f"dlog_rep_med={np.median(st['dlog']):+.4f} dlog_rep_mean={st['dlog'].mean():+.4f} "
          f"share_dlog_neg={(st['dlog']<0).mean():.4f} gbar_med={np.median(st['gbar']):+.5f} "
          f"gbar_mean={st['gbar'].mean():+.5f} gbar_sd={st['gbar'].std(ddof=1):.5f} "
          f"share_gbar_pos={(st['gbar']>0).mean():.4f} D_act_med={np.median(st['D_act']):.4f} "
          f"D_act_mean={st['D_act'].mean():.4f} D_cf_med={np.median(st['D_cf']):.4f} "
          f"D_cf_mean={st['D_cf'].mean():.4f} var_logp_med={np.median(st['var_logp']):.4f} "
          f"var_logp_mean={st['var_logp'].mean():.4f} var_cf_mean={st['var_cf'].mean():.6f} "
          f"dterm_mean={st['dterm'].mean():+.4f} dterm_med={np.median(st['dterm']):+.4f}", flush=True)
    print(f"THR5837_SLOT cost={c:.5f} strat30 dslot_mean=" +
          '/'.join(f"{v:+.4f}" for v in st['dslot'].mean(axis=0)) +
          " group_dterm_mean=" + '/'.join(
              f"{lab}:{st['dslot'][:, js].sum(axis=1).mean():+.4f}"
              f"({st['dslot'][:, js].sum(axis=1).mean()/st['dterm'].mean():+.4f})"
              for lab, js in GROUPS5837) +
          f" sum_group={sum(st['dslot'][:, js].sum(axis=1).mean() for _, js in GROUPS5837):+.4f}", flush=True)
    for nn in sorted(set(st['N'].astype(int).tolist())):
        m = st['N'] == nn
        print(f"THR5837_BY_N cost={c:.5f} strat30 N={nn} seeds={int(m.sum())} "
              f"term_med={np.median(st['term'][m]):.4f} term_cf_med={np.median(st['term_cf'][m]):.4f} "
              f"dlog_mean={st['dlog'][m].mean():+.4f} gbar_med={np.median(st['gbar'][m]):+.5f}", flush=True)
    for kind in ('broad', 'joint_elig'):
        rn = D5837[c]['B_'+kind]; alloc = BRES[kind][1]
        thr_act, thr_cf, P, total, thr_sh, dist_sh, thr_paths, dist_paths = shapley_cells(
            st['term'], st['term_cf'], rn['term'], rn['term_cf'])
        pa_act = float((rn['term'] < st['term'][alloc]).mean()*100)
        pa_cf = float((rn['term_cf'] < st['term_cf'][alloc]).mean()*100)
        pc_gbar, nge_gbar = pctile_of(rn['gbar'], float(np.median(st['gbar'])))
        # pooled degenerate anchor (labelled non-readable)
        p_pool = pctile_of(rn['term_cf_pool'], float(np.median(st['term_cf_pool'])))[0]
        print(f"PCT5837 {kind} cost={c:.5f} thr_act={thr_act:.4f} thr_cf={thr_cf:.4f} "
              f"rand_med_act={np.median(rn['term']):.4f} rand_med_cf={np.median(rn['term_cf']):.4f} "
              f"drand_med={np.median(rn['term_cf'])-np.median(rn['term']):+.4f} "
              f"dlog_rand_med={math.log(np.median(rn['term_cf']))-math.log(np.median(rn['term'])):+.4f} "
              f"rand_sd_act={rn['term'].std(ddof=1):.4f} rand_sd_cf={rn['term_cf'].std(ddof=1):.4f} "
              f"P_act_act={P[('act','act')]:.2f} P_act_cf={P[('act','cf')]:.2f} "
              f"P_cf_act={P[('cf','act')]:.2f} P_cf_cf={P[('cf','cf')]:.2f} "
              f"total_pp={total:+.2f} SHAPLEY thr={thr_sh:+.2f} dist={dist_sh:+.2f} "
              f"thr_paths={thr_paths[0]:+.2f}/{thr_paths[1]:+.2f} dist_paths={dist_paths[0]:+.2f}/{dist_paths[1]:+.2f} "
              f"paired {pa_act:.2f}->{pa_cf:.2f} paired_pp={pa_cf-pa_act:+.2f} "
              f"gbar_pctile={pc_gbar:.2f} gbar_nge={nge_gbar}/1000 "
              f"pooled_cf_pctile_DEGENERATE_not_readable={p_pool:.2f} "
              f"pooled_cf_sd={rn['term_cf_pool'].std(ddof=1):.4f}", flush=True)
        # crossing counts: dist side at each thr, thr side at each dist
        for tn, thr in (('thr_act', thr_act), ('thr_cf', thr_cf)):
            cross_down = int(((rn['term'] >= thr) & (rn['term_cf'] < thr)).sum())
            cross_up = int(((rn['term'] < thr) & (rn['term_cf'] >= thr)).sum())
            print(f"CROSS5837 {kind} cost={c:.5f} dist_at_{tn}={thr:.4f} "
                  f"n_act_ge={int((rn['term']>=thr).sum())} n_cf_ge={int((rn['term_cf']>=thr).sum())} "
                  f"cross_down_actge_cfbelow={cross_down} cross_up_actbelow_cfge={cross_up} "
                  f"net_pp={(cross_down-cross_up)/10:+.2f}", flush=True)
        for dn, dist in (('dist_act', rn['term']), ('dist_cf', rn['term_cf'])):
            print(f"CROSS5837 {kind} cost={c:.5f} thr_at_{dn} n_ge_thr_act={int((dist>=thr_act).sum())} "
                  f"n_ge_thr_cf={int((dist>=thr_cf).sum())} "
                  f"extra_ge_from_thr_down={int(((dist>=thr_cf)&(dist<thr_act)).sum())}", flush=True)
        # random median downshift source: dispersion premium + slot groups
        print(f"DIST5837 {kind} cost={c:.5f} dlog_rep_med={np.median(rn['dlog']):+.4f} "
              f"dlog_rep_mean={rn['dlog'].mean():+.4f} dlog_p10={np.percentile(rn['dlog'],10):+.4f} "
              f"dlog_p90={np.percentile(rn['dlog'],90):+.4f} share_dlog_neg={(rn['dlog']<0).mean():.4f} "
              f"D_act_med={np.median(rn['D_act']):.4f} D_act_mean={rn['D_act'].mean():.4f} "
              f"D_cf_med={np.median(rn['D_cf']):.4f} D_cf_mean={rn['D_cf'].mean():.4f} "
              f"var_logp_med={np.median(rn['var_logp']):.4f} var_logp_mean={rn['var_logp'].mean():.4f} "
              f"half_var_logp_mean={0.5*rn['var_logp'].mean():.4f} var_cf_mean={rn['var_cf'].mean():.6f} "
              f"gbar_med={np.median(rn['gbar']):+.5f} gbar_mean={rn['gbar'].mean():+.5f} "
              f"gbar_sd={rn['gbar'].std(ddof=1):.5f} share_gbar_pos={(rn['gbar']>0).mean():.4f} "
              f"dterm_mean={rn['dterm'].mean():+.4f} dterm_med={np.median(rn['dterm']):+.4f} "
              f"term_mean_act={rn['term'].mean():.4f} term_mean_cf={rn['term_cf'].mean():.4f}", flush=True)
        print(f"DIST5837_SLOT {kind} cost={c:.5f} dslot_mean=" +
              '/'.join(f"{v:+.4f}" for v in rn['dslot'].mean(axis=0)) +
              " group_dterm_mean=" + '/'.join(
                  f"{lab}:{rn['dslot'][:, js].sum(axis=1).mean():+.4f}"
                  f"({rn['dslot'][:, js].sum(axis=1).mean()/rn['dterm'].mean():+.4f})"
                  for lab, js in GROUPS5837) +
              f" sum_group={sum(rn['dslot'][:, js].sum(axis=1).mean() for _, js in GROUPS5837):+.4f} "
              f"group_dterm_med_nonadditive=" + '/'.join(
                  f"{lab}:{np.median(rn['dslot'][:, js].sum(axis=1)):+.4f}" for lab, js in GROUPS5837),
              flush=True)
        # by trade count N and by gbar sign
        for nn in sorted(set(rn['N'].astype(int).tolist())):
            m = rn['N'] == nn
            print(f"DIST5837_BY_N {kind} cost={c:.5f} N={nn} reps={int(m.sum())} share={m.mean():.4f} "
                  f"term_med_act={np.median(rn['term'][m]):.4f} term_med_cf={np.median(rn['term_cf'][m]):.4f} "
                  f"dmed={np.median(rn['term_cf'][m])-np.median(rn['term'][m]):+.4f} "
                  f"dlog_mean={rn['dlog'][m].mean():+.4f} dlog_med={np.median(rn['dlog'][m]):+.4f} "
                  f"D_act_mean={rn['D_act'][m].mean():.4f} D_cf_mean={rn['D_cf'][m].mean():.4f} "
                  f"gbar_med={np.median(rn['gbar'][m]):+.5f} share_gbar_pos={(rn['gbar'][m]>0).mean():.4f}",
                  flush=True)
        for lab, m in (('gbar_pos', rn['gbar'] > 0), ('gbar_nonpos', rn['gbar'] <= 0)):
            print(f"DIST5837_BY_GSIGN {kind} cost={c:.5f} {lab} reps={int(m.sum())} share={m.mean():.4f} "
                  f"term_med_act={np.median(rn['term'][m]):.4f} term_med_cf={np.median(rn['term_cf'][m]):.4f} "
                  f"dmed={np.median(rn['term_cf'][m])-np.median(rn['term'][m]):+.4f} "
                  f"dlog_mean={rn['dlog'][m].mean():+.4f} dlog_med={np.median(rn['dlog'][m]):+.4f} "
                  f"D_act_mean={rn['D_act'][m].mean():.4f} D_cf_mean={rn['D_cf'][m].mean():.4f} "
                  f"var_logp_mean={rn['var_logp'][m].mean():.4f} var_cf_mean={rn['var_cf'][m].mean():.6f} "
                  f"gbar_med={np.median(rn['gbar'][m]):+.5f} N_mean={rn['N'][m].mean():.3f}", flush=True)
        # strat-vs-random downshift gap accounting at this cost
        print(f"GAP5837 {kind} cost={c:.5f} dlog_thr_med={math.log(thr_cf)-math.log(thr_act):+.4f} "
              f"dlog_rand_med={math.log(np.median(rn['term_cf']))-math.log(np.median(rn['term'])):+.4f} "
              f"excess_rand_downshift_log={(math.log(np.median(rn['term_cf']))-math.log(np.median(rn['term'])))-(math.log(thr_cf)-math.log(thr_act)):+.4f} "
              f"D_act_mean_strat={st['D_act'].mean():.4f} D_act_mean_rand={rn['D_act'].mean():.4f} "
              f"D_cf_mean_strat={st['D_cf'].mean():.4f} D_cf_mean_rand={rn['D_cf'].mean():.4f} "
              f"dlog_mean_strat={st['dlog'].mean():+.4f} dlog_mean_rand={rn['dlog'].mean():+.4f}", flush=True)

print('NOTE5837 per-rep-gbar terminal percentile Shapley accounting only (same seeds/draws as '
      '5832/5827/5822, CMID anchors asserted reproduced); pooled-gbar CF percentile is '
      'constructively degenerate (one scalar per side, CF sd~0.0001) and NOT readable as '
      'evidence; per-rep CF preserves each rep overall per-trade mean and only removes '
      'cross-slot heterogeneity; raw percentile not multiple-testing corrected; no filter, '
      'no threshold scan; mainboard equal-weight, random drawdown, rolling OOS not rerun '
      'unverified; amount approx 100*Cf*V unverified')
# ================= 5842 D_act per-slot cost-tier composition =================
# Question: 5837 found random per-rep-gbar downshift (dterm) concentrated in low-n
# slots 4-7 (>100% of net) while strat downshift concentrated in slots 0+1.
# This item decomposes the dispersion premium itself, D_act=log term-mean_j logp_j,
# per slot 0-7 at costs 0.25%/0.5%/1% (5837 draws/seeds verbatim, D5837 packs),
# and tracks slots4-7 concentration across cost tiers vs strategy side.
# Two exact-additive attributions per rep (both reported, neither is a filter):
#  (a) half-variance: D ~= 0.5*var_j(logp_j); contrib_j=dev_j^2/16, dev_j=logp_j-mean logp,
#      sums exactly to 0.5*var; residual D-0.5var = higher cumulants, printed.
#  (b) exact proportional: exp(D)-1=(1/8)sum_j(exp(dev_j)-1) exactly, so
#      Dalloc_j = D * ((exp(dev_j)-1)/8)/(exp(D)-1) sums exactly to D per rep;
#      slots with dev_j<0 get negative allocation (sign kept, positive-part share also printed).
# Cost mechanics check: d logp_j/dc = -S_j ~= -n_j, so dev_j shifts by approx
# -(n_j-N/8)*dc across tiers; printed next to actual dev-mean shift (approx, labelled).
# Report only, no filter, formal_pass=0.
COSTS5842 = (0.0025, 0.005, 0.01)
SIDES5842 = ('strat30', 'B_broad', 'B_joint_elig')
EXP5837_D = {('strat30',0.0025):(0.0233,0.0255),('strat30',0.005):(0.0210,0.0229),
             ('strat30',0.01):(0.0180,0.0192),
             ('B_broad',0.0025):(0.0409,0.0348),('B_broad',0.005):(0.0418,0.0357),
             ('B_broad',0.01):(0.0451,0.0394),
             ('B_joint_elig',0.0025):(0.0440,0.0371),('B_joint_elig',0.005):(0.0451,0.0387),
             ('B_joint_elig',0.01):(0.0488,0.0430)}
EXP5837_DSLOT47 = {('strat30',0.0025):0.5329,('strat30',0.005):0.5740,('strat30',0.01):0.6673,
                   ('B_broad',0.0025):1.0655,('B_broad',0.005):1.0575,('B_broad',0.01):1.0431,
                   ('B_joint_elig',0.0025):1.0403,('B_joint_elig',0.005):1.0366,
                   ('B_joint_elig',0.01):1.0298}
for side in SIDES5842:
    for c in COSTS5842:
        d = D5837[c][side]
        dm, dmed = EXP5837_D[(side, c)]
        assert abs(round(float(d['D_act'].mean()), 4) - dm) < 5e-5, (side, c)
        assert abs(round(float(np.median(d['D_act'])), 4) - dmed) < 5e-5, (side, c)
        share47 = float(d['dslot'][:, 4:].sum(axis=1).mean()/d['dterm'].mean())
        assert abs(round(share47, 4) - EXP5837_DSLOT47[(side, c)]) < 5e-5, (side, c, share47)
print('ASSERT5837 D_act mean/med 3costs x 3sides and dterm slots47 share '
      'strat 0.5329/0.5740/0.6673 broad 1.0655/1.0575/1.0431 joint 1.0403/1.0366/1.0298 '
      'reproduce OK', flush=True)

RES5842 = {}
for side in SIDES5842:
    for c in COSTS5842:
        d = D5837[c][side]; logp = d['logp']; nj = d['n']; D = d['D_act']
        dev = logp - logp.mean(axis=1, keepdims=True)
        halfvar_c = dev**2/16.0                       # R x 8, sums to 0.5*var per rep
        assert np.allclose(halfvar_c.sum(axis=1), 0.5*logp.var(axis=1), rtol=0, atol=1e-12)
        assert (D > 0).all()
        Dalloc = D[:, None]*((np.expm1(dev))/8.0)/np.expm1(D)[:, None]
        assert np.allclose(Dalloc.sum(axis=1), D, rtol=0, atol=1e-12)
        w = np.exp(logp)/np.exp(logp).sum(axis=1, keepdims=True)
        hv_mean = halfvar_c.mean(axis=0); da_mean = Dalloc.mean(axis=0)
        hv_share = hv_mean/hv_mean.sum(); da_share = da_mean/da_mean.sum()
        pos_mean = np.maximum(Dalloc, 0).mean(axis=0)
        rep_share47_hv = (dev[:, 4:]**2).sum(axis=1)/(dev**2).sum(axis=1)
        hhi = float((hv_share**2).sum())
        RES5842[(side, c)] = dict(dev=dev, hv_mean=hv_mean, da_mean=da_mean,
                                  hv_share=hv_share, da_share=da_share,
                                  D_mean=float(D.mean()), n_mean=nj.mean(axis=0))
        print(f"HEAD5842 {side} cost={c:.5f} R={len(D)} D_act_mean={D.mean():.4f} "
              f"D_act_med={np.median(D):.4f} halfvar_mean={halfvar_c.sum(axis=1).mean():.4f} "
              f"resid_D_minus_halfvar_mean={(D-halfvar_c.sum(axis=1)).mean():+.4f} "
              f"share47_halfvar={hv_share[4:].sum():.4f} share47_Dalloc={da_share[4:].sum():.4f} "
              f"share47_posDalloc={pos_mean[4:].sum()/pos_mean.sum():.4f} "
              f"rep_share47_halfvar_med={np.median(rep_share47_hv):.4f} "
              f"p10={np.percentile(rep_share47_hv,10):.4f} p90={np.percentile(rep_share47_hv,90):.4f} "
              f"HHI_halfvar_shares={hhi:.4f} eff_slots={1/hhi:.2f} "
              f"max_halfvar_share_slot={int(np.argmax(hv_share))}:{hv_share.max():.4f} "
              f"corr8_nmean_devmean={np.corrcoef(nj.mean(axis=0), dev.mean(axis=0))[0,1]:+.4f} "
              f"corr8_nmean_halfvarshare={np.corrcoef(nj.mean(axis=0), hv_share)[0,1]:+.4f}",
              flush=True)
        for j in range(8):
            print(f"SLOT5842 {side} cost={c:.5f} slot={j} n_mean={nj[:,j].mean():.2f} "
                  f"logp_mean={logp[:,j].mean():+.4f} dev_mean={dev[:,j].mean():+.4f} "
                  f"dev_sd={dev[:,j].std(ddof=1):.4f} w_mean={w[:,j].mean():.4f} "
                  f"halfvar_contrib_mean={hv_mean[j]:.4f} share_halfvar={hv_share[j]:.4f} "
                  f"Dalloc_mean={da_mean[j]:+.4f} share_Dalloc={da_share[j]:+.4f}", flush=True)
        for lab, js in GROUPS5837:
            print(f"GROUP5842 {side} cost={c:.5f} {lab} n_mean={nj[:,js].sum(axis=1).mean():.2f} "
                  f"dev_mean_sum={dev[:,js].mean(axis=0).sum():+.4f} "
                  f"halfvar_contrib_mean={hv_mean[js].sum():.4f} share_halfvar={hv_share[js].sum():.4f} "
                  f"Dalloc_mean={da_mean[js].sum():+.4f} share_Dalloc={da_share[js].sum():+.4f} "
                  f"share_posDalloc={pos_mean[js].sum()/pos_mean.sum():.4f}", flush=True)

# ---- across cost tiers: concentration drift + which slots drive delta D ----
for side in SIDES5842:
    for c0, c1 in ((0.0025, 0.005), (0.005, 0.01), (0.0025, 0.01)):
        r0, r1 = RES5842[(side, c0)], RES5842[(side, c1)]
        dD = r1['D_mean'] - r0['D_mean']
        d_da = r1['da_mean'] - r0['da_mean']; d_hv = r1['hv_mean'] - r0['hv_mean']
        assert abs(d_da.sum() - dD) < 1e-12
        print(f"DELTA5842 {side} {c0:.5f}->{c1:.5f} D_act_mean {r0['D_mean']:.4f}->{r1['D_mean']:.4f} "
              f"dD={dD:+.4f} share47_halfvar {r0['hv_share'][4:].sum():.4f}->{r1['hv_share'][4:].sum():.4f} "
              f"({(r1['hv_share'][4:].sum()-r0['hv_share'][4:].sum())*100:+.2f}pp) "
              f"share47_Dalloc {r0['da_share'][4:].sum():.4f}->{r1['da_share'][4:].sum():.4f} "
              f"({(r1['da_share'][4:].sum()-r0['da_share'][4:].sum())*100:+.2f}pp) "
              f"dDalloc_group01/23/47=" + '/'.join(
                  f"{d_da[js].sum():+.4f}({d_da[js].sum()/dD:+.4f})" for _, js in GROUPS5837) +
              f" dhalfvar_group01/23/47=" + '/'.join(f"{d_hv[js].sum():+.4f}" for _, js in GROUPS5837),
              flush=True)
        dev_shift = r1['dev'].mean(axis=0) - r0['dev'].mean(axis=0)
        n_mean = r0['n_mean']; pred = -(n_mean - n_mean.sum()/8.0)*(c1-c0)
        print(f"DEVSHIFT5842 {side} {c0:.5f}->{c1:.5f} dev_mean_shift=" +
              '/'.join(f"{v:+.4f}" for v in dev_shift) +
              f" pred_approx_minus_nminusNover8_dc=" + '/'.join(f"{v:+.4f}" for v in pred) +
              f" max_abs_err={np.abs(dev_shift-pred).max():.4f} (approx S_j~n_j, labelled)",
              flush=True)
        print(f"DSLOT5842 {side} {c0:.5f}->{c1:.5f} dDalloc_mean=" +
              '/'.join(f"{v:+.4f}" for v in d_da) +
              f" share_of_dD=" + '/'.join(f"{v/dD:+.4f}" for v in d_da), flush=True)

print('NOTE5842 D_act per-slot accounting only (same seeds/draws as 5837, D_act and '
      'dterm slots47 shares asserted reproduced); halfvar contrib sums to 0.5var with '
      'residual printed, Dalloc sums exactly to D with sign kept; slot index is engine '
      'fill priority not an economic label; no slot/cost filter, no threshold scan; '
      'mainboard equal-weight, random drawdown, rolling OOS not rerun unverified; '
      'amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5842')

# ================= 5847 half-variance slot-2 single-slot composition =================
# Question: 5842 strat half-variance share of slot 2 @1% = 0.4462 (largest single
# slot). This item decomposes that one slot: trade count, per-trade and per-year
# (entry-year) return composition, half-variance share across cost tiers
# 0.25%/0.5%/1%, and contrast vs other slots and vs random slot 2.
# Same seeds/draws/packs as 5842 (D5837, RES5842, scheds); accounting only.
# halfvar contrib_j = dev_j^2/16, dev_j = logp_j - mean_k logp_k, share =
# mean contrib_j / mean total halfvar (5842 caliber). Report only, no filter,
# no threshold scan, formal_pass=0.
from collections import Counter as Ctr5847
print('SECTION5847 strat halfvar slot2 composition (5842 engine/draws verbatim)', flush=True)

EXP5847 = {0.0025: dict(share2=0.2758, hv2=0.0064, dev2=-0.3196, logp2=-0.2148),
           0.005:  dict(share2=0.3305, hv2=0.0070, dev2=-0.3348, logp2=-0.2655),
           0.01:   dict(share2=0.4462, hv2=0.0084, dev2=-0.3655, logp2=-0.3672)}
EXP5847_RAND2 = {('B_broad',0.0025):0.1575, ('B_broad',0.005):0.1553, ('B_broad',0.01):0.1483,
                 ('B_joint_elig',0.0025):0.1654, ('B_joint_elig',0.005):0.1632,
                 ('B_joint_elig',0.01):0.1561}
for c in COSTS5842:
    r = RES5842[('strat30', c)]; d = D5837[c]['strat30']
    assert abs(round(float(r['hv_share'][2]), 4) - EXP5847[c]['share2']) < 5e-5, c
    assert abs(round(float(r['hv_mean'][2]), 4) - EXP5847[c]['hv2']) < 5e-5, c
    assert abs(round(float(r['dev'][:, 2].mean()), 4) - EXP5847[c]['dev2']) < 5e-5, c
    assert abs(round(float(d['logp'][:, 2].mean()), 4) - EXP5847[c]['logp2']) < 5e-5, c
    assert (d['n'][:, 2] == 20).all()
    for side in ('B_broad', 'B_joint_elig'):
        assert abs(round(float(RES5842[(side, c)]['hv_share'][2]), 4)
                   - EXP5847_RAND2[(side, c)]) < 5e-5, (side, c)
print('ASSERT5847 strat slot2 halfvar share 0.2758/0.3305/0.4462 @0.25/0.5/1% '
      'hv2 0.0064/0.0070/0.0084 dev2 -0.3196/-0.3348/-0.3655 logp2 -0.2148/-0.2655/-0.3672 '
      'n2=20 all 30 seeds; random slot2 share broad 0.1575/0.1553/0.1483 '
      'joint 0.1654/0.1632/0.1561 reproduce 5842 OK', flush=True)

# pooled strat trade instances by slot (30 seeds; instances overlap across seeds)
slot_tr = {j: [] for j in range(8)}   # (seed, entry, stock, exit, frac, gross)
for sd in range(30):
    for en, i, fac1, ex, f, j in scheds[sd]:
        slot_tr[j].append((sd, int(en), int(i), int(ex), float(f),
                           float(P_coarse[ex, i]/P_coarse[en, i] - 1)))
def logfac5847(gross, frac, c):
    return math.log((1-frac) + frac*(1+gross-c))

for c in COSTS5842:
    d = D5837[c]['strat30']; logp = d['logp']; nj = d['n']
    dev = logp - logp.mean(axis=1, keepdims=True); hv = dev**2/16.0
    hv_mean = hv.mean(axis=0); hv_share = hv_mean/hv_mean.sum()
    for j in range(8):
        g = np.array([x[5] for x in slot_tr[j]])
        grossonly_logp_mean = float(np.sum(np.log1p(g))/30.0)
        print(f"SLOT5847 strat30 cost={c:.5f} slot={j} n_mean={nj[:,j].mean():.2f} "
              f"n_min={nj[:,j].min():.0f} n_max={nj[:,j].max():.0f} instances30={len(g)} "
              f"logp_mean={logp[:,j].mean():+.4f} dev_mean={dev[:,j].mean():+.4f} "
              f"dev_sd={dev[:,j].std(ddof=1):.4f} hv_mean={hv_mean[j]:.4f} "
              f"share_halfvar={hv_share[j]:.4f} rank_share={int((hv_share>hv_share[j]).sum())+1} "
              f"per_trade_logfac_pooled={logp[:,j].sum()/nj[:,j].sum():+.5f} "
              f"gross_pooled_mean={g.mean():+.4f} gross_pooled_med={np.median(g):+.4f} "
              f"share_gross_pos={(g>0).mean():.4f} grossonly_logp_mean={grossonly_logp_mean:+.4f} "
              f"cost_drag_logp_mean={logp[:,j].mean()-grossonly_logp_mean:+.4f}", flush=True)
    rep_share2 = hv[:, 2]/hv.sum(axis=1)
    dev2 = dev[:, 2]; e_dev2sq = float((dev2**2).mean())
    print(f"HEAD5847 strat30 cost={c:.5f} slot2 n=20.00 logp_mean={logp[:,2].mean():+.4f} "
          f"logp_med={np.median(logp[:,2]):+.4f} logp_sd={logp[:,2].std(ddof=1):.4f} "
          f"logp_min={logp[:,2].min():+.4f} logp_max={logp[:,2].max():+.4f} "
          f"dev_mean={dev2.mean():+.4f} dev_sd={dev2.std(ddof=1):.4f} "
          f"E_dev2sq={e_dev2sq:.4f} mean_part_share={dev2.mean()**2/e_dev2sq:.4f} "
          f"var_part_share={dev2.var()/e_dev2sq:.4f} hv2_mean={hv_mean[2]:.4f} "
          f"hv_total_mean={hv_mean.sum():.4f} share2={hv_share[2]:.4f} "
          f"rep_share2_med={np.median(rep_share2):.4f} p10={np.percentile(rep_share2,10):.4f} "
          f"p90={np.percentile(rep_share2,90):.4f} min={rep_share2.min():.4f} max={rep_share2.max():.4f} "
          f"rep_rank1_slot2_freq={(np.argmax(hv,axis=1)==2).mean():.4f} "
          f"share2_minus_slot0={hv_share[2]-hv_share[0]:+.4f} "
          f"share2_over_equal125={hv_share[2]/0.125:.4f}", flush=True)

for side in ('B_broad', 'B_joint_elig'):
    for c in COSTS5842:
        r = RES5842[(side, c)]; d = D5837[c][side]
        print(f"RAND2_5847 {side} cost={c:.5f} slot2 n_mean={d['n'][:,2].mean():.2f} "
              f"logp_mean={d['logp'][:,2].mean():+.4f} dev_mean={r['dev'][:,2].mean():+.4f} "
              f"dev_sd={r['dev'][:,2].std(ddof=1):.4f} hv2_mean={r['hv_mean'][2]:.4f} "
              f"hv_total_mean={r['hv_mean'].sum():.4f} share2={r['hv_share'][2]:.4f} "
              f"strat_share2_minus_rand={RES5842[('strat30',c)]['hv_share'][2]-r['hv_share'][2]:+.4f} "
              f"mean_part_share_Edev2={r['dev'][:,2].mean()**2/(r['dev'][:,2]**2).mean():.4f} "
              f"max_share_slot={int(np.argmax(r['hv_share']))}:{r['hv_share'].max():.4f}", flush=True)

# ---- cost-tier decomposition of share2 = hv2 / hv_total (Shapley num/denom) ----
for c0, c1 in ((0.0025, 0.005), (0.005, 0.01), (0.0025, 0.01)):
    r0, r1 = RES5842[('strat30', c0)], RES5842[('strat30', c1)]
    a0, a1 = float(r0['hv_mean'][2]), float(r1['hv_mean'][2])
    b0, b1 = float(r0['hv_mean'].sum()), float(r1['hv_mean'].sum())
    f = lambda a, b: a/b
    num = ((f(a1, b0)-f(a0, b0)) + (f(a1, b1)-f(a0, b1)))/2
    den = ((f(a0, b1)-f(a0, b0)) + (f(a1, b1)-f(a1, b0)))/2
    assert abs(num+den-(f(a1, b1)-f(a0, b0))) < 1e-12
    dev_shift2 = float(r1['dev'][:, 2].mean()-r0['dev'][:, 2].mean())
    n_mean = r0['n_mean']; pred2 = -(n_mean[2]-n_mean.sum()/8.0)*(c1-c0)
    d_hv = r1['hv_mean']-r0['hv_mean']
    print(f"COST5847 strat30 {c0:.5f}->{c1:.5f} share2 {f(a0,b0):.4f}->{f(a1,b1):.4f} "
          f"dshare_pp={(f(a1,b1)-f(a0,b0))*100:+.2f} shapley_num_hv2_pp={num*100:+.2f} "
          f"shapley_den_total_pp={den*100:+.2f} hv2 {a0:.4f}->{a1:.4f} dhv2={a1-a0:+.4f} "
          f"hv_total {b0:.4f}->{b1:.4f} dhv_total={b1-b0:+.4f} "
          f"dev2_mean {r0['dev'][:,2].mean():+.4f}->{r1['dev'][:,2].mean():+.4f} "
          f"dev2_shift={dev_shift2:+.4f} pred_approx={pred2:+.4f} "
          f"logp2_mean {D5837[c0]['strat30']['logp'][:,2].mean():+.4f}->"
          f"{D5837[c1]['strat30']['logp'][:,2].mean():+.4f}", flush=True)
    print(f"DHV5847 strat30 {c0:.5f}->{c1:.5f} dhv_by_slot=" +
          '/'.join(f"{v:+.4f}" for v in d_hv) +
          f" sum={d_hv.sum():+.4f} dhv_slots01={d_hv[:2].sum():+.4f} "
          f"dhv_slot2={d_hv[2]:+.4f} dhv_slots37={d_hv[3:].sum():+.4f}", flush=True)

# ---- slot-2 per-trade composition (unique trades across 30 seeds) ----
inst2 = slot_tr[2]
uniq = {}
for sd, en, i, ex, fr, g in inst2:
    u = uniq.setdefault((en, i), dict(freq=0, ex=set(), gross=g, frac=fr, seeds=set()))
    u['freq'] += 1; u['ex'].add(ex); u['seeds'].add(sd)
    assert abs(u['gross']-g) < 1e-15 and abs(u['frac']-fr) < 1e-15
sets2 = [set((en, i) for sd2, en, i, ex, fr, g in inst2 if sd2 == sd) for sd in range(30)]
pair_inter = [len(sets2[a] & sets2[b]) for a in range(30) for b in range(a+1, 30)]
freq_ctr = Ctr5847(u['freq'] for u in uniq.values())
print(f"UNIQ5847 strat30 slot2 instances30={len(inst2)} unique_trades={len(uniq)} "
      f"distinct_entry_days={len(set(en for en,i in uniq))} distinct_stocks={len(set(i for en,i in uniq))} "
      f"freq_counter={dict(sorted(freq_ctr.items()))} "
      f"instances_in_freq30_trades={sum(u['freq'] for u in uniq.values() if u['freq']==30)} "
      f"distinct_seed_sets={len(set(frozenset(x) for x in sets2))} "
      f"pairwise_intersect_mean={np.mean(pair_inter):.2f} min={min(pair_inter)} max={max(pair_inter)} "
      f"entry_range={days[min(en for en,i in uniq)]}..{days[max(en for en,i in uniq)]} "
      f"target_sh605058_instances={sum(1 for x in inst2 if x[2]==TARGET)} "
      f"target_unique={sum(1 for en,i in uniq if i==TARGET)} "
      f"exit_multi_per_unique={sum(1 for u in uniq.values() if len(u['ex'])>1)}", flush=True)

rows = []
for (en, i), u in uniq.items():
    lf = {c: logfac5847(u['gross'], u['frac'], c) for c in COSTS5842}
    rows.append(dict(en=en, i=i, ex=sorted(u['ex'])[0], freq=u['freq'], gross=u['gross'],
                     lf=lf, contrib1=u['freq']/30.0*lf[0.01]))
rows.sort(key=lambda r: r['contrib1'])
logp2_mean1 = float(D5837[0.01]['strat30']['logp'][:, 2].mean())
assert abs(sum(r['contrib1'] for r in rows) - logp2_mean1) < 1e-12
for rk, r in enumerate(rows):
    print(f"TRADE5847 slot2 rank_worst={rk+1} entry={days[r['en']]} exit={days[r['ex']]} "
          f"code={syms[r['i']]} freq30={r['freq']} gross={r['gross']:+.4f} "
          f"logfac@0.0025={r['lf'][0.0025]:+.4f} logfac@0.005={r['lf'][0.005]:+.4f} "
          f"logfac@0.01={r['lf'][0.01]:+.4f} contrib_mean_logp@0.01={r['contrib1']:+.4f} "
          f"share_of_logp2mean@0.01={r['contrib1']/logp2_mean1:+.4f}", flush=True)
g_all = np.array([x[5] for x in inst2])
lf1_all = np.array([logfac5847(x[5], x[4], 0.01) for x in inst2])
neg_rows = [r for r in rows if r['gross'] < 0]; pos_rows = [r for r in rows if r['gross'] >= 0]
print(f"POOL5847 strat30 slot2 pooled_instances={len(g_all)} gross_mean={g_all.mean():+.4f} "
      f"gross_med={np.median(g_all):+.4f} gross_p10={np.percentile(g_all,10):+.4f} "
      f"gross_p90={np.percentile(g_all,90):+.4f} gross_min={g_all.min():+.4f} gross_max={g_all.max():+.4f} "
      f"share_gross_pos={(g_all>0).mean():.4f} logfac@0.01_mean={lf1_all.mean():+.5f} "
      f"logfac@0.01_med={np.median(lf1_all):+.4f} unique_gross_neg={len(neg_rows)} "
      f"unique_gross_pos={len(pos_rows)} contrib_neg_unique_sum@0.01={sum(r['contrib1'] for r in neg_rows):+.4f} "
      f"contrib_pos_unique_sum@0.01={sum(r['contrib1'] for r in pos_rows):+.4f} "
      f"logp2_mean@0.01={logp2_mean1:+.4f}", flush=True)
for k in (1, 3, 5, 10):
    w = sum(r['contrib1'] for r in rows[:k]); b = sum(r['contrib1'] for r in rows[-k:])
    print(f"CONC5847 slot2 k={k} worst{k}_contrib@0.01={w:+.4f} "
          f"worst{k}_share_of_logp2mean={w/logp2_mean1:.4f} "
          f"best{k}_contrib@0.01={b:+.4f} best{k}_offset_share_abslogp2={b/abs(logp2_mean1):.4f}",
          flush=True)

# position k within slot (chronological), distinctness across seeds
for k in range(20):
    keys = []
    for sd in range(30):
        tr2 = sorted([x for x in inst2 if x[0] == sd], key=lambda x: x[1])
        assert len(tr2) == 20
        keys.append((tr2[k][1], tr2[k][2]))
    ctr = Ctr5847(keys); modal, mf = ctr.most_common(1)[0]
    print(f"POS5847 slot2 k={k} distinct_trades={len(ctr)} modal_freq30={mf} "
          f"modal_entry={days[modal[0]]} modal_code={syms[modal[1]]} "
          f"entry_range={days[min(x[0] for x in keys)]}..{days[max(x[0] for x in keys)]}",
          flush=True)

# ---- per entry-year composition ----
years = sorted(set(yrs[en] for en, i in uniq))
year_logp = {c: 0.0 for c in COSTS5842}
for y in years:
    inst_y = [x for x in inst2 if yrs[x[1]] == y]
    uniq_y = [r for r in rows if yrs[r['en']] == y]
    cnt_seed = [sum(1 for x in inst_y if x[0] == sd) for sd in range(30)]
    g_y = np.array([x[5] for x in inst_y])
    parts = []
    for c in COSTS5842:
        contrib = float(np.mean([sum(logfac5847(x[5], x[4], c) for x in inst_y if x[0] == sd)
                                 for sd in range(30)]))
        year_logp[c] += contrib
        parts.append(f"logp_contrib_mean@{c:.5f}={contrib:+.4f}")
    print(f"YEAR5847 strat30 slot2 entry_year={y} count_per_seed_mean={np.mean(cnt_seed):.2f} "
          f"count_min={min(cnt_seed)} count_max={max(cnt_seed)} instances30={len(inst_y)} "
          f"unique_trades={len(uniq_y)} gross_pooled_mean={g_y.mean():+.4f} "
          f"gross_pooled_med={np.median(g_y):+.4f} share_gross_pos={(g_y>0).mean():.4f} "
          + ' '.join(parts) +
          f" share_of_logp2mean@0.01={float(np.mean([sum(logfac5847(x[5],x[4],0.01) for x in inst_y if x[0]==sd) for sd in range(30)]))/logp2_mean1:+.4f}",
          flush=True)
for c in COSTS5842:
    assert abs(year_logp[c] - float(D5837[c]['strat30']['logp'][:, 2].mean())) < 1e-12, c
print('ASSERT5847 year logp contributions sum to slot2 logp_mean at all 3 costs OK', flush=True)
print('NOTE5847 slot2 accounting only (same seeds/draws as 5842, slot2 halfvar '
      'share 0.4462@1% asserted reproduced); pooled instances overlap across '
      '30 seeds (unique trades printed); slot index is engine fill priority not '
      'an economic label; no slot/cost/trade filter, no threshold scan; '
      'mainboard equal-weight, random drawdown, rolling OOS not rerun unverified; '
      'amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5847 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5847')

# ================= 5852 slot-2 worst-1/3 ex-post deletion accounting =================
# Question: after deleting the worst 1/3 of slot-2 trades (5847 slot 2, halfvar
# share 0.2758/0.3305/0.4462 @0.25/0.5/1%), what happens to slot-2 halfvar
# share and to terminal? EX-POST deletion accounting only: ranking uses
# realised gross, deleted trades are NOT knowable ex ante, this is NOT a
# filter and NOT tradable. Ratio 1/3 is given by the task; no ratio scan.
# Definitions (both printed, neither selected as "best"):
#  A main, per-seed slot-internal: each seed slot2 has 20 trades; rank by
#    realised gross ascending (cost-invariant; logfac ranking identical
#    asserted per cost), delete ceil(20/3)=7 worst per seed (35.0%, rounding
#    up labelled), keep 13.
#  B sensitivity, unique-trade pool: 21 distinct slot2 trades across 30 seeds
#    ranked by gross, delete worst 7 (=21/3 exactly) wherever they appear;
#    both fork trades (sz001282 freq21 / sh605368 freq9) are in the worst 7,
#    so each seed actually loses 6 of 20 (30.0%), keep 14. A and B bracket 1/3.
# Accounting: engine NOT rerun, slots NOT refilled, no redeployment; deleted
# trade fac set to 1 (cash), logp2' = logp2 - sum deleted logfac, other slots
# logp unchanged; term' = mean_j exp(logp_j'); dev'/halfvar recomputed from
# the new 8-slot logp vector, shares renormalised over all 8 slots.
# Same seeds/draws as 5847; formal_pass=0, report only.
import math as _math5852
print('SECTION5852 slot2 worst-third ex-post deletion accounting (5847 verbatim, '
      'EX-POST not a filter not tradable)', flush=True)

# per-seed slot2 trades: (entry, stock, exit, frac, gross)
per_seed2 = {sd: sorted([x[1:] for x in inst2 if x[0] == sd],
                        key=lambda x: x[4]) for sd in range(30)}  # gross asc
for sd in range(30):
    assert len(per_seed2[sd]) == 20
    for c in COSTS5842:  # gross ranking == logfac ranking at every cost
        lf = [logfac5847(x[4], x[3], c) for x in per_seed2[sd]]
        assert lf == sorted(lf), (sd, c)
uniq_sorted5852 = sorted(uniq.items(), key=lambda kv: kv[1]['gross'])
assert len(uniq_sorted5852) == 21
worst7_uniq5852 = set(k for k, u in uniq_sorted5852[:7])
print('DEF5852 A_per_seed delete=ceil(20/3)=7 keep=13 rank=gross_asc '
      '(logfac ranking asserted identical 3 costs) '
      'B_unique_pool delete=7/21 keep_per_seed=14 '
      f'B_worst7_unique=' + ','.join(
          f"{syms[i]}@{days[en]}(g={u['gross']:+.4f},f={u['freq']})"
          for (en, i), u in uniq_sorted5852[:7]), flush=True)
# A deleted union across seeds
unionA5852 = {}
for sd in range(30):
    for en, i, ex, fr, g in per_seed2[sd][:7]:
        unionA5852.setdefault((en, i), [0, g]); unionA5852[(en, i)][0] += 1
print(f"DEF5852 A_deleted_union_unique={len(unionA5852)} " + ','.join(
    f"{syms[i]}@{days[en]}(g={g:+.4f},seeds={n})"
    for (en, i), (n, g) in sorted(unionA5852.items(), key=lambda kv: kv[1][1])),
    flush=True)

def deleted5852(caliber, sd):
    tr = per_seed2[sd]
    if caliber == 'A':
        return tr[:7], tr[7:]
    dele = [x for x in tr if (x[0], x[1]) in worst7_uniq5852]
    keep = [x for x in tr if (x[0], x[1]) not in worst7_uniq5852]
    return dele, keep

for caliber in ('A', 'B'):
    nd = [len(deleted5852(caliber, sd)[0]) for sd in range(30)]
    g_del = np.array([x[4] for sd in range(30)
                      for x in deleted5852(caliber, sd)[0]])
    g_keep = np.array([x[4] for sd in range(30)
                       for x in deleted5852(caliber, sd)[1]])
    print(f"DEL5852 caliber={caliber} deleted_per_seed_min={min(nd)} "
          f"max={max(nd)} mean={np.mean(nd):.2f} instances30={len(g_del)} "
          f"deleted_gross_mean={g_del.mean():+.4f} med={np.median(g_del):+.4f} "
          f"min={g_del.min():+.4f} max={g_del.max():+.4f} "
          f"share_gross_neg={(g_del<0).mean():.4f} "
          f"kept_instances30={len(g_keep)} kept_gross_mean={g_keep.mean():+.4f} "
          f"kept_gross_med={np.median(g_keep):+.4f} "
          f"kept_share_gross_pos={(g_keep>0).mean():.4f}", flush=True)
    for y in (2025, 2026):
        dy = [x for sd in range(30) for x in deleted5852(caliber, sd)[0]
              if yrs[x[0]] == y]
        print(f"DELYEAR5852 caliber={caliber} entry_year={y} "
              f"deleted_per_seed_mean={len(dy)/30:.2f} instances30={len(dy)} "
              f"deleted_gross_mean={np.mean([x[4] for x in dy]):+.4f} "
              f"deleted_logfac_sum_mean@0.01="
              f"{np.mean([sum(logfac5847(x[4],x[3],0.01) for x in deleted5852(caliber,sd)[0] if yrs[x[0]]==y) for sd in range(30)]):+.4f}",
              flush=True)

EXP5852_SHARE2 = {0.0025: 0.2758, 0.005: 0.3305, 0.01: 0.4462}
EXP5852_TERM = {0.0025: 1.1396, 0.005: 1.0970, 0.01: 1.0177}
for caliber in ('A', 'B'):
    for c in COSTS5842:
        d = D5837[c]['strat30']; logp = d['logp'].copy(); term = d['term']
        dev = logp - logp.mean(axis=1, keepdims=True); hv = dev**2/16.0
        hv_mean = hv.mean(axis=0); share = hv_mean/hv_mean.sum()
        assert abs(round(float(share[2]), 4) - EXP5852_SHARE2[c]) < 5e-5
        assert abs(round(float(np.median(term)), 4) - EXP5852_TERM[c]) < 5e-5
        del_lf = np.array([sum(logfac5847(x[4], x[3], c)
                               for x in deleted5852(caliber, sd)[0])
                           for sd in range(30)])
        logp2_new = logp.copy(); logp2_new[:, 2] -= del_lf
        assert np.allclose(logp2_new[:, 2] + del_lf, logp[:, 2],
                           rtol=0, atol=1e-12)
        term_new = np.exp(logp2_new).mean(axis=1)
        assert np.allclose(term_new,
                           term + (np.exp(logp2_new[:, 2])
                                   - np.exp(logp[:, 2]))/8.0,
                           rtol=0, atol=1e-12)
        dev_new = logp2_new - logp2_new.mean(axis=1, keepdims=True)
        hv_new = dev_new**2/16.0
        hv_mean_new = hv_new.mean(axis=0)
        share_new = hv_mean_new/hv_mean_new.sum()
        assert abs(share.sum() - 1) < 1e-12 and abs(share_new.sum() - 1) < 1e-12
        rep_share2_new = hv_new[:, 2]/hv_new.sum(axis=1)
        D_new = np.log(term_new) - logp2_new.mean(axis=1)
        print(f"HEAD5852 caliber={caliber} cost={c:.5f} "
              f"deleted_logfac_sum_mean={del_lf.mean():+.4f} "
              f"deleted_logfac_sum_min={del_lf.min():+.4f} "
              f"max={del_lf.max():+.4f} "
              f"logp2_mean {logp[:,2].mean():+.4f}->{logp2_new[:,2].mean():+.4f} "
              f"dev2_mean {dev[:,2].mean():+.4f}->{dev_new[:,2].mean():+.4f} "
              f"hv2_mean {hv_mean[2]:.4f}->{hv_mean_new[2]:.4f} "
              f"hv_total_mean {hv_mean.sum():.4f}->{hv_mean_new.sum():.4f} "
              f"share2 {share[2]:.4f}->{share_new[2]:.4f} "
              f"dshare2_pp={(share_new[2]-share[2])*100:+.2f} "
              f"rank_share2 {int((share>share[2]).sum())+1}->"
              f"{int((share_new>share_new[2]).sum())+1} "
              f"rep_share2_new_med={np.median(rep_share2_new):.4f} "
              f"p10={np.percentile(rep_share2_new,10):.4f} "
              f"p90={np.percentile(rep_share2_new,90):.4f} "
              f"rep_rank1_slot2_freq_new={(np.argmax(hv_new,axis=1)==2).mean():.4f} "
              f"D_act_mean {d['D_act'].mean():.4f}->{D_new.mean():.4f} "
              f"HHI {float((share**2).sum()):.4f}->{float((share_new**2).sum()):.4f}",
              flush=True)
        print(f"TERM5852 caliber={caliber} cost={c:.5f} "
              f"term_med {np.median(term):.4f}->{np.median(term_new):.4f} "
              f"term_p10 {np.percentile(term,10):.4f}->"
              f"{np.percentile(term_new,10):.4f} "
              f"term_p90 {np.percentile(term,90):.4f}->"
              f"{np.percentile(term_new,90):.4f} "
              f"term_mean {term.mean():.4f}->{term_new.mean():.4f} "
              f"dterm_med={np.median(term_new)-np.median(term):+.4f} "
              f"dterm_mean={(term_new-term).mean():+.4f} "
              f"dlog_term_med={np.median(np.log(term_new)-np.log(term)):+.4f} "
              f"ratio_med={np.median(term_new)/np.median(term):.4f} "
              f"slot2_cap_mean {np.exp(logp[:,2]).mean()/8:.4f}->"
              f"{np.exp(logp2_new[:,2]).mean()/8:.4f} "
              f"share_seeds_term_up={(term_new>term).mean():.4f}", flush=True)
        print(f"SHARES5852 caliber={caliber} cost={c:.5f} share_before=" +
              '/'.join(f"{v:.4f}" for v in share) + " share_after=" +
              '/'.join(f"{v:.4f}" for v in share_new) + " dshare_pp=" +
              '/'.join(f"{v*100:+.2f}" for v in (share_new-share)) +
              f" hv_mean_after=" + '/'.join(f"{v:.4f}" for v in hv_mean_new) +
              f" dev_mean_after=" +
              '/'.join(f"{v:+.4f}" for v in dev_new.mean(axis=0)), flush=True)
print('ASSERT5852 share2 0.2758/0.3305/0.4462 and term_med 1.1396/1.0970/1.0177 '
      'reproduce 5847; logp/term/share identities asserted OK', flush=True)
print('NOTE5852 EX-POST deletion accounting only: worst-third chosen on realised '
      'gross, unknowable ex ante, NOT a filter, NOT tradable, no ratio scan '
      '(1/3 given; A=7/20 per seed, B=7/21 unique bracket it); engine not '
      'rerun, slots not refilled, deleted fac=1 cash, other slots unchanged; '
      'pooled instances overlap across 30 seeds (21 unique slot2 trades); '
      'slot index is engine fill priority not an economic label; mainboard '
      'equal-weight, random drawdown, rolling OOS not rerun unverified; '
      'amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5852 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5852')

# ================= 5857 slot-6 half-variance composition after slot-2 deletion =================
# Question: 5852 ex-post deletion of slot-2 worst 1/3 (A per-seed 7/20, B unique
# 7/21) made slot 6 the largest half-variance slot (share @1% 0.1107 -> A
# 0.3799 / B 0.3867; A three tiers 0.3601/0.3722/0.3799; dev6 mean @1% A
# -0.2554). This item decomposes slot 6 itself: per-seed count / unique trades,
# gross distribution, logp6/dev6/halfvar contribution at 3 costs in orig pool
# vs post-deletion A/B, per entry-year composition, decomposition of the
# share6 rise into denominator shrinkage vs dev6 down-press (Shapley num/den
# as in 5847, plus exact dev-shift identity), and per-seed rank-1 frequency.
# EX-POST deletion accounting background (5852): worst slot-2 trades chosen on
# realised gross, unknowable ex ante, engine not rerun, slots not refilled,
# deleted fac=1; slot-6 trades/logp6 are untouched by the deletion, only the
# slot-mean logp rises so dev6 is pressed down. Report only, NO filter,
# formal_pass=0, no pass claim.
print('SECTION5857 slot6 halfvar composition after slot2 worst-third deletion '
      '(5852 verbatim, EX-POST accounting, report only no filter)', flush=True)

# ---- anchors: reproduce 5852 (orig term med, A/B term med, A/B share vectors) ----
EXP5857_TERM = {'ORIG': {0.0025: 1.1396, 0.005: 1.0970, 0.01: 1.0177},
                'A': {0.0025: 1.2104, 0.005: 1.1674, 0.01: 1.0871},
                'B': {0.0025: 1.2069, 0.005: 1.1636, 0.01: 1.0828}}
EXP5857_SHARE6 = {'ORIG': {0.0025: 0.1685, 0.005: 0.1523, 0.01: 0.1107},
                  'A': {0.0025: 0.3601, 0.005: 0.3722, 0.01: 0.3799},
                  'B': {0.0025: 0.3615, 0.005: 0.3749, 0.01: 0.3867}}
EXP5857_SHARES_A = {0.0025: (0.3076, 0.1144, 0.0747, 0.1197, 0.0063, 0.0060, 0.3601, 0.0111),
                    0.005: (0.2739, 0.0994, 0.0896, 0.1472, 0.0048, 0.0027, 0.3722, 0.0102),
                    0.01: (0.1834, 0.0633, 0.1272, 0.2191, 0.0017, 0.0003, 0.3799, 0.0251)}

def logp5857(caliber, c):
    """8-slot logp matrix (30 x 8) for ORIG / post-deletion A / B at cost c,
    plus deleted slot-2 logfac sum per seed (zeros for ORIG)."""
    logp = D5837[c]['strat30']['logp'].copy()
    if caliber == 'ORIG':
        return logp, np.zeros(30)
    del_lf = np.array([sum(logfac5847(x[4], x[3], c)
                           for x in deleted5852(caliber, sd)[0])
                       for sd in range(30)])
    logp[:, 2] -= del_lf
    return logp, del_lf

RES5857 = {}
for caliber in ('ORIG', 'A', 'B'):
    for c in COSTS5842:
        logp, del_lf = logp5857(caliber, c)
        term = np.exp(logp).mean(axis=1)
        dev = logp - logp.mean(axis=1, keepdims=True)
        hv = dev**2/16.0
        hv_mean = hv.mean(axis=0); share = hv_mean/hv_mean.sum()
        assert abs(share.sum() - 1) < 1e-12
        assert abs(round(float(np.median(term)), 4)
                   - EXP5857_TERM[caliber][c]) < 5e-5, (caliber, c)
        assert abs(round(float(share[6]), 4)
                   - EXP5857_SHARE6[caliber][c]) < 5e-5, (caliber, c)
        if caliber == 'A':
            for j in range(8):
                assert abs(round(float(share[j]), 4)
                           - EXP5857_SHARES_A[c][j]) < 5e-5, (c, j)
        RES5857[(caliber, c)] = dict(logp=logp, dev=dev, hv=hv, hv_mean=hv_mean,
                                     share=share, term=term, del_lf=del_lf)
assert abs(round(float(RES5857[('A', 0.01)]['dev'][:, 6].mean()), 4)
           - (-0.2554)) < 5e-5
# slot-6 logp untouched by deletion; dev6 shift identity dev6' = dev6 + del_lf/8
for caliber in ('A', 'B'):
    for c in COSTS5842:
        r0, r1 = RES5857[('ORIG', c)], RES5857[(caliber, c)]
        assert np.allclose(r1['logp'][:, 6], r0['logp'][:, 6], rtol=0, atol=1e-12)
        assert np.allclose(r1['dev'][:, 6] - r0['dev'][:, 6],
                           r1['del_lf']/8.0, rtol=0, atol=1e-12)
        for j in (0, 1, 3, 4, 5, 7):
            assert np.allclose(r1['dev'][:, j] - r0['dev'][:, j],
                               r1['del_lf']/8.0, rtol=0, atol=1e-12)
        assert np.allclose(r1['dev'][:, 2] - r0['dev'][:, 2],
                           -7.0*r1['del_lf']/8.0, rtol=0, atol=1e-12)
print('ASSERT5857 orig term_med 1.1396/1.0970/1.0177, A term_med '
      '1.2104/1.1674/1.0871, B term_med 1.2069/1.1636/1.0828, share6 orig '
      '0.1685/0.1523/0.1107 A 0.3601/0.3722/0.3799 B 0.3615/0.3749/0.3867, '
      'A full share vectors 3 costs, dev6_mean A@1% -0.2554 reproduce 5852; '
      'logp6-unchanged and dev-shift identities asserted OK', flush=True)

# ---- slot-6 trade composition (unique trades across 30 seeds) ----
inst6 = slot_tr[6]   # (seed, entry, stock, exit, frac, gross)
uniq6 = {}
for sd, en, i, ex, fr, g in inst6:
    u = uniq6.setdefault((en, i), dict(freq=0, ex=set(), gross=g, frac=fr, seeds=set()))
    u['freq'] += 1; u['ex'].add(ex); u['seeds'].add(sd)
    assert abs(u['gross']-g) < 1e-15 and abs(u['frac']-fr) < 1e-15
sets6 = [set((en, i) for sd2, en, i, ex, fr, g in inst6 if sd2 == sd)
         for sd in range(30)]
n6_seed = [len([x for x in inst6 if x[0] == sd]) for sd in range(30)]
pair_inter6 = [len(sets6[a] & sets6[b]) for a in range(30) for b in range(a+1, 30)]
freq_ctr6 = Ctr5847(u['freq'] for u in uniq6.values())
print(f"UNIQ5857 strat30 slot6 n_per_seed_min={min(n6_seed)} max={max(n6_seed)} "
      f"mean={np.mean(n6_seed):.2f} instances30={len(inst6)} "
      f"unique_trades={len(uniq6)} "
      f"distinct_entry_days={len(set(en for en, i in uniq6))} "
      f"distinct_stocks={len(set(i for en, i in uniq6))} "
      f"freq_counter={dict(sorted(freq_ctr6.items()))} "
      f"instances_in_freq30_trades={sum(u['freq'] for u in uniq6.values() if u['freq'] == 30)} "
      f"distinct_seed_sets={len(set(frozenset(x) for x in sets6))} "
      f"pairwise_intersect_mean={np.mean(pair_inter6):.2f} "
      f"min={min(pair_inter6)} max={max(pair_inter6)} "
      f"entry_range={days[min(en for en, i in uniq6)]}..{days[max(en for en, i in uniq6)]} "
      f"target_sh605058_instances={sum(1 for x in inst6 if x[2] == TARGET)} "
      f"target_unique={sum(1 for en, i in uniq6 if i == TARGET)} "
      f"exit_multi_per_unique={sum(1 for u in uniq6.values() if len(u['ex']) > 1)}",
      flush=True)

rows6 = []
for (en, i), u in uniq6.items():
    lf = {c: logfac5847(u['gross'], u['frac'], c) for c in COSTS5842}
    rows6.append(dict(en=en, i=i, ex=sorted(u['ex'])[0], freq=u['freq'],
                      gross=u['gross'], lf=lf,
                      contrib1=u['freq']/30.0*lf[0.01]))
rows6.sort(key=lambda r: r['gross'])   # worst -> best
logp6_mean1 = float(RES5857[('ORIG', 0.01)]['logp'][:, 6].mean())
assert abs(sum(r['contrib1'] for r in rows6) - logp6_mean1) < 1e-12
for rk, r in enumerate(rows6):
    print(f"TRADE5857 slot6 rank_worst={rk+1} entry={days[r['en']]} "
          f"exit={days[r['ex']]} code={syms[r['i']]} freq30={r['freq']} "
          f"gross={r['gross']:+.4f} logfac@0.0025={r['lf'][0.0025]:+.4f} "
          f"logfac@0.005={r['lf'][0.005]:+.4f} logfac@0.01={r['lf'][0.01]:+.4f} "
          f"contrib_mean_logp@0.01={r['contrib1']:+.4f} "
          f"share_of_logp6mean@0.01={r['contrib1']/logp6_mean1:+.4f}", flush=True)
g6_all = np.array([x[5] for x in inst6])
g6_uniq = np.array([r['gross'] for r in rows6])
lf6_1 = np.array([logfac5847(x[5], x[4], 0.01) for x in inst6])
neg6 = [r for r in rows6 if r['gross'] < 0]; pos6 = [r for r in rows6 if r['gross'] >= 0]
print(f"POOL5857 strat30 slot6 pooled_instances={len(g6_all)} "
      f"gross_mean={g6_all.mean():+.4f} gross_med={np.median(g6_all):+.4f} "
      f"gross_p10={np.percentile(g6_all, 10):+.4f} "
      f"gross_p90={np.percentile(g6_all, 90):+.4f} "
      f"gross_min={g6_all.min():+.4f} gross_max={g6_all.max():+.4f} "
      f"share_gross_pos={(g6_all > 0).mean():.4f} "
      f"unique_gross_mean={g6_uniq.mean():+.4f} "
      f"unique_gross_med={np.median(g6_uniq):+.4f} "
      f"unique_share_gross_pos={(g6_uniq > 0).mean():.4f} "
      f"logfac@0.01_mean={lf6_1.mean():+.5f} "
      f"logfac@0.01_med={np.median(lf6_1):+.4f} "
      f"unique_gross_neg={len(neg6)} unique_gross_pos={len(pos6)} "
      f"contrib_neg_unique_sum@0.01={sum(r['contrib1'] for r in neg6):+.4f} "
      f"contrib_pos_unique_sum@0.01={sum(r['contrib1'] for r in pos6):+.4f} "
      f"logp6_mean@0.01={logp6_mean1:+.4f}", flush=True)
for k in (1, 2):
    w = sum(r['contrib1'] for r in rows6[:k])
    b = sum(r['contrib1'] for r in rows6[-k:])
    print(f"CONC5857 slot6 k={k} worst{k}_contrib@0.01={w:+.4f} "
          f"worst{k}_share_of_logp6mean={w/logp6_mean1:.4f} "
          f"best{k}_contrib@0.01={b:+.4f} "
          f"best{k}_offset_share_abslogp6={b/abs(logp6_mean1):.4f}", flush=True)

# chronological position k within slot 6, distinctness across seeds
for k in range(max(n6_seed)):
    keys = []
    for sd in range(30):
        tr6 = sorted([x for x in inst6 if x[0] == sd], key=lambda x: x[1])
        if k < len(tr6):
            keys.append((tr6[k][1], tr6[k][2]))
    ctr = Ctr5847(keys); modal, mf = ctr.most_common(1)[0]
    print(f"POS5857 slot6 k={k} seeds_with_kth={len(keys)} "
          f"distinct_trades={len(ctr)} modal_freq30={mf} "
          f"modal_entry={days[modal[0]]} modal_code={syms[modal[1]]} "
          f"entry_range={days[min(x[0] for x in keys)]}..{days[max(x[0] for x in keys)]}",
          flush=True)

# ---- per entry-year composition of slot 6 (logp6 unchanged by deletion) ----
years6 = sorted(set(yrs[en] for en, i in uniq6))
year_logp6 = {c: 0.0 for c in COSTS5842}
for y in years6:
    inst_y = [x for x in inst6 if yrs[x[1]] == y]
    uniq_y = [r for r in rows6 if yrs[r['en']] == y]
    cnt_seed = [sum(1 for x in inst_y if x[0] == sd) for sd in range(30)]
    g_y = np.array([x[5] for x in inst_y])
    parts = []
    for c in COSTS5842:
        contrib = float(np.mean([sum(logfac5847(x[5], x[4], c)
                                     for x in inst_y if x[0] == sd)
                                 for sd in range(30)]))
        year_logp6[c] += contrib
        parts.append(f"logp_contrib_mean@{c:.5f}={contrib:+.4f}")
    print(f"YEAR5857 strat30 slot6 entry_year={y} "
          f"count_per_seed_mean={np.mean(cnt_seed):.2f} "
          f"count_min={min(cnt_seed)} count_max={max(cnt_seed)} "
          f"instances30={len(inst_y)} unique_trades={len(uniq_y)} "
          f"gross_pooled_mean={g_y.mean():+.4f} "
          f"gross_pooled_med={np.median(g_y):+.4f} "
          f"gross_pooled_p10={np.percentile(g_y, 10):+.4f} "
          f"gross_pooled_p90={np.percentile(g_y, 90):+.4f} "
          f"share_gross_pos={(g_y > 0).mean():.4f} "
          + ' '.join(parts) +
          f" share_of_logp6mean@0.01="
          f"{float(np.mean([sum(logfac5847(x[5], x[4], 0.01) for x in inst_y if x[0] == sd) for sd in range(30)]))/logp6_mean1:+.4f}",
          flush=True)
for c in COSTS5842:
    assert abs(year_logp6[c]
               - float(RES5857[('ORIG', c)]['logp'][:, 6].mean())) < 1e-12, c
print('ASSERT5857 year logp contributions sum to slot6 logp_mean at all 3 costs OK',
      flush=True)

# ---- head: logp6/dev6/hv6/share6 by caliber x cost ----
for caliber in ('ORIG', 'A', 'B'):
    for c in COSTS5842:
        r = RES5857[(caliber, c)]
        logp, dev, hv = r['logp'], r['dev'], r['hv']
        hv_mean, share = r['hv_mean'], r['share']
        rep_share6 = hv[:, 6]/hv.sum(axis=1)
        dev6 = dev[:, 6]; e_dev6sq = float((dev6**2).mean())
        others = [share[j] for j in range(8) if j != 6]
        print(f"HEAD5857 caliber={caliber} cost={c:.5f} slot6 "
              f"n_mean={np.mean(n6_seed):.2f} "
              f"logp6_mean={logp[:, 6].mean():+.4f} "
              f"logp6_med={np.median(logp[:, 6]):+.4f} "
              f"logp6_sd={logp[:, 6].std(ddof=1):.4f} "
              f"logp6_min={logp[:, 6].min():+.4f} logp6_max={logp[:, 6].max():+.4f} "
              f"slotmean_logp_mean={logp.mean(axis=1).mean():+.4f} "
              f"dev6_mean={dev6.mean():+.4f} dev6_sd={dev6.std(ddof=1):.4f} "
              f"E_dev6sq={e_dev6sq:.4f} "
              f"mean_part_share={dev6.mean()**2/e_dev6sq:.4f} "
              f"var_part_share={dev6.var()/e_dev6sq:.4f} "
              f"hv6_mean={hv_mean[6]:.4f} hv_total_mean={hv_mean.sum():.4f} "
              f"share6={share[6]:.4f} "
              f"rank_share6={int((share > share[6]).sum())+1} "
              f"share6_minus_max_other={share[6]-max(others):+.4f} "
              f"share6_over_equal125={share[6]/0.125:.4f} "
              f"rep_share6_med={np.median(rep_share6):.4f} "
              f"p10={np.percentile(rep_share6, 10):.4f} "
              f"p90={np.percentile(rep_share6, 90):.4f} "
              f"min={rep_share6.min():.4f} max={rep_share6.max():.4f} "
              f"rep_rank1_slot6_freq={(np.argmax(hv, axis=1) == 6).mean():.4f} "
              f"slot6_cap_mean={np.exp(logp[:, 6]).mean()/8:.4f} "
              f"term_med={np.median(r['term']):.4f}", flush=True)
        print(f"SHARES5857 caliber={caliber} cost={c:.5f} share=" +
              '/'.join(f"{v:.4f}" for v in share) +
              " hv_mean=" + '/'.join(f"{v:.4f}" for v in hv_mean) +
              " dev_mean=" + '/'.join(f"{v:+.4f}" for v in dev.mean(axis=0)),
              flush=True)

# ---- decomposition of share6 rise ORIG -> A/B: Shapley num (hv6, dev6
# down-press) vs den (hv_total shrinkage), exact dev-shift identity ----
for caliber in ('A', 'B'):
    for c in COSTS5842:
        r0, r1 = RES5857[('ORIG', c)], RES5857[(caliber, c)]
        a0, a1 = float(r0['hv_mean'][6]), float(r1['hv_mean'][6])
        b0, b1 = float(r0['hv_mean'].sum()), float(r1['hv_mean'].sum())
        f = lambda a, b: a/b
        num = ((f(a1, b0)-f(a0, b0)) + (f(a1, b1)-f(a0, b1)))/2
        den = ((f(a0, b1)-f(a0, b0)) + (f(a1, b1)-f(a1, b0)))/2
        assert abs(num+den-(f(a1, b1)-f(a0, b0))) < 1e-12
        d_hv = r1['hv_mean']-r0['hv_mean']
        dev6_shift = float(r1['dev'][:, 6].mean()-r0['dev'][:, 6].mean())
        pred_shift = float(r1['del_lf'].mean()/8.0)
        assert abs(dev6_shift-pred_shift) < 1e-12
        e0 = float((r0['dev'][:, 6]**2).mean()); e1 = float((r1['dev'][:, 6]**2).mean())
        print(f"DECOMP5857 caliber={caliber} cost={c:.5f} "
              f"share6 {f(a0, b0):.4f}->{f(a1, b1):.4f} "
              f"dshare_pp={(f(a1, b1)-f(a0, b0))*100:+.2f} "
              f"shapley_num_hv6_pp={num*100:+.2f} "
              f"shapley_den_total_pp={den*100:+.2f} "
              f"num_share_of_rise={num/(f(a1, b1)-f(a0, b0)):.4f} "
              f"den_share_of_rise={den/(f(a1, b1)-f(a0, b0)):.4f} "
              f"only_num_share={f(a1, b0):.4f} only_den_share={f(a0, b1):.4f} "
              f"hv6 {a0:.4f}->{a1:.4f} dhv6={a1-a0:+.4f} "
              f"hv_total {b0:.4f}->{b1:.4f} dhv_total={b1-b0:+.4f} "
              f"dhv_slot2={d_hv[2]:+.4f} dhv_slot6={d_hv[6]:+.4f} "
              f"dhv_others6={d_hv.sum()-d_hv[2]-d_hv[6]:+.4f} "
              f"dev6_mean {r0['dev'][:, 6].mean():+.4f}->{r1['dev'][:, 6].mean():+.4f} "
              f"dev6_shift={dev6_shift:+.4f} pred_del_lf_over8={pred_shift:+.4f} "
              f"deleted_logfac_sum_mean={r1['del_lf'].mean():+.4f} "
              f"slotmean_logp_shift={-pred_shift:+.4f} "
              f"E_dev6sq {e0:.4f}->{e1:.4f} "
              f"mean_part {r0['dev'][:, 6].mean()**2:.4f}->"
              f"{r1['dev'][:, 6].mean()**2:.4f} "
              f"var_part {r0['dev'][:, 6].var():.6f}->{r1['dev'][:, 6].var():.6f} "
              f"logp6_mean_unchanged={r0['logp'][:, 6].mean():+.4f}", flush=True)

# ---- cost-tier change of share6 within each caliber (Shapley num/den) ----
for caliber in ('ORIG', 'A', 'B'):
    for c0, c1 in ((0.0025, 0.005), (0.005, 0.01), (0.0025, 0.01)):
        r0, r1 = RES5857[(caliber, c0)], RES5857[(caliber, c1)]
        a0, a1 = float(r0['hv_mean'][6]), float(r1['hv_mean'][6])
        b0, b1 = float(r0['hv_mean'].sum()), float(r1['hv_mean'].sum())
        f = lambda a, b: a/b
        num = ((f(a1, b0)-f(a0, b0)) + (f(a1, b1)-f(a0, b1)))/2
        den = ((f(a0, b1)-f(a0, b0)) + (f(a1, b1)-f(a1, b0)))/2
        assert abs(num+den-(f(a1, b1)-f(a0, b0))) < 1e-12
        print(f"COST5857 caliber={caliber} {c0:.5f}->{c1:.5f} "
              f"share6 {f(a0, b0):.4f}->{f(a1, b1):.4f} "
              f"dshare_pp={(f(a1, b1)-f(a0, b0))*100:+.2f} "
              f"shapley_num_hv6_pp={num*100:+.2f} "
              f"shapley_den_total_pp={den*100:+.2f} "
              f"hv6 {a0:.4f}->{a1:.4f} hv_total {b0:.4f}->{b1:.4f} "
              f"dev6_mean {r0['dev'][:, 6].mean():+.4f}->{r1['dev'][:, 6].mean():+.4f} "
              f"logp6_mean {r0['logp'][:, 6].mean():+.4f}->{r1['logp'][:, 6].mean():+.4f} "
              f"rep_rank1_slot6_freq {(np.argmax(r0['hv'], axis=1) == 6).mean():.4f}->"
              f"{(np.argmax(r1['hv'], axis=1) == 6).mean():.4f}", flush=True)

print('NOTE5857 slot6 composition under EX-POST slot2 deletion accounting only: '
      'slot6 trades/logp6 untouched, share6 rise is renormalisation (hv_total '
      'shrinkage) plus dev6 down-press from slot-mean logp rise, NOT slot6 '
      'deterioration and NOT a filter/tradable signal; worst slot2 trades '
      'unknowable ex ante, engine not rerun, slots not refilled; pooled '
      'instances overlap across 30 seeds (unique slot6 trades printed); slot '
      'index is engine fill priority not an economic label; mainboard '
      'equal-weight, random drawdown, rolling OOS not rerun unverified; '
      'amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5857 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5857')

# ================= 5862 slot-6 worst-trade (sz000031) ex-post deletion =================
# Question: 5857 slot 6 has 5 trades, worst sz000031@2026-05-06 gross -0.1100
# (freq 30/30, share6 orig 0.1107 -> A 0.3799 / B 0.3867 @1% after 5852 slot-2
# deletion). This item deletes that ONE worst slot-6 trade ex post and reports
# renormalised half-variance shares of ALL 8 slots + terminal change, 3 costs.
# EX-POST accounting only: worst trade chosen on realised gross, unknowable
# ex ante, NOT tradable, NOT a filter, no rule derived.
# Deletion caliber (frozen): applied separately on top of each 5857 base
# caliber ORIG / A / B (A/B already carry the 5852 slot-2 deletion); engine
# NOT rerun, slot NOT refilled, deleted trade fac=1 (cash), logp6' = logp6 -
# logfac_worst (same in all 30 seeds, freq30), other slots logp unchanged;
# term' = mean_j exp(logp_j'), dev'/halfvar recomputed, shares renormalised.
# Anchors first: assert reproduce 5857 (term med + share6, ORIG/A/B x 3 costs).
print('SECTION5862 slot6 worst-trade sz000031 ex-post deletion renormalisation '
      '(5857 verbatim, EX-POST accounting, report only no filter)', flush=True)

EXP5862_TERM = {'ORIG': {0.0025: 1.1396, 0.005: 1.0970, 0.01: 1.0177},
                'A': {0.0025: 1.2104, 0.005: 1.1674, 0.01: 1.0871},
                'B': {0.0025: 1.2069, 0.005: 1.1636, 0.01: 1.0828}}
EXP5862_SHARE6 = {'ORIG': {0.0025: 0.1685, 0.005: 0.1523, 0.01: 0.1107},
                  'A': {0.0025: 0.3601, 0.005: 0.3722, 0.01: 0.3799},
                  'B': {0.0025: 0.3615, 0.005: 0.3749, 0.01: 0.3867}}
for caliber in ('ORIG', 'A', 'B'):
    for c in COSTS5842:
        r = RES5857[(caliber, c)]
        assert abs(round(float(np.median(r['term'])), 4)
                   - EXP5862_TERM[caliber][c]) < 5e-5, (caliber, c)
        assert abs(round(float(r['share'][6]), 4)
                   - EXP5862_SHARE6[caliber][c]) < 5e-5, (caliber, c)
print('ASSERT5862 reproduce 5857 anchors: term_med ORIG 1.1396/1.0970/1.0177 '
      'A 1.2104/1.1674/1.0871 B 1.2069/1.1636/1.0828; share6 ORIG '
      '0.1685/0.1523/0.1107 A 0.3601/0.3722/0.3799 B 0.3615/0.3749/0.3867 '
      '@0.25/0.5/1% OK', flush=True)

# ---- identify the deleted trade: slot-6 worst by realised gross (5857 rows6) ----
worst6 = rows6[0]
assert syms[worst6['i']] == 'sz000031' and worst6['freq'] == 30
assert abs(round(worst6['gross'], 4) - (-0.1100)) < 5e-5
assert days[worst6['en']] == '2026-05-06' and len(rows6) == 5
assert all(worst6['gross'] < r['gross'] for r in rows6[1:])
keep6 = rows6[1:]
g_keep6 = np.array([r['gross'] for r in keep6])
print(f"DEF5862 delete_slot6_worst code={syms[worst6['i']]} "
      f"entry={days[worst6['en']]} exit={days[worst6['ex']]} freq30={worst6['freq']} "
      f"gross={worst6['gross']:+.4f} "
      + ' '.join(f"logfac@{c:.5f}={worst6['lf'][c]:+.4f}" for c in COSTS5842)
      + f" kept_slot6_trades={len(keep6)} kept_gross_mean={g_keep6.mean():+.4f} "
      f"kept_gross_med={np.median(g_keep6):+.4f} "
      f"kept_gross_min={g_keep6.min():+.4f} kept_gross_max={g_keep6.max():+.4f} "
      f"kept_share_gross_pos={(g_keep6 > 0).mean():.4f} "
      f"caliber=fac1_no_refill_on_ORIG_A_B_separately", flush=True)
for y in sorted(set(yrs[r['en']] for r in rows6)):
    ky = [r for r in keep6 if yrs[r['en']] == y]
    ay = [r for r in rows6 if yrs[r['en']] == y]
    print(f"YEAR5862 slot6 entry_year={y} trades_before={len(ay)} "
          f"trades_after_delete={len(ky)} "
          + ' '.join(f"logp6_contrib@{c:.5f} "
                     f"{sum(r['lf'][c] for r in ay):+.4f}->"
                     f"{sum(r['lf'][c] for r in ky):+.4f}" for c in COSTS5842),
          flush=True)

RES5862 = {}
for caliber in ('ORIG', 'A', 'B'):
    for c in COSTS5842:
        r0 = RES5857[(caliber, c)]
        lf_w = worst6['lf'][c]
        logp_new = r0['logp'].copy()
        logp_new[:, 6] -= lf_w
        # identities: only slot6 logp moves, by -lf_w, identical all seeds
        assert np.allclose(logp_new[:, 6] - r0['logp'][:, 6], -lf_w,
                           rtol=0, atol=1e-12)
        for j in range(8):
            if j != 6:
                assert np.allclose(logp_new[:, j], r0['logp'][:, j],
                                   rtol=0, atol=1e-12)
        term_new = np.exp(logp_new).mean(axis=1)
        assert np.allclose(term_new,
                           r0['term'] + (np.exp(logp_new[:, 6])
                                         - np.exp(r0['logp'][:, 6]))/8.0,
                           rtol=0, atol=1e-12)
        dev_new = logp_new - logp_new.mean(axis=1, keepdims=True)
        # dev shift identities: dev6' = dev6 - 7*lf_w/8; dev_j' = dev_j + lf_w/8
        assert np.allclose(dev_new[:, 6] - r0['dev'][:, 6], -7.0*lf_w/8.0,
                           rtol=0, atol=1e-12)
        for j in range(8):
            if j != 6:
                assert np.allclose(dev_new[:, j] - r0['dev'][:, j], lf_w/8.0,
                                   rtol=0, atol=1e-12)
        hv_new = dev_new**2/16.0
        hv_mean_new = hv_new.mean(axis=0)
        share_new = hv_mean_new/hv_mean_new.sum()
        assert abs(share_new.sum() - 1) < 1e-12
        RES5862[(caliber, c)] = dict(logp=logp_new, dev=dev_new, hv=hv_new,
                                     hv_mean=hv_mean_new, share=share_new,
                                     term=term_new, lf_w=lf_w)
        share0, hv0 = r0['share'], r0['hv_mean']
        rep6_new = hv_new[:, 6]/hv_new.sum(axis=1)
        rep6_old = r0['hv'][:, 6]/r0['hv'].sum(axis=1)
        maxslot_new = int(np.argmax(share_new)); maxslot_old = int(np.argmax(share0))
        # Shapley num/den for share6 change (5847/5857 caliber)
        a0, a1 = float(hv0[6]), float(hv_mean_new[6])
        b0, b1 = float(hv0.sum()), float(hv_mean_new.sum())
        f = lambda a, b: a/b
        num = ((f(a1, b0)-f(a0, b0)) + (f(a1, b1)-f(a0, b1)))/2
        den = ((f(a0, b1)-f(a0, b0)) + (f(a1, b1)-f(a1, b0)))/2
        assert abs(num+den-(f(a1, b1)-f(a0, b0))) < 1e-12
        d_hv = hv_mean_new - hv0
        print(f"HEAD5862 base={caliber} cost={c:.5f} deleted_logfac={lf_w:+.4f} "
              f"logp6_mean {r0['logp'][:,6].mean():+.4f}->{logp_new[:,6].mean():+.4f} "
              f"slotmean_logp_mean {r0['logp'].mean(axis=1).mean():+.4f}->"
              f"{logp_new.mean(axis=1).mean():+.4f} "
              f"dev6_mean {r0['dev'][:,6].mean():+.4f}->{dev_new[:,6].mean():+.4f} "
              f"dev6_shift={dev_new[:,6].mean()-r0['dev'][:,6].mean():+.4f} "
              f"pred_-7lf_over8={-7.0*lf_w/8.0:+.4f} "
              f"hv6_mean {a0:.4f}->{a1:.4f} hv_total_mean {b0:.4f}->{b1:.4f} "
              f"share6 {share0[6]:.4f}->{share_new[6]:.4f} "
              f"dshare6_pp={(share_new[6]-share0[6])*100:+.2f} "
              f"shapley_num_hv6_pp={num*100:+.2f} shapley_den_total_pp={den*100:+.2f} "
              f"rank_share6 {int((share0>share0[6]).sum())+1}->"
              f"{int((share_new>share_new[6]).sum())+1} "
              f"max_share_slot {maxslot_old}:{share0[maxslot_old]:.4f}->"
              f"{maxslot_new}:{share_new[maxslot_new]:.4f} "
              f"rep_share6_med {np.median(rep6_old):.4f}->{np.median(rep6_new):.4f} "
              f"rep_share6_p90_new={np.percentile(rep6_new,90):.4f} "
              f"rep_rank1_slot6_freq {(np.argmax(r0['hv'],axis=1)==6).mean():.4f}->"
              f"{(np.argmax(hv_new,axis=1)==6).mean():.4f} "
              f"HHI {float((share0**2).sum()):.4f}->{float((share_new**2).sum()):.4f} "
              f"slot6_cap_mean {np.exp(r0['logp'][:,6]).mean()/8:.4f}->"
              f"{np.exp(logp_new[:,6]).mean()/8:.4f}", flush=True)
        print(f"TERM5862 base={caliber} cost={c:.5f} "
              f"term_med {np.median(r0['term']):.4f}->{np.median(term_new):.4f} "
              f"term_p10 {np.percentile(r0['term'],10):.4f}->"
              f"{np.percentile(term_new,10):.4f} "
              f"term_p90 {np.percentile(r0['term'],90):.4f}->"
              f"{np.percentile(term_new,90):.4f} "
              f"term_mean {r0['term'].mean():.4f}->{term_new.mean():.4f} "
              f"dterm_med={np.median(term_new)-np.median(r0['term']):+.4f} "
              f"dterm_mean={(term_new-r0['term']).mean():+.4f} "
              f"dlog_term_med={np.median(np.log(term_new)-np.log(r0['term'])):+.4f} "
              f"ratio_med={np.median(term_new)/np.median(r0['term']):.4f} "
              f"share_seeds_term_up={(term_new>r0['term']).mean():.4f}",
              flush=True)
        print(f"SHARES5862 base={caliber} cost={c:.5f} share_before=" +
              '/'.join(f"{v:.4f}" for v in share0) + " share_after=" +
              '/'.join(f"{v:.4f}" for v in share_new) + " dshare_pp=" +
              '/'.join(f"{v*100:+.2f}" for v in (share_new-share0)) +
              " hv_mean_before=" + '/'.join(f"{v:.4f}" for v in hv0) +
              " hv_mean_after=" + '/'.join(f"{v:.4f}" for v in hv_mean_new) +
              " dhv=" + '/'.join(f"{v:+.4f}" for v in d_hv) +
              " dev_mean_after=" +
              '/'.join(f"{v:+.4f}" for v in dev_new.mean(axis=0)), flush=True)

# ---- cost-tier change of share6 after deletion, within each base caliber ----
for caliber in ('ORIG', 'A', 'B'):
    for c0, c1 in ((0.0025, 0.005), (0.005, 0.01), (0.0025, 0.01)):
        r0, r1 = RES5862[(caliber, c0)], RES5862[(caliber, c1)]
        a0, a1 = float(r0['hv_mean'][6]), float(r1['hv_mean'][6])
        b0, b1 = float(r0['hv_mean'].sum()), float(r1['hv_mean'].sum())
        f = lambda a, b: a/b
        num = ((f(a1, b0)-f(a0, b0)) + (f(a1, b1)-f(a0, b1)))/2
        den = ((f(a0, b1)-f(a0, b0)) + (f(a1, b1)-f(a1, b0)))/2
        assert abs(num+den-(f(a1, b1)-f(a0, b0))) < 1e-12
        print(f"COST5862 base={caliber} {c0:.5f}->{c1:.5f} "
              f"share6_after {f(a0,b0):.4f}->{f(a1,b1):.4f} "
              f"dshare_pp={(f(a1,b1)-f(a0,b0))*100:+.2f} "
              f"shapley_num_hv6_pp={num*100:+.2f} "
              f"shapley_den_total_pp={den*100:+.2f} "
              f"hv6 {a0:.4f}->{a1:.4f} hv_total {b0:.4f}->{b1:.4f} "
              f"dev6_mean {r0['dev'][:,6].mean():+.4f}->{r1['dev'][:,6].mean():+.4f} "
              f"logp6_mean {r0['logp'][:,6].mean():+.4f}->{r1['logp'][:,6].mean():+.4f} "
              f"term_med {np.median(r0['term']):.4f}->{np.median(r1['term']):.4f}",
              flush=True)

print('NOTE5862 EX-POST deletion accounting only: sz000031 chosen as slot6 worst '
      'on realised gross, unknowable ex ante, NOT a filter, NOT tradable, no '
      'rule derived; applied on ORIG/A/B bases separately (A/B already carry '
      '5852 slot2 deletion), engine not rerun, slot not refilled, deleted '
      'fac=1 cash, other slots logp unchanged, shares renormalised over 8 '
      'slots; slot6 is 5 specific trades (30 seeds identical set), slot index '
      'is engine fill priority not an economic label; mainboard equal-weight, '
      'drawdown/weekly-t/random-pctile after deletion, rolling OOS not rerun '
      'unverified; amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5862 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5862')

# ================= 5867 slot-3 composition after sz000031 deletion =================
# Question: 5862 ex-post deletion of slot-6 worst sz000031 made slot 3 the
# largest half-variance slot in A/B @1% (share3 A 0.3645 / B 0.3734; @0.25/0.5%
# max slot still 0). This item decomposes slot 3 itself: per-seed count /
# unique trades / freq, gross + logfac composition (per trade, pooled, per
# entry-year), and share3 across cost tiers after deletion (Shapley num hv3 /
# den hv_total), in ORIG / A / B, before vs after the 5862 deletion.
# EX-POST accounting background (5852+5862): slot-2 worst-third and slot-6
# worst trade chosen on realised gross, unknowable ex ante, engine not rerun,
# slots not refilled, deleted fac=1. Slot-3 trades/logp3 are untouched by
# BOTH deletions; only slot-mean logp rises, pressing dev3 down, and hv_total
# shrinks, renormalising share3 up. Report only, NO filter, formal_pass=0.
print('SECTION5867 slot3 composition after sz000031 deletion '
      '(5862 verbatim, EX-POST accounting, report only no filter)', flush=True)

# ---- anchors: reproduce 5862 (after-deletion term med, dterm, share3/6) ----
EXP5867_TERM_AFTER = {'ORIG': {0.0025: 1.1533, 0.005: 1.1108, 0.01: 1.0319},
                      'A': {0.0025: 1.2241, 0.005: 1.1813, 0.01: 1.1013},
                      'B': {0.0025: 1.2206, 0.005: 1.1774, 0.01: 1.0969}}
EXP5867_DTERM = {0.0025: 0.0137, 0.005: 0.0139, 0.01: 0.0142}
EXP5867_SHARE3_AFTER = {'ORIG': {0.0025: 0.0536, 0.005: 0.0601, 0.01: 0.0708},
                        'A': {0.0025: 0.1809, 0.005: 0.2300, 0.01: 0.3645},
                        'B': {0.0025: 0.1804, 0.005: 0.2308, 0.01: 0.3734}}
EXP5867_SHARE3_BEFORE = {'ORIG': {0.0025: 0.0370, 0.005: 0.0416, 0.01: 0.0498},
                         'A': {0.0025: 0.1197, 0.005: 0.1472, 0.01: 0.2191},
                         'B': {0.0025: 0.1187, 0.005: 0.1466, 0.01: 0.2212}}
EXP5867_SHARE6_AFTER = {'ORIG': {0.0025: 0.0654, 0.005: 0.0488, 0.01: 0.0184},
                        'A': {0.0025: 0.2088, 0.005: 0.2029, 0.01: 0.1707},
                        'B': {0.0025: 0.2086, 0.005: 0.2031, 0.01: 0.1720}}
EXP5867_MAXSLOT_AFTER = {'ORIG': {0.0025: 0, 0.005: 2, 0.01: 2},
                         'A': {0.0025: 0, 0.005: 0, 0.01: 3},
                         'B': {0.0025: 0, 0.005: 0, 0.01: 3}}
for caliber in ('ORIG', 'A', 'B'):
    for c in COSTS5842:
        r_before = RES5857[(caliber, c)]; r_after = RES5862[(caliber, c)]
        assert abs(round(float(np.median(r_after['term'])), 4)
                   - EXP5867_TERM_AFTER[caliber][c]) < 5e-5, (caliber, c)
        dterm = float(np.median(r_after['term']) - np.median(r_before['term']))
        assert abs(round(dterm, 4) - EXP5867_DTERM[c]) < 5e-5, (caliber, c, dterm)
        assert abs(round(float(r_after['share'][3]), 4)
                   - EXP5867_SHARE3_AFTER[caliber][c]) < 5e-5, (caliber, c)
        assert abs(round(float(r_before['share'][3]), 4)
                   - EXP5867_SHARE3_BEFORE[caliber][c]) < 5e-5, (caliber, c)
        assert abs(round(float(r_after['share'][6]), 4)
                   - EXP5867_SHARE6_AFTER[caliber][c]) < 5e-5, (caliber, c)
        assert int(np.argmax(r_after['share'])) == EXP5867_MAXSLOT_AFTER[caliber][c]
        # slot3 logp untouched by 5862 deletion; dev3 shift = lf_w/8 exactly
        assert np.allclose(r_after['logp'][:, 3], r_before['logp'][:, 3],
                           rtol=0, atol=1e-12)
        assert np.allclose(r_after['dev'][:, 3] - r_before['dev'][:, 3],
                           r_after['lf_w']/8.0, rtol=0, atol=1e-12)
# slot3 logp also untouched by 5852 deletion: identical ORIG/A/B, both stages
for c in COSTS5842:
    base_logp3 = RES5857[('ORIG', c)]['logp'][:, 3]
    for caliber in ('A', 'B'):
        assert np.allclose(RES5857[(caliber, c)]['logp'][:, 3], base_logp3,
                           rtol=0, atol=1e-12)
        assert np.allclose(RES5862[(caliber, c)]['logp'][:, 3], base_logp3,
                           rtol=0, atol=1e-12)
    # 5852 dev3 shift identity: dev3(A/B) - dev3(ORIG) = del_lf_slot2/8
    for caliber in ('A', 'B'):
        assert np.allclose(
            RES5857[(caliber, c)]['dev'][:, 3] - RES5857[('ORIG', c)]['dev'][:, 3],
            RES5857[(caliber, c)]['del_lf']/8.0, rtol=0, atol=1e-12)
print('ASSERT5867 reproduce 5862 anchors: term_med_after ORIG '
      '1.1533/1.1108/1.0319 A 1.2241/1.1813/1.1013 B 1.2206/1.1774/1.0969, '
      'dterm_med +0.0137/+0.0139/+0.0142 all calibers, share3_after ORIG '
      '0.0536/0.0601/0.0708 A 0.1809/0.2300/0.3645 B 0.1804/0.2308/0.3734, '
      'share3_before and share6_after 3x3, maxslot_after (A/B@1%=3, else '
      'ORIG 0/2/2 A/B 0/0), logp3-untouched and dev3-shift identities OK',
      flush=True)

# ---- slot-3 trade composition (unique trades across 30 seeds) ----
inst3 = slot_tr[3]   # (seed, entry, stock, exit, frac, gross)
uniq3 = {}
for sd, en, i, ex, fr, g in inst3:
    u = uniq3.setdefault((en, i), dict(freq=0, ex=set(), gross=g, frac=fr,
                                       seeds=set()))
    u['freq'] += 1; u['ex'].add(ex); u['seeds'].add(sd)
    assert abs(u['gross']-g) < 1e-15 and abs(u['frac']-fr) < 1e-15
sets3 = [set((en, i) for sd2, en, i, ex, fr, g in inst3 if sd2 == sd)
         for sd in range(30)]
n3_seed = [len([x for x in inst3 if x[0] == sd]) for sd in range(30)]
pair_inter3 = [len(sets3[a] & sets3[b]) for a in range(30)
               for b in range(a+1, 30)]
freq_ctr3 = Ctr5847(u['freq'] for u in uniq3.values())
n3_ctr = Ctr5847(n3_seed)
print(f"UNIQ5867 strat30 slot3 n_per_seed_min={min(n3_seed)} "
      f"max={max(n3_seed)} mean={np.mean(n3_seed):.2f} "
      f"n_counter={dict(sorted(n3_ctr.items()))} instances30={len(inst3)} "
      f"unique_trades={len(uniq3)} "
      f"distinct_entry_days={len(set(en for en, i in uniq3))} "
      f"distinct_stocks={len(set(i for en, i in uniq3))} "
      f"freq_counter={dict(sorted(freq_ctr3.items()))} "
      f"instances_in_freq30_trades="
      f"{sum(u['freq'] for u in uniq3.values() if u['freq'] == 30)} "
      f"distinct_seed_sets={len(set(frozenset(x) for x in sets3))} "
      f"pairwise_intersect_mean={np.mean(pair_inter3):.2f} "
      f"min={min(pair_inter3)} max={max(pair_inter3)} "
      f"entry_range={days[min(en for en, i in uniq3)]}.."
      f"{days[max(en for en, i in uniq3)]} "
      f"frac_min={min(x[4] for x in inst3):.4f} "
      f"frac_mean={np.mean([x[4] for x in inst3]):.4f} "
      f"target_sh605058_instances={sum(1 for x in inst3 if x[2] == TARGET)} "
      f"target_unique={sum(1 for en, i in uniq3 if i == TARGET)} "
      f"deleted_sz000031_instances="
      f"{sum(1 for x in inst3 if syms[x[2]] == 'sz000031')} "
      f"exit_multi_per_unique={sum(1 for u in uniq3.values() if len(u['ex']) > 1)}",
      flush=True)

rows3 = []
for (en, i), u in uniq3.items():
    lf = {c: logfac5847(u['gross'], u['frac'], c) for c in COSTS5842}
    rows3.append(dict(en=en, i=i, ex=sorted(u['ex'])[0], freq=u['freq'],
                      gross=u['gross'], frac=u['frac'], lf=lf,
                      contrib={c: u['freq']/30.0*lf[c] for c in COSTS5842}))
rows3.sort(key=lambda r: r['gross'])   # worst -> best
logp3_mean = {c: float(RES5857[('ORIG', c)]['logp'][:, 3].mean())
              for c in COSTS5842}
for c in COSTS5842:
    assert abs(sum(r['contrib'][c] for r in rows3) - logp3_mean[c]) < 1e-12, c
print('ASSERT5867 unique-trade freq-weighted logfac contributions sum to '
      'logp3_mean at all 3 costs OK', flush=True)
for rk, r in enumerate(rows3):
    print(f"TRADE5867 slot3 rank_worst={rk+1} entry={days[r['en']]} "
          f"exit={days[r['ex']]} code={syms[r['i']]} freq30={r['freq']} "
          f"gross={r['gross']:+.4f} frac={r['frac']:.4f} "
          f"logfac@0.0025={r['lf'][0.0025]:+.4f} "
          f"logfac@0.005={r['lf'][0.005]:+.4f} "
          f"logfac@0.01={r['lf'][0.01]:+.4f} "
          f"contrib_mean_logp@0.01={r['contrib'][0.01]:+.4f} "
          f"share_of_logp3mean@0.01={r['contrib'][0.01]/logp3_mean[0.01]:+.4f}",
          flush=True)
g3_all = np.array([x[5] for x in inst3])
g3_uniq = np.array([r['gross'] for r in rows3])
neg3 = [r for r in rows3 if r['gross'] < 0]
pos3 = [r for r in rows3 if r['gross'] >= 0]
for c in COSTS5842:
    lf_all = np.array([logfac5847(x[5], x[4], c) for x in inst3])
    grossonly = float(np.sum(np.log1p(g3_all))/30.0)
    print(f"POOL5867 strat30 slot3 cost={c:.5f} "
          f"pooled_instances={len(g3_all)} gross_mean={g3_all.mean():+.4f} "
          f"gross_med={np.median(g3_all):+.4f} "
          f"gross_p10={np.percentile(g3_all, 10):+.4f} "
          f"gross_p90={np.percentile(g3_all, 90):+.4f} "
          f"gross_min={g3_all.min():+.4f} gross_max={g3_all.max():+.4f} "
          f"share_gross_pos={(g3_all > 0).mean():.4f} "
          f"unique_gross_mean={g3_uniq.mean():+.4f} "
          f"unique_gross_med={np.median(g3_uniq):+.4f} "
          f"unique_share_gross_pos={(g3_uniq > 0).mean():.4f} "
          f"logfac_mean={lf_all.mean():+.5f} "
          f"logfac_med={np.median(lf_all):+.4f} "
          f"per_trade_logfac_pooled={logp3_mean[c]/np.mean(n3_seed):+.5f} "
          f"logp3_mean={logp3_mean[c]:+.4f} "
          f"grossonly_logp_mean={grossonly:+.4f} "
          f"cost_drag_logp_mean={logp3_mean[c]-grossonly:+.4f} "
          f"unique_gross_neg={len(neg3)} unique_gross_pos={len(pos3)} "
          f"contrib_neg_unique_sum={sum(r['contrib'][c] for r in neg3):+.4f} "
          f"contrib_pos_unique_sum={sum(r['contrib'][c] for r in pos3):+.4f}",
          flush=True)
for k in (1, 3, 5):
    w = sum(r['contrib'][0.01] for r in rows3[:k])
    b = sum(r['contrib'][0.01] for r in rows3[-k:])
    print(f"CONC5867 slot3 k={k} worst{k}_contrib@0.01={w:+.4f} "
          f"worst{k}_share_of_logp3mean={w/logp3_mean[0.01]:+.4f} "
          f"best{k}_contrib@0.01={b:+.4f} "
          f"best{k}_share_of_logp3mean={b/logp3_mean[0.01]:+.4f}",
          flush=True)
# freq-weighted vs unique-equal gross (freq composition effect, descriptive)
freq_w = np.array([r['freq'] for r in rows3], float)
print(f"FREQ5867 slot3 freq_weighted_gross_mean="
      f"{np.average(g3_uniq, weights=freq_w):+.4f} "
      f"unique_equal_gross_mean={g3_uniq.mean():+.4f} "
      f"corr_freq_gross_unique={np.corrcoef(freq_w, g3_uniq)[0, 1]:+.4f} "
      f"freq30_unique={sum(1 for r in rows3 if r['freq'] == 30)} "
      f"freq_lt30_unique={sum(1 for r in rows3 if r['freq'] < 30)}",
      flush=True)

# chronological position k within slot 3, distinctness across seeds
for k in range(max(n3_seed)):
    keys = []
    for sd in range(30):
        tr3 = sorted([x for x in inst3 if x[0] == sd], key=lambda x: x[1])
        if k < len(tr3):
            keys.append((tr3[k][1], tr3[k][2]))
    ctr = Ctr5847(keys); modal, mf = ctr.most_common(1)[0]
    print(f"POS5867 slot3 k={k} seeds_with_kth={len(keys)} "
          f"distinct_trades={len(ctr)} modal_freq30={mf} "
          f"modal_entry={days[modal[0]]} modal_code={syms[modal[1]]} "
          f"entry_range={days[min(x[0] for x in keys)]}.."
          f"{days[max(x[0] for x in keys)]}", flush=True)

# ---- per entry-year composition of slot 3 (logp3 unchanged by deletions) ----
years3 = sorted(set(yrs[en] for en, i in uniq3))
year_logp3 = {c: 0.0 for c in COSTS5842}
for y in years3:
    inst_y = [x for x in inst3 if yrs[x[1]] == y]
    uniq_y = [r for r in rows3 if yrs[r['en']] == y]
    cnt_seed = [sum(1 for x in inst_y if x[0] == sd) for sd in range(30)]
    g_y = np.array([x[5] for x in inst_y])
    parts = []
    for c in COSTS5842:
        contrib = float(np.mean([sum(logfac5847(x[5], x[4], c)
                                     for x in inst_y if x[0] == sd)
                                 for sd in range(30)]))
        year_logp3[c] += contrib
        parts.append(f"logp_contrib_mean@{c:.5f}={contrib:+.4f}")
    print(f"YEAR5867 strat30 slot3 entry_year={y} "
          f"count_per_seed_mean={np.mean(cnt_seed):.2f} "
          f"count_min={min(cnt_seed)} count_max={max(cnt_seed)} "
          f"instances30={len(inst_y)} unique_trades={len(uniq_y)} "
          f"gross_pooled_mean={g_y.mean():+.4f} "
          f"gross_pooled_med={np.median(g_y):+.4f} "
          f"gross_pooled_p10={np.percentile(g_y, 10):+.4f} "
          f"gross_pooled_p90={np.percentile(g_y, 90):+.4f} "
          f"share_gross_pos={(g_y > 0).mean():.4f} "
          + ' '.join(parts) +
          f" share_of_logp3mean@0.01="
          f"{float(np.mean([sum(logfac5847(x[5], x[4], 0.01) for x in inst_y if x[0] == sd) for sd in range(30)]))/logp3_mean[0.01]:+.4f}",
          flush=True)
for c in COSTS5842:
    assert abs(year_logp3[c] - logp3_mean[c]) < 1e-12, c
print('ASSERT5867 year logp contributions sum to slot3 logp_mean '
      'at all 3 costs OK', flush=True)

# ---- head: logp3/dev3/hv3/share3 by caliber x stage x cost ----
for caliber in ('ORIG', 'A', 'B'):
    for stage, RES in (('before5862', RES5857), ('after5862', RES5862)):
        for c in COSTS5842:
            r = RES[(caliber, c)]
            logp, dev, hv = r['logp'], r['dev'], r['hv']
            hv_mean, share = r['hv_mean'], r['share']
            rep_share3 = hv[:, 3]/hv.sum(axis=1)
            dev3 = dev[:, 3]; e_dev3sq = float((dev3**2).mean())
            others = [share[j] for j in range(8) if j != 3]
            maxslot = int(np.argmax(share))
            print(f"HEAD5867 caliber={caliber} stage={stage} cost={c:.5f} "
                  f"slot3 n_mean={np.mean(n3_seed):.2f} "
                  f"logp3_mean={logp[:, 3].mean():+.4f} "
                  f"logp3_med={np.median(logp[:, 3]):+.4f} "
                  f"logp3_sd={logp[:, 3].std(ddof=1):.4f} "
                  f"logp3_min={logp[:, 3].min():+.4f} "
                  f"logp3_max={logp[:, 3].max():+.4f} "
                  f"slotmean_logp_mean={logp.mean(axis=1).mean():+.4f} "
                  f"dev3_mean={dev3.mean():+.4f} "
                  f"dev3_sd={dev3.std(ddof=1):.4f} "
                  f"E_dev3sq={e_dev3sq:.4f} "
                  f"mean_part_share={dev3.mean()**2/e_dev3sq:.4f} "
                  f"var_part_share={dev3.var()/e_dev3sq:.4f} "
                  f"hv3_mean={hv_mean[3]:.4f} "
                  f"hv_total_mean={hv_mean.sum():.4f} "
                  f"share3={share[3]:.4f} "
                  f"rank_share3={int((share > share[3]).sum())+1} "
                  f"max_share_slot={maxslot}:{share[maxslot]:.4f} "
                  f"share3_minus_max_other={share[3]-max(others):+.4f} "
                  f"share3_over_equal125={share[3]/0.125:.4f} "
                  f"rep_share3_med={np.median(rep_share3):.4f} "
                  f"p10={np.percentile(rep_share3, 10):.4f} "
                  f"p90={np.percentile(rep_share3, 90):.4f} "
                  f"min={rep_share3.min():.4f} max={rep_share3.max():.4f} "
                  f"rep_rank1_slot3_freq="
                  f"{(np.argmax(hv, axis=1) == 3).mean():.4f} "
                  f"slot3_cap_mean={np.exp(logp[:, 3]).mean()/8:.4f} "
                  f"HHI={float((share**2).sum()):.4f} "
                  f"term_med={np.median(r['term']):.4f}", flush=True)
            print(f"SHARES5867 caliber={caliber} stage={stage} cost={c:.5f} "
                  f"share=" + '/'.join(f"{v:.4f}" for v in share) +
                  " hv_mean=" + '/'.join(f"{v:.4f}" for v in hv_mean) +
                  " dev_mean=" + '/'.join(f"{v:+.4f}" for v in dev.mean(axis=0)),
                  flush=True)

def shapley5867(a0, a1, b0, b1):
    f = lambda a, b: a/b
    num = ((f(a1, b0)-f(a0, b0)) + (f(a1, b1)-f(a0, b1)))/2
    den = ((f(a0, b1)-f(a0, b0)) + (f(a1, b1)-f(a1, b0)))/2
    assert abs(num+den-(f(a1, b1)-f(a0, b0))) < 1e-12
    return num, den

# ---- decomposition 1: 5862 deletion effect on share3 (before -> after) ----
for caliber in ('ORIG', 'A', 'B'):
    for c in COSTS5842:
        r0, r1 = RES5857[(caliber, c)], RES5862[(caliber, c)]
        a0, a1 = float(r0['hv_mean'][3]), float(r1['hv_mean'][3])
        b0, b1 = float(r0['hv_mean'].sum()), float(r1['hv_mean'].sum())
        num, den = shapley5867(a0, a1, b0, b1)
        d_hv = r1['hv_mean']-r0['hv_mean']
        print(f"DECOMP5867_DEL5862 caliber={caliber} cost={c:.5f} "
              f"share3 {a0/b0:.4f}->{a1/b1:.4f} "
              f"dshare_pp={(a1/b1-a0/b0)*100:+.2f} "
              f"shapley_num_hv3_pp={num*100:+.2f} "
              f"shapley_den_total_pp={den*100:+.2f} "
              f"only_num_share={a1/b0:.4f} only_den_share={a0/b1:.4f} "
              f"hv3 {a0:.4f}->{a1:.4f} dhv3={a1-a0:+.4f} "
              f"hv_total {b0:.4f}->{b1:.4f} dhv_total={b1-b0:+.4f} "
              f"dhv_slot6={d_hv[6]:+.4f} dhv_slot3={d_hv[3]:+.4f} "
              f"dhv_others6={d_hv.sum()-d_hv[6]-d_hv[3]:+.4f} "
              f"dev3_mean {r0['dev'][:, 3].mean():+.4f}->"
              f"{r1['dev'][:, 3].mean():+.4f} "
              f"dev3_shift={r1['dev'][:, 3].mean()-r0['dev'][:, 3].mean():+.4f} "
              f"pred_lf_w_over8={r1['lf_w']/8.0:+.4f} "
              f"logp3_mean_unchanged={logp3_mean[c]:+.4f} "
              f"rank_share3 {int((r0['share'] > r0['share'][3]).sum())+1}->"
              f"{int((r1['share'] > r1['share'][3]).sum())+1} "
              f"max_share_slot {int(np.argmax(r0['share']))}:"
              f"{r0['share'].max():.4f}->{int(np.argmax(r1['share']))}:"
              f"{r1['share'].max():.4f} "
              f"rep_rank1_slot3_freq "
              f"{(np.argmax(r0['hv'], axis=1) == 3).mean():.4f}->"
              f"{(np.argmax(r1['hv'], axis=1) == 3).mean():.4f}",
              flush=True)

# ---- decomposition 2: cumulative chain ORIG -> A/B after both deletions ----
for caliber in ('A', 'B'):
    for c in COSTS5842:
        r0, r1 = RES5857[('ORIG', c)], RES5862[(caliber, c)]
        a0, a1 = float(r0['hv_mean'][3]), float(r1['hv_mean'][3])
        b0, b1 = float(r0['hv_mean'].sum()), float(r1['hv_mean'].sum())
        num, den = shapley5867(a0, a1, b0, b1)
        dev_shift = float(r1['dev'][:, 3].mean()-r0['dev'][:, 3].mean())
        pred = float((RES5857[(caliber, c)]['del_lf'].mean()
                      + r1['lf_w'])/8.0)
        assert abs(dev_shift-pred) < 1e-12
        print(f"CHAIN5867 ORIG_before_both->{caliber}_after_both cost={c:.5f} "
              f"share3 {a0/b0:.4f}->{a1/b1:.4f} "
              f"dshare_pp={(a1/b1-a0/b0)*100:+.2f} "
              f"shapley_num_hv3_pp={num*100:+.2f} "
              f"shapley_den_total_pp={den*100:+.2f} "
              f"hv3 {a0:.4f}->{a1:.4f} hv_total {b0:.4f}->{b1:.4f} "
              f"dev3_mean {r0['dev'][:, 3].mean():+.4f}->"
              f"{r1['dev'][:, 3].mean():+.4f} dev3_shift={dev_shift:+.4f} "
              f"pred_(del_lf_slot2_mean+lf_w)_over8={pred:+.4f} "
              f"deleted_logfac_sum_mean_slot2="
              f"{RES5857[(caliber, c)]['del_lf'].mean():+.4f} "
              f"lf_w_slot6={r1['lf_w']:+.4f} "
              f"logp3_mean_unchanged={logp3_mean[c]:+.4f}",
              flush=True)

# ---- decomposition 3: cost-tier change of share3, after (and before) ----
for stage, RES in (('after5862', RES5862), ('before5862', RES5857)):
    for caliber in ('ORIG', 'A', 'B'):
        for c0, c1 in ((0.0025, 0.005), (0.005, 0.01), (0.0025, 0.01)):
            r0, r1 = RES[(caliber, c0)], RES[(caliber, c1)]
            a0, a1 = float(r0['hv_mean'][3]), float(r1['hv_mean'][3])
            b0, b1 = float(r0['hv_mean'].sum()), float(r1['hv_mean'].sum())
            num, den = shapley5867(a0, a1, b0, b1)
            d_hv = r1['hv_mean']-r0['hv_mean']
            print(f"COST5867 stage={stage} caliber={caliber} "
                  f"{c0:.5f}->{c1:.5f} share3 {a0/b0:.4f}->{a1/b1:.4f} "
                  f"dshare_pp={(a1/b1-a0/b0)*100:+.2f} "
                  f"shapley_num_hv3_pp={num*100:+.2f} "
                  f"shapley_den_total_pp={den*100:+.2f} "
                  f"hv3 {a0:.4f}->{a1:.4f} dhv3={a1-a0:+.4f} "
                  f"hv_total {b0:.4f}->{b1:.4f} dhv_total={b1-b0:+.4f} "
                  f"dhv_by_slot=" + '/'.join(f"{v:+.4f}" for v in d_hv) +
                  f" dev3_mean {r0['dev'][:, 3].mean():+.4f}->"
                  f"{r1['dev'][:, 3].mean():+.4f} "
                  f"logp3_mean {logp3_mean[c0]:+.4f}->{logp3_mean[c1]:+.4f} "
                  f"dlogp3_per_dc="
                  f"{(logp3_mean[c1]-logp3_mean[c0])/(c1-c0):+.2f} "
                  f"slotmean_logp_mean {r0['logp'].mean(axis=1).mean():+.4f}->"
                  f"{r1['logp'].mean(axis=1).mean():+.4f} "
                  f"rank_share3 {int((r0['share'] > r0['share'][3]).sum())+1}->"
                  f"{int((r1['share'] > r1['share'][3]).sum())+1} "
                  f"max_share_slot {int(np.argmax(r0['share']))}:"
                  f"{r0['share'].max():.4f}->{int(np.argmax(r1['share']))}:"
                  f"{r1['share'].max():.4f} "
                  f"rep_rank1_slot3_freq "
                  f"{(np.argmax(r0['hv'], axis=1) == 3).mean():.4f}->"
                  f"{(np.argmax(r1['hv'], axis=1) == 3).mean():.4f} "
                  f"term_med {np.median(r0['term']):.4f}->"
                  f"{np.median(r1['term']):.4f}",
                  flush=True)

print('NOTE5867 slot3 composition under EX-POST deletion accounting only: '
      'slot3 trades/logp3 untouched by 5852 slot2 and 5862 slot6 deletions, '
      'share3 rise is renormalisation (hv_total shrinkage) plus dev3 '
      'down-press from slot-mean logp rise, NOT slot3 deterioration and NOT '
      'a filter/tradable signal; deleted trades chosen on realised gross, '
      'unknowable ex ante, engine not rerun, slots not refilled; pooled '
      'instances overlap across 30 seeds (unique slot3 trades printed); slot '
      'index is engine fill priority not an economic label; mainboard '
      'equal-weight, drawdown/weekly-t/random-pctile after deletion, rolling '
      'OOS not rerun unverified; amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5867 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5867')

# ================= 5872 slot-3 worst-trade (sh603983) ex-post deletion =================
# Question: 5867 slot 3 (largest half-variance slot in A/B @1% after the
# 5852+5862 ex-post deletions, share3 A 0.3645 / B 0.3734 @1%) has 15 unique
# trades, worst sh603983@2026-05-13 gross -0.0844 (freq 30/30). This item
# deletes that ONE worst slot-3 trade ex post and reports renormalised
# half-variance shares of ALL 8 slots + terminal change, 3 costs x 3 calibers.
# EX-POST accounting only: worst trade chosen on realised gross, unknowable
# ex ante, NOT tradable, NOT a filter, no rule derived.
# Deletion caliber (frozen): applied separately on top of each 5867 after-
# state caliber ORIG / A / B (background 5852 slot-2 + 5862 slot-6 deletions
# unchanged; A/B carry both, ORIG carries 5862 only, as in 5862/5867);
# engine NOT rerun, slot NOT refilled, deleted trade fac=1 (cash),
# logp3' = logp3 - logfac_worst (same in all 30 seeds, freq30), other slots
# logp unchanged; term' = mean_j exp(logp_j'), dev'/halfvar recomputed,
# shares renormalised.
# Anchors first: assert reproduce 5867 after-deletion state (term med,
# share3, share6, max slot, ORIG/A/B x 3 costs).
print('SECTION5872 slot3 worst-trade sh603983 ex-post deletion '
      'renormalisation (5867 verbatim, EX-POST accounting, report only '
      'no filter)', flush=True)

EXP5872_TERM = {'ORIG': {0.0025: 1.1533, 0.005: 1.1108, 0.01: 1.0319},
                'A': {0.0025: 1.2241, 0.005: 1.1813, 0.01: 1.1013},
                'B': {0.0025: 1.2206, 0.005: 1.1774, 0.01: 1.0969}}
EXP5872_SHARE3 = {'ORIG': {0.0025: 0.0536, 0.005: 0.0601, 0.01: 0.0708},
                  'A': {0.0025: 0.1809, 0.005: 0.2300, 0.01: 0.3645},
                  'B': {0.0025: 0.1804, 0.005: 0.2308, 0.01: 0.3734}}
EXP5872_SHARE6 = {'ORIG': {0.0025: 0.0654, 0.005: 0.0488, 0.01: 0.0184},
                  'A': {0.0025: 0.2088, 0.005: 0.2029, 0.01: 0.1707},
                  'B': {0.0025: 0.2086, 0.005: 0.2031, 0.01: 0.1720}}
EXP5872_MAXSLOT = {'ORIG': {0.0025: 0, 0.005: 2, 0.01: 2},
                   'A': {0.0025: 0, 0.005: 0, 0.01: 3},
                   'B': {0.0025: 0, 0.005: 0, 0.01: 3}}
for caliber in ('ORIG', 'A', 'B'):
    for c in COSTS5842:
        r = RES5862[(caliber, c)]
        assert abs(round(float(np.median(r['term'])), 4)
                   - EXP5872_TERM[caliber][c]) < 5e-5, (caliber, c)
        assert abs(round(float(r['share'][3]), 4)
                   - EXP5872_SHARE3[caliber][c]) < 5e-5, (caliber, c)
        assert abs(round(float(r['share'][6]), 4)
                   - EXP5872_SHARE6[caliber][c]) < 5e-5, (caliber, c)
        assert int(np.argmax(r['share'])) == EXP5872_MAXSLOT[caliber][c]
print('ASSERT5872 reproduce 5867 after-deletion anchors: term_med ORIG '
      '1.1533/1.1108/1.0319 A 1.2241/1.1813/1.1013 B 1.2206/1.1774/1.0969; '
      'share3 ORIG 0.0536/0.0601/0.0708 A 0.1809/0.2300/0.3645 B '
      '0.1804/0.2308/0.3734; share6 ORIG 0.0654/0.0488/0.0184 A '
      '0.2088/0.2029/0.1707 B 0.2086/0.2031/0.1720; maxslot ORIG 0/2/2 '
      'A/B 0/0/3 @0.25/0.5/1% OK', flush=True)

# ---- identify the deleted trade: slot-3 worst by realised gross (5867 rows3) ----
worst3 = rows3[0]
assert syms[worst3['i']] == 'sh603983' and worst3['freq'] == 30
assert abs(round(worst3['gross'], 4) - (-0.0844)) < 5e-5
assert days[worst3['en']] == '2026-05-13' and len(rows3) == 15
assert all(worst3['gross'] < r['gross'] for r in rows3[1:])
keep3 = rows3[1:]
g_keep3 = np.array([r['gross'] for r in keep3])
# kept freq-weighted contributions sum to logp3_mean - lf_worst (freq30)
for c in COSTS5842:
    assert abs(sum(r['contrib'][c] for r in keep3)
               - (logp3_mean[c] - worst3['lf'][c])) < 1e-12, c
print('ASSERT5872 kept slot3 contributions sum to logp3_mean-lf_worst '
      'at all 3 costs OK', flush=True)
print(f"DEF5872 delete_slot3_worst code={syms[worst3['i']]} "
      f"entry={days[worst3['en']]} exit={days[worst3['ex']]} "
      f"freq30={worst3['freq']} gross={worst3['gross']:+.4f} "
      + ' '.join(f"logfac@{c:.5f}={worst3['lf'][c]:+.4f}" for c in COSTS5842)
      + f" kept_slot3_trades={len(keep3)} kept_gross_mean={g_keep3.mean():+.4f} "
      f"kept_gross_med={np.median(g_keep3):+.4f} "
      f"kept_gross_min={g_keep3.min():+.4f} kept_gross_max={g_keep3.max():+.4f} "
      f"kept_share_gross_pos={(g_keep3 > 0).mean():.4f} "
      f"caliber=fac1_no_refill_on_ORIG_A_B_separately", flush=True)
for y in sorted(set(yrs[r['en']] for r in rows3)):
    ky = [r for r in keep3 if yrs[r['en']] == y]
    ay = [r for r in rows3 if yrs[r['en']] == y]
    print(f"YEAR5872 slot3 entry_year={y} trades_before={len(ay)} "
          f"trades_after_delete={len(ky)} "
          + ' '.join(f"logp3_contrib_mean@{c:.5f} "
                     f"{sum(r['contrib'][c] for r in ay):+.4f}->"
                     f"{sum(r['contrib'][c] for r in ky):+.4f}"
                     for c in COSTS5842),
          flush=True)

RES5872 = {}
for caliber in ('ORIG', 'A', 'B'):
    for c in COSTS5842:
        r0 = RES5862[(caliber, c)]
        lf_w = worst3['lf'][c]
        logp_new = r0['logp'].copy()
        logp_new[:, 3] -= lf_w
        # identities: only slot3 logp moves, by -lf_w, identical all seeds
        assert np.allclose(logp_new[:, 3] - r0['logp'][:, 3], -lf_w,
                           rtol=0, atol=1e-12)
        for j in range(8):
            if j != 3:
                assert np.allclose(logp_new[:, j], r0['logp'][:, j],
                                   rtol=0, atol=1e-12)
        assert abs(float(logp_new[:, 3].mean())
                   - (logp3_mean[c] - lf_w)) < 1e-12
        term_new = np.exp(logp_new).mean(axis=1)
        assert np.allclose(term_new,
                           r0['term'] + (np.exp(logp_new[:, 3])
                                         - np.exp(r0['logp'][:, 3]))/8.0,
                           rtol=0, atol=1e-12)
        dev_new = logp_new - logp_new.mean(axis=1, keepdims=True)
        # dev shift identities: dev3' = dev3 - 7*lf_w/8; dev_j' = dev_j + lf_w/8
        assert np.allclose(dev_new[:, 3] - r0['dev'][:, 3], -7.0*lf_w/8.0,
                           rtol=0, atol=1e-12)
        for j in range(8):
            if j != 3:
                assert np.allclose(dev_new[:, j] - r0['dev'][:, j], lf_w/8.0,
                                   rtol=0, atol=1e-12)
        hv_new = dev_new**2/16.0
        hv_mean_new = hv_new.mean(axis=0)
        share_new = hv_mean_new/hv_mean_new.sum()
        assert abs(share_new.sum() - 1) < 1e-12
        RES5872[(caliber, c)] = dict(logp=logp_new, dev=dev_new, hv=hv_new,
                                     hv_mean=hv_mean_new, share=share_new,
                                     term=term_new, lf_w=lf_w)
        share0, hv0 = r0['share'], r0['hv_mean']
        rep3_new = hv_new[:, 3]/hv_new.sum(axis=1)
        rep3_old = r0['hv'][:, 3]/r0['hv'].sum(axis=1)
        maxslot_new = int(np.argmax(share_new)); maxslot_old = int(np.argmax(share0))
        # Shapley num/den for share3 change (5847/5857/5862 caliber)
        a0, a1 = float(hv0[3]), float(hv_mean_new[3])
        b0, b1 = float(hv0.sum()), float(hv_mean_new.sum())
        f = lambda a, b: a/b
        num = ((f(a1, b0)-f(a0, b0)) + (f(a1, b1)-f(a0, b1)))/2
        den = ((f(a0, b1)-f(a0, b0)) + (f(a1, b1)-f(a1, b0)))/2
        assert abs(num+den-(f(a1, b1)-f(a0, b0))) < 1e-12
        d_hv = hv_mean_new - hv0
        print(f"HEAD5872 base={caliber} cost={c:.5f} deleted_logfac={lf_w:+.4f} "
              f"logp3_mean {r0['logp'][:,3].mean():+.4f}->{logp_new[:,3].mean():+.4f} "
              f"slotmean_logp_mean {r0['logp'].mean(axis=1).mean():+.4f}->"
              f"{logp_new.mean(axis=1).mean():+.4f} "
              f"dev3_mean {r0['dev'][:,3].mean():+.4f}->{dev_new[:,3].mean():+.4f} "
              f"dev3_shift={dev_new[:,3].mean()-r0['dev'][:,3].mean():+.4f} "
              f"pred_-7lf_over8={-7.0*lf_w/8.0:+.4f} "
              f"hv3_mean {a0:.4f}->{a1:.4f} hv_total_mean {b0:.4f}->{b1:.4f} "
              f"share3 {share0[3]:.4f}->{share_new[3]:.4f} "
              f"dshare3_pp={(share_new[3]-share0[3])*100:+.2f} "
              f"shapley_num_hv3_pp={num*100:+.2f} shapley_den_total_pp={den*100:+.2f} "
              f"rank_share3 {int((share0>share0[3]).sum())+1}->"
              f"{int((share_new>share_new[3]).sum())+1} "
              f"max_share_slot {maxslot_old}:{share0[maxslot_old]:.4f}->"
              f"{maxslot_new}:{share_new[maxslot_new]:.4f} "
              f"rep_share3_med {np.median(rep3_old):.4f}->{np.median(rep3_new):.4f} "
              f"rep_share3_p90_new={np.percentile(rep3_new,90):.4f} "
              f"rep_rank1_slot3_freq {(np.argmax(r0['hv'],axis=1)==3).mean():.4f}->"
              f"{(np.argmax(hv_new,axis=1)==3).mean():.4f} "
              f"HHI {float((share0**2).sum()):.4f}->{float((share_new**2).sum()):.4f} "
              f"slot3_cap_mean {np.exp(r0['logp'][:,3]).mean()/8:.4f}->"
              f"{np.exp(logp_new[:,3]).mean()/8:.4f}", flush=True)
        print(f"TERM5872 base={caliber} cost={c:.5f} "
              f"term_med {np.median(r0['term']):.4f}->{np.median(term_new):.4f} "
              f"term_p10 {np.percentile(r0['term'],10):.4f}->"
              f"{np.percentile(term_new,10):.4f} "
              f"term_p90 {np.percentile(r0['term'],90):.4f}->"
              f"{np.percentile(term_new,90):.4f} "
              f"term_mean {r0['term'].mean():.4f}->{term_new.mean():.4f} "
              f"dterm_med={np.median(term_new)-np.median(r0['term']):+.4f} "
              f"dterm_mean={(term_new-r0['term']).mean():+.4f} "
              f"dlog_term_med={np.median(np.log(term_new)-np.log(r0['term'])):+.4f} "
              f"ratio_med={np.median(term_new)/np.median(r0['term']):.4f} "
              f"share_seeds_term_up={(term_new>r0['term']).mean():.4f}",
              flush=True)
        print(f"SHARES5872 base={caliber} cost={c:.5f} share_before=" +
              '/'.join(f"{v:.4f}" for v in share0) + " share_after=" +
              '/'.join(f"{v:.4f}" for v in share_new) + " dshare_pp=" +
              '/'.join(f"{v*100:+.2f}" for v in (share_new-share0)) +
              " hv_mean_before=" + '/'.join(f"{v:.4f}" for v in hv0) +
              " hv_mean_after=" + '/'.join(f"{v:.4f}" for v in hv_mean_new) +
              " dhv=" + '/'.join(f"{v:+.4f}" for v in d_hv) +
              " dev_mean_after=" +
              '/'.join(f"{v:+.4f}" for v in dev_new.mean(axis=0)), flush=True)

# ---- cost-tier change of share3 after deletion, within each base caliber ----
for caliber in ('ORIG', 'A', 'B'):
    for c0, c1 in ((0.0025, 0.005), (0.005, 0.01), (0.0025, 0.01)):
        r0, r1 = RES5872[(caliber, c0)], RES5872[(caliber, c1)]
        a0, a1 = float(r0['hv_mean'][3]), float(r1['hv_mean'][3])
        b0, b1 = float(r0['hv_mean'].sum()), float(r1['hv_mean'].sum())
        f = lambda a, b: a/b
        num = ((f(a1, b0)-f(a0, b0)) + (f(a1, b1)-f(a0, b1)))/2
        den = ((f(a0, b1)-f(a0, b0)) + (f(a1, b1)-f(a1, b0)))/2
        assert abs(num+den-(f(a1, b1)-f(a0, b0))) < 1e-12
        print(f"COST5872 base={caliber} {c0:.5f}->{c1:.5f} "
              f"share3_after {f(a0,b0):.4f}->{f(a1,b1):.4f} "
              f"dshare_pp={(f(a1,b1)-f(a0,b0))*100:+.2f} "
              f"shapley_num_hv3_pp={num*100:+.2f} "
              f"shapley_den_total_pp={den*100:+.2f} "
              f"hv3 {a0:.4f}->{a1:.4f} hv_total {b0:.4f}->{b1:.4f} "
              f"dev3_mean {r0['dev'][:,3].mean():+.4f}->{r1['dev'][:,3].mean():+.4f} "
              f"logp3_mean {r0['logp'][:,3].mean():+.4f}->{r1['logp'][:,3].mean():+.4f} "
              f"term_med {np.median(r0['term']):.4f}->{np.median(r1['term']):.4f}",
              flush=True)

print('NOTE5872 EX-POST deletion accounting only: sh603983 chosen as slot3 '
      'worst on realised gross, unknowable ex ante, NOT a filter, NOT '
      'tradable, no rule derived; applied on ORIG/A/B after-states separately '
      '(background 5852 slot2 + 5862 slot6 deletions unchanged), engine not '
      'rerun, slot not refilled, deleted fac=1 cash, other slots logp '
      'unchanged, shares renormalised over 8 slots; slot3 is 15 specific '
      'trades (14 freq30 + 1 freq21), slot index is engine fill priority not '
      'an economic label; mainboard equal-weight, drawdown/weekly-t/'
      'random-pctile after deletion, rolling OOS not rerun unverified; '
      'amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5872 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5872')

# ================= 5877 max-slot composition after sh603983 deletion =================
# Question: 5872 ex-post deletion of slot-3 worst sh603983 moved the largest
# half-variance slot @1% to A slot6 (0.2757) / B slot0 (0.2856, slot6 0.2828),
# ORIG slot2 0.6226. This item decomposes those max slots themselves (plus
# B slot6 as near-tie comparator): kept-trade count / unique / freq, gross
# composition, per-entry-year logp contribution, dev/hv/share across the 3
# cost tiers in the after-5872 state (Shapley num hv_j / den hv_total, 5872
# caliber), the 5872-deletion share gain, and gap to the second-largest slot.
# EX-POST accounting background (5852 slot2 worst-third A/B + 5862 slot6 worst
# sz000031 + 5872 slot3 worst sh603983): all chosen on realised gross,
# unknowable ex ante, engine not rerun, slots not refilled, deleted fac=1.
# Kept sets: slot0 untouched; slot6 kept = original minus sz000031 (5862);
# slot2 ORIG untouched (5852 deletion applies to A/B only). Report only,
# NO filter, formal_pass=0, no pass claim.
print('SECTION5877 max-slot composition after sh603983 deletion '
      '(5872 verbatim, EX-POST accounting, report only no filter)', flush=True)

# ---- anchors: reproduce 5872 after-deletion state ----
EXP5877_TERM_AFTER = {'ORIG': {0.0025: 1.1649, 0.005: 1.1224, 0.01: 1.0432},
                      'A': {0.0025: 1.2357, 0.005: 1.1928, 0.01: 1.1126},
                      'B': {0.0025: 1.2322, 0.005: 1.1890, 0.01: 1.1083}}
EXP5877_SHARE3_AFTER = {'ORIG': {0.0025: 0.0104, 0.005: 0.0114, 0.01: 0.0129},
                        'A': {0.0025: 0.0758, 0.005: 0.0996, 0.01: 0.1763},
                        'B': {0.0025: 0.0744, 0.005: 0.0984, 0.01: 0.1791}}
EXP5877_MAXSLOT_AFTER = {'ORIG': {0.0025: 2, 0.005: 2, 0.01: 2},
                         'A': {0.0025: 0, 0.005: 0, 0.01: 6},
                         'B': {0.0025: 0, 0.005: 0, 0.01: 0}}
EXP5877_MAXSHARE_AFTER = {'ORIG': {0.0025: 0.3896, 0.005: 0.4676, 0.01: 0.6226},
                          'A': {0.0025: 0.3800, 0.005: 0.3523, 0.01: 0.2757},
                          'B': {0.0025: 0.3970, 0.005: 0.3742, 0.01: 0.2856}}
EXP5877_SHARE6_AFTER = {'ORIG': {0.0025: 0.0800, 0.005: 0.0623, 0.01: 0.0274},
                        'A': {0.0025: 0.2670, 0.005: 0.2751, 0.01: 0.2757},
                        'B': {0.0025: 0.2673, 0.005: 0.2767, 0.01: 0.2828}}
EXP5877_SHARE0_AFTER = {'ORIG': {0.0025: 0.3586, 0.005: 0.3112, 0.01: 0.1975},
                        'A': {0.0025: 0.3800, 0.005: 0.3523, 0.01: 0.2540},
                        'B': {0.0025: 0.3970, 0.005: 0.3742, 0.01: 0.2856}}
EXP5877_SHARE2_AFTER = {'ORIG': {0.0025: 0.3896, 0.005: 0.4676, 0.01: 0.6226},
                        'A': {0.0025: 0.0743, 0.005: 0.0955, 0.01: 0.1617},
                        'B': {0.0025: 0.0545, 0.005: 0.0677, 0.01: 0.1089}}
for caliber in ('ORIG', 'A', 'B'):
    for c in COSTS5842:
        r = RES5872[(caliber, c)]
        assert abs(round(float(np.median(r['term'])), 4)
                   - EXP5877_TERM_AFTER[caliber][c]) < 5e-5, (caliber, c)
        assert abs(round(float(r['share'][3]), 4)
                   - EXP5877_SHARE3_AFTER[caliber][c]) < 5e-5, (caliber, c)
        assert int(np.argmax(r['share'])) == EXP5877_MAXSLOT_AFTER[caliber][c]
        assert abs(round(float(r['share'].max()), 4)
                   - EXP5877_MAXSHARE_AFTER[caliber][c]) < 5e-5, (caliber, c)
        assert abs(round(float(r['share'][6]), 4)
                   - EXP5877_SHARE6_AFTER[caliber][c]) < 5e-5, (caliber, c)
        assert abs(round(float(r['share'][0]), 4)
                   - EXP5877_SHARE0_AFTER[caliber][c]) < 5e-5, (caliber, c)
        assert abs(round(float(r['share'][2]), 4)
                   - EXP5877_SHARE2_AFTER[caliber][c]) < 5e-5, (caliber, c)
print('ASSERT5877 reproduce 5872 after-deletion anchors: term_med ORIG '
      '1.1649/1.1224/1.0432 A 1.2357/1.1928/1.1126 B 1.2322/1.1890/1.1083; '
      'share3 ORIG 0.0104/0.0114/0.0129 A 0.0758/0.0996/0.1763 B '
      '0.0744/0.0984/0.1791; maxslot ORIG 2/2/2 A 0/0/6 B 0/0/0 with maxshare '
      'ORIG 0.3896/0.4676/0.6226 A 0.3800/0.3523/0.2757 B 0.3970/0.3742/0.2856; '
      'share6/share0/share2 3x3 (incl B slot6@1% 0.2828) @0.25/0.5/1% OK',
      flush=True)

def shapley5877(a0, a1, b0, b1):
    f = lambda a, b: a/b
    num = ((f(a1, b0)-f(a0, b0)) + (f(a1, b1)-f(a0, b1)))/2
    den = ((f(a0, b1)-f(a0, b0)) + (f(a1, b1)-f(a1, b0)))/2
    assert abs(num+den-(f(a1, b1)-f(a0, b0))) < 1e-12
    return num, den

# ---- kept-trade composition per target slot (0 / 2-ORIG / 6-kept) ----
# deleted unique keys in slot6 (5862); slot0/slot2-ORIG have none
DELKEY5877 = {0: set(), 2: set(), 6: {(worst6['en'], worst6['i'])}}
assert syms[worst6['i']] == 'sz000031'
ROWS5877 = {}
for j in (0, 2, 6):
    inst_all = slot_tr[j]
    inst = [x for x in inst_all if (x[1], x[2]) not in DELKEY5877[j]]
    uniq = {}
    for sd, en, i, ex, fr, g in inst:
        u = uniq.setdefault((en, i), dict(freq=0, ex=set(), gross=g, frac=fr,
                                          seeds=set()))
        u['freq'] += 1; u['ex'].add(ex); u['seeds'].add(sd)
        assert abs(u['gross']-g) < 1e-15 and abs(u['frac']-fr) < 1e-15
    rows = []
    for (en, i), u in uniq.items():
        lf = {c: logfac5847(u['gross'], u['frac'], c) for c in COSTS5842}
        rows.append(dict(en=en, i=i, ex=sorted(u['ex'])[0], freq=u['freq'],
                         gross=u['gross'], frac=u['frac'], lf=lf,
                         contrib={c: u['freq']/30.0*lf[c] for c in COSTS5842}))
    rows.sort(key=lambda r: r['gross'])   # worst -> best
    ROWS5877[j] = rows
    sets_j = [set((x[1], x[2]) for x in inst if x[0] == sd) for sd in range(30)]
    n_seed = [len([x for x in inst if x[0] == sd]) for sd in range(30)]
    pair_inter = [len(sets_j[a] & sets_j[b]) for a in range(30)
                  for b in range(a+1, 30)]
    freq_ctr = Ctr5847(u['freq'] for u in uniq.values())
    # kept contributions sum to after-state logp mean (same all calibers for
    # slots 0/6; slot2 checked on ORIG only, A/B carry 5852 deletion)
    logp_mean = {}
    for c in COSTS5842:
        logp_mean[c] = float(RES5872[('ORIG', c)]['logp'][:, j].mean())
        assert abs(sum(r['contrib'][c] for r in rows) - logp_mean[c]) < 1e-12, (j, c)
        if j in (0, 6):
            for caliber in ('A', 'B'):
                assert np.allclose(RES5872[(caliber, c)]['logp'][:, j],
                                   RES5872[('ORIG', c)]['logp'][:, j],
                                   rtol=0, atol=1e-12)
    g_all = np.array([x[5] for x in inst])
    g_uniq = np.array([r['gross'] for r in rows])
    freq_w = np.array([r['freq'] for r in rows], float)
    print(f"UNIQ5877 slot={j} kept_instances30={len(inst)} "
          f"deleted_instances30={len(inst_all)-len(inst)} "
          f"n_per_seed_min={min(n_seed)} max={max(n_seed)} "
          f"mean={np.mean(n_seed):.2f} n_counter={dict(sorted(Ctr5847(n_seed).items()))} "
          f"unique_kept={len(uniq)} "
          f"distinct_entry_days={len(set(en for en, i in uniq))} "
          f"distinct_stocks={len(set(i for en, i in uniq))} "
          f"freq_counter={dict(sorted(freq_ctr.items()))} "
          f"instances_in_freq30={sum(u['freq'] for u in uniq.values() if u['freq'] == 30)} "
          f"distinct_seed_sets={len(set(frozenset(x) for x in sets_j))} "
          f"pairwise_intersect_mean={np.mean(pair_inter):.2f} "
          f"min={min(pair_inter)} max={max(pair_inter)} "
          f"entry_range={days[min(en for en, i in uniq)]}.."
          f"{days[max(en for en, i in uniq)]} "
          f"frac_min={min(x[4] for x in inst):.4f} "
          f"frac_mean={np.mean([x[4] for x in inst]):.4f} "
          f"exit_multi_per_unique={sum(1 for u in uniq.values() if len(u['ex']) > 1)}",
          flush=True)
    print(f"POOL5877 slot={j} pooled_kept={len(g_all)} "
          f"gross_mean={g_all.mean():+.4f} gross_med={np.median(g_all):+.4f} "
          f"gross_p10={np.percentile(g_all, 10):+.4f} "
          f"gross_p90={np.percentile(g_all, 90):+.4f} "
          f"gross_min={g_all.min():+.4f} gross_max={g_all.max():+.4f} "
          f"share_gross_pos={(g_all > 0).mean():.4f} "
          f"unique_gross_mean={g_uniq.mean():+.4f} "
          f"unique_gross_med={np.median(g_uniq):+.4f} "
          f"unique_gross_min={g_uniq.min():+.4f} "
          f"unique_gross_max={g_uniq.max():+.4f} "
          f"unique_share_gross_pos={(g_uniq > 0).mean():.4f} "
          f"freq_weighted_gross_mean={np.average(g_uniq, weights=freq_w):+.4f} "
          f"corr_freq_gross_unique="
          f"{(np.corrcoef(freq_w, g_uniq)[0, 1] if len(rows) > 2 and freq_w.std() > 0 else float('nan')):+.4f} "
          + ' '.join(f"logp_mean@{c:.5f}={logp_mean[c]:+.4f}" for c in COSTS5842)
          + f" per_trade_logfac_pooled@0.01={logp_mean[0.01]/np.mean(n_seed):+.5f}",
          flush=True)
    for rk, r in enumerate(rows):
        print(f"TRADE5877 slot={j} rank_worst={rk+1} entry={days[r['en']]} "
              f"exit={days[r['ex']]} code={syms[r['i']]} freq30={r['freq']} "
              f"gross={r['gross']:+.4f} frac={r['frac']:.4f} "
              f"logfac@0.0025={r['lf'][0.0025]:+.4f} "
              f"logfac@0.005={r['lf'][0.005]:+.4f} "
              f"logfac@0.01={r['lf'][0.01]:+.4f} "
              f"contrib_mean_logp@0.01={r['contrib'][0.01]:+.4f}",
              flush=True)
    # per entry-year logp contribution (freq-weighted, kept set)
    year_sum = {c: 0.0 for c in COSTS5842}
    for y in sorted(set(yrs[r['en']] for r in rows)):
        inst_y = [x for x in inst if yrs[x[1]] == y]
        uniq_y = [r for r in rows if yrs[r['en']] == y]
        cnt_seed = [sum(1 for x in inst_y if x[0] == sd) for sd in range(30)]
        g_y = np.array([x[5] for x in inst_y])
        parts = []
        for c in COSTS5842:
            contrib = sum(r['contrib'][c] for r in uniq_y)
            year_sum[c] += contrib
            parts.append(f"logp_contrib_mean@{c:.5f}={contrib:+.4f}")
        print(f"YEAR5877 slot={j} entry_year={y} "
              f"count_per_seed_mean={np.mean(cnt_seed):.2f} "
              f"count_min={min(cnt_seed)} count_max={max(cnt_seed)} "
              f"instances30={len(inst_y)} unique_kept={len(uniq_y)} "
              f"gross_pooled_mean={g_y.mean():+.4f} "
              f"gross_pooled_med={np.median(g_y):+.4f} "
              f"share_gross_pos={(g_y > 0).mean():.4f} "
              + ' '.join(parts), flush=True)
    for c in COSTS5842:
        assert abs(year_sum[c] - logp_mean[c]) < 1e-12, (j, c)
    # concentration of logp contribution @1%
    for k in (1, 3):
        if len(rows) >= k:
            w = sum(r['contrib'][0.01] for r in rows[:k])
            b = sum(r['contrib'][0.01] for r in rows[-k:])
            print(f"CONC5877 slot={j} k={k} worst{k}_contrib@0.01={w:+.4f} "
                  f"best{k}_contrib@0.01={b:+.4f} "
                  f"logp_mean@0.01={logp_mean[0.01]:+.4f}", flush=True)
print('ASSERT5877 kept unique-trade freq-weighted contributions and per-year '
      'contributions sum to after-state logp mean for slots 0/2(ORIG)/6 at '
      'all 3 costs; slot0/slot6 logp identical ORIG/A/B OK', flush=True)

# ---- head + gap to second-largest, target (caliber, slot) pairs ----
TARGETS5877 = (('A', 6), ('B', 0), ('B', 6), ('ORIG', 2))
for caliber, j in TARGETS5877:
    for c in COSTS5842:
        r = RES5872[(caliber, c)]
        logp, dev, hv = r['logp'], r['dev'], r['hv']
        hv_mean, share = r['hv_mean'], r['share']
        order = list(np.argsort(-share))
        rep_share = hv[:, j]/hv.sum(axis=1)
        devj = dev[:, j]; e_devsq = float((devj**2).mean())
        print(f"HEAD5877 caliber={caliber} slot={j} cost={c:.5f} "
              f"share={share[j]:.4f} rank_share={order.index(j)+1} "
              f"max_slot={order[0]}:{share[order[0]]:.4f} "
              f"second_slot={order[1]}:{share[order[1]]:.4f} "
              f"gap_max_minus_second_pp={(share[order[0]]-share[order[1]])*100:+.2f} "
              f"gap_vs_max_pp={(share[j]-share[order[0]])*100:+.2f} "
              f"share_over_equal125={share[j]/0.125:.4f} "
              f"logp_mean={logp[:, j].mean():+.4f} "
              f"logp_med={np.median(logp[:, j]):+.4f} "
              f"logp_sd={logp[:, j].std(ddof=1):.4f} "
              f"logp_min={logp[:, j].min():+.4f} logp_max={logp[:, j].max():+.4f} "
              f"slotmean_logp_mean={logp.mean(axis=1).mean():+.4f} "
              f"dev_mean={devj.mean():+.4f} dev_sd={devj.std(ddof=1):.4f} "
              f"E_devsq={e_devsq:.4f} "
              f"mean_part_share={devj.mean()**2/e_devsq:.4f} "
              f"var_part_share={devj.var()/e_devsq:.4f} "
              f"hv_mean={hv_mean[j]:.4f} hv_total_mean={hv_mean.sum():.4f} "
              f"rep_share_med={np.median(rep_share):.4f} "
              f"p10={np.percentile(rep_share, 10):.4f} "
              f"p90={np.percentile(rep_share, 90):.4f} "
              f"min={rep_share.min():.4f} max={rep_share.max():.4f} "
              f"rep_rank1_freq={(np.argmax(hv, axis=1) == j).mean():.4f} "
              f"cap_mean={np.exp(logp[:, j]).mean()/8:.4f} "
              f"HHI={float((share**2).sum()):.4f} "
              f"term_med={np.median(r['term']):.4f}", flush=True)
# full ranking / gap table all calibers (after state)
for caliber in ('ORIG', 'A', 'B'):
    for c in COSTS5842:
        r = RES5872[(caliber, c)]; share = r['share']
        order = list(np.argsort(-share))
        print(f"RANK5877 caliber={caliber} cost={c:.5f} order=" +
              '>'.join(f"{int(s)}:{share[s]:.4f}" for s in order) +
              f" gap_max_second_pp={(share[order[0]]-share[order[1]])*100:+.2f} "
              f"gap_second_third_pp={(share[order[1]]-share[order[2]])*100:+.2f} "
              f"HHI={float((share**2).sum()):.4f}", flush=True)

# ---- 5872 deletion effect on target shares (before RES5862 -> after) ----
for caliber, j in TARGETS5877:
    for c in COSTS5842:
        r0, r1 = RES5862[(caliber, c)], RES5872[(caliber, c)]
        a0, a1 = float(r0['hv_mean'][j]), float(r1['hv_mean'][j])
        b0, b1 = float(r0['hv_mean'].sum()), float(r1['hv_mean'].sum())
        num, den = shapley5877(a0, a1, b0, b1)
        print(f"DECOMP5877_DEL5872 caliber={caliber} slot={j} cost={c:.5f} "
              f"share {a0/b0:.4f}->{a1/b1:.4f} "
              f"dshare_pp={(a1/b1-a0/b0)*100:+.2f} "
              f"shapley_num_hv_pp={num*100:+.2f} "
              f"shapley_den_total_pp={den*100:+.2f} "
              f"hv {a0:.4f}->{a1:.4f} hv_total {b0:.4f}->{b1:.4f} "
              f"dev_mean {r0['dev'][:, j].mean():+.4f}->"
              f"{r1['dev'][:, j].mean():+.4f} "
              f"dev_shift={r1['dev'][:, j].mean()-r0['dev'][:, j].mean():+.4f} "
              f"pred_lf_w_over8={r1['lf_w']/8.0:+.4f} "
              f"logp_mean_unchanged={r1['logp'][:, j].mean():+.4f} "
              f"rank {int((r0['share'] > r0['share'][j]).sum())+1}->"
              f"{int((r1['share'] > r1['share'][j]).sum())+1}",
              flush=True)
        assert np.allclose(r1['dev'][:, j] - r0['dev'][:, j], r1['lf_w']/8.0,
                           rtol=0, atol=1e-12)

# ---- cost-tier change of target shares, after state (Shapley num/den) ----
for caliber, j in TARGETS5877:
    for c0, c1 in ((0.0025, 0.005), (0.005, 0.01), (0.0025, 0.01)):
        r0, r1 = RES5872[(caliber, c0)], RES5872[(caliber, c1)]
        a0, a1 = float(r0['hv_mean'][j]), float(r1['hv_mean'][j])
        b0, b1 = float(r0['hv_mean'].sum()), float(r1['hv_mean'].sum())
        num, den = shapley5877(a0, a1, b0, b1)
        d_hv = r1['hv_mean']-r0['hv_mean']
        print(f"COST5877 caliber={caliber} slot={j} {c0:.5f}->{c1:.5f} "
              f"share {a0/b0:.4f}->{a1/b1:.4f} "
              f"dshare_pp={(a1/b1-a0/b0)*100:+.2f} "
              f"shapley_num_hv_pp={num*100:+.2f} "
              f"shapley_den_total_pp={den*100:+.2f} "
              f"hv {a0:.4f}->{a1:.4f} dhv={a1-a0:+.4f} "
              f"hv_total {b0:.4f}->{b1:.4f} dhv_total={b1-b0:+.4f} "
              f"dhv_by_slot=" + '/'.join(f"{v:+.4f}" for v in d_hv) +
              f" dev_mean {r0['dev'][:, j].mean():+.4f}->"
              f"{r1['dev'][:, j].mean():+.4f} "
              f"logp_mean {r0['logp'][:, j].mean():+.4f}->"
              f"{r1['logp'][:, j].mean():+.4f} "
              f"dlogp_per_dc={(r1['logp'][:, j].mean()-r0['logp'][:, j].mean())/(c1-c0):+.2f} "
              f"slotmean_logp_mean {r0['logp'].mean(axis=1).mean():+.4f}->"
              f"{r1['logp'].mean(axis=1).mean():+.4f} "
              f"rank {int((r0['share'] > r0['share'][j]).sum())+1}->"
              f"{int((r1['share'] > r1['share'][j]).sum())+1} "
              f"max_slot {int(np.argmax(r0['share']))}:{r0['share'].max():.4f}->"
              f"{int(np.argmax(r1['share']))}:{r1['share'].max():.4f} "
              f"rep_rank1_freq {(np.argmax(r0['hv'], axis=1) == j).mean():.4f}->"
              f"{(np.argmax(r1['hv'], axis=1) == j).mean():.4f} "
              f"term_med {np.median(r0['term']):.4f}->"
              f"{np.median(r1['term']):.4f}", flush=True)

print('NOTE5877 max-slot composition under EX-POST deletion accounting only: '
      'background deletions (5852 slot2 worst-third A/B, 5862 slot6 worst '
      'sz000031, 5872 slot3 worst sh603983) chosen on realised gross, '
      'unknowable ex ante, NOT a filter, NOT tradable, no rule derived; '
      'engine not rerun, slots not refilled, deleted fac=1 cash, target-slot '
      'logp untouched by the 5872 deletion (only dev pressed by lf_w/8 and '
      'shares renormalised); pooled instances overlap across 30 seeds '
      '(unique kept trades printed); slot index is engine fill priority not '
      'an economic label; mainboard equal-weight, drawdown/weekly-t/'
      'random-pctile after deletion, rolling OOS not rerun unverified; '
      'amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5877 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5877')

# ================= 5882 second-slot composition after sh603983 deletion =====
# Question: 5877 decomposed the after-5872 largest half-variance slots
# (A slot6 0.2757 / B slot0 0.2856 @1%, ORIG slot2 0.6226). This item
# decomposes the SECOND-largest slots @1%: A slot0 (0.2540; largest @0.25%/
# 0.5%) and B slot6 (0.2828; second at all 3 tiers), plus ORIG slot0
# (0.1975; second at all 3 tiers) as comparator: kept-trade count / unique /
# freq, gross composition, per-entry-year logp contribution, dev/hv/share
# across the 3 cost tiers in the after-5872 state (Shapley num hv_j / den
# hv_total, 5877 caliber), the 5872-deletion share gain, and gaps to the
# largest and third slots. EX-POST accounting background (5852 slot2
# worst-third A/B + 5862 slot6 worst sz000031 + 5872 slot3 worst sh603983):
# all chosen on realised gross, unknowable ex ante, engine not rerun, slots
# not refilled, deleted fac=1. Kept sets: slot0 untouched by any deletion;
# slot6 kept = original 5 minus sz000031 (5862) = 4. Report only, NO filter,
# formal_pass=0, no pass claim.
print('SECTION5882 second-slot composition after sh603983 deletion '
      '(5877 verbatim, EX-POST accounting, report only no filter)', flush=True)

# ---- anchors: reproduce 5877 key numbers ----
EXP5882_TERM = {'ORIG': {0.0025: 1.1649, 0.005: 1.1224, 0.01: 1.0432},
                'A': {0.0025: 1.2357, 0.005: 1.1928, 0.01: 1.1126},
                'B': {0.0025: 1.2322, 0.005: 1.1890, 0.01: 1.1083}}
EXP5882_MAXSHARE = {'ORIG': {0.0025: 0.3896, 0.005: 0.4676, 0.01: 0.6226},
                    'A': {0.0025: 0.3800, 0.005: 0.3523, 0.01: 0.2757},
                    'B': {0.0025: 0.3970, 0.005: 0.3742, 0.01: 0.2856}}
EXP5882_SECONDSHARE = {'ORIG': {0.0025: 0.3586, 0.005: 0.3112, 0.01: 0.1975},
                       'A': {0.0025: 0.2670, 0.005: 0.2751, 0.01: 0.2540},
                       'B': {0.0025: 0.2673, 0.005: 0.2767, 0.01: 0.2828}}
EXP5882_SECONDSLOT = {'ORIG': {0.0025: 0, 0.005: 0, 0.01: 0},
                      'A': {0.0025: 6, 0.005: 6, 0.01: 0},
                      'B': {0.0025: 6, 0.005: 6, 0.01: 6}}
EXP5882_SHARE_A0 = {0.0025: 0.3800, 0.005: 0.3523, 0.01: 0.2540}
EXP5882_SHARE_B6 = {0.0025: 0.2673, 0.005: 0.2767, 0.01: 0.2828}
EXP5882_SHARE_ORIG0 = {0.0025: 0.3586, 0.005: 0.3112, 0.01: 0.1975}
for caliber in ('ORIG', 'A', 'B'):
    for c in COSTS5842:
        r = RES5872[(caliber, c)]
        order = list(np.argsort(-r['share']))
        assert abs(round(float(np.median(r['term'])), 4)
                   - EXP5882_TERM[caliber][c]) < 5e-5, (caliber, c)
        assert abs(round(float(r['share'].max()), 4)
                   - EXP5882_MAXSHARE[caliber][c]) < 5e-5, (caliber, c)
        assert int(order[1]) == EXP5882_SECONDSLOT[caliber][c], (caliber, c)
        assert abs(round(float(r['share'][order[1]]), 4)
                   - EXP5882_SECONDSHARE[caliber][c]) < 5e-5, (caliber, c)
for c in COSTS5842:
    assert abs(round(float(RES5872[('A', c)]['share'][0]), 4)
               - EXP5882_SHARE_A0[c]) < 5e-5, c
    assert abs(round(float(RES5872[('B', c)]['share'][6]), 4)
               - EXP5882_SHARE_B6[c]) < 5e-5, c
    assert abs(round(float(RES5872[('ORIG', c)]['share'][0]), 4)
               - EXP5882_SHARE_ORIG0[c]) < 5e-5, c
# headline @1% anchors named in the task
assert abs(round(float(RES5872[('A', 0.01)]['share'][6]), 4) - 0.2757) < 5e-5
assert abs(round(float(RES5872[('B', 0.01)]['share'][0]), 4) - 0.2856) < 5e-5
assert len(ROWS5877[0]) == 30 and len(ROWS5877[6]) == 4
print('ASSERT5882 reproduce 5877 anchors: term_med ORIG 1.1649/1.1224/1.0432 '
      'A 1.2357/1.1928/1.1126 B 1.2322/1.1890/1.1083; maxshare ORIG '
      '0.3896/0.4676/0.6226 A 0.3800/0.3523/0.2757(slot6@1%) B '
      '0.3970/0.3742/0.2856(slot0@1%); second slot ORIG 0/0/0 A 6/6/0 B 6/6/6 '
      'with secondshare ORIG 0.3586/0.3112/0.1975 A 0.2670/0.2751/0.2540 B '
      '0.2673/0.2767/0.2828; A slot0 share 0.3800/0.3523/0.2540, B slot6 '
      '0.2673/0.2767/0.2828, ORIG slot0 0.3586/0.3112/0.1975 @0.25/0.5/1%; '
      'kept unique slot0=30 slot6=4 OK', flush=True)

shapley5882 = shapley5877

# ---- kept-trade composition of the second slots (0 untouched / 6 kept) ----
# ROWS5877[j] already freq-weighted; re-verify sums and print 5882 lines.
for j in (0, 6):
    rows = ROWS5877[j]
    inst_all = slot_tr[j]
    inst = [x for x in inst_all if (x[1], x[2]) not in DELKEY5877[j]]
    sets_j = [set((x[1], x[2]) for x in inst if x[0] == sd) for sd in range(30)]
    n_seed = [len([x for x in inst if x[0] == sd]) for sd in range(30)]
    pair_inter = [len(sets_j[a] & sets_j[b]) for a in range(30)
                  for b in range(a+1, 30)]
    freq_ctr = Ctr5847(r['freq'] for r in rows)
    logp_mean = {}
    for c in COSTS5842:
        logp_mean[c] = float(RES5872[('ORIG', c)]['logp'][:, j].mean())
        assert abs(sum(r['contrib'][c] for r in rows) - logp_mean[c]) < 1e-12, (j, c)
        for caliber in ('A', 'B'):
            assert np.allclose(RES5872[(caliber, c)]['logp'][:, j],
                               RES5872[('ORIG', c)]['logp'][:, j],
                               rtol=0, atol=1e-12)
    g_all = np.array([x[5] for x in inst])
    g_uniq = np.array([r['gross'] for r in rows])
    freq_w = np.array([r['freq'] for r in rows], float)
    print(f"UNIQ5882 slot={j} kept_instances30={len(inst)} "
          f"deleted_instances30={len(inst_all)-len(inst)} "
          f"n_per_seed_min={min(n_seed)} max={max(n_seed)} "
          f"mean={np.mean(n_seed):.2f} n_counter={dict(sorted(Ctr5847(n_seed).items()))} "
          f"unique_kept={len(rows)} "
          f"distinct_entry_days={len(set(r['en'] for r in rows))} "
          f"distinct_stocks={len(set(r['i'] for r in rows))} "
          f"freq_counter={dict(sorted(freq_ctr.items()))} "
          f"instances_in_freq30={sum(r['freq'] for r in rows if r['freq'] == 30)} "
          f"distinct_seed_sets={len(set(frozenset(x) for x in sets_j))} "
          f"pairwise_intersect_mean={np.mean(pair_inter):.2f} "
          f"min={min(pair_inter)} max={max(pair_inter)} "
          f"entry_range={days[min(r['en'] for r in rows)]}.."
          f"{days[max(r['en'] for r in rows)]} "
          f"frac_min={min(x[4] for x in inst):.4f} "
          f"frac_mean={np.mean([x[4] for x in inst]):.4f}", flush=True)
    print(f"POOL5882 slot={j} pooled_kept={len(g_all)} "
          f"gross_mean={g_all.mean():+.4f} gross_med={np.median(g_all):+.4f} "
          f"gross_p10={np.percentile(g_all, 10):+.4f} "
          f"gross_p90={np.percentile(g_all, 90):+.4f} "
          f"gross_min={g_all.min():+.4f} gross_max={g_all.max():+.4f} "
          f"share_gross_pos={(g_all > 0).mean():.4f} "
          f"unique_gross_mean={g_uniq.mean():+.4f} "
          f"unique_gross_med={np.median(g_uniq):+.4f} "
          f"unique_gross_min={g_uniq.min():+.4f} "
          f"unique_gross_max={g_uniq.max():+.4f} "
          f"unique_share_gross_pos={(g_uniq > 0).mean():.4f} "
          f"freq_weighted_gross_mean={np.average(g_uniq, weights=freq_w):+.4f} "
          + ' '.join(f"logp_mean@{c:.5f}={logp_mean[c]:+.4f}" for c in COSTS5842)
          + f" per_trade_logfac_pooled@0.01={logp_mean[0.01]/np.mean(n_seed):+.5f} "
          f"dlogp_per_dc_0.0025to0.01={(logp_mean[0.01]-logp_mean[0.0025])/0.0075:+.2f}",
          flush=True)
    for rk, r in enumerate(rows):
        print(f"TRADE5882 slot={j} rank_worst={rk+1} entry={days[r['en']]} "
              f"exit={days[r['ex']]} code={syms[r['i']]} freq30={r['freq']} "
              f"gross={r['gross']:+.4f} frac={r['frac']:.4f} "
              f"logfac@0.0025={r['lf'][0.0025]:+.4f} "
              f"logfac@0.005={r['lf'][0.005]:+.4f} "
              f"logfac@0.01={r['lf'][0.01]:+.4f} "
              f"contrib_mean_logp@0.01={r['contrib'][0.01]:+.4f}", flush=True)
    year_sum = {c: 0.0 for c in COSTS5842}
    for y in sorted(set(yrs[r['en']] for r in rows)):
        inst_y = [x for x in inst if yrs[x[1]] == y]
        uniq_y = [r for r in rows if yrs[r['en']] == y]
        cnt_seed = [sum(1 for x in inst_y if x[0] == sd) for sd in range(30)]
        g_y = np.array([x[5] for x in inst_y])
        parts = []
        for c in COSTS5842:
            contrib = sum(r['contrib'][c] for r in uniq_y)
            year_sum[c] += contrib
            parts.append(f"logp_contrib_mean@{c:.5f}={contrib:+.4f}")
        print(f"YEAR5882 slot={j} entry_year={y} "
              f"count_per_seed_mean={np.mean(cnt_seed):.2f} "
              f"count_min={min(cnt_seed)} count_max={max(cnt_seed)} "
              f"instances30={len(inst_y)} unique_kept={len(uniq_y)} "
              f"gross_pooled_mean={g_y.mean():+.4f} "
              f"gross_pooled_med={np.median(g_y):+.4f} "
              f"share_gross_pos={(g_y > 0).mean():.4f} "
              + ' '.join(parts), flush=True)
    for c in COSTS5842:
        assert abs(year_sum[c] - logp_mean[c]) < 1e-12, (j, c)
    for k in (1, 3):
        if len(rows) >= k:
            w = sum(r['contrib'][0.01] for r in rows[:k])
            b = sum(r['contrib'][0.01] for r in rows[-k:])
            print(f"CONC5882 slot={j} k={k} worst{k}_contrib@0.01={w:+.4f} "
                  f"best{k}_contrib@0.01={b:+.4f} "
                  f"logp_mean@0.01={logp_mean[0.01]:+.4f}", flush=True)
print('ASSERT5882 kept unique-trade freq-weighted contributions and per-year '
      'contributions sum to after-state logp mean for slots 0/6 at all 3 '
      'costs; slot0/slot6 logp identical ORIG/A/B OK', flush=True)

# ---- head + gaps to largest/third, target (caliber, slot) pairs ----
TARGETS5882 = (('A', 0), ('B', 6), ('ORIG', 0))
for caliber, j in TARGETS5882:
    for c in COSTS5842:
        r = RES5872[(caliber, c)]
        logp, dev, hv = r['logp'], r['dev'], r['hv']
        hv_mean, share = r['hv_mean'], r['share']
        order = list(np.argsort(-share))
        rep_share = hv[:, j]/hv.sum(axis=1)
        rep_rank = (hv > hv[:, [j]]).sum(axis=1) + 1
        devj = dev[:, j]; e_devsq = float((devj**2).mean())
        print(f"HEAD5882 caliber={caliber} slot={j} cost={c:.5f} "
              f"share={share[j]:.4f} rank_share={order.index(j)+1} "
              f"max_slot={order[0]}:{share[order[0]]:.4f} "
              f"second_slot={order[1]}:{share[order[1]]:.4f} "
              f"third_slot={order[2]}:{share[order[2]]:.4f} "
              f"gap_vs_max_pp={(share[j]-share[order[0]])*100:+.2f} "
              f"gap_vs_third_pp={(share[j]-share[order[2]])*100:+.2f} "
              f"gap_max_second_pp={(share[order[0]]-share[order[1]])*100:+.2f} "
              f"gap_second_third_pp={(share[order[1]]-share[order[2]])*100:+.2f} "
              f"share_over_equal125={share[j]/0.125:.4f} "
              f"logp_mean={logp[:, j].mean():+.4f} "
              f"logp_med={np.median(logp[:, j]):+.4f} "
              f"logp_sd={logp[:, j].std(ddof=1):.4f} "
              f"logp_min={logp[:, j].min():+.4f} logp_max={logp[:, j].max():+.4f} "
              f"slotmean_logp_mean={logp.mean(axis=1).mean():+.4f} "
              f"dev_mean={devj.mean():+.4f} dev_sd={devj.std(ddof=1):.4f} "
              f"E_devsq={e_devsq:.4f} "
              f"mean_part_share={devj.mean()**2/e_devsq:.4f} "
              f"var_part_share={devj.var()/e_devsq:.4f} "
              f"hv_mean={hv_mean[j]:.4f} hv_total_mean={hv_mean.sum():.4f} "
              f"rep_share_med={np.median(rep_share):.4f} "
              f"p10={np.percentile(rep_share, 10):.4f} "
              f"p90={np.percentile(rep_share, 90):.4f} "
              f"min={rep_share.min():.4f} max={rep_share.max():.4f} "
              f"rep_rank1_freq={(rep_rank == 1).mean():.4f} "
              f"rep_rank2_freq={(rep_rank == 2).mean():.4f} "
              f"cap_mean={np.exp(logp[:, j]).mean()/8:.4f} "
              f"HHI={float((share**2).sum()):.4f} "
              f"term_med={np.median(r['term']):.4f}", flush=True)
for caliber in ('ORIG', 'A', 'B'):
    for c in COSTS5842:
        r = RES5872[(caliber, c)]; share = r['share']
        order = list(np.argsort(-share))
        print(f"RANK5882 caliber={caliber} cost={c:.5f} order=" +
              '>'.join(f"{int(s)}:{share[s]:.4f}" for s in order) +
              f" gap_max_second_pp={(share[order[0]]-share[order[1]])*100:+.2f} "
              f"gap_second_third_pp={(share[order[1]]-share[order[2]])*100:+.2f} "
              f"HHI={float((share**2).sum()):.4f}", flush=True)

# ---- 5872 deletion effect on target shares (before RES5862 -> after) ----
for caliber, j in TARGETS5882:
    for c in COSTS5842:
        r0, r1 = RES5862[(caliber, c)], RES5872[(caliber, c)]
        a0, a1 = float(r0['hv_mean'][j]), float(r1['hv_mean'][j])
        b0, b1 = float(r0['hv_mean'].sum()), float(r1['hv_mean'].sum())
        num, den = shapley5882(a0, a1, b0, b1)
        print(f"DECOMP5882_DEL5872 caliber={caliber} slot={j} cost={c:.5f} "
              f"share {a0/b0:.4f}->{a1/b1:.4f} "
              f"dshare_pp={(a1/b1-a0/b0)*100:+.2f} "
              f"shapley_num_hv_pp={num*100:+.2f} "
              f"shapley_den_total_pp={den*100:+.2f} "
              f"hv {a0:.4f}->{a1:.4f} hv_total {b0:.4f}->{b1:.4f} "
              f"dev_mean {r0['dev'][:, j].mean():+.4f}->"
              f"{r1['dev'][:, j].mean():+.4f} "
              f"dev_shift={r1['dev'][:, j].mean()-r0['dev'][:, j].mean():+.4f} "
              f"pred_lf_w_over8={r1['lf_w']/8.0:+.4f} "
              f"logp_mean_unchanged={r1['logp'][:, j].mean():+.4f} "
              f"rank {int((r0['share'] > r0['share'][j]).sum())+1}->"
              f"{int((r1['share'] > r1['share'][j]).sum())+1}", flush=True)
        assert np.allclose(r1['dev'][:, j] - r0['dev'][:, j], r1['lf_w']/8.0,
                           rtol=0, atol=1e-12)

# ---- cost-tier change of target shares, after state (Shapley num/den) ----
for caliber, j in TARGETS5882:
    for c0, c1 in ((0.0025, 0.005), (0.005, 0.01), (0.0025, 0.01)):
        r0, r1 = RES5872[(caliber, c0)], RES5872[(caliber, c1)]
        a0, a1 = float(r0['hv_mean'][j]), float(r1['hv_mean'][j])
        b0, b1 = float(r0['hv_mean'].sum()), float(r1['hv_mean'].sum())
        num, den = shapley5882(a0, a1, b0, b1)
        d_hv = r1['hv_mean']-r0['hv_mean']
        rank0 = (r0['hv'] > r0['hv'][:, [j]]).sum(axis=1) + 1
        rank1 = (r1['hv'] > r1['hv'][:, [j]]).sum(axis=1) + 1
        print(f"COST5882 caliber={caliber} slot={j} {c0:.5f}->{c1:.5f} "
              f"share {a0/b0:.4f}->{a1/b1:.4f} "
              f"dshare_pp={(a1/b1-a0/b0)*100:+.2f} "
              f"shapley_num_hv_pp={num*100:+.2f} "
              f"shapley_den_total_pp={den*100:+.2f} "
              f"hv {a0:.4f}->{a1:.4f} dhv={a1-a0:+.4f} "
              f"hv_total {b0:.4f}->{b1:.4f} dhv_total={b1-b0:+.4f} "
              f"dhv_by_slot=" + '/'.join(f"{v:+.4f}" for v in d_hv) +
              f" dev_mean {r0['dev'][:, j].mean():+.4f}->"
              f"{r1['dev'][:, j].mean():+.4f} "
              f"logp_mean {r0['logp'][:, j].mean():+.4f}->"
              f"{r1['logp'][:, j].mean():+.4f} "
              f"dlogp_per_dc={(r1['logp'][:, j].mean()-r0['logp'][:, j].mean())/(c1-c0):+.2f} "
              f"slotmean_logp_mean {r0['logp'].mean(axis=1).mean():+.4f}->"
              f"{r1['logp'].mean(axis=1).mean():+.4f} "
              f"rank {int((r0['share'] > r0['share'][j]).sum())+1}->"
              f"{int((r1['share'] > r1['share'][j]).sum())+1} "
              f"max_slot {int(np.argmax(r0['share']))}:{r0['share'].max():.4f}->"
              f"{int(np.argmax(r1['share']))}:{r1['share'].max():.4f} "
              f"rep_rank1_freq {(rank0 == 1).mean():.4f}->"
              f"{(rank1 == 1).mean():.4f} "
              f"rep_rank2_freq {(rank0 == 2).mean():.4f}->"
              f"{(rank1 == 2).mean():.4f} "
              f"term_med {np.median(r0['term']):.4f}->"
              f"{np.median(r1['term']):.4f}", flush=True)

print('NOTE5882 second-slot composition under EX-POST deletion accounting '
      'only: background deletions (5852 slot2 worst-third A/B, 5862 slot6 '
      'worst sz000031, 5872 slot3 worst sh603983) chosen on realised gross, '
      'unknowable ex ante, NOT a filter, NOT tradable, no rule derived; '
      'engine not rerun, slots not refilled, deleted fac=1 cash, target-slot '
      'logp untouched by the 5872 deletion (only dev pressed by lf_w/8 and '
      'shares renormalised); A slot0 is second only @1% (largest @0.25%/0.5%), '
      'B slot6 second at all tiers, ORIG slot0 second at all tiers; pooled '
      'instances overlap across 30 seeds (unique kept trades printed); slot '
      'index is engine fill priority not an economic label; mainboard '
      'equal-weight, drawdown/weekly-t/random-pctile after deletion, rolling '
      'OOS not rerun unverified; amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5882 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5882')

# ================= 5887 per-seed rank-1 composition: A slot0 vs B slot6 =====
# Question: 5882 found A slot0 mean half-variance share 0.3800/0.3523/0.2540
# (@0.25%/0.5%/1%; rank 1/1/2 by mean share) yet per-seed rank-1 frequency
# 0.7000 at ALL tiers (21/30 seeds), while B slot6 per-seed rank-1 = 0.3000
# and rank-2 = 0.7000 at all tiers. This item splits the 30 seeds: which
# seeds put A slot0 first, how that set relates to slot6 share and to the
# seed trade-table subsets (distinct schedules / fork trades), why @1% the
# mean share ranks slot0 second while 21/30 seeds rank it first (group
# decomposition of hv_mean gap and of mean per-seed share), and the B slot6
# per-seed contrast on the same seed partition. EX-POST accounting background
# unchanged (5852 slot2 worst-third A/B + 5862 slot6 worst sz000031 + 5872
# slot3 worst sh603983, all chosen on realised gross, unknowable ex ante,
# engine not rerun, slots not refilled, deleted fac=1). Per-seed share =
# hv_seed[j]/sum_k hv_seed[k]; mean share (5882) = hv_mean[j]/sum hv_mean,
# NOT the mean of per-seed shares -- both printed and distinguished.
# Report only, NO filter, formal_pass=0, no pass claim.
print('SECTION5887 per-seed rank1 composition A slot0 vs B slot6 '
      '(5882 verbatim, EX-POST accounting, report only no filter)', flush=True)

# ---- anchors: reproduce 5882 key numbers named in the task ----
EXP5887_SHARE_A0 = {0.0025: 0.3800, 0.005: 0.3523, 0.01: 0.2540}
EXP5887_SHARE_A6 = {0.0025: 0.2670, 0.005: 0.2751, 0.01: 0.2757}
EXP5887_SHARE_B6 = {0.0025: 0.2673, 0.005: 0.2767, 0.01: 0.2828}
EXP5887_SHARE_B0 = {0.0025: 0.3970, 0.005: 0.3742, 0.01: 0.2856}

def rank5887(hv, j):
    """per-seed rank of slot j (1 = largest hv), ties counted as not above."""
    return (hv > hv[:, [j]]).sum(axis=1) + 1

for c in COSTS5842:
    rA, rB = RES5872[('A', c)], RES5872[('B', c)]
    assert abs(round(float(rA['share'][0]), 4) - EXP5887_SHARE_A0[c]) < 5e-5, c
    assert abs(round(float(rA['share'][6]), 4) - EXP5887_SHARE_A6[c]) < 5e-5, c
    assert abs(round(float(rB['share'][6]), 4) - EXP5887_SHARE_B6[c]) < 5e-5, c
    assert abs(round(float(rB['share'][0]), 4) - EXP5887_SHARE_B0[c]) < 5e-5, c
    assert abs(float((rank5887(rA['hv'], 0) == 1).mean()) - 0.7000) < 1e-12, c
    assert abs(float((rank5887(rB['hv'], 6) == 1).mean()) - 0.3000) < 1e-12, c
    assert abs(float((rank5887(rB['hv'], 6) == 2).mean()) - 0.7000) < 1e-12, c
print('ASSERT5887 reproduce 5882: A slot0 mean share 0.3800/0.3523/0.2540 '
      'per-seed rank1 freq 0.7000 all tiers; A slot6 0.2670/0.2751/0.2757; '
      'B slot6 mean share 0.2673/0.2767/0.2828 per-seed rank1 0.3000 '
      'rank2 0.7000 all tiers; B slot0 0.3970/0.3742/0.2856 OK', flush=True)

# ---- seed partition from trade tables: distinct schedules / slot0 sets ----
# full schedule identity per seed: sorted (entry, stock, slot) triples
sched_key5887 = {sd: tuple(sorted((x[0], x[1], x[5]) for x in scheds[sd]))
                 for sd in range(30)}
sched_groups5887 = {}
for sd in range(30):
    sched_groups5887.setdefault(sched_key5887[sd], []).append(sd)
slot0_key5887 = {sd: frozenset((x[1], x[2]) for x in slot_tr[0] if x[0] == sd)
                  for sd in range(30)}
slot0_groups5887 = {}
for sd in range(30):
    slot0_groups5887.setdefault(slot0_key5887[sd], []).append(sd)
print(f"SEEDPART5887 distinct_full_schedules={len(sched_groups5887)} "
      f"sizes={sorted((len(v) for v in sched_groups5887.values()), reverse=True)} "
      f"distinct_slot0_sets={len(slot0_groups5887)} "
      f"sizes={sorted((len(v) for v in slot0_groups5887.values()), reverse=True)}",
      flush=True)
# label groups by size: G21 = larger slot0-set group, G9 = smaller (derived)
_groups_sorted = sorted(slot0_groups5887.items(), key=lambda kv: -len(kv[1]))
assert len(_groups_sorted) == 2
G21 = sorted(_groups_sorted[0][1]); G9 = sorted(_groups_sorted[1][1])
assert len(G21) == 21 and len(G9) == 9 and sorted(G21 + G9) == list(range(30))
# slot0-set partition == full-schedule partition?
assert sorted(sorted(v) for v in sched_groups5887.values()) == sorted([G21, G9])
for gname, gseeds in (('G21', G21), ('G9', G9)):
    ntr_g = [len(scheds[sd]) for sd in gseeds]
    slotn_g = {j: sorted(set(sum(1 for x in scheds[sd] if x[5] == j)
                             for sd in gseeds)) for j in range(8)}
    print(f"GROUP5887 {gname} n_seeds={len(gseeds)} seeds={gseeds} "
          f"trades_per_seed_counter={dict(sorted(Ctr5847(ntr_g).items()))} "
          f"slot_n_values=" + '/'.join(f"s{j}:{slotn_g[j]}" for j in range(8)),
          flush=True)
# fork trades: unique trades present in one group only, per slot
for j in range(8):
    set21 = set((x[1], x[2]) for x in slot_tr[j] if x[0] in G21)
    set9 = set((x[1], x[2]) for x in slot_tr[j] if x[0] in G9)
    only21, only9 = sorted(set21 - set9), sorted(set9 - set21)
    common = set21 & set9
    def _fmt5887(keys, j=j):
        out = []
        for (en, i) in keys:
            g = [x[5] for x in slot_tr[j] if (x[1], x[2]) == (en, i)][0]
            out.append(f"{syms[i]}@{days[en]}(gross={g:+.4f},"
                       f"logfac@0.01={logfac5847(g, 1.0, 0.01):+.4f})")
        return ','.join(out) if out else '-'
    print(f"FORK5887 slot={j} common_unique={len(common)} "
          f"only_G21={len(only21)}:{_fmt5887(only21)} "
          f"only_G9={len(only9)}:{_fmt5887(only9)}", flush=True)
# slot6 kept set identical in both groups (logp6 constant across seeds)
for c in COSTS5842:
    for caliber in ('A', 'B', 'ORIG'):
        lp6 = RES5872[(caliber, c)]['logp'][:, 6]
        assert float(lp6.max() - lp6.min()) < 1e-12, (caliber, c)
print('ASSERT5887 slot6 logp identical all 30 seeds all calibers/costs '
      '(kept 4 trades same set); seed partition = 2 distinct schedules '
      '21/9 = slot0-set partition OK', flush=True)

# ---- rank-set identity: which seeds rank A0 / A6 / B6 / B0 first, per tier --
for c in COSTS5842:
    rA, rB = RES5872[('A', c)], RES5872[('B', c)]
    sets5887 = {
        'A0_rank1': [sd for sd in range(30) if rank5887(rA['hv'], 0)[sd] == 1],
        'A0_rank2': [sd for sd in range(30) if rank5887(rA['hv'], 0)[sd] == 2],
        'A6_rank1': [sd for sd in range(30) if rank5887(rA['hv'], 6)[sd] == 1],
        'A6_rank2': [sd for sd in range(30) if rank5887(rA['hv'], 6)[sd] == 2],
        'B6_rank1': [sd for sd in range(30) if rank5887(rB['hv'], 6)[sd] == 1],
        'B6_rank2': [sd for sd in range(30) if rank5887(rB['hv'], 6)[sd] == 2],
        'B0_rank1': [sd for sd in range(30) if rank5887(rB['hv'], 0)[sd] == 1],
        'B0_rank2': [sd for sd in range(30) if rank5887(rB['hv'], 0)[sd] == 2],
    }
    argA = Ctr5847(int(np.argmax(rA['hv'][sd])) for sd in range(30))
    argB = Ctr5847(int(np.argmax(rB['hv'][sd])) for sd in range(30))
    print(f"RANKSET5887 cost={c:.5f} " +
          ' '.join(f"{k}={v}" for k, v in sets5887.items()) +
          f" argmax_counter_A={dict(sorted(argA.items()))} "
          f"argmax_counter_B={dict(sorted(argB.items()))} "
          f"A0_rank1_eq_G21={sets5887['A0_rank1'] == G21} "
          f"A6_rank1_eq_G9={sets5887['A6_rank1'] == G9} "
          f"B6_rank1_eq_G9={sets5887['B6_rank1'] == G9} "
          f"B6_rank2_eq_G21={sets5887['B6_rank2'] == G21} "
          f"B0_rank1_eq_G21={sets5887['B0_rank1'] == G21}", flush=True)

# ---- group means: rep share / hv / dev / logp for slots 0 and 6, A and B ---
for caliber in ('A', 'B'):
    for c in COSTS5842:
        r = RES5872[(caliber, c)]
        hv, dev, logp = r['hv'], r['dev'], r['logp']
        rep = hv / hv.sum(axis=1, keepdims=True)
        for gname, gseeds in (('G21', G21), ('G9', G9), ('ALL30', list(range(30)))):
            gi = np.array(gseeds)
            print(f"GROUPMEAN5887 caliber={caliber} cost={c:.5f} group={gname} "
                  f"n={len(gseeds)} "
                  f"rep_share0_mean={rep[gi, 0].mean():.4f} "
                  f"rep_share0_sd={rep[gi, 0].std(ddof=1) if len(gi) > 1 else 0:.4f} "
                  f"rep_share6_mean={rep[gi, 6].mean():.4f} "
                  f"rep_share6_sd={rep[gi, 6].std(ddof=1) if len(gi) > 1 else 0:.4f} "
                  f"rep_gap0minus6_pp={(rep[gi, 0].mean()-rep[gi, 6].mean())*100:+.2f} "
                  f"hv0_mean={hv[gi, 0].mean():.4f} hv6_mean={hv[gi, 6].mean():.4f} "
                  f"hv_gap0minus6={hv[gi, 0].mean()-hv[gi, 6].mean():+.4f} "
                  f"hv_total_mean={hv[gi].sum(axis=1).mean():.4f} "
                  f"dev0_mean={dev[gi, 0].mean():+.4f} dev6_mean={dev[gi, 6].mean():+.4f} "
                  f"logp0_mean={logp[gi, 0].mean():+.4f} "
                  f"logp6_mean={logp[gi, 6].mean():+.4f} "
                  f"slotmean_logp_mean={logp[gi].mean(axis=1).mean():+.4f} "
                  f"rank0_counter={dict(sorted(Ctr5847(int(x) for x in rank5887(hv, 0)[gi]).items()))} "
                  f"rank6_counter={dict(sorted(Ctr5847(int(x) for x in rank5887(hv, 6)[gi]).items()))} "
                  f"term_mean={r['term'][gi].mean():.4f} term_med={np.median(r['term'][gi]):.4f}",
                  flush=True)

# ---- mean-share vs per-seed decomposition (the @1% paradox), all tiers ----
for caliber in ('A', 'B'):
    for c in COSTS5842:
        r = RES5872[(caliber, c)]
        hv = r['hv']; rep = hv / hv.sum(axis=1, keepdims=True)
        hv_mean, share = r['hv_mean'], r['share']
        # group contributions to hv_mean gap (slot6 - slot0)
        contrib = {}
        for gname, gseeds in (('G21', G21), ('G9', G9)):
            gi = np.array(gseeds)
            contrib[gname] = (len(gseeds)/30.0) * float(
                hv[gi, 6].mean() - hv[gi, 0].mean())
        gap_hv = float(hv_mean[6] - hv_mean[0])
        assert abs(contrib['G21'] + contrib['G9'] - gap_hv) < 1e-12
        # group contributions to mean per-seed share gap (slot6 - slot0)
        contrib_rep = {}
        for gname, gseeds in (('G21', G21), ('G9', G9)):
            gi = np.array(gseeds)
            contrib_rep[gname] = (len(gseeds)/30.0) * float(
                rep[gi, 6].mean() - rep[gi, 0].mean())
        gap_rep = float(rep[:, 6].mean() - rep[:, 0].mean())
        assert abs(contrib_rep['G21'] + contrib_rep['G9'] - gap_rep) < 1e-12
        print(f"MEANDECOMP5887 caliber={caliber} cost={c:.5f} "
              f"mean_share0={share[0]:.4f} mean_share6={share[6]:.4f} "
              f"mean_share_gap6minus0_pp={(share[6]-share[0])*100:+.2f} "
              f"hv_mean0={hv_mean[0]:.4f} hv_mean6={hv_mean[6]:.4f} "
              f"hv_mean_gap6minus0={gap_hv:+.4f} "
              f"hv_gap_contrib_G21={contrib['G21']:+.4f} "
              f"hv_gap_contrib_G9={contrib['G9']:+.4f} "
              f"hv_gap_contrib_G9_over_net="
              f"{contrib['G9']/gap_hv if abs(gap_hv) > 1e-15 else float('nan'):+.4f} "
              f"share_gap_pp_from_G21={contrib['G21']/hv_mean.sum()*100:+.2f} "
              f"share_gap_pp_from_G9={contrib['G9']/hv_mean.sum()*100:+.2f} "
              f"mean_rep_share0={rep[:, 0].mean():.4f} "
              f"mean_rep_share6={rep[:, 6].mean():.4f} "
              f"mean_rep_gap6minus0_pp={gap_rep*100:+.2f} "
              f"rep_gap_contrib_G21_pp={contrib_rep['G21']*100:+.2f} "
              f"rep_gap_contrib_G9_pp={contrib_rep['G9']*100:+.2f} "
              f"median_rep_share0={np.median(rep[:, 0]):.4f} "
              f"median_rep_share6={np.median(rep[:, 6]):.4f} "
              f"per_seed_rank1_freq0={(rank5887(hv, 0) == 1).mean():.4f} "
              f"per_seed_rank1_freq6={(rank5887(hv, 6) == 1).mean():.4f} "
              f"hv_total_mean={hv_mean.sum():.4f}", flush=True)

# ---- why slot6 share differs by group though logp6 is constant -----------
# dev6 = logp6 - slotmean; slotmean group gap decomposed by slot logp gaps.
for caliber in ('A', 'B'):
    for c in COSTS5842:
        r = RES5872[(caliber, c)]
        logp, dev = r['logp'], r['dev']
        d_logp = logp[G9].mean(axis=0) - logp[G21].mean(axis=0)  # G9 - G21
        d_slotmean = float(logp[G9].mean(axis=1).mean()
                           - logp[G21].mean(axis=1).mean())
        assert abs(d_logp.sum()/8.0 - d_slotmean) < 1e-12
        assert abs(float(dev[G9, 6].mean() - dev[G21, 6].mean())
                   + d_slotmean) < 1e-12  # logp6 const => d_dev6 = -d_slotmean
        assert abs(float(dev[G9, 0].mean() - dev[G21, 0].mean())
                   - (d_logp[0] - d_slotmean)) < 1e-12
        print(f"SLOTMEANDECOMP5887 caliber={caliber} cost={c:.5f} "
              f"d_slotmean_G9minusG21={d_slotmean:+.4f} "
              f"d_logp_by_slot_G9minusG21=" +
              '/'.join(f"{v:+.4f}" for v in d_logp) +
              f" d_logp_over8_by_slot=" +
              '/'.join(f"{v/8:+.4f}" for v in d_logp) +
              f" d_dev0={dev[G9, 0].mean()-dev[G21, 0].mean():+.4f} "
              f"d_dev6={dev[G9, 6].mean()-dev[G21, 6].mean():+.4f} "
              f"logp6_const={logp[0, 6]:+.4f}", flush=True)

# ---- per-seed table @1% (A and B side by side) + rank strings all tiers ---
for sd in range(30):
    gname = 'G21' if sd in G21 else 'G9'
    fork0 = [f"{syms[x[2]]}@{days[x[1]]}" for x in slot_tr[0]
             if x[0] == sd and (x[1], x[2]) not in
             (set((y[1], y[2]) for y in slot_tr[0] if y[0] in (G9 if sd in G21 else G21)))]
    parts = []
    for caliber in ('A', 'B'):
        r = RES5872[(caliber, 0.01)]
        hv, dev, logp = r['hv'], r['dev'], r['logp']
        rep = hv / hv.sum(axis=1, keepdims=True)
        parts.append(
            f"{caliber}:logp0={logp[sd, 0]:+.4f} dev0={dev[sd, 0]:+.4f} "
            f"hv0={hv[sd, 0]:.4f} rep0={rep[sd, 0]:.4f} "
            f"rank0={int(rank5887(hv, 0)[sd])} "
            f"logp6={logp[sd, 6]:+.4f} dev6={dev[sd, 6]:+.4f} "
            f"hv6={hv[sd, 6]:.4f} rep6={rep[sd, 6]:.4f} "
            f"rank6={int(rank5887(hv, 6)[sd])} "
            f"argmax={int(np.argmax(hv[sd]))} "
            f"rep_gap0minus6_pp={(rep[sd, 0]-rep[sd, 6])*100:+.2f} "
            f"hv_total={hv[sd].sum():.4f} term={r['term'][sd]:.4f}")
    rank_str = []
    for caliber, j in (('A', 0), ('A', 6), ('B', 6), ('B', 0)):
        rank_str.append(f"{caliber}{j}_ranks=" + '/'.join(
            str(int(rank5887(RES5872[(caliber, c)]['hv'], j)[sd]))
            for c in COSTS5842))
    print(f"SEED5887 seed={sd} group={gname} n_trades={len(scheds[sd])} "
          f"slot0_fork_trade={','.join(fork0) if fork0 else '-'} " +
          ' | '.join(parts) + ' ' + ' '.join(rank_str), flush=True)

# within-group identity check: are per-seed hv vectors identical inside group?
for caliber in ('A', 'B'):
    for c in COSTS5842:
        hv = RES5872[(caliber, c)]['hv']
        for gname, gseeds in (('G21', G21), ('G9', G9)):
            spread = float(np.abs(hv[gseeds] - hv[gseeds[0]]).max())
            print(f"WITHIN5887 caliber={caliber} cost={c:.5f} group={gname} "
                  f"max_abs_hv_dev_from_first_seed={spread:.2e} "
                  f"distinct_hv_vectors={len(set(tuple(np.round(hv[sd], 12)) for sd in gseeds))}",
                  flush=True)

# exact group hv levels + second-slot identity + weighted-mean identity:
# mean share_j = sum_seed hv_seed[j]/sum_seed hv_total_seed is the
# hv_total-weighted average of per-seed shares (G21 total >> G9 total).
for caliber in ('A', 'B'):
    for c in COSTS5842:
        r = RES5872[(caliber, c)]; hv = r['hv']
        rep = hv / hv.sum(axis=1, keepdims=True)
        w = hv.sum(axis=1) / hv.sum()
        for j in (0, 6):
            assert abs(float((w * rep[:, j]).sum()) - float(r['share'][j])) < 1e-12
        second_ctr = Ctr5847(int(np.argsort(-hv[sd])[1]) for sd in range(30))
        print(f"EXACT5887 caliber={caliber} cost={c:.5f} "
              f"G21_hv0={hv[G21, 0].mean():.6f} G21_hv6={hv[G21, 6].mean():.6f} "
              f"G21_hv_total={hv[G21].sum(axis=1).mean():.6f} "
              f"G9_hv0={hv[G9, 0].mean():.6f} G9_hv6={hv[G9, 6].mean():.6f} "
              f"G9_hv_total={hv[G9].sum(axis=1).mean():.6f} "
              f"hv_total_ratio_G21_over_G9="
              f"{hv[G21].sum(axis=1).mean()/hv[G9].sum(axis=1).mean():.4f} "
              f"hv6_ratio_G9_over_G21={hv[G9, 6].mean()/hv[G21, 6].mean():.4f} "
              f"hv0_ratio_G9_over_G21={hv[G9, 0].mean()/hv[G21, 0].mean():.4f} "
              f"second_slot_counter={dict(sorted(second_ctr.items()))} "
              f"second_slot_G21={int(np.argsort(-hv[G21[0]])[1])} "
              f"second_slot_G9={int(np.argsort(-hv[G9[0]])[1])}", flush=True)
print('ASSERT5887 mean share = hv_total-weighted average of per-seed shares '
      'for slots 0/6, A/B, all tiers OK', flush=True)

print('NOTE5887 per-seed rank1 composition under EX-POST deletion accounting '
      'only: background deletions (5852 slot2 worst-third A/B, 5862 slot6 '
      'worst sz000031, 5872 slot3 worst sh603983) chosen on realised gross, '
      'unknowable ex ante, NOT a filter, NOT tradable, no rule derived; '
      'engine not rerun, slots not refilled, deleted fac=1 cash; 30 seeds '
      'collapse to 2 distinct trade tables (21/9) so per-seed frequencies '
      'are replication weights of 2 schedules, not 30 independent draws; '
      'mean share = hv_mean share, distinct from mean per-seed share; slot '
      'index is engine fill priority not an economic label; mainboard '
      'equal-weight, drawdown/weekly-t/random-pctile after deletion, rolling '
      'OOS not rerun unverified; amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5887 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5887')

# ================= 5892 G21/G9 two-table slot composition ====================
# Question: 5887 collapsed 30 seeds to 2 distinct trade tables G21 (21 seeds,
# 114 trades) / G9 (9 seeds, 113 trades), A slot0 per-seed rank1 freq 0.7000
# = G21 at all cost tiers. This item compares the two tables slot by slot
# (slots 0-7): per-table share (= representative-seed hv_j / hv_total, group
# members identical), hv, logp, dev, within-table rank, G9-G21 differences,
# each slot's contribution to the hv_total gap, and a Shapley numerator
# (own hv) / denominator (hv_total) split of each slot's share gap; plus the
# slot0 fork-ticket contribution: G21-only sh605198@2026-01-12 vs G9-only
# sh603299@2026-01-13 on a common 28-trade base (direct logfac contribution
# and a pure accounting swap of only that one logfac, other 7 slots held,
# slotmean recomputed -- NOT an engine rerun, ignores the fork chain in
# slots 1/2/3/7, NOT tradable). EX-POST accounting background unchanged
# (5852 slot2 worst-third A/B + 5862 slot6 worst sz000031 + 5872 slot3 worst
# sh603983, chosen on realised gross, unknowable ex ante, engine not rerun,
# slots not refilled, deleted fac=1). No new sampling. Report only, NO
# filter, formal_pass=0, no pass claim.
print('SECTION5892 G21/G9 two-table slot composition + slot0 fork tickets '
      '(5887 verbatim, EX-POST accounting, report only no filter)', flush=True)

# ---- anchors: reproduce 5887 key numbers named in the task ----
assert len(G21) == 21 and len(G9) == 9
assert G21 == [0, 2, 3, 4, 5, 7, 8, 10, 12, 13, 15, 16, 17, 18, 19, 20, 22,
               25, 26, 28, 29]
assert G9 == [1, 6, 9, 11, 14, 21, 23, 24, 27]
assert len(sched_groups5887) == 2
assert sorted(len(v) for v in sched_groups5887.values()) == [9, 21]
for c in COSTS5842:
    rA = RES5872[('A', c)]
    assert abs(float((rank5887(rA['hv'], 0) == 1).mean()) - 0.7000) < 1e-12, c
    assert [sd for sd in range(30)
            if rank5887(rA['hv'], 0)[sd] == 1] == G21, c
    # group members identical hv/logp vectors (representative = first seed)
    for gseeds in (G21, G9):
        assert float(np.abs(rA['hv'][gseeds]
                            - rA['hv'][gseeds[0]]).max()) < 1e-12, c
        assert float(np.abs(rA['logp'][gseeds]
                            - rA['logp'][gseeds[0]]).max()) < 1e-12, c
# slot0 fork tickets identity
_set21_0 = set((x[1], x[2]) for x in slot_tr[0] if x[0] in G21)
_set9_0 = set((x[1], x[2]) for x in slot_tr[0] if x[0] in G9)
_only21_0 = sorted(_set21_0 - _set9_0); _only9_0 = sorted(_set9_0 - _set21_0)
assert len(_set21_0 & _set9_0) == 28
assert len(_only21_0) == 1 and len(_only9_0) == 1
assert syms[_only21_0[0][1]] == 'sh605198' and days[_only21_0[0][0]] == '2026-01-12'
assert syms[_only9_0[0][1]] == 'sh603299' and days[_only9_0[0][0]] == '2026-01-13'
print('ASSERT5892 reproduce 5887: A slot0 per-seed rank1 freq 0.7000=G21 '
      'all tiers; two tables 21/9 (distinct_full_schedules=2); slot0 fork '
      'G21-only sh605198@2026-01-12 vs G9-only sh603299@2026-01-13 common=28; '
      'group hv/logp vectors identical within group OK', flush=True)

REP5892 = {'G21': G21[0], 'G9': G9[0]}
# raw slot counts per table + kept counts after ex-post deletions
# (slot2: A keep13 / B keep14 per seed; slot3 -1 worst; slot6 -1 worst)
for gname, gseeds in (('G21', G21), ('G9', G9)):
    sd = REP5892[gname]
    raw_n = [sum(1 for x in scheds[sd] if x[5] == j) for j in range(8)]
    keptA = raw_n.copy(); keptB = raw_n.copy()
    keptA[2] = 13; keptB[2] = 14; keptA[3] -= 1; keptB[3] -= 1
    keptA[6] -= 1; keptB[6] -= 1
    print(f"TABLE5892 {gname} rep_seed={sd} n_seeds={len(gseeds)} "
          f"seeds={gseeds} trades_per_seed={len(scheds[sd])} "
          f"raw_slot_n={'/'.join(str(v) for v in raw_n)} "
          f"kept_slot_n_A={'/'.join(str(v) for v in keptA)} "
          f"kept_slot_n_B={'/'.join(str(v) for v in keptB)} "
          f"kept_total_A={sum(keptA)} kept_total_B={sum(keptB)}", flush=True)

# ---- per-slot composition: G21 vs G9 share/hv/logp/dev/rank, A/B, 3 costs --
for caliber in ('A', 'B'):
    for c in COSTS5842:
        r = RES5872[(caliber, c)]
        hv = {g: r['hv'][REP5892[g]] for g in ('G21', 'G9')}
        logp = {g: r['logp'][REP5892[g]] for g in ('G21', 'G9')}
        dev = {g: r['dev'][REP5892[g]] for g in ('G21', 'G9')}
        tot = {g: float(hv[g].sum()) for g in ('G21', 'G9')}
        shr = {g: hv[g] / tot[g] for g in ('G21', 'G9')}
        for g in ('G21', 'G9'):
            assert abs(float(shr[g].sum()) - 1.0) < 1e-12
            assert abs(float(dev[g].sum())) < 1e-12
        d_tot = tot['G9'] - tot['G21']
        assert abs(float((hv['G9'] - hv['G21']).sum()) - d_tot) < 1e-12
        print(f"TOTAL5892 caliber={caliber} cost={c:.5f} "
              f"G21_hv_total={tot['G21']:.6f} G9_hv_total={tot['G9']:.6f} "
              f"d_hv_total_G9minusG21={d_tot:+.6f} "
              f"hv_total_ratio_G21_over_G9={tot['G21']/tot['G9']:.4f} "
              f"G21_slotmean_logp={logp['G21'].mean():+.4f} "
              f"G9_slotmean_logp={logp['G9'].mean():+.4f} "
              f"d_slotmean={logp['G9'].mean()-logp['G21'].mean():+.4f} "
              f"G21_term={r['term'][REP5892['G21']]:.4f} "
              f"G9_term={r['term'][REP5892['G9']]:.4f} "
              f"d_term={r['term'][REP5892['G9']]-r['term'][REP5892['G21']]:+.4f} "
              f"G21_share_vec=" + '/'.join(f"{v:.4f}" for v in shr['G21']) +
              f" G9_share_vec=" + '/'.join(f"{v:.4f}" for v in shr['G9']) +
              f" G21_rank_order=" + '>'.join(
                  str(int(j)) for j in np.argsort(-hv['G21'])) +
              f" G9_rank_order=" + '>'.join(
                  str(int(j)) for j in np.argsort(-hv['G9'])), flush=True)
        for j in range(8):
            # Shapley split of share gap: own-hv (numerator) vs total (denom)
            a0, a1 = float(hv['G21'][j]), float(hv['G9'][j])
            b0, b1 = tot['G21'], tot['G9']
            f5892 = lambda a, b: a / b
            num = ((f5892(a1, b0) - f5892(a0, b0))
                   + (f5892(a1, b1) - f5892(a0, b1))) / 2
            den = ((f5892(a0, b1) - f5892(a0, b0))
                   + (f5892(a1, b1) - f5892(a1, b0))) / 2
            assert abs(num + den - (shr['G9'][j] - shr['G21'][j])) < 1e-12
            rank21 = int((hv['G21'] > hv['G21'][j]).sum()) + 1
            rank9 = int((hv['G9'] > hv['G9'][j]).sum()) + 1
            print(f"SLOT5892 caliber={caliber} cost={c:.5f} slot={j} "
                  f"G21_share={shr['G21'][j]:.4f} G9_share={shr['G9'][j]:.4f} "
                  f"d_share_pp={(shr['G9'][j]-shr['G21'][j])*100:+.2f} "
                  f"G21_hv={hv['G21'][j]:.6f} G9_hv={hv['G9'][j]:.6f} "
                  f"d_hv={hv['G9'][j]-hv['G21'][j]:+.6f} "
                  f"hv_ratio_G9_over_G21="
                  f"{hv['G9'][j]/hv['G21'][j] if hv['G21'][j] > 0 else float('nan'):.4f} "
                  f"contrib_to_d_hv_total="
                  f"{(hv['G9'][j]-hv['G21'][j])/d_tot:+.4f} "
                  f"share_gap_num_pp={num*100:+.2f} "
                  f"share_gap_den_pp={den*100:+.2f} "
                  f"G21_logp={logp['G21'][j]:+.4f} G9_logp={logp['G9'][j]:+.4f} "
                  f"d_logp={logp['G9'][j]-logp['G21'][j]:+.4f} "
                  f"G21_dev={dev['G21'][j]:+.4f} G9_dev={dev['G9'][j]:+.4f} "
                  f"d_dev={dev['G9'][j]-dev['G21'][j]:+.4f} "
                  f"G21_rank={rank21} G9_rank={rank9}", flush=True)

# ---- slot0 fork tickets: direct contribution + accounting swap ------------
def _fork_rec5892(key, gseeds):
    recs = [x for x in slot_tr[0]
            if (x[1], x[2]) == key and x[0] in gseeds]
    assert len(recs) == len(gseeds)
    assert len(set((x[3], x[4], x[5]) for x in recs)) == 1
    return recs[0]  # (seed, entry, stock, exit, frac, gross)

fork21 = _fork_rec5892(_only21_0[0], G21)
fork9 = _fork_rec5892(_only9_0[0], G9)
for tag, rec in (('G21only', fork21), ('G9only', fork9)):
    print(f"FORK5892 {tag} {syms[rec[2]]} entry={days[rec[1]]} "
          f"exit={days[rec[3]]} frac={rec[4]:.4f} gross={rec[5]:+.4f} " +
          ' '.join(f"logfac@{c:.5f}={logfac5847(rec[5], rec[4], c):+.4f}"
                   for c in COSTS5842), flush=True)
print(f"FORK5892 gross_diff_G21minusG9={fork21[5]-fork9[5]:+.4f} " +
      ' '.join(f"logfac_diff@{c:.5f}="
               f"{logfac5847(fork21[5], fork21[4], c)-logfac5847(fork9[5], fork9[4], c):+.4f}"
               for c in COSTS5842), flush=True)

for caliber in ('A', 'B'):
    for c in COSTS5842:
        r = RES5872[(caliber, c)]
        lf21 = logfac5847(fork21[5], fork21[4], c)
        lf9 = logfac5847(fork9[5], fork9[4], c)
        logp0 = {g: float(r['logp'][REP5892[g], 0]) for g in ('G21', 'G9')}
        # common 28-trade base must be identical: logp0 - fork logfac
        common21 = logp0['G21'] - lf21
        common9 = logp0['G9'] - lf9
        assert abs(common21 - common9) < 1e-9, (caliber, c, common21, common9)
        assert abs((logp0['G21'] - logp0['G9']) - (lf21 - lf9)) < 1e-9
        hv0 = {g: float(r['hv'][REP5892[g], 0]) for g in ('G21', 'G9')}
        tot = {g: float(r['hv'][REP5892[g]].sum()) for g in ('G21', 'G9')}
        shr0 = {g: hv0[g] / tot[g] for g in ('G21', 'G9')}
        # accounting swap: replace only slot0 fork logfac, other 7 slots held,
        # slotmean/dev/hv/share/rank recomputed. NOT an engine rerun.
        swap = {}
        for g, lf_new in (('G21', lf9), ('G9', lf21)):
            lp = r['logp'][REP5892[g]].copy()
            lp[0] = lp[0] - (lf21 if g == 'G21' else lf9) + lf_new
            dv = lp - lp.mean(); hvv = dv**2 / 16.0
            swap[g] = dict(logp0=float(lp[0]), dev0=float(dv[0]),
                           hv0=float(hvv[0]), hv_total=float(hvv.sum()),
                           share0=float(hvv[0] / hvv.sum()),
                           rank0=int((hvv > hvv[0]).sum()) + 1,
                           argmax=int(np.argmax(hvv)),
                           term=float(np.exp(lp).mean()))
        # swapped G21 logp0 == actual G9 logp0 and vice versa (common base)
        assert abs(swap['G21']['logp0'] - logp0['G9']) < 1e-9
        assert abs(swap['G9']['logp0'] - logp0['G21']) < 1e-9
        print(f"SLOT0FORK5892 caliber={caliber} cost={c:.5f} "
              f"common28_logp={common21:+.4f} "
              f"G21_logp0={logp0['G21']:+.4f} G9_logp0={logp0['G9']:+.4f} "
              f"d_logp0_G21minusG9={logp0['G21']-logp0['G9']:+.4f} "
              f"fork_logfac_G21={lf21:+.4f} fork_logfac_G9={lf9:+.4f} "
              f"fork_share_of_logp0_G21={lf21/logp0['G21']:+.4f} "
              f"fork_share_of_logp0_G9={lf9/logp0['G9']:+.4f} "
              f"common_share_of_logp0_G21={common21/logp0['G21']:+.4f} "
              f"common_share_of_logp0_G9={common9/logp0['G9']:+.4f} "
              f"G21_hv0={hv0['G21']:.6f} G9_hv0={hv0['G9']:.6f} "
              f"d_hv0_G9minusG21={hv0['G9']-hv0['G21']:+.6f} "
              f"G21_share0={shr0['G21']:.4f} G9_share0={shr0['G9']:.4f} "
              f"d_share0_pp={(shr0['G9']-shr0['G21'])*100:+.2f} "
              f"swap_G21withG9fork_logp0={swap['G21']['logp0']:+.4f} "
              f"dev0={swap['G21']['dev0']:+.4f} hv0={swap['G21']['hv0']:.6f} "
              f"hv_total={swap['G21']['hv_total']:.6f} "
              f"share0={swap['G21']['share0']:.4f} "
              f"rank0={swap['G21']['rank0']} argmax={swap['G21']['argmax']} "
              f"term={swap['G21']['term']:.4f} "
              f"swap_G9withG21fork_logp0={swap['G9']['logp0']:+.4f} "
              f"dev0={swap['G9']['dev0']:+.4f} hv0={swap['G9']['hv0']:.6f} "
              f"hv_total={swap['G9']['hv_total']:.6f} "
              f"share0={swap['G9']['share0']:.4f} "
              f"rank0={swap['G9']['rank0']} argmax={swap['G9']['argmax']} "
              f"term={swap['G9']['term']:.4f} "
              f"swap_share0_pp_vs_actual_G21="
              f"{(swap['G21']['share0']-shr0['G21'])*100:+.2f} "
              f"swap_share0_pp_vs_actual_G9="
              f"{(swap['G9']['share0']-shr0['G9'])*100:+.2f}", flush=True)
# A/B slot0 logp identical (deletions are in slots 2/3/6 only)
for c in COSTS5842:
    assert np.allclose(RES5872[('A', c)]['logp'][:, 0],
                       RES5872[('B', c)]['logp'][:, 0], rtol=0, atol=1e-12)
print('ASSERT5892 slot shares sum to 1, hv slot diffs sum to hv_total gap, '
      'Shapley num+den = share gap all slots/calibers/costs; slot0 common28 '
      'logp identical both tables, logp0 gap = fork logfac gap; A/B slot0 '
      'logp identical OK', flush=True)
print('NOTE5892 two-table slot composition under EX-POST deletion accounting '
      'only: background deletions (5852 slot2 worst-third A/B, 5862 slot6 '
      'worst sz000031, 5872 slot3 worst sh603983) chosen on realised gross, '
      'unknowable ex ante, NOT a filter, NOT tradable, no rule derived; '
      'engine not rerun, slots not refilled, deleted fac=1 cash; 30 seeds '
      'are 2 tables replicated 21/9, not independent draws; per-table share '
      '= representative hv_j/hv_total; slot0 swap replaces one logfac only, '
      'other slots/fork chain held, not a counterfactual trade; slot index '
      'is engine fill priority not an economic label; mainboard equal-weight, '
      'drawdown/weekly-t/random-pctile after deletion, rolling OOS not '
      'rerun unverified; amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5892 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5892')

# ================= 5897 fork-chain per-slot swaps slots 1/3/7 =================
# Question: 5892 compared G21/G9 slot composition and did the slot0 fork
# accounting swap only. This item does the same pure accounting swap for the
# remaining fork slots 1/3/7: single-slot swaps and all combinations
# ({1},{3},{7},{1,3},{1,7},{3,7},{1,3,7}), in both directions
# (G21 base <- G9 fork logp, G9 base <- G21 fork logp), calibers A/B,
# costs 0.25%/0.5%/1%. Swap = replace lp[j] for j in subset with the other
# table's lp[j] (equivalently replace only the fork-ticket logfac on the
# common base; slot3 G9 has no fork ticket, so G21->G9 removes the extra
# sh605368 logfac and G9->G21 adds it), other slots held, slotmean/dev/
# hv=dev^2/16/share/rank/term=mean(exp(lp)) recomputed. NOT an engine
# rerun, fork chain not re-walked, NOT tradable, ex-post realised logfacs.
# Background ex-post deletions unchanged (5852 slot2, 5862 slot6 sz000031,
# 5872 slot3 sh603983). Report only, NO filter, formal_pass=0.
import itertools as _it5897
print('SECTION5897 fork slots 1/3/7 accounting swaps single+combos '
      '(5892 verbatim, EX-POST accounting, report only no filter)', flush=True)

# ---- fork ticket identity for slots 1/3/7 (assert vs 5887 FORK lines) ----
EXP5897_FORK = {
    1: (23, ('sh603299', '2026-01-13'), ('sz001282', '2026-01-16')),
    3: (14, ('sh605368', '2026-01-22'), None),
    7: (3, ('sz002480', '2026-01-09'), ('sh605198', '2026-01-09')),
}
FORK5897 = {}
for _j in (1, 3, 7):
    _s21 = set((x[1], x[2]) for x in slot_tr[_j] if x[0] in G21)
    _s9 = set((x[1], x[2]) for x in slot_tr[_j] if x[0] in G9)
    _o21 = sorted(_s21 - _s9); _o9 = sorted(_s9 - _s21)
    _exp_common, _exp21, _exp9 = EXP5897_FORK[_j]
    assert len(_s21 & _s9) == _exp_common, (_j, len(_s21 & _s9))
    assert len(_o21) == 1 and syms[_o21[0][1]] == _exp21[0] \
        and days[_o21[0][0]] == _exp21[1], (_j, _o21)
    if _exp9 is None:
        assert len(_o9) == 0, (_j, _o9)
    else:
        assert len(_o9) == 1 and syms[_o9[0][1]] == _exp9[0] \
            and days[_o9[0][0]] == _exp9[1], (_j, _o9)
    def _rec5897(key, gseeds, j=_j):
        recs = [x for x in slot_tr[j] if (x[1], x[2]) == key and x[0] in gseeds]
        assert len(recs) == len(gseeds)
        assert len(set((x[3], x[4], x[5]) for x in recs)) == 1
        return recs[0]  # (seed, entry, stock, exit, frac, gross)
    FORK5897[_j] = dict(common=len(_s21 & _s9),
                        rec21=_rec5897(_o21[0], G21),
                        rec9=_rec5897(_o9[0], G9) if _o9 else None)
print('ASSERT5897 fork identity slot1 common23 G21only sh603299@2026-01-13 '
      'vs G9only sz001282@2026-01-16; slot3 common14 G21only '
      'sh605368@2026-01-22 vs G9only none; slot7 common3 G21only '
      'sz002480@2026-01-09 vs G9only sh605198@2026-01-09 OK', flush=True)

# ---- anchors: reproduce 5892 base shares/hv_total/slot0 swap @1% A -------
_r5897 = RES5872[('A', 0.01)]
_hv21 = _r5897['hv'][REP5892['G21']]; _hv9 = _r5897['hv'][REP5892['G9']]
assert abs(float(_hv21[0] / _hv21.sum()) - 0.2843) < 5e-5
assert abs(float(_hv9[0] / _hv9.sum()) - 0.1438) < 5e-5
assert abs(float(_hv21.sum() / _hv9.sum()) - 1.5576) < 5e-5
assert abs(float(_hv21[1] / _hv21.sum()) - 0.0932) < 5e-5
assert abs(float(_hv9[7] / _hv9.sum()) - 0.1281) < 5e-5
print('ASSERT5897 reproduce 5892 A@1% G21 share0=0.2843 G9 share0=0.1438 '
      'hv_total_ratio=1.5576 G21 share1=0.0932 G9 share7=0.1281 OK', flush=True)

# logp slots 1/3/7 identical A vs B (deletions differing only in slot2)
for _c in COSTS5842:
    for _j in (1, 3, 7):
        assert np.allclose(RES5872[('A', _c)]['logp'][:, _j],
                           RES5872[('B', _c)]['logp'][:, _j],
                           rtol=0, atol=1e-12), (_c, _j)
print('ASSERT5897 logp slots1/3/7 identical caliber A vs B all tiers OK',
      flush=True)

def _state5897(lp):
    lp = np.asarray(lp, float)
    dv = lp - lp.mean(); hv = dv**2 / 16.0; tot = float(hv.sum())
    shr = hv / tot
    assert abs(float(shr.sum()) - 1.0) < 1e-12
    ranks = [int((hv > hv[j]).sum()) + 1 for j in range(8)]
    return dict(lp=lp, dev=dv, hv=hv, hv_total=tot, share=shr, rank=ranks,
                argmax=int(np.argmax(hv)),
                order='>'.join(str(int(j)) for j in np.argsort(-hv)),
                term=float(np.exp(lp).mean()), slotmean=float(lp.mean()))

# ---- fork ticket detail + common-base decomposition per slot/cost -------
for _j in (1, 3, 7):
    _f = FORK5897[_j]
    for _tag, _rec in (('G21only', _f['rec21']), ('G9only', _f['rec9'])):
        if _rec is None:
            print(f"FORK5897 slot={_j} {_tag} none common={_f['common']}",
                  flush=True)
        else:
            print(f"FORK5897 slot={_j} {_tag} {syms[_rec[2]]} "
                  f"entry={days[_rec[1]]} exit={days[_rec[3]]} "
                  f"frac={_rec[4]:.4f} gross={_rec[5]:+.4f} common={_f['common']} " +
                  ' '.join(f"logfac@{c:.5f}={logfac5847(_rec[5], _rec[4], c):+.4f}"
                           for c in COSTS5842), flush=True)
    for _c in COSTS5842:
        _lf21 = logfac5847(_f['rec21'][5], _f['rec21'][4], _c)
        _lf9 = (logfac5847(_f['rec9'][5], _f['rec9'][4], _c)
                if _f['rec9'] is not None else 0.0)
        _lp = {g: float(RES5872[('A', _c)]['logp'][REP5892[g], _j])
               for g in ('G21', 'G9')}
        _common21 = _lp['G21'] - _lf21; _common9 = _lp['G9'] - _lf9
        # common base identical (slot3 deleted sh603983 is common to both)
        assert abs(_common21 - _common9) < 1e-9, (_j, _c, _common21, _common9)
        assert abs((_lp['G9'] - _lp['G21']) - (_lf9 - _lf21)) < 1e-9, (_j, _c)
        print(f"FORKBASE5897 slot={_j} cost={_c:.5f} common_logp={_common21:+.4f} "
              f"G21_logp={_lp['G21']:+.4f} G9_logp={_lp['G9']:+.4f} "
              f"d_logp_G9minusG21={_lp['G9']-_lp['G21']:+.4f} "
              f"fork_logfac_G21={_lf21:+.4f} fork_logfac_G9={_lf9:+.4f} "
              f"fork_logfac_diff_G9minusG21={_lf9-_lf21:+.4f}", flush=True)
print('ASSERT5897 common-base logp identical both tables slots1/3/7 and '
      'd_logp = fork logfac diff (slot3 G9 fork=0) all tiers OK', flush=True)

# ---- base states + all subset swaps, both directions --------------------
SUBSETS5897 = [(1,), (3,), (7,), (1, 3), (1, 7), (3, 7), (1, 3, 7)]
SWAPRES5897 = {}  # (caliber,cost,base,subset) -> state; subset=() is base
for _cal in ('A', 'B'):
    for _c in COSTS5842:
        _r = RES5872[(_cal, _c)]
        _lp = {g: _r['logp'][REP5892[g]].copy() for g in ('G21', 'G9')}
        for _base, _other in (('G21', 'G9'), ('G9', 'G21')):
            _st0 = _state5897(_lp[_base])
            SWAPRES5897[(_cal, _c, _base, ())] = _st0
            # base state must match engine hv/term
            assert np.allclose(_st0['hv'], _r['hv'][REP5892[_base]],
                               rtol=0, atol=1e-12)
            assert abs(_st0['term'] - float(_r['term'][REP5892[_base]])) < 1e-12
            print(f"BASE5897 caliber={_cal} cost={_c:.5f} base={_base} "
                  f"share_vec=" + '/'.join(f"{v:.4f}" for v in _st0['share']) +
                  f" rank_order={_st0['order']} argmax={_st0['argmax']} "
                  f"hv_total={_st0['hv_total']:.6f} term={_st0['term']:.4f} "
                  f"slotmean={_st0['slotmean']:+.4f}", flush=True)
            for _sub in SUBSETS5897:
                _lp2 = _lp[_base].copy()
                for _j in _sub:
                    _lp2[_j] = _lp[_other][_j]
                _st = _state5897(_lp2)
                SWAPRES5897[(_cal, _c, _base, _sub)] = _st
                for _j in range(8):
                    if _j in _sub:
                        assert abs(_lp2[_j] - _lp[_other][_j]) < 1e-12
                    else:
                        assert abs(_lp2[_j] - _lp[_base][_j]) < 1e-12
                _own = ' '.join(
                    f"slot{_j}_share={_st0['share'][_j]:.4f}->{_st['share'][_j]:.4f} "
                    f"dpp={(_st['share'][_j]-_st0['share'][_j])*100:+.2f} "
                    f"rank={_st0['rank'][_j]}->{_st['rank'][_j]} "
                    f"dev={_st0['dev'][_j]:+.4f}->{_st['dev'][_j]:+.4f}"
                    for _j in _sub)
                print(f"SWAP5897 caliber={_cal} cost={_c:.5f} base={_base} "
                      f"subset={'+'.join(str(j) for j in _sub)} "
                      f"share_vec=" + '/'.join(f"{v:.4f}" for v in _st['share']) +
                      f" rank_order={_st['order']} "
                      f"argmax={_st0['argmax']}->{_st['argmax']} "
                      f"hv_total={_st0['hv_total']:.6f}->{_st['hv_total']:.6f} "
                      f"d_hv_total={_st['hv_total']-_st0['hv_total']:+.6f} "
                      f"term={_st0['term']:.4f}->{_st['term']:.4f} "
                      f"d_term={_st['term']-_st0['term']:+.4f} "
                      f"slotmean={_st0['slotmean']:+.4f}->{_st['slotmean']:+.4f} "
                      f"{_own} "
                      f"slot0_share={_st0['share'][0]:.4f}->{_st['share'][0]:.4f} "
                      f"dpp0={(_st['share'][0]-_st0['share'][0])*100:+.2f} "
                      f"rank0={_st0['rank'][0]}->{_st['rank'][0]} "
                      f"slot6_share={_st0['share'][6]:.4f}->{_st['share'][6]:.4f} "
                      f"dpp6={(_st['share'][6]-_st0['share'][6])*100:+.2f} "
                      f"rank6={_st0['rank'][6]}->{_st['rank'][6]}", flush=True)

# ---- interaction: combo effect vs sum of single effects ------------------
for _cal in ('A', 'B'):
    for _c in COSTS5842:
        for _base in ('G21', 'G9'):
            _st0 = SWAPRES5897[(_cal, _c, _base, ())]
            def _eff5897(sub, key, idx=None):
                st = SWAPRES5897[(_cal, _c, _base, sub)]
                if idx is None:
                    return st[key] - _st0[key]
                return float(st[key][idx] - _st0[key][idx])
            for _sub in ((1, 3), (1, 7), (3, 7), (1, 3, 7)):
                _parts = []
                for _key, _idx, _lab, _scale in (
                        ('hv_total', None, 'hv_total', 1.0),
                        ('term', None, 'term', 1.0),
                        ('share', 0, 'share0_pp', 100.0),
                        ('share', 6, 'share6_pp', 100.0)):
                    _combo = _eff5897(_sub, _key, _idx) * _scale
                    _singles = sum(_eff5897((_j,), _key, _idx)
                                   for _j in _sub) * _scale
                    _inter = _combo - _singles
                    if _key == 'term':
                        assert abs(_inter) < 1e-12  # mean(exp(lp)) additive
                    _parts.append(f"{_lab}_combo={_combo:+.4f} "
                                  f"sum_singles={_singles:+.4f} "
                                  f"interaction={_inter:+.4f}")
                print(f"INTER5897 caliber={_cal} cost={_c:.5f} base={_base} "
                      f"subset={'+'.join(str(j) for j in _sub)} " +
                      ' '.join(_parts), flush=True)
print('ASSERT5897 term interaction = 0 exactly (additive in exp(lp)); '
      'hv_total/share interactions are slotmean/denominator nonlinearity OK',
      flush=True)

# ---- residual after full {1,3,7} swap + closure with slot0 ---------------
for _cal in ('A', 'B'):
    for _c in COSTS5842:
        _r = RES5872[(_cal, _c)]
        _lp = {g: _r['logp'][REP5892[g]].copy() for g in ('G21', 'G9')}
        for _base, _other in (('G21', 'G9'), ('G9', 'G21')):
            _full = SWAPRES5897[(_cal, _c, _base, (1, 3, 7))]
            _oth = SWAPRES5897[(_cal, _c, _other, ())]
            # only slot0 logp still differs from other table
            assert np.allclose(np.delete(_full['lp'], 0),
                               np.delete(_oth['lp'], 0), rtol=0, atol=1e-12)
            _lp_all = _lp[_base].copy()
            for _j in (0, 1, 3, 7):
                _lp_all[_j] = _lp[_other][_j]
            _stall = _state5897(_lp_all)
            assert np.allclose(_stall['share'], _oth['share'],
                               rtol=0, atol=1e-12)
            assert abs(_stall['hv_total'] - _oth['hv_total']) < 1e-12
            assert abs(_stall['term'] - _oth['term']) < 1e-12
            print(f"RESID5897 caliber={_cal} cost={_c:.5f} base={_base} "
                  f"full137_share_vec=" +
                  '/'.join(f"{v:.4f}" for v in _full['share']) +
                  f" other_{_other}_share_vec=" +
                  '/'.join(f"{v:.4f}" for v in _oth['share']) +
                  f" full137_argmax={_full['argmax']} other_argmax={_oth['argmax']} "
                  f"full137_hv_total={_full['hv_total']:.6f} "
                  f"other_hv_total={_oth['hv_total']:.6f} "
                  f"full137_term={_full['term']:.4f} other_term={_oth['term']:.4f} "
                  f"residual_only_slot0_logp=1 closure_swap0137_reproduces_other=1",
                  flush=True)
print('ASSERT5897 full {1,3,7} swap leaves only slot0 logp differing from '
      'other table; {0,1,3,7} closure reproduces other table share/'
      'hv_total/term exactly all calibers/costs OK', flush=True)

# ---- argmax flip summary counts -------------------------------------------
for _sub in SUBSETS5897:
    _flips = []
    for _cal in ('A', 'B'):
        for _c in COSTS5842:
            for _base in ('G21', 'G9'):
                _a0 = SWAPRES5897[(_cal, _c, _base, ())]['argmax']
                _a1 = SWAPRES5897[(_cal, _c, _base, _sub)]['argmax']
                if _a1 != _a0:
                    _flips.append(f"{_cal}@{_c:.4f}:{_base}:{_a0}->{_a1}")
    print(f"ARGMAX5897 subset={'+'.join(str(j) for j in _sub)} "
          f"flips={len(_flips)}/12 " +
          (','.join(_flips) if _flips else 'none'), flush=True)

print('NOTE5897 fork-chain per-slot accounting swaps only: background '
      'deletions (5852 slot2 worst-third A/B, 5862 slot6 worst sz000031, '
      '5872 slot3 worst sh603983) and fork logfacs chosen/realised ex post, '
      'unknowable ex ante, NOT a filter, NOT tradable, no rule derived; '
      'engine not rerun, slots not refilled, fork chain not re-walked '
      '(swapping slot1 ticket does not move slot2/3 tickets as a real '
      'rerun would); slot3 swap adds/removes one ticket logfac on common '
      'base; 30 seeds are 2 tables replicated 21/9, not independent draws; '
      'slot index is engine fill priority not an economic label; mainboard '
      'equal-weight, drawdown/weekly-t/random-pctile after deletion, '
      'rolling OOS not rerun unverified; amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5897 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5897')

# ================= D5902 {1,7} offset of {7} argmax flips, per-cell ======
# Ex-post accounting only, reuses SWAPRES5897 states verbatim, no new sampling.
# 12 cells = caliber A/B x 3 costs x base G21/G9. For each cell compare
# base -> {7} -> {1,7} (slot1 swap added on top of {7}); offset amounts are
# the {1,7} minus {7} step for share0/share6/hv_total/gap(share0-share6),
# plus exact numerator(hv_j)/denominator(hv_total) decomposition of the
# share0/share6 offset step and slotmean (dev-shift) cancellation.
print('SECTION5902 {1,7} offset composition: slot1 swap cancelling all '
      '{7} argmax flips, per-cell share accounting (EX-POST, report only '
      'no filter)', flush=True)

def _flips5902(sub):
    out = []
    for _cal in ('A', 'B'):
        for _c in COSTS5842:
            for _base in ('G21', 'G9'):
                _a0 = SWAPRES5897[(_cal, _c, _base, ())]['argmax']
                _a1 = SWAPRES5897[(_cal, _c, _base, sub)]['argmax']
                if _a1 != _a0:
                    out.append(f"{_cal}@{_c:.4f}:{_base}:{_a0}->{_a1}")
    return out

_f7 = _flips5902((7,)); _f17 = _flips5902((1, 7)); _f1 = _flips5902((1,))
assert len(_f7) == 6, _f7
assert len(_f17) == 0, _f17
assert len(_f1) == 0, _f1
print('ASSERT5902 reproduce 5897 argmax flips {7}=6/12 {1,7}=0/12 '
      '{1}=0/12 OK flips7=' + ','.join(_f7), flush=True)

_rows5902 = []
for _cal in ('A', 'B'):
    for _c in COSTS5842:
        for _base in ('G21', 'G9'):
            _st0 = SWAPRES5897[(_cal, _c, _base, ())]
            _st1 = SWAPRES5897[(_cal, _c, _base, (1,))]
            _st7 = SWAPRES5897[(_cal, _c, _base, (7,))]
            _st17 = SWAPRES5897[(_cal, _c, _base, (1, 7))]
            # leaders in base/{7}/{1,7} are always slot0 or slot6, so the
            # sign of gap=share0-share6 decides the argmax in every cell
            for _st in (_st0, _st7, _st17):
                assert _st['argmax'] in (0, 6), (_cal, _c, _base)
                assert (_st['share'][0] > _st['share'][6]) == \
                    (_st['argmax'] == 0), (_cal, _c, _base)
            _gap = lambda st: float(st['share'][0] - st['share'][6])
            _g0, _g7, _g17 = _gap(_st0), _gap(_st7), _gap(_st17)
            _flip7 = _st7['argmax'] != _st0['argmax']
            assert _st17['argmax'] == _st0['argmax']
            # swap logp increments: slot1 and slot7 opposite signs, near-equal
            _dlp1 = float(_st1['lp'][1] - _st0['lp'][1])
            _dlp7 = float(_st7['lp'][7] - _st0['lp'][7])
            assert _dlp1 * _dlp7 < 0 and abs(_dlp1 + _dlp7) < 0.02, \
                (_cal, _c, _base, _dlp1, _dlp7)
            # slotmean steps: {7} alone vs slot1 added on top vs net {1,7}
            _dm7 = _st7['slotmean'] - _st0['slotmean']
            _dm_add1 = _st17['slotmean'] - _st7['slotmean']
            _dm17 = _st17['slotmean'] - _st0['slotmean']
            assert abs(_dm7 - _dlp7 / 8) < 1e-12
            assert abs(_dm_add1 - _dlp1 / 8) < 1e-12
            # offset step {7}->{1,7}: shares, hv_total, gap (pp / abs)
            _off = {}
            for _j in (0, 6):
                _off[_j] = float(_st17['share'][_j] - _st7['share'][_j]) * 100
            _off_hv = _st17['hv_total'] - _st7['hv_total']
            _dgap7 = (_g7 - _g0) * 100
            _dgap_add1 = (_g17 - _g7) * 100
            assert abs(_dgap_add1 - (_off[0] - _off[6])) < 1e-9
            # exact share decomposition of offset step, per slot j:
            # dshare = (hv_j'-hv_j)/tot' - share_j*(tot'-tot)/tot'
            _dec = {}
            for _j in (0, 6):
                _num = float(_st17['hv'][_j] - _st7['hv'][_j]) \
                    / _st17['hv_total'] * 100
                _den = -float(_st7['share'][_j]) * _off_hv \
                    / _st17['hv_total'] * 100
                assert abs(_num + _den - _off[_j]) < 1e-9, (_j, _num, _den)
                _dec[_j] = (_num, _den)
            # gap-offset channel split: dgap_add1 = off0 - off6
            _ch0, _ch6 = _off[0], -_off[6]
            _dom = 'share0' if abs(_ch0) >= abs(_ch6) else 'share6'
            # restoration / offset ratios (flip cells: how much of the {7}
            # gap move the slot1 step undoes; >1 = overshoot past base gap)
            _rest = (-_dgap_add1 / _dgap7) if _dgap7 != 0 else float('nan')
            _row = dict(cal=_cal, cost=_c, base=_base, flip7=_flip7,
                        a0=_st0['argmax'], a7=_st7['argmax'],
                        a17=_st17['argmax'], g0=_g0 * 100, g7=_g7 * 100,
                        g17=_g17 * 100, dgap7=_dgap7, dgap_add1=_dgap_add1,
                        off0=_off[0], off6=_off[6], off_hv=_off_hv,
                        hv0=_st0['hv_total'], hv7=_st7['hv_total'],
                        hv17=_st17['hv_total'],
                        s0_0=float(_st0['share'][0]), s6_0=float(_st0['share'][6]),
                        s0_7=float(_st7['share'][0]), s6_7=float(_st7['share'][6]),
                        s0_17=float(_st17['share'][0]),
                        s6_17=float(_st17['share'][6]),
                        lead0=float(_st0['share'][_st0['argmax']]),
                        lead7=float(_st7['share'][_st7['argmax']]),
                        lead17=float(_st17['share'][_st17['argmax']]),
                        dlp1=_dlp1, dlp7=_dlp7, dm7=_dm7, dm_add1=_dm_add1,
                        dm17=_dm17, dec=_dec, dom=_dom, rest=_rest,
                        dev0_7=float(_st7['dev'][0]), dev6_7=float(_st7['dev'][6]),
                        dev0_17=float(_st17['dev'][0]),
                        dev6_17=float(_st17['dev'][6]))
            _rows5902.append(_row)
            print(f"CELL5902 caliber={_cal} cost={_c:.5f} base={_base} "
                  f"argmax_base={_row['a0']} share0={_row['s0_0']:.4f} "
                  f"share6={_row['s6_0']:.4f} gap0_pp={_row['g0']:+.2f} "
                  f"hv_total={_row['hv0']:.6f} | "
                  f"argmax_7={_row['a7']} flip7={int(_flip7)} "
                  f"share0_7={_row['s0_7']:.4f} share6_7={_row['s6_7']:.4f} "
                  f"gap7_pp={_row['g7']:+.2f} dgap7_pp={_dgap7:+.2f} "
                  f"hv_total_7={_row['hv7']:.6f} | "
                  f"argmax_17={_row['a17']} "
                  f"share0_17={_row['s0_17']:.4f} share6_17={_row['s6_17']:.4f} "
                  f"gap17_pp={_row['g17']:+.2f} hv_total_17={_row['hv17']:.6f} | "
                  f"offset_add1_share0_pp={_off[0]:+.2f} "
                  f"offset_add1_share6_pp={_off[6]:+.2f} "
                  f"offset_add1_gap_pp={_dgap_add1:+.2f} "
                  f"offset_add1_hv_total={_off_hv:+.6f} "
                  f"gap_restore_ratio={_rest:.4f} dom_channel={_dom} "
                  f"ch_share0_pp={_ch0:+.2f} ch_minus_share6_pp={_ch6:+.2f}",
                  flush=True)
            print(f"MECH5902 caliber={_cal} cost={_c:.5f} base={_base} "
                  f"dlp1={_dlp1:+.4f} dlp7={_dlp7:+.4f} dlp_sum={_dlp1+_dlp7:+.4f} "
                  f"dmean_7={_dm7:+.4f} dmean_add1={_dm_add1:+.4f} "
                  f"dmean_17_net={_dm17:+.4f} "
                  f"mean_cancel_ratio={-_dm_add1/_dm7:.4f} "
                  f"dev0_7={_row['dev0_7']:+.4f}->{_row['dev0_17']:+.4f} "
                  f"dev6_7={_row['dev6_7']:+.4f}->{_row['dev6_17']:+.4f} "
                  f"share0_num_pp={_dec[0][0]:+.2f} share0_den_pp={_dec[0][1]:+.2f} "
                  f"share6_num_pp={_dec[6][0]:+.2f} share6_den_pp={_dec[6][1]:+.2f}",
                  flush=True)

_flip_rows = [r for r in _rows5902 if r['flip7']]
_non_rows = [r for r in _rows5902 if not r['flip7']]
assert len(_flip_rows) == 6 and len(_non_rows) == 6
# every {7} flip is undone by adding slot1, with gap sign back to base
for _r in _flip_rows:
    assert (_r['g17'] > 0) == (_r['g0'] > 0)
    assert (_r['g7'] > 0) != (_r['g0'] > 0)
    assert _r['dgap_add1'] * _r['dgap7'] < 0  # offset opposes {7} gap move
for _lab, _rows in (('flip7_cells', _flip_rows), ('nonflip_cells', _non_rows),
                    ('all12', _rows5902)):
    def _rng(key, rows=_rows):
        _v = [r[key] for r in rows]
        return f"{min(_v):+.4f}..{max(_v):+.4f}"
    print(f"SUM5902 {_lab} n={len(_rows)} "
          f"offset_share0_pp_range={_rng('off0')} "
          f"offset_share6_pp_range={_rng('off6')} "
          f"offset_gap_pp_range={_rng('dgap_add1')} "
          f"offset_hv_total_range={_rng('off_hv')} "
          f"gap_restore_ratio_range={_rng('rest')} "
          f"dmean17_net_range={_rng('dm17')} "
          f"dom_share0={sum(1 for r in _rows if r['dom']=='share0')}/{len(_rows)} "
          f"dom_share6={sum(1 for r in _rows if r['dom']=='share6')}/{len(_rows)}",
          flush=True)
# numerator vs denominator dominance in the offset step (flip cells)
for _j in (0, 6):
    _num_dom = sum(1 for r in _flip_rows
                   if abs(r['dec'][_j][0]) >= abs(r['dec'][_j][1]))
    print(f"DEC5902 flip_cells slot{_j} numerator_abs_ge_denominator="
          f"{_num_dom}/6 num_pp_range="
          f"{min(r['dec'][_j][0] for r in _flip_rows):+.2f}.."
          f"{max(r['dec'][_j][0] for r in _flip_rows):+.2f} den_pp_range="
          f"{min(r['dec'][_j][1] for r in _flip_rows):+.2f}.."
          f"{max(r['dec'][_j][1] for r in _flip_rows):+.2f}", flush=True)
print('NOTE5902 ex-post accounting only: {1,7} offset is the arithmetic '
      'consequence of dlp1 and dlp7 having opposite signs and near-equal '
      'magnitude (slotmean/dev shift of {7} alone is cancelled by adding '
      'slot1), on top of background ex-post deletions; NOT a filter, NOT '
      'tradable, no rule derived; engine not rerun, fork chain not '
      're-walked; 30 seeds are 2 tables replicated 21/9, not independent '
      'draws; mainboard equal-weight, drawdown/weekly-t/random-pctile, '
      'rolling OOS not rerun unverified; amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5902 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5902')

# ================= D5907 gap restore-ratio per-cell composition ============
# Ex-post accounting only, reuses _rows5902 verbatim, no new sampling/params.
# restore ratio rest = -dgap_add1/dgap7, where dgap7=g7-g0 ({7} step) and
# dgap_add1=g17-g7 (adding slot1 on top of {7}); gap=share0-share6 (pp).
# Per cell decompose rest into share0/share6 channels and hv-numerator /
# hv_total-denominator sub-channels, and contrast with the quantity that
# actually decides flip7: cross_ratio=-dgap7/g0 (>1 iff {7} crosses zero).
print('SECTION5907 gap restore-ratio per-cell composition: flip cells '
      '0.8972~1.1045 vs nonflip 1.0488~1.6558, overlap explained '
      '(EX-POST, report only no filter)', flush=True)

# assert reproduce 5902 key numbers
assert len(_flip_rows) == 6 and len(_non_rows) == 6
assert len(_f7) == 6 and len(_f17) == 0 and len(_f1) == 0
_fr = sorted(r['rest'] for r in _flip_rows)
_nr = sorted(r['rest'] for r in _non_rows)
assert abs(_fr[0] - 0.8972) < 5e-5 and abs(_fr[-1] - 1.1045) < 5e-5, _fr
assert abs(_nr[0] - 1.0488) < 5e-5 and abs(_nr[-1] - 1.6558) < 5e-5, _nr
_ov_lo, _ov_hi = _nr[0], _fr[-1]
assert _ov_lo < _ov_hi  # the two ranges overlap
print(f"ASSERT5907 reproduce 5902 flips {{7}}=6/12 {{1,7}}=0/12 OK "
      f"rest_flip={_fr[0]:.4f}..{_fr[-1]:.4f} "
      f"rest_nonflip={_nr[0]:.4f}..{_nr[-1]:.4f} "
      f"overlap={_ov_lo:.4f}..{_ov_hi:.4f}", flush=True)

_rows5907 = []
for _r in _rows5902:
    _g0, _g7, _g17 = _r['g0'], _r['g7'], _r['g17']
    _d7, _da = _r['dgap7'], _r['dgap_add1']
    _rest = _r['rest']
    assert abs(_rest - (-_da / _d7)) < 1e-12
    assert _d7 * _g0 < 0 and _da * _d7 < 0 and _rest > 0
    # residual of {1,7} gap vs base gap: g17-g0 = dgap7*(1-rest)
    _resid = _g17 - _g0
    assert abs(_resid - _d7 * (1 - _rest)) < 1e-9
    # flip7 is decided by crossing zero, i.e. cross_ratio>1, not by rest
    _cross = -_d7 / _g0
    assert (_cross > 1) == _r['flip7'], (_r, _cross)
    assert ((_g7 > 0) != (_g0 > 0)) == _r['flip7']
    # rest decomposition: -dgap_add1 = -off0 + off6 (share channels),
    # off_j = dec[j] numerator(hv_j) + denominator(hv_total) terms
    _rest_s0 = -_r['off0'] / _d7
    _rest_s6 = _r['off6'] / _d7
    _rest_num = (-_r['dec'][0][0] + _r['dec'][6][0]) / _d7
    _rest_den = (-_r['dec'][0][1] + _r['dec'][6][1]) / _d7
    assert abs(_rest_s0 + _rest_s6 - _rest) < 1e-9
    assert abs(_rest_num + _rest_den - _rest) < 1e-9
    # rest that would put g17 exactly at zero: g17=g7-rest*dgap7
    _rest_zero = _g7 / _d7
    assert abs((_g7 - _rest_zero * _d7)) < 1e-9
    # flip cells: rest_zero in (0,1) and actual rest exceeds it (un-flips);
    # nonflip cells: rest_zero<0, no positive rest can flip g17 the other way
    if _r['flip7']:
        assert 0 < _rest_zero < 1 and _rest > _rest_zero
    else:
        assert _rest_zero < 0
    _band = ('below_overlap' if _rest < _ov_lo else
             'in_overlap' if _rest <= _ov_hi else 'above_overlap')
    _row7 = dict(_r, cross=_cross, resid=_resid, rest_s0=_rest_s0,
                 rest_s6=_rest_s6, rest_num=_rest_num, rest_den=_rest_den,
                 rest_zero=_rest_zero, band=_band)
    _rows5907.append(_row7)
    print(f"CELL5907 caliber={_r['cal']} cost={_r['cost']:.5f} "
          f"base={_r['base']} flip7={int(_r['flip7'])} band={_band} "
          f"rest={_rest:.4f} rest_share0={_rest_s0:+.4f} "
          f"rest_share6={_rest_s6:+.4f} rest_hvnum={_rest_num:+.4f} "
          f"rest_hvden={_rest_den:+.4f} | "
          f"gap0_pp={_g0:+.2f} gap7_pp={_g7:+.2f} gap17_pp={_g17:+.2f} "
          f"dgap7_pp={_d7:+.2f} dgap_add1_pp={_da:+.2f} "
          f"resid17_0_pp={_resid:+.2f} cross_ratio={_cross:.4f} "
          f"rest_zero={_rest_zero:+.4f} | "
          f"share0={_r['s0_0']:.4f}->{_r['s0_7']:.4f}->{_r['s0_17']:.4f} "
          f"share6={_r['s6_0']:.4f}->{_r['s6_7']:.4f}->{_r['s6_17']:.4f} "
          f"off0_pp={_r['off0']:+.2f} off6_pp={_r['off6']:+.2f} "
          f"off_hv={_r['off_hv']:+.6f} "
          f"s0_num_pp={_r['dec'][0][0]:+.2f} s0_den_pp={_r['dec'][0][1]:+.2f} "
          f"s6_num_pp={_r['dec'][6][0]:+.2f} s6_den_pp={_r['dec'][6][1]:+.2f}",
          flush=True)

for _lab, _rows in (('flip7_cells', [r for r in _rows5907 if r['flip7']]),
                    ('nonflip_cells', [r for r in _rows5907
                                       if not r['flip7']]),
                    ('all12', _rows5907)):
    def _rng7(key, rows=_rows, fmt='+.4f'):
        _v = [r[key] for r in rows]
        return f"{min(_v):{fmt}}..{max(_v):{fmt}}"
    def _arng7(key, rows=_rows):
        _v = [abs(r[key]) for r in rows]
        return f"{min(_v):.2f}..{max(_v):.2f}"
    print(f"SUM5907 {_lab} n={len(_rows)} rest_range={_rng7('rest')} "
          f"rest_lt1={sum(1 for r in _rows if r['rest'] < 1)}/{len(_rows)} "
          f"rest_gt1={sum(1 for r in _rows if r['rest'] > 1)}/{len(_rows)} "
          f"in_overlap={sum(1 for r in _rows if r['band']=='in_overlap')}"
          f"/{len(_rows)} "
          f"abs_gap0_pp={_arng7('g0')} abs_dgap7_pp={_arng7('dgap7')} "
          f"abs_dgap_add1_pp={_arng7('dgap_add1')} "
          f"cross_ratio={_rng7('cross')} resid_pp={_rng7('resid', fmt='+.2f')} "
          f"abs_resid_pp={_arng7('resid')} "
          f"rest_share0={_rng7('rest_s0')} rest_share6={_rng7('rest_s6')} "
          f"rest_hvnum={_rng7('rest_num')} rest_hvden={_rng7('rest_den')} "
          f"rest_zero={_rng7('rest_zero')}", flush=True)

_ov = [r for r in _rows5907 if r['band'] == 'in_overlap']
print(f"OVERLAP5907 interval={_ov_lo:.4f}..{_ov_hi:.4f} "
      f"width={_ov_hi - _ov_lo:.4f} n={len(_ov)} "
      f"flip_in={sum(1 for r in _ov if r['flip7'])} "
      f"nonflip_in={sum(1 for r in _ov if not r['flip7'])} cells=" +
      ','.join(f"{r['cal']}@{r['cost']:.4f}:{r['base']}:"
               f"{'flip' if r['flip7'] else 'nonflip'}:rest={r['rest']:.4f}:"
               f"cross={r['cross']:.4f}:abs_gap0={abs(r['g0']):.2f}pp:"
               f"abs_dgap7={abs(r['dgap7']):.2f}pp:"
               f"abs_dgap_add1={abs(r['dgap_add1']):.2f}pp" for r in _ov),
      flush=True)
_below = [r for r in _rows5907 if r['band'] == 'below_overlap']
_above = [r for r in _rows5907 if r['band'] == 'above_overlap']
print(f"BAND5907 below_overlap n={len(_below)} "
      f"flip={sum(1 for r in _below if r['flip7'])} "
      f"nonflip={sum(1 for r in _below if not r['flip7'])} "
      f"above_overlap n={len(_above)} "
      f"flip={sum(1 for r in _above if r['flip7'])} "
      f"nonflip={sum(1 for r in _above if not r['flip7'])}", flush=True)
print('NOTE5907 ex-post accounting only: restore ratio compares the '
      'slot1-add step with the {7} step, NOT with the base gap margin; '
      'flip7 is decided by cross_ratio=-dgap7/gap0>1 (zero crossing), so '
      'flip/nonflip restore ranges overlap and rest must not be read as a '
      'flip threshold or filter; NOT tradable, no rule derived; engine not '
      'rerun, fork chain not re-walked; 30 seeds are 2 tables replicated '
      '21/9, not independent draws; mainboard equal-weight, '
      'drawdown/weekly-t/random-pctile, rolling OOS not rerun unverified; '
      'amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5907 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5907')

# ================= D5912 cross-ratio per-cell composition ==================
# Ex-post accounting only, reuses _rows5907 / SWAPRES5897 verbatim, no new
# sampling/params/thresholds. cross = -dgap7/gap0 (dgap7=gap{7}-gap_base,
# gap=share0-share6 in pp); flip7 iff cross>1 (zero crossing). Per cell
# decompose cross into numerator(-dgap7)/denominator(gap0), share0/share6
# channels of the {7} step and hv-numerator/hv_total-denominator
# sub-channels; sort 12 cells by cross, flip/nonflip distribution and
# separation interval, extreme-cell composition. Report only, no filter.
print('SECTION5912 cross-ratio per-cell composition: flip cells '
      '1.0883~20.2472 vs nonflip 0.3475~0.5743, no overlap '
      '(EX-POST, report only no filter)', flush=True)

# assert reproduce 5907 key numbers
_fr12 = sorted(r['rest'] for r in _rows5907 if r['flip7'])
_nr12 = sorted(r['rest'] for r in _rows5907 if not r['flip7'])
assert len(_fr12) == 6 and len(_nr12) == 6
assert abs(_fr12[0] - 0.8972) < 5e-5 and abs(_fr12[-1] - 1.1045) < 5e-5, _fr12
assert abs(_nr12[0] - 1.0488) < 5e-5 and abs(_nr12[-1] - 1.6558) < 5e-5, _nr12
assert sum(1 for r in _rows5907 if r['band'] == 'in_overlap') == 5
_cf12 = sorted(r['cross'] for r in _rows5907 if r['flip7'])
_cn12 = sorted(r['cross'] for r in _rows5907 if not r['flip7'])
assert abs(_cf12[0] - 1.0883) < 5e-5 and abs(_cf12[-1] - 20.2472) < 5e-5, _cf12
assert abs(_cn12[0] - 0.3475) < 5e-5 and abs(_cn12[-1] - 0.5743) < 5e-5, _cn12
assert _cn12[-1] < 1 < _cf12[0]  # no overlap, 1 inside separation interval
print(f"ASSERT5912 reproduce 5907 rest_flip={_fr12[0]:.4f}..{_fr12[-1]:.4f} "
      f"rest_nonflip={_nr12[0]:.4f}..{_nr12[-1]:.4f} overlap_n=5 OK "
      f"cross_flip={_cf12[0]:.4f}..{_cf12[-1]:.4f} "
      f"cross_nonflip={_cn12[0]:.4f}..{_cn12[-1]:.4f} no_overlap OK",
      flush=True)

_rows5912 = []
for _r in _rows5907:
    _st0 = SWAPRES5897[(_r['cal'], _r['cost'], _r['base'], ())]
    _st7 = SWAPRES5897[(_r['cal'], _r['cost'], _r['base'], (7,))]
    _g0, _g7, _d7 = _r['g0'], _r['g7'], _r['dgap7']
    _cross = _r['cross']
    assert abs(_cross - (-_d7 / _g0)) < 1e-12
    assert (_cross > 1) == _r['flip7']
    assert _d7 * _g0 < 0 and _cross > 0
    # {7} step share moves (pp): dgap7 = dshare0 - dshare6
    _ds0 = float(_st7['share'][0] - _st0['share'][0]) * 100
    _ds6 = float(_st7['share'][6] - _st0['share'][6]) * 100
    assert abs((_ds0 - _ds6) - _d7) < 1e-9
    # exact share decomposition of {7} step, per slot j:
    # dshare = (hv_j'-hv_j)/tot' - share_j*(tot'-tot)/tot'
    _dhv = _st7['hv_total'] - _st0['hv_total']
    _dec7 = {}
    for _j, _ds in ((0, _ds0), (6, _ds6)):
        _num = float(_st7['hv'][_j] - _st0['hv'][_j]) \
            / _st7['hv_total'] * 100
        _den = -float(_st0['share'][_j]) * _dhv \
            / _st7['hv_total'] * 100
        assert abs(_num + _den - _ds) < 1e-9, (_j, _num, _den, _ds)
        _dec7[_j] = (_num, _den)
    # cross channels: cross = -dshare0/g0 + dshare6/g0
    _cross_s0 = -_ds0 / _g0
    _cross_s6 = _ds6 / _g0
    _cross_num = (-_dec7[0][0] + _dec7[6][0]) / _g0
    _cross_den = (-_dec7[0][1] + _dec7[6][1]) / _g0
    assert abs(_cross_s0 + _cross_s6 - _cross) < 1e-9
    assert abs(_cross_num + _cross_den - _cross) < 1e-9
    # numerator/denominator magnitudes, excess over base margin, and
    # |cross-1| = |gap7|/|gap0| (overshoot if flip, remaining if not)
    _excess = abs(_d7) - abs(_g0)
    assert (_excess > 0) == _r['flip7']
    assert abs(abs(_cross - 1) - abs(_g7) / abs(_g0)) < 1e-9
    _row12 = dict(_r, ds0=_ds0, ds6=_ds6, dec7=_dec7, dhv7=_dhv,
                  cross_s0=_cross_s0, cross_s6=_cross_s6,
                  cross_num=_cross_num, cross_den=_cross_den,
                  excess=_excess, inv_cross=1.0 / _cross)
    _rows5912.append(_row12)

_sorted12 = sorted(_rows5912, key=lambda r: r['cross'])
for _i, _r in enumerate(_sorted12, 1):
    _r['rank_cross'] = _i
for _r in _rows5912:
    print(f"CELL5912 caliber={_r['cal']} cost={_r['cost']:.5f} "
          f"base={_r['base']} flip7={int(_r['flip7'])} "
          f"rank_cross={_r['rank_cross']}/12 cross={_r['cross']:.4f} "
          f"inv_cross={_r['inv_cross']:.4f} "
          f"cross_share0={_r['cross_s0']:+.4f} "
          f"cross_share6={_r['cross_s6']:+.4f} "
          f"cross_hvnum={_r['cross_num']:+.4f} "
          f"cross_hvden={_r['cross_den']:+.4f} | "
          f"num_neg_dgap7_pp={-_r['dgap7']:+.2f} den_gap0_pp={_r['g0']:+.2f} "
          f"abs_num_pp={abs(_r['dgap7']):.2f} abs_den_pp={abs(_r['g0']):.2f} "
          f"excess_pp={_r['excess']:+.2f} gap7_pp={_r['g7']:+.2f} "
          f"abs_gap7_pp={abs(_r['g7']):.2f} | "
          f"dshare0_7_pp={_r['ds0']:+.2f} dshare6_7_pp={_r['ds6']:+.2f} "
          f"s0_num_pp={_r['dec7'][0][0]:+.2f} s0_den_pp={_r['dec7'][0][1]:+.2f} "
          f"s6_num_pp={_r['dec7'][6][0]:+.2f} s6_den_pp={_r['dec7'][6][1]:+.2f} "
          f"dhv_total_7={_r['dhv7']:+.6f} "
          f"share0={_r['s0_0']:.4f}->{_r['s0_7']:.4f} "
          f"share6={_r['s6_0']:.4f}->{_r['s6_7']:.4f} rest={_r['rest']:.4f}",
          flush=True)

print('SORT5912 cross_asc=' + ','.join(
    f"{r['rank_cross']}:{r['cal']}@{r['cost']:.4f}:{r['base']}:"
    f"{'flip' if r['flip7'] else 'nonflip'}:{r['cross']:.4f}"
    for r in _sorted12), flush=True)
_gaps12 = [(_sorted12[i + 1]['cross'] - _sorted12[i]['cross'],
            _sorted12[i + 1]['cross'] / _sorted12[i]['cross'],
            _sorted12[i], _sorted12[i + 1]) for i in range(11)]
print('SORTGAP5912 successive=' + ','.join(
    f"{a['rank_cross']}->{b['rank_cross']}:diff={d:.4f}:ratio={q:.4f}"
    for d, q, a, b in _gaps12), flush=True)

for _lab, _rows in (('flip7_cells', [r for r in _rows5912 if r['flip7']]),
                    ('nonflip_cells', [r for r in _rows5912
                                       if not r['flip7']]),
                    ('all12', _rows5912)):
    def _rng12(key, rows=_rows, fmt='+.4f'):
        _v = [r[key] for r in rows]
        return f"{min(_v):{fmt}}..{max(_v):{fmt}}"
    def _arng12(key, rows=_rows):
        _v = [abs(r[key]) for r in rows]
        return f"{min(_v):.2f}..{max(_v):.2f}"
    _cv = sorted(r['cross'] for r in _rows)
    _med = (_cv[len(_cv) // 2 - 1] + _cv[len(_cv) // 2]) / 2 \
        if len(_cv) % 2 == 0 else _cv[len(_cv) // 2]
    print(f"SUM5912 {_lab} n={len(_rows)} cross_range={_rng12('cross')} "
          f"cross_median={_med:.4f} cross_mean={sum(_cv)/len(_cv):.4f} "
          f"cross_width={_cv[-1]-_cv[0]:.4f} "
          f"inv_cross={_rng12('inv_cross')} "
          f"abs_num_dgap7_pp={_arng12('dgap7')} "
          f"abs_den_gap0_pp={_arng12('g0')} "
          f"excess_pp={_rng12('excess', fmt='+.2f')} "
          f"abs_gap7_pp={_arng12('g7')} "
          f"cross_share0={_rng12('cross_s0')} "
          f"cross_share6={_rng12('cross_s6')} "
          f"cross_hvnum={_rng12('cross_num')} "
          f"cross_hvden={_rng12('cross_den')} "
          f"dshare0_7_pp={_rng12('ds0', fmt='+.2f')} "
          f"dshare6_7_pp={_rng12('ds6', fmt='+.2f')}", flush=True)

_sep_lo, _sep_hi = _cn12[-1], _cf12[0]
print(f"SEP5912 interval={_sep_lo:.4f}..{_sep_hi:.4f} "
      f"width={_sep_hi - _sep_lo:.4f} ratio={_sep_hi / _sep_lo:.4f} "
      f"dist_below_1={1 - _sep_lo:.4f} dist_above_1={_sep_hi - 1:.4f} "
      f"max_nonflip_cell="
      f"{max((r for r in _rows5912 if not r['flip7']), key=lambda r: r['cross'])['cal']}@"
      f"{max((r for r in _rows5912 if not r['flip7']), key=lambda r: r['cross'])['cost']:.4f}:"
      f"{max((r for r in _rows5912 if not r['flip7']), key=lambda r: r['cross'])['base']} "
      f"min_flip_cell="
      f"{min((r for r in _rows5912 if r['flip7']), key=lambda r: r['cross'])['cal']}@"
      f"{min((r for r in _rows5912 if r['flip7']), key=lambda r: r['cross'])['cost']:.4f}:"
      f"{min((r for r in _rows5912 if r['flip7']), key=lambda r: r['cross'])['base']}",
      flush=True)

for _lab, _r in (
        ('max_flip', max((r for r in _rows5912 if r['flip7']),
                         key=lambda r: r['cross'])),
        ('min_flip', min((r for r in _rows5912 if r['flip7']),
                         key=lambda r: r['cross'])),
        ('max_nonflip', max((r for r in _rows5912 if not r['flip7']),
                            key=lambda r: r['cross'])),
        ('min_nonflip', min((r for r in _rows5912 if not r['flip7']),
                            key=lambda r: r['cross']))):
    print(f"EXTREME5912 {_lab} caliber={_r['cal']} cost={_r['cost']:.5f} "
          f"base={_r['base']} flip7={int(_r['flip7'])} "
          f"cross={_r['cross']:.4f} cross_share0={_r['cross_s0']:+.4f} "
          f"cross_share6={_r['cross_s6']:+.4f} "
          f"cross_hvnum={_r['cross_num']:+.4f} "
          f"cross_hvden={_r['cross_den']:+.4f} "
          f"num_neg_dgap7_pp={-_r['dgap7']:+.2f} den_gap0_pp={_r['g0']:+.2f} "
          f"abs_num_pp={abs(_r['dgap7']):.2f} abs_den_pp={abs(_r['g0']):.2f} "
          f"excess_pp={_r['excess']:+.2f} gap7_pp={_r['g7']:+.2f} "
          f"dshare0_7_pp={_r['ds0']:+.2f} dshare6_7_pp={_r['ds6']:+.2f} "
          f"s0_num_pp={_r['dec7'][0][0]:+.2f} s0_den_pp={_r['dec7'][0][1]:+.2f} "
          f"s6_num_pp={_r['dec7'][6][0]:+.2f} s6_den_pp={_r['dec7'][6][1]:+.2f}",
          flush=True)

print('NOTE5912 ex-post accounting only: cross=-dgap7/gap0 is the '
      'zero-crossing ratio of the {7} swap step against the base gap '
      'margin; flip/nonflip separation is definitional (cross>1 iff '
      'flip) on 12 cells from 2 tables, NOT a threshold or filter; '
      'NOT tradable, no rule derived; engine not rerun, fork chain not '
      're-walked; 30 seeds are 2 tables replicated 21/9, not independent '
      'draws; mainboard equal-weight, drawdown/weekly-t/random-pctile, '
      'rolling OOS not rerun unverified; amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5912 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5912')

# ================= D5917 smallest-denominator flip cell composition ======
# Ex-post accounting only, reuses _rows5912 / SWAPRES5897 verbatim, no new
# sampling/params/thresholds. Focus: flip cell with smallest |denominator|
# |gap0| (B@0.25% G9, gap0=-0.44pp, cross=20.2472) per-channel composition
# vs the second-smallest-|gap0| cell; denominator composition (share0/6,
# hv0/6, dev0/6), {7}-step 8-slot share/hv/dev moves, cross share0/6 and
# hv-num/den channels and their 4 sub-channels, amplification 1/|gap0|,
# cross-ratio multiplicative (num x inverse-den) decomposition, and pure
# arithmetic denominator-swap对照 (not a counterfactual). Report only.
import math as _math5917
print('SECTION5917 smallest-denominator flip cell B@0.25% G9 gap0=-0.44pp '
      'cross=20.2472 per-channel composition vs second-smallest-|gap0| '
      'cell (EX-POST, report only no filter)', flush=True)

# assert reproduce 5912 key numbers
_cf17 = sorted(r['cross'] for r in _rows5912 if r['flip7'])
_cn17 = sorted(r['cross'] for r in _rows5912 if not r['flip7'])
assert len(_rows5912) == 12 and len(_cf17) == 6 and len(_cn17) == 6
assert abs(_cf17[0] - 1.0883) < 5e-5 and abs(_cf17[-1] - 20.2472) < 5e-5
assert abs(_cn17[0] - 0.3475) < 5e-5 and abs(_cn17[-1] - 0.5743) < 5e-5
assert abs((_cf17[0] - _cn17[-1]) - 0.5139) < 1e-4  # separation width
_byden17 = sorted(_rows5912, key=lambda r: abs(r['g0']))
_byden_flip17 = sorted((r for r in _rows5912 if r['flip7']),
                       key=lambda r: abs(r['g0']))
_min17, _sec17 = _byden17[0], _byden17[1]
# smallest-|den| cell overall is also smallest among flip cells, and the
# second-smallest overall is also second among flip cells (same pair)
assert _byden_flip17[0] is _min17 and _byden_flip17[1] is _sec17
assert (_min17['cal'], _min17['cost'], _min17['base']) == ('B', 0.0025, 'G9')
assert (_sec17['cal'], _sec17['cost'], _sec17['base']) == ('A', 0.0025, 'G9')
assert _min17['flip7'] and _sec17['flip7']
assert abs(_min17['g0'] - (-0.44)) < 5e-3, _min17['g0']
assert abs(_sec17['g0'] - (-2.19)) < 5e-3, _sec17['g0']
assert abs(_min17['cross'] - 20.2472) < 5e-5
assert abs(_min17['cross_s0'] - 7.4209) < 5e-5
assert abs(_min17['cross_s6'] - 12.8263) < 5e-5
assert abs(_min17['cross_num'] - 20.2133) < 5e-5
assert abs(_min17['cross_den'] - 0.0339) < 5e-5
assert abs(_sec17['cross'] - 3.9332) < 5e-5
assert abs(_sec17['cross_s0'] - 1.3740) < 5e-5
assert abs(_sec17['cross_s6'] - 2.5591) < 5e-5
print(f"ASSERT5917 reproduce 5912 cross_flip={_cf17[0]:.4f}..{_cf17[-1]:.4f} "
      f"cross_nonflip={_cn17[0]:.4f}..{_cn17[-1]:.4f} sep_width="
      f"{_cf17[0]-_cn17[-1]:.4f} OK min_den_cell=B@0.0025:G9 "
      f"gap0_pp={_min17['g0']:+.4f} cross={_min17['cross']:.4f} "
      f"second_den_cell=A@0.0025:G9 gap0_pp={_sec17['g0']:+.4f} "
      f"cross={_sec17['cross']:.4f} OK", flush=True)
print('DENRANK5917 abs_gap0_asc=' + ','.join(
    f"{i+1}:{r['cal']}@{r['cost']:.4f}:{r['base']}:"
    f"{'flip' if r['flip7'] else 'nonflip'}:gap0_pp={r['g0']:+.2f}:"
    f"cross={r['cross']:.4f}" for i, r in enumerate(_byden17)), flush=True)

def _detail5917(r):
    st0 = SWAPRES5897[(r['cal'], r['cost'], r['base'], ())]
    st7 = SWAPRES5897[(r['cal'], r['cost'], r['base'], (7,))]
    g0 = r['g0']
    # denominator composition: gap0 = (hv0-hv6)/hv_total*100 = share diff
    assert abs((float(st0['hv'][0]) - float(st0['hv'][6]))
               / st0['hv_total'] * 100 - g0) < 1e-9
    assert abs((float(st0['share'][0]) - float(st0['share'][6])) * 100
               - g0) < 1e-9
    # hv_j = dev_j^2/16
    for j in range(8):
        assert abs(float(st0['hv'][j]) - float(st0['dev'][j])**2 / 16) < 1e-12
        assert abs(float(st7['hv'][j]) - float(st7['dev'][j])**2 / 16) < 1e-12
    # {7} step: only lp7 moves; slotmean moves d_lp7/8; dev7 moves 7/8*d,
    # every other dev moves -d/8
    dlp7 = float(st7['lp'][7] - st0['lp'][7])
    for j in range(8):
        if j != 7:
            assert abs(float(st7['lp'][j] - st0['lp'][j])) < 1e-12
            assert abs(float(st7['dev'][j] - st0['dev'][j])
                       - (-dlp7 / 8)) < 1e-12
    assert abs(float(st7['dev'][7] - st0['dev'][7]) - 7 * dlp7 / 8) < 1e-12
    assert abs((st7['slotmean'] - st0['slotmean']) - dlp7 / 8) < 1e-12
    dshare_pp = [(float(st7['share'][j]) - float(st0['share'][j])) * 100
                 for j in range(8)]
    assert abs(sum(dshare_pp)) < 1e-9
    assert abs(dshare_pp[0] - r['ds0']) < 1e-9
    assert abs(dshare_pp[6] - r['ds6']) < 1e-9
    dhv = [float(st7['hv'][j] - st0['hv'][j]) for j in range(8)]
    assert abs(sum(dhv) - r['dhv7']) < 1e-12
    # 4 cross sub-channels: -s0_num/g0, -s0_den/g0, +s6_num/g0, +s6_den/g0
    sub = dict(s0_num=-r['dec7'][0][0] / g0, s0_den=-r['dec7'][0][1] / g0,
               s6_num=r['dec7'][6][0] / g0, s6_den=r['dec7'][6][1] / g0)
    assert abs(sub['s0_num'] + sub['s0_den'] - r['cross_s0']) < 1e-9
    assert abs(sub['s6_num'] + sub['s6_den'] - r['cross_s6']) < 1e-9
    assert abs(sub['s0_num'] + sub['s6_num'] - r['cross_num']) < 1e-9
    assert abs(sub['s0_den'] + sub['s6_den'] - r['cross_den']) < 1e-9
    assert abs(sum(sub.values()) - r['cross']) < 1e-9
    return dict(st0=st0, st7=st7, dlp7=dlp7, dshare_pp=dshare_pp,
                dhv=dhv, sub=sub, amp=1.0 / abs(g0))

_dmin17 = _detail5917(_min17)
_dsec17 = _detail5917(_sec17)

for _lab, _r, _d in (('min_den', _min17, _dmin17),
                     ('second_den', _sec17, _dsec17)):
    _st0, _st7 = _d['st0'], _d['st7']
    print(f"CELL5917 {_lab} caliber={_r['cal']} cost={_r['cost']:.5f} "
          f"base={_r['base']} flip7={int(_r['flip7'])} "
          f"rank_cross={_r['rank_cross']}/12 cross={_r['cross']:.4f} "
          f"amp_per_pp={_d['amp']:.4f} | den_gap0_pp={_r['g0']:+.4f} "
          f"share0={float(_st0['share'][0]):.4f} "
          f"share6={float(_st0['share'][6]):.4f} "
          f"share0_plus6={float(_st0['share'][0]+_st0['share'][6]):.4f} "
          f"share_rest6slots={1-float(_st0['share'][0])-float(_st0['share'][6]):.4f} "
          f"abs_gap_over_share06sum_pct={abs(_r['g0'])/((float(_st0['share'][0])+float(_st0['share'][6]))*100)*100:.2f} "
          f"hv0={float(_st0['hv'][0]):.6f} hv6={float(_st0['hv'][6]):.6f} "
          f"hv0_minus_hv6={float(_st0['hv'][0]-_st0['hv'][6]):+.6f} "
          f"hv0_over_hv6={float(_st0['hv'][0]/_st0['hv'][6]):.4f} "
          f"hv_total={_st0['hv_total']:.6f} "
          f"dev0={float(_st0['dev'][0]):+.4f} dev6={float(_st0['dev'][6]):+.4f} "
          f"absdev0_over_absdev6={abs(float(_st0['dev'][0]))/abs(float(_st0['dev'][6])):.4f} "
          f"lp0={float(_st0['lp'][0]):+.4f} lp6={float(_st0['lp'][6]):+.4f} "
          f"lp7={float(_st0['lp'][7]):+.4f}->{float(_st7['lp'][7]):+.4f} "
          f"dlp7={_d['dlp7']:+.4f} slotmean={_st0['slotmean']:+.4f}->"
          f"{_st7['slotmean']:+.4f} order={_st0['order']}->{_st7['order']} "
          f"term={_st0['term']:.4f}->{_st7['term']:.4f}", flush=True)
    print(f"VEC5917 {_lab} share_vec=" +
          '/'.join(f"{float(v):.4f}" for v in _st0['share']) +
          " share7_vec=" +
          '/'.join(f"{float(v):.4f}" for v in _st7['share']) +
          " dshare_pp_vec=" +
          '/'.join(f"{v:+.2f}" for v in _d['dshare_pp']) +
          " hv_vec=" +
          '/'.join(f"{float(v):.6f}" for v in _st0['hv']) +
          " dhv_vec=" +
          '/'.join(f"{v:+.6f}" for v in _d['dhv']) +
          " dev_vec=" +
          '/'.join(f"{float(v):+.4f}" for v in _st0['dev']) +
          " dev7_vec=" +
          '/'.join(f"{float(v):+.4f}" for v in _st7['dev']) +
          " lp_vec=" +
          '/'.join(f"{float(v):+.4f}" for v in _st0['lp']), flush=True)
    print(f"CHAN5917 {_lab} num_neg_dgap7_pp={-_r['dgap7']:+.4f} "
          f"abs_num_pp={abs(_r['dgap7']):.4f} excess_pp={_r['excess']:+.4f} "
          f"gap7_pp={_r['g7']:+.4f} dshare0_pp={_r['ds0']:+.4f} "
          f"dshare6_pp={_r['ds6']:+.4f} "
          f"num_chan_share0_pp={-_r['ds0']:+.4f} "
          f"num_chan_share6_pp={_r['ds6']:+.4f} "
          f"s0_num_pp={_r['dec7'][0][0]:+.4f} s0_den_pp={_r['dec7'][0][1]:+.4f} "
          f"s6_num_pp={_r['dec7'][6][0]:+.4f} s6_den_pp={_r['dec7'][6][1]:+.4f} "
          f"dhv_total_7={_r['dhv7']:+.6f} "
          f"hv_total7={_st7['hv_total']:.6f} | "
          f"cross_share0={_r['cross_s0']:+.4f} "
          f"({ _r['cross_s0']/_r['cross']*100:.2f}pct_of_cross) "
          f"cross_share6={_r['cross_s6']:+.4f} "
          f"({_r['cross_s6']/_r['cross']*100:.2f}pct_of_cross) "
          f"cross_hvnum={_r['cross_num']:+.4f} "
          f"({_r['cross_num']/_r['cross']*100:.2f}pct_of_cross) "
          f"cross_hvden={_r['cross_den']:+.4f} "
          f"({_r['cross_den']/_r['cross']*100:.2f}pct_of_cross) | "
          f"sub_s0_num={_d['sub']['s0_num']:+.4f} "
          f"sub_s0_den={_d['sub']['s0_den']:+.4f} "
          f"sub_s6_num={_d['sub']['s6_num']:+.4f} "
          f"sub_s6_den={_d['sub']['s6_den']:+.4f} "
          f"sub_pct=" + '/'.join(
              f"{_d['sub'][k]/_r['cross']*100:+.2f}"
              for k in ('s0_num', 's0_den', 's6_num', 's6_den')),
          flush=True)

# ---- head-to-head对照: ratios/diffs and multiplicative decomposition ----
_num_ratio17 = abs(_min17['dgap7']) / abs(_sec17['dgap7'])
_den_inv_ratio17 = abs(_sec17['g0']) / abs(_min17['g0'])
_cross_ratio17 = _min17['cross'] / _sec17['cross']
assert abs(_num_ratio17 * _den_inv_ratio17 - _cross_ratio17) < 1e-9
_ln_cross17 = _math5917.log(_cross_ratio17)
_ln_num17 = _math5917.log(_num_ratio17)
_ln_den17 = _math5917.log(_den_inv_ratio17)
assert abs(_ln_num17 + _ln_den17 - _ln_cross17) < 1e-12
# pure arithmetic denominator-swap对照 (NOT a counterfactual / not tradable)
_cross_min_at_secden17 = abs(_min17['dgap7']) / abs(_sec17['g0'])
_cross_sec_at_minden17 = abs(_sec17['dgap7']) / abs(_min17['g0'])
print(f"CMP5917 min_vs_second cross_ratio={_cross_ratio17:.4f} "
      f"= num_abs_ratio={_num_ratio17:.4f} x den_inv_ratio="
      f"{_den_inv_ratio17:.4f} log_cross={_ln_cross17:+.4f} "
      f"log_num={_ln_num17:+.4f} ({_ln_num17/_ln_cross17*100:.2f}pct) "
      f"log_den={_ln_den17:+.4f} ({_ln_den17/_ln_cross17*100:.2f}pct) "
      f"amp_ratio={_dmin17['amp']/_dsec17['amp']:.4f} "
      f"abs_den_diff_pp={abs(_sec17['g0'])-abs(_min17['g0']):.4f} "
      f"abs_num_diff_pp={abs(_min17['dgap7'])-abs(_sec17['dgap7']):+.4f} "
      f"cross_diff={_min17['cross']-_sec17['cross']:+.4f} "
      f"arith_cross_min_num_at_second_den={_cross_min_at_secden17:.4f} "
      f"arith_cross_second_num_at_min_den={_cross_sec_at_minden17:.4f}",
      flush=True)
for _key, _fmt in (('ds0', '+.4f'), ('ds6', '+.4f'),
                   ('cross_s0', '+.4f'), ('cross_s6', '+.4f'),
                   ('cross_num', '+.4f'), ('cross_den', '+.4f'),
                   ('excess', '+.4f'), ('g7', '+.4f')):
    _a, _b = _min17[_key], _sec17[_key]
    print(f"CMPCHAN5917 {_key} min={_a:{_fmt}} second={_b:{_fmt}} "
          f"diff_min_minus_second={_a-_b:+.4f} "
          f"ratio_min_over_second={_a/_b:+.4f}", flush=True)
for _key in ('s0_num', 's0_den', 's6_num', 's6_den'):
    _a, _b = _dmin17['sub'][_key], _dsec17['sub'][_key]
    print(f"CMPSUB5917 {_key} min={_a:+.4f} second={_b:+.4f} "
          f"diff_min_minus_second={_a-_b:+.4f} "
          f"ratio_min_over_second={_a/_b:+.4f}", flush=True)
# pp-level sub-channel对照 (before dividing by gap0): near-equal pp moves
_pp17 = {'s0_num_pp': (_min17['dec7'][0][0], _sec17['dec7'][0][0]),
         's0_den_pp': (_min17['dec7'][0][1], _sec17['dec7'][0][1]),
         's6_num_pp': (_min17['dec7'][6][0], _sec17['dec7'][6][0]),
         's6_den_pp': (_min17['dec7'][6][1], _sec17['dec7'][6][1])}
for _key, (_a, _b) in _pp17.items():
    print(f"CMPPP5917 {_key} min={_a:+.4f} second={_b:+.4f} "
          f"diff_min_minus_second={_a-_b:+.4f} "
          f"ratio_min_over_second={_a/_b:+.4f}", flush=True)

print('NOTE5917 ex-post accounting only: smallest-|gap0| flip cell '
      'composition vs second-smallest is arithmetic on 2 of 12 cells from '
      '2 tables; cross magnitude is small-denominator amplification, NOT '
      'a threshold/filter/signal; denominator-swap numbers are pure '
      'arithmetic对照, not counterfactuals; NOT tradable, no rule '
      'derived; engine not rerun, fork chain not re-walked; mainboard '
      'equal-weight, drawdown/weekly-t/random-pctile, rolling OOS not '
      'rerun unverified; amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5917 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5917')

# ================= D5922 third-smallest-denominator flip cell composition ==
# Ex-post accounting only, reuses _rows5912 / _byden17 / _detail5917 /
# SWAPRES5897 verbatim, no new sampling/params/thresholds. Focus: third
# smallest |denominator| |gap0| flip cell (A@1% G21) per-channel
# composition vs smallest (B@0.25% G9) and second (A@0.25% G9) cells:
# denominator composition, {7}-step 8-slot vectors, cross share0/6 and
# hv-num/den channels + 4 sub-channels, amplification, cross-ratio
# multiplicative decomposition vs each prior cell, pure arithmetic
# denominator-swap对照 (not a counterfactual). Report only, no filter.
import math as _math5922
print('SECTION5922 third-smallest-denominator flip cell per-channel '
      'composition vs smallest/second cells (EX-POST, report only '
      'no filter)', flush=True)

# assert reproduce 5917 key numbers
assert abs(_min17['g0'] - (-0.4388)) < 5e-5 and abs(_min17['cross'] - 20.2472) < 5e-5
assert abs(_sec17['g0'] - (-2.1886)) < 5e-5 and abs(_sec17['cross'] - 3.9332) < 5e-5
assert abs(_min17['cross_s0'] - 7.4209) < 5e-5 and abs(_min17['cross_s6'] - 12.8263) < 5e-5
assert abs(_min17['cross_num'] - 20.2133) < 5e-5 and abs(_min17['cross_den'] - 0.0339) < 5e-5
assert abs(_sec17['cross_s0'] - 1.3740) < 5e-5 and abs(_sec17['cross_s6'] - 2.5591) < 5e-5
assert abs(_sec17['cross_num'] - 3.8965) < 5e-5 and abs(_sec17['cross_den'] - 0.0367) < 5e-5
assert abs(_cross_ratio17 - 5.1478) < 5e-5 and abs(_num_ratio17 - 1.0322) < 5e-5
assert abs(_den_inv_ratio17 - 4.9874) < 5e-5
assert abs(_ln_den17 / _ln_cross17 * 100 - 98.07) < 5e-3
_third22 = _byden17[2]
_byden_flip22 = sorted((r for r in _rows5912 if r['flip7']),
                       key=lambda r: abs(r['g0']))
assert _byden_flip22[2] is _third22  # third overall = third among flips
assert (_third22['cal'], _third22['cost'], _third22['base']) == ('A', 0.01, 'G21')
assert _third22['flip7']
assert abs(_third22['g0'] - 3.64) < 5e-3, _third22['g0']
assert abs(_third22['cross'] - 2.2786) < 5e-5
assert abs(_third22['cross_s0'] - 1.5606) < 5e-5
assert abs(_third22['cross_s6'] - 0.7180) < 5e-5
assert abs(_third22['cross_num'] - 2.2200) < 5e-5
assert abs(_third22['cross_den'] - 0.0586) < 5e-5
print(f"ASSERT5922 reproduce 5917 min_den=B@0.0025:G9 gap0_pp={_min17['g0']:+.4f} "
      f"cross={_min17['cross']:.4f} second_den=A@0.0025:G9 gap0_pp={_sec17['g0']:+.4f} "
      f"cross={_sec17['cross']:.4f} cross_ratio={_cross_ratio17:.4f} "
      f"log_den_pct={_ln_den17/_ln_cross17*100:.2f} OK "
      f"third_den=A@0.0100:G21 gap0_pp={_third22['g0']:+.4f} "
      f"cross={_third22['cross']:.4f} OK", flush=True)
print('DENRANK5922 abs_gap0_asc=' + ','.join(
    f"{i+1}:{r['cal']}@{r['cost']:.4f}:{r['base']}:"
    f"{'flip' if r['flip7'] else 'nonflip'}:gap0_pp={r['g0']:+.2f}:"
    f"cross={r['cross']:.4f}" for i, r in enumerate(_byden17)), flush=True)

_dthird22 = _detail5917(_third22)
_cells22 = (('min_den', _min17, _dmin17), ('second_den', _sec17, _dsec17),
            ('third_den', _third22, _dthird22))
for _lab, _r, _d in _cells22:
    _st0, _st7 = _d['st0'], _d['st7']
    print(f"CELL5922 {_lab} caliber={_r['cal']} cost={_r['cost']:.5f} "
          f"base={_r['base']} flip7={int(_r['flip7'])} "
          f"rank_cross={_r['rank_cross']}/12 cross={_r['cross']:.4f} "
          f"amp_per_pp={_d['amp']:.4f} | den_gap0_pp={_r['g0']:+.4f} "
          f"share0={float(_st0['share'][0]):.4f} "
          f"share6={float(_st0['share'][6]):.4f} "
          f"share0_plus6={float(_st0['share'][0]+_st0['share'][6]):.4f} "
          f"share_rest6slots={1-float(_st0['share'][0])-float(_st0['share'][6]):.4f} "
          f"abs_gap_over_share06sum_pct={abs(_r['g0'])/((float(_st0['share'][0])+float(_st0['share'][6]))*100)*100:.2f} "
          f"hv0={float(_st0['hv'][0]):.6f} hv6={float(_st0['hv'][6]):.6f} "
          f"hv0_minus_hv6={float(_st0['hv'][0]-_st0['hv'][6]):+.6f} "
          f"hv0_over_hv6={float(_st0['hv'][0]/_st0['hv'][6]):.4f} "
          f"hv_total={_st0['hv_total']:.6f} "
          f"dev0={float(_st0['dev'][0]):+.4f} dev6={float(_st0['dev'][6]):+.4f} "
          f"absdev0_over_absdev6={abs(float(_st0['dev'][0]))/abs(float(_st0['dev'][6])):.4f} "
          f"lp0={float(_st0['lp'][0]):+.4f} lp6={float(_st0['lp'][6]):+.4f} "
          f"lp7={float(_st0['lp'][7]):+.4f}->{float(_st7['lp'][7]):+.4f} "
          f"dlp7={_d['dlp7']:+.4f} slotmean={_st0['slotmean']:+.4f}->"
          f"{_st7['slotmean']:+.4f} order={_st0['order']}->{_st7['order']} "
          f"term={_st0['term']:.4f}->{_st7['term']:.4f}", flush=True)
    print(f"VEC5922 {_lab} share_vec=" +
          '/'.join(f"{float(v):.4f}" for v in _st0['share']) +
          " share7_vec=" +
          '/'.join(f"{float(v):.4f}" for v in _st7['share']) +
          " dshare_pp_vec=" +
          '/'.join(f"{v:+.2f}" for v in _d['dshare_pp']) +
          " hv_vec=" +
          '/'.join(f"{float(v):.6f}" for v in _st0['hv']) +
          " dhv_vec=" +
          '/'.join(f"{v:+.6f}" for v in _d['dhv']) +
          " dev_vec=" +
          '/'.join(f"{float(v):+.4f}" for v in _st0['dev']) +
          " dev7_vec=" +
          '/'.join(f"{float(v):+.4f}" for v in _st7['dev']) +
          " lp_vec=" +
          '/'.join(f"{float(v):+.4f}" for v in _st0['lp']), flush=True)
    print(f"CHAN5922 {_lab} num_neg_dgap7_pp={-_r['dgap7']:+.4f} "
          f"abs_num_pp={abs(_r['dgap7']):.4f} excess_pp={_r['excess']:+.4f} "
          f"gap7_pp={_r['g7']:+.4f} dshare0_pp={_r['ds0']:+.4f} "
          f"dshare6_pp={_r['ds6']:+.4f} "
          f"num_chan_share0_pp={-_r['ds0']:+.4f} "
          f"num_chan_share6_pp={_r['ds6']:+.4f} "
          f"s0_num_pp={_r['dec7'][0][0]:+.4f} s0_den_pp={_r['dec7'][0][1]:+.4f} "
          f"s6_num_pp={_r['dec7'][6][0]:+.4f} s6_den_pp={_r['dec7'][6][1]:+.4f} "
          f"dhv_total_7={_r['dhv7']:+.6f} "
          f"hv_total7={_st7['hv_total']:.6f} | "
          f"cross_share0={_r['cross_s0']:+.4f} "
          f"({_r['cross_s0']/_r['cross']*100:.2f}pct_of_cross) "
          f"cross_share6={_r['cross_s6']:+.4f} "
          f"({_r['cross_s6']/_r['cross']*100:.2f}pct_of_cross) "
          f"cross_hvnum={_r['cross_num']:+.4f} "
          f"({_r['cross_num']/_r['cross']*100:.2f}pct_of_cross) "
          f"cross_hvden={_r['cross_den']:+.4f} "
          f"({_r['cross_den']/_r['cross']*100:.2f}pct_of_cross) | "
          f"sub_s0_num={_d['sub']['s0_num']:+.4f} "
          f"sub_s0_den={_d['sub']['s0_den']:+.4f} "
          f"sub_s6_num={_d['sub']['s6_num']:+.4f} "
          f"sub_s6_den={_d['sub']['s6_den']:+.4f} "
          f"sub_pct=" + '/'.join(
              f"{_d['sub'][k]/_r['cross']*100:+.2f}"
              for k in ('s0_num', 's0_den', 's6_num', 's6_den')),
          flush=True)

# ---- third vs each prior cell: multiplicative decomposition + arith swap --
for _lab, _r, _d in (('min_den', _min17, _dmin17),
                     ('second_den', _sec17, _dsec17)):
    _num_r = abs(_third22['dgap7']) / abs(_r['dgap7'])
    _den_inv_r = abs(_r['g0']) / abs(_third22['g0'])
    _cross_r = _third22['cross'] / _r['cross']
    assert abs(_num_r * _den_inv_r - _cross_r) < 1e-9
    _ln_c = _math5922.log(_cross_r)
    _ln_n = _math5922.log(_num_r)
    _ln_d = _math5922.log(_den_inv_r)
    assert abs(_ln_n + _ln_d - _ln_c) < 1e-12
    _cross_third_at_rden = abs(_third22['dgap7']) / abs(_r['g0'])
    _cross_r_at_thirdden = abs(_r['dgap7']) / abs(_third22['g0'])
    print(f"CMP5922 third_vs_{_lab} cross_ratio={_cross_r:.4f} "
          f"= num_abs_ratio={_num_r:.4f} x den_inv_ratio={_den_inv_r:.4f} "
          f"log_cross={_ln_c:+.4f} log_num={_ln_n:+.4f} "
          f"({_ln_n/_ln_c*100:.2f}pct) log_den={_ln_d:+.4f} "
          f"({_ln_d/_ln_c*100:.2f}pct) "
          f"amp_ratio_third_over_{_lab}={_dthird22['amp']/_d['amp']:.4f} "
          f"abs_den_diff_pp_third_minus_{_lab}="
          f"{abs(_third22['g0'])-abs(_r['g0']):+.4f} "
          f"abs_num_diff_pp={abs(_third22['dgap7'])-abs(_r['dgap7']):+.4f} "
          f"cross_diff={_third22['cross']-_r['cross']:+.4f} "
          f"arith_cross_third_num_at_{_lab}_den={_cross_third_at_rden:.4f} "
          f"arith_cross_{_lab}_num_at_third_den={_cross_r_at_thirdden:.4f}",
          flush=True)
    for _key in ('ds0', 'ds6', 'cross_s0', 'cross_s6', 'cross_num',
                 'cross_den', 'excess', 'g7'):
        _a, _b = _third22[_key], _r[_key]
        print(f"CMPCHAN5922 third_vs_{_lab} {_key} third={_a:+.4f} "
              f"{_lab}={_b:+.4f} diff_third_minus_{_lab}={_a-_b:+.4f} "
              f"ratio_third_over_{_lab}={_a/_b:+.4f}", flush=True)
    for _key in ('s0_num', 's0_den', 's6_num', 's6_den'):
        _a, _b = _dthird22['sub'][_key], _d['sub'][_key]
        print(f"CMPSUB5922 third_vs_{_lab} {_key} third={_a:+.4f} "
              f"{_lab}={_b:+.4f} diff_third_minus_{_lab}={_a-_b:+.4f} "
              f"ratio_third_over_{_lab}={_a/_b:+.4f}", flush=True)
    _pp22 = {'s0_num_pp': (_third22['dec7'][0][0], _r['dec7'][0][0]),
             's0_den_pp': (_third22['dec7'][0][1], _r['dec7'][0][1]),
             's6_num_pp': (_third22['dec7'][6][0], _r['dec7'][6][0]),
             's6_den_pp': (_third22['dec7'][6][1], _r['dec7'][6][1])}
    for _key, (_a, _b) in _pp22.items():
        print(f"CMPPP5922 third_vs_{_lab} {_key} third={_a:+.4f} "
              f"{_lab}={_b:+.4f} diff_third_minus_{_lab}={_a-_b:+.4f} "
              f"ratio_third_over_{_lab}={_a/_b:+.4f}", flush=True)

print('NOTE5922 ex-post accounting only: third-smallest-|gap0| flip cell '
      'composition vs smallest/second is arithmetic on 3 of 12 cells from '
      '2 tables; cross magnitude is small-denominator amplification, NOT '
      'a threshold/filter/signal; denominator-swap numbers are pure '
      'arithmetic对照, not counterfactuals; NOT tradable, no rule '
      'derived; engine not rerun, fork chain not re-walked; mainboard '
      'equal-weight, drawdown/weekly-t/random-pctile, rolling OOS not '
      'rerun unverified; amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5922 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5922')

# ================= D5927 fourth-smallest-denominator flip cell composition ==
# Ex-post accounting only, reuses _rows5912 / _byden17 / _detail5917 /
# _min17/_sec17/_third22 and their details verbatim, no new sampling/
# params/thresholds. Focus: fourth smallest |denominator| |gap0| flip
# cell per-channel composition vs smallest/second/third cells:
# denominator composition, {7}-step 8-slot vectors, cross share0/6 and
# hv-num/den channels + 4 sub-channels, amplification, cross-ratio
# multiplicative decomposition vs each prior cell, pure arithmetic
# denominator-swap对照 (not a counterfactual). Report only, no filter.
import math as _math5927
print('SECTION5927 fourth-smallest-denominator flip cell per-channel '
      'composition vs smallest/second/third cells (EX-POST, report only '
      'no filter)', flush=True)

# assert reproduce 5922 key numbers (first three cells)
assert abs(_min17['g0'] - (-0.4388)) < 5e-5 and abs(_min17['cross'] - 20.2472) < 5e-5
assert (_min17['cal'], _min17['cost'], _min17['base']) == ('B', 0.0025, 'G9')
assert abs(_sec17['g0'] - (-2.1886)) < 5e-5 and abs(_sec17['cross'] - 3.9332) < 5e-5
assert (_sec17['cal'], _sec17['cost'], _sec17['base']) == ('A', 0.0025, 'G9')
assert abs(_third22['g0'] - 3.6412) < 5e-5 and abs(_third22['cross'] - 2.2786) < 5e-5
assert (_third22['cal'], _third22['cost'], _third22['base']) == ('A', 0.01, 'G21')
assert abs(_min17['cross_s0'] - 7.4209) < 5e-5 and abs(_min17['cross_s6'] - 12.8263) < 5e-5
assert abs(_sec17['cross_s0'] - 1.3740) < 5e-5 and abs(_sec17['cross_s6'] - 2.5591) < 5e-5
assert abs(_third22['cross_s0'] - 1.5606) < 5e-5 and abs(_third22['cross_s6'] - 0.7180) < 5e-5
assert abs(_third22['cross_num'] - 2.2200) < 5e-5 and abs(_third22['cross_den'] - 0.0586) < 5e-5
# fourth cell identity computed from ranking, not assumed: 12-cell |gap0|
# ascending #4, and #4 within the 6 flip cells, must be the same cell
_fourth27 = _byden17[3]
_byden_flip27 = sorted((r for r in _rows5912 if r['flip7']),
                       key=lambda r: abs(r['g0']))
assert len(_byden17) == 12 and len(_byden_flip27) == 6
assert _byden_flip27[3] is _fourth27  # fourth overall = fourth among flips
assert _fourth27['flip7']
assert (_fourth27['cal'], _fourth27['cost'], _fourth27['base']) == ('B', 0.01, 'G21'), \
    (_fourth27['cal'], _fourth27['cost'], _fourth27['base'])
assert abs(_fourth27['g0'] - 6.36) < 5e-3, _fourth27['g0']
assert abs(_fourth27['cross'] - 1.4076) < 5e-5, _fourth27['cross']
print(f"ASSERT5927 reproduce 5922 min_den=B@0.0025:G9 gap0_pp={_min17['g0']:+.4f} "
      f"cross={_min17['cross']:.4f} second_den=A@0.0025:G9 gap0_pp={_sec17['g0']:+.4f} "
      f"cross={_sec17['cross']:.4f} third_den=A@0.0100:G21 gap0_pp={_third22['g0']:+.4f} "
      f"cross={_third22['cross']:.4f} OK "
      f"fourth_den={_fourth27['cal']}@{_fourth27['cost']:.4f}:{_fourth27['base']} "
      f"gap0_pp={_fourth27['g0']:+.4f} cross={_fourth27['cross']:.4f} "
      f"flip7={int(_fourth27['flip7'])} OK", flush=True)
print('DENRANK5927 abs_gap0_asc=' + ','.join(
    f"{i+1}:{r['cal']}@{r['cost']:.4f}:{r['base']}:"
    f"{'flip' if r['flip7'] else 'nonflip'}:gap0_pp={r['g0']:+.2f}:"
    f"cross={r['cross']:.4f}" for i, r in enumerate(_byden17)), flush=True)

_dfourth27 = _detail5917(_fourth27)
_cells27 = (('min_den', _min17, _dmin17), ('second_den', _sec17, _dsec17),
            ('third_den', _third22, _dthird22),
            ('fourth_den', _fourth27, _dfourth27))
for _lab, _r, _d in _cells27:
    _st0, _st7 = _d['st0'], _d['st7']
    print(f"CELL5927 {_lab} caliber={_r['cal']} cost={_r['cost']:.5f} "
          f"base={_r['base']} flip7={int(_r['flip7'])} "
          f"rank_cross={_r['rank_cross']}/12 cross={_r['cross']:.4f} "
          f"amp_per_pp={_d['amp']:.4f} | den_gap0_pp={_r['g0']:+.4f} "
          f"share0={float(_st0['share'][0]):.4f} "
          f"share6={float(_st0['share'][6]):.4f} "
          f"share0_plus6={float(_st0['share'][0]+_st0['share'][6]):.4f} "
          f"share_rest6slots={1-float(_st0['share'][0])-float(_st0['share'][6]):.4f} "
          f"abs_gap_over_share06sum_pct={abs(_r['g0'])/((float(_st0['share'][0])+float(_st0['share'][6]))*100)*100:.2f} "
          f"hv0={float(_st0['hv'][0]):.6f} hv6={float(_st0['hv'][6]):.6f} "
          f"hv0_minus_hv6={float(_st0['hv'][0]-_st0['hv'][6]):+.6f} "
          f"hv0_over_hv6={float(_st0['hv'][0]/_st0['hv'][6]):.4f} "
          f"hv_total={_st0['hv_total']:.6f} "
          f"dev0={float(_st0['dev'][0]):+.4f} dev6={float(_st0['dev'][6]):+.4f} "
          f"absdev0_over_absdev6={abs(float(_st0['dev'][0]))/abs(float(_st0['dev'][6])):.4f} "
          f"lp0={float(_st0['lp'][0]):+.4f} lp6={float(_st0['lp'][6]):+.4f} "
          f"lp7={float(_st0['lp'][7]):+.4f}->{float(_st7['lp'][7]):+.4f} "
          f"dlp7={_d['dlp7']:+.4f} slotmean={_st0['slotmean']:+.4f}->"
          f"{_st7['slotmean']:+.4f} order={_st0['order']}->{_st7['order']} "
          f"term={_st0['term']:.4f}->{_st7['term']:.4f}", flush=True)
    print(f"VEC5927 {_lab} share_vec=" +
          '/'.join(f"{float(v):.4f}" for v in _st0['share']) +
          " share7_vec=" +
          '/'.join(f"{float(v):.4f}" for v in _st7['share']) +
          " dshare_pp_vec=" +
          '/'.join(f"{v:+.2f}" for v in _d['dshare_pp']) +
          " hv_vec=" +
          '/'.join(f"{float(v):.6f}" for v in _st0['hv']) +
          " dhv_vec=" +
          '/'.join(f"{v:+.6f}" for v in _d['dhv']) +
          " dev_vec=" +
          '/'.join(f"{float(v):+.4f}" for v in _st0['dev']) +
          " dev7_vec=" +
          '/'.join(f"{float(v):+.4f}" for v in _st7['dev']) +
          " lp_vec=" +
          '/'.join(f"{float(v):+.4f}" for v in _st0['lp']), flush=True)
    print(f"CHAN5927 {_lab} num_neg_dgap7_pp={-_r['dgap7']:+.4f} "
          f"abs_num_pp={abs(_r['dgap7']):.4f} excess_pp={_r['excess']:+.4f} "
          f"gap7_pp={_r['g7']:+.4f} dshare0_pp={_r['ds0']:+.4f} "
          f"dshare6_pp={_r['ds6']:+.4f} "
          f"num_chan_share0_pp={-_r['ds0']:+.4f} "
          f"num_chan_share6_pp={_r['ds6']:+.4f} "
          f"s0_num_pp={_r['dec7'][0][0]:+.4f} s0_den_pp={_r['dec7'][0][1]:+.4f} "
          f"s6_num_pp={_r['dec7'][6][0]:+.4f} s6_den_pp={_r['dec7'][6][1]:+.4f} "
          f"dhv_total_7={_r['dhv7']:+.6f} "
          f"hv_total7={_st7['hv_total']:.6f} | "
          f"cross_share0={_r['cross_s0']:+.4f} "
          f"({_r['cross_s0']/_r['cross']*100:.2f}pct_of_cross) "
          f"cross_share6={_r['cross_s6']:+.4f} "
          f"({_r['cross_s6']/_r['cross']*100:.2f}pct_of_cross) "
          f"cross_hvnum={_r['cross_num']:+.4f} "
          f"({_r['cross_num']/_r['cross']*100:.2f}pct_of_cross) "
          f"cross_hvden={_r['cross_den']:+.4f} "
          f"({_r['cross_den']/_r['cross']*100:.2f}pct_of_cross) | "
          f"sub_s0_num={_d['sub']['s0_num']:+.4f} "
          f"sub_s0_den={_d['sub']['s0_den']:+.4f} "
          f"sub_s6_num={_d['sub']['s6_num']:+.4f} "
          f"sub_s6_den={_d['sub']['s6_den']:+.4f} "
          f"sub_pct=" + '/'.join(
              f"{_d['sub'][k]/_r['cross']*100:+.2f}"
              for k in ('s0_num', 's0_den', 's6_num', 's6_den')),
          flush=True)

# ---- fourth vs each prior cell: multiplicative decomposition + arith swap --
for _lab, _r, _d in (('min_den', _min17, _dmin17),
                     ('second_den', _sec17, _dsec17),
                     ('third_den', _third22, _dthird22)):
    _num_r = abs(_fourth27['dgap7']) / abs(_r['dgap7'])
    _den_inv_r = abs(_r['g0']) / abs(_fourth27['g0'])
    _cross_r = _fourth27['cross'] / _r['cross']
    assert abs(_num_r * _den_inv_r - _cross_r) < 1e-9
    _ln_c = _math5927.log(_cross_r)
    _ln_n = _math5927.log(_num_r)
    _ln_d = _math5927.log(_den_inv_r)
    assert abs(_ln_n + _ln_d - _ln_c) < 1e-12
    _cross_fourth_at_rden = abs(_fourth27['dgap7']) / abs(_r['g0'])
    _cross_r_at_fourthden = abs(_r['dgap7']) / abs(_fourth27['g0'])
    print(f"CMP5927 fourth_vs_{_lab} cross_ratio={_cross_r:.4f} "
          f"= num_abs_ratio={_num_r:.4f} x den_inv_ratio={_den_inv_r:.4f} "
          f"log_cross={_ln_c:+.4f} log_num={_ln_n:+.4f} "
          f"({_ln_n/_ln_c*100:.2f}pct) log_den={_ln_d:+.4f} "
          f"({_ln_d/_ln_c*100:.2f}pct) "
          f"amp_ratio_fourth_over_{_lab}={_dfourth27['amp']/_d['amp']:.4f} "
          f"abs_den_diff_pp_fourth_minus_{_lab}="
          f"{abs(_fourth27['g0'])-abs(_r['g0']):+.4f} "
          f"abs_num_diff_pp={abs(_fourth27['dgap7'])-abs(_r['dgap7']):+.4f} "
          f"cross_diff={_fourth27['cross']-_r['cross']:+.4f} "
          f"arith_cross_fourth_num_at_{_lab}_den={_cross_fourth_at_rden:.4f} "
          f"arith_cross_{_lab}_num_at_fourth_den={_cross_r_at_fourthden:.4f}",
          flush=True)
    for _key in ('ds0', 'ds6', 'cross_s0', 'cross_s6', 'cross_num',
                 'cross_den', 'excess', 'g7'):
        _a, _b = _fourth27[_key], _r[_key]
        print(f"CMPCHAN5927 fourth_vs_{_lab} {_key} fourth={_a:+.4f} "
              f"{_lab}={_b:+.4f} diff_fourth_minus_{_lab}={_a-_b:+.4f} "
              f"ratio_fourth_over_{_lab}={_a/_b:+.4f}", flush=True)
    for _key in ('s0_num', 's0_den', 's6_num', 's6_den'):
        _a, _b = _dfourth27['sub'][_key], _d['sub'][_key]
        print(f"CMPSUB5927 fourth_vs_{_lab} {_key} fourth={_a:+.4f} "
              f"{_lab}={_b:+.4f} diff_fourth_minus_{_lab}={_a-_b:+.4f} "
              f"ratio_fourth_over_{_lab}={_a/_b:+.4f}", flush=True)
    _pp27 = {'s0_num_pp': (_fourth27['dec7'][0][0], _r['dec7'][0][0]),
             's0_den_pp': (_fourth27['dec7'][0][1], _r['dec7'][0][1]),
             's6_num_pp': (_fourth27['dec7'][6][0], _r['dec7'][6][0]),
             's6_den_pp': (_fourth27['dec7'][6][1], _r['dec7'][6][1])}
    for _key, (_a, _b) in _pp27.items():
        print(f"CMPPP5927 fourth_vs_{_lab} {_key} fourth={_a:+.4f} "
              f"{_lab}={_b:+.4f} diff_fourth_minus_{_lab}={_a-_b:+.4f} "
              f"ratio_fourth_over_{_lab}={_a/_b:+.4f}", flush=True)

print('NOTE5927 ex-post accounting only: fourth-smallest-|gap0| flip cell '
      'composition vs smallest/second/third is arithmetic on 4 of 12 cells '
      'from 2 tables; cross magnitude is small-denominator amplification, '
      'NOT a threshold/filter/signal; denominator-swap numbers are pure '
      'arithmetic对照, not counterfactuals; NOT tradable, no rule '
      'derived; engine not rerun, fork chain not re-walked; mainboard '
      'equal-weight, drawdown/weekly-t/random-pctile, rolling OOS not '
      'rerun unverified; amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5927 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5927')

# ================= D5932 fifth-smallest-denominator flip cell composition ===
# Ex-post accounting only, reuses _rows5912/_byden17/_detail5917 and
# _min17/_sec17/_third22/_fourth27 details verbatim, no new sampling/
# params/thresholds. Focus: fifth smallest |denominator| |gap0| flip cell
# per-channel composition vs smallest/second/third/fourth cells.
# Report only, no filter.
import math as _math5932
print('SECTION5932 fifth-smallest-denominator flip cell per-channel '
      'composition vs smallest/second/third/fourth cells (EX-POST, report '
      'only no filter)', flush=True)

# assert reproduce 5927 key numbers (first four cells, esp. fourth)
assert abs(_min17['g0'] - (-0.4388)) < 5e-5 and abs(_min17['cross'] - 20.2472) < 5e-5
assert (_min17['cal'], _min17['cost'], _min17['base']) == ('B', 0.0025, 'G9')
assert abs(_sec17['g0'] - (-2.1886)) < 5e-5 and abs(_sec17['cross'] - 3.9332) < 5e-5
assert (_sec17['cal'], _sec17['cost'], _sec17['base']) == ('A', 0.0025, 'G9')
assert abs(_third22['g0'] - 3.6412) < 5e-5 and abs(_third22['cross'] - 2.2786) < 5e-5
assert (_third22['cal'], _third22['cost'], _third22['base']) == ('A', 0.01, 'G21')
assert abs(_fourth27['g0'] - 6.3612) < 5e-5, _fourth27['g0']
assert abs(_fourth27['cross'] - 1.4076) < 5e-5, _fourth27['cross']
assert (_fourth27['cal'], _fourth27['cost'], _fourth27['base']) == ('B', 0.01, 'G21')
assert abs(_fourth27['cross_s0'] - 1.0232) < 5e-5
assert abs(_fourth27['cross_s6'] - 0.3844) < 5e-5
assert abs(_fourth27['cross_num'] - 1.3384) < 5e-5
assert abs(_fourth27['cross_den'] - 0.0692) < 5e-5
# fifth cell identity from ranking: 12-cell |gap0| #5 = flip-6 #5
_fifth32 = _byden17[4]
_byden_flip32 = sorted((r for r in _rows5912 if r['flip7']),
                       key=lambda r: abs(r['g0']))
assert len(_byden17) == 12 and len(_byden_flip32) == 6
assert _byden_flip32[4] is _fifth32
assert _fifth32['flip7']
assert (_fifth32['cal'], _fifth32['cost'], _fifth32['base']) == ('B', 0.005, 'G9'), \
    (_fifth32['cal'], _fifth32['cost'], _fifth32['base'])
print(f"ASSERT5932 reproduce 5927 fourth_den=B@0.0100:G21 "
      f"gap0_pp={_fourth27['g0']:+.4f} cross={_fourth27['cross']:.4f} "
      f"cross_s0={_fourth27['cross_s0']:+.4f} cross_s6={_fourth27['cross_s6']:+.4f} "
      f"cross_num={_fourth27['cross_num']:+.4f} cross_den={_fourth27['cross_den']:+.4f} OK "
      f"fifth_den={_fifth32['cal']}@{_fifth32['cost']:.4f}:{_fifth32['base']} "
      f"gap0_pp={_fifth32['g0']:+.4f} cross={_fifth32['cross']:.4f} "
      f"flip7={int(_fifth32['flip7'])} OK", flush=True)
print('DENRANK5932 abs_gap0_asc=' + ','.join(
    f"{i+1}:{r['cal']}@{r['cost']:.4f}:{r['base']}:"
    f"{'flip' if r['flip7'] else 'nonflip'}:gap0_pp={r['g0']:+.2f}:"
    f"cross={r['cross']:.4f}" for i, r in enumerate(_byden17)), flush=True)

_dfifth32 = _detail5917(_fifth32)
_cells32 = (('min_den', _min17, _dmin17), ('second_den', _sec17, _dsec17),
            ('third_den', _third22, _dthird22),
            ('fourth_den', _fourth27, _dfourth27),
            ('fifth_den', _fifth32, _dfifth32))
for _lab, _r, _d in _cells32:
    _st0, _st7 = _d['st0'], _d['st7']
    # internal consistency asserts
    assert abs(sum(float(v) for v in _st0['share']) - 1.0) < 1e-9
    assert abs(sum(_d['dshare_pp'])) < 1e-6
    assert abs((_r['cross_s0'] + _r['cross_s6']) - _r['cross']) < 1e-9
    assert abs((_r['cross_num'] + _r['cross_den']) - _r['cross']) < 1e-9
    assert abs(sum(_d['sub'].values()) - _r['cross']) < 1e-9
    print(f"CELL5932 {_lab} caliber={_r['cal']} cost={_r['cost']:.5f} "
          f"base={_r['base']} flip7={int(_r['flip7'])} "
          f"rank_cross={_r['rank_cross']}/12 cross={_r['cross']:.4f} "
          f"amp_per_pp={_d['amp']:.4f} | den_gap0_pp={_r['g0']:+.4f} "
          f"share0={float(_st0['share'][0]):.4f} "
          f"share6={float(_st0['share'][6]):.4f} "
          f"share0_plus6={float(_st0['share'][0]+_st0['share'][6]):.4f} "
          f"share_rest6slots={1-float(_st0['share'][0])-float(_st0['share'][6]):.4f} "
          f"abs_gap_over_share06sum_pct={abs(_r['g0'])/((float(_st0['share'][0])+float(_st0['share'][6]))*100)*100:.2f} "
          f"hv0={float(_st0['hv'][0]):.6f} hv6={float(_st0['hv'][6]):.6f} "
          f"hv0_minus_hv6={float(_st0['hv'][0]-_st0['hv'][6]):+.6f} "
          f"hv0_over_hv6={float(_st0['hv'][0]/_st0['hv'][6]):.4f} "
          f"hv_total={_st0['hv_total']:.6f} "
          f"dev0={float(_st0['dev'][0]):+.4f} dev6={float(_st0['dev'][6]):+.4f} "
          f"absdev0_over_absdev6={abs(float(_st0['dev'][0]))/abs(float(_st0['dev'][6])):.4f} "
          f"lp0={float(_st0['lp'][0]):+.4f} lp6={float(_st0['lp'][6]):+.4f} "
          f"lp7={float(_st0['lp'][7]):+.4f}->{float(_st7['lp'][7]):+.4f} "
          f"dlp7={_d['dlp7']:+.4f} slotmean={_st0['slotmean']:+.4f}->"
          f"{_st7['slotmean']:+.4f} order={_st0['order']}->{_st7['order']} "
          f"term={_st0['term']:.4f}->{_st7['term']:.4f}", flush=True)
    print(f"VEC5932 {_lab} share_vec=" +
          '/'.join(f"{float(v):.4f}" for v in _st0['share']) +
          " share7_vec=" +
          '/'.join(f"{float(v):.4f}" for v in _st7['share']) +
          " dshare_pp_vec=" +
          '/'.join(f"{v:+.2f}" for v in _d['dshare_pp']) +
          " hv_vec=" +
          '/'.join(f"{float(v):.6f}" for v in _st0['hv']) +
          " dhv_vec=" +
          '/'.join(f"{v:+.6f}" for v in _d['dhv']) +
          " dev_vec=" +
          '/'.join(f"{float(v):+.4f}" for v in _st0['dev']) +
          " dev7_vec=" +
          '/'.join(f"{float(v):+.4f}" for v in _st7['dev']) +
          " lp_vec=" +
          '/'.join(f"{float(v):+.4f}" for v in _st0['lp']), flush=True)
    print(f"CHAN5932 {_lab} num_neg_dgap7_pp={-_r['dgap7']:+.4f} "
          f"abs_num_pp={abs(_r['dgap7']):.4f} excess_pp={_r['excess']:+.4f} "
          f"gap7_pp={_r['g7']:+.4f} dshare0_pp={_r['ds0']:+.4f} "
          f"dshare6_pp={_r['ds6']:+.4f} "
          f"num_chan_share0_pp={-_r['ds0']:+.4f} "
          f"num_chan_share6_pp={_r['ds6']:+.4f} "
          f"s0_num_pp={_r['dec7'][0][0]:+.4f} s0_den_pp={_r['dec7'][0][1]:+.4f} "
          f"s6_num_pp={_r['dec7'][6][0]:+.4f} s6_den_pp={_r['dec7'][6][1]:+.4f} "
          f"dhv_total_7={_r['dhv7']:+.6f} "
          f"hv_total7={_st7['hv_total']:.6f} | "
          f"cross_share0={_r['cross_s0']:+.4f} "
          f"({_r['cross_s0']/_r['cross']*100:.2f}pct_of_cross) "
          f"cross_share6={_r['cross_s6']:+.4f} "
          f"({_r['cross_s6']/_r['cross']*100:.2f}pct_of_cross) "
          f"cross_hvnum={_r['cross_num']:+.4f} "
          f"({_r['cross_num']/_r['cross']*100:.2f}pct_of_cross) "
          f"cross_hvden={_r['cross_den']:+.4f} "
          f"({_r['cross_den']/_r['cross']*100:.2f}pct_of_cross) | "
          f"sub_s0_num={_d['sub']['s0_num']:+.4f} "
          f"sub_s0_den={_d['sub']['s0_den']:+.4f} "
          f"sub_s6_num={_d['sub']['s6_num']:+.4f} "
          f"sub_s6_den={_d['sub']['s6_den']:+.4f} "
          f"sub_pct=" + '/'.join(
              f"{_d['sub'][k]/_r['cross']*100:+.2f}"
              for k in ('s0_num', 's0_den', 's6_num', 's6_den')),
          flush=True)

for _lab, _r, _d in _cells32[:4]:
    _num_r = abs(_fifth32['dgap7']) / abs(_r['dgap7'])
    _den_inv_r = abs(_r['g0']) / abs(_fifth32['g0'])
    _cross_r = _fifth32['cross'] / _r['cross']
    assert abs(_num_r * _den_inv_r - _cross_r) < 1e-9
    _ln_c = _math5932.log(_cross_r)
    _ln_n = _math5932.log(_num_r)
    _ln_d = _math5932.log(_den_inv_r)
    assert abs(_ln_n + _ln_d - _ln_c) < 1e-12
    _cross_fifth_at_rden = abs(_fifth32['dgap7']) / abs(_r['g0'])
    _cross_r_at_fifthden = abs(_r['dgap7']) / abs(_fifth32['g0'])
    print(f"CMP5932 fifth_vs_{_lab} cross_ratio={_cross_r:.4f} "
          f"= num_abs_ratio={_num_r:.4f} x den_inv_ratio={_den_inv_r:.4f} "
          f"log_cross={_ln_c:+.4f} log_num={_ln_n:+.4f} "
          f"({_ln_n/_ln_c*100:.2f}pct) log_den={_ln_d:+.4f} "
          f"({_ln_d/_ln_c*100:.2f}pct) "
          f"amp_ratio_fifth_over_{_lab}={_dfifth32['amp']/_d['amp']:.4f} "
          f"abs_den_diff_pp_fifth_minus_{_lab}="
          f"{abs(_fifth32['g0'])-abs(_r['g0']):+.4f} "
          f"abs_num_diff_pp={abs(_fifth32['dgap7'])-abs(_r['dgap7']):+.4f} "
          f"cross_diff={_fifth32['cross']-_r['cross']:+.4f} "
          f"arith_cross_fifth_num_at_{_lab}_den={_cross_fifth_at_rden:.4f} "
          f"arith_cross_{_lab}_num_at_fifth_den={_cross_r_at_fifthden:.4f}",
          flush=True)
    for _key in ('ds0', 'ds6', 'cross_s0', 'cross_s6', 'cross_num',
                 'cross_den', 'excess', 'g7'):
        _a, _b = _fifth32[_key], _r[_key]
        print(f"CMPCHAN5932 fifth_vs_{_lab} {_key} fifth={_a:+.4f} "
              f"{_lab}={_b:+.4f} diff_fifth_minus_{_lab}={_a-_b:+.4f} "
              f"ratio_fifth_over_{_lab}={_a/_b:+.4f}", flush=True)
    for _key in ('s0_num', 's0_den', 's6_num', 's6_den'):
        _a, _b = _dfifth32['sub'][_key], _d['sub'][_key]
        print(f"CMPSUB5932 fifth_vs_{_lab} {_key} fifth={_a:+.4f} "
              f"{_lab}={_b:+.4f} diff_fifth_minus_{_lab}={_a-_b:+.4f} "
              f"ratio_fifth_over_{_lab}={_a/_b:+.4f}", flush=True)
    _pp32 = {'s0_num_pp': (_fifth32['dec7'][0][0], _r['dec7'][0][0]),
             's0_den_pp': (_fifth32['dec7'][0][1], _r['dec7'][0][1]),
             's6_num_pp': (_fifth32['dec7'][6][0], _r['dec7'][6][0]),
             's6_den_pp': (_fifth32['dec7'][6][1], _r['dec7'][6][1])}
    for _key, (_a, _b) in _pp32.items():
        print(f"CMPPP5932 fifth_vs_{_lab} {_key} fifth={_a:+.4f} "
              f"{_lab}={_b:+.4f} diff_fifth_minus_{_lab}={_a-_b:+.4f} "
              f"ratio_fifth_over_{_lab}={_a/_b:+.4f}", flush=True)

print('NOTE5932 ex-post accounting only: fifth-smallest-|gap0| flip cell '
      'composition vs smallest/second/third/fourth is arithmetic on 5 of 12 '
      'cells from 2 tables; cross magnitude is small-denominator '
      'amplification, NOT a threshold/filter/signal; denominator-swap '
      'numbers are pure arithmetic, not counterfactuals; NOT tradable, no '
      'rule derived; engine not rerun, fork chain not re-walked; mainboard '
      'equal-weight, drawdown/weekly-t/random-pctile, rolling OOS not '
      'rerun unverified; amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5932 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5932')

# ================= D5937 sixth-smallest-denominator flip cell composition ===
# Ex-post accounting only, reuses _rows5912/_byden17/_detail5917 and
# _min17/_sec17/_third22/_fourth27/_fifth32 details verbatim, no new
# sampling/params/thresholds. Focus: sixth (last) smallest |denominator|
# |gap0| flip cell per-channel composition vs first five cells.
# Report only, no filter.
import math as _math5937
print('SECTION5937 sixth-smallest-denominator flip cell per-channel '
      'composition vs smallest/second/third/fourth/fifth cells (EX-POST, '
      'report only no filter)', flush=True)

# assert reproduce 5932 key numbers (first five cells, esp. fifth)
assert abs(_min17['g0'] - (-0.4388)) < 5e-5 and abs(_min17['cross'] - 20.2472) < 5e-5
assert (_min17['cal'], _min17['cost'], _min17['base']) == ('B', 0.0025, 'G9')
assert abs(_sec17['g0'] - (-2.1886)) < 5e-5 and abs(_sec17['cross'] - 3.9332) < 5e-5
assert (_sec17['cal'], _sec17['cost'], _sec17['base']) == ('A', 0.0025, 'G9')
assert abs(_third22['g0'] - 3.6412) < 5e-5 and abs(_third22['cross'] - 2.2786) < 5e-5
assert (_third22['cal'], _third22['cost'], _third22['base']) == ('A', 0.01, 'G21')
assert abs(_fourth27['g0'] - 6.3612) < 5e-5 and abs(_fourth27['cross'] - 1.4076) < 5e-5
assert (_fourth27['cal'], _fourth27['cost'], _fourth27['base']) == ('B', 0.01, 'G21')
assert abs(_fifth32['g0'] - (-7.1992)) < 5e-5, _fifth32['g0']
assert abs(_fifth32['cross'] - 1.4402) < 5e-5, _fifth32['cross']
assert (_fifth32['cal'], _fifth32['cost'], _fifth32['base']) == ('B', 0.005, 'G9')
assert abs(_fifth32['cross_s0'] - 0.7336) < 5e-5
assert abs(_fifth32['cross_s6'] - 0.7067) < 5e-5
assert abs(_fifth32['cross_num'] - 1.4447) < 5e-5
assert abs(_fifth32['cross_den'] - (-0.0045)) < 5e-5
# sixth cell identity from ranking: 12-cell |gap0| #6 = flip-6 #6 (last flip)
_sixth37 = _byden17[5]
_byden_flip37 = sorted((r for r in _rows5912 if r['flip7']),
                       key=lambda r: abs(r['g0']))
assert len(_byden17) == 12 and len(_byden_flip37) == 6
assert _byden_flip37[5] is _sixth37
assert _sixth37['flip7']
assert not _byden17[6]['flip7']  # seventh is first non-flip: sixth is last flip
assert (_sixth37['cal'], _sixth37['cost'], _sixth37['base']) == ('A', 0.005, 'G9'), \
    (_sixth37['cal'], _sixth37['cost'], _sixth37['base'])
assert abs(_sixth37['g0'] - (-9.02)) < 0.01, _sixth37['g0']
assert abs(_sixth37['cross'] - 1.0883) < 5e-5, _sixth37['cross']
print(f"ASSERT5937 reproduce 5932 fifth_den=B@0.0050:G9 "
      f"gap0_pp={_fifth32['g0']:+.4f} cross={_fifth32['cross']:.4f} "
      f"cross_s0={_fifth32['cross_s0']:+.4f} cross_s6={_fifth32['cross_s6']:+.4f} "
      f"cross_num={_fifth32['cross_num']:+.4f} cross_den={_fifth32['cross_den']:+.4f} OK "
      f"sixth_den={_sixth37['cal']}@{_sixth37['cost']:.4f}:{_sixth37['base']} "
      f"gap0_pp={_sixth37['g0']:+.4f} cross={_sixth37['cross']:.4f} "
      f"flip7={int(_sixth37['flip7'])} last_flip OK", flush=True)
print('DENRANK5937 abs_gap0_asc=' + ','.join(
    f"{i+1}:{r['cal']}@{r['cost']:.4f}:{r['base']}:"
    f"{'flip' if r['flip7'] else 'nonflip'}:gap0_pp={r['g0']:+.2f}:"
    f"cross={r['cross']:.4f}" for i, r in enumerate(_byden17)), flush=True)

_dsixth37 = _detail5917(_sixth37)
_cells37 = (('min_den', _min17, _dmin17), ('second_den', _sec17, _dsec17),
            ('third_den', _third22, _dthird22),
            ('fourth_den', _fourth27, _dfourth27),
            ('fifth_den', _fifth32, _dfifth32),
            ('sixth_den', _sixth37, _dsixth37))
for _lab, _r, _d in _cells37:
    _st0, _st7 = _d['st0'], _d['st7']
    assert abs(sum(float(v) for v in _st0['share']) - 1.0) < 1e-9
    assert abs(sum(_d['dshare_pp'])) < 1e-6
    assert abs((_r['cross_s0'] + _r['cross_s6']) - _r['cross']) < 1e-9
    assert abs((_r['cross_num'] + _r['cross_den']) - _r['cross']) < 1e-9
    assert abs(sum(_d['sub'].values()) - _r['cross']) < 1e-9
    print(f"CELL5937 {_lab} caliber={_r['cal']} cost={_r['cost']:.5f} "
          f"base={_r['base']} flip7={int(_r['flip7'])} "
          f"rank_cross={_r['rank_cross']}/12 cross={_r['cross']:.4f} "
          f"amp_per_pp={_d['amp']:.4f} | den_gap0_pp={_r['g0']:+.4f} "
          f"share0={float(_st0['share'][0]):.4f} "
          f"share6={float(_st0['share'][6]):.4f} "
          f"share0_plus6={float(_st0['share'][0]+_st0['share'][6]):.4f} "
          f"share_rest6slots={1-float(_st0['share'][0])-float(_st0['share'][6]):.4f} "
          f"abs_gap_over_share06sum_pct={abs(_r['g0'])/((float(_st0['share'][0])+float(_st0['share'][6]))*100)*100:.2f} "
          f"hv0={float(_st0['hv'][0]):.6f} hv6={float(_st0['hv'][6]):.6f} "
          f"hv0_minus_hv6={float(_st0['hv'][0]-_st0['hv'][6]):+.6f} "
          f"hv0_over_hv6={float(_st0['hv'][0]/_st0['hv'][6]):.4f} "
          f"hv_total={_st0['hv_total']:.6f} "
          f"dev0={float(_st0['dev'][0]):+.4f} dev6={float(_st0['dev'][6]):+.4f} "
          f"absdev0_over_absdev6={abs(float(_st0['dev'][0]))/abs(float(_st0['dev'][6])):.4f} "
          f"lp0={float(_st0['lp'][0]):+.4f} lp6={float(_st0['lp'][6]):+.4f} "
          f"lp7={float(_st0['lp'][7]):+.4f}->{float(_st7['lp'][7]):+.4f} "
          f"dlp7={_d['dlp7']:+.4f} slotmean={_st0['slotmean']:+.4f}->"
          f"{_st7['slotmean']:+.4f} order={_st0['order']}->{_st7['order']} "
          f"term={_st0['term']:.4f}->{_st7['term']:.4f}", flush=True)
    print(f"VEC5937 {_lab} share_vec=" +
          '/'.join(f"{float(v):.4f}" for v in _st0['share']) +
          " share7_vec=" +
          '/'.join(f"{float(v):.4f}" for v in _st7['share']) +
          " dshare_pp_vec=" +
          '/'.join(f"{v:+.2f}" for v in _d['dshare_pp']) +
          " hv_vec=" +
          '/'.join(f"{float(v):.6f}" for v in _st0['hv']) +
          " dhv_vec=" +
          '/'.join(f"{v:+.6f}" for v in _d['dhv']) +
          " dev_vec=" +
          '/'.join(f"{float(v):+.4f}" for v in _st0['dev']) +
          " dev7_vec=" +
          '/'.join(f"{float(v):+.4f}" for v in _st7['dev']) +
          " lp_vec=" +
          '/'.join(f"{float(v):+.4f}" for v in _st0['lp']), flush=True)
    print(f"CHAN5937 {_lab} num_neg_dgap7_pp={-_r['dgap7']:+.4f} "
          f"abs_num_pp={abs(_r['dgap7']):.4f} excess_pp={_r['excess']:+.4f} "
          f"gap7_pp={_r['g7']:+.4f} dshare0_pp={_r['ds0']:+.4f} "
          f"dshare6_pp={_r['ds6']:+.4f} "
          f"num_chan_share0_pp={-_r['ds0']:+.4f} "
          f"num_chan_share6_pp={_r['ds6']:+.4f} "
          f"s0_num_pp={_r['dec7'][0][0]:+.4f} s0_den_pp={_r['dec7'][0][1]:+.4f} "
          f"s6_num_pp={_r['dec7'][6][0]:+.4f} s6_den_pp={_r['dec7'][6][1]:+.4f} "
          f"dhv_total_7={_r['dhv7']:+.6f} "
          f"hv_total7={_st7['hv_total']:.6f} | "
          f"cross_share0={_r['cross_s0']:+.4f} "
          f"({_r['cross_s0']/_r['cross']*100:.2f}pct_of_cross) "
          f"cross_share6={_r['cross_s6']:+.4f} "
          f"({_r['cross_s6']/_r['cross']*100:.2f}pct_of_cross) "
          f"cross_hvnum={_r['cross_num']:+.4f} "
          f"({_r['cross_num']/_r['cross']*100:.2f}pct_of_cross) "
          f"cross_hvden={_r['cross_den']:+.4f} "
          f"({_r['cross_den']/_r['cross']*100:.2f}pct_of_cross) | "
          f"sub_s0_num={_d['sub']['s0_num']:+.4f} "
          f"sub_s0_den={_d['sub']['s0_den']:+.4f} "
          f"sub_s6_num={_d['sub']['s6_num']:+.4f} "
          f"sub_s6_den={_d['sub']['s6_den']:+.4f} "
          f"sub_pct=" + '/'.join(
              f"{_d['sub'][k]/_r['cross']*100:+.2f}"
              for k in ('s0_num', 's0_den', 's6_num', 's6_den')),
          flush=True)

for _lab, _r, _d in _cells37[:5]:
    _num_r = abs(_sixth37['dgap7']) / abs(_r['dgap7'])
    _den_inv_r = abs(_r['g0']) / abs(_sixth37['g0'])
    _cross_r = _sixth37['cross'] / _r['cross']
    assert abs(_num_r * _den_inv_r - _cross_r) < 1e-9
    _ln_c = _math5937.log(_cross_r)
    _ln_n = _math5937.log(_num_r)
    _ln_d = _math5937.log(_den_inv_r)
    assert abs(_ln_n + _ln_d - _ln_c) < 1e-12
    _cross_sixth_at_rden = abs(_sixth37['dgap7']) / abs(_r['g0'])
    _cross_r_at_sixthden = abs(_r['dgap7']) / abs(_sixth37['g0'])
    print(f"CMP5937 sixth_vs_{_lab} cross_ratio={_cross_r:.4f} "
          f"= num_abs_ratio={_num_r:.4f} x den_inv_ratio={_den_inv_r:.4f} "
          f"log_cross={_ln_c:+.4f} log_num={_ln_n:+.4f} "
          f"({_ln_n/_ln_c*100:.2f}pct) log_den={_ln_d:+.4f} "
          f"({_ln_d/_ln_c*100:.2f}pct) "
          f"amp_ratio_sixth_over_{_lab}={_dsixth37['amp']/_d['amp']:.4f} "
          f"abs_den_diff_pp_sixth_minus_{_lab}="
          f"{abs(_sixth37['g0'])-abs(_r['g0']):+.4f} "
          f"abs_num_diff_pp={abs(_sixth37['dgap7'])-abs(_r['dgap7']):+.4f} "
          f"cross_diff={_sixth37['cross']-_r['cross']:+.4f} "
          f"arith_cross_sixth_num_at_{_lab}_den={_cross_sixth_at_rden:.4f} "
          f"arith_cross_{_lab}_num_at_sixth_den={_cross_r_at_sixthden:.4f}",
          flush=True)
    for _key in ('ds0', 'ds6', 'cross_s0', 'cross_s6', 'cross_num',
                 'cross_den', 'excess', 'g7'):
        _a, _b = _sixth37[_key], _r[_key]
        print(f"CMPCHAN5937 sixth_vs_{_lab} {_key} sixth={_a:+.4f} "
              f"{_lab}={_b:+.4f} diff_sixth_minus_{_lab}={_a-_b:+.4f} "
              f"ratio_sixth_over_{_lab}={_a/_b:+.4f}", flush=True)
    for _key in ('s0_num', 's0_den', 's6_num', 's6_den'):
        _a, _b = _dsixth37['sub'][_key], _d['sub'][_key]
        print(f"CMPSUB5937 sixth_vs_{_lab} {_key} sixth={_a:+.4f} "
              f"{_lab}={_b:+.4f} diff_sixth_minus_{_lab}={_a-_b:+.4f} "
              f"ratio_sixth_over_{_lab}={_a/_b:+.4f}", flush=True)
    _pp37 = {'s0_num_pp': (_sixth37['dec7'][0][0], _r['dec7'][0][0]),
             's0_den_pp': (_sixth37['dec7'][0][1], _r['dec7'][0][1]),
             's6_num_pp': (_sixth37['dec7'][6][0], _r['dec7'][6][0]),
             's6_den_pp': (_sixth37['dec7'][6][1], _r['dec7'][6][1])}
    for _key, (_a, _b) in _pp37.items():
        print(f"CMPPP5937 sixth_vs_{_lab} {_key} sixth={_a:+.4f} "
              f"{_lab}={_b:+.4f} diff_sixth_minus_{_lab}={_a-_b:+.4f} "
              f"ratio_sixth_over_{_lab}={_a/_b:+.4f}", flush=True)

print('NOTE5937 ex-post accounting only: sixth-smallest-|gap0| (last) flip '
      'cell composition vs smallest/second/third/fourth/fifth is arithmetic '
      'on 6 of 12 cells from 2 tables; cross magnitude is small-denominator '
      'amplification, NOT a threshold/filter/signal; denominator-swap '
      'numbers are pure arithmetic, not counterfactuals; NOT tradable, no '
      'rule derived; engine not rerun, fork chain not re-walked; mainboard '
      'equal-weight, drawdown/weekly-t/random-pctile, rolling OOS not '
      'rerun unverified; amount approx 100*Cf*V unverified')
print(f'ELAPSED_SEC_5937 {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5937')
