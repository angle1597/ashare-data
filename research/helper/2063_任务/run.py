#!/usr/bin/env python3
"""HELPER 2063: dedup correction for sz000158 overlapping both-hot tail episodes.
Descriptive only: no model, no rule, no threshold scan, no pass claim (292), trials=0.
Frozen definitions from 2038/2043/2048/2053/2058: mirror episode prior10>=50%, merged,
head t0; features t0-10; both_hot vol20>=0.0446337 and turn20>=6.06064 (p75 kept 3410,
full-sample post-hoc, non-tradable); tail fwd10=C[t0+10]/C[t0]-1>=+50% close-to-close
hypothetical (fill unverified).
This item: sz000158 both-hot tail episodes t0=2024-09-23 and 2024-09-25 overlap;
quantify overlap, merge the pair into one (keep earliest t0; sensitivity keep latest),
recompute 2024-26 both-hot tail counts/shares yearly and vs rest, before vs after."""
import numpy as np, os, hashlib, warnings
from collections import Counter
warnings.filterwarnings('ignore')

BASE = os.path.expanduser("~/workspace/18w-work")
paths = [f"{BASE}/data/cache_full5_v2.npz", f"{BASE}/bs_aligned_v2.npz",
         f"{BASE}/turn_aligned_v2.npz"]
for p in paths:
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    print(f"MANIFEST {p} sha256={h.hexdigest()} bytes={os.path.getsize(p)}")

c = np.load(paths[0]); C = c['C'].astype(float)
days = [str(d) for d in c['days']]; syms = c['syms']
b = np.load(paths[1]); isST = b['isST']; amt = b['amt'].astype(float)
t_ = np.load(paths[2]); turn = t_['turn'].astype(float)
assert (b['days'] == c['days']).all() and (t_['days'] == c['days']).all()
assert (b['syms'] == syms).all() and (t_['syms'] == syms).all()
T, N = C.shape
print(f"panel {days[0]}..{days[-1]} T={T} N={N}")

with np.errstate(invalid='ignore', divide='ignore'):
    mcap_daily = np.where((turn > 0) & np.isfinite(amt), amt / (turn / 100.0), np.nan)
    R = np.full_like(C, np.nan); R[1:] = C[1:] / C[:-1] - 1

chase_pairs, funnel = [], Counter()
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
    for j in np.where(elig & np.isfinite(prior10) & (prior10 >= 0.50))[0]:
        chase_pairs.append((int(j), t))

def episodes(pairs):
    eps = []
    for j, t in sorted(pairs):
        if eps and eps[-1][0] == j and eps[-1][1] + eps[-1][2] == t:
            eps[-1] = (j, eps[-1][1], eps[-1][2] + 1)
        else:
            eps.append((j, t, 1))
    return eps

chase_eps = episodes(chase_pairs)
print(f"signal_days {days[20]}..{days[T-11]} funnel(stock-days) {dict(funnel)}")
print(f"chase_stock_days={len(chase_pairs)} chase_episodes={len(chase_eps)}")

def feat_at(t, j):
    lo = t - 19
    if lo < 0: return None
    tw, mw, aw = turn[lo:t+1, j], mcap_daily[lo:t+1, j], amt[lo:t+1, j]
    cnt = np.sum(np.isfinite(tw) & np.isfinite(mw)); nret = np.sum(np.isfinite(R[lo:t+1, j]))
    with np.errstate(invalid='ignore'):
        turn20 = np.nanmean(np.where(np.isfinite(tw), tw, np.nan))
        mcap20 = np.nanmedian(mw); amt20 = np.nanmedian(np.where(np.isfinite(aw), aw, np.nan))
        vol20 = np.nanstd(R[lo:t+1, j], ddof=1)
    prior20 = C[t, j] / C[t-20, j] - 1 if t >= 20 else np.nan
    v = np.array([mcap20/1e8, amt20/1e8, turn20, vol20, prior20])
    if not (np.isfinite(v).all() and v[0] > 0 and v[1] > 0 and v[2] > 0 and cnt >= 10 and nret >= 15):
        return None
    return v

rows_m10, keep = [], []
for j, t, ln in chase_eps:
    v = feat_at(t - 10, j)
    if v is not None:
        rows_m10.append(v); keep.append((j, t, ln))
