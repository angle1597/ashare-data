#!/usr/bin/env python3
"""5603 62候选容量审计:复用5592前段冻结引擎(SHA门/窗口/8槽/30种子,基线臂),不改规则。实际成交笔入场日成交额AMT=Cf*V,V单位与5533八槽5%容量中位1289.2万对账;1%/5%参与率单票与八槽容量;10/50/100万总资金单票仓位(总/8)参与率分布与超1%/5%占比;平方根冲击模型系数为假设、未核实。formal_pass=0。"""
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

# ================= 5603 capacity audit (baseline arm only, rules unchanged) =================
cands_base = cand_lists62(mask_base, elig_base)
print(f'62 pool baseline={pool_count(cands_base)}', flush=True)
def weekly_t(trades):
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))
terms_by, all_tr, dds = {}, [], []
for cost in COSTS:
    terms = []
    for sd in range(30):
        eq, trades = run62(sd, cands_base, cost); terms.append(eq[-1])
        if cost == 0.005:
            dds.append(np.min(eq/np.maximum.accumulate(eq)-1)); all_tr.append(trades)
    terms_by[cost] = np.array(terms)
meds = {c: float(np.median(terms_by[c])) for c in COSTS}
ms = int(np.argsort(terms_by[0.005])[15]); nw, wt = weekly_t([(en, fac) for en, i, fac, ex in all_tr[ms]])
print(f'BASE med@0.25%={meds[0.0025]:.4f} med@0.5%={meds[0.005]:.4f} med@1%={meds[0.01]:.4f} '
      f'p10@0.5%={np.percentile(terms_by[0.005],10):.4f} p90@0.5%={np.percentile(terms_by[0.005],90):.4f} '
      f'dd_med={np.median(dds):.4f} trades_med={np.median([len(t) for t in all_tr]):.0f} weeks={nw} weekly_t={wt:.2f}', flush=True)
assert abs(meds[0.005] - 2.7307) < 0.00005
for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    vals = [float(np.prod([fac for en, i, fac, ex in tr if cond(int(yrs[en]))]) ** (1/8)) for tr in all_tr]
    print(f'SEG {nm} approx_slotlog_med={np.median(vals):.4f}', flush=True)
for y in range(2021, 2027):
    vals = [float(np.prod([fac for en, i, fac, ex in tr if int(yrs[en]) == y]) ** (1/8))
            if any(int(yrs[en]) == y for en, i, fac, ex in tr) else np.nan for tr in all_tr]
    cnt = np.mean([sum(1 for en, i, fac, ex in tr if int(yrs[en]) == y) for tr in all_tr])
    print(f'YEAR {y} trades_mean={cnt:.1f} approx_slotlog_med={np.nanmedian(vals):.4f}', flush=True)

# ---- V unit check ----
m_all = main[None, :] & traded
v_all = V[m_all]; amt_raw_all = (Cf*np.nan_to_num(V))[m_all]
frac = np.mean(np.abs(v_all - np.round(v_all)) > 1e-6)
print(f'VUNIT main_traded n={m_all.sum()} V_med={np.median(v_all):.1f} V_p10={np.percentile(v_all,10):.1f} '
      f'V_p90={np.percentile(v_all,90):.1f} V_noninteger_share={frac:.2%} '
      f'CfV_med_wan={np.median(amt_raw_all)/1e4:.2f} CfV_p10_wan={np.percentile(amt_raw_all,10)/1e4:.2f} '
      f'CfV_p90_wan={np.percentile(amt_raw_all,90)/1e4:.2f} '
      f'x100_med_wan={np.median(amt_raw_all)*100/1e4:.1f}', flush=True)

# ---- actual taken trades entry-day amount ----
# AMT engine = Cf*V. If V in lots (手=100 shares), yuan amount = 100*Cf*V; if V in shares, = Cf*V.
amt_entry_raw = np.array([AMT[en, i] for tr in all_tr for en, i, fac, ex in tr])  # pooled 30 seeds
amt_exit_raw = np.array([AMT[ex, i] for tr in all_tr for en, i, fac, ex in tr])
seed_med_raw = np.array([np.median([AMT[en, i] for en, i, fac, ex in tr]) for tr in all_tr])
print(f'TAKEN pooled_n={len(amt_entry_raw)} per_seed_n_med={np.median([len(t) for t in all_tr]):.0f} '
      f'entry_AMTraw_wan p10={np.percentile(amt_entry_raw,10)/1e4:.2f} p25={np.percentile(amt_entry_raw,25)/1e4:.2f} '
      f'med={np.median(amt_entry_raw)/1e4:.2f} p75={np.percentile(amt_entry_raw,75)/1e4:.2f} '
      f'p90={np.percentile(amt_entry_raw,90)/1e4:.2f} mean={amt_entry_raw.mean()/1e4:.2f} '
      f'seed_med_of_med_wan={np.median(seed_med_raw)/1e4:.2f}', flush=True)
