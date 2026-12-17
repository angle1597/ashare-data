"""5802 62单票sh605058剔除审计: (a)池删其全部4笔池事件重跑318笔篮子 (b)成交删仅删其成交笔(同种子同pick序列/槽位占用不变/该笔frac=0现金闲置/不补位)不重跑池。引擎/联合322逐字复用5797。只审计不立过滤不改冻结,formal_pass=0。"""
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



# ================= 5802 sh605058 deletion audit =================
# PREDEFINED: target = sh605058 (5797 top code by sum_net@1%, 4 pool events).
# (a) POOL_DEL: remove ALL its pool events from joint 322 -> 318, rerun 8-slot basket
#     (same-day substitutes may fill slots; RNG stream same seeds but picks may differ).
# (b) TRADE_DEL: pool/picks unchanged, no rerun of selection, no substitute: same seed
#     pick sequence and slot-occupancy timeline as ORIG (asserted), target trades get
#     frac=0 (cash idle in slot, fac_eff=1); later trades in same slot keep same code/
#     dates, capacity frac recomputed on the deleted-capital base. This deletes exactly
#     the target trades actually executed per seed (count reported, not assumed =4).
# Repeat/single = full-sample pool frequency >=2 / ==1 (descriptive, lookahead in label).
# Audit only, no filter, freeze unchanged, formal_pass=0.
import datetime as dt
from collections import Counter
assert n_base == 6258 and n_j == 322 and len(cands_joint) == 197
TARGET = syms.index('sh605058')
print(f'TARGET code=sh605058 idx={TARGET} POOL_DEL_remove_all_pool_events_rerun TRADE_DEL_same_picks_no_substitute_frac0_cash_idle', flush=True)
print('GROUP_DEF repeat_code_freq_ge2 single_code_freq_eq1 full_sample_label_descriptive_only_not_tradable', flush=True)

def maxdd(eq): return float(np.min(eq/np.maximum.accumulate(eq)-1))
def last_idx(year): return max(t for t in range(s, e+1) if yrs[t] <= year)-s

def events_of(cands):
    out = []
    for t in sorted(cands):
        for i in sorted(int(x) for x in cands[t]):
            u = exit62(t, i)
            out.append((t, i, float(P_coarse[u, i]/P_coarse[t, i]-1), u))
    return out

ev = events_of(cands_joint)
assert len(ev) == 322
cnt_code = Counter(i for _, i, _, _ in ev)
assert len(cnt_code) == 101 and cnt_code[TARGET] == 4
ev_tgt = [x for x in ev if x[1] == TARGET]
for t, i, g, u in ev_tgt:
    print(f'TARGET_EVENT entry={days[t]} exit={days[u]} gross={g:.6f} net10={g-0.01:.6f} net05={g-0.005:.6f} net025={g-0.0025:.6f}', flush=True)

cands_del = {}
for t, ii in cands_joint.items():
    keep = np.array([i for i in ii if int(i) != TARGET], dtype=int)
    if len(keep): cands_del[t] = keep
ev_del = events_of(cands_del)
cnt_del = Counter(i for _, i, _, _ in ev_del)
assert len(ev_del) == 318 and TARGET not in cnt_del
print(f'POOL_DEL pool_n={len(ev_del)} entry_days={len(cands_del)} distinct_codes={len(cnt_del)} removed_events={len(ev)-len(ev_del)}', flush=True)

def split_groups(events):
    c = Counter(i for _, i, _, _ in events)
    rep = {i for i, v in c.items() if v > 1}; sin = {i for i, v in c.items() if v == 1}
    return c, [x for x in events if x[1] in rep], [x for x in events if x[1] in sin]