K = np.array(rows_m10)
print(f"shifted t0-10 chase kept={len(K)}/{len(chase_eps)} dropped={len(chase_eps)-len(K)}")

fwd = np.array([C[t+10, j] / C[t, j] - 1 for j, t, ln in keep])
years = np.array([int(days[t][:4]) for _, t, _ in keep])
vol_thr = float(np.quantile(K[:, 3], .75)); turn_thr = float(np.quantile(K[:, 2], .75))
print(f"HOT thresholds (p75 kept t0-10, full-sample descriptive): vol20>={vol_thr:.6g} turn20>={turn_thr:.6g}")
both = (K[:, 3] >= vol_thr) & (K[:, 2] >= turn_thr)
rest = ~both
tail = fwd >= 0.50
print(f"both_hot n={int(both.sum())} tail={int((both&tail).sum())} share={np.mean(tail[both])*100:.2f}%")
print(f"rest n={int(rest.sum())} tail={int((rest&tail).sum())} share={np.mean(tail[rest])*100:.2f}%")
print(f"all n={len(K)} tail={int(tail.sum())} share={np.mean(tail)*100:.2f}% fwd_finite={int(np.isfinite(fwd).sum())}/{len(fwd)}")

def cell(m):
    n=int(m.sum()); k=int((m & tail).sum())
    return n,k,(k/n if n else np.nan)

def stats_line(nm,m):
    x=fwd[m]; q=np.quantile(x,[.1,.5,.9])
    nets=" ".join(f"net{c*100:g}%_med={np.median(x-c):+.4f},mean={np.mean(x-c):+.4f}" for c in (0.0025,0.005,0.01))
    print(f"{nm} n={int(m.sum())} tail={int((m&tail).sum())} share={np.mean(tail[m])*100:.2f}% "
          f"fwd10 mean={x.mean():+.4f} p10/med/p90={q[0]:+.4f}/{q[1]:+.4f}/{q[2]:+.4f} {nets}")

late=(years>=2024)&(years<=2026)
print("\nanchors BEFORE dedup (2058/2053 reproduction):")
for y in (2024,2025,2026):
    bn,bk,bs=cell(both&(years==y)); rn,rk,rs=cell(rest&(years==y))
    print(f"{y}: both n={bn} tail={bk} share={bs*100:.2f}% | rest n={rn} tail={rk} share={rs*100:.2f}% | diff={(bs-rs)*100:+.2f}pp")
bn,bk,bs=cell(both&late); rn,rk,rs=cell(rest&late)
print(f"2024-26: both n={bn} tail={bk} share={bs*100:.2f}% | rest n={rn} tail={rk} share={rs*100:.2f}% | diff={(bs-rs)*100:+.2f}pp")

# --- identify the sz000158 pair ---
idx=[i for i,(j,t,ln) in enumerate(keep)
     if str(syms[j])=="sz000158" and days[t] in ("2024-09-23","2024-09-25")]
idx=sorted(idx,key=lambda i: keep[i][1])
print(f"\nsz000158 pair found n={len(idx)} indices={idx}")
for i in idx:
    j,t,ln=keep[i]
    print(f"PAIR sym={syms[j]} t0={days[t]} t_idx={t} eplen={ln} ep_interval={days[t]}..{days[t+ln-1]} "
          f"both_hot={bool(both[i])} tail={bool(tail[i])} fwd10={fwd[i]:+.4f} "
          f"price_t0={C[t,j]:.4g} price_t0+10={C[t+10,j]:.4g} fwd_window={days[t]}..{days[t+10]} "
          f"prior10={C[t,j]/C[t-10,j]-1:+.4f} prior10_window={days[t-10]}..{days[t]} "
          f"feat20_window={days[t-29]}..{days[t-10]} turn_m10={K[i,2]:.4g} vol_m10={K[i,3]:.4g}")
# all sz000158 kept episodes 2024-26 context
ctx=[i for i,(j,t,ln) in enumerate(keep) if str(syms[j])=="sz000158" and 2024<=years[i]<=2026]
print(f"sz000158 kept episodes 2024-26 total={len(ctx)} both_hot={int(both[ctx].sum()) if ctx else 0} "
      f"both_tail={int((both[ctx]&tail[ctx]).sum()) if ctx else 0}")
