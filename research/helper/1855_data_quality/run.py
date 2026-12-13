"""1855 data-quality audit: missing / adjustment / suspension-fill, impact per item.
Panel cache_full5_v2.npz (OHLCV adj) + bs_aligned_v2.npz (isST/amt/close_bs raw),
loading/window/main-board verbatim 1844: 2021-01-04..2026-11-30.
Audit only: no data change, no passing verdict (292). 62 anchor 0.5% med must=2.3442
(1844 engine) or stop; one sensitivity cell: drop resume-gap return (no ffill in P).
Financials: no such field in either npz -> reported absent, not imputed."""
import os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMTBS = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
sl = slice(s0, e0+1); nd = e0-s0+1; yrs = np.array([int(x[:4]) for x in days])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={nd} cells_main={nd*int(main.sum())}")
print(f"FIELDS cache={list(d.files)} bs={list(bs.files)} financials_field_present=False")

mi = np.where(main)[0]
def W_(A): return A[sl][:, mi]
# in-life mask: between first and last finite C within full panel, clipped to window
finC = np.isfinite(C)
first = np.where(finC.any(0), np.argmax(finC, 0), T); last = T-1-np.argmax(finC[::-1], 0)
tt = np.arange(T)[:, None]
inlife_full = finC.any(0)[None, :] & (tt >= first[None, :]) & (tt <= last[None, :])
inlife = W_(inlife_full); traded_w = W_(traded)
print(f"LIFE stocks_ever_finiteC={int(finC[:,mi].any(0).sum())}/{len(mi)} inlife_cells={int(inlife.sum())} inlife_share_of_cells={inlife.mean():.4f} "
      f"pre_first_cells={int((W_(tt<first[None,:])).sum())} post_last_cells={int((W_(tt>last[None,:])).sum())} "
      f"first_after_win_start={int((first[mi]>s0).sum())} last_before_win_end={int((last[mi]<e0).sum())}")

# ---- per-field missing ----
fields = dict(O=O, C=C, H=H, L=L, V=V, close_bs=RAW, amt=AMTBS)
for name, A in fields.items():
    a = W_(A); miss = ~np.isfinite(a)
    print(f"MISS {name} miss={int(miss.sum())} miss_rate={miss.mean():.4f} miss_inlife={int((miss&inlife).sum())} "
          f"miss_inlife_rate={float((miss&inlife).sum()/inlife.sum()):.4f} miss_on_traded={int((miss&traded_w).sum())} "
          f"miss_on_traded_rate={float((miss&traded_w).sum()/traded_w.sum()):.4f} zero={int((a==0).sum())} neg={int((a<0).sum())} "
          f"zero_on_traded={int(((a==0)&traded_w).sum())}")
print(f"MISS isST dtype=bool miss_unobservable=True true={int(W_(ISST).sum())} true_rate={W_(ISST).mean():.4f} "
      f"true_on_traded_rate={float((W_(ISST)&traded_w).sum()/traded_w.sum()):.4f} note=False_default_indistinguishable_from_missing_UNVERIFIED")
print(f"MISS financials field_absent=True miss_rate=1.0000_of_panel_fields note=no_eps_roe_etc_in_either_npz_UNVERIFIED_source_elsewhere")
# joint patterns on traded / inlife
o,c,h,l,v = W_(O),W_(C),W_(H),W_(L),W_(V)
print(f"JOINT traded_cells={int(traded_w.sum())} traded_share_cells={traded_w.mean():.4f} traded_share_inlife={float(traded_w.sum()/inlife.sum()):.4f} "
      f"Cfin_Vmiss_or_zero={int((np.isfinite(c)&~(np.nan_to_num(v)>0)).sum())} Cmiss_Vpos={int((~np.isfinite(c)&(np.nan_to_num(v)>0)).sum())} "
      f"OHLC_all_finite_rate={float((np.isfinite(o)&np.isfinite(c)&np.isfinite(h)&np.isfinite(l)).mean()):.4f} "
      f"amt_missing_or_zero_on_traded={int((traded_w&~(np.isfinite(W_(AMTBS))&(W_(AMTBS)>0))).sum())} "
      f"amt_missing_or_zero_on_traded_rate={float((traded_w&~(np.isfinite(W_(AMTBS))&(W_(AMTBS)>0))).sum()/traded_w.sum()):.4f}")
# OHLC consistency on finite cells
allf = np.isfinite(o)&np.isfinite(c)&np.isfinite(h)&np.isfinite(l)
print(f"OHLC finite={int(allf.sum())} H_lt_L={int((allf&(h<l)).sum())} O_outside_HL={int((allf&((o>h*1.000001)|(o<l*0.999999))).sum())} "
      f"C_outside_HL={int((allf&((c>h*1.000001)|(c<l*0.999999))).sum())} nonpos_price={int((allf&((o<=0)|(c<=0)|(h<=0)|(l<=0))).sum())} "
      f"H_eq_L_rate_finite={float((allf&(h==l)).sum()/allf.sum()):.4f}")

