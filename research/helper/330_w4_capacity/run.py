#!/usr/bin/env python3
"""330: W4 capacity curve under per-ticket entry-day turnover cap.
W4 engine verbatim from helper-299: main board, point-in-time isST, t-1 limit-up
(>=9.5%) & t-2 not, rp60<=0.5, price>=3; t open 0.96-0.97 of prev close buy;
exit en+1 close (limit-down/missing extend). T+1 executable. Costs 0.25/0.5/1%.
Single position, full equity per trade (100-share lot rounding).

Capacity arms (frozen, mirroring helper-310): capital in {50k,200k,1,000k} CNY
x cap in {1%,2%,5%} of ENTRY-DAY turnover (bs_aligned_v2 amt, CNY), plus
unconstrained base at each capital and the original 10k base (299 replication).
  - ticket = equity multiplier on the 0.5%-cost track x capital (compounds);
  - if ticket > cap x entry-day turnover (or amt missing/zero, or lot=0):
    SKIP that candidate, try other same-day signals in random order
    (rng seed=20000+k); if none passes, NO trade that day, wait for the next
    signal day. No partial fills.
  - lot fraction f = floor(ticket/(open*100))*100*open/ticket, same f applied
    to all three cost tracks.
  - initial pick rng seed=k as in 299 (paired); paths diverge after first skip.
One sensitivity: 1,000k x 1% with ticket fixed at initial capital (no compounding).
Sell side uncapped. Entry-day turnover is not known at the 09:25 auction, so the
cap is an ex-post capacity diagnostic; t-1 turnover pass shares printed as the
executable proxy. Trials: 1 fixed rule x 13 arms + 3 sensitivities (fixed-ticket, t-1 turnover x2), no search.
"""
import os, json, math, hashlib, datetime as dt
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
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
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
      f"signal_days={len(sig)} (299: 247/186)")

# ---- pool turnover diagnostic (all signal events, fixed initial ticket) ----
ev_amt = np.array([AMT_BS[en, i] for en, idxs in sig.items() for i in idxs], float)
ev_amt_prev = np.array([AMT_BS[en-1, i] for en, idxs in sig.items() for i in idxs], float)
ok = np.isfinite(ev_amt) & (ev_amt > 0); okp = np.isfinite(ev_amt_prev) & (ev_amt_prev > 0)
print(f"POOL signal events n={len(ev_amt)} entry-day turnover CNY ok={int(ok.sum())} "
      f"p10={np.percentile(ev_amt[ok],10):.3g} med={np.median(ev_amt[ok]):.3g} "
      f"p90={np.percentile(ev_amt[ok],90):.3g}; t-1 med={np.median(ev_amt_prev[okp]):.3g}")
for capital in (50000, 200000, 1000000):
    print(f"POOL pass share fixed ticket={capital}: entry-day " +
          " ".join(f"cap{int(c*100)}%={np.mean(capital<=c*ev_amt[ok]):.4f}" for c in (0.01,0.02,0.05)) +
          " | t-1 " +
          " ".join(f"cap{int(c*100)}%={np.mean(capital<=c*ev_amt_prev[okp]):.4f}" for c in (0.01,0.02,0.05)))

# event return by entry-day turnover tercile (descriptive: what does the cap skip?)
ev_r_all = []
for en, idxs in sig.items():
    for i in idxs:
        x = exit_day(en, i, 1)
        if x and x > en: ev_r_all.append((AMT_BS[en, i], float(C[x, i]/O[en, i]-1)-0.005, int(days[en][:4])))
ev_r_all = np.array(ev_r_all)
qs = np.percentile(ev_r_all[:, 0], [33.333, 66.667])
for lab, m in (("amt_lo", ev_r_all[:, 0] <= qs[0]), ("amt_mid", (ev_r_all[:, 0] > qs[0]) & (ev_r_all[:, 0] <= qs[1])),
               ("amt_hi", ev_r_all[:, 0] > qs[1])):
    g = ev_r_all[m]
    print(f"EVENT_TERCILE {lab} n={len(g)} net_mean_05={g[:,1].mean():.4f} win_net={np.mean(g[:,1]>0):.3f} "
          f"amt_med={np.median(g[:,0]):.3g} share2026={np.mean(g[:,2]==2026):.3f}")