def contrib(tag, events, total_events):
    g = np.array([x[2] for x in events], float); gt = np.array([x[2] for x in total_events], float)
    out = {}
    for cost in (0.0025, 0.005, 0.01):
        net = g - cost; nett = gt - cost; lg = np.log1p(net); lgt = np.log1p(nett)
        out[cost] = dict(n=len(events), codes=len(set(i for _, i, _, _ in events)),
                         mean=float(net.mean()), sum=float(net.sum()),
                         share=float(net.sum()/nett.sum()) if nett.sum() != 0 else float('nan'),
                         sum_log=float(lg.sum()))
        print(f'CONTRIB {tag} cost={cost:.4f} n={len(events)} codes={len(set(i for _,i,_,_ in events))} '
              f'mean_net={net.mean():.6f} median_net={np.median(net):.6f} win={np.mean(net>0):.4f} '
              f'sum_net={net.sum():.6f} sum_net_share_of_total={net.sum()/nett.sum() if nett.sum()!=0 else float("nan"):.4f} '
              f'sum_log={lg.sum():.6f} sum_log_share_of_total={lg.sum()/lgt.sum() if lgt.sum()!=0 else float("nan"):.4f} '
              f'p10_net={np.percentile(net,10):.6f} p90_net={np.percentile(net,90):.6f} sd={g.std(ddof=1) if len(g)>1 else float("nan"):.6f}', flush=True)
    wk = {}
    for t, i, gg, u in events:
        y, w, _ = dt.date.fromisoformat(days[t]).isocalendar()
        wk.setdefault((y, w), []).append(gg - 0.01)
    x = np.array([np.mean(v) for v in wk.values()], float)
    wt = float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else float('nan')
    print(f'POOLWEEK {tag} weeks={len(x)} weekmean_net10={x.mean():.6f} weekly_t={wt:.3f}', flush=True)
    for y in range(2021, 2027):
        gg = np.array([x_[2] for x_ in events if yrs[x_[0]] == y], float)
        print(f'POOL_YEAR {tag} year={y} n={len(gg)} mean_net10={(gg.mean()-0.01) if len(gg) else float("nan"):.6f} '
              f'sum_net10={(gg.sum()-0.01*len(gg)) if len(gg) else 0.0:.6f}', flush=True)
    for nm, cond in (('2021-23', lambda y: y <= 2023), ('2024-26', lambda y: y >= 2024)):
        gg = np.array([x_[2] for x_ in events if cond(yrs[x_[0]])], float)
        print(f'POOL_SEG {tag} seg={nm} n={len(gg)} mean_net10={(gg.mean()-0.01) if len(gg) else float("nan"):.6f} '
              f'sum_net10={(gg.sum()-0.01*len(gg)) if len(gg) else 0.0:.6f}', flush=True)
    return out

stats = {}
for label, events in (('BEFORE', ev), ('AFTER_POOLDEL', ev_del)):
    c, rep, sin = split_groups(events)
    print(f'JOINT_POOL {label} n={len(events)} entry_days={len(set(t for t,_,_,_ in events))} distinct_codes={len(c)} '
          f'repeat_codes={sum(1 for v in c.values() if v>1)} repeat_events={len(rep)} '
          f'single_codes={sum(1 for v in c.values() if v==1)} single_events={len(sin)} max_repeats={max(c.values())}', flush=True)
    stats[(label, 'ALL')] = contrib(f'{label}_ALL', events, events)
    stats[(label, 'REPEAT')] = contrib(f'{label}_REPEAT', rep, events)
    stats[(label, 'SINGLE')] = contrib(f'{label}_SINGLE', sin, events)
stats[('BEFORE', 'TARGET')] = contrib('BEFORE_TARGET_sh605058', ev_tgt, ev)

for grp in ('ALL', 'REPEAT', 'SINGLE'):
    for cost in (0.0025, 0.005, 0.01):
        b = stats[('BEFORE', grp)][cost]; a = stats[('AFTER_POOLDEL', grp)][cost]
        print(f'REPEAT_CHANGE {grp} cost={cost:.4f} n {b["n"]}->{a["n"]} codes {b["codes"]}->{a["codes"]} '
              f'mean_net {b["mean"]:.6f}->{a["mean"]:.6f} sum_net {b["sum"]:.6f}->{a["sum"]:.6f} '
              f'sum_share {b["share"]:.4f}->{a["share"]:.4f} sum_log {b["sum_log"]:.6f}->{a["sum_log"]:.6f}', flush=True)

