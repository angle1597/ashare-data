#!/usr/bin/env python3
"""1200 W4 parameter neighborhood heatmap (paper only, no orders, offline).

Frozen W4: prior-day limit-up and no limit-up day before that, rp60<=cap,
prev close>=3, non-ST (PIT isST), next-day open ratio in [lo,hi] buy at open,
sell next close (limit-down/suspension deferral), single ticket, 1wan lot
fraction f, cap*=1+f*(r-cost). Engine Panel/run_w4 imported verbatim from
~/workspace/helper981/run.py; w4_events copied with lo/hi/rp60 parameterized,
all other conventions verbatim. Panel 942 ext to 2026-12-11 (2026-12-09..11
isST placeholder False, unverified).

Pre-registered descriptive grid (no parameter selection):
  open-band shift {-0.01,-0.005,0,+0.005,+0.01} (width 0.01) x
  rp60 cap {0.4,0.45,0.5,0.55,0.6} = 25 cells;
  plus width variants center 0.965 width {0.005,0.01,0.02} at rp60=0.5,
  width 0.01 cell coincides with grid center, counted once -> 27 unique cells.
Each cell 30 seeds (0..29), cost 0.5% main; center also 0.25%/1%.
Segments: median across seeds of product of daily simple returns dated
2021-23 / 2024-26 (981 summarize convention).
Pre-registered isolated-peak reading: ratio of center terminal median to
median of the four neighbor terminal medians (shift +-0.005 at rp60=0.5,
rp60 0.45/0.55 at shift 0); whether each neighbor terminal median >2 and
both segments >1. Picking the best cell in the neighborhood would be a new
round of selection bias; this run only describes, does not select.
Anchor: center signals=255, cost 0.5% terminal median ~=3.4146 (1182).
trials=27 descriptive cells."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_w4, mdd, stats  # noqa: E402

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def w4_events_param(p, a, b, lo, hi, rpcap):
    # Verbatim copy of helper981 w4_events with 0.96/0.97/0.5 parameterized.
    by = {}
    for en in range(max(a, 2), b):
        cnd = np.where(p.LU[en-1] & ~p.LU[en-2] & p.main & p.valid[en-1] & ~p.ISST[en-1]
                       & (p.Cf[en-1] >= 3) & np.isfinite(p.rp60[en-1]) & (p.rp60[en-1] <= rpcap))[0]
        lst = []
        for i in cnd:
            if not np.isfinite(p.O[en, i]) or p.O[en, i] <= 0: continue
            op = p.O[en, i] / p.Cf[en-1, i]
            if not (lo <= op <= hi): continue
            x = en + 1
            while x < p.T and (not np.isfinite(p.C[x, i]) or (p.valid[x, i] and p.R[x, i] <= -0.095)): x += 1
            if x >= p.T: continue
            lst.append((int(i), float(op), x))
        if lst: by[en] = lst
    return by

def run_cell(p, a, b, by, cost, ret_yrs):
    eqs, ntrs = [], []
    for sd in range(30):
        eq, tr = run_w4(p, a, b, cost, sd, by)
        eqs.append(eq); ntrs.append(len(tr))
    eqs = np.array(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = stats(eqs[:, -1])
    seg = {}
    for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024)):
        seg[nm] = float(np.median([np.prod(1 + rets[k, m]) for k in range(len(eqs))]))
    return dict(term_med=tm, p10=t10, p90=t90,
                mdd_med=float(stats([mdd(e) for e in eqs])[0]),
                exec_med=float(np.median(ntrs)), exec_min=int(min(ntrs)), exec_max=int(max(ntrs)),
                seg1=seg["21-23"], seg2=seg["24-26"])

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1200 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1200 {dates[0]}..{dates[-1]} ndays={b-a+1} main={int(p.main.sum())}")
    print("CONV1200 W4 frozen except lo/hi/rp60 parameterized verbatim from helper981 w4_events; "
          "grid shift{-0.01,-0.005,0,+0.005,+0.01}xrp60{0.4,0.45,0.5,0.55,0.6}=25 + width{0.005,0.02} extra (0.01=center) =27 unique; "
          "30 seeds 0..29; cost0.5% main, center also 0.25%/1%; segments=median prod daily rets 2021-23/2024-26; "
          "panel 942 ext to 2026-12-11, 12-09..11 isST placeholder unverified; descriptive only, no parameter selection")
    shifts = [-0.01, -0.005, 0.0, 0.005, 0.01]
    rpcaps = [0.4, 0.45, 0.5, 0.55, 0.6]
    cells = {}
    for sh in shifts:
        lo, hi = round(0.96 + sh, 10), round(0.97 + sh, 10)
        for rp in rpcaps:
            by = w4_events_param(p, a, b, lo, hi, rp)
            nsig = sum(len(v) for v in by.values())
            r = run_cell(p, a, b, by, 0.005, ret_yrs)
            cells[(sh, rp)] = dict(lo=lo, hi=hi, nsig=nsig, ndays=len(by), **r)
            print(f"CELL1200 shift={sh:+.3f} lo={lo:.4f} hi={hi:.4f} rp60={rp:.2f} signals={nsig} signal_days={len(by)} "
                  f"term_med={r['term_med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} mdd_med={r['mdd_med']:.4f} "
                  f"exec_med={r['exec_med']:.1f} exec_min={r['exec_min']} exec_max={r['exec_max']} "
                  f"seg21-23={r['seg1']:.4f} seg24-26={r['seg2']:.4f}")
    # heatmap matrices (rows shift, cols rp60)
    for key, fmt in (("term_med", "{:.4f}"), ("seg2", "{:.4f}"), ("nsig", "{:d}")):
        print(f"HEAT1200 {key} rows=shift[-0.01,-0.005,0,+0.005,+0.01] cols=rp60[0.4,0.45,0.5,0.55,0.6]")
        for sh in shifts:
            print(f"HEAT1200 {key} shift={sh:+.3f} " + " ".join(fmt.format(cells[(sh, rp)][key]) for rp in rpcaps))
    # width variants, center 0.965, rp60=0.5
    widths = {}
    for w in (0.005, 0.01, 0.02):
        lo, hi = round(0.965 - w/2, 10), round(0.965 + w/2, 10)
        by = w4_events_param(p, a, b, lo, hi, 0.5)
        nsig = sum(len(v) for v in by.values())
        r = run_cell(p, a, b, by, 0.005, ret_yrs)
        widths[w] = dict(lo=lo, hi=hi, nsig=nsig, ndays=len(by), **r)
        tag = " (=grid center, counted once)" if w == 0.01 else ""
        print(f"WIDTH1200 center=0.965 width={w:.3f} lo={lo:.4f} hi={hi:.4f} rp60=0.50 signals={nsig} signal_days={len(by)} "
              f"term_med={r['term_med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} mdd_med={r['mdd_med']:.4f} "
              f"exec_med={r['exec_med']:.1f} seg21-23={r['seg1']:.4f} seg24-26={r['seg2']:.4f}{tag}")
    c = cells[(0.0, 0.5)]
    assert widths[0.01]['nsig'] == c['nsig'] and abs(widths[0.01]['term_med'] - c['term_med']) < 1e-12
    print(f"ANCHOR1200 center signals={c['nsig']} expected1182=255 signal_days={c['ndays']} expected1182=191 "
          f"term_med={c['term_med']:.4f} expected1182=3.4146 diff={c['term_med']-3.4146:+.4f} "
          f"p10={c['p10']:.4f} expected1182=2.6376 p90={c['p90']:.4f} expected1182=4.2434 "
          f"mdd_med={c['mdd_med']:.4f} expected1182=-0.3526 exec_med={c['exec_med']:.1f} expected1182=158 "
          f"seg21-23={c['seg1']:.4f} expected1182=2.6825 seg24-26={c['seg2']:.4f} expected1182=1.2574")
    # center cost tiers
    by_c = w4_events_param(p, a, b, 0.96, 0.97, 0.5)
    for cost in (0.0025, 0.005, 0.01):
        r = run_cell(p, a, b, by_c, cost, ret_yrs)
        print(f"CENTER1200 cost={cost:.3%} signals={c['nsig']} term_med={r['term_med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} "
              f"mdd_med={r['mdd_med']:.4f} exec_med={r['exec_med']:.1f} seg21-23={r['seg1']:.4f} seg24-26={r['seg2']:.4f}")
    # pre-registered isolated-peak reading: four neighbors
    neigh = [("shift-0.005", (-0.005, 0.5)), ("shift+0.005", (0.005, 0.5)),
             ("rp60=0.45", (0.0, 0.45)), ("rp60=0.55", (0.0, 0.55))]
    nterms = []
    for name, k in neigh:
        n = cells[k]; nterms.append(n['term_med'])
        print(f"NEIGH1200 {name} signals={n['nsig']} term_med={n['term_med']:.4f} center_over_neigh={c['term_med']/n['term_med']:.4f} "
              f"term_gt2={int(n['term_med']>2)} seg21-23={n['seg1']:.4f} seg24-26={n['seg2']:.4f} both_seg_gt1={int(n['seg1']>1 and n['seg2']>1)} "
              f"mdd_med={n['mdd_med']:.4f} exec_med={n['exec_med']:.1f}")
    med4 = float(np.median(nterms))
    print(f"PEAK1200 center_term_med={c['term_med']:.4f} neigh4_term_meds=" + "/".join(f"{x:.4f}" for x in nterms) +
          f" neigh4_median={med4:.4f} center_over_neigh4median={c['term_med']/med4:.4f} "
          f"neigh4_min={min(nterms):.4f} neigh4_max={max(nterms):.4f} "
          f"n_neigh_term_gt2={sum(x>2 for x in nterms)}/4 "
          f"n_neigh_both_seg_gt1={sum(cells[k]['seg1']>1 and cells[k]['seg2']>1 for _, k in neigh)}/4")
    # wider ring descriptive counts (no selection)
    all25 = [cells[(sh, rp)] for sh in shifts for rp in rpcaps]
    print(f"GRID1200 cells25 term_med_min={min(x['term_med'] for x in all25):.4f} term_med_max={max(x['term_med'] for x in all25):.4f} "
          f"n_term_gt2={sum(x['term_med']>2 for x in all25)}/25 n_both_seg_gt1={sum(x['seg1']>1 and x['seg2']>1 for x in all25)}/25 "
          f"n_seg24-26_gt1={sum(x['seg2']>1 for x in all25)}/25 center_rank_term_desc={1+sum(x['term_med']>c['term_med'] for x in all25)}/25")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    print(f"EW1200 term={ew[-1]:.4f} mdd={mdd(ew):.4f} expected1182_term=1.3572")
    print("TRIALS1200 trials=27 descriptive cells (25 grid + 2 extra width; width0.01=center counted once); "
          "grid pre-registered, no parameter selection, picking best cell = new selection bias; "
          "historical ~15000 param sets selection bias not removed by this neighborhood check")
    print("NOTE1200 pseudo-OOS (W4 selected knowing 2021-2026 outcomes); 2026-12-09..11 isST placeholder unverified; "
          "delisted final-crash completeness unverified; dividend adjustment unverified; auction-band fill unverified; "
          "slippage beyond fixed cost unverified; medians across seeds not additive (seg product != term median). Paper only, no orders.")
    print("DONE1200")

if __name__ == "__main__":
    main()
