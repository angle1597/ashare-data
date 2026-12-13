#!/usr/bin/env python3
"""1615 data-leakage audit: W4 / 62-cold feature timestamps.

Static part: a feature table with (latest input index offset vs entry day,
clock time the input becomes knowable, decision deadline). Assertion:
knowable_time <= decision_deadline, else flagged. Clock codes within the
entry day t: 0 = t-1 close (15:00 previous day), 1 = t 09:25 auction end,
2 = t 14:57 closing-auction order deadline, 3 = t 15:00 close print.
A feature stamped 3 used for a t-close buy is same-day-close information:
the exact value is not knowable before the order deadline (only estimable
intraday), so it is flagged SAME_DAY_CLOSE, not silently passed.

Empirical part (if local panel exists): rebuild frozen 1596 features and
count how often the flagged same-day filters actually bind (gate above[t]
vs above[t-1], elig[t] recheck, sealed-LU exclusion, entry-day isST),
check qfq (forward-adjusted) price level vs raw close_bs for the price>=3
and amt20=Cf*V features, W4 entry-day isST, and fin pubDate boundary rows.
No new backtest, no parameter search. Missing panel -> static table only,
empirical counts marked unverified.
"""
import os, re, warnings
warnings.filterwarnings('ignore')
import numpy as np

# feature, leg, window/latest input, knowable clock, decision deadline, verdict
FEATURES = [
    ("62 mask r20=Cf[t-1]/Cf[t-21]-1 pct in elig[t-1]", "62", "t-21..t-1 close", 0, 2, "OK"),
    ("62 mask amt20=mean(Cf*V,t-20..t-1) pct in elig[t-1]", "62", "t-20..t-1 close/vol", 0, 2, "OK_TIME_qfq_level_see_below"),
    ("62 mask off60=Cf[t-1]/max(H,t-60..t-1)-1 pct in elig[t-1]", "62", "t-60..t-1 high/close", 0, 2, "OK"),
    ("62 elig[t-1]: traded,nhist>=120,bad60(|R|>25% t-61..t-1),amt20>0", "62", "up to t-1 close", 0, 2, "OK"),
    ("62 elig[t-1] price Cf[t-1]>=3 (qfq level)", "62", "t-1 qfq close", 0, 2, "LEAK_qfq_level_uses_future_adj_factor"),
    ("62 elig[t-1] ~isST[t-1]", "62", "t-1 ST status", 0, 2, "OK_if_isST_stamped_effective_day_unverified"),
    ("62 gate above[t]=EQW_lvl[t]>MA20(lvl[t-19..t])", "62", "t close, all main-board", 3, 2, "SAME_DAY_CLOSE"),
    ("62 entry recheck elig[t] (Cf[t]>=3,amt20/r20/off60/bad60/nhist at t)", "62", "t close/vol", 3, 2, "SAME_DAY_CLOSE"),
    ("62 entry traded[t] (V[t]>0 full day)", "62", "t full-day volume", 3, 2, "SAME_DAY_CLOSE_mostly_executability"),
    ("62 entry ~luS[t] sealed LU (R[t],Cf[t] vs H[t]) + substitute pick", "62", "t close/high", 3, 2, "SAME_DAY_CLOSE_executability_plus_substitution"),
    ("62 entry ~isST[t] (inside elig[t])", "62", "ST effective t, announced t-1 eve", 0, 2, "OK_if_effective_day_stamp_unverified"),
    ("62 exit defer dnS[exit]/halt, sell close", "62", "exit-day close/low", 3, 2, "SAME_DAY_CLOSE_executability"),
    ("W4 LU[t-1] R>=9.5%, ~LU[t-2],~LU[t-3] (strict)", "W4", "t-3..t-1 close", 0, 1, "OK"),
    ("W4 rp60[t-1]=(Cf-L60)/(H60-L60), H/L window t-60..t-1 incl LU day", "W4", "t-60..t-1 high/low/close", 0, 1, "OK_scale_invariant_to_qfq"),
    ("W4 ~isST[t-1], Cf[t-1]>=3, valid[t-1]", "W4", "t-1 status/qfq close", 0, 1, "price_LEAK_qfq_level_isST_unverified_stamp"),
    ("W4 open band O[t]/Cf[t-1] in [0.96,0.97], fill at O[t]", "W4", "t 09:25 auction print", 1, 1, "AUCTION_SIMULTANEOUS_lower_bound_not_enforceable_in_auction"),
    ("W4 lot fraction from O[t] (qfq open)", "W4", "t 09:25 auction print", 1, 1, "AUCTION_SIMULTANEOUS_qfq_level"),
    ("W4 entry-day isST[t] NOT checked", "W4", "-", 0, 1, "OMISSION_not_leakage"),
    ("W4 exit defer R<=-9.5%/halt at exit close", "W4", "exit-day close", 3, 2, "SAME_DAY_CLOSE_executability"),
    ("1608 netProfit latest pubDate<=signal(t-1)", "audit", "announcement date", 0, 2, "BOUNDARY_pubDate_eq_signal_intraday_timing_unverified"),
    ("1610 liqaShare last pubDate<=t-1 x close_bs[t-1] quintile t-1", "diag", "announcement date + t-1 raw close", 0, 2, "BOUNDARY_pubDate_eq_signal_unverified"),
    ("1609 seg_above[t]=lvl[t-1]>MA20[t-1]", "diag", "t-20..t-1", 0, 2, "OK"),
    ("1611 industry static snapshot 2026-12-11 applied 2021-26", "diag", "2026 classification", 3, 2, "LEAK_classification_diagnostic_only_not_frozen_leg"),
    ("1613 frozen params/centre chosen on full sample", "diag", "full sample", 3, 2, "SELECTION_pseudo_OOS_acknowledged"),
    ("1612 month/weekday of entry, 1614 counts", "diag", "calendar/no feature", 0, 2, "OK_posthoc_grouping_only"),
]
print("FEATURE_TIMING feature|leg|window|knowable_clock|decision_deadline|verdict")
for name, leg, win, know, dead, verdict in FEATURES:
    flag = "PASS" if know <= dead else "FLAG"
    print(f"FEATURE {flag} {name}|{leg}|{win}|knowable={know}|deadline={dead}|{verdict}")
