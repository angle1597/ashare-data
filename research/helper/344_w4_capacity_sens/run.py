#!/usr/bin/env python3
"""344: W4 capacity-curve sensitivity - decomposition of terminal-value
change under turnover (participation) caps 1%/2%/5%.

W4 + capacity conventions frozen from helper-330 (verified vs repo report/run.py):
main board, point-in-time isST, t-1 limit-up (>=9.5%) & t-2 not, rp60<=0.5,
price>=3; t open 0.96-0.97 of prev close buy; exit en+1 close (limit-down/
missing extend), T+1 executable; single position, 100-share lots; ticket =
0.5%-cost-track equity x capital (compounds) unless fixed-ticket arm.
Cap test: ticket > cap x turnover(amt, CNY). Entry-day amt is ex-post
(unknown at 09:25 auction, 330 main); t-1 amt is the executable proxy.

Decomposition (nested counterfactuals, paired seeds, per-seed log identity):
  base -> skip-only (initial pick fails cap => no trade that day)
       -> skip+replace (330 rule: try other same-day signals, random order)
  log(replace/base) = log(skip/base) [pure skip] + log(replace/skip) [replacement]
  plus sensitivities: partial-fill instead of skip (trade cap*amt amount),
  fixed ticket (no compounding), entry-day vs t-1 amt timing.
Primary capital 1,000k CNY (only binding one in 330); 50k/200k entry-day
replace arms rerun as zero/small-effect check. Costs 0.25/0.5/1%.
Trials: 1 fixed rule, arms enumerated in output, no parameter search.
"""
import os, math, hashlib, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
for p in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""): h.update(b)
    print(f"INPUT {p} bytes={os.path.getsize(p)} sha256[:16]={h.hexdigest()[:16]}")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
