#!/usr/bin/env python3
"""5615 62信号未来函数检查:逐字段可得日期审计。
引擎逐字复用5601_task/run.py前段(至cands_base/cands_np),不改规则;仅追加可得时点审计段。
信号日sig=t-1(mask),入场日t收盘买。assert复现基线终值中位@0.5%=2.7307。formal_pass=0,不报过线。"""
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

# ================= 5615 availability / lookahead audit (appended; engine above verbatim) =================
print(f"KEYS cache={sorted(d.files)} bs={sorted(bs.files)}", flush=True)
print("FIN_FIELDS_IN_62=none (engine loads only OCHLV + bs.isST; no eps/fin/pubDate/report-period field)", flush=True)
print(f"62 pool baseline={pool_count(cands_base)}", flush=True)
assert pool_count(cands_base) == 6258

# --- 1) window-endpoint identities: every derived field at row u uses source rows <= u ---
tt = 800
assert np.allclose(r20[tt], Cf[tt]/Cf[tt-20]-1, equal_nan=True)          # Cf[tt], Cf[tt-20]
assert np.allclose(amt20[tt], AMT[tt-19:tt+1].mean(0))                  # AMT[tt-19..tt], AMT=Cf*V if traded
assert np.allclose(hi60[tt], np.nanmax(Hf[tt-59:tt+1], 0), equal_nan=True)  # Hf[tt-59..tt]
assert np.allclose(off60[tt], Cf[tt]/hi60[tt]-1, equal_nan=True)
assert np.allclose(bad60[tt], bad[tt-60:tt+1].sum(0).astype(float))      # bad[tt-60..tt] (61d), bad[u]=|Cf[u]/Cf[u-1]-1|>0.25
assert np.allclose(nhist[tt]-nhist[tt-1], traded[tt].astype(float))      # cumsum traded[..tt]
print("WINDOW_ENDPOINTS r20=Cf[u]/Cf[u-20]-1 amt20=mean(AMT[u-19..u]) hi60=max(Hf[u-59..u]) "
      "off60=Cf[u]/hi60[u]-1 bad60=sum(bad[u-60..u]) nhist=cumsum(traded[..u]) ALL_END_AT_u", flush=True)

# --- 2) prefix-invariance (causality) test: truncating all source data after K must not change rows <K ---
def derive(C_, H_, L_, V_, ISST_):
    T_ = C_.shape[0]
    Cf_ = C_.copy()
    for t in range(1, T_):
        m = ~np.isfinite(Cf_[t]); Cf_[t, m] = Cf_[t-1, m]   # forward-fill only (past)
    R_ = np.zeros_like(Cf_); R_[1:] = Cf_[1:]/Cf_[:-1]-1; R_[~np.isfinite(R_)] = 0
    traded_ = np.isfinite(C_) & (np.nan_to_num(V_) > 0)
    bad_ = np.abs(R_) > 0.25
    Hf_ = np.where(np.isfinite(H_), H_, Cf_); Lf_ = np.where(np.isfinite(L_), L_, Cf_)
    luS_ = traded_ & (R_ >= 0.095) & (Cf_ >= Hf_*0.999)
    dnS_ = traded_ & (R_ <= -0.095) & (Cf_ <= Lf_*1.001)
    bad60_ = rsum(bad_, 61)
    AMT_ = np.where(traded_, Cf_*np.nan_to_num(V_), 0.0); amt20_ = rsum(AMT_, 20)/20
    r20_ = np.full_like(C_, np.nan); r20_[20:] = Cf_[20:]/Cf_[:-20]-1
    hi60_ = np.full_like(C_, np.nan); hi60_[59:] = np.nanmax(sw(Hf_, 60, axis=0), axis=2)
    off60_ = Cf_/hi60_-1; nhist_ = np.cumsum(traded_, 0)
    elig_ = main & traded_ & (nhist_ >= 120) & (Cf_ >= 3) & (ISST_ < 0.5) & (bad60_ == 0) \
        & np.isfinite(r20_) & np.isfinite(off60_) & (amt20_ > 0)
    def pct_(x, elig):  # same formula as engine pct, loop bound = truncated T_ (engine pct uses global T)
        P_ = np.full_like(x, np.nan)
        for t in range(T_):
            ii = np.where(elig[t])[0]
            if len(ii) < 300: continue
            o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
        return P_
    mask_ = elig_ & (pct_(r20_, elig_) > 0.6) & (pct_(amt20_, elig_) <= 0.2) & (pct_(off60_, elig_) <= 0.2)
    return dict(Cf=Cf_, R=R_, traded=traded_, Hf=Hf_, Lf=Lf_, luS=luS_, dnS=dnS_, bad60=bad60_,
                amt20=amt20_, r20=r20_, hi60=hi60_, off60=off60_, nhist=nhist_, elig_base=elig_, mask_base=mask_)

full = dict(Cf=Cf, R=R, traded=traded, Hf=Hf, Lf=Lf, luS=luS, dnS=dnS, bad60=bad60, amt20=amt20,
            r20=r20, hi60=hi60, off60=off60, nhist=nhist, elig_base=elig_base, mask_base=mask_base)
chk = derive(C, H, L, V, ISST)
for k, v in full.items():
    assert np.array_equal(np.nan_to_num(chk[k].astype(float), nan=-9e18),
                          np.nan_to_num(v.astype(float), nan=-9e18)), k
