#!/usr/bin/env python3
"""5604 62入场滑点敏感性:次日开盘+0%/+0.5%/+1%/+2%买入终值变化+开盘涨停封死买不进笔数。
复用5592前~140行62冻结引擎(SHA门/2021-01-04..2026-11-30/8槽/爆发>20不进槽/持10日顺延离场/30种子),
不改冻结信号/候选池/槽位逻辑。口径变更明示:原引擎信号日次日收盘买,本项开盘臂改次日开盘价*(1+滑点)买
(另加0.5%成本,fac=P_coarse[离场]/P_coarse[入场]*Cf[入场]/(O[入场]*(1+滑点))-0.005),离场仍计划日(入场+10)
收盘、跌停封死/停牌顺延至样本末。开盘+0%臂为桥梁:与基线2.7307之差是开/收盘价基差,不是滑点差;
滑点差只看开盘各臂对开盘+0%。候选池逐字保留(含入场日收盘涨停封死剔除,该信息开盘时不可知,
且同日离场槽位同日开盘再入场时序不严格可执行),故开盘臂是价格敏感性诊断、非可执行开盘策略。
开盘涨停封死近似定义:入场日有交易且O有限>0、开盘涨幅 O/Cf[前一交易日]-1>=9.5%、且O>=Hf*0.999(开=高近似,
镜像冻结luS的Cf>=Hf*0.999);剔除臂把此类候选从池中删除后同引擎重跑(槽位由其余候选补/空置)。
formal_pass=0,只审计不改冻结、不立过滤、不报过线。"""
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
def weekly_t(trades):
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    if len(x) < 3 or x.std(ddof=1) == 0: return len(x), float('nan')
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

# ================= 5604: entry slippage sensitivity (open-buy arms) =================
from collections import Counter
assert pool_count(cands_base) == 6258, pool_count(cands_base)

# open-sealed approximation + pool diagnostics
Cf_prev = np.vstack([Cf[:1], Cf[:-1]])
open_gain = np.where(np.isfinite(O) & (O > 0), O / Cf_prev - 1, np.nan)
open_sealed = traded & np.isfinite(O) & (O > 0) & (open_gain >= 0.095) & (O >= Hf * 0.999)
open_limit_any = traded & np.isfinite(O) & (O > 0) & (open_gain >= 0.095)
open_eq_high = traded & np.isfinite(O) & (O > 0) & (O >= Hf * 0.999)

pool_ev = [(t, int(i)) for t in sorted(cands_base) for i in cands_base[t]]
sealed_ev = [(t, i) for t, i in pool_ev if open_sealed[t, i]]
cands_excl = {}
for t, ii in cands_base.items():
    jj = np.array([int(i) for i in ii if not open_sealed[t, int(i)]], dtype=int)
    if len(jj):
        cands_excl[t] = jj
n_pool, n_sealed = len(pool_ev), len(sealed_ev)
o_bad = [(t, i) for t, i in pool_ev if not (np.isfinite(O[t, i]) and O[t, i] > 0)]
h_nan = [(t, i) for t, i in pool_ev if not np.isfinite(H[t, i])]
print(f'POOL baseline={n_pool} open_sealed={n_sealed} share={n_sealed/n_pool:.4%} '
      f'open_limit_any={sum(bool(open_limit_any[t,i]) for t,i in pool_ev)} '
      f'open_eq_high={sum(bool(open_eq_high[t,i]) for t,i in pool_ev)} '
      f'pool_excl_sealed={pool_count(cands_excl)} O_invalid={len(o_bad)} H_nan={len(h_nan)}', flush=True)
print(f'SEALED_BY_YEAR {dict(sorted(Counter(int(yrs[t]) for t,i in sealed_ev).items()))} '
      f'symbols={len(set(syms[i] for t,i in sealed_ev))}', flush=True)
for t, i in sealed_ev:
    ex = exit62(t, i)
    print(f'SEALED_EV {syms[i]} entry={days[t]} prev_close={Cf[t-1,i]:.4f} open={O[t,i]:.4f} '
          f'high={Hf[t,i]:.4f} close={Cf[t,i]:.4f} open_gain={open_gain[t,i]:+.4f} '
          f'close_gain={R[t,i]:+.4f} exit={days[ex]} hold={ex-t}', flush=True)
cands_noseal = cand_lists62(mask_base, elig_base, sealed_excl=False)
noseal_ev = [(t, int(i)) for t in sorted(cands_noseal) for i in cands_noseal[t]]
noseal_sealed = [(t, i) for t, i in noseal_ev if open_sealed[t, i]]
print(f'POOL_NO_CLOSESEAL_EXCL n={len(noseal_ev)} open_sealed={len(noseal_sealed)} '
      f'share={len(noseal_sealed)/len(noseal_ev):.4%} removed_by_close_sealed_excl={len(noseal_ev)-n_pool} '
      f'open_sealed_removed={len(noseal_sealed)-n_sealed}', flush=True)