nflag = sum(1 for f in FEATURES if f[3] > f[4])
print(f"FEATURE_SUMMARY total={len(FEATURES)} clock_flagged={nflag} "
      f"(clock codes 0=t-1close 1=t0925 2=t1457deadline 3=t1500close)")

# --- source-code evidence extraction (optional, local paths) ---
SRC = [os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1307/1596_task/run.py")] + \
      [os.path.expanduser(f"~/workspace/goals/goal-4/hidden_files/helper-1327-1213/{n}_task/run.py")
       for n in range(1605, 1615)]
PATS = [r"mask_?\[t-1\]", r"above\[t\]", r"elig\[t\]", r"luS\[t\]", r"LU\[t-1\]",
        r"rp60\[t-1\]", r"O\[t, cand\]", r"bisect_right\(pubs", r"searchsorted\(days_arr",
        r"sina_industry_members"]
for pat in PATS:
    hits = []
    for f in SRC:
        if not os.path.exists(f):
            continue
        for i, line in enumerate(open(f), 1):
            if re.search(pat, line):
                hits.append(f"{os.path.basename(os.path.dirname(f))}:{i}")
    print(f"SOURCE pattern={pat} hits={len(hits)} {' '.join(hits[:8])}"
          + ("" if hits else " UNVERIFIED_no_local_source"))

# --- empirical binding counts on frozen panel (optional) ---
W = os.path.expanduser("~/workspace/18w-work")
cache, bsf = f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"
if not (os.path.exists(cache) and os.path.exists(bsf)):
    print("EMPIRICAL UNVERIFIED panel missing; static table only")
    print("DONE")
    raise SystemExit

from numpy.lib.stride_tricks import sliding_window_view as sw
import pandas as pd
d = np.load(cache, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(bsf, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); CLOSE_BS = bs["close_bs"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
win = range(s0, e0)
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]}")

# gate timing: above[t] (entry-day close) vs above[t-1] (knowable pre-entry)
flip = [t for t in win if above[t] != above[t - 1]]
open_only_t = [t for t in win if above[t] and not above[t - 1]]
closed_only_t = [t for t in win if not above[t] and above[t - 1]]
print(f"GATE entry_days={e0-s0} above_t_days={int(sum(above[t] for t in win))} "
      f"above_tminus1_days={int(sum(above[t-1] for t in win))} flip_days={len(flip)} "
      f"open_only_by_t_close={len(open_only_t)} closed_only_by_t_close={len(closed_only_t)}")