print(f"EVENT_ALL n={len(ev_r_all)} net_mean_05={ev_r_all[:,1].mean():.4f}")

def run_299():
    """Exact 299 engine: fixed 10k lot fraction, lot0 trade still blocks via tl/free."""
    out = []
    for cost in COSTS:
        terms = []; ntrs = []
        for sd in range(30):
            rng = np.random.default_rng(sd); tl = []; free = t0
            for en in sorted(sig):
                if en < free: continue
                idx = [i for i in sig[en] if np.isfinite(O[en, i])]
                if not idx: continue
                i = int(rng.choice(idx)); x = exit_day(en, i, 1)
                if x is None or x <= en: continue
                tl.append((en, x, i)); free = x+1
            eq = 1.0; taken = 0; free2 = -1
            for en, x, i in tl:
                if en < free2: continue
                sh = int(10000//(O[en, i]*100))*100
                f = sh*O[en, i]/10000 if sh > 0 else 0.0
                if f <= 0: continue
                eq *= 1+f*(float(C[x, i]/O[en, i]-1)-cost); taken += 1; free2 = x+1
            terms.append(eq); ntrs.append(taken)
        terms = np.array(terms)
        out.append(f"cost{cost}: med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} "
                   f"p90={np.percentile(terms,90):.4f} ntr_med={int(np.median(ntrs))}")
    print("REPL_299 exact engine " + " | ".join(out) + " (299: 5.3617/3.7996/1.9034, ntr 150)")
run_299()

def run_arm(capital, cap_frac=None, fixed_ticket=False, start=t0, end=t1, seeds=range(30), amt_lag=0):
    s = signals_w4(start, end) if (start, end) != (t0, t1) else sig
    fin = []; mdds = []; ntrs = []; all_trades = []; part = []; part_prev = []
    st = dict(attempts=0, skipped=0, repl_examined=0, repl_filled=0,
              nofill_days=0, amt_missing=0, lot0=0, sig_days_seen=0)
    skip_ev = []          # (yr, event net r) of skipped initial picks
    att_yr = {}; skip_yr = {}
    for sd in seeds:
        rng = np.random.default_rng(sd); rngr = np.random.default_rng(20000+sd)
        eq = np.ones(3); peak = np.ones(3); mdd = np.zeros(3)
        free = start; trades = []
        for en in sorted(s):
            if en < start or en >= end or en < free: continue
            idx = [i for i in s[en] if np.isfinite(O[en, i])]
            if not idx: continue
            st["sig_days_seen"] += 1
            first = int(rng.choice(idx))
            ticket = float(capital if fixed_ticket else eq[1]*capital)
            order = [first]
            if cap_frac is not None:
                rest = [i for i in idx if i != first]
                if rest: order += [int(rest[q]) for q in rngr.permutation(len(rest))]
            filled = None
            for pos, i in enumerate(order):
                if cap_frac is not None:
                    if pos == 0:
                        st["attempts"] += 1
                        att_yr[int(days[en][:4])] = att_yr.get(int(days[en][:4]), 0)+1
                    else: st["repl_examined"] += 1
                    a = AMT_BS[en-amt_lag, i]
                    if not (np.isfinite(a) and a > 0):
                        st["amt_missing"] += 1
                        if pos == 0: st["skipped"] += 1
                        continue
                    if ticket > cap_frac*a:
                        if pos == 0:
                            st["skipped"] += 1
                            skip_yr[int(days[en][:4])] = skip_yr.get(int(days[en][:4]), 0)+1
                            xx = exit_day(en, i, 1)
                            if xx and xx > en:
                                skip_ev.append((int(days[en][:4]), float(C[xx, i]/O[en, i]-1)-0.005))
                        continue
                sh = int(ticket//(O[en, i]*100))*100
                if sh <= 0:
                    st["lot0"] += 1
                    if cap_frac is not None and pos == 0: st["skipped"] += 1
                    continue
                x = exit_day(en, i, 1)
                if x is None or x <= en: continue
                filled = (i, x, sh*O[en, i]/ticket)
                if cap_frac is not None and pos > 0: st["repl_filled"] += 1
                break
            if filled is None:
                if cap_frac is not None: st["nofill_days"] += 1
                continue
            i, x, f = filled
            r = float(C[x, i]/O[en, i]-1)
            eq = eq*(1+f*(r-COSTS)); peak = np.maximum(peak, eq)
            mdd = np.minimum(mdd, eq/peak-1)
            trades.append(dict(en=en, entry=days[en], yr=int(days[en][:4]), f=float(f), r=r))
            a = AMT_BS[en, i]
            if np.isfinite(a) and a > 0: part.append(ticket/a)
            ap = AMT_BS[en-1, i]
            if np.isfinite(ap) and ap > 0: part_prev.append(ticket/ap)
            free = x+1
        fin.append(eq); mdds.append(mdd); ntrs.append(len(trades)); all_trades.append(trades)
    return dict(fin=np.array(fin), mdd=np.array(mdds), ntr=np.array(ntrs),
                trades=all_trades, part=np.array(part), part_prev=np.array(part_prev), st=st,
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
    if s["attempts"] == 0: return f"sig_days_seen/seed={s['sig_days_seen']/30:.1f}"
    return (f"attempts/seed={s['attempts']/30:.1f} skip_rate={s['skipped']/s['attempts']:.4f} "
            f"repl_examined/seed={s['repl_examined']/30:.1f} repl_filled/seed={s['repl_filled']/30:.1f} "
            f"nofill_days/seed={s['nofill_days']/30:.1f} amt_missing={s['amt_missing']} lot0={s['lot0']}")

ARMS = [("base_1wan", 10000, None, False)]
for capital in (50000, 200000, 1000000):
    ARMS.append((f"base_{capital//10000}wan", capital, None, False))
    for c in (0.01, 0.02, 0.05):
        ARMS.append((f"cap{capital//10000}wan_{int(c*100)}pct", capital, c, False))
ARMS.append(("sens_cap100wan_1pct_fixedticket", 1000000, 0.01, True))
LAG_ARMS = [("sens_cap100wan_1pct_tminus1amt", 1000000, 0.01), ("sens_cap100wan_2pct_tminus1amt", 1000000, 0.02)]

res = {}
for tag, capital, c, fx in ARMS:
    o = run_arm(capital, c, fx); res[tag] = o
    print(f"FULL {tag}: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)} {skipstr(o)}", flush=True)
print(f"EW main-board no cost {days[t0]}..{days[t1]} fin={float(np.prod(1+ew_r[t0:t1])):.4f} (299: 1.3009)")
for tag, capital, c, fx in ARMS:
    if c is None: continue
    o = res[tag]; se = o["skip_ev"]
    if len(se) == 0:
        print(f"SKIPPED {tag}: none"); continue
    by_yr = {y: round(o["skip_yr"].get(y, 0)/o["att_yr"][y], 4) for y in sorted(o["att_yr"])}
    print(f"SKIPPED {tag}: n_pooled={len(se)} event_net_mean_05={se[:,1].mean():.4f} "
          f"win_net={np.mean(se[:,1]>0):.3f} share2026={np.mean(se[:,0]==2026):.3f} "
          f"skip_rate_by_year={by_yr}")

for tag, capital, c, fx in ARMS:
    if c is not None: continue
    p = res[tag]["part"]; pp = res[tag]["part_prev"]
    print(f"PARTICIPATION {tag} filled trades n={len(p)} ticket/entry-day-turnover "
          f"med={np.median(p):.5f} p90={np.percentile(p,90):.5f} p99={np.percentile(p,99):.5f} "
          f"share>1%={np.mean(p>0.01):.4f} share>2%={np.mean(p>0.02):.4f} share>5%={np.mean(p>0.05):.4f} "
          f"| vs t-1 turnover med={np.median(pp):.5f} share>1%={np.mean(pp>0.01):.4f}")

for capital in (50000, 200000, 1000000):
    base = res[f"base_{capital//10000}wan"]
    for c in (0.01, 0.02, 0.05):
        tag = f"cap{capital//10000}wan_{int(c*100)}pct"; o = res[tag]
        for ci, cl in ((0, "0.25%"), (1, "0.5%"), (2, "1%")):
            dd_ = o["fin"][:, ci]-base["fin"][:, ci]
            print(f"PAIRED {tag}-base_{capital//10000}wan cost {cl}: diff_med={np.median(dd_):.4f} "
                  f"ratio_med={np.median(o['fin'][:,ci]/base['fin'][:,ci]):.4f} "
                  f"share_seeds_above_base={np.mean(dd_>0):.3f}")
o = res["sens_cap100wan_1pct_fixedticket"]; base = res["base_100wan"]
dd_ = o["fin"][:, 1]-base["fin"][:, 1]
print(f"PAIRED sens_cap100wan_1pct_fixedticket-base_100wan cost 0.5%: diff_med={np.median(dd_):.4f} "
      f"ratio_med={np.median(o['fin'][:,1]/base['fin'][:,1]):.4f} share_seeds_above_base={np.mean(dd_>0):.3f}")

# yearly factors (continuous run, 0.5%, median/p10 across seeds) for selected arms
for tag, capital, c in LAG_ARMS:
    o = run_arm(capital, c, amt_lag=1); res[tag] = o
    print(f"FULL {tag}: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)} {skipstr(o)}", flush=True)
    dd_ = o["fin"][:, 1]-res["base_100wan"]["fin"][:, 1]
    print(f"PAIRED {tag}-base_100wan cost 0.5%: diff_med={np.median(dd_):.4f} "
          f"ratio_med={np.median(o['fin'][:,1]/res['base_100wan']['fin'][:,1]):.4f} "
          f"share_seeds_above_base={np.mean(dd_>0):.3f}")
for tag in ("base_1wan", "base_5wan", "cap5wan_1pct", "base_20wan", "cap20wan_1pct",
            "base_100wan", "cap100wan_1pct", "cap100wan_2pct", "cap100wan_5pct"):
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

for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = didx[next(x for x in days if x >= a)]; e0 = max(i for i, x in enumerate(days) if x <= b)
    for tag, capital, c, fx in ARMS:
        o = run_arm(capital, c, fx, start=s0, end=e0)
        print(f"SEGMENT {seg} {tag} standalone 0.5%: {summ(o,1)} {skipstr(o)}", flush=True)

# weekly log returns: trade attributed to entry ISO week (299 method), calendar weeks
def wk_seedmean(o):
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
def wk_vec(o):
    per = wk_seedmean(o)
    return np.array([np.mean([w.get(k, 0.0) for w in per]) for k in allweeks])
ew_vec = np.array([ew_wk[k] for k in allweeks])
base_vec = {capital: wk_vec(res[f"base_{capital//10000}wan"]) for capital in (50000, 200000, 1000000)}
for tag, capital, c, fx in ARMS:
    w = wk_vec(res[tag])
    t1_, p1_ = stats.ttest_1samp(w-ew_vec, 0)
    line = (f"WEEKLY {tag} vs EW calendar weeks n={len(allweeks)} "
            f"mean_diff={np.mean(w-ew_vec):.5f} t={t1_:.2f} p={p1_:.4f}")
    if c is not None and capital in base_vec:
        bv = base_vec[capital]; t2_, p2_ = stats.ttest_1samp(w-bv, 0)
        line += f" | vs base_{capital//10000}wan mean_diff={np.mean(w-bv):.5f} t={t2_:.2f} p={p2_:.4f}"
    print(line)
# 299 replication check: median-seed base_1wan weekly t vs EW, intersection weeks only
terms = res["base_1wan"]["fin"][:, 1]
med_trades = res["base_1wan"]["trades"][int(np.argsort(terms)[15])]
w = {}
for tr in med_trades:
    y, m, dd_ = map(int, tr["entry"].split("-")); k = dt.date(y, m, dd_).isocalendar()[:2]
    w[k] = w.get(k, 0.0)+math.log(max(1e-12, 1+tr["f"]*(tr["r"]-0.005)))
ks = sorted(set(w) & set(ew_wk)); diff = np.array([w[k]-ew_wk[k] for k in ks])
print(f"WEEKLY_REPL base_1wan median-seed vs EW intersection weeks={len(ks)} "
      f"mean_diff={diff.mean():.4f} t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):.2f} (299: 120w 0.0177 t=3.12)")
print("NOTE: skip+same-day replacement, no partial fills; ticket=0.5%-track equity x capital "
      "unless fixedticket; entry-day turnover ex-post (unknown at auction), t-1 pass shares above; "
      "sell side uncapped; impact beyond cap / open-fill slippage 未核实; pooled trades overlap seeds.")
print("TRIALS: 1 fixed rule x 13 arms + 3 sensitivities, 30 seeds, 3 costs; no parameter search")
print("DONE 330")
