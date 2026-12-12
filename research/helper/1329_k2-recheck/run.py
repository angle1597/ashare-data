#!/usr/bin/env python3
"""1329 K2 recheck: main-board equal-weight terminal 2021-01..2026-11 vs 1.41-1.44.
Original definition (HELPER_TODO exam K2 + orig K2 report 2026-12-11, frozen in
930/1122): v2 universe 3446 main-board incl delisted, daily EW rebalance,
FILT elig = valid[t] (C finite, |R|<=0.25) & ~isST[t] & Cf[t]>=3 (SAME-DAY
filter), gross no cost, 2021-01-04..2026-11-30 incl start-day return;
plus monthly one-way-turnover cost version (rate x monthly turnover deducted
month-end). Known: gross 1.5202, 0.5% cost 1.4140; 1.41-1.44 also = old
3223-universe ALL (valid only, no ST/price filter) gross 1.4387.
Parallel: engine mret (helper981 Panel: main & traded & ~bad daily mean Rc,
returns (start,end]) = 1.3572 to 2026-12-11. Bridge decomposition itemized.
Panel helper942 *_v3_ext.npz to 2026-12-11 (12-09..11 isST placeholder False
unverified). Cf=ffill close (split-adj only, dividend unverified), bad=|R|>0.25
excluded & Rc=0. trials=1, 0 search, paper only, no orders."""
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
C, Cf, R, Rc, isST, days, T, N = p.C, p.Cf, p.R, p.Rc, p.ISST, p.days, p.T, p.N
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(p.main.sum())}")
s0, e30, e11 = p.di["2021-01-04"], p.di["2026-11-30"], p.di["2026-12-11"]
yrs_all = np.array([int(x[:4]) for x in days])
lag = lambda a: np.vstack([np.zeros_like(a[:1]), a[:-1]])

def stats(name, daily, t0):
    """daily returns dated days[t0:t0+len]; print terminal/mdd/seg/year/weekly-t."""
    eq = np.cumprod(1+daily); yw = yrs_all[t0:t0+len(daily)]
    seg = [float(np.prod(1+daily[m])) for m in (yw <= 2023, yw >= 2024)]
    by = {y: float(np.prod(1+daily[yw == y])) for y in range(2021, 2027) if (yw == y).any()}
    wk = {}
    for i, v in enumerate(np.log1p(daily)):
        k = datetime.strptime(days[t0+i], "%Y-%m-%d").isocalendar()[:2]
        wk[k] = wk.get(k, 0.0) + float(v)
    wl = np.array([wk[k] for k in sorted(wk)])
    wt = wl.mean()/(wl.std(ddof=1)/np.sqrt(len(wl)))
    mdd = float((eq/np.maximum.accumulate(eq)-1).min())
    print(f"EW {name}: ndays={len(daily)} {days[t0]}..{days[t0+len(daily)-1]} terminal={eq[-1]:.4f} "
          f"maxDD={mdd:.4f} seg2021-23={seg[0]:.4f} seg2024-26={seg[1]:.4f} "
          f"weekly_log_t={wt:.2f} n_weeks={len(wl)} weekly_log_mean={wl.mean():.6f}")
    print(f"EW {name} by_year: " + " ".join(f"{y}:{v:.4f}" for y, v in by.items()))
    return dict(term=float(eq[-1]), eq=eq, daily=daily, mdd=mdd, seg=seg, by=by, wt=float(wt))

def ew_daily(sel, t0, ret_full=None):
    ret = (Rc if ret_full is None else ret_full)[t0:t0+len(sel)]
    cnt = sel.sum(1)
    return np.where(cnt > 0, (ret*sel).sum(1)/np.maximum(cnt, 1), 0.0), cnt

base = p.main[None, :] & p.valid
FILT = base & ~isST & (Cf >= 3)                      # K2 original same-day filter
NOST = base & ~isST                                  # drop price filter
ALL = base                                           # valid only (old-1.4387 caliber, v2)
PIT = p.main[None, :] & p.valid & lag(p.valid) & lag(~isST) & lag(Cf >= 3)
MRETSEL = p.main[None, :] & p.traded & ~p.bad       # engine mret pool