# ---- suspension / ffill ----
nontr_inlife = inlife & ~traded_w
print(f"SUSP inlife_nontraded={int(nontr_inlife.sum())} share_inlife={float(nontr_inlife.sum()/inlife.sum()):.4f} "
      f"Cmiss_inlife={int((inlife&~np.isfinite(c)).sum())} Cfin_but_Vbad_inlife={int((inlife&np.isfinite(c)&~traded_w).sum())} "
      f"stocks_with_any_susp={int(nontr_inlife.any(0).sum())} susp_days_per_stock_med={float(np.median(nontr_inlife.sum(0))):.1f} "
      f"susp_days_per_stock_p90={float(np.percentile(nontr_inlife.sum(0),90)):.1f} max={int(nontr_inlife.sum(0).max())}")
# gap runs within life (window-clipped)
runs = []
for j in range(nontr_inlife.shape[1]):
    x = nontr_inlife[:, j]; dd = np.diff(np.concatenate([[0], x.view(np.int8), [0]]))
    st = np.where(dd == 1)[0]; en = np.where(dd == -1)[0]; runs.extend((en-st).tolist())
runs = np.array(runs) if runs else np.array([0])
print(f"SUSP_RUNS n_runs={len(runs)} len_med={float(np.median(runs)):.1f} len_mean={runs.mean():.2f} len_p90={float(np.percentile(runs,90)):.1f} "
      f"max={int(runs.max())} runs_ge5={int((runs>=5).sum())} runs_ge20={int((runs>=20).sum())} runs_ge60={int((runs>=60).sum())} "
      f"days_in_runs_ge20={int(runs[runs>=20].sum())} days_in_runs_ge20_share_susp={float(runs[runs>=20].sum()/max(nontr_inlife.sum(),1)):.4f}")
cf_w = W_(Cf)
print(f"FFILL Cf_finite_rate={float(np.isfinite(cf_w).mean()):.4f} filled_cells_Cmiss_Cffin={int((~np.isfinite(c)&np.isfinite(cf_w)).sum())} "
      f"filled_share_cells={float((~np.isfinite(c)&np.isfinite(cf_w)).mean()):.4f} filled_inlife={int((inlife&~np.isfinite(c)&np.isfinite(cf_w)).sum())} "
      f"filled_share_inlife={float((inlife&~np.isfinite(c)&np.isfinite(cf_w)).sum()/inlife.sum()):.4f} "
      f"Cf_still_nan={int((~np.isfinite(cf_w)).sum())} note=filled_price_flat_R0_until_resume_gap_lands_in_one_day")
for y in range(2021, 2027):
    m = yrs[sl] == y
    print(f"YEAR {y} ndays={int(m.sum())} traded_share_inlife={float(traded_w[m].sum()/inlife[m].sum()):.4f} "
          f"C_miss_rate={float((~np.isfinite(c[m])).mean()):.4f} isST_true_rate={float(W_(ISST)[m].mean()):.4f}")

# ---- |R|>25% anomalies (1844 R: Cf ratio, resume gap included) ----
r_w = W_(R); bad_w = W_(bad)
prev_traded = np.zeros_like(traded_w); prev_traded[1:] = traded_w[:-1]
# gap length before each cell: days since last traded (window-local approx via full panel)
gap = np.zeros((T, N), int); last_tr = np.full(N, -10**9)
for t in range(T):
    gap[t] = t - last_tr; last_tr = np.where(traded[t], t, last_tr)
gap_w = W_(gap)
pos = bad_w & (r_w > 0); neg = bad_w & (r_w < 0)
print(f"BAD25 n={int(bad_w.sum())} rate_cells={bad_w.mean():.6f} rate_traded={float(bad_w.sum()/traded_w.sum()):.6f} "
      f"pos={int(pos.sum())} neg={int(neg.sum())} stocks_affected={int(bad_w.any(0).sum())} "
      f"max_R={float(r_w.max()):.4f} min_R={float(r_w.min()):.4f} "
      f"on_traded={int((bad_w&traded_w).sum())} on_nontraded={int((bad_w&~traded_w).sum())} "
      f"prev_day_traded={int((bad_w&prev_traded).sum())} after_gap_ge2={int((bad_w&(gap_w>=2)).sum())} "
      f"isST_on_bad={int((bad_w&W_(ISST)).sum())}")
for thr in [0.105, 0.15, 0.20, 0.25, 0.50, 1.00]:
    print(f"TAIL absR_gt_{thr} n={int((np.abs(r_w)>thr).sum())} pos={int((r_w>thr).sum())} neg={int((r_w<-thr).sum())}")
