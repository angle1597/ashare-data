#!/usr/bin/env python3
"""5772 joint-constraint random control: 5765 322-trade pool, same holdings/turnover random 1000 reps (5755 caliber). Engine/pool verbatim 5765 head. Main terminal: joint close arm total cost 1.0% A=100wan r=2% (slip as cost, 5765 L4) med 1.0177; sensitivity cost 0.5% med 1.0970. Random arms: A fixed median schedule, B 30-schedule mixture; pools: broad main-board (5755) and joint-eligible (elig+mcap q20+amt20>=5000w). Percentile only, formal_pass=0."""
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

def maxdd(eq): return float(np.min(eq/np.maximum.accumulate(eq)-1))
def last_idx(year): return max(t for t in range(s,e+1) if yrs[t]<=year)-s
def stats(label,cands,cost=0.005,A_wan=None,r=None,slip_open=None,yearly=False):
    terms=[];dds=[];ntr=[];trunc=[];invf=[];eqs=[];trs=[]
    for sd in range(30):
        eq,tr=run_joint(sd,cands,cost,A_wan,r,slip_open)
        terms.append(eq[-1]);dds.append(maxdd(eq));ntr.append(len(tr));eqs.append(eq);trs.append(tr)
        fr=np.array([x[4] for x in tr]) if tr else np.array([1.0])
        trunc.append(float(np.mean(fr<1-1e-12))); invf.append(float(np.mean(fr)))
    terms=np.array(terms); ms=int(np.argsort(terms)[15])
    wk={}
    for en,i,fac,ex,f in trs[ms]:
        y,w,_=dt.date.fromisoformat(days[en]).isocalendar(); wk[(y,w)]=wk.get((y,w),0.0)+math.log(fac) if fac>0 else wk.get((y,w),0.0)
    x=np.array(list(wk.values()))
    wt=float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
    i23=last_idx(2023)
    seg1=float(np.median([eq[i23] for eq in eqs])); seg2=float(np.median([eq[-1]/eq[i23] for eq in eqs]))
    print(f'STAT {label} pool_n={pool_count(cands)} entry_days={len(cands)} cost={cost:.4f} '
          f'A_wan={A_wan} r={r} slip_open={slip_open} term_med={np.median(terms):.4f} '
          f'p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} trades_med={np.median(ntr):.0f} '
          f'dd_med={np.median(dds):.4f} trunc_share_med={np.median(trunc):.4f} invested_frac_med={np.median(invf):.4f} '
          f'seg21-23={seg1:.4f} seg24-26={seg2:.4f} weeks={len(x)} weekly_t={wt:.2f} median_seed={ms}',flush=True)
    if yearly:
        bounds=[(2021,None,last_idx(2021))]+[(y,last_idx(y-1),last_idx(y)) for y in range(2022,2027)]
        ys=[]
        for y,a,b in bounds:
            vals=[eq[b]/(eq[a] if a is not None else 1.0) for eq in eqs]
            ys.append(f'{y}:{np.median(vals):.4f}')
        print(f'YEARLY {label} '+' '.join(ys),flush=True)
    return float(np.median(terms))


# ================= 5772 random control =================
assert pool_count(cands_joint)==322 and len(cands_joint)==197, (pool_count(cands_joint), len(cands_joint))
print(f'JOINT pool_n=322 entry_days={len(cands_joint)}',flush=True)
# anchors (5765 L2/L4)
j05=stats('JOINT_cost0.5_A100_r2',cands_joint,0.005,100.0,0.02,yearly=True); assert abs(j05-1.0970)<5e-5
j10=stats('JOINT_close_totalcost1.0_A100_r2',cands_joint,0.01,100.0,0.02,yearly=True); assert abs(j10-1.0177)<5e-5
print('ASSERT joint anchors 1.0970/1.0177 reproduce 5765 OK',flush=True)

