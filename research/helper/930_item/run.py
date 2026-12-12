#!/usr/bin/env python3
"""930 K1/K2 exam rerun + reconciliation (paper only, no orders, trials=0).

Definitions frozen from HELPER_TODO exam lines (K1/K2) and their checked
conclusions (2026-12-11 14:46), cross-checked vs items 434/472/771/853:
K1 main panel: Friday close t (t>=250, t+20<T), buyable = C[t],C[t+10] finite,
  C[t]>=3, point-in-time non-ST at t, R[t]<0.095; hit = Cf[t+10]/Cf[t]-1>=50%.
  Cf = forward-filled close; R[t]=Cf[t]/Cf[t-1]-1 (non-finite -> 0).
  Bridges: D1 old panel (t>=60,t+10), D2 (t>=250,t+10), D3 (t>=60,t+20);
  old 15-round saved csv read ref-only (old universe panel overwritten by v2,
  its rerunnability is unverified).
K2 main (FILT): 2021-01-04..2026-11-30 daily equal-weight rebalance,
  eligible = valid[t] (C finite, |R|<=0.25) & ~isST[t] & Cf[t]>=3 (same-day
  filter); cost versions charge rate * monthly one-way turnover at month end.
  Variants ALL/NOST/PRICE/LAGPRICE/LAGST/PIT(t-1 filter) decompose the gap.
No parameter search, no seeds. Panel read-only under ~/workspace/18w-work
(override with W4_DATA_DIR)."""
import hashlib, os
from datetime import datetime
import numpy as np, pandas as pd

BASE = os.environ.get("W4_DATA_DIR", os.path.expanduser("~/workspace/18w-work"))
P_CACHE = os.path.join(BASE, "data", "cache_full5_v2.npz")
P_BS = os.path.join(BASE, "bs_aligned_v2.npz")
P_OLD = os.path.join(BASE, "10d_50pct_summary.csv")
for p in (P_CACHE, P_BS):
    print(f"MANIFEST {p} sha256={hashlib.sha256(open(p,'rb').read()).hexdigest()}")
d = np.load(P_CACHE, allow_pickle=False); b = np.load(P_BS, allow_pickle=False)
C = d["C"].astype(float); days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]; T, N = C.shape
isST = b["isST"].astype(bool)
assert list(b["days"].astype(str)) == [str(x) for x in d["days"]]
assert list(b["syms"].astype(str)) == syms
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main_board_all={bool(main.all())}")
Cf = pd.DataFrame(C).ffill().to_numpy()
R = np.zeros((T, N))
with np.errstate(invalid="ignore", divide="ignore"):
    R[1:] = Cf[1:] / Cf[:-1] - 1.0
R[~np.isfinite(R)] = 0.0

# ---------- K1 ----------
fri = [t for t, x in enumerate(days) if datetime.strptime(x, "%Y-%m-%d").weekday() == 4]
def k1(t_min, horizon):
    ent = np.array([t for t in fri if t >= t_min and t + horizon < T]); ex = ent + 10
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = Cf[ex] / Cf[ent] - 1.0
    buy = np.isfinite(C[ent]) & np.isfinite(C[ex]) & (C[ent] >= 3) & ~isST[ent] & (R[ent] < 0.095)
    hit = buy & np.isfinite(ret) & (ret >= 0.5)
    n, nh = int(buy.sum()), int(hit.sum())
    share = hit.sum(1) / np.maximum(buy.sum(1), 1)
    yrs = np.array([int(days[t][:4]) for t in ent])
    o = dict(W=len(ent), entry=f"{days[ent[0]]}..{days[ent[-1]]}", exit=f"{days[ex[0]]}..{days[ex[-1]]}",
             n=n, hit=nh, pct=nh/n*100, wmean=share.mean()*100, wmed=np.median(share)*100,
             wt=share.mean()/(share.std(ddof=1)/np.sqrt(len(share))),
             weeks_ge1=int((hit.sum(1) > 0).sum()), uniq=int((hit.sum(0) > 0).sum()), share=share)
    for lab, m in (("2021-23", yrs <= 2023), ("2024-26", yrs >= 2024)):
        o[lab] = (int(buy[m].sum()), int(hit[m].sum()), hit[m].sum()/buy[m].sum()*100)
    o["by_year"] = {int(y): (int(buy[yrs==y].sum()), int(hit[yrs==y].sum()),
                             hit[yrs==y].sum()/buy[yrs==y].sum()*100) for y in sorted(set(yrs.tolist()))}
    for c in (0.0025, 0.005, 0.01):
        h = buy & np.isfinite(ret) & (ret >= 0.5 + c)
        o[c] = (int(h.sum()), h.sum()/n*100)
    return o