# candidate funnel: which same-day filters bind
cand_mask = sum(int(mask[t - 1].sum()) for t in win)
cand_gate = sum(int(mask[t - 1].sum()) for t in win if above[t])
cand_gate_lag = sum(int(mask[t - 1].sum()) for t in win if above[t - 1])
cand_elig = sum(int((mask[t - 1] & traded[t] & elig[t]).sum()) for t in win if above[t])
cand_final = sum(int((mask[t - 1] & traded[t] & elig[t] & ~luS[t]).sum()) for t in win if above[t])
print(f"FUNNEL62 mask_tminus1_stockdays={cand_mask} after_gate_t={cand_gate} "
      f"after_gate_tminus1_counterfactual={cand_gate_lag} after_elig_t_recheck={cand_elig} "
      f"after_sealed_excl={cand_final}")
base = [(t, i) for t in win if above[t] for i in np.where(mask[t - 1])[0]]
nb = max(len(base), 1)
print(f"ENTRY_RECHECK base_mask_gate_stockdays={len(base)} "
      f"fail_elig_t={sum(1 for t,i in base if not elig[t,i])} "
      f"not_traded_t={sum(1 for t,i in base if not traded[t,i])} "
      f"isST_t={sum(1 for t,i in base if ISST[t,i])} "
      f"Cf_t_lt3={sum(1 for t,i in base if not Cf[t,i] >= 3)} "
      f"sealed_luS_t={sum(1 for t,i in base if luS[t,i])} "
      f"sealed_share={sum(1 for t,i in base if luS[t,i])/nb:.6f}")

# qfq level: C vs raw close_bs
with np.errstate(all="ignore"):
    ratio = np.where(np.isfinite(C) & np.isfinite(CLOSE_BS) & (CLOSE_BS > 0), C / CLOSE_BS, np.nan)
dev = np.nanmax(np.abs(ratio - 1), axis=0)
elig_noprice = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
               & (amt20 > 0) & main & (~ISST)
sd = elig_noprice[s0:e0]
qfq_excl = int((sd & (Cf[s0:e0] < 3) & (CLOSE_BS[s0:e0] >= 3)).sum())
qfq_incl = int((sd & (Cf[s0:e0] >= 3) & (CLOSE_BS[s0:e0] < 3)).sum())
print(f"QFQ syms_maxdev_gt1pct={int((dev > 0.01).sum())}/{N} "
      f"elig_except_price_stockdays_window={int(sd.sum())} "
      f"excluded_by_qfq_price_but_raw_ge3={qfq_excl} included_by_qfq_but_raw_lt3={qfq_incl} "
      f"amt20_uses_qfq_Cf_times_V_bs_amt_field_exists={'amt' in bs.files}")

# W4 strict signals + entry-day isST (unchecked) + open band count
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60b) / (H60b - L60b)
pre, sig, sig_isst_t, sig_qfq_price = 0, 0, 0, 0
for t in win:
    c = LU[t - 1] & ~LU[t - 2] & ~LU[t - 3] & main & valid[t - 1] & ~ISST[t - 1] \
        & (Cf[t - 1] >= 3) & np.isfinite(rp60[t - 1]) & (rp60[t - 1] <= 0.5)
    cand = np.where(c)[0]; pre += len(cand)
    if len(cand):
        op = O[t, cand] / Cf[t - 1, cand]
        keep = cand[(op >= 0.96) & (op <= 0.97)]
        sig += len(keep)
        sig_isst_t += int(ISST[t, keep].sum()) if len(keep) else 0
        sig_qfq_price += int((CLOSE_BS[t - 1, keep] < 3).sum()) if len(keep) else 0
print(f"W4 strict preband_candidates={pre} inband_signals={sig} "
      f"entry_day_isST_unchecked={sig_isst_t} raw_close_tminus1_lt3_despite_qfq_ge3={sig_qfq_price}")
print(f"ISST transitions_panel={int((ISST[1:] != ISST[:-1]).sum())} share={ISST.mean():.6f} "
      f"stamp_semantics=UNVERIFIED_effective_vs_announcement_day")

# fin pubDate boundary scale
finf = f"{W}/data/fin_bs.csv.gz"
if os.path.exists(finf):
    fin = pd.read_csv(finf, usecols=["pubDate", "statDate", "liqaShare", "netProfit"])
    dayset = set(days)
    on_day = fin["pubDate"].astype(str).str[:10].isin(dayset)
    print(f"FIN rows={len(fin)} pubDate_on_trading_day={int(on_day.sum())} "
          f"share={on_day.mean():.6f} pubDate_range={str(fin['pubDate'].min())[:10]}..{str(fin['pubDate'].max())[:10]} "
          f"intraday_release_time=UNVERIFIED")
else:
    print("FIN UNVERIFIED fin_bs.csv.gz missing")
print("DONE")