didx = {x: i for i, x in enumerate(days)}
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60)/(H60-L60)
elig_ew = np.zeros_like(valid)
elig_ew[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_ew.sum(1)
ew_r = np.where(cnt > 0, np.where(elig_ew, R, 0).sum(1)/np.maximum(cnt, 1), 0.0); ew_r[0] = 0.0
COSTS = np.array([0.0025, 0.005, 0.01])

def exit_day(en, i, hold=1):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def preopen_cand(t):
    return np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                    & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
def signals_w4(t0, t1):
    sig = {}
    for t in range(max(t0, 2), t1):
        cand = preopen_cand(t)
        if len(cand):
            op = O[t, cand]/Cf[t-1, cand]
            keep = cand[(op >= 0.96) & (op <= 0.97)]
            if len(keep): sig[t] = [int(i) for i in keep]
    return sig

t0 = didx["2021-01-04"]; t1 = didx["2026-11-30"]
sig = signals_w4(t0, t1)
pre_total = sum(len(preopen_cand(t)) for t in range(t0, t1))
print(f"FUNNEL window {days[t0]}..{days[t1]} main_syms={int(main.sum())}/{N} "
      f"preopen_pool_cand_days={pre_total} signals={sum(len(v) for v in sig.values())} "
      f"signal_days={len(sig)} (330: 247/186)")

def run_arm(capital, cap_frac=None, mode="replace", fixed_ticket=False,
            start=t0, end=t1, amt_lag=0):
    """mode: replace (330) | skip (no same-day replacement) | partial
    (initial pick traded at min(ticket, cap*amt), no replacement)."""
    s = signals_w4(start, end) if (start, end) != (t0, t1) else sig
    fin = []; mdds = []; ntrs = []; all_trades = []
    st = dict(attempts=0, skipped=0, repl_filled=0, nofill_days=0,
              partial_trades=0, amt_missing=0, lot0=0)
    skip_ev = []  # (yr, net r at 0.5%) of skipped initial picks
    att_yr = {}; skip_yr = {}
    for sd in range(30):
        rng = np.random.default_rng(sd); rngr = np.random.default_rng(20000+sd)
        eq = np.ones(3); peak = np.ones(3); mdd = np.zeros(3)
        free = start; trades = []
        for en in sorted(s):
            if en < start or en >= end or en < free: continue
            idx = [i for i in s[en] if np.isfinite(O[en, i])]
            if not idx: continue
            first = int(rng.choice(idx))
            ticket = float(capital if fixed_ticket else eq[1]*capital)
            order = [first]
            if cap_frac is not None and mode == "replace":
                rest = [i for i in idx if i != first]
                if rest: order += [int(rest[q]) for q in rngr.permutation(len(rest))]
            filled = None
            for pos, i in enumerate(order):
                spend = ticket
                if cap_frac is not None:
                    if pos == 0:
                        st["attempts"] += 1
                        att_yr[int(days[en][:4])] = att_yr.get(int(days[en][:4]), 0)+1
                    a = AMT_BS[en-amt_lag, i]
                    if not (np.isfinite(a) and a > 0):
                        st["amt_missing"] += 1
                        if pos == 0:
                            st["skipped"] += 1
                            skip_yr[int(days[en][:4])] = skip_yr.get(int(days[en][:4]), 0)+1
                        continue
                    if ticket > cap_frac*a:
                        if mode == "partial":
                            spend = cap_frac*a
                        else:
                            if pos == 0:
                                st["skipped"] += 1
                                skip_yr[int(days[en][:4])] = skip_yr.get(int(days[en][:4]), 0)+1
                                xx = exit_day(en, i, 1)
                                if xx and xx > en:
                                    skip_ev.append((int(days[en][:4]),
                                                    float(C[xx, i]/O[en, i]-1)-0.005))
                            continue
                sh = int(spend//(O[en, i]*100))*100
                if sh <= 0:
                    st["lot0"] += 1
                    if cap_frac is not None and pos == 0 and mode != "partial":
                        pass  # already counted only if cap-failed; lot0 w/o cap fail rare
                    continue
                x = exit_day(en, i, 1)
                if x is None or x <= en: continue
                filled = (i, x, sh*O[en, i]/ticket)
                if cap_frac is not None and pos > 0: st["repl_filled"] += 1
                if mode == "partial" and spend < ticket: st["partial_trades"] += 1
                break
            if filled is None:
                if cap_frac is not None: st["nofill_days"] += 1
                continue
            i, x, f = filled
            r = float(C[x, i]/O[en, i]-1)
            eq = eq*(1+f*(r-COSTS)); peak = np.maximum(peak, eq)
            mdd = np.minimum(mdd, eq/peak-1)
            trades.append(dict(en=en, entry=days[en], yr=int(days[en][:4]), f=float(f), r=r))
            free = x+1
        fin.append(eq); mdds.append(mdd); ntrs.append(len(trades)); all_trades.append(trades)
    return dict(fin=np.array(fin), mdd=np.array(mdds), ntr=np.array(ntrs),
                trades=all_trades, st=st,
                skip_ev=np.array(skip_ev) if skip_ev else np.zeros((0, 2)),
                att_yr=att_yr, skip_yr=skip_yr)

def summ(o, ci=1):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)), 4), p10=round(float(np.percentile(f, 10)), 4),
                p90=round(float(np.percentile(f, 90)), 4),
                mdd_med=round(float(np.median(o["mdd"][:, ci])), 4),
                ntr_med=int(np.median(o["ntr"])))
def skipstr(o):
    s = o["st"]
    if s["attempts"] == 0: return "no cap test"
    return (f"attempts/seed={s['attempts']/30:.1f} skip_rate={s['skipped']/s['attempts']:.4f} "
            f"repl_filled/seed={s['repl_filled']/30:.1f} nofill_days/seed={s['nofill_days']/30:.1f} "
            f"partial/seed={s['partial_trades']/30:.1f} amt_missing={s['amt_missing']} lot0={s['lot0']}")

# ---- arms ----
ARMS = []  # (tag, capital, cap, mode, fixed, lag)
for capital in (50000, 200000):
    ARMS.append((f"base_{capital//10000}wan", capital, None, "replace", False, 0))
    for c in (0.01, 0.02, 0.05):
        ARMS.append((f"entry_replace_{capital//10000}wan_{int(c*100)}pct", capital, c, "replace", False, 0))
ARMS.append(("base_100wan", 1000000, None, "replace", False, 0))
for lag, lname in ((0, "entry"), (1, "tminus1")):
    for c in (0.01, 0.02, 0.05):
        for mode in ("skip", "replace", "partial"):
            ARMS.append((f"{lname}_{mode}_100wan_{int(c*100)}pct", 1000000, c, mode, False, lag))
        ARMS.append((f"{lname}_replace_fixedticket_100wan_{int(c*100)}pct", 1000000, c, "replace", True, lag))
print(f"ARMS n={len(ARMS)}: {[a[0] for a in ARMS]}")