def show(tag, p):
    print(f"K1 {tag}: W={p['W']} entries={p['entry']} exits={p['exit']} n={p['n']} hit={p['hit']} "
          f"pooled={p['pct']:.4f}% weekly_mean={p['wmean']:.4f}% weekly_median={p['wmed']:.4f}% "
          f"weekly_t_vs_0={p['wt']:.2f} weeks_ge1={p['weeks_ge1']}/{p['W']} unique_stocks={p['uniq']}")
    print(f"K1 {tag} seg: 2021-23 n={p['2021-23'][0]} hit={p['2021-23'][1]} {p['2021-23'][2]:.4f}% | "
          f"2024-26 n={p['2024-26'][0]} hit={p['2024-26'][1]} {p['2024-26'][2]:.4f}%")
    print(f"K1 {tag} by_year: " + " ".join(f"{y}:n={v[0]},hit={v[1]},{v[2]:.4f}%" for y, v in p["by_year"].items()))
    print(f"K1 {tag} after_cost_hit: " + " ".join(f"{c}:hit={p[c][0]}({p[c][1]:.4f}%)" for c in (0.0025, 0.005, 0.01)))
M, D1, D2, D3 = k1(250, 20), k1(60, 10), k1(250, 10), k1(60, 20)
for tag, p in (("MAIN(t>=250,t+20)", M), ("D1_old_panel(t>=60,t+10)", D1),
               ("D2_thr_only(t>=250,t+10)", D2), ("D3_hor_only(t>=60,t+20)", D3)):
    show(tag, p)
print(f"K1 RECON vs known 1519/687993=0.2208%: n diff={M['n']-687993:+d} hit diff={M['hit']-1519:+d} "
      f"pct diff={M['pct']-0.2208:+.4f}pp; vs rounded 0.22% diff={M['pct']-0.22:+.4f}pp (rounding only)")
if os.path.exists(P_OLD):
    s = pd.read_csv(P_OLD); on, oh = int(s["n_buy"].sum()), int(s["n_ge50"].sum())
    osh = s["share_ge50"].to_numpy(float)
    tw = (M["share"].mean()-osh.mean())/np.sqrt(M["share"].var(ddof=1)/len(M["share"])+osh.var(ddof=1)/len(osh))
    print(f"K1 OLD15 saved_csv(ref_only,rerunnability unverified): weeks={len(s)} n={on} hit={oh} "
          f"pooled={oh/on*100:.4f}% weekly_mean={osh.mean()*100:.4f}% weekly_median={np.median(osh)*100:.4f}%")
    print(f"K1 BRIDGE pooled%: old15 {oh/on*100:.4f}% -> D1 {D1['pct']:.4f}% ({D1['pct']-oh/on*100:+.4f}pp universe+realST) "
          f"-> MAIN {M['pct']:.4f}% ({M['pct']-D1['pct']:+.4f}pp panel t>=250/t+20); "
          f"D2 {D2['pct']:.4f}% D3 {D3['pct']:.4f}% (single-knob, small)")
    print(f"K1 BRIDGE n/hit: old15 {on}/{oh} -> D1 {D1['n']}/{D1['hit']} -> MAIN {M['n']}/{M['hit']}")
    print(f"K1 WELCH weekly MAIN vs old15: {M['wmean']:.4f}% vs {osh.mean()*100:.4f}% "
          f"diff={M['wmean']-osh.mean()*100:+.4f}pp t={tw:.2f} (weeks {M['W']} vs {len(s)})")
else:
    print("K1 OLD15 saved_csv missing: unverified")

# ---------- K2 ----------
didx = {x: i for i, x in enumerate(days)}; s0, e0 = didx["2021-01-04"], didx["2026-11-30"]
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R); valid = np.isfinite(C) & ~bad
yrs_all = np.array([int(x[:4]) for x in days])
lag = lambda a: np.vstack([np.zeros_like(a[:1]), a[:-1]])
def ew(name, sel_full):
    sel = sel_full[s0:e0+1]; cnt = sel.sum(1)
    daily = np.where(cnt > 0, (Rc[s0:e0+1]*sel).sum(1)/np.maximum(cnt, 1), 0.0)
    eq = np.cumprod(1+daily); yw = yrs_all[s0:e0+1]
    seg = {l: float(np.prod(1+daily[m])) for l, m in (("2021-23", yw <= 2023), ("2024-26", yw >= 2024))}
    by = {y: float(np.prod(1+daily[yw == y])) for y in range(2021, 2027)}
    wk = {}
    for i, v in enumerate(np.log1p(daily)):
        k = datetime.strptime(days[s0+i], "%Y-%m-%d").isocalendar()[:2]; wk[k] = wk.get(k, 0.0)+float(v)
    wl = np.array([wk[k] for k in sorted(wk)])
    o = dict(sel=sel, daily=daily, eq=eq, term=float(eq[-1]),
             mdd=float((eq/np.maximum.accumulate(eq)-1).min()), seg=seg, by=by,
             wt=float(wl.mean()/(wl.std(ddof=1)/np.sqrt(len(wl)))), nw=len(wl), wm=float(wl.mean()))
    print(f"K2 {name}: stock_days={int(sel.sum())} n_elig_mean={cnt.mean():.1f} min={int(cnt.min())} "
          f"max={int(cnt.max())} terminal_gross={o['term']:.4f} maxDD={o['mdd']:.4f} "
          f"seg2021-23={seg['2021-23']:.4f} seg2024-26={seg['2024-26']:.4f} "
          f"weekly_log_t={o['wt']:.2f} n_weeks={o['nw']} weekly_log_mean={o['wm']:.6f}")
    print(f"K2 {name} by_year: " + " ".join(f"{y}:{v:.4f}" for y, v in by.items()))
    return o