res = {}
# K2 original: incl start-day return, to 2026-11-30
for nm, sel in (("FILT_orig", FILT), ("NOST", NOST), ("ALL_valid", ALL), ("PIT_norm", PIT)):
    d, cnt = ew_daily(sel[s0:e30+1], s0)
    print(f"POOL {nm}: stock_days={int(sel[s0:e30+1].sum())} n_mean={cnt.mean():.1f} min={int(cnt.min())} max={int(cnt.max())}")
    res[nm] = stats(nm + "_incl_start_to2026-11-30", d, s0)
    res[nm]["sel"], res[nm]["cnt"] = sel[s0:e30+1], cnt
# FILT extended to 2026-12-11 (latest panel, same rule)
d, _ = ew_daily(FILT[s0:e11+1], s0); res["FILT_ext"] = stats("FILT_orig_incl_start_to2026-12-11", d, s0)
# engine mret: returns (start,end], verify vs p.mret
for lab, e in (("2026-11-30", e30), ("2026-12-11", e11)):
    d, cnt = ew_daily(MRETSEL[s0+1:e+1], s0+1)
    assert np.allclose(d, p.mret[s0+1:e+1]), "mret mismatch"
    print(f"POOL mret_to{lab}: stock_days={int(MRETSEL[s0+1:e+1].sum())} n_mean={cnt.mean():.1f} min={int(cnt.min())} max={int(cnt.max())}")
    res[f"mret_{lab}"] = stats(f"mret_engine_excl_start_to{lab}", d, s0+1)
# bad-return variant: include |R|>0.25 raw returns in mret pool (traded, unclipped)
d, _ = ew_daily((p.main[None, :] & p.traded)[s0+1:e30+1], s0+1, ret_full=R)
res["mret_badincl"] = stats("mret_pool_bad_included_rawR_to2026-11-30", d, s0+1)
nbad = int((p.main[None, :] & p.traded & p.bad)[s0+1:e30+1].sum())
print(f"BAD stock_days_in_mret_window={nbad} share={nbad/int(MRETSEL[s0+1:e30+1].sum()):.6f}")
# delisted proxy: gone = no trade in last 60 panel days; survivor variant of mret
gone = p.main & (p.traded[-60:].sum(0) == 0)
print(f"GONE proxy_last60_notrade n={int(gone.sum())} (suspension/delisting not distinguished, unverified)")
d, _ = ew_daily((MRETSEL & ~gone[None, :])[s0+1:e30+1], s0+1)
res["mret_surv"] = stats("mret_survivor_excl_gone_history_to2026-11-30", d, s0+1)
d, _ = ew_daily((FILT & ~gone[None, :])[s0:e30+1], s0)
res["FILT_surv"] = stats("FILT_excl_gone_history_to2026-11-30", d, s0)
# buy-and-hold EW (contrast to daily rebalance): traded at start close, Cf frozen after
bh_sel = p.main & p.traded[s0]
bh = np.nanmean(np.where(bh_sel[None, :], Cf[s0:e30+1]/Cf[s0][None, :], np.nan), axis=1)
print(f"BH buy_hold_EW n_start={int(bh_sel.sum())} terminal_to2026-11-30={bh[-1]:.4f} "
      f"maxDD={float((bh/np.maximum.accumulate(bh)-1).min()):.4f} (no rebalance, no new listings, gone frozen at last Cf, residual unverified)")

# K2 original monthly-turnover cost version (FILT, to 2026-11-30)
F = res["FILT_orig"]; sel, daily, cnt = F["sel"], F["daily"], F["cnt"]
w_after = np.where(sel, (1.0/np.maximum(cnt, 1))[:, None]*(1+Rc[s0:e30+1])/(1+daily)[:, None], 0.0)
tgt = np.zeros_like(w_after); tgt[:-1] = np.where(sel[1:], (1.0/np.maximum(cnt[1:], 1))[:, None], 0.0)
turn = 0.5*np.abs(w_after-tgt).sum(1); turn[-1] = 0.0
months = {}
for i in range(len(daily)-1):
    months[days[s0+i][:7]] = months.get(days[s0+i][:7], 0.0) + float(turn[i])
print(f"TURN FILT total_oneway={turn.sum():.4f} months={len(months)} mean_monthly={np.mean(list(months.values())):.4f} max_monthly={max(months.values()):.4f}")
cost_term = {}
for rate in (0.0025, 0.005, 0.01):
    eqc = F["eq"].copy()
    for i in range(len(daily)-1):
        if days[s0+i+1][:7] != days[s0+i][:7]:
            eqc[i:] *= (1-rate*months[days[s0+i][:7]])
    cost_term[rate] = float(eqc[-1])
    print(f"COST FILT_monthly_turnover rate={rate:.2%}: terminal={eqc[-1]:.4f} maxDD={float((eqc/np.maximum.accumulate(eqc)-1).min()):.4f} drag={eqc[-1]/F['term']:.4f}")