def run_joint_slot(seed,cands,cost,A_wan=100.0,r=0.02):
    """run_joint verbatim + slot id + open-at-end marking (5755 style). frac must be 1 (A100 r2 trunc=0 in 5765)."""
    rng=np.random.default_rng(seed); K,Hd=8,10; A=A_wan*1e4
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    frac=np.ones(K); eq=np.zeros(e-s+1); trades=[]
    for t in range(s,e+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e):
                fac_inv=P_coarse[t,i]/P_coarse[ent[j],i]-cost; f=frac[j]; fac_eff=(1-f)+f*fac_inv
                cap[j]*=fac_eff; trades.append((int(ent[j]),int(i),float(fac_eff),int(t),int(j),False,float(f))); hold[j]=-1; frac[j]=1.0
        if t<e and t in cands:
            free=[j for j in range(K) if hold[j]<0]; held=set(h for h in hold if h>=0)
            cl=[i for i in cands[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
                    slot=A*cap[j]; frac[j]=min(1.0,r*100.0*AMT[t,i]/slot) if slot>0 else 0.0
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*((1-frac[j])+frac[j]*P_coarse[t,hold[j]]/P_coarse[ent[j],hold[j]])
        eq[t-s]=v.sum()
    for j in range(K):
        if hold[j]>=0:
            f=frac[j]; fac_eff=(1-f)+f*float(P_coarse[e,hold[j]]/P_coarse[ent[j],hold[j]])
            trades.append((int(ent[j]),int(hold[j]),float(fac_eff),int(e),int(j),True,float(f)))
    return eq,trades

scheds={}; terms10={}; terms05={}
for cost,store in ((0.01,terms10),(0.005,terms05)):
    for sd in range(30):
        eq,tr=run_joint_slot(sd,cands_joint,cost)
        eq2,tr2=run_joint(sd,cands_joint,cost,100.0,0.02)
        assert np.allclose(eq,eq2)
        store[sd]=float(eq[-1])
        if cost==0.01: scheds[sd]=tr
        assert all(abs(x[6]-1.0)<1e-12 for x in tr), 'capacity frac<1 at A100 r2'
        # slot-compounding identity
        sp=np.array([np.prod([x[2] for x in tr if x[4]==jj]) if any(x[4]==jj for x in tr) else 1.0 for jj in range(8)])
        assert abs(sp.mean()-eq[-1])<1e-9
med10=float(np.median(list(terms10.values()))); med05=float(np.median(list(terms05.values())))
ms=int(np.argsort([terms10[i] for i in range(30)])[15])
print(f'STRAT joint close totalcost1.0 med30={med10:.4f} p10={np.percentile(list(terms10.values()),10):.4f} p90={np.percentile(list(terms10.values()),90):.4f} median_seed={ms} median_seed_term={terms10[ms]:.4f}',flush=True)
print(f'STRAT joint cost0.5 med30={med05:.4f} median_seed_term05={terms05[ms]:.4f}',flush=True)
for sd in (ms,):
    tr=scheds[sd]
    print(f"SCHED median_seed={sd} trades={len(tr)} entry_days={len(set(x[0] for x in tr))} slot_trades={[sum(1 for x in tr if x[4]==jj) for jj in range(8)]} open_at_end={sum(1 for x in tr if x[5])} first_entry={days[min(x[0] for x in tr)]} last_entry={days[max(x[0] for x in tr)]}",flush=True)
ntr=np.array([len(scheds[i]) for i in range(30)],float)
print(f'HOLD_TURN 30sched trades min={ntr.min():.0f} med={np.median(ntr):.0f} max={ntr.max():.0f} entry_days_med={np.median([len(set(x[0] for x in scheds[i])) for i in range(30)]):.0f}',flush=True)
# daily holdings median sched
tr=scheds[ms]; dh=np.zeros(e-s+1,int)
for en,i,fac,ex,j,o,f in tr: dh[en-s:max(ex-s,en-s+1)]+=1
print(f"HOLD_TURN median_sched daily_hold_mean={dh.mean():.3f} max={dh.max()} hold_ge1_share={(dh>=1).mean():.4f} entries_per_year={len(tr)/((e-s+1)/252):.1f}",flush=True)

sellable=traded & ~dnS
next_sell=np.full((T+1,N),e+1,dtype=int)
for t in range(T-1,-1,-1): next_sell[t]=np.where(sellable[t],t,next_sell[t+1])

def pool_mask(t,kind):
    if kind=='broad':  # 5755 main pool
        return main & traded[t] & (ISST[t]<0.5) & (Cf[t]>=3) & ~luS[t]
    if kind=='joint_elig':  # elig + mcap>entry q20 + amt20(t-1)>=5000w, not sealed
        return elig_base[t] & ~luS[t] & np.isfinite(MCAP[t]) & (MCAP[t]>thr_entry_q20[t]) & (100.0*amt20[t-1]>=5e7)
    raise ValueError(kind)

def run_random_sched(tr,reps,seed,kind):
    """5755 seed logic: single rng, entry-day order, vectorized draws, same-day dedup whole-row resample.
    Returns gross ratio matrix -> terminals at cost 1.0% and 0.5% (open-at-end no cost)."""
    rng=np.random.default_rng(seed)
    trade_slot=np.array([x[4] for x in tr]); trade_open=np.array([x[5] for x in tr])
    cols_by_day={}
    for c,x in enumerate(tr): cols_by_day.setdefault(x[0],[]).append(c)
    gross=np.empty((reps,len(tr))); pool_sizes=[]
    for t in sorted(cols_by_day):
        cols=cols_by_day[t]; k=len(cols)
        pool=np.where(pool_mask(t,kind))[0]; pool_sizes.append(len(pool))
        assert len(pool)>=k, (t,len(pool),k)
        idx=rng.integers(0,len(pool),size=(reps,k))
        if k>1:
            for _ in range(100):
                srt=np.sort(idx,axis=1); badrows=np.where((srt[:,1:]==srt[:,:-1]).any(axis=1))[0]
                if len(badrows)==0: break
                idx[badrows]=rng.integers(0,len(pool),size=(len(badrows),k))
            else: raise RuntimeError('dedup not converged')
        picks=pool[idx]
        ex=np.minimum(next_sell[min(t+10,e+1),picks],e)
        gross[:,cols]=P_coarse[ex,picks]/P_coarse[t,picks]
    out={}
    for cost in (0.01,0.005):
        fac=gross-cost
        if trade_open.any(): fac[:,trade_open]=gross[:,trade_open]
        assert np.all(fac>0)
        logfac=np.log(fac); term=np.zeros(reps)
        for jj in range(8):
            m=trade_slot==jj
            term+=0.125*(np.exp(logfac[:,m].sum(axis=1)) if m.any() else 1.0)
        out[cost]=term
    return out,pool_sizes

def pct_report(name,rand,strat):
    rand=np.asarray(rand,float)
    if np.isscalar(strat): n_ge=int((rand>=strat).sum()); ss=f"{strat:.4f}"
    else: n_ge=int((rand>=np.asarray(strat)).sum()); ss="paired"
    n=len(rand); pctile=(n-n_ge)/n*100; p_raw=n_ge/n; p_adj=(n_ge+1)/(n+1)
    se_pp=math.sqrt(p_adj*(1-p_adj)/n)*100
    from math import comb,log
    def cdf_le(k,n,p):
        if p<=0: return 1.0
        if p>=1: return 0.0 if k<n else 1.0
        ts=[log(comb(n,i))+i*log(p)+(n-i)*log(1-p) for i in range(k+1)]; mx=max(ts)
        return math.exp(mx)*sum(math.exp(x-mx) for x in ts)
    if n_ge==0: p_lo=0.0
    else:
        lo,hi=0.0,1.0
        for _ in range(50):
            mid=(lo+hi)/2
            if cdf_le(n_ge-1,n,mid)>0.975: lo=mid
            else: hi=mid
        p_lo=(lo+hi)/2
    lo,hi=0.0,1.0
    for _ in range(50):
        mid=(lo+hi)/2
        if cdf_le(n_ge,n,mid)>0.025: lo=mid
        else: hi=mid
    p_hi=(lo+hi)/2; half=n//2
    if np.isscalar(strat): ph=[float((rand[:half]<strat).mean()*100),float((rand[half:]<strat).mean()*100)]
    else:
        st=np.asarray(strat); ph=[float((rand[:half]<st[:half]).mean()*100),float((rand[half:]<st[half:]).mean()*100)]
    print(f"PCT {name} strat={ss} rand_med={np.median(rand):.4f} p10={np.percentile(rand,10):.4f} p90={np.percentile(rand,90):.4f} p99={np.percentile(rand,99):.4f} max={rand.max():.4f} n_ge={n_ge}/{n} pctile={pctile:.2f} p_raw={p_raw:.5f} p_adj={p_adj:.5f} mc_se_pp={se_pp:.3f} cp95_p=[{p_lo:.5f},{p_hi:.5f}] pctile_halves={ph[0]:.2f}/{ph[1]:.2f}",flush=True)

REPS=1000
for kind,seedA,seedB in (('broad',57720101,57720102),('joint_elig',57720201,57720202)):
    out,ps=run_random_sched(scheds[ms],REPS,seedA,kind)
    print(f"RAND A_fixed_median_{kind} reps={REPS} seed={seedA} pool_size_med={np.median(ps):.0f} min={min(ps)} max={max(ps)} term_med_cost1.0={np.median(out[0.01]):.4f} term_med_cost0.5={np.median(out[0.005]):.4f}",flush=True)
    pct_report(f"A_{kind}_cost1.0_vs_med30",out[0.01],med10)
    pct_report(f"A_{kind}_cost1.0_vs_medianseed",out[0.01],terms10[ms])
    pct_report(f"A_{kind}_cost0.5_vs_med30",out[0.005],med05)
    alloc=np.random.default_rng(seedB).integers(0,30,size=REPS); counts=np.bincount(alloc,minlength=30)
    print(f"ALLOC B_{kind} seed={seedB} counts_min={counts.min()} counts_med={np.median(counts):.0f} counts_max={counts.max()}",flush=True)
    tb={0.01:np.empty(REPS),0.005:np.empty(REPS)}; ps_all=[]
    for sd in range(30):
        pos=np.where(alloc==sd)[0]
        if len(pos)==0: continue
        o,ps2=run_random_sched(scheds[sd],len(pos),57721000+sd+(0 if kind=='broad' else 1000),kind)
        for c in tb: tb[c][pos]=o[c]
        ps_all+=ps2
    print(f"RAND B_mixture_{kind} reps={REPS} pool_size_med={np.median(ps_all):.0f} term_med_cost1.0={np.median(tb[0.01]):.4f} term_med_cost0.5={np.median(tb[0.005]):.4f}",flush=True)
    pct_report(f"B_{kind}_cost1.0_vs_med30",tb[0.01],med10)
    pct_report(f"B_{kind}_cost1.0_vs_paired",tb[0.01],np.array([terms10[i] for i in alloc]))
    pct_report(f"B_{kind}_cost0.5_vs_med30",tb[0.005],med05)
    pct_report(f"B_{kind}_cost0.5_vs_paired",tb[0.005],np.array([terms05[i] for i in alloc]))
print("NOTE percentile only; raw p not multiple-testing corrected here; background 62 Bonferroni p=1 (4019, not recomputed); random pool includes 62/joint candidates themselves (5755 caliber); within-322-pool-per-day random not run (pool ~1.6/day, dedup/schedule infeasible as placebo)")
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5772')