base = main[None, :] & valid
res = {k: ew(k, v) for k, v in {
    "FILT_same_day_nonST_Cf>=3(MAIN)": base & ~isST & (Cf >= 3),
    "ALL_valid_only": base,
    "NOST_same_day_only": base & ~isST,
    "PRICE_same_day_only": base & (Cf >= 3),
    "LAGPRICE_nonST_t_Cf[t-1]>=3": base & ~isST & lag(Cf >= 3),
    "LAGST_nonST[t-1]_Cf_t>=3": base & lag(~isST) & (Cf >= 3),
    "PIT_normative_t-1": main[None, :] & valid & lag(valid) & lag(~isST) & lag(Cf >= 3)}.items()}
F, PIT = res["FILT_same_day_nonST_Cf>=3(MAIN)"], res["PIT_normative_t-1"]
sel, daily, cnt = F["sel"], F["daily"], F["sel"].sum(1)
w_after = np.where(sel, (1.0/np.maximum(cnt,1))[:,None]*(1+Rc[s0:e0+1])/(1+daily)[:,None], 0.0)
tgt = np.zeros_like(w_after); tgt[:-1] = np.where(sel[1:], (1.0/np.maximum(cnt[1:],1))[:,None], 0.0)
turn = 0.5*np.abs(w_after-tgt).sum(1); turn[-1] = 0.0
months = {}
for i in range(len(daily)-1):
    months[days[s0+i][:7]] = months.get(days[s0+i][:7], 0.0)+float(turn[i])
print(f"K2 FILT turnover: total_oneway={turn.sum():.4f} months={len(months)} "
      f"mean_monthly={np.mean(list(months.values())):.4f} max_monthly={max(months.values()):.4f}")
ct = {}
for rate in (0.0025, 0.005, 0.01):
    eqc = F["eq"].copy()
    for i in range(len(daily)-1):
        if days[s0+i+1][:7] != days[s0+i][:7]:
            eqc[i:] *= (1-rate*months[days[s0+i][:7]])
    ct[rate] = float(eqc[-1])
    print(f"K2 FILT cost rate={rate:.2%}: terminal={eqc[-1]:.4f} "
          f"maxDD={float((eqc/np.maximum.accumulate(eqc)-1).min()):.4f} drag={eqc[-1]/F['term']:.4f}")
print(f"K2 RECON vs known gross 1.5202 / cost0.5% 1.4140: gross diff={F['term']-1.5202:+.4f} "
      f"cost0.5% diff={ct[0.005]-1.4140:+.4f} (4dp)")
print(f"K2 RECON vs known range 1.41-1.44: gross {F['term']:.4f} above range by {F['term']-1.44:+.4f}; "
      f"cost0.5% {ct[0.005]:.4f} inside range; ALL(v2 no-filter) {res['ALL_valid_only']['term']:.4f} "
      f"vs old-universe 1.4387 (TODO exam line) diff={res['ALL_valid_only']['term']-1.4387:+.4f}")
gap = F["term"]-PIT["term"]
print(f"K2 CALIBER_GAP FILT-PIT={gap:+.4f} ratio={F['term']/PIT['term']:.4f}; "
      f"lag-price-only explains {(F['term']-res['LAGPRICE_nonST_t_Cf[t-1]>=3']['term'])/gap*100:.2f}% of gap "
      f"(LAGPRICE {res['LAGPRICE_nonST_t_Cf[t-1]>=3']['term']:.4f}); "
      f"lag-ST-only explains {(F['term']-res['LAGST_nonST[t-1]_Cf_t>=3']['term'])/gap*100:.2f}% "
      f"(LAGST {res['LAGST_nonST[t-1]_Cf_t>=3']['term']:.4f}); residual to PIT after LAGPRICE "
      f"{res['LAGPRICE_nonST_t_Cf[t-1]>=3']['term']-PIT['term']:+.4f} (valid[t-1]+ST timing)")
for other in ("PIT_normative_t-1", "ALL_valid_only"):
    dd = F["daily"]-res[other]["daily"]
    print(f"K2 PAIRED FILT-{other}: mean={dd.mean()*100:+.4f}%/day "
          f"t={dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))):.2f} n_days={len(dd)}")
print(f"K2 WINDOW {days[s0]}..{days[e0]} trading_days={e0-s0+1}")
print("930 DONE trials=0 (frozen exam rerun + predefined bridges only)")