# one-roundtrip sensitivity (benchmark cost tiers otherwise n.a.: gross index,
# daily full-pool rebalance true cost not in definition / unverified)
for nm in ("FILT_orig", "mret_2026-11-30", "mret_2026-12-11"):
    t = res[nm]["term"]
    print(f"ROUNDTRIP {nm} gross={t:.4f} " + " ".join(f"minus{c:.2%}={t*(1-c):.4f}" for c in (0.0025, 0.005, 0.01)))

# bridge: FILT gross (Nov30, incl start) -> mret (Dec11, excl start), log steps
steps = []
d_excl = F["daily"][1:]                                   # drop start-day return
steps.append(("FILT_gross_orig_Nov30_incl_start", F["term"]))
steps.append(("excl_start_day_return_align_mret", float(np.prod(1+d_excl))))
for nm in ("NOST", "ALL_valid"):
    dd, _ = ew_daily({"NOST": NOST, "ALL_valid": ALL}[nm][s0+1:e30+1], s0+1)
    steps.append((f"drop_{'Cf>=3_same_day' if nm=='NOST' else 'nonST'}_to_{nm}", float(np.prod(1+dd))))
steps.append(("valid_to_traded~bad_mret_pool_Nov30", res["mret_2026-11-30"]["term"]))
steps.append(("extend_interval_to2026-12-11_mret", res["mret_2026-12-11"]["term"]))
tot = np.log(steps[-1][1]/steps[0][1])
print(f"BRIDGE total log {steps[0][1]:.4f}->{steps[-1][1]:.4f} dlog={tot:+.4f}")
for (n1, v1), (n2, v2) in zip(steps, steps[1:]):
    print(f"BRIDGE {n1}={v1:.4f} -> {n2}={v2:.4f} dlog={np.log(v2/v1):+.4f} share_of_total={np.log(v2/v1)/tot*100:.1f}%")
print(f"CHECK vs known: FILT gross diff={F['term']-1.5202:+.4f} cost0.5% diff={cost_term[0.005]-1.4140:+.4f} "
      f"PIT diff={res['PIT_norm']['term']-1.3380:+.4f} ALL diff={res['ALL_valid']['term']-1.3631:+.4f} "
      f"mretDec11 diff={res['mret_2026-12-11']['term']-1.3572:+.4f} (4dp)")
print(f"RANGE 1.41-1.44: FILT_gross={F['term']:.4f} above_by={F['term']-1.44:+.4f}; FILT_cost0.5%={cost_term[0.005]:.4f} inside={1.41<=cost_term[0.005]<=1.44}; "
      f"ALL_v2={res['ALL_valid']['term']:.4f} below_by={res['ALL_valid']['term']-1.41:+.4f}; mret_Nov30={res['mret_2026-11-30']['term']:.4f}")
print("CITED old3223 (orig K2 report, not recomputed here, old list not on panel, unverified): "
      "ALL_old=1.4387 FILT_old=1.5308; v2 ALL=1.3631 dlog=-0.0540, v2 FILT=1.5202 dlog=-0.0069")
print(f"DELIST effect mret survivor-vs-incl dlog={np.log(res['mret_surv']['term']/res['mret_2026-11-30']['term']):+.4f}; "
      f"FILT survivor-vs-incl dlog={np.log(res['FILT_surv']['term']/F['term']):+.4f}; "
      f"bad-included-vs-excluded dlog={np.log(res['mret_badincl']['term']/res['mret_2026-11-30']['term']):+.4f}")
dd = F["daily"] - res["PIT_norm"]["daily"]
print(f"PAIRED FILT-PIT mean={dd.mean()*100:+.4f}%/day t={dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))):.2f} n_days={len(dd)} (mechanical same-day selection, not alpha)")
print("NOTE1329 Dec09-11 isST placeholder False unverified affects only Dec extension ST filter; Cf split-adj only, dividend unverified; "
      "Cf>=3 not verified nominal price>=3; delisted final-crash completeness unverified; gone proxy unverified; "
      "old 3223 list not on panel, universe effect cited not recomputed; FILT same-day filter = selection bias, not tradable benchmark; paper only, no orders")
print("1329 DONE trials=1 (frozen K2 rerun + mret bridge decomposition, 0 search)")