for i in ctx:
    j,t,ln=keep[i]
    print(f"  CTX t0={days[t]} eplen={ln} both_hot={bool(both[i])} tail={bool(tail[i])} fwd10={fwd[i]:+.4f}")
# 2024-26 both-hot tail list (3)
tidx=np.where(both&late&tail)[0]
print(f"2024-26 both_hot tail episodes n={len(tidx)}:")
for i in tidx:
    j,t,ln=keep[i]
    print(f"  TAIL sym={syms[j]} t0={days[t]} eplen={ln} fwd10={fwd[i]:+.4f}")

# --- overlap quantification ---
(j1,t1,l1),(j2,t2,l2)=keep[idx[0]],keep[idx[1]]
def overlap(a1,a2,b1,b2,label):
    inter=max(0,min(a2,b2)-max(a1,b1)+1); union=max(a2,b2)-min(a1,b1)+1
    print(f"OVERLAP {label}: A={days[a1]}..{days[a2]} ({a2-a1+1}d) B={days[b1]}..{days[b2]} ({b2-b1+1}d) "
          f"inter={inter}d union={union}d inter/min_len={inter/min(a2-a1+1,b2-b1+1)*100:.1f}% jaccard={inter/union*100:.1f}%")
    return inter,union
print(f"\nt0 gap trading_days={t2-t1} ({days[t1]} -> {days[t2]}); between day(s): "
      + ",".join(days[t] for t in range(t1+1,t2)))
overlap(t1,t1+l1-1,t2,t2+l2-1,"episode_interval[t0,t0+eplen-1] (eplen=future info)")
overlap(t1-10,t1,t2-10,t2,"prior10_window[t0-10,t0]")
overlap(t1,t1+10,t2,t2+10,"fwd10_window[t0,t0+10]")
overlap(t1-29,t1-10,t2-29,t2-10,"feature20_window[t0-29,t0-10]")
overlap(t1-10,t1+10,t2-10,t2+10,"full_span[t0-10,t0+10]")
# shared price path: closes in fwd intersection relative to each t0
inter_days=list(range(max(t1,t2),min(t1+10,t2+10)+1))
print("shared fwd-window closes: "+" ".join(
    f"{days[t]}:C={C[t,j1]:.4g}(vsA{C[t,j1]/C[t1,j1]-1:+.2%},vsB{C[t,j1]/C[t2,j1]-1:+.2%})" for t in inter_days))
print(f"A endpoint {days[t1+10]} C={C[t1+10,j1]:.4g} fwd={fwd[idx[0]]:+.4f}; "
      f"B endpoint {days[t2+10]} C={C[t2+10,j1]:.4g} fwd={fwd[idx[1]]:+.4f}; "
      f"B t0 vs A t0 price {C[t2,j1]/C[t1,j1]-1:+.4f}")

# --- dedup: merge pair into one. Primary keep earliest; sensitivity keep latest. ---
for label,drop_i in [("AFTER dedup keep-earliest(2024-09-23)",idx[1]),
                     ("AFTER dedup keep-latest(2024-09-25) sensitivity",idx[0])]:
    keepmask=np.ones(len(keep),dtype=bool); keepmask[drop_i]=False
    print(f"\n{label}: dropped idx={drop_i} t0={days[keep[drop_i][1]]}")
    for y in (2024,2025,2026):
        bn,bk,bs=cell(both&(years==y)&keepmask); rn,rk,rs=cell(rest&(years==y)&keepmask)
        print(f"{y}: both n={bn} tail={bk} share={bs*100:.2f}% | rest n={rn} tail={rk} share={rs*100:.2f}% | diff={(bs-rs)*100:+.2f}pp")
    bn,bk,bs=cell(both&late&keepmask); rn,rk,rs=cell(rest&late&keepmask)
    print(f"2024-26: both n={bn} tail={bk} share={bs*100:.2f}% | rest n={rn} tail={rk} share={rs*100:.2f}% | diff={(bs-rs)*100:+.2f}pp")
    # full-sample both-hot also
    bn,bk,bs=cell(both&keepmask)
    print(f"full-sample both_hot after: n={bn} tail={bk} share={bs*100:.2f}% (before n=542 tail=10 share=1.85%)")

