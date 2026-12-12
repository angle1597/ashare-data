#!/usr/bin/env python3
"""1122 K1/K2 exam recheck on latest panel (paper only, no orders, trials=1).
Definitions verbatim from HELPER_TODO exam lines K1/K2 as frozen in 930_item/run.py
(repo research/helper/930_item/, fetched via PAT 2026-12-12), panel swapped to
helper942 ext (cache_full5_v3_ext + bs_aligned_v3_ext, to 2026-12-11;
2026-12-09..11 isST placeholder False / amount,turnover NaN, unverified - 942).
Two endpoints each: (a) original window truncated (drift check vs known
K1 1519/687993=0.2208%, K2 gross 1.5202 / 0.5% cost 1.4140);
(b) same rule extended to latest panel (K1 t>=250,t+20<T_ext; K2 to 2026-12-11).
K1: Friday close t, buyable=C[t],C[t+10] finite, C[t]>=3, PIT non-ST at t,
R[t]<0.095; hit=Cf[t+10]/Cf[t]-1>=50%. Cf=ffill close, R=Cf/Cf_prev-1.
K2 FILT: daily EW rebalance, elig=valid[t](C finite,|R|<=0.25)&~isST[t]&Cf[t]>=3
(same-day filter, known selection bias); cost=rate*monthly one-way turnover
deducted at month end. PIT normative (t-1 filter) as control. No search/seeds."""
import hashlib, os
from datetime import datetime
import numpy as np, pandas as pd
BASE = os.path.expanduser("~/workspace/helper942")
P_CACHE = os.path.join(BASE, "cache_full5_v3_ext.npz")
P_BS = os.path.join(BASE, "bs_aligned_v3_ext.npz")
for p in (P_CACHE, P_BS):
    print(f"MANIFEST {p} sha256={hashlib.sha256(open(p,'rb').read()).hexdigest()} bytes={os.path.getsize(p)}")
d = np.load(P_CACHE, allow_pickle=False); b = np.load(P_BS, allow_pickle=False)
C = d["C"].astype(float); days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]; T, N = C.shape
isST = b["isST"].astype(bool)
assert list(b["days"].astype(str)) == [str(x) for x in d["days"]]
assert list(b["syms"].astype(str)) == syms
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
didx = {x: i for i, x in enumerate(days)}
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main_board_all={bool(main.all())} idx20261130={didx['2026-11-30']} idx20261211={didx['2026-12-11']}")
Cf = pd.DataFrame(C).ffill().to_numpy()
R = np.zeros((T, N))
with np.errstate(invalid="ignore", divide="ignore"):
    R[1:] = Cf[1:] / Cf[:-1] - 1.0
R[~np.isfinite(R)] = 0.0

# ---------- K1 ----------
fri = [t for t, x in enumerate(days) if datetime.strptime(x, "%Y-%m-%d").weekday() == 4]
def k1(ent_list):
    ent = np.array(ent_list); ex = ent + 10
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
             weeks_ge1=int((hit.sum(1) > 0).sum()), uniq=int((hit.sum(0) > 0).sum()))
    for lab, m in (("2021-23", yrs <= 2023), ("2024-26", yrs >= 2024)):
        o[lab] = (int(buy[m].sum()), int(hit[m].sum()), hit[m].sum()/buy[m].sum()*100)
    o["by_year"] = {int(y): (int(buy[yrs==y].sum()), int(hit[yrs==y].sum()),
                             hit[yrs==y].sum()/buy[yrs==y].sum()*100) for y in sorted(set(yrs.tolist()))}
    for c in (0.0025, 0.005, 0.01):
        h = buy & np.isfinite(ret) & (ret >= 0.5 + c)
        o[c] = (int(h.sum()), h.sum()/n*100)
    # last-3 entries detail (extension rows)
    o["tail"] = [(days[ent[i]], int(buy[i].sum()), int(hit[i].sum())) for i in range(max(0,len(ent)-3), len(ent))]
    return o
