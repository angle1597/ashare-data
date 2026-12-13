#!/usr/bin/env python3
"""HELPER 2038: feature window shifted -10d (episode-first minus 10 panel days).
Same episodes/features as 2033; features recomputed at t0-10 (20d window ending t0-10)
and compared chase vs hit, vs t0 distributions (2033 anchors). Descriptive only.
Descriptive only: no model, no threshold scan, no buy rule, no pass claim (292).
Definitions reused verbatim from 2024/2028:
 eligibility (signal day t): main-board v2 panel, point-in-time non-ST, close>=3,
   future10 finite, prior20 finite, feature-finite (cnt>=10, nret>=15);
 hit   = C[t+10]/C[t]-1 >= 0.50   (hindsight, 2024)
 chase = C[t]/C[t-10]-1 >= 0.50   (ex-ante knowable mirror, 2028)
 episode = consecutive panel-days same stock merged; features taken at episode
 first day t0, using t0 and earlier only (20d window t0-19..t0):
   mcap_proxy = median amt/(turn/100) (2007口径, approx, unverified, yi yuan)
   amt20      = median amt (yi yuan; raw amount proxy, unverified unit)
   turn20     = mean turn (% assumed, unverified)
   vol20      = std daily ret ddof=1; prior20 = C[t]/C[t-20]-1 (context only)
Comparison: chase-episode-first vs hit-episode-first distributions:
 p10/med/p90, std-diff (log10 for mcap/amt/turn), KS, share of chase inside
 hit p10-p90 band and vice versa (overlap description, not a classifier)."""
import numpy as np, os, warnings
warnings.filterwarnings('ignore')
from collections import Counter

BASE = os.path.expanduser("~/workspace/18w-work")
c = np.load(f"{BASE}/data/cache_full5_v2.npz"); C = c['C'].astype(float)
days = [str(d) for d in c['days']]; syms = c['syms']
b = np.load(f"{BASE}/bs_aligned_v2.npz"); isST = b['isST']; amt = b['amt'].astype(float)
t_ = np.load(f"{BASE}/turn_aligned_v2.npz"); turn = t_['turn'].astype(float)
assert (b['days'] == c['days']).all() and (t_['days'] == c['days']).all()
assert (b['syms'] == syms).all() and (t_['syms'] == syms).all()
T, N = C.shape
print(f"panel {days[0]}..{days[-1]} T={T} N={N}")

with np.errstate(invalid='ignore', divide='ignore'):
    mcap_daily = np.where((turn > 0) & np.isfinite(amt), amt / (turn / 100.0), np.nan)
    R = np.full_like(C, np.nan); R[1:] = C[1:] / C[:-1] - 1

feat = {}   # (t,j) -> (mcap_yi, amt_yi, turn20, vol20, prior20)
hit_pairs, chase_pairs, funnel = [], [], Counter()
for t in range(20, T - 10):
    lo = t - 19
    tw, mw, aw = turn[lo:t+1], mcap_daily[lo:t+1], amt[lo:t+1]
    cnt = np.sum(np.isfinite(tw) & np.isfinite(mw), axis=0)
    with np.errstate(invalid='ignore'):
        turn20 = np.nanmean(np.where(np.isfinite(tw), tw, np.nan), axis=0)
        mcap20 = np.nanmedian(mw, axis=0)
        amt20 = np.nanmedian(np.where(np.isfinite(aw), aw, np.nan), axis=0)
        vol20 = np.nanstd(R[lo:t+1], axis=0, ddof=1)
    nret = np.sum(np.isfinite(R[lo:t+1]), axis=0)
    prior20 = C[t] / C[t-20] - 1
    fut = C[t+10] / C[t] - 1
    prior10 = C[t] / C[t-10] - 1
    base = np.isfinite(C[t])
    funnel['finite_close'] += int(base.sum())
    funnel['nonST'] += int((base & ~isST[t]).sum())
    funnel['price>=3'] += int((base & ~isST[t] & (C[t] >= 3)).sum())
    elig = (base & ~isST[t] & (C[t] >= 3) & np.isfinite(fut) & np.isfinite(prior20)
            & np.isfinite(mcap20) & (mcap20 > 0) & np.isfinite(turn20) & (turn20 > 0)
            & np.isfinite(vol20) & np.isfinite(amt20) & (amt20 > 0)
            & (cnt >= 10) & (nret >= 15))
    funnel['eligible'] += int(elig.sum())
    for j in np.where(elig & (fut >= 0.50))[0]:
        hit_pairs.append((int(j), t))
    for j in np.where(elig & np.isfinite(prior10) & (prior10 >= 0.50))[0]:
        chase_pairs.append((int(j), t))
    for j in np.where(elig & ((fut >= 0.50) | (np.isfinite(prior10) & (prior10 >= 0.50))))[0]:
        feat[(t, int(j))] = (mcap20[j]/1e8, amt20[j]/1e8, turn20[j], vol20[j], prior20[j])

