#!/usr/bin/env python3
"""1201 W4 12-month rolling windows (pseudo-OOS stability only, paper, no orders).
Frozen W4 (zero tuning, trials=0): prior-day limit-up, no limit-up day before,
rp60<=0.5, prior close>=3, non-ST (PIT), next-day open ratio [0.96,0.97] buy at
open, sell next close (limit-down/suspension deferral), single ticket, 10k lot
fraction f. Engine Panel/w4_events/run_w4 imported verbatim from
~/workspace/helper981/run.py. Panel ~/workspace/helper942/*_v3_ext.npz to
2026-12-11 (2026-12-09..11 isST placeholder unverified, Dec incomplete).
Windows: 12 calendar months, step 3 months, first 2021-01..2021-12; stepped
complete windows end 2025-10..2026-09 (next stepped 2026-01..2026-12 is
incomplete, excluded). Per task instruction the last complete 12m window
2025-12..2026-11 is additionally listed (flagged extra, off-step, overlaps
prior window 10 months). Plus 2026 YTD 2026-01..2026-12-11 flagged incomplete.
Each window independent from 1.0, entry days inside window only; pre-window
data used only for signal conditions (prior limit-up / rp60 / prior close),
which is not lookahead. run_w4 caps a position still open at window end at
window-end close (forced mark/exit). 30 seeds, cost 0.5% main; 0.25%/1% also
run for every window and summarised as median across windows. Event win rate:
all signals in window, gross>0, natural exit (next close/deferred, may cross
window end for final entries). Execution win rate: pooled executed trades
across 30 seeds, gross>0 (exit capped at window end by run_w4); per-seed
median win rate also printed. EW window factor = prod(1+mret[a..b]) main-board
equal weight. PSEUDO-OOS: rule parameters were selected knowing full sample;
this is window stability, not true out-of-sample. True OOS starts at freeze
date 2026-12-12, unverified/no data yet. Offline, local npz only."""
import os, hashlib, importlib.util, warnings
warnings.filterwarnings('ignore')
import numpy as np