# top-code ranking before/after @1%
for label, events in (('BEFORE', ev), ('AFTER_POOLDEL', ev_del)):
    c = Counter(i for _, i, _, _ in events); per = []
    for i, cc in c.items():
        gg = np.array([x[2] for x in events if x[1] == i], float); net = gg - 0.01
        per.append((i, cc, float(net.sum()), float(net.mean())))
    tot = sum(p[2] for p in per)
    print(f'PERCODE_TOTAL {label} sum_net10={tot:.6f} codes={len(per)}', flush=True)
    for rank, (i, cc, sn, mn) in enumerate(sorted(per, key=lambda p: -p[2])[:5], 1):
        print(f'TOPCODE {label} rank={rank} code={syms[i]} n={cc} sum_net10={sn:.6f} share_total={sn/tot:.4f} mean_net10={mn:.6f}', flush=True)
    for k in (1, 5, 10):
        top = sorted(per, key=lambda p: -p[2])[:k]
        print(f'CONC {label} top{k}_codes share_net10={sum(p[2] for p in top)/tot:.4f} top{k}_events={sum(p[1] for p in top)}', flush=True)

# ---- engine: 5797 run_cap (100wan, r=0.02) + optional zero-frac code ----
def run_cap(seed, cands, cost, zero_code=None):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    A = 100.0*1e4; r = 0.02
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    frac = np.ones(K); eq = np.zeros(e-s+1); trades = []; entry_cnt = Counter()
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                fac_inv = P_coarse[t, i]/P_coarse[ent[j], i] - cost
                f = frac[j]; fac_eff = (1-f) + f*fac_inv
                cap[j] *= fac_eff
                trades.append((int(ent[j]), int(i), float(fac_eff), int(t), float(f)))
                hold[j] = -1; frac[j] = 1.0
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
                    entry_cnt[int(i)] += 1
                    slot = A*cap[j]
                    frac[j] = 0.0 if (zero_code is not None and int(i) == zero_code) else \
                        (min(1.0, r*100.0*AMT[t, i]/slot) if slot > 0 else 0.0)
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = cap[j]*((1-frac[j]) + frac[j]*P_coarse[t, hold[j]]/P_coarse[ent[j], hold[j]])
        eq[t-s] = v.sum()
    return eq, trades, entry_cnt

eq_a, tr_a, _ = run_cap(0, cands_joint, 0.01)
eq_b, tr_b = run_joint(0, cands_joint, 0.01, 100.0, 0.02)
assert abs(eq_a[-1]-eq_b[-1]) < 1e-12 and len(tr_a) == len(tr_b)
print(f'ENGINE_CHECK run_cap_eq_run_joint term={eq_a[-1]:.6f} trades={len(tr_a)} OK', flush=True)

# TRADE_DEL pick-sequence identity + target traded count distribution (all seeds, cost 1%)
tgt_counts = []
for sd in range(30):
    _, tr_o, _ = run_cap(sd, cands_joint, 0.01)
    _, tr_d, _ = run_cap(sd, cands_joint, 0.01, zero_code=TARGET)
    assert [(a, b, d) for a, b, _, d, _ in tr_o] == [(a, b, d) for a, b, _, d, _ in tr_d]
    assert all(fac == 1.0 and f == 0.0 for _, i, fac, _, f in tr_d if i == TARGET)
    tgt_counts.append(sum(1 for _, i, _, _, _ in tr_o if i == TARGET))
print(f'TARGET_TRADED per_seed_counts={sorted(tgt_counts)} dist={dict(sorted(Counter(tgt_counts).items()))} '
      f'med={np.median(tgt_counts):.0f} min={min(tgt_counts)} max={max(tgt_counts)} pool_events=4 '
      f'pick_sequence_identical_all30seeds=OK', flush=True)
for sd in range(30):
    _, tr_o, _ = run_cap(sd, cands_joint, 0.01)
    tt = [(days[en], days[ex_], fac, f) for en, i, fac, ex_, f in tr_o if i == TARGET]
    print(f'TARGET_TRADED_SEED seed={sd} n={len(tt)} trades={tt}', flush=True)

