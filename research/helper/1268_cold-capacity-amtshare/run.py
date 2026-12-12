#!/usr/bin/env python3
"""1268 cold-pool (maskA v2, no eps) capital capacity: single-position cap as
share of entry-day amount. Descriptive only, paper only, no orders.
Frozen: main-board 3446 incl delisted, PIT isST excl, price>=3, listed>=120d,
bad60==0; elig r20 pct>0.6 & off60 pct<=0.2 & amt20 pct<=0.2 (maskA, 62);
gate main-board EW>MA20 judged t-1, entry t close, 8 slots hold10 close sell,
sealed limit-up excl / limit-down & suspension defer, pool>free slots random
pick (981 run_cold). Window 2021-01-04..2026-12-11, 30 seeds, anchor cost
0.5% (0.25/1% for P2 table). Panel 942 ext (2026-12-09..11 isST placeholder
False, amount missing, unverified).

Capacity model (written dead here, same for every cell):
  grid S in {1e4,1e5,1e6,1e7} yuan initial capital x f in {1%,3%,5%}.
  Intended position at entry t in slot j: intended = S * cap_j, where cap_j is
  the slot's normalized cash wealth at entry (slots start 1/8, drift with own
  trades, never rebalanced across slots; this is exactly 981 run_cold cap).
  Limit = f * Amt_entry_yuan. Invested = min(intended, limit), w=invested/
  intended. Excess (1-w) stays as zero-return cash INSIDE the same slot for the
  whole holding period: no reallocation to other slots/candidates, slot stays
  occupied 10d even if w is tiny, picks/exit timing unchanged (so the trade
  list is identical in every cell). At exit cap_j *= 1 + w*(r - 0.5%): the
  0.5% round-trip cost is charged only on the invested part. Mark-to-market
  cap_j*((1-w)+w*P_t/P_ent). Next intended uses the recombined cap_j, so a
  constrained slot grows slower and its later intended shrinks relative to the
  unconstrained path (self-correcting fill, cash-drag path effect).
  Exit-day amount is NOT capped (sell-side participation/impact unverified).
  100-share lot rounding NOT modelled (binds most at S=1e4; that cell is an
  upper bound). Entry is at t close but Amt is the full day t amount: this is
  a descriptive participation proxy, not an executable close-auction rule;
  panel Amt also excludes our own hypothetical trade from the denominator.

Amount caliber: primary = panel AMT (bs amt, yuan, true traded amount).
amt20 in maskA is engine caliber 20d mean of Cf*V (V in lots, suspended=0),
so yuan ~= 100*engine only when Cf is unadjusted; Cf is adjusted, hence
Cf*V*100 understates true amount for adjusted stocks (entry-day ratio
AMT/(Cf*V*100) printed below). Sensitivity grid repeats all 12 cells with
Amt=Cf*V*100 (engine-consistent). Where AMT is missing/non-positive at entry
(2026-12-09/10 entries; AMT missing 2026-12-09..11, unverified) primary falls
back to Cf*V*100 for that entry and counts it; a fallback=unconstrained
sensitivity for the tightest cell is printed. Auction/close impact beyond the
fixed 0.5% cost is unverified and not modelled. Offline, local npz only."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, mdd, stats, weekly_log

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} nret={len(ret_dates)}")
    AMT = p.AMT
    CFV = p.Cf * np.nan_to_num(p.V) * 100.0          # engine Cf*V, yuan approx
    AMTc = np.where(p.traded, p.Cf*np.nan_to_num(p.V), 0.0)
    cs = np.cumsum(AMTc, 0, dtype=float); amt20 = cs.copy()
    amt20[20:] = cs[20:] - cs[:-20]; amt20 = amt20/20  # engine units, as 981/1263

    def run_cold_meta(seed):
        """981 run_cold verbatim at 0.5% + entry/exit events with slot index."""
        rng = np.random.default_rng(seed); K = 8
        cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros(b-a+1); trades = []; entries = []
        for t in range(a, b+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                    r = p.P[t, i]/p.P[ent[j], i]-1; cap[j] *= (1+r-0.005)
                    trades.append((ent[j], t, i, float(r), j)); hold[j] = -1
            if t < b and p.above[t-1]:
                cand = np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
                free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
                cl = [int(i) for i in cand if i not in held]
                if free and cl:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+10
                        entries.append((t, j, int(i)))
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
            eq[t-a] = v.sum()
        opens = [(ent[j], j, hold[j]) for j in range(K) if hold[j] >= 0]
        return eq, trades, entries, opens

    def simulate(seed_data, S, f, caliber="AMT", missing_unconstrained=False):
        """Capacity replay on the frozen trade list; f=inf must equal anchor."""
        _, trades, entries, _ = seed_data
        ent_by, exit_by = {}, {}
        for t, j, i in entries: ent_by.setdefault(t, []).append((j, i))
        for en, ex, i, r, j in trades: exit_by.setdefault(ex, []).append((j, r))
        K = 8; cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; w = np.ones(K)
        eq = np.zeros(b-a+1); rows = []
        for t in range(a, b+1):
            for j, r in exit_by.get(t, []):
                cap[j] *= (1 + w[j]*(r-0.005)); hold[j] = -1; w[j] = 1.0
            for j, i in ent_by.get(t, []):
                amt_y = AMT[t, i] if caliber == "AMT" else CFV[t, i]
                missing = not (np.isfinite(amt_y) and amt_y > 0)
                if missing: amt_y = CFV[t, i]
                intended = S * cap[j]; limit = f * amt_y
                if missing and missing_unconstrained: limit = np.inf
                inv = min(intended, limit); wj = inv/intended
                hold[j] = i; ent[j] = t; w[j] = wj
                rows.append((wj, intended, inv, limit, missing))
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0:
                    v[j] = cap[j]*((1-w[j]) + w[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]])
            eq[t-a] = v.sum()
        ws = np.array([r[0] for r in rows]); inten = np.array([r[1] for r in rows])
        inv = np.array([r[2] for r in rows]); lim = np.array([r[3] for r in rows])
        return eq, dict(n=len(rows), fill_yuan=float(inv.sum()/inten.sum()),
                        fill_mean=float(ws.mean()), con=float((ws < 1-1e-12).mean()),
                        intended_med_wan=float(np.median(inten)/1e4),
                        limit_med_wan=float(np.median(lim)/1e4),
                        n_missing=int(sum(r[4] for r in rows)))

    # anchor identity + stats (P2 fixed table)
    eq0_orig, tr0_orig = run_cold(p, a, b, 0.005, 0)
    seeds = [run_cold_meta(sd) for sd in range(30)]
    assert np.array_equal(eq0_orig, seeds[0][0]), "seed0 eq differs"
    assert [(t[0], t[1], t[2], t[3]) for t in tr0_orig] == \
           [(t[0], t[1], t[2], t[3]) for t in seeds[0][1]], "seed0 trades differ"
    ident = max(np.max(np.abs(simulate(s, 1e4, np.inf)[0] - s[0])) for s in seeds)
    assert ident < 1e-12, ident
    print(f"ASSERT1268 meta_engine seed0 eq/trades identical n_closed={len(tr0_orig)}; "
          f"capacity_simulator f=inf vs anchor 30 seeds maxdiff={ident:.2e}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    def curve_stats(name, eqs):
        eqs = np.array(eqs); rets = eqs[:, 1:]/eqs[:, :-1]-1
        tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
        seg = {nm: float(np.median([np.prod(1+rets[k, m]) for k in range(len(eqs))]))
               for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
        yrs = {y: float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs))]))
               for y in range(2021, 2027)}
        ts, te = [], []
        for k in range(len(eqs)):
            lw = weekly_log(eqs[k], dates)
            ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
            df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
            diff = (df.iloc[:, 0]-df.iloc[:, 1]).values
            te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
        med = np.median(eqs, axis=0); r = med[1:]/med[:-1]-1
        roll = {f"{y0}-{y0+1}": float(np.prod(1+r[(ret_yrs >= y0) & (ret_yrs <= y0+1)]))
                for y0 in range(2021, 2025)}
        print(f"CURVE1268 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
              f"seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
              + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
              + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} nweeks={len(ew_w)} "
              + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
        return eqs

    store = {}
    for cost in (0.0025, 0.005, 0.01):
        if cost == 0.005:
            eqs = [s[0] for s in seeds]; ntrs = [len(s[1]) for s in seeds]
        else:
            rr = [run_cold(p, a, b, cost, sd) for sd in range(30)]
            eqs = [x[0] for x in rr]; ntrs = [len(x[1]) for x in rr]
        store[cost] = curve_stats(f"cold cost={cost:.3%}", eqs)
        print(f"NTR1268 cost={cost:.3%} closed_med={np.median(ntrs):.1f} min={min(ntrs)} max={max(ntrs)} seed0={ntrs[0]}")
    term05 = float(np.median(store[0.005][:, -1]))
    print(f"ANCHOR1268 cost=0.500% term_med={term05:.4f} expected~1.9978 diff={term05-1.9978:+.4f} "
          f"entries_med={np.median([len(s[2]) for s in seeds]):.1f} "
          f"open_med={np.median([len(s[3]) for s in seeds]):.1f}")
    assert abs(term05 - 1.9978) < 5e-4
    print(f"EW1268 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    ew_rets = ew[1:]/ew[:-1]-1
    print("EWYEAR1268 " + " ".join(f"yr{y}={np.prod(1+ew_rets[ret_yrs==y]):.4f}" for y in range(2021, 2027))
          + f" seg21-23={np.prod(1+ew_rets[ret_yrs<=2023]):.4f} seg24-26={np.prod(1+ew_rets[ret_yrs>=2024]):.4f}"
          + f" weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")
    curve_stats("rand_elig cost=0.500%", [run_cold(p, a, b, 0.005, sd, rand=True)[0] for sd in range(30)])

    # entry-day amount distribution + caliber consistency (30 seeds pooled)
    allent = [e for s in seeds for e in s[2]]
    amt_e = np.array([AMT[t, i] for t, j, i in allent])
    cfv_e = np.array([CFV[t, i] for t, j, i in allent])
    amt20_e = np.array([amt20[t-1, i] for t, j, i in allent]) / 100.0  # wan approx
    ok = np.isfinite(amt_e) & (amt_e > 0)
    from collections import Counter
    miss_days = Counter(p.days[t] for (t, j, i), o in zip(allent, ok) if not o)
    def pcts(v): return " ".join(f"p{q:g}={np.percentile(v, q):.1f}" for q in (5, 10, 25, 50, 75, 90, 95))
    print(f"ENTRYAMT1268 entries_pooled={len(allent)} amt_missing={int((~ok).sum())} "
          f"missing_frac={float((~ok).mean()):.4f} missing_by_day={dict(sorted(miss_days.items()))}")
    print(f"ENTRYAMT1268 AMT_wan {pcts(amt_e[ok]/1e4)}")
    print(f"ENTRYAMT1268 CFV_wan {pcts(cfv_e/1e4)}")
    ratio = (amt_e/cfv_e)[ok]
    print("ENTRYAMT1268 ratio_AMT_over_CFV " +
          " ".join(f"p{q:g}={np.percentile(ratio, q):.4f}" for q in (5, 25, 50, 75, 90, 95, 99)) +
          f" frac_ratio_gt1.5={float((ratio > 1.5).mean()):.4f}")
    print(f"ENTRYAMT1268 amt20_sig_wan_approx {pcts(amt20_e)} (1263 selected amt20 median 3053.6 wan, pool 2882.7 wan)")

    # capacity grids
    anchor_term = np.array([s[0][-1] for s in seeds])
    def grid(caliber):
        for S in (1e4, 1e5, 1e6, 1e7):
            for f in (0.01, 0.03, 0.05):
                res = [simulate(s, S, f, caliber) for s in seeds]
                term = np.array([r[0][-1] for r in res])
                tm, t10, t90 = stats(term)
                dm = float(np.median([mdd(r[0]) for r in res]))
                def med(k): return float(np.median([r[1][k] for r in res]))
                def pc(k, q): return float(np.percentile([r[1][k] for r in res], q))
                print(f"CAP1268 caliber={caliber} S={S:.0f} f={f:.2f} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                      f"min={term.min():.4f} max={term.max():.4f} dterm_paired_med={np.median(term-anchor_term):+.4f} "
                      f"mdd_med={dm:.4f} fill_yuan_med={med('fill_yuan'):.4f} fill_yuan_p10={pc('fill_yuan',10):.4f} "
                      f"fill_yuan_p90={pc('fill_yuan',90):.4f} fill_mean_med={med('fill_mean'):.4f} "
                      f"con_share_med={med('con'):.4f} con_p10={pc('con',10):.4f} con_p90={pc('con',90):.4f} "
                      f"n_entries_med={med('n'):.1f} intended_med_wan_med={med('intended_med_wan'):.2f} "
                      f"limit_med_wan_med={med('limit_med_wan'):.2f} n_missing_med={med('n_missing'):.1f}")
    grid("AMT")
    grid("CFV")
    # fallback sensitivity: missing-AMT entries unconstrained (vs primary CFV fallback)
    for S in (1e6, 1e7):
        for f in (0.01, 0.03, 0.05):
            res = [simulate(s, S, f, "AMT", missing_unconstrained=True) for s in seeds]
            print(f"FALLBACK1268 S={S:.0f} f={f:.2f} missing_unconstrained "
                  f"term_med={np.median([r[0][-1] for r in res]):.4f} "
                  f"fill_yuan_med={np.median([r[1]['fill_yuan'] for r in res]):.4f} "
                  f"con_share_med={np.median([r[1]['con'] for r in res]):.4f} "
                  f"(primary CFV-fallback cell above; missing entries are 2026-12-09/10, still open at 2026-12-11)")
    print("OLD1029 reference_only S=1000000 term=1.9886 (near-lossless) S=10000000 f=0.01 term=1.2143 "
          "S=10000/100000 f=0.01 unconstrained; 1029 grid was f=1%/2%/5%, this grid f=1%/3%/5%; "
          "1029 amount caliber/cash convention not re-verified here")
    print("TRIALS1268 trials=12; capital x cap grid cells only (4x3), CFV grid + fallback are caliber "
          "sensitivities not selection, 0 new strategy parameters, no best-cell picking, no filter/rule change; "
          "maskA frozen (62), engine 981, panel 942 ext; historical ~15000 param-set selection bias not removed")
    print("NOTE1268 primary Amt=panel AMT yuan (true amount); amt20 engine=Cf*V 20d mean (wan approx=engine/100, "
          "exact only if Cf unadjusted); excess over cap stays zero-return cash in same slot, no reallocation, "
          "slot occupied, picks/exits unchanged, cost 0.5% on invested part only; exit-day amount uncapped, "
          "auction/close impact and sell participation unverified; lot rounding unmodelled (S=1e4 upper bound); "
          "full-day Amt at t-close entry is a participation proxy not executable rule, denominator excludes own trade; "
          "2026-12-09..11 isST placeholder False/AMT missing unverified (fallback Cf*V*100 counted); delisted "
          "final-crash completeness, dividend adjustment, slippage beyond fixed cost unverified; pseudo-OOS "
          "(rule selected knowing 2021-2026). Paper only, no orders, no passing candidate claimed.")
    print("DONE1268")

if __name__ == "__main__":
    main()