print("DERIVE_REPLICA_MATCHES_ENGINE=all_fields", flush=True)
for K in (700, 1100):
    tr_ = derive(C[:K], H[:K], L[:K], V[:K], ISST[:K])
    for k, v in full.items():
        assert np.array_equal(np.nan_to_num(tr_[k].astype(float), nan=-9e18),
                              np.nan_to_num(v[:K].astype(float), nan=-9e18)), (K, k)
    print(f"PREFIX_INVARIANCE K={K} date={days[K-1]} fields+elig+mask rows<K identical after truncating source at K: PASS", flush=True)

# --- 3) entry-day funnel: mask is t-1, but traded[t]/elig[t]/luS[t] re-filter at entry close t ---
n_mask = n_traded = n_elig = n_pool = n_burst_days = n_burst_mask = 0
fail = dict(Cf_lt3=0, ISST=0, bad60=0, bad_today=0, nhist=0, r20_nan=0, off60_nan=0, amt20=0, main=0)
for t in range(s, e):
    mp = mask_base[t-1]
    if int(mp.sum()) > 20:
        n_burst_days += 1; n_burst_mask += int(mp.sum()); continue
    n_mask += int(mp.sum())
    a = mp & traded[t]; n_traded += int(a.sum())
    b = a & elig_base[t]; n_elig += int(b.sum())
    c = b & ~luS[t]; n_pool += int(c.sum())
    f = a & ~elig_base[t]
    fail['Cf_lt3'] += int((f & (Cf[t] < 3)).sum())
    fail['ISST'] += int((f & (ISST[t] >= 0.5)).sum())
    fail['bad60'] += int((f & (bad60[t] > 0)).sum())
    fail['bad_today'] += int((f & bad[t]).sum())   # mask[t-1] already forced bad60[t-1]==0
    fail['nhist'] += int((f & (nhist[t] < 120)).sum())
    fail['r20_nan'] += int((f & ~np.isfinite(r20[t])).sum())
    fail['off60_nan'] += int((f & ~np.isfinite(off60[t])).sum())
    fail['amt20'] += int((f & (amt20[t] <= 0)).sum())
    fail['main'] += int((f & ~main).sum())
assert n_pool == 6258 == pool_count(cands_base)
print(f"FUNNEL nonburst mask[t-1]={n_mask} -> &traded[t]={n_traded} -> &elig[t]={n_elig} -> &~luS[t]={n_pool} "
      f"(luS_excluded={n_elig-n_pool}) burst_days_skipped={n_burst_days} mask_on_burst_days={n_burst_mask}", flush=True)
print(f"ELIG_T_FAIL_BREAKDOWN among mask[t-1]&traded[t] (overlaps possible): {fail} total_fail={n_traded-n_elig}", flush=True)
print(f"SAME_CLOSE_FILTER_REMOVED total={n_traded-n_pool} of mask[t-1]&traded[t]={n_traded} "
      f"({(n_traded-n_pool)/n_traded:.4%}); elig[t] part={n_traded-n_elig}, luS[t] part={n_elig-n_pool}", flush=True)

# --- 4) trades: entry/exit timing, forced sample-end exits, assert 2.7307 ---
terms = []; ntr = []; forced_e = []; deferred = []; exit_bad = 0; entry_luS = 0
for sd in range(30):
    eq, trades = run62(sd, cands_base, 0.005)
    terms.append(eq[-1]); ntr.append(len(trades))
    forced_e.append(sum(1 for en, i, fac, ex in trades if ex == e))
    deferred.append(sum(1 for en, i, fac, ex in trades if ex > en + 10))
    for en, i, fac, ex in trades:
        assert mask_base[en-1, i] and traded[en, i] and elig_base[en, i] and not luS[en, i]
        assert i in cands_base[en]
        entry_luS += int(luS[en, i])
        if ex < e:
            assert traded[ex, i] and not dnS[ex, i]
        elif not (traded[ex, i] and not dnS[ex, i]):
            exit_bad += 1   # forced exit at sample end e despite halt/dnS
med = float(np.median(terms))
print(f"TRADES seeds=30 cost=0.005 terminal_med={med:.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} "
      f"trades_med={np.median(ntr):.0f} entry_luS_trades={entry_luS}", flush=True)
print(f"EXIT deferred_beyond_entry+10 med={np.median(deferred):.0f}/seed forced_exit_at_e med={np.median(forced_e):.0f}/seed "
      f"forced_e_despite_halt_or_dnS_total30seeds={exit_bad}", flush=True)
assert abs(med - 2.7307) < 5e-5, med
print("ASSERT reproduce_5601_baseline_med@0.5%=2.7307 OK", flush=True)
print("LAG_SUMMARY mask/burst max_source_row=t-1 (available after t-1 close); traded[t]/elig[t]/luS[t] max_source_row=t; "
      "entry_price=P_coarse[t] (t close) lag=0; exit dnS/traded[ex] vs exit_price=P_coarse[ex] lag=0; "
      "no source row > decision row anywhere in engine", flush=True)
print(f"ELAPSED_SEC {time.time()-t0:.1f}", flush=True)
print("formal_pass=0")
print("DONE 5615")