def show(tag, p):
    print(f"K1 {tag}: W={p['W']} entries={p['entry']} exits={p['exit']} n={p['n']} hit={p['hit']} "
          f"pooled={p['pct']:.4f}% weekly_mean={p['wmean']:.4f}% weekly_median={p['wmed']:.4f}% "
          f"weekly_t_vs_0={p['wt']:.2f} weeks_ge1={p['weeks_ge1']}/{p['W']} unique_stocks={p['uniq']}")
    print(f"K1 {tag} seg: 2021-23 n={p['2021-23'][0]} hit={p['2021-23'][1]} {p['2021-23'][2]:.4f}% | "
          f"2024-26 n={p['2024-26'][0]} hit={p['2024-26'][1]} {p['2024-26'][2]:.4f}%")
    print(f"K1 {tag} by_year: " + " ".join(f"{y}:n={v[0]},hit={v[1]},{v[2]:.4f}%" for y, v in p["by_year"].items()))
    print(f"K1 {tag} after_cost_hit: " + " ".join(f"{c}:hit={p[c][0]}({p[c][1]:.4f}%)" for c in (0.0025, 0.005, 0.01)))
    print(f"K1 {tag} tail_entries: " + " ".join(f"{a}:n={n},hit={h}" for a, n, h in p["tail"]))
# original: T_v2=1500 -> t>=250, t+20<1500 ; extended: t+20<T_ext ; sens: t+10<T_ext
K_TRUNC = k1([t for t in fri if t >= 250 and t + 20 < 1500])
K_EXT   = k1([t for t in fri if t >= 250 and t + 20 < T])
K_SENS  = k1([t for t in fri if t >= 250 and t + 10 < T])
show("TRUNC_orig_window(t>=250,t+20<1500)", K_TRUNC)
show("EXT_latest(t>=250,t+20<T_ext)", K_EXT)
show("SENS_t+10<T_ext(not_orig_def)", K_SENS)
print(f"K1 DRIFT trunc vs known 1519/687993=0.2208%: n diff={K_TRUNC['n']-687993:+d} hit diff={K_TRUNC['hit']-1519:+d} "
      f"pct diff={K_TRUNC['pct']-0.2208:+.4f}pp; vs rounded 0.22% diff={K_TRUNC['pct']-0.22:+.4f}pp")
print(f"K1 EXT vs trunc: dW={K_EXT['W']-K_TRUNC['W']:+d} dn={K_EXT['n']-K_TRUNC['n']:+d} dhit={K_EXT['hit']-K_TRUNC['hit']:+d} "
      f"dpct={K_EXT['pct']-K_TRUNC['pct']:+.4f}pp; ext vs 0.22% diff={K_EXT['pct']-0.22:+.4f}pp")

# ---------- K2 ----------
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R); valid = np.isfinite(C) & ~bad
yrs_all = np.array([int(x[:4]) for x in days])
lag = lambda a: np.vstack([np.zeros_like(a[:1]), a[:-1]])
s0 = didx["2021-01-04"]
def ew(name, sel_full, e0):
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
    print(f"K2 {name} to={days[e0]}: stock_days={int(sel.sum())} n_elig_mean={cnt.mean():.1f} min={int(cnt.min())} "
          f"max={int(cnt.max())} terminal_gross={o['term']:.4f} maxDD={o['mdd']:.4f} "
          f"seg2021-23={seg['2021-23']:.4f} seg2024-26={seg['2024-26']:.4f} "
          f"weekly_log_t={o['wt']:.2f} n_weeks={o['nw']} weekly_log_mean={o['wm']:.6f}")
    print(f"K2 {name} to={days[e0]} by_year: " + " ".join(f"{y}:{v:.4f}" for y, v in by.items()))
    return o
base = main[None, :] & valid
DEFS = {
    "FILT_same_day_nonST_Cf>=3(MAIN)": base & ~isST & (Cf >= 3),
    "ALL_valid_only": base,
    "PIT_normative_t-1": main[None, :] & valid & lag(valid) & lag(~isST) & lag(Cf >= 3)}
res = {}
for e_lab, e0 in (("2026-11-30", didx["2026-11-30"]), ("2026-12-11", didx["2026-12-11"])):
    for k, v in DEFS.items():
        res[(k, e_lab)] = ew(k, v, e0)