def episodes(pairs):
    eps = []
    for j, t in sorted(pairs):
        if eps and eps[-1][0] == j and eps[-1][1] + eps[-1][2] == t:
            eps[-1] = (j, eps[-1][1], eps[-1][2] + 1)
        else:
            eps.append((j, t, 1))
    return eps

hit_eps, chase_eps = episodes(hit_pairs), episodes(chase_pairs)
print(f"signal_days {days[20]}..{days[T-11]} funnel(stock-days) {dict(funnel)}")
print(f"hit_stock_days={len(hit_pairs)} hit_episodes={len(hit_eps)} "
      f"chase_stock_days={len(chase_pairs)} chase_episodes={len(chase_eps)}")
for nm, eps in [("hit", hit_eps), ("chase", chase_eps)]:
    lens = np.array([e[2] for e in eps])
    print(f"{nm} ep_len median={np.median(lens):.1f} p90={np.quantile(lens,.9):.1f} "
          f"max={lens.max()} len1_share={np.mean(lens==1)*100:.1f}% "
          f"unique_stocks={len(set(e[0] for e in eps))}")
    yr = Counter(days[e[1]][:4] for e in eps)
    print(f"{nm} episodes_by_year " + " ".join(f"{y}={yr[y]}" for y in sorted(yr)))

names = ['mcap_proxy_yi', 'amt20_yi', 'turn20_pct', 'vol20_std', 'prior20_ret']
H = np.array([feat[(t, j)] for j, t, _ in hit_eps])
K = np.array([feat[(t, j)] for j, t, _ in chase_eps])
hy = np.array([int(days[t][:4]) for _, t, _ in hit_eps])
ky = np.array([int(days[t][:4]) for _, t, _ in chase_eps])
# overlap of episode identity: same (stock,t0) in both? and chase t0 inside a hit ep?
hit_first = set((j, t) for j, t, _ in hit_eps); chase_first = set((j, t) for j, t, _ in chase_eps)
print(f"same_stock_t0_both={len(hit_first & chase_first)}")

def ks(a, b_):
    a, b_ = np.sort(a), np.sort(b_)
    grid = np.concatenate([a, b_])
    return float(np.max(np.abs(np.searchsorted(a, grid, 'right')/len(a)
                               - np.searchsorted(b_, grid, 'right')/len(b_))))

logf = {'mcap_proxy_yi', 'amt20_yi', 'turn20_pct'}
print("\nfeature | hit_ep1st p10/med/p90 | chase_ep1st p10/med/p90 | std_diff(chase-hit,transf) | KS | chase_in_hit_p10p90% | hit_in_chase_p10p90%")
for i, name in enumerate(names):
    h, k = H[:, i], K[:, i]
    hq, kq = np.quantile(h, [.1, .5, .9]), np.quantile(k, [.1, .5, .9])
    th, tk = (np.log10(h), np.log10(k)) if name in logf else (h, k)
    pooled = np.sqrt((th.var(ddof=1) + tk.var(ddof=1)) / 2)
    sd = (tk.mean() - th.mean()) / pooled
    print(f"{name} | {hq[0]:.4g}/{hq[1]:.4g}/{hq[2]:.4g} | {kq[0]:.4g}/{kq[1]:.4g}/{kq[2]:.4g} | "
          f"{sd:+.3f} | {ks(h, k):.3f} | {np.mean((k>=hq[0])&(k<=hq[2]))*100:.1f} | "
          f"{np.mean((h>=kq[0])&(h<=kq[2]))*100:.1f}")