keepmask=np.ones(len(keep),dtype=bool); keepmask[idx[1]]=False
print("\ngroup fwd10 (for P2; gross, net=gross-cost flat):")
stats_line("2024 both_hot BEFORE",both&(years==2024))
stats_line("2024 both_hot AFTER keep-earliest",both&(years==2024)&keepmask)
stats_line("2024-26 both_hot BEFORE",both&late)
stats_line("2024-26 both_hot AFTER keep-earliest",both&late&keepmask)
stats_line("2024-26 rest (unchanged)",rest&late)
stats_line("2025 both_hot (unchanged)",both&(years==2025))
stats_line("2026 both_hot (unchanged)",both&(years==2026))
# delta summary
b0=cell(both&late); b1=cell(both&late&keepmask)
print(f"\ndelta 2024-26 both: n {b0[0]}->{b1[0]} tail {b0[1]}->{b1[1]} share {b0[2]*100:.2f}%->{b1[2]*100:.2f}% "
      f"({(b1[2]-b0[2])*100:+.2f}pp); rest unchanged 55/1642=3.35%")
y0=cell(both&(years==2024)); y1=cell(both&(years==2024)&keepmask)
print(f"delta 2024 both: n {y0[0]}->{y1[0]} tail {y0[1]}->{y1[1]} share {y0[2]*100:.2f}%->{y1[2]*100:.2f}% "
      f"({(y1[2]-y0[2])*100:+.2f}pp); rest unchanged 28/664=4.22%")

checks=[]
checks.append(("anchor_chase_10717_3445",len(chase_pairs)==10717 and len(chase_eps)==3445))
checks.append(("eligible_anchor_4174577",funnel['eligible']==4174577))
checks.append(("kept_3410_both542",len(K)==3410 and int(both.sum())==542))
checks.append(("thresholds_anchor",abs(vol_thr-0.0446337)<1e-6 and abs(turn_thr-6.06064)<1e-4))
checks.append(("anchor_2024_both_2of98_2.04_rest_28of664_4.22",
    cell(both&(years==2024))[:2]==(98,2) and abs(cell(both&(years==2024))[2]*100-2.04)<0.005
    and cell(rest&(years==2024))[:2]==(664,28) and abs(cell(rest&(years==2024))[2]*100-4.22)<0.005))
checks.append(("anchor_2025_both_0of104_rest_19of534_3.56",
    cell(both&(years==2025))[:2]==(104,0) and cell(rest&(years==2025))[:2]==(534,19)
    and abs(cell(rest&(years==2025))[2]*100-3.56)<0.005))
checks.append(("anchor_2026_both_1of143_0.70_rest_8of444_1.80",
    cell(both&(years==2026))[:2]==(143,1) and abs(cell(both&(years==2026))[2]*100-0.70)<0.005
    and cell(rest&(years==2026))[:2]==(444,8) and abs(cell(rest&(years==2026))[2]*100-1.80)<0.005))
checks.append(("anchor_2426_both_tail3_two_sz000158",
    cell(both&late)[:2]==(345,3) and len(idx)==2 and all(bool(both[i]) and bool(tail[i]) for i in idx)
    and sum(1 for i in tidx if str(syms[keep[i][0]])=="sz000158")==2))
checks.append(("pair_t0_gap_2d",t2-t1==2 and days[t1]=="2024-09-23" and days[t2]=="2024-09-25"))
checks.append(("after_2426_both_2of344_2024_1of97",
    cell(both&late&keepmask)[:2]==(344,2) and cell(both&(years==2024)&keepmask)[:2]==(97,1)))
for nm,ok in checks: print(f"CHECK {nm} {'PASS' if ok else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _,o in checks)} n={len(checks)}")
print("\ntrials=0 (no search/model/rule/threshold scan; single pre-specified dedup of the named pair, "
      "descriptive only, no pass claim per 292)")
print("limits: dedup applies ONLY to this named pair, not a general overlap correction for other "
      "episodes (other near-duplicate episodes may exist, uncorrected here); keep-earliest vs "
      "keep-latest gives identical counts/shares (both tail), fwd10 level differs; episode interval "
      "uses eplen=future info; turn %/price adjustment unverified; fwd10 close-to-close hypothetical, "
      "sealed limit-up/suspension fill not simulated unverified; C[t+10] NaN excluded (bias unverified); "
      "both_hot post-hoc full-sample p75 non-tradable; 2026 incomplete year")