for y in range(2021, 2027):
    m = yrs[sl] == y
    print(f"BAD25_YEAR {y} n={int(bad_w[m].sum())} pos={int(pos[m].sum())} neg={int(neg[m].sum())}")
# top anomalies
idx = np.argsort(-np.abs(r_w), axis=None)[:10]
for k in idx:
    i, j = np.unravel_index(k, r_w.shape)
    print(f"BAD25_TOP {days[s0+i]} {syms[mi[j]]} R={r_w[i,j]:.4f} gap_days_since_traded={int(gap_w[i,j])} isST={bool(W_(ISST)[i,j])} "
          f"C={c[i,j]:.4f} RAW={W_(RAW)[i,j]:.4f}")
print("NOTE_BAD25 62_engine_zeroes_bad_in_Rc_and_excludes_stock_61d_via_bad60; cause_per_event_UNVERIFIED(IPO_resume_adjustment_error_not_distinguished)")

# ---- adjustment factor jumps: f = C_adj / close_bs_raw ----
raw_w = W_(RAW)
with np.errstate(invalid="ignore", divide="ignore"):
    F = np.where(np.isfinite(C) & np.isfinite(RAW) & (RAW > 0), C/RAW, np.nan)
f_w = W_(F)
both = np.isfinite(f_w)
print(f"ADJF both_finite_rate={both.mean():.4f} f_pct=" + " ".join(
    f"p{p}={float(np.nanpercentile(f_w,p)):.4f}" for p in [0,1,5,25,50,75,95,99,100]) +
    f" f_le0={int((f_w<=0).sum())} Cfin_RAWmiss={int((np.isfinite(c)&~np.isfinite(raw_w)).sum())} RAWfin_Cmiss={int((np.isfinite(raw_w)&~np.isfinite(c)).sum())}")
# consecutive traded days both t,t-1 (full panel then window): factor jump
consec = traded & np.vstack([np.zeros((1,N),bool), traded[:-1]])
with np.errstate(invalid="ignore", divide="ignore"):
    Fj = np.full_like(F, np.nan); Fj[1:] = F[1:]/F[:-1]-1
    Rraw = np.full_like(C, np.nan); Rraw[1:] = RAW[1:]/RAW[:-1]-1
fj_w = W_(Fj); cons_w = W_(consec); rr_w = W_(Rraw)
ok = cons_w & np.isfinite(fj_w)
print(f"ADJJUMP consec_traded_pairs={int(ok.sum())} jump_abs_med={float(np.median(np.abs(fj_w[ok]))):.6f} "
      f"jump_abs_p99={float(np.percentile(np.abs(fj_w[ok]),99)):.4f} jump_abs_max={float(np.abs(fj_w[ok]).max()):.4f}")
for thr in [0.001, 0.01, 0.05, 0.10, 0.25]:
    n = int((ok & (np.abs(fj_w) > thr)).sum())
    print(f"ADJJUMP abs_gt_{thr} n={n} rate_consec={n/max(ok.sum(),1):.6f} stocks={int((ok&(np.abs(fj_w)>thr)).any(0).sum())}")
print(f"ADJJUMP_MID abs_in_(0.001,0.10]_n={int((ok&(np.abs(fj_w)>0.001)&(np.abs(fj_w)<=0.10)).sum())} "
      f"note=bimodal_either_float_noise_or_gt10pct_no_dividend_sized_steps_mechanism_UNVERIFIED")
diff = r_w - rr_w; okd = ok & np.isfinite(diff)
print(f"ADJ_VS_RAW consec_pairs={int(okd.sum())} absdiff_med={float(np.median(np.abs(diff[okd]))):.6f} "
      f"absdiff_gt_1pp={int((okd&(np.abs(diff)>0.01)).sum())} absdiff_gt_5pp={int((okd&(np.abs(diff)>0.05)).sum())} "
      f"absdiff_gt_25pp={int((okd&(np.abs(diff)>0.25)).sum())} note=exdiv_split_factor_steps_are_legitimate_not_errors_per_se_UNVERIFIED_per_event")
idx = np.argsort(-np.where(ok, np.abs(fj_w), -1), axis=None)[:5]
for k in idx:
    i, j = np.unravel_index(k, fj_w.shape)
    print(f"ADJJUMP_TOP {days[s0+i]} {syms[mi[j]]} fjump={fj_w[i,j]:.4f} R_adj={r_w[i,j]:.4f} R_raw={rr_w[i,j]:.4f}")

# ---- 62 anchor + ffill sensitivity (1844 engine verbatim, current arm, 0.5%) ----
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
base_elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & main & (~ISST)
elig_b = base_elig & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        ix = np.where(elig[t])[0]
        if len(ix) < 300: continue
        o = np.argsort(np.argsort(x[t, ix])); Pp[t, ix] = (o+0.5)/len(ix)
    return Pp
