#!/usr/bin/env python3
"""1330 delisted-stock handling audit (paper only, no orders, trials=1).
Panel helper942 ext + engine helper981 Panel/run_cold verbatim import.
Proxy: main-board stock whose last traded day (finite C & V>0) < 2026-12-11
(last panel day) with no traded row after. True delisting identity vs long
suspension UNVERIFIED (no external delist list). Engine handling: Cf forward-
fills last close forever, R=0 after last traded day => NOT zeroed; cold exit
requires traded & not limit-down-sealed (or final day), so a held stock that
disappears is locked in slot until window end at frozen Cf price.
Sample: 20 deterministic equidistant picks from disappeared pool with last
traded day in 2021..2026, sorted by (last traded date, sym); declared, not
random, not cherry-picked.
Zeroing impact: copy P, set P[t,i]=0 for t>last_traded for ALL disappeared
main stocks, rerun cold seeds 0..29 cost 0.5% (same rng picks; selection
maskA/traded unchanged). Held-across-disappearance slot -> r=-1 at forced
final exit, cap multiplier (1-1-cost)=-cost artifact noted (tiny negative).
Also per-trade analytic: affected trades listed. Baseline cold median
@0.5% must match 1.9978 (4dp)."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, mdd, stats

ext = os.path.expanduser('~/workspace/helper942')
cache, bs = f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz"
p = Panel(cache, bs)
for f in p.files:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
a, b = p.di["2021-01-04"], p.di["2026-12-11"]
print(f"WINDOW cold {p.days[a]}..{p.days[b]} panel {p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())}")
print("CONV1330 proxy=main & last_traded<2026-12-11 (traded=finite C & V>0); true delist vs long suspension UNVERIFIED no external list; "
      "engine Cf ffill + R=0 after last traded (not zeroed); sample20 equidistant by (last_date,sym) from last-in-2021..2026 pool, deterministic declared; "
      "zeroing=P zero after last_traded for all disappeared main, rerun cold 30 seeds 0.5%, same picks; trials=1 descriptive audit")

# ---- disappeared universe ----
last_tr = np.full(p.N, -1)
for i in range(p.N):
    idx = np.where(p.traded[:, i])[0]
    if len(idx): last_tr[i] = idx[-1]
main_idx = np.where(p.main)[0]
never = [i for i in main_idx if last_tr[i] < 0]
dis = [i for i in main_idx if 0 <= last_tr[i] < p.T - 1]
alive_last = [i for i in main_idx if last_tr[i] == p.T - 1]
print(f"UNIV1330 main={len(main_idx)} traded_on_last_day={len(alive_last)} disappeared_proxy={len(dis)} never_traded_main={len(never)} "
      f"disappeared_share_main={len(dis)/len(main_idx):.4f}")
def layer(name, sel):
    print(f"LAYER1330 {name} n={len(sel)}")
    return sel
d2021 = layer("last_in_2021_2026", [i for i in dis if p.days[last_tr[i]] >= "2021-01-01"])
layer("last_before_2021", [i for i in dis if p.days[last_tr[i]] < "2021-01-01"])
layer("last_gt1y_ago(<2025-12-11)", [i for i in dis if p.days[last_tr[i]] < "2025-12-11"])
layer("last_within_1y(>=2025-12-11)", [i for i in dis if p.days[last_tr[i]] >= "2025-12-11"])
layer("last_within_60td", [i for i in dis if last_tr[i] >= p.T - 61])
layer("last_2026", [i for i in dis if p.days[last_tr[i]] >= "2026-01-01"])
for y in range(2020, 2027):
    layer(f"last_in_{y}", [i for i in dis if p.days[last_tr[i]][:4] == str(y)])
# rows after last traded: finite C but V<=0/NaN?
fin_after = [int(np.isfinite(p.C[last_tr[i]+1:, i]).sum()) for i in dis]
print(f"ROWS1330 disappeared with finite-C rows after last traded: n={sum(x>0 for x in fin_after)} max_rows={max(fin_after) if fin_after else 0} "
      f"(finite C & V<=0/NaN rows; traded definition excludes them)")
lp = np.array([p.C[last_tr[i], i] for i in dis])
lp21 = np.array([p.C[last_tr[i], i] for i in d2021])
for nm, x in (("all_disappeared", lp), ("last2021_2026", lp21)):
    print(f"LASTPX1330 {nm} n={len(x)} min={x.min():.4f} p10={np.percentile(x,10):.4f} p25={np.percentile(x,25):.4f} med={np.median(x):.4f} "
          f"p75={np.percentile(x,75):.4f} p90={np.percentile(x,90):.4f} max={x.max():.4f} mean={x.mean():.4f} "
          f"share_lt1={np.mean(x<1):.4f} share_lt3={np.mean(x<3):.4f} share_ge3={np.mean(x>=3):.4f}")
st_last = np.array([p.ISST[last_tr[i], i] for i in dis]); st21 = np.array([p.ISST[last_tr[i], i] for i in d2021])
lr = np.array([p.R[last_tr[i], i] for i in dis])
print(f"LASTST1330 isST_on_last_traded all={st_last.mean():.4f} ({int(st_last.sum())}/{len(dis)}) last2021_2026={st21.mean():.4f} ({int(st21.sum())}/{len(d2021)})")
print(f"LASTRET1330 R_on_last_traded med={np.median(lr):.4f} mean={lr.mean():.4f} share_le_-9.5%={np.mean(lr<=-0.095):.4f} share_ge_+9.5%={np.mean(lr>=0.095):.4f}")
gap = np.array([p.T - 1 - last_tr[i] for i in dis])
print(f"GAP1330 trading_days_since_last med={np.median(gap):.0f} p10={np.percentile(gap,10):.0f} p90={np.percentile(gap,90):.0f} max={gap.max()}")

# ---- cold baseline + trades ----
eqs, all_trades = [], []
for sd in range(30):
    eq, tr = run_cold(p, a, b, 0.005, sd); eqs.append(eq); all_trades.append(tr)
eqs = np.array(eqs); tm, t10, t90 = stats(eqs[:, -1])
print(f"BASE1330 cold cost=0.500% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} "
      f"expected=1.9978 match4dp={abs(tm-1.9978)<5e-5} ntr_seed0={len(all_trades[0])} ntr_med={np.median([len(t) for t in all_trades]):.0f}")
assert abs(tm - 1.9978) < 5e-5, tm
held_count = {}
for sd, trs in enumerate(all_trades):
    for (en, x, i, r, ec) in trs:
        held_count.setdefault(i, []).append((sd, en, x, r))
dis_set = set(dis)
held_dis = {i: v for i, v in held_count.items() if i in dis_set}
print(f"HELD1330 disappeared ever held by cold (30 seeds): stocks={len(held_dis)} trades={sum(len(v) for v in held_dis.values())} "
      f"of total_trades_all_seeds={sum(len(t) for t in all_trades)}")
# held across disappearance: entry <= last_tr < exit (exit after last traded, incl forced b)
across = []
for sd, trs in enumerate(all_trades):
    for (en, x, i, r, ec) in trs:
        if i in dis_set and en <= last_tr[i] < x:
            across.append((sd, en, x, i, r, ec))
print(f"ACROSS1330 trades held across disappearance (entry<=last_traded<exit): n={len(across)} seeds_affected={len(set(s for s,*_ in across))}/30")
for sd, en, x, i, r, ec in across:
    print(f"ACROSS_TRADE1330 seed={sd} sym={p.syms[i]} entry={p.days[en]} last_traded={p.days[last_tr[i]]} exit={p.days[x]} gross_r_frozen={r:.4f} entcap={ec:.4f}")
cf_move = [(p.syms[i], float(p.Cf[-1, i] - p.C[last_tr[i], i]), float(np.max(np.abs(p.R[last_tr[i]+1:, i])))) for i in dis]
print(f"CFFREEZE1330 disappeared Cf_final!=last_close: n={sum(abs(d)>1e-9 for _,d,_ in cf_move)}/{len(dis)} "
      f"R_after_nonzero: n={sum(m>0 for _,_,m in cf_move)}/{len(dis)} max_R_after={max(m for _,_,m in cf_move):.6f}")
if held_dis:
    gaps_exit = [last_tr[i] - x for i, v in held_dis.items() for (sd, en, x, r) in v]
    print(f"HELDGAP1330 cold trades in later-disappeared stocks: exit_to_last_traded_td min={min(gaps_exit)} p10={np.percentile(gaps_exit,10):.0f} "
          f"med={np.median(gaps_exit):.0f} stocks={sorted(p.syms[i] for i in held_dis)}")
maskA_ever = p.maskA[a:b+1].any(axis=0)
print(f"MASKA1330 disappeared ever in maskA in window: {int(maskA_ever[dis].sum())}/{len(dis)} ; last2021_2026: {int(maskA_ever[d2021].sum())}/{len(d2021)}")

# ---- sample 20 equidistant ----
pool = sorted(d2021, key=lambda i: (p.days[last_tr[i]], p.syms[i]))
pos = np.linspace(0, len(pool) - 1, 20).round().astype(int)
sample = [pool[k] for k in pos]
print(f"SAMPLE1330 pool_n={len(pool)} positions={list(pos)} rule=linspace(0,n-1,20) round, sorted by (last_date,sym)")
for rank, i in enumerate(sample, 1):
    lt = last_tr[i]
    r_after = p.R[lt+1:, i]
    hc = held_count.get(i, [])
    print(f"S1330 #{rank} sym={p.syms[i]} last_traded={p.days[lt]} last_close={p.C[lt,i]:.4f} isST_last={bool(p.ISST[lt,i])} "
          f"Cf_next={p.Cf[min(lt+1,p.T-1),i]:.4f} Cf_final={p.Cf[-1,i]:.4f} R_after_maxabs={np.max(np.abs(r_after)) if len(r_after) else 0:.6f} "
          f"R_after_allzero={bool(np.all(r_after==0))} gap_td={p.T-1-lt} finiteC_after={int(np.isfinite(p.C[lt+1:,i]).sum())} "
          f"maskA_days_window={int(p.maskA[a:b+1,i].sum())} ever_maskA={bool(maskA_ever[i])} cold_held_trades_30seeds={len(hc)} "
          f"held_detail={[(s,p.days[en],p.days[x],round(r,4)) for s,en,x,r in hc]}")

# ---- zeroing rerun ----
P0 = p.P.copy()
for i in dis:
    p.P[last_tr[i]+1:, i] = 0.0
eqs_z, trades_z = [], []
for sd in range(30):
    eq, tr = run_cold(p, a, b, 0.005, sd); eqs_z.append(eq); trades_z.append(tr)
p.P = P0
eqs_z = np.array(eqs_z); zm, z10, z90 = stats(eqs_z[:, -1])
diff = eqs_z[:, -1] - eqs[:, -1]; rel = eqs_z[:, -1] / eqs[:, -1] - 1
print(f"ZERO1330 cold zeroed-after-disappearance cost=0.500% term_med={zm:.4f} p10={z10:.4f} p90={z90:.4f} mdd_med={stats([mdd(e) for e in eqs_z])[0]:.4f}")
print(f"ZERO_DIFF1330 med_diff={np.median(diff):.4f} min_diff={diff.min():.4f} max_diff={diff.max():.4f} med_rel={np.median(rel):.4f} "
      f"min_rel={rel.min():.4f} seeds_changed={int(np.sum(np.abs(diff)>1e-12))}/30 ntr_med_zeroed={np.median([len(t) for t in trades_z]):.0f}")
for sd in range(30):
    if abs(diff[sd]) > 1e-12:
        print(f"ZERO_SEED1330 seed={sd} base={eqs[sd,-1]:.4f} zeroed={eqs_z[sd,-1]:.4f} diff={diff[sd]:.4f} rel={rel[sd]:.4f}")
# analytic upper bound per affected trade: slot wiped vs frozen exit value
for sd, en, x, i, r, ec in across:
    frozen_val = ec * (1 + r - 0.005)
    print(f"BOUND1330 seed={sd} sym={p.syms[i]} entcap={ec:.4f} frozen_exit_val={frozen_val:.4f} zero_exit_val={ec*(1-1-0.005):.4f} "
          f"slot_loss_vs_frozen={frozen_val-ec*(1-1-0.005):.4f} (terminal diff smaller/larger only via later compounding of that slot; rerun is exact)")
print("NOTE1330 true delisting identity UNVERIFIED (no external list; long suspension indistinguishable in panel); Cf is ffill close (rough adj, dividend adj unverified); "
      "12-09..11 isST placeholder False unverified (942) affects only recent layers; zeroing assumes total loss at disappearance = worst case, real delist recovery (e.g. relisting/OTC) unverified, "
      "so zeroed rerun is an upper bound on damage, not a point estimate; -cost artifact on wiped slot included. Paper only, no orders.")
print("TRIALS1330 trials=1; descriptive audit, 0 new parameters, 0 search")
print("DONE1330")
