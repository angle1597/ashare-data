#!/usr/bin/env python3
"""5614 真实ST剔除审计:bs_aligned_v2 isST PIT逐日核对62候选信号日/入场日isST,查戴帽/摘帽边界泄漏。
引擎逐字复用5601_task/run.py前段(源自5592:62冻结规则/SHA门/窗口2021-01-04..2026-11-30/8槽/爆发日候选>20不进槽/信号次日收盘买持10日/顺延/30种子),不改规则;assert复现基线终值中位@0.5% 2.7307。
审计口径:候选= cands_base全部(entry t,sym i),信号日=t-1。疑似泄漏(严格)=信号日或入场日isST=1,或信号/入场日bs行缺失(amt与close_bs均非有限,isST为对齐时默认值False而非实测,见18w-work/03_align_bs.py同法对齐:np.zeros bool后按行填)。
戴帽/摘帽日=isST逐日翻转日(0->1/1->0);翻转两侧bs行均存在记verified,一侧缺失记coverage-gap(可能停牌默认False伪翻转)。
近边界观察(不算泄漏,单列):入场后<=10交易日内戴帽、摘帽后<=10日内入场、持有窗[入场,exit62]内任一日isST=1。
formal_pass=0,不报过线。"""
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

# ================= 5614 ST PIT audit (appended; engine above verbatim 5601) =================
amt_bs = bs['amt'].astype(float); close_bs = bs['close_bs'].astype(float)
bs_row = np.isfinite(amt_bs) | np.isfinite(close_bs)   # bs当日行存在代理
print(f'BS_COVERAGE isST_cells={int(isST.sum())} bs_row_frac={bs_row.mean():.4f} '
      f'isST_without_bs_row={int((isST & ~bs_row).sum())}', flush=True)

# --- assert reproduce baseline 2.7307 (30 seeds @0.5%) + collect executed trades
terms = []; executed = set(); n_trades = []; dds = []
for sd in range(30):
    eq, trades = run62(sd, cands_base, 0.005)
    terms.append(eq[-1]); n_trades.append(len(trades)); dds.append(float(np.min(eq/np.maximum.accumulate(eq)-1)))
    for en, i, fac, ex in trades: executed.add((en, i))
terms = np.array(terms)
print(f'BASELINE terminal_med@0.5%={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} '
      f'p90={np.percentile(terms,90):.4f} trades_med={np.median(n_trades):.0f} '
      f'dd_med={np.median(dds):.4f} executed_unique_entry_sym={len(executed)}', flush=True)
assert abs(float(np.median(terms)) - 2.7307) < 5e-5, np.median(terms)
print('ASSERT reproduce_5601_baseline_med@0.5%=2.7307 OK', flush=True)

# --- candidate list: (entry t, sym i), signal day = t-1
cands = [(t, int(i)) for t in sorted(cands_base) for i in cands_base[t]]
print(f'POOL candidates={len(cands)} symbols={len({i for _,i in cands})} entry_days={len(cands_base)}', flush=True)

def audit(pairs, label):
    sig_st = [(t,i) for t,i in pairs if isST[t-1,i]]
    ent_st = [(t,i) for t,i in pairs if isST[t,i]]
    sig_norow = [(t,i) for t,i in pairs if not bs_row[t-1,i]]
    ent_norow = [(t,i) for t,i in pairs if not bs_row[t,i]]
    flip_sig_ent = [(t,i) for t,i in pairs if isST[t-1,i] != isST[t,i]]
    leak = sorted(set(sig_st) | set(ent_st) | set(sig_norow) | set(ent_norow))
    print(f'AUDIT {label} n={len(pairs)} signal_isST={len(sig_st)} entry_isST={len(ent_st)} '
          f'signal_bs_row_missing={len(sig_norow)} entry_bs_row_missing={len(ent_norow)} '
          f'signal_entry_flip={len(flip_sig_ent)} suspected_leak_strict={len(leak)}', flush=True)
    for t,i in leak:
        print(f'  LEAK {label} sym={syms[i]} signal={days[t-1]} isST={int(isST[t-1,i])} bsrow={int(bs_row[t-1,i])} '
              f'entry={days[t]} isST={int(isST[t,i])} bsrow={int(bs_row[t,i])}', flush=True)
    return leak
leak_pool = audit(cands, 'pool')
leak_exec = audit(sorted(executed), 'executed_unique')

# --- ST transitions (cap/removal) for pool symbols, whole sample
pool_syms = sorted({i for _,i in cands})
caps = {}; rems = {}   # i -> list of (t, verified)
for i in pool_syms:
    d = np.diff(isST[:,i].astype(int))
    caps[i] = [(int(t+1), bool(bs_row[t,i] and bs_row[t+1,i])) for t in np.where(d==1)[0]]
    rems[i] = [(int(t+1), bool(bs_row[t,i] and bs_row[t+1,i])) for t in np.where(d==-1)[0]]
n_cap = sum(len(v) for v in caps.values()); n_rem = sum(len(v) for v in rems.values())
n_cap_v = sum(vv for v in caps.values() for _,vv in v); n_rem_v = sum(vv for v in rems.values() for _,vv in v)
print(f'TRANSITIONS pool_symbols={len(pool_syms)} cap_events={n_cap} (bs_verified={n_cap_v} coverage_gap={n_cap-n_cap_v}) '
      f'removal_events={n_rem} (bs_verified={n_rem_v} coverage_gap={n_rem-n_rem_v}) '
      f'symbols_ever_ST_in_sample={sum(1 for i in pool_syms if isST[:,i].any())}', flush=True)

# --- boundary watchlists (not leakage): proximity of entry to cap/removal, ST during holding
def nearest_after(events, t):   # first event day >= t -> gap in trading days
    g = [et-t for et,_ in events if et >= t]
    return min(g) if g else None