res = {}
for tag, capital, c, mode, fx, lag in ARMS:
    o = run_arm(capital, c, mode, fx, amt_lag=lag); res[tag] = o
    print(f"FULL {tag}: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)} {skipstr(o)}", flush=True)
print(f"EW main-board no cost {days[t0]}..{days[t1]} fin={float(np.prod(1+ew_r[t0:t1])):.4f} (330: 1.3009)")
print("ANCHOR 330: base100 0.5% med 3.2831; entry replace 100wan 1/2/5% 4.457/6.2424/3.6001; "
      "tminus1 replace 1/2% 2.3158/2.7974; base5/20wan 3.2827/3.2775")

# ---- decomposition, paired per-seed log ratios (mean sums exactly) ----
def decomp(tag_num, tag_den, ci=1):
    lr = np.log(res[tag_num]["fin"][:, ci]/res[tag_den]["fin"][:, ci])
    return lr
for lag_name in ("entry", "tminus1"):
    for c in (1, 2, 5):
        sk = decomp(f"{lag_name}_skip_100wan_{c}pct", "base_100wan")
        rp = decomp(f"{lag_name}_replace_100wan_{c}pct", f"{lag_name}_skip_100wan_{c}pct")
        tot = decomp(f"{lag_name}_replace_100wan_{c}pct", "base_100wan")
        pa = decomp(f"{lag_name}_partial_100wan_{c}pct", "base_100wan")
        pa_vs_rep = decomp(f"{lag_name}_partial_100wan_{c}pct", f"{lag_name}_replace_100wan_{c}pct")
        fx = decomp(f"{lag_name}_replace_fixedticket_100wan_{c}pct", "base_100wan")
        print(f"DECOMP {lag_name} cap{c}% cost0.5% log-ratio vs base100: "
              f"total_replace mean={tot.mean():.4f} med={np.median(tot):.4f} | "
              f"pure_skip mean={sk.mean():.4f} med={np.median(sk):.4f} | "
              f"replacement mean={rp.mean():.4f} med={np.median(rp):.4f} | "
              f"identity_check_mean={sk.mean()+rp.mean()-tot.mean():.2e} | "
              f"partial_vs_base mean={pa.mean():.4f} med={np.median(pa):.4f} | "
              f"partial_vs_replace mean={pa_vs_rep.mean():.4f} med={np.median(pa_vs_rep):.4f} | "
              f"fixedticket_replace_vs_base mean={fx.mean():.4f} med={np.median(fx):.4f} | "
              f"share_seeds_replace_below_base={np.mean(tot<0):.3f}")
        for ci, cl in ((0, "0.25%"), (2, "1%")):
            tot_c = decomp(f"{lag_name}_replace_100wan_{c}pct", "base_100wan", ci)
            sk_c = decomp(f"{lag_name}_skip_100wan_{c}pct", "base_100wan", ci)
            print(f"DECOMP_COST {lag_name} cap{c}% cost{cl}: total mean={tot_c.mean():.4f} "
                  f"med={np.median(tot_c):.4f} pure_skip mean={sk_c.mean():.4f} "
                  f"replacement mean={tot_c.mean()-sk_c.mean():.4f}")
# timing sensitivity: t-1 vs entry, same cap/mode
for c in (1, 2, 5):
    for mode in ("skip", "replace", "partial"):
        lr = decomp(f"tminus1_{mode}_100wan_{c}pct", f"entry_{mode}_100wan_{c}pct")
        print(f"TIMING cap{c}% {mode}: log(tminus1/entry) mean={lr.mean():.4f} med={np.median(lr):.4f}")
# small capital paired diffs
for capital in (5, 20):
    for c in (1, 2, 5):
        lr = decomp(f"entry_replace_{capital}wan_{c}pct", f"base_{capital}wan")
        print(f"SMALLCAP {capital}wan cap{c}% entry_replace log-ratio mean={lr.mean():.4f} "
              f"med={np.median(lr):.4f} share_below={np.mean(lr<0):.3f}")

# skipped-event anatomy
for lag_name in ("entry", "tminus1"):
    for c in (1, 2, 5):
        o = res[f"{lag_name}_replace_100wan_{c}pct"]; se = o["skip_ev"]
        if len(se) == 0:
            print(f"SKIPPED {lag_name} cap{c}%: none"); continue
        by_yr = {y: round(o["skip_yr"].get(y, 0)/o["att_yr"][y], 4) for y in sorted(o["att_yr"])}
        print(f"SKIPPED {lag_name} cap{c}% replace-arm: n_pooled={len(se)} "
              f"event_net_mean_05={se[:,1].mean():.4f} win_net={np.mean(se[:,1]>0):.3f} "
              f"share2026={np.mean(se[:,0]==2026):.3f} skip_rate_by_year={by_yr}")

