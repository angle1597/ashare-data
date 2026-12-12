#!/usr/bin/env python3
"""1328 K1 recheck: 10d +50% random hit rate on latest panel (paper only).
Original definition (HELPER_TODO exam K1 + 1039/1122 frozen): Friday close t
(t>=250), buyable = C[t],C[t+10] finite & C[t]>=3 & PIT non-ST at t &
R[t]<0.095 (entry day not limit-up); hit = Cf[t+10]/Cf[t]-1 >= +50%
(close-to-close, NOT intraday high). Known answer ~0.22% (1519/687993=0.2208%).
Variants: A trunc orig window t+20<1500; B same rule on latest panel t+20<T;
C full-use latest t+10<T (exit to 2026-12-11). Caliber decomposition on B:
filter steps, ST caliber (PIT vs last-day vs none), delisted-like proxy,
daily vs Friday. Random-draw simulation check. Post-event t+10..t+20 returns.
Engine: helper981 Panel; data helper942 *_v3_ext.npz (to 2026-12-11;
2026-12-09..11 isST placeholder False unverified - 942). trials=1, 0 search."""
import hashlib, importlib.util, os
from datetime import datetime
import numpy as np

spec = importlib.util.spec_from_file_location("h981", os.path.expanduser("~/workspace/helper981/run.py"))
h981 = importlib.util.module_from_spec(spec); spec.loader.exec_module(h981)
BASE = os.path.expanduser("~/workspace/helper942")
P_CACHE, P_BS = f"{BASE}/cache_full5_v3_ext.npz", f"{BASE}/bs_aligned_v3_ext.npz"
for pth in (P_CACHE, P_BS):
    print(f"MANIFEST {pth} sha256={hashlib.sha256(open(pth,'rb').read()).hexdigest()} bytes={os.path.getsize(pth)}")
p = h981.Panel(P_CACHE, P_BS)
C, Cf, R, isST, days, T, N = p.C, p.Cf, p.R, p.ISST, p.days, p.T, p.N
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(p.main.sum())}")
fri = [t for t, x in enumerate(days) if datetime.strptime(x, "%Y-%m-%d").weekday() == 4]

def calc(ent_list, filt="orig"):
    ent = np.array(ent_list); ex = ent + 10
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = Cf[ex] / Cf[ent] - 1.0
    base = np.isfinite(C[ent]) & np.isfinite(C[ex])
    if filt == "all":      buy = base
    elif filt == "price":  buy = base & (C[ent] >= 3)
    elif filt == "nonST":  buy = base & ~isST[ent]
    elif filt == "both":   buy = base & (C[ent] >= 3) & ~isST[ent]
    elif filt == "orig":   buy = base & (C[ent] >= 3) & ~isST[ent] & (R[ent] < 0.095)
    elif filt == "lastST": buy = base & (C[ent] >= 3) & ~isST[-1][None, :] & (R[ent] < 0.095)
    elif filt == "traded": buy = base & (C[ent] >= 3) & ~isST[ent] & (R[ent] < 0.095) & (np.nan_to_num(p.V[ent]) > 0)
    hit = buy & np.isfinite(ret) & (ret >= 0.5)
    return ent, ret, buy, hit

def show(tag, ent_list, filt="orig"):
    ent, ret, buy, hit = calc(ent_list, filt)
    n, nh = int(buy.sum()), int(hit.sum()); pct = nh / n * 100
    share = hit.sum(1) / np.maximum(buy.sum(1), 1)
    wt = share.mean() / (share.std(ddof=1) / np.sqrt(len(share))) if len(share) > 1 else float("nan")
    print(f"{tag}: W={len(ent)} entries={days[ent[0]]}..{days[ent[-1]]} exits={days[ent[0]+10]}..{days[ent[-1]+10]} "
          f"n={n} hit={nh} pooled={pct:.4f}% weekly_mean={share.mean()*100:.4f}% weekly_median={np.median(share)*100:.4f}% "
          f"weekly_t_vs0={wt:.2f} weeks_ge1={int((hit.sum(1)>0).sum())}/{len(ent)} uniq_stocks={int((hit.sum(0)>0).sum())} "
          f"one_in={n/max(nh,1):.1f} vs0.22pp={pct-0.22:+.4f}")
    return ent, ret, buy, hit, pct

A = [t for t in fri if t >= 250 and t + 20 < 1500]
B = [t for t in fri if t >= 250 and t + 20 < T]
Cc = [t for t in fri if t >= 250 and t + 10 < T]
_, _, _, _, pctA = show("A_TRUNC_orig_window", A)
entB, retB, buyB, hitB, pctB = show("B_LATEST_same_rule_t+20<T", B)
_, _, _, _, pctC = show("C_LATEST_fulluse_t+10<T", Cc)
print(f"DECOMP interval: A->B dpct={pctB-pctA:+.4f}pp (extension adds weeks {len(B)-len(A)}); "
      f"B->C dpct={pctC-pctB:+.4f}pp (relax t+20 guard, exit to {days[Cc[-1]+10]}); "
      f"A vs rounded0.22={pctA-0.22:+.4f}pp pure rounding; B vs0.22={pctB-0.22:+.4f}pp; C vs0.22={pctC-0.22:+.4f}pp")