def nearest_before(events, t):  # last event day <= t -> gap
    g = [t-et for et,_ in events if et <= t]
    return min(g) if g else None
for K in (1,2,5,10):
    a = [(t,i) for t,i in cands if (g:=nearest_after(caps[i],t)) is not None and g<=K]
    b = [(t,i) for t,i in cands if (g:=nearest_before(rems[i],t)) is not None and g<=K]
    print(f'BOUNDARY entry_within_{K}d_before_cap={len(a)} entry_within_{K}d_after_removal={len(b)}', flush=True)
# entry next day becomes ST / holding-window ST (exit62 deferral exit)
nextday_cap = [(t,i) for t,i in cands if t+1<=e and isST[t+1,i]]
hold_st = []
for t,i in cands:
    ex = exit62(t,i)
    if isST[t:ex+1,i].any(): hold_st.append((t,i,ex))
print(f'BOUNDARY entry_nextday_isST={len(nextday_cap)} holding_window_any_isST={len(hold_st)}', flush=True)
for t,i in nextday_cap:
    print(f'  NEXTDAY_CAP sym={syms[i]} signal={days[t-1]} entry={days[t]} cap_day={days[t+1]}', flush=True)
for t,i,ex in hold_st:
    st_days = [days[u] for u in range(t,ex+1) if isST[u,i]]
    print(f'  HOLD_ST sym={syms[i]} entry={days[t]} exit={days[ex]} st_days={st_days[0]}..{st_days[-1]} n_st_days={len(st_days)}', flush=True)
# entry <=10d before cap / <=10d after removal: list each (watchlist)
for t,i in cands:
    g = nearest_after(caps[i],t)
    if g is not None and g<=10:
        print(f'  WATCH_CAP sym={syms[i]} entry={days[t]} cap_day={days[t+g]} gap_td={g}', flush=True)
for t,i in cands:
    g = nearest_before(rems[i],t)
    if g is not None and g<=10:
        print(f'  WATCH_REMOVAL sym={syms[i]} removal_day={days[t-g]} entry={days[t]} gap_td={g}', flush=True)

# --- counterfactual boundary proof: filter actually bites at signal->entry flip
# (a) signal-day mask pass but entry day isST=1 (excluded by elig[t] ST term; other elig terms may also fail)
a_all = []; a_only_st = []
for t in range(s, e):
    if int(mask_base[t-1].sum()) > 20: continue
    mm = mask_base[t-1] & traded[t] & ~luS[t] & isST[t]
    for i in np.where(mm)[0]:
        a_all.append((t,int(i)))
        # would elig[t] pass if only ST term removed?
        if main[i] and nhist[t,i]>=120 and Cf[t,i]>=3 and bad60[t,i]==0 and np.isfinite(r20[t,i]) and np.isfinite(off60[t,i]) and amt20[t,i]>0:
            a_only_st.append((t,int(i)))
print(f'COUNTERFACTUAL signal_mask_pass_entry_isST_excluded={len(a_all)} of_which_only_ST_term_blocks={len(a_only_st)}', flush=True)
for t,i in a_only_st:
    print(f'  EXCLUDED_BY_ST sym={syms[i]} signal={days[t-1]} isST={int(isST[t-1,i])} entry={days[t]} isST=1', flush=True)
# (b) signal day itself isST: mask requires elig[t-1] incl ST term, so count mask-without-ST-term passers on ST signal days
elig_nost = main & traded & (nhist>=120) & (Cf>=3) & (bad60==0) & np.isfinite(r20) & np.isfinite(off60) & (amt20>0)
mask_nost = make_mask(elig_nost)
b = int((mask_nost[s-1:e] & isST[s-1:e]).sum())
print(f'COUNTERFACTUAL signal_day_isST_would_pass_mask_without_ST_term={b} (all excluded by elig ST term)', flush=True)

print(f'SUMMARY suspected_leak_pool={len(leak_pool)}/{len(cands)} suspected_leak_executed_unique={len(leak_exec)}/{len(executed)} '
      f'entry_nextday_cap={len(nextday_cap)} holding_ST={len(hold_st)} excluded_by_ST_only={len(a_only_st)}', flush=True)

# --- extra: PIT-ness of isST itself + gaps + coverage-gap event + executed share of HOLD_ST
both = sum(1 for i in pool_syms if isST[:,i].any() and (~isST[:,i]).any())
print(f'PIT_CHECK pool_symbols_both_ST_and_nonST_days={both}/{len(pool_syms)} '
      f'(current-status snapshot would give 0 flips; observed caps={n_cap} removals={n_rem})', flush=True)
gaps_cap = sorted(g for t,i in cands if (g:=nearest_after(caps[i],t)) is not None)
gaps_rem = sorted(g for t,i in cands if (g:=nearest_before(rems[i],t)) is not None)
print(f'GAPS min_entry_to_next_cap_td={gaps_cap[0] if gaps_cap else None} min_removal_to_entry_td={gaps_rem[0] if gaps_rem else None} '
      f'candidates_with_prior_removal={len(gaps_rem)}', flush=True)
for i in pool_syms:
    for et,vv in rems[i]+caps[i]:
        if not vv: print(f'  COVERAGE_GAP_FLIP sym={syms[i]} flip_day={days[et]} isST_prev={int(isST[et-1,i])} isST={int(isST[et,i])} bsrow_prev={int(bs_row[et-1,i])} bsrow={int(bs_row[et,i])}', flush=True)
print(f'HOLD_ST executed_in_any_seed={sum(1 for t,i,ex in hold_st if (t,i) in executed)}/{len(hold_st)}', flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5614')
