"""1781 ST dai/zhai boundary-day audit, 20-stock manual reconciliation.
Engine elig/mask/gate/candidate definitions verbatim from 1765/1777_task/run.py
(62 single-ticket cold pool): base_elig=traded&hist>=120&bad60==0&finite r20/off60
&main&~ISST[t]; elig=base&RAW>=3&amt20>0; mask=elig&(r20 pct>0.6)&(amt pct<=0.2)
&(off60 pct<=0.2) within elig; gate above[t]=eqw_lvl[t]>ma20[t], eqw from main&
traded&~bad daily mean return (ST NOT excluded from gate universe);
candidate entry day t: above[t-1] & mask[t-1] & traded[t] & elig[t], buy t close.
Audit only: no backtest, no parameter search, no passing verdict (292).
Sample: all isST transitions with boundary day in [2021-01-04,2026-11-30],
10 dai (F->T) + 10 zhai (T->F), evenly spaced chronologically (deterministic,
positions floor((j+0.5)*M/10)), no cherry-picking. Full-matrix assertions too.
isST matrix provenance/announcement-vs-effective date: not in files -> unverified;
indirect check via +-5% ST price-limit behaviour of returns on boundary days.
"""
import os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
from collections import Counter

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"window={days[s0]}..{days[e0]} ndays={e0-s0+1} isST_day_med={np.median(ISST[s0:e0+1].sum(1)):.0f}")

# ---- engine features verbatim (1765/1777) ----
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, el):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
       & (pct_within(off60, elig) <= 0.2)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)   # gate universe: ST included
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
# candidate entry-day matrix cand[t,i]
cand = np.zeros_like(mask)
cand[1:] = above[:-1, None] & mask[:-1] & traded[1:] & elig[1:]

# ---- full-matrix no-lookahead assertions (window) ----
sl = slice(s0, e0+1)
print(f"ASSERT elig_and_isST_same_day={int((elig[sl]&ISST[sl]).sum())} "
      f"mask_and_isST_same_day={int((mask[sl]&ISST[sl]).sum())} "
      f"cand_entry_and_isST_entryday={int((cand[sl]&ISST[sl]).sum())} "
      f"cand_entry_and_isST_signalday={int((cand[s0:e0+1]&ISST[s0-1:e0]).sum())} "
      f"cand_total={int(cand[sl].sum())} cand_days={int((cand[sl].sum(1)>0).sum())}")
# gate causality: above[t-1] recomputed from mret[:t] only (truncation) equals full
ok_gate = 0; chk_gate = 0
for t in range(s0, e0+1, 37):  # every 37th entry day, deterministic
    lv = np.cumprod(1+mret[:t]); ma_t = pd.Series(lv).rolling(20).mean().values
    chk_gate += 1; ok_gate += int(bool(lv[-1] > ma_t[-1]) == bool(above[t-1]))
print(f"ASSERT gate_above[t-1]_truncation_recompute match={ok_gate}/{chk_gate} "
      f"(above uses lvl/ma20 ending t-1 only; mret[t] not used)")
print(f"NOTE gate universe includes ST stocks (m=main&traded&~bad, no ~ISST): "
      f"ST share of gate members med={np.median((m&ISST)[sl].sum(1)/m[sl].sum(1)):.4f}")

# ---- all boundary events in window ----
trans = np.diff(ISST.astype(int), axis=0)  # trans[t-1]=change into day t
events = []  # (t_boundary, i, kind) kind +1 dai, -1 zhai
for t in range(s0, e0+1):
    for i in np.where(trans[t-1] != 0)[0]:
        if main[i]: events.append((t, int(i), int(trans[t-1, i])))
dai = [e for e in events if e[2] == 1]; zhai = [e for e in events if e[2] == -1]
print(f"EVENTS window dai={len(dai)} zhai={len(zhai)} total={len(events)} "
      f"distinct_stocks={len(set(e[1] for e in events))}")
for y in range(2021, 2027):
    print(f"EVENTS_YEAR {y} dai={sum(1 for e in dai if days[e[0]][:4]==str(y))} "
          f"zhai={sum(1 for e in zhai if days[e[0]][:4]==str(y))}")
# boundary mechanics over ALL events
def ev_stats(ev, name):
    n = len(ev)
    tr_b = sum(traded[t, i] for t, i, _ in ev); tr_bm1 = sum(traded[t-1, i] for t, i, _ in ev)
    el_b = sum(elig[t, i] for t, i, _ in ev); el_bm1 = sum(elig[t-1, i] for t, i, _ in ev)
    mk_b = sum(mask[t, i] for t, i, _ in ev); mk_bm1 = sum(mask[t-1, i] for t, i, _ in ev)
    cd_b = sum(cand[t, i] for t, i, _ in ev)                      # entry ON boundary day
    cd_bp1 = sum(cand[t+1, i] for t, i, _ in ev if t+1 <= e0)    # entry day after
    print(f"EVSTAT {name} n={n} traded_b-1={tr_bm1} traded_b={tr_b} elig_b-1={el_bm1} elig_b={el_b} "
          f"mask_b-1={mk_bm1} mask_b={mk_b} cand_entry_b={cd_b} cand_entry_b+1={cd_bp1}")