spec = importlib.util.spec_from_file_location(
    "helper981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def addm(y, m, k):
    t = y * 12 + (m - 1) + k
    return t // 12, t % 12 + 1
def ym(y, m): return f"{y:04d}-{m:02d}"

def window_stats(p, label, start_ym, end_ym, end_day=None, extra=""):
    # a = first trading day in start month; b = last trading day <= end
    a = next(i for i, d in enumerate(p.days) if d[:7] == start_ym)
    if end_day:
        b = p.di[end_day]
    else:
        b = max(i for i, d in enumerate(p.days) if d[:7] == end_ym)
    by = h.w4_events(p, a, b)
    # event layer
    ev_gross, ev_cross = [], 0
    for en, lst in by.items():
        for (i, op, x) in lst:
            ev_gross.append(float(p.Cf[x, i] / p.O[en, i] - 1))
            if x > b: ev_cross += 1
    ev_gross = np.array(ev_gross)
    ev_win = float((ev_gross > 0).mean()) if len(ev_gross) else float('nan')
    ew = float(np.prod(1 + p.mret[a:b + 1]))
    out = {}
    for cost in (0.0025, 0.005, 0.01):
        terms, mdds, ntrs, pool_gross, seed_win = [], [], [], [], []
        for sd in range(30):
            eq, tr = h.run_w4(p, a, b, cost, sd, by)
            terms.append(eq[-1]); mdds.append(h.mdd(eq)); ntrs.append(len(tr))
            g = [t[3] for t in tr]; pool_gross += g
            seed_win.append(float((np.array(g) > 0).mean()) if g else np.nan)
        out[cost] = dict(term_med=float(np.median(terms)),
                         p10=float(np.percentile(terms, 10)),
                         p90=float(np.percentile(terms, 90)),
                         mdd_med=float(np.median(mdds)),
                         ntr_med=float(np.median(ntrs)),
                         pool_n=len(pool_gross),
                         pool_win=float((np.array(pool_gross) > 0).mean()) if pool_gross else float('nan'),
                         seed_win_med=float(np.nanmedian(seed_win)))
    m = out[0.005]
    print(f"WIN1201 {label} {start_ym}..{end_ym if not end_day else end_day} days={p.days[a]}..{p.days[b]} ndays={b-a+1} "
          f"signals={len(ev_gross)} signal_days={len(by)} event_win={ev_win:.4f} event_gross_med={np.median(ev_gross) if len(ev_gross) else float('nan'):.4f} "
          f"event_cross_end={ev_cross} exec_n_med={m['ntr_med']:.1f} exec_pool_n={m['pool_n']} exec_win_pool={m['pool_win']:.4f} exec_win_seedmed={m['seed_win_med']:.4f} "
          f"term_med={m['term_med']:.4f} p10={m['p10']:.4f} p90={m['p90']:.4f} mdd_med={m['mdd_med']:.4f} ew={ew:.4f} "
          f"term_med_c025={out[0.0025]['term_med']:.4f} term_med_c100={out[0.01]['term_med']:.4f}{extra}")
    return dict(label=label, start=start_ym, end=end_ym, ew=ew, ev_n=len(ev_gross),
                ev_win=ev_win, **{f"c{int(c*10000)}": out[c] for c in out})

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = h.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    print("CONV1201 frozen W4 zero tuning trials=0; 12m windows step3m from 2021-01, complete only; "
          "stepped last=2025-10..2026-09, extra off-step last-complete=2025-12..2026-11 per task, "
          "2026YTD incomplete separate; each window from 1.0, entries in-window only, pre-window data "
          "only for signal conditions (not lookahead), open-at-end capped at window-end close by run_w4; "
          "30 seeds; event win=gross>0 all signals natural exit, exec win=pooled executed gross>0; "
          "EW=prod(1+mret[a..b]); PSEUDO-OOS (params selected on full sample), true OOS from 2026-12-12 freeze, unverified")
    # anchor full period
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    by = h.w4_events(p, a, b)
    print(f"ANCHOR1201 full {p.days[a]}..{p.days[b]} signals={sum(len(v) for v in by.values())} signal_days={len(by)} expected_signals=255")
    for cost in (0.0025, 0.005, 0.01):
        terms, mdds, ntrs = [], [], []
        for sd in range(30):
            eq, tr = h.run_w4(p, a, b, cost, sd, by)
            terms.append(eq[-1]); mdds.append(h.mdd(eq)); ntrs.append(len(tr))
        print(f"ANCHOR1201 cost={cost:.3%} term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} "
              f"p90={np.percentile(terms,90):.4f} mdd_med={np.median(mdds):.4f} ntr_med={np.median(ntrs):.1f} expected_05=3.4146")
    ew_full = float(np.prod(1 + p.mret[a + 1:b + 1]))
    print(f"ANCHOR1201 ew_full_excl_first_day={ew_full:.4f} expected1182=1.3572")

    wins = []
    y, m = 2021, 1
    while True:
        ey, em = addm(y, m, 11)
        if (ey, em) > (2026, 11):  # would need Dec-2026 complete
            break
        wins.append(window_stats(p, f"W{len(wins)+1:02d}", ym(y, m), ym(ey, em)))
        y, m = addm(y, m, 3)
    stepped = list(wins)
    extra = window_stats(p, "WX", "2025-12", "2026-11", extra=" extra_offstep_last_complete=1")
    ytd = window_stats(p, "YTD2026", "2026-01", "2026-12", end_day="2026-12-11",
                       extra=" incomplete=1 dec_partial_to_2026-12-11 isST_1209_1211_placeholder_unverified=1")

    def summ(name, ws):
        for ck, cl in (("c25", "0.25%"), ("c50", "0.5%"), ("c100", "1%")):
            t = np.array([w[ck]['term_med'] for w in ws])
            print(f"SUM1201 {name} cost={cl} nwin={len(ws)} term_med_across_win={np.median(t):.4f} "
                  f"min={t.min():.4f} max={t.max():.4f} gt1_n={int((t>1).sum())} gt1_share={(t>1).mean():.4f} "
                  f"seq=" + "/".join(f"{x:.4f}" for x in t))
        ew = np.array([w['ew'] for w in ws]); t = np.array([w['c50']['term_med'] for w in ws])
        print(f"SUM1201 {name} cost=0.5% beat_ew_n={int((t>ew).sum())}/{len(ws)} beat_ew_share={(t>ew).mean():.4f} "
              f"ew_med_across_win={np.median(ew):.4f} ev_win_med_across_win={np.median([w['ev_win'] for w in ws]):.4f} "
              f"exec_win_pool_med_across_win={np.median([w['c50']['pool_win'] for w in ws]):.4f} "
              f"mdd_med_across_win={np.median([w['c50']['mdd_med'] for w in ws]):.4f} "
              f"signals_med={np.median([w['ev_n'] for w in ws]):.1f} exec_n_med_across_win={np.median([w['c50']['ntr_med'] for w in ws]):.1f}")
    summ("stepped", stepped)
    summ("stepped_plus_extra", stepped + [extra])
    print("NOTE1201 pseudo-OOS only: W4 parameters selected knowing 2021-2026 outcomes (hist ~15000 param sets), "
          "rolling windows overlap 9/12 months so windows are not independent; true OOS from 2026-12-12 freeze unverified; "
          "2026-12-09..11 isST placeholder unverified affects YTD only (complete windows end <=2026-11); "
          "delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; "
          "auction narrow-band fill unverified; single-ticket seed dispersion in p10/p90. Paper only, no orders.")
    print("TRIALS1201 trials=0 zero new parameters zero search; frozen W4 inherited, panel 942 ext, engine 981")
    print("DONE1201")

if __name__ == "__main__":
    main()
