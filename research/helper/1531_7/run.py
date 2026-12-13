#!/usr/bin/env python3
"""1531 slippage 0.3/0.5/1% impact on three P1-frozen legs (cold_A/W4/panic).

Engine imported verbatim from ~/workspace/helper945/run.py (itself 937/P1 frozen,
zero new params). Cost in engine = per-trade ROUNDTRIP deduction (1+r-cost),
base 0.5% is a bundle (fees+assumed slippage). To avoid double counting:
  MAIN: extra roundtrip slippage s ON TOP of 0.5% bundle -> total cost 0.5%+s.
  ALT-A (labelled): s = total slippage, fees 0.102% roundtrip (item285, unverified
        assumption) -> total cost s+0.102%.
  ALT-B (labelled): s = extra PER SIDE -> total cost 0.5%+2s.
Same seeds/paths at every cost (paired), panic deterministic.
Paper only, no orders."""
import os, sys, importlib.util, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h945", os.path.expanduser("~/workspace/helper945/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)

BASE = 0.005; FEE = 0.00102; SLIPS = [0.003, 0.005, 0.01]
COSTS = sorted({BASE, *[BASE+s for s in SLIPS], *[FEE+s for s in SLIPS], *[BASE+2*s for s in SLIPS]})

def weekly_log(eq, dates):
    s = pd.Series(np.log(np.maximum(eq, 1e-12)), index=pd.to_datetime(dates))
    w = s.resample('W-FRI').last().dropna()
    return w.diff().dropna()

def main():
    p = h.Panel(f"{h.W}/data/cache_full5_v2.npz", f"{h.W}/bs_aligned_v2.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={h.sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-11-30"]; dates = p.days[a:b+1]
    by = h.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} "
          f"w4_signals={sum(len(v) for v in by.values())} panic_days={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1531 engine=helper945(P1 frozen cold_A 8slot hold10 lag1 close / W4 open[0.96,0.97] "
          "next-close single / panic LD>=50 3slot hold10 t+1close); engine cost=per-trade roundtrip "
          "deduction; base0.5%=bundle(fees+assumed slip); MAIN extra roundtrip slip s -> total 0.5%+s; "
          "ALT-A total-slip s+fee0.102%(285 unverified); ALT-B extra per-side s -> total 0.5%+2s; paired seeds")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1531 term={ew[-1]:.4f} mdd={h.mdd(ew):.4f} (no cost deducted, control only)")
    i23 = max(i for i, d in enumerate(dates) if d <= "2023-12-31")
    yr_idx = {y: [i for i, d in enumerate(dates) if int(d[:4]) == y] for y in range(2021, 2027)}
    results = {}
    for leg in ("cold", "w4", "panic"):
        seeds = range(30) if leg in ("cold", "w4") else [0]
        for cost in COSTS:
            eqs, ntrs = [], []
            for sd in seeds:
                if leg == "cold": eq, tr = h.run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = h.run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = h.run_panic(p, a, b, cost, sd)
                eqs.append(eq); ntrs.append(len(tr))
            E = np.array(eqs); results[(leg, cost)] = E
            tm, t10, t90 = h.stats(E[:, -1])
            seg1 = np.median(E[:, i23]); seg2 = np.median(E[:, -1] / E[:, i23])
            yrs = []
            for y in range(2021, 2027):
                idx = yr_idx[y]; start = idx[0] - 1 if idx[0] > 0 else idx[0]
                yrs.append(float(np.median(E[:, idx[-1]] / E[:, start])))
            ts = []
            for e in E:
                df = pd.concat([weekly_log(e, dates), ew_w], axis=1, join='inner').dropna()
                d = (df.iloc[:, 0] - df.iloc[:, 1]).values
                ts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
            print(f"LEG1531 {leg} total_cost={cost:.4%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={h.stats([h.mdd(e) for e in E])[0]:.4f} seg21_23={seg1:.4f} seg24_26={seg2:.4f} "
                  f"yrs={'/'.join(f'{v:.4f}' for v in yrs)} weekly_t_vsEW_med={np.median(ts):.2f} "
                  f"ntr_med={int(np.median(ntrs))} ntr_seed0={ntrs[0]} nseeds={len(E)}")
    # paired decay summaries
    for leg in ("cold", "w4", "panic"):
        base = np.median(results[(leg, BASE)][:, -1])
        for tag, costs in [("MAIN_extraRT", [BASE+s for s in SLIPS]),
                           ("ALT-A_totalSlip+fee", [FEE+s for s in SLIPS]),
                           ("ALT-B_extraPerSide", [BASE+2*s for s in SLIPS])]:
            cells = []
            for s, c in zip(SLIPS, costs):
                tm = np.median(results[(leg, c)][:, -1])
                neff = -np.log(tm/base) / s if tag == "MAIN_extraRT" else float('nan')
                cells.append(f"s={s:.1%}:term={tm:.4f},decay_vs_base={tm/base-1:+.2%}"
                             + (f",Neff={neff:.1f}" if tag == "MAIN_extraRT" else ""))
            print(f"DECAY1531 {leg} {tag} base_term={base:.4f} " + " | ".join(cells))
        # breakeven total cost by log-linear interpolation on computed grid
        grid = [(c, np.median(results[(leg, c)][:, -1])) for c in COSTS]
        be = None
        for (c1, t1), (c2, t2) in zip(grid, grid[1:]):
            if t1 >= 1 >= t2:
                be = c1 + (c2-c1) * np.log(t1) / (np.log(t1)-np.log(t2)); break
        print(f"BREAKEVEN1531 {leg} total_cost_at_term1="
              + (f"{be:.4%} extraRT_slip={be-BASE:.4%}" if be else f">{COSTS[-1]:.2%} (term at max grid={grid[-1][1]:.4f})"))
    print("ANCHOR1531 P1/945 base0.5% term cold 1.9264 / w4 3.7996 / panic 2.0441 (compare LEG1531 total_cost=0.5000%); "
          "cold here is P1 cold_A, NOT 62 D+gate 2.535 (item294 slippage was that version)")
    print("TRIALS1531 0 new parameter sets; 3 legs x 3 slip levels x 3 labelled conventions (7 unique total costs), paired seeds; legs inherited P1/937/945")
    print("NOTE1531 pseudo-OOS legs selected on full sample; slip applied as flat per-trade deduction, "
          "real fill/impact unverified; fee0.102% from item285 assumption unverified; W4 auction fill unverified; "
          "delisted final-crash/dividend unverified; 2026 partial to 2026-11-30. Paper only.")
    print("DONE1531")

if __name__ == "__main__":
    main()
