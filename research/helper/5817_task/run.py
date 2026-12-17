"""5817 62原池分位成本档对照: 5812三档成本(0.25/0.5/1%)分位差与剔sh605058后分位差的来源分解。
复用5812 run.py逐字引擎/同种子随机1000次(B主臂为主),assert复现5812分位(broad67.80/joint70.30@1%等)
与5807剔票池分位(41.10/48.50,原池描述性67.10/67.10)。
分解1(成本): 同一批随机抽样(gross逐rep不变)下3x3反事实分位矩阵P(随机分布@成本c, 策略阈值@成本c'),
 逐档两路径+Shapley记账: 阈值(策略终值)移动 vs 随机分布移动; 附log终值逐档记账与有效成本暴露。
分解2(剔票): @1% B臂2x2x2反事实(成交表orig/池删 x 随机池含票/剔票 x 阈值1.0177/0.9544)同种子同抽样,
 两路径记账(经5812含票池池删描述性45.40/50.30、经5807剔票池原池描述性67.10) + 三因子Shapley
 (阈值/成交表/随机池剔票)。只报分位不立过滤,formal_pass=0。"""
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

print("NOTE decomposition accounting only (same seeds/draws, counterfactual cells are descriptive); "
      "percentile only, no filter; raw p not multiple-testing corrected; mainboard equal-weight "
      "and rolling OOS not rerun unverified; amount approx 100*Cf*V unverified")
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5817')