# by year / segment on B (and C 2026)
for tag, ent_list in (("B", B), ("C", Cc)):
    ent, ret, buy, hit = calc(ent_list)
    yrs = np.array([int(days[t][:4]) for t in ent])
    print(f"{tag} seg: " + " | ".join(
        f"{lab} n={int(buy[m].sum())} hit={int(hit[m].sum())} {hit[m].sum()/buy[m].sum()*100:.4f}%"
        for lab, m in (("2021-23", yrs <= 2023), ("2024-26", yrs >= 2024))))
    print(f"{tag} by_year: " + " ".join(
        f"{y}:n={int(buy[yrs==y].sum())},hit={int(hit[yrs==y].sum())},{hit[yrs==y].sum()/buy[yrs==y].sum()*100:.4f}%"
        for y in sorted(set(yrs.tolist()))))

# caliber decomposition on B entries
for filt in ("all", "price", "nonST", "both", "orig", "lastST", "traded"):
    ent, ret, buy, hit = calc(B, filt)
    n, nh = int(buy.sum()), int(hit.sum())
    print(f"CALIBER B {filt}: n={n} hit={nh} pooled={nh/n*100:.4f}% d_vs_orig_pp={nh/n*100-pctB:+.4f}")
# daily (any entry day, same filters, t>=250, t+20<T) vs Friday
show("DAILY_anyday_same_filters", [t for t in range(250, T - 20)])
# delisted-like proxy: no finite C in last 60 panel days (identity unverified)
alive = np.isfinite(C[-60:]).any(0)
print(f"DELISTED_PROXY alive_last60={int(alive.sum())} gone={int((~alive).sum())} (proxy only, suspension/delisting not distinguished, unverified)")
for lab, m in (("alive_only", alive), ("gone_only", ~alive)):
    bb, hh = buyB[:, m], hitB[:, m]
    print(f"CALIBER B {lab}: n={int(bb.sum())} hit={int(hh.sum())} pooled={hh.sum()/max(bb.sum(),1)*100:.4f}% d_vs_orig_pp={hh.sum()/max(bb.sum(),1)*100-pctB:+.4f}")
# ST-at-entry share
print(f"ST_SHARE B entries: ST stock-weeks excluded by orig vs price-only = see CALIBER price/orig rows")

# random-draw simulation: uniform draw from B buyable pool
rng = np.random.default_rng(1328)
pool_hit = hitB[buyB]
draws = rng.choice(pool_hit, size=200000, replace=True)
ph = pctB / 100; se = np.sqrt(ph * (1 - ph) / len(pool_hit)) * 100
print(f"RANDOM_SIM draws=200000 seed=1328 sim_hit_rate={draws.mean()*100:.4f}% pooled={pctB:.4f}% "
      f"naive_binom_SE={se:.4f}pp naive95CI=[{pctB-1.96*se:.4f},{pctB+1.96*se:.4f}]% (clustering/overlap makes true SE larger, unverified)")

# return distribution: event window + post-event t+10..t+20 (B entries, guard ensures t+20 exists)
r_all, r_hit = retB[buyB], retB[hitB]
q = lambda x: " ".join(f"p{int(v)}={np.percentile(x, v)*100:+.2f}%" for v in (5, 25, 50, 75, 90, 95, 99))
print(f"RET10 all_buyable n={len(r_all)} mean={r_all.mean()*100:+.2f}% {q(r_all)} share_ge50={pctB:.4f}% share_ge20={(r_all>=0.2).mean()*100:.4f}% share_le-20={(r_all<=-0.2).mean()*100:.4f}%")
print(f"RET10 hits_only n={len(r_hit)} mean={r_hit.mean()*100:+.2f}% {q(r_hit)}")
with np.errstate(invalid="ignore", divide="ignore"):
    post = Cf[entB + 20] / Cf[entB + 10] - 1.0
for lab, m in (("post10_after_hit", hitB), ("post10_after_nonhit", buyB & ~hitB)):
    x = post[m]; x = x[np.isfinite(x)]
    print(f"POST {lab}: n={len(x)} mean={x.mean()*100:+.2f}% {q(x)} share_pos={(x>0).mean()*100:.2f}%")
# cost tiers: event frequency itself has no cost; threshold-shift version for reference
for c in (0.0025, 0.005, 0.01):
    h = buyB & np.isfinite(retB) & (retB >= 0.5 + c)
    print(f"COSTSHIFT B threshold50%+{c:.2%}: hit={int(h.sum())} rate={h.sum()/buyB.sum()*100:.4f}% (reference only; frequency n.a. to cost)")
print("NOTE1328 close-to-close Cf (ffill), not intraday high; C[t]>=3 on raw close, Cf>=3 equivalence unverified; "
      "2026-12-09..11 isST placeholder False unverified affects only C exits' prices (entry ST filter untouched); "
      "old 3223-stock universe list not on panel, v2-vs-old effect cannot be re-split here (1039: +0.0051pp, cited not recomputed); "
      "delisted final-crash completeness unverified; paper only, no orders")
print("1328 DONE trials=1 (frozen K1 definition rerun + caliber decomposition, 0 search)")