ev_stats(dai, "dai"); ev_stats(zhai, "zhai")
# dai during would-be hold: entered t_b-1 (cand) then dai at t_b; engine exit has no isST check
print(f"HOLD dai_next_day_after_cand_entry={sum(1 for t,i,_ in dai if cand[t-1,i])} "
      f"dai_within_10d_after_cand_entry={sum(1 for t,i,_ in dai if cand[max(s0,t-10):t,i].any())} "
      f"(exit rule traded&~dnS only, dnS=R<=-9.5%: ST -5% limit-down would NOT defer sale)")
# indirect date-alignment check: ST +-5% limit vs returns (traded days, window, main)
st_day = ISST[sl] & traded[sl] & main[None, :]; ns_day = (~ISST[sl]) & traded[sl] & main[None, :]
r_st = R[sl][st_day]; r_ns = R[sl][ns_day]
print(f"LIMITCHK ST_days n={len(r_st)} share_|R|>5.5%={np.mean(np.abs(r_st)>0.055):.4f} "
      f"share_R>9.5%={np.mean(r_st>0.095):.4f} | nonST n={len(r_ns)} share_|R|>5.5%={np.mean(np.abs(r_ns)>0.055):.4f}")
for name, ev in [("dai_day", dai), ("zhai_day", zhai), ("dai_day-1", [(t-1, i, k) for t, i, k in dai]),
                 ("zhai_day-1", [(t-1, i, k) for t, i, k in zhai])]:
    rr = np.array([R[t, i] for t, i, _ in ev if traded[t, i]])
    if len(rr) == 0:
        print(f"LIMITCHK {name} traded_n=0 (all suspended that day)"); continue
    print(f"LIMITCHK {name} traded_n={len(rr)} share_|R|>5.5%={np.mean(np.abs(rr)>0.055):.4f} "
          f"R_med={np.median(rr):.4f} R_p10={np.percentile(rr,10):.4f} R_p90={np.percentile(rr,90):.4f}")
# suspension gap: last traded day before boundary; elig/mask there
for name, ev in [("dai", dai), ("zhai", zhai)]:
    gaps, el_lt, mk_lt, none_lt = [], 0, 0, 0
    for t, i, _ in ev:
        lt = t-1
        while lt >= 0 and not traded[lt, i]: lt -= 1
        if lt < 0: none_lt += 1; continue
        gaps.append(t-lt); el_lt += elig[lt, i]; mk_lt += mask[lt, i]
    gaps = np.array(gaps)
    print(f"GAP {name} last_traded_gap_days med={np.median(gaps):.0f} p90={np.percentile(gaps,90):.0f} "
          f"max={gaps.max()} gap==2(1 suspension day)={int((gaps==2).sum())}/{len(gaps)} "
          f"elig_lasttraded={el_lt} mask_lasttraded={mk_lt} no_prior_trade={none_lt}")

# ---- deterministic 20-stock sample: 10 dai + 10 zhai evenly spaced ----
def pick(ev, k=10):
    ev = sorted(ev); M = len(ev)
    return [ev[int((j+0.5)*M/k)] for j in range(k)]
sample = [("dai", e) for e in pick(dai)] + [("zhai", e) for e in pick(zhai)]
print(f"SAMPLE rule=10dai+10zhai evenly spaced chronologically from dai={len(dai)}/zhai={len(zhai)}")
for n, (kind, (t, i, _)) in enumerate(sample, 1):
    cells = []
    for dt in (-2, -1, 0, 1, 2):
        tt = t+dt
        cells.append(f"{days[tt]}:ST{int(ISST[tt,i])}/tr{int(traded[tt,i])}/"
                     f"px{RAW[tt,i]:.2f}/el{int(elig[tt,i])}/mk{int(mask[tt,i])}/"
                     f"gate{int(above[tt])}/cand{int(cand[tt,i])}/R{R[tt,i]:+.3f}")
    # verdict per mechanics
    if kind == "dai":
        v = f"elig_b=0 by ~ISST (actual {int(elig[t,i])}); cand_entry_b={int(cand[t,i])} " \
            f"(mask_b-1={int(mask[t-1,i])} cannot enter on dai day)"
    else:
        v = f"mask_b-1=0 by ISST_b-1 (actual {int(mask[t-1,i])}); cand_entry_b={int(cand[t,i])} " \
            f"elig_b={int(elig[t,i])} earliest_signal=b earliest_entry=b+1 cand_b+1={int(cand[t+1,i]) if t+1<=e0 else 'NA'}"
    print(f"ROW{n:02d} {kind} {syms[i]} boundary={days[t]} | " + " ".join(cells) + f" | {v}")
bad_rows = [n for n, (kind, (t, i, _)) in enumerate(sample, 1)
            if cand[t, i] or (kind == "dai" and elig[t, i]) or (kind == "zhai" and mask[t-1, i])]
print(f"SAMPLE_VERDICT rows={len(sample)} boundary_violations={len(bad_rows)} {bad_rows}")
print("TRIALS param_search=0 backtests=0 audit_only=1 sample=20 events_all="
      f"{len(events)}")
print("NOTE1781 isST effective-date provenance unverified (matrix only, no announcement "
      "dates in files); if matrix date were announcement date not effective date, "
      "boundary would shift 1 day - LIMITCHK is indirect evidence only; "
      "entry-day elig[t] uses t close RAW/traded/isST, buy at t close (engine "
      "convention, close-auction executability unverified); hold-period dai has no "
      "isST exit check and ST 5% limit-down does not trigger dnS deferral; "
      "gate universe includes ST (by construction, causal t-1). No passing verdict.")