def filt_cost(e_lab, e0):
    F = res[("FILT_same_day_nonST_Cf>=3(MAIN)", e_lab)]
    sel, daily, cnt = F["sel"], F["daily"], F["sel"].sum(1)
    w_after = np.where(sel, (1.0/np.maximum(cnt,1))[:,None]*(1+Rc[s0:e0+1])/(1+daily)[:,None], 0.0)
    tgt = np.zeros_like(w_after); tgt[:-1] = np.where(sel[1:], (1.0/np.maximum(cnt[1:],1))[:,None], 0.0)
    turn = 0.5*np.abs(w_after-tgt).sum(1); turn[-1] = 0.0
    months = {}
    for i in range(len(daily)-1):
        months[days[s0+i][:7]] = months.get(days[s0+i][:7], 0.0)+float(turn[i])
    print(f"K2 FILT turnover to={e_lab}: total_oneway={turn.sum():.4f} months={len(months)} "
          f"mean_monthly={np.mean(list(months.values())):.4f} max_monthly={max(months.values()):.4f} "
          f"last_month={sorted(months)[-1]}:{months[sorted(months)[-1]]:.4f}")
    ct = {}
    for rate in (0.0025, 0.005, 0.01):
        eqc = F["eq"].copy()
        for i in range(len(daily)-1):
            if days[s0+i+1][:7] != days[s0+i][:7]:
                eqc[i:] *= (1-rate*months[days[s0+i][:7]])
        ct[rate] = float(eqc[-1])
        print(f"K2 FILT cost to={e_lab} rate={rate:.2%}: terminal={eqc[-1]:.4f} "
              f"maxDD={float((eqc/np.maximum.accumulate(eqc)-1).min()):.4f} drag={eqc[-1]/F['term']:.4f}")
    return ct
ct30 = filt_cost("2026-11-30", didx["2026-11-30"])
ct11 = filt_cost("2026-12-11", didx["2026-12-11"])
F30 = res[("FILT_same_day_nonST_Cf>=3(MAIN)", "2026-11-30")]
F11 = res[("FILT_same_day_nonST_Cf>=3(MAIN)", "2026-12-11")]
P30 = res[("PIT_normative_t-1", "2026-11-30")]; P11 = res[("PIT_normative_t-1", "2026-12-11")]
print(f"K2 DRIFT trunc vs known gross 1.5202 / cost0.5% 1.4140: gross diff={F30['term']-1.5202:+.4f} "
      f"cost0.5% diff={ct30[0.005]-1.4140:+.4f} cost0.25% diff={ct30[0.0025]-1.4661:+.4f} cost1% diff={ct30[0.01]-1.3150:+.4f} (4dp)")
print(f"K2 EXT to2026-12-11: gross={F11['term']:.4f} (vs trunc {F11['term']-F30['term']:+.4f}, factor {F11['term']/F30['term']:.4f}) "
      f"cost0.25%={ct11[0.0025]:.4f} cost0.5%={ct11[0.005]:.4f} cost1%={ct11[0.01]:.4f}; "
      f"vs range 1.41-1.44: gross above by {F11['term']-1.44:+.4f}, cost0.5% inside={1.41<=ct11[0.005]<=1.44}")
print(f"K2 PIT control: trunc={P30['term']:.4f} (known 1.3380 diff={P30['term']-1.3380:+.4f}) ext={P11['term']:.4f}; "
      f"ALL trunc={res[('ALL_valid_only','2026-11-30')]['term']:.4f} ext={res[('ALL_valid_only','2026-12-11')]['term']:.4f}")
for e_lab in ("2026-11-30", "2026-12-11"):
    dd = res[("FILT_same_day_nonST_Cf>=3(MAIN)", e_lab)]["daily"] - res[("PIT_normative_t-1", e_lab)]["daily"]
    print(f"K2 PAIRED FILT-PIT to={e_lab}: mean={dd.mean()*100:+.4f}%/day t={dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))):.2f} n_days={len(dd)}")
print("NOTE1122 Dec09-11 isST placeholder False unverified (942) affects K2 ext elig/ST filter those 3d and K1 sens exit only; "
      "K1 ext entry/exit do not reach Dec09-11; delisted final-crash completeness unverified; Cf>=3 not verified nominal price; "
      "FILT same-day filter = selection bias, not tradable benchmark; paper only, no orders")
print("1122 DONE trials=1 (frozen K1/K2 rerun, trunc drift check + latest-panel extension, 0 search)")