gaps = np.array([O[t, i] / Cf[t, i] - 1 for t, i in pool_ev])          # open vs entry close
cgaps = np.array([Cf[t, i] / O[t, i] - 1 for t, i in pool_ev])         # entry close vs open
og = np.array([open_gain[t, i] for t, i in pool_ev])                   # open vs prev close
for nm, x in [('open_vs_entryclose', gaps), ('entryclose_vs_open', cgaps), ('open_vs_prevclose', og)]:
    print(f'GAP pool {nm} mean={x.mean():+.4f} med={np.median(x):+.4f} p10={np.percentile(x,10):+.4f} '
          f'p90={np.percentile(x,90):+.4f} share_pos={np.mean(x>0):.2%} share_ge9.5pct={np.mean(x>=0.095):.4%}', flush=True)

def run_arm(seed, cands, cost, mode, slip):
    """Frozen slot/selection/exit logic verbatim; only entry price basis changes.
    mode='close': fac=P[ex]/P[en]-cost (baseline). mode='open': entry=O[en]*(1+slip),
    fac=P[ex]/P[en]*Cf[en]/(O[en]*(1+slip))-cost; mark-to-market uses same multiplier."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0 / K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    em = np.ones(K); eq = np.zeros(e - s + 1); trades = []
    for t in range(s, e + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                fac = P_coarse[t, i] / P_coarse[ent[j], i] * em[j] - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac), int(t))); hold[j] = -1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
                    em[j] = Cf[t, i] / (O[t, i] * (1 + slip)) if mode == 'open' else 1.0
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]] * em[j]
        eq[t - s] = v.sum()
    return eq, trades

ARMS5604 = [
    ('baseline_close', cands_base, 'close', 0.0),
    ('open_p0_bridge', cands_base, 'open', 0.0),
    ('open_p05', cands_base, 'open', 0.005),
    ('open_p1', cands_base, 'open', 0.01),
    ('open_p2', cands_base, 'open', 0.02),
    ('open_p0_excl_sealed', cands_excl, 'open', 0.0),
    ('open_p05_excl_sealed', cands_excl, 'open', 0.005),
]
res = {}
for label, cands, mode, slip in ARMS5604:
    costs = COSTS if label in ('baseline_close', 'open_p0_bridge') else (0.005,)
    terms_by, dds, ntrs, all_tr = {}, [], [], []
    for cost in costs:
        terms = []
        for sd in range(30):
            eq, trades = run_arm(sd, cands, cost, mode, slip); terms.append(eq[-1])
            if cost == 0.005:
                dds.append(float(np.min(eq / np.maximum.accumulate(eq) - 1)))
                ntrs.append(len(trades)); all_tr.append(trades)
        terms_by[cost] = np.array(terms)
    terms = terms_by[0.005]; ms = int(np.argsort(terms)[15])
    nw, wt = weekly_t([(en, fac) for en, i, fac, ex in all_tr[ms]])
    nets = np.array([fac - 1 for tr in all_tr for en, i, fac, ex in tr])
    meds = {c: float(np.median(terms_by[c])) for c in costs}
    seg = {}
    for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = [float(np.exp(sum(math.log(fac) / 8 for en, i, fac, ex in tr if cond(int(yrs[en])))))
                for tr in all_tr]
        seg[nm] = float(np.median(vals))
    yr = {}
    for y in range(2021, 2027):
        vals = [float(np.exp(sum(math.log(fac) / 8 for en, i, fac, ex in tr if int(yrs[en]) == y)))
                for tr in all_tr]
        yr[y] = float(np.median(vals))
    print(f'ARM {label} med@0.5%={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} '
          f'p90={np.percentile(terms,90):.4f} mean={terms.mean():.4f} min={terms.min():.4f} max={terms.max():.4f} '
          f'dd_med={np.median(dds):.4f} trades_med={np.median(ntrs):.0f} trades_mean={np.mean(ntrs):.2f} '
          f'weeks={nw} weekly_t={wt:.2f} net_mean_pooled={nets.mean():+.4f} win_pooled={np.mean(nets>0):.2%} '
          f'seg21-23={seg["21-23"]:.4f} seg24-26={seg["24-26"]:.4f}', flush=True)
    if len(costs) > 1:
        print(f'ARM {label} med@0.25%={meds[0.0025]:.4f} med@0.5%={meds[0.005]:.4f} med@1%={meds[0.01]:.4f}', flush=True)
    print(f'ARM {label} YEAR_SLOTLOG ' + ' '.join(f'{y}={yr[y]:.4f}' for y in yr), flush=True)
    res[label] = dict(terms=terms, terms_by=terms_by, all_tr=all_tr, dds=dds, ntrs=ntrs,
                      med=float(np.median(terms)), seg=seg, yr=yr, weeks=nw, wt=wt)

assert abs(res['baseline_close']['med'] - 2.7307) < 0.00005, res['baseline_close']['med']
print('ASSERT baseline_close med@0.5%=2.7307 OK', flush=True)
# paired-seed comparisons: slip arms share identical picks with bridge (only fac changes)
bridge = res['open_p0_bridge']
for label in ('baseline_close', 'open_p05', 'open_p1', 'open_p2', 'open_p0_excl_sealed', 'open_p05_excl_sealed'):
    t = res[label]['terms']; ratio = t / bridge['terms']
    print(f'PAIRED {label} vs open_p0_bridge med_ratio={np.median(ratio):.4f} '
          f'med_diff={np.median(t - bridge["terms"]):+.4f} share_below_bridge={np.mean(t < bridge["terms"]):.2%} '
          f'med_term={np.median(t):.4f} bridge_med={bridge["med"]:.4f}', flush=True)
for label in ('open_p05', 'open_p1', 'open_p2'):
    for sd in range(30):
        a = [(en, i, ex) for en, i, fac, ex in res[label]['all_tr'][sd]]
        b = [(en, i, ex) for en, i, fac, ex in bridge['all_tr'][sd]]
        assert a == b, (label, sd)
    assert np.all(res[label]['terms'] < bridge['terms'])
print('ASSERT slip arms picks identical to bridge, terminal strictly lower every seed OK', flush=True)
print(f'BRIDGE_VS_BASELINE open_p0_med={bridge["med"]:.4f} baseline_med={res["baseline_close"]["med"]:.4f} '
      f'ratio={bridge["med"]/res["baseline_close"]["med"]:.4f} '
      f'(price-basis gap open vs close, NOT slippage)', flush=True)
# sealed trades actually taken in bridge arm + exclusion refill
taken_sealed = [[(en, i, fac, ex) for en, i, fac, ex in tr if open_sealed[en, i]] for tr in bridge['all_tr']]
cnt = np.array([len(x) for x in taken_sealed], dtype=float)
distinct = sorted(set((en, i) for x in taken_sealed for en, i, fac, ex in x))
snets = np.array([fac - 1 for x in taken_sealed for en, i, fac, ex in x])
contrib = np.array([sum(math.log(fac) / 8 for en, i, fac, ex in x) for x in taken_sealed])
print(f'TAKEN_SEALED bridge cnt_mean={cnt.mean():.2f} cnt_med={np.median(cnt):.0f} cnt_min={cnt.min():.0f} '
      f'cnt_max={cnt.max():.0f} distinct_events={len(distinct)}/{n_sealed} '
      f'net_mean_pooled={snets.mean() if len(snets) else float("nan"):+.4f} '
      f'win_pooled={np.mean(snets>0) if len(snets) else float("nan"):.2%} '
      f'contrib_log_mean={contrib.mean():+.4f}', flush=True)
for en, i in distinct:
    print(f'TAKEN_SEALED_EV {syms[i]} entry={days[en]} open_gain={open_gain[en,i]:+.4f}', flush=True)
for label in ('open_p0_excl_sealed', 'open_p05_excl_sealed'):
    ref = bridge if label == 'open_p0_excl_sealed' else res['open_p05']
    ov = []
    for sd in range(30):
        a = set((en, i) for en, i, fac, ex in res[label]['all_tr'][sd])
        b = set((en, i) for en, i, fac, ex in ref['all_tr'][sd])
        ov.append(len(a & b) / max(len(b), 1))
    print(f'EXCL {label} trades_mean={np.mean(res[label]["ntrs"]):.2f} ref_trades_mean={np.mean(ref["ntrs"]):.2f} '
          f'pick_overlap_mean={np.mean(ov):.2%} med={res[label]["med"]:.4f} ref_med={ref["med"]:.4f} '
          f'med_ratio_vs_ref={np.median(res[label]["terms"]/ref["terms"]):.4f}', flush=True)
for label, cands, mode, slip in ARMS5604:
    print(f'SEED_TERMS {label} ' + ' '.join(f'{x:.4f}' for x in res[label]['terms']), flush=True)
for label in ('open_p0_excl_sealed', 'open_p05_excl_sealed'):
    ref = bridge if label == 'open_p0_excl_sealed' else res['open_p05']
    d = res[label]['terms'] - ref['terms']; r = res[label]['terms'] / ref['terms']
    print(f'EXCL_PAIRED {label} above={int(np.sum(d>1e-12))}/30 equal={int(np.sum(np.abs(d)<=1e-12))}/30 '
          f'below={int(np.sum(d<-1e-12))}/30 diff_med={np.median(d):+.4f} diff_mean={d.mean():+.4f} '
          f'ratio_p10={np.percentile(r,10):.4f} ratio_p90={np.percentile(r,90):.4f}', flush=True)
print(f'ELAPSED {time.time()-t0:.1f}s formal_pass=0 DONE', flush=True)