P = np.cumprod(1+Rc, axis=0)
# sensitivity: no-ffill return stream: R=0 unless traded both t and t-1 (resume gap dropped)
R_alt = np.where(traded & np.vstack([np.zeros((1,N),bool), traded[:-1]]), Rc, 0.0)
P_alt = np.cumprod(1+R_alt, axis=0)
m_ = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
mask = elig_b & (pct_within(r20, elig_b) > 0.6) & (pct_within(amt_raw, elig_b) <= 0.2) & (pct_within(off60, elig_b) <= 0.2)
cands = [None]*T
for t in range(s0, e0):
    if not above[t-1]: continue
    ix = np.where(mask[t-1] & traded[t] & elig_b[t])[0]
    if len(ix): cands[t] = ix
print(f"FUNNEL62 elig_days_med={np.median(elig_b[s0:e0].sum(1)):.0f} cand_days={sum(1 for x in cands[s0:e0] if x is not None)} "
      f"cand_pool_total={sum(len(x) for x in cands[s0:e0] if x is not None)}")

def run62(k, cost, PP):
    cash = 1.0; hold = -1; ent = 0; exd = 0; pend = -1
    eq = np.zeros(e0-s0+1); ntr = 0; hold_days = 0; hold_nontraded = 0; exit_defer = 0
    for t in range(s0, e0+1):
        if hold >= 0:
            hold_days += 1
            if not traded[t, hold]: hold_nontraded += 1
            if t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
                if t > exd: exit_defer += 1
                r = PP[t, hold]/PP[ent, hold]-1; cash *= (1+r-cost); ntr += 1; hold = -1
        if t < e0:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                hold = pend; ent = t; exd = t+10; pend = -1
            if cands[t] is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cands[t]]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                i = cl[0]
                if luS[t, i]:
                    rest = [x for x in cl[1:] if not luS[t, x]]
                    if rest: pend = rest[0]
                else:
                    hold = i; ent = t; exd = t+10
        eq[t-s0] = cash*PP[t, hold]/PP[ent, hold] if hold >= 0 else cash
    return eq, ntr, hold_days, hold_nontraded, exit_defer

for name, PP in [("current_ffill", P), ("no_ffill_gap_dropped", P_alt)]:
    fins = []; sts = []
    for k in range(30):
        eq, ntr, hd, hnt, xd = run62(k, 0.005, PP); fins.append(eq[-1]); sts.append((ntr, hd, hnt, xd))
    fins = np.array(fins)
    print(f"CELL62 {name} cost=0.005 med={np.median(fins):.4f} p10={np.percentile(fins,10):.4f} p90={np.percentile(fins,90):.4f} "
          f"min={fins.min():.4f} max={fins.max():.4f} trades_med={np.median([s[0] for s in sts]):.0f} "
          f"hold_days_med={np.median([s[1] for s in sts]):.0f} hold_nontraded_med={np.median([s[2] for s in sts]):.0f} "
          f"hold_nontraded_share_pooled={sum(s[2] for s in sts)/max(sum(s[1] for s in sts),1):.4f} exit_defer_med={np.median([s[3] for s in sts]):.0f}")
    if name == "current_ffill": fin_cur = fins
    else:
        pdiff = fins - fin_cur
        print(f"DIFF62 no_ffill-current med_diff={np.median(fins)-np.median(fin_cur):.4f} med_ratio={np.median(fins)/np.median(fin_cur):.4f} "
              f"paired_diff_med={np.median(pdiff):.4f} paired_p10={np.percentile(pdiff,10):.4f} paired_p90={np.percentile(pdiff,90):.4f} "
              f"frac_seeds_alt_gt={(pdiff>0).mean():.4f} frac_equal={(np.abs(pdiff)<1e-12).mean():.4f}")
ok = abs(np.median(fin_cur) - 2.3442) < 0.00005
print(f"ANCHOR62 current_0.5med={np.median(fin_cur):.4f} must=2.3442 match={ok}")
if not ok: print("STOP anchor mismatch"); raise SystemExit(1)
print("TRIALS1855 audit_cells=1 sensitivity(no_ffill_gap_dropped) x30 seeds cost0.5 only; new_param_search=0; thresholds descriptive frozen(|R|>25% from engine, adj jump 0.1/1/5/10/25%); no split-half, no passing verdict (292)")
print("NOTE1855 sensitivity isolates return-stream only: candidates/eligibility/entry-exit dates identical, P_alt zeroes return on any day not traded both t,t-1 so resume gap vanishes (understates true gap P&L both signs); ffill mark itself cannot change terminal since exit is on traded day (or window end) - impact runs through resume-gap inclusion + feature windows r20/off60/hi60 built on Cf/Hf (feature channel NOT isolated, UNVERIFIED magnitude)")