def term_stats(tag, cands, pool_n, cost, zero_code=None):
    eqs, terms, dds, ntr, dcodes, tgt_n = [], [], [], [], [], []
    for sd in range(30):
        eq, tr, ec = run_cap(sd, cands, cost, zero_code)
        eqs.append(eq); terms.append(eq[-1]); dds.append(maxdd(eq)); ntr.append(len(tr))
        dcodes.append(len(ec)); tgt_n.append(sum(1 for _, i, _, _, _ in tr if i == TARGET))
    terms = np.array(terms); ms = int(np.argsort(terms)[15])
    eq_ms, tr_ms, ec_ms = run_cap(ms, cands, cost, zero_code)
    wk = {}
    for en, i, fac, ex_, f in tr_ms:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + (math.log(fac) if fac > 0 else 0.0)
    x = np.array(list(wk.values()))
    wt = float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else float('nan')
    i23 = last_idx(2023)
    yr = {}
    for y in range(2021, 2027):
        a = last_idx(y-1) if y > 2021 else None; b = last_idx(y)
        yr[y] = float(np.median([eq[b]/(eq[a] if a is not None else 1.0) for eq in eqs]))
    print(f'TERM {tag} pool_n={pool_n} entry_days={len(cands)} cost={cost:.4f} '
          f'term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} '
          f'trades_med={np.median(ntr):.0f} trades_min={min(ntr)} trades_max={max(ntr)} '
          f'distinct_traded_codes_med={np.median(dcodes):.0f} target_traded_med={np.median(tgt_n):.0f} '
          f'target_traded_min={min(tgt_n)} target_traded_max={max(tgt_n)} dd_med={np.median(dds):.4f} '
          f'seg21-23={np.median([eq[i23] for eq in eqs]):.4f} seg24-26={np.median([eq[-1]/eq[i23] for eq in eqs]):.4f} '
          f'weeks={len(x)} weekly_t={wt:.2f} median_seed={ms}', flush=True)
    print(f'TERM_YEAR {tag} cost={cost:.4f} ' + ' '.join(f'y{y}={yr[y]:.4f}' for y in range(2021, 2027)), flush=True)
    return float(np.median(terms)), ms, tr_ms

anchors = {0.0025: 1.1396, 0.005: 1.0970, 0.01: 1.0177}
arms = (('ORIG', cands_joint, 322, None),
        ('POOL_DEL', cands_del, 318, None),
        ('TRADE_DEL', cands_joint, 322, TARGET))
meds = {}
for tag, cands, pn, zc in arms:
    for cost in (0.0025, 0.005, 0.01):
        m, ms, tr_ms = term_stats(tag, cands, pn, cost, zc)
        meds[(tag, cost)] = m
        print(f'TERM_DIFF {tag}_minus_ORIGanchor cost={cost:.4f} med={m:.4f} anchor={anchors[cost]:.4f} diff={m-anchors[cost]:.4f}', flush=True)
        if tag == 'ORIG':
            assert abs(m - anchors[cost]) < 5e-5, (tag, cost, m)
        if cost == 0.01:
            # traded-layer repeat/single contribution, median seed @1%
            cbase = cnt_del if tag == 'POOL_DEL' else cnt_code
            for grp, cond in (('REPEAT', lambda i: cbase.get(i, 0) > 1),
                              ('SINGLE', lambda i: cbase.get(i, 0) == 1),
                              ('TARGET', lambda i: i == TARGET),
                              ('ALL', lambda i: True)):
                tt = [(en, i, fac) for en, i, fac, ex_, f in tr_ms if cond(i)]
                sl = sum(math.log(fac) for _, _, fac in tt if fac > 0)
                sn = sum(fac-1 for _, _, fac in tt)
                print(f'TRADED_CONTRIB {tag} median_seed={ms} {grp} n={len(tt)} codes={len(set(i for _,i,_ in tt))} '
                      f'sum_fac_minus1={sn:.6f} sum_log_fac={sl:.6f}', flush=True)
print('ASSERT orig anchors reproduce 5797: cost0.25=1.1396 cost0.5=1.0970 cost1.0=1.0177 OK', flush=True)
print('NOTE audit only; POOL_DEL reruns basket with substitutes, TRADE_DEL deletes executed target trades only '
      '(same picks, slot cash idle, no substitute, later frac on deleted base); repeat/single label full-sample '
      'descriptive lookahead not tradable; amount approx 100*Cf*V unverified; control group and rolling OOS '
      'not run unverified; no filter, freeze unchanged')
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5802')