print("\nsegment medians (episode-first):")
for lab, m_h, m_k in [("2021-23", (hy>=2021)&(hy<=2023), (ky>=2021)&(ky<=2023)),
                      ("2024-26", (hy>=2024)&(hy<=2026), (ky>=2024)&(ky<=2026))]:
    print(f"{lab} n_hit={int(m_h.sum())} n_chase={int(m_k.sum())} " + " ".join(
        f"{names[i]}:hit={np.median(H[m_h,i]):.4g},chase={np.median(K[m_k,i]):.4g}"
        for i in range(len(names))))
print("yearly medians mcap/turn/vol (hit|chase):")
for y in range(2020, 2027):
    mh, mk = hy == y, ky == y
    if mh.sum() and mk.sum():
        print(f"{y} n={int(mh.sum())}|{int(mk.sum())} " + " ".join(
            f"{names[i]}={np.median(H[mh,i]):.4g}|{np.median(K[mk,i]):.4g}" for i in (0, 2, 3)))

# ---------- 2038: features at t0-10 (same 20d definitions, window t0-29..t0-10) ----------
def feat_at(t,j):
    lo=t-19
    if lo<0: return None
    tw,mw,aw=turn[lo:t+1,j],mcap_daily[lo:t+1,j],amt[lo:t+1,j]
    cnt=np.sum(np.isfinite(tw)&np.isfinite(mw)); nret=np.sum(np.isfinite(R[lo:t+1,j]))
    with np.errstate(invalid='ignore'):
        turn20=np.nanmean(np.where(np.isfinite(tw),tw,np.nan))
        mcap20=np.nanmedian(mw); amt20=np.nanmedian(np.where(np.isfinite(aw),aw,np.nan))
        vol20=np.nanstd(R[lo:t+1,j],ddof=1)
    prior20=C[t,j]/C[t-20,j]-1 if t>=20 else np.nan
    v=np.array([mcap20/1e8,amt20/1e8,turn20,vol20,prior20])
    if not(np.isfinite(v).all() and v[0]>0 and v[1]>0 and v[2]>0 and cnt>=10 and nret>=15): return None
    return v
def shifted(eps):
    rows=[]; keep=[]
    for j,t,_ in eps:
        v=feat_at(t-10,j)
        if v is not None: rows.append(v); keep.append((j,t))
    return np.array(rows),keep
Hm,hk=shifted(hit_eps); Km,kk=shifted(chase_eps)
print(f"\nshifted t0-10: hit kept={len(Hm)}/{len(hit_eps)} dropped={len(hit_eps)-len(Hm)} chase kept={len(Km)}/{len(chase_eps)} dropped={len(chase_eps)-len(Km)}")
# function reproduces t0 feat dict?
errs=[]
for j,t,_ in hit_eps[:500]+chase_eps[:500]:
    v=feat_at(t,j); errs.append(np.abs(v-np.array(feat[(t,j)])) if v is not None else np.array([np.nan]*5))
print(f"feat_at_t0_repro_maxabs={np.nanmax(np.array(errs)):.3e} n_checked={len(errs)}")
def dist_stats(h,k):
    out=[]
    for i,name in enumerate(names):
        hh,kk_=h[:,i],k[:,i]
        hq,kq=np.quantile(hh,[.1,.5,.9]),np.quantile(kk_,[.1,.5,.9])
        th,tk=(np.log10(hh),np.log10(kk_)) if name in logf else (hh,kk_)
        pooled=np.sqrt((th.var(ddof=1)+tk.var(ddof=1))/2)
        out.append(dict(hq=hq,kq=kq,sd=(tk.mean()-th.mean())/pooled,ks=ks(hh,kk_),
                        kin=np.mean((kk_>=hq[0])&(kk_<=hq[2]))*100,
                        hin=np.mean((hh>=kq[0])&(hh<=kq[2]))*100))
    return out