print(f'EXIT_AMTraw_wan med={np.median(amt_exit_raw)/1e4:.2f} p10={np.percentile(amt_exit_raw,10)/1e4:.2f} '
      f'p90={np.percentile(amt_exit_raw,90)/1e4:.2f} exit/entry_med_ratio={np.median(amt_exit_raw/np.maximum(amt_entry_raw,1)):.3f}', flush=True)
# 5533 reconciliation: 8 slots x 5% x median entry amount, both scalings
for scale, nm in [(1, 'V=shares'), (100, 'V=lots_x100')]:
    cap8_5 = 8*0.05*np.median(amt_entry_raw)*scale/1e4
    cap8_5_seed = 8*0.05*np.median(seed_med_raw)*scale/1e4
    print(f'RECON5533 {nm} 8slot_5pct_cap_med_wan={cap8_5:.1f} seedmed_wan={cap8_5_seed:.1f} target=1289.2 ratio={cap8_5/1289.2:.4f}', flush=True)

# Adopt yuan amount under lots interpretation only if reconciliation supports it (checked in report);
# print both, headline uses x100.
for scale, nm in [(100, 'YUAN_x100'), (1, 'RAW_x1')]:
    amt = amt_entry_raw*scale
    for part in (0.01, 0.05):
        single = amt*part/1e4; tot8 = single*8
        print(f'CAP {nm} part={part:.0%} single_wan p10={np.percentile(single,10):.2f} med={np.median(single):.2f} '
              f'p90={np.percentile(single,90):.2f} | 8slot_wan p10={np.percentile(tot8,10):.1f} med={np.median(tot8):.1f} '
              f'p90={np.percentile(tot8,90):.1f}', flush=True)

amt_yuan = amt_entry_raw*100.0
for total in (100_000, 500_000, 1_000_000):
    pos = total/8; ratio = pos/amt_yuan
    print(f'FUND total_wan={total/1e4:.0f} pos_wan={pos/1e4:.2f} part_pct p10={np.percentile(ratio,10)*100:.3f} '
          f'med={np.median(ratio)*100:.3f} p75={np.percentile(ratio,75)*100:.3f} p90={np.percentile(ratio,90)*100:.3f} '
          f'p99={np.percentile(ratio,99)*100:.3f} max={ratio.max()*100:.3f} '
          f'gt1pct={np.mean(ratio>0.01):.2%} gt5pct={np.mean(ratio>0.05):.2%} gt10pct={np.mean(ratio>0.10):.2%}', flush=True)
    # sqrt impact: one-way = Y*sqrt(participation); Y is an ASSUMPTION, unverified
    for Y in (0.01, 0.02, 0.05):  # Y=k*sigma, sigma=2% assumed unverified, k=0.5/1.0/2.5
        imp = Y*np.sqrt(ratio)
        print(f'  IMPACT Y={Y:.2f} oneway_bps med={np.median(imp)*1e4:.1f} p75={np.percentile(imp,75)*1e4:.1f} '
              f'p90={np.percentile(imp,90)*1e4:.1f} p99={np.percentile(imp,99)*1e4:.1f} '
              f'roundtrip_med_bps={2*np.median(imp)*1e4:.1f} roundtrip_p90_bps={2*np.percentile(imp,90)*1e4:.1f} '
              f'share_roundtrip_gt50bps={np.mean(2*imp>0.005):.2%}', flush=True)
# yearly entry amount medians (yuan x100)
yrs_taken = np.array([int(yrs[en]) for tr in all_tr for en, i, fac, ex in tr])
for y in range(2021, 2027):
    a = amt_yuan[yrs_taken == y]
    if len(a): print(f'YEAR_AMT {y} n={len(a)} entry_amt_med_wan={np.median(a)/1e4:.1f} p10_wan={np.percentile(a,10)/1e4:.1f}', flush=True)
print(f'ELAPSED {time.time()-t0:.1f}s formal_pass=0 DONE', flush=True)