# yearly factors, key arms
KEY = ["base_100wan"] + [f"{ln}_replace_100wan_{c}pct" for ln in ("entry", "tminus1") for c in (1, 2, 5)]
for tag in KEY:
    yr = {}
    for y in range(2021, 2027):
        vals = []
        for trades in res[tag]["trades"]:
            v = 1.0
            for tr in trades:
                if tr["yr"] == y: v *= 1+tr["f"]*(tr["r"]-0.005)
            vals.append(v)
        yr[y] = (round(float(np.median(vals)), 4), round(float(np.percentile(vals, 10)), 4))
    print(f"YEARLY {tag} 0.5% med/p10: {yr}")

# segments standalone, key arms
seg_arms = [("base_100wan", 1000000, None, "replace", False, 0)] + \
    [(f"{ln}_replace_100wan_{c}pct", 1000000, c/100, "replace", False, lag)
     for ln, lag in (("entry", 0), ("tminus1", 1)) for c in (1, 2, 5)] + \
    [(f"{ln}_skip_100wan_{c}pct", 1000000, c/100, "skip", False, lag)
     for ln, lag in (("entry", 0), ("tminus1", 1)) for c in (1, 2, 5)]
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = didx[next(x for x in days if x >= a)]; e0 = max(i for i, x in enumerate(days) if x <= b)
    for tag, capital, c, mode, fx, lag in seg_arms:
        o = run_arm(capital, c, mode, fx, start=s0, end=e0, amt_lag=lag)
        print(f"SEGMENT {seg} {tag} standalone 0.5%: {summ(o,1)} {skipstr(o)}", flush=True)

# weekly t (330 method: seed-mean weekly log returns, calendar weeks)
def wk_vec(o):
    per = []
    for trades in o["trades"]:
        w = {}
        for tr in trades:
            y, m, dd_ = map(int, tr["entry"].split("-"))
            k = dt.date(y, m, dd_).isocalendar()[:2]
            w[k] = w.get(k, 0.0)+math.log(max(1e-12, 1+tr["f"]*(tr["r"]-0.005)))
        per.append(w)
    return per
ew_wk = {}
for t in range(t0, t1):
    y, m, dd_ = map(int, days[t].split("-")); k = dt.date(y, m, dd_).isocalendar()[:2]
    ew_wk[k] = ew_wk.get(k, 0.0)+math.log1p(ew_r[t])
allweeks = sorted(ew_wk)
def wk_arr(tag):
    per = wk_vec(res[tag])
    return np.array([np.mean([w.get(k, 0.0) for w in per]) for k in allweeks])
ew_vec = np.array([ew_wk[k] for k in allweeks]); base_vec = wk_arr("base_100wan")
for tag in KEY:
    w = wk_arr(tag)
    t1_, p1_ = stats.ttest_1samp(w-ew_vec, 0)
    line = (f"WEEKLY {tag} vs EW weeks n={len(allweeks)} mean_diff={np.mean(w-ew_vec):.5f} "
            f"t={t1_:.2f} p={p1_:.4f}")
    if tag != "base_100wan":
        t2_, p2_ = stats.ttest_1samp(w-base_vec, 0)
        line += f" | vs base_100wan mean_diff={np.mean(w-base_vec):.5f} t={t2_:.2f} p={p2_:.4f}"
    print(line)

print("NOTE: entry-day amt ex-post (unknown at auction); t-1 amt executable proxy; "
      "partial = initial pick only, spend=min(ticket,cap*amt), lot-rounded, no replacement; "
      "skip/replace/partial paths diverge after first cap failure (free-date + compounding), "
      "so components include path effects, not only the skipped trade itself; "
      "sell side uncapped; impact/slippage beyond cap 未核实; pooled skip events overlap seeds.")
print(f"TRIALS: 1 fixed W4 rule x {len(ARMS)} full-period arms + {len(seg_arms)} segment arms x2, "
      "30 seeds, 3 costs; decomposition counterfactuals pre-specified, no parameter search")
print("DONE 344")