S0=dist_stats(H,K); Sm=dist_stats(Hm,Km)
print("\nfeature | t0-10 hit p10/med/p90 | t0-10 chase p10/med/p90 | std_diff_m10 (t0) | KS_m10 (t0) | KS_ratio_m10/t0 | chase_in_hitband% m10 (t0) | hit_in_chaseband% m10 (t0)")
for i,name in enumerate(names):
    a,b=S0[i],Sm[i]
    print(f"{name} | {b['hq'][0]:.4g}/{b['hq'][1]:.4g}/{b['hq'][2]:.4g} | {b['kq'][0]:.4g}/{b['kq'][1]:.4g}/{b['kq'][2]:.4g} | "
          f"{b['sd']:+.3f} ({a['sd']:+.3f}) | {b['ks']:.3f} ({a['ks']:.3f}) | {b['ks']/a['ks'] if a['ks']>0 else float('nan'):.3f} | "
          f"{b['kin']:.1f} ({a['kin']:.1f}) | {b['hin']:.1f} ({a['hin']:.1f})")
print("\nwithin-group median change t0-10 -> t0 (kept episodes only for t0 side):")
Hk=np.array([feat[(t,j)] for j,t in hk]); Kk=np.array([feat[(t,j)] for j,t in kk])
for i,name in enumerate(names):
    print(f"{name} hit_med_m10={np.median(Hm[:,i]):.4g} hit_med_t0kept={np.median(Hk[:,i]):.4g} "
          f"chase_med_m10={np.median(Km[:,i]):.4g} chase_med_t0kept={np.median(Kk[:,i]):.4g}")
hym=np.array([int(days[t][:4]) for _,t in hk]); kym=np.array([int(days[t][:4]) for _,t in kk])
print("\nsegment medians at t0-10:")
for lab,m_h,m_k in [("2021-23",(hym>=2021)&(hym<=2023),(kym>=2021)&(kym<=2023)),
                    ("2024-26",(hym>=2024)&(hym<=2026),(kym>=2024)&(kym<=2026))]:
    print(f"{lab} n_hit={int(m_h.sum())} n_chase={int(m_k.sum())} "+" ".join(
        f"{names[i]}:hit={np.median(Hm[m_h,i]):.4g},chase={np.median(Km[m_k,i]):.4g}" for i in range(len(names))))
    ss=dist_stats(Hm[m_h],Km[m_k])
    print(f"{lab} KS_m10 "+" ".join(f"{names[i]}={ss[i]['ks']:.3f}" for i in range(len(names)))+
          " std_diff_m10 "+" ".join(f"{names[i]}={ss[i]['sd']:+.3f}" for i in range(len(names))))

checks = []
checks.append(("anchor_hit_10053_3253", len(hit_pairs) == 10053 and len(hit_eps) == 3253))
checks.append(("anchor_chase_10717_3445", len(chase_pairs) == 10717 and len(chase_eps) == 3445))
checks.append(("feat_complete", len(H) == len(hit_eps) and len(K) == len(chase_eps)
               and np.isfinite(H).all() and np.isfinite(K).all()))
checks.append(("eligible_anchor_4174577", funnel['eligible'] == 4174577))
checks.append(("shifted_kept_positive",len(Hm)>0 and len(Km)>0))
checks.append(("feat_at_repro",bool(np.nanmax(np.array(errs))<1e-9)))
for nm, ok in checks:
    print(f"CHECK {nm} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)}")
print("\ntrials2038=0 (no model/threshold scan; fixed -10d shift); descriptive only; no buy rule; no pass claim (292)")
print("limits: mcap proxy amt/(turn/100) approx unverified, amt unit unverified; turn % assumed "
      "from 2007口径 unverified; prices adjustment口径 unverified; chase t0 features include the "
      "prior-10d run-up window itself (mechanical inflation of turn/vol vs hit t0 pre-window); "
      "C[t+10] NaN excluded in eligibility; episodes overlap across stocks/time, not independent")
