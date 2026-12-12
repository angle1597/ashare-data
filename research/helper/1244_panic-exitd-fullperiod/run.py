#!/usr/bin/env python3
"""1244 panic exit-day (exitd) vs holding-interior (hold9) full-period distribution.
1239 premise: 2026-06-24 cohort exitd 3/3 negative (June-6 exitd 6/6 negative).
Expand segment definitions of 1234/1239 to ALL closed panic trades, by entry
year, descriptive only, trials=1, 0 new params, no filter/rule/weight change.
First reproduce 1234/1239 anchors and assert, then:
  pre   = Cf[entry]/Cf[trig]-1   (trig=entry-1, NOT held)
  hold9 = Cf[exit-1]/Cf[entry]-1 (interior; 9 td if no deferral, else hold_td-1)
  exitd = Cf[exit]/Cf[exit-1]-1
  (1+hold9)*(1+exitd)-1 == gross (asserted per trade); net = gross-cost.
Contribution in initial-equity units (eq starts 1.0, 3 slots of 1/3):
  contrib = entcap*net = entcap*hold9 + entcap*(1+hold9)*exitd - entcap*cost
exact decomposition (asserted). Closed contrib sum + implied open MTM
(= final_eq-1-closed_sum) reconciles to terminal equity. Yearly grouping is
by ENTRY year (1234/1239 June convention); yearly parts also shown relative to
prior year-end equity. Shares: part/net_contrib (can exceed 1 or be negative
when parts offset) and |part|/sum|parts|. Frozen panic rule via
~/workspace/helper981/run.py run_panic; panel ~/workspace/helper942 ext to
2026-12-11 (2026-12-09..11 isST placeholder False / amount NaN unverified).
Paper only, offline, no orders."""
import os, sys, hashlib, warnings, importlib.util, csv
from collections import defaultdict
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def mean(v): return float(np.mean(np.asarray(v, float)))
def pct(v, q): return float(np.percentile(np.asarray(v, float), q))

def dist(label, rows, key):
    v = np.array([r[key] for r in rows], float)
    w = np.array([r['entcap'] for r in rows], float); wn = w / w.sum()
    print(f"DIST1244 {label} seg={key} n={len(v)} mean={v.mean():.4f} med={np.median(v):.4f} "
          f"wmean_entcap={float(np.sum(wn*v)):.4f} sd={v.std(ddof=1) if len(v)>1 else 0:.4f} "
          f"pos={int((v>0).sum())}/{len(v)} pos_rate={float((v>0).mean()):.4f} "
          f"neg={int((v<0).sum())}/{len(v)} zero={int((v==0).sum())} "
          f"p10={pct(v,10):.4f} p25={pct(v,25):.4f} p75={pct(v,75):.4f} p90={pct(v,90):.4f} "
          f"min={v.min():.4f} max={v.max():.4f} sum={v.sum():.4f}")

def contrib_line(label, rows, denom=None, denom_name=""):
    ch = sum(r['c_hold'] for r in rows); ce = sum(r['c_exit'] for r in rows)
    cc = sum(r['c_cost'] for r in rows); cn = sum(r['contrib'] for r in rows)
    assert abs(ch + ce + cc - cn) < 1e-9
    absum = abs(ch) + abs(ce) + abs(cc)
    extra = ""
    if denom:
        extra = (f" rel_{denom_name} hold={ch/denom:.4f} exit={ce/denom:.4f} "
                 f"cost={cc/denom:.4f} net={cn/denom:.4f}")
    print(f"CONTRIB1244 {label} n={len(rows)} wins_net={sum(r['net']>0 for r in rows)}/{len(rows)} "
          f"entcap_sum={sum(r['entcap'] for r in rows):.4f} "
          f"c_hold={ch:.4f} c_exit={ce:.4f} c_cost={cc:.4f} c_net={cn:.4f} "
          f"share_of_net hold={ch/cn if cn else float('nan'):.4f} exit={ce/cn if cn else float('nan'):.4f} "
          f"cost={cc/cn if cn else float('nan'):.4f} "
          f"abs_share hold={abs(ch)/absum:.4f} exit={abs(ce)/absum:.4f} cost={abs(cc)/absum:.4f}"
          f"{extra}")
    return ch, ce, cc, cn

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST1244 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    start26 = max(i for i, d in enumerate(p.days) if d < "2026-01-01")
    print(f"WINDOW1244 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"panic_trigger_days_in_window={int((p.nDN[a:b]>=50).sum())} "
          f"start2026_base={p.days[start26]} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1244 panic frozen: trigger t-1 nDN>=50 (main-board LD R<=-0.095 & PIT non-ST & valid), "
          "entry close t (trigger+1 trading day) free slots of 3, picks panic_picks(t-1) "
          "r20pct+vrpct ascending filtered traded/R<0.095/not held, planned exit entry+10 close "
          "deferred if invalid/limit-down, gross=Cf[exit]/Cf[entry]-1, net=gross-cost subtracted once; "
          "segments pre=Cf[entry]/Cf[trig]-1 (not held) hold9=Cf[exit-1]/Cf[entry]-1 "
          "exitd=Cf[exit]/Cf[exit-1]-1, (1+hold9)*(1+exitd)-1=gross; contrib initial-equity units "
          "=entcap*net=entcap*hold9+entcap*(1+hold9)*exitd-entcap*cost; yearly by ENTRY year; "
          "trials=1 descriptive 0 new params no filter")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1244 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    exp_term = {0.0025: 2.4369, 0.005: 2.2082, 0.01: 1.8118}
    exp_2026 = {0.0025: 0.9571, 0.005: 0.9284, 0.01: 0.8734}
    store = {}
    for cost in eng.COSTS:
        eq, tr, pdays = eng.run_panic(p, a, b, cost, 0)
        assert abs(eq[-1] - exp_term[cost]) < 5e-5, (cost, eq[-1])
        f26 = eq[-1] / eq[start26 - a]
        assert abs(f26 - exp_2026[cost]) < 5e-5, (cost, f26)
        store[cost] = (eq, tr, pdays)
        print(f"LEG1244 panic cost={cost:.3%} term={eq[-1]:.4f} expected1239={exp_term[cost]:.4f} "
              f"mdd={eng.mdd(eq):.4f} ntr_closed={len(tr)} n_entry_cohorts={len(set(t[0] for t in tr))} "
              f"eq_2025-12-31={eq[start26-a]:.4f} factor2026={f26:.4f} expected1239={exp_2026[cost]:.4f} "
              f"log2026={np.log(f26):.4f}")
    print("ASSERT1244 anchors panic term 2.4369/2.2082/1.8118 and 2026 factor 0.9571/0.9284/0.8734 all match 4dp (1234/1239)")
    eq, trades, pdays = store[0.005]
    eq0_26 = float(eq[start26 - a]); f26 = float(eq[-1] / eq0_26)
    eng.summarize("panic cost=0.500%", eq[None, :], dates, ret_yrs, ew_w)

    reqs = []
    for sd in range(30):
        e_r, _, _ = eng.run_panic(p, a, b, 0.005, sd, rand=True); reqs.append(e_r)
    reqs = np.array(reqs)
    eng.summarize("rand-panic cost=0.500%", reqs, dates, ret_yrs, ew_w)
    pan_w = eng.weekly_log(eq, dates); diff_ts = []
    for sd in range(30):
        rw = eng.weekly_log(reqs[sd], dates)
        df = pd.concat([pan_w, rw], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        diff_ts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    rand_f26 = reqs[:, -1] / reqs[:, start26 - a]
    print(f"RAND1244 rand-panic cost=0.500% term_med={med(reqs[:,-1]):.4f} "
          f"term_p10={pct(reqs[:,-1],10):.4f} term_p90={pct(reqs[:,-1],90):.4f} "
          f"factor2026_med={med(rand_f26):.4f} factor2026_p10={pct(rand_f26,10):.4f} "
          f"factor2026_p90={pct(rand_f26,90):.4f} "
          f"panic_vs_rand_weekly_diff_t_med={med(diff_ts):.2f} "
          f"panic2026_below_rand_med={int(f26 < med(rand_f26))} "
          f"panic2026_pctile_in_rand={float((rand_f26 < f26).mean()):.4f}")

    # ---- build all closed trades with segments (0.5% cost) ----
    rows = []
    for k, (ent, x, i, r, cap) in enumerate(sorted(trades, key=lambda t: (t[0], t[1])), 1):
        trig = ent - 1
        pre = float(p.Cf[ent, i] / p.Cf[trig, i] - 1)
        hold9 = float(p.Cf[x - 1, i] / p.Cf[ent, i] - 1)
        exitd = float(p.Cf[x, i] / p.Cf[x - 1, i] - 1)
        gross = float(p.Cf[x, i] / p.Cf[ent, i] - 1)
        assert abs(gross - r) < 1e-12
        assert abs((1 + hold9) * (1 + exitd) - 1 - gross) < 1e-12
        net = gross - 0.005
        c_hold = cap * hold9; c_exit = cap * (1 + hold9) * exitd; c_cost = cap * (-0.005)
        assert abs(c_hold + c_exit + c_cost - cap * net) < 1e-12
        rows.append(dict(
            seq=k, trig=p.days[trig], nDN=int(p.nDN[trig]), entry=p.days[ent],
            exit=p.days[x], entry_year=int(p.days[ent][:4]), exit_year=int(p.days[x][:4]),
            code=p.syms[i], hold_td=int(x - ent), deferred=int(x - ent > 10),
            pre=pre, hold9=hold9, exitd=exitd, gross=gross, net=float(net),
            entcap=float(cap), contrib=float(cap * net),
            c_hold=float(c_hold), c_exit=float(c_exit), c_cost=float(c_cost),
            ew_pre=float(p.mret[ent]),
            ew_hold9=float(np.prod(1 + p.mret[ent + 1:x]) - 1),
            ew_exitd=float(p.mret[x]),
            ew_hold=float(np.prod(1 + p.mret[ent + 1:x + 1]) - 1),
            ent_idx=ent, x_idx=x, i_idx=i))
    assert len(rows) == 120
    cohorts = sorted(set(r['entry'] for r in rows))
    exit_days = sorted(set(r['exit'] for r in rows))
    print(f"SAMPLE1244 closed_n={len(rows)} entry_cohorts={len(cohorts)} distinct_exit_days={len(exit_days)} "
          f"first_entry={rows[0]['entry']} last_entry={max(r['entry'] for r in rows)} "
          f"last_exit={max(r['exit'] for r in rows)} hold_td_min={min(r['hold_td'] for r in rows)} "
          f"hold_td_max={max(r['hold_td'] for r in rows)} deferred_n={sum(r['deferred'] for r in rows)} "
          f"hold_td_counts=" + " ".join(f"{d}:{sum(r['hold_td']==d for r in rows)}"
                                         for d in sorted(set(r['hold_td'] for r in rows))) +
          f" cross_year_entry_exit_n={sum(r['entry_year']!=r['exit_year'] for r in rows)} "
          f"wins_net={sum(r['net']>0 for r in rows)}/{len(rows)}")

    # ---- reproduce 1239 June anchors ----
    june = [r for r in rows if r['entry'].startswith("2026-06")]
    c0624 = [r for r in rows if r['entry'] == '2026-06-24']
    c0601 = [r for r in rows if r['entry'] == '2026-06-01']
    june_contrib_rel26 = sum(r['contrib'] for r in june) / eq0_26
    assert len(june) == 6 and len(c0624) == 3 and len(c0601) == 3
    assert sum(r['net'] > 0 for r in june) == 0
    assert abs(june_contrib_rel26 - (-0.2159)) < 5e-5
    assert abs(sum(r['net'] for r in june) - (-0.6139)) < 5e-5
    assert abs(mean([r['pre'] for r in june]) - 0.0276) < 5e-5
    assert abs(mean([r['hold9'] for r in june]) - (-0.0789)) < 5e-5
    assert abs(mean([r['exitd'] for r in june]) - (-0.0196)) < 5e-5
    assert all(r['exitd'] < 0 for r in c0624) and all(r['exitd'] < 0 for r in june)
    print(f"ASSERT1244 anchors1239 june6 n=6 wins=0/6 contrib_rel_eq2025-12-31={june_contrib_rel26:.4f} "
          f"expected=-0.2159 net_sum={sum(r['net'] for r in june):.4f} expected=-0.6139 "
          f"pre_mean={mean([r['pre'] for r in june]):.4f} hold9_mean={mean([r['hold9'] for r in june]):.4f} "
          f"exitd_mean={mean([r['exitd'] for r in june]):.4f} "
          f"cohort0624_exitd_neg={sum(r['exitd']<0 for r in c0624)}/3 exitd_mean0624={mean([r['exitd'] for r in c0624]):.4f} "
          f"june_exitd_neg={sum(r['exitd']<0 for r in june)}/6")

    # ---- full-period distribution ----
    for key in ('pre', 'hold9', 'exitd', 'gross', 'net', 'ew_hold9', 'ew_exitd'):
        dist("full", rows, key)
    # excess segments vs EW same window
    for r in rows:
        r['hold9_ex'] = r['hold9'] - r['ew_hold9']
        r['exitd_ex'] = r['exitd'] - r['ew_exitd']
    dist("full", rows, 'hold9_ex'); dist("full", rows, 'exitd_ex')
    ch, ce, cc, cn = contrib_line("full", rows)
    print(f"RECON1244 closed_contrib_net_initial_units={cn:.4f} final_eq={eq[-1]:.4f} "
          f"final_minus1={eq[-1]-1:.4f} implied_open_mtm={eq[-1]-1-cn:.4f} "
          f"closed_share_of_final_minus1={cn/(eq[-1]-1):.4f} "
          f"c_exit_share_of_final_minus1={ce/(eq[-1]-1):.4f} "
          f"c_hold_share_of_final_minus1={ch/(eq[-1]-1):.4f}")
    # joint signs
    def joint(label, rs):
        print(f"JOINT1244 {label} n={len(rs)} hold9pos_exitdpos={sum(r['hold9']>0 and r['exitd']>0 for r in rs)} "
              f"hold9pos_exitdneg={sum(r['hold9']>0 and r['exitd']<0 for r in rs)} "
              f"hold9neg_exitdpos={sum(r['hold9']<0 and r['exitd']>0 for r in rs)} "
              f"hold9neg_exitdneg={sum(r['hold9']<0 and r['exitd']<0 for r in rs)} "
              f"exitd_neg_and_net_neg={sum(r['exitd']<0 and r['net']<0 for r in rs)} "
              f"exitd_pos_and_net_pos={sum(r['exitd']>0 and r['net']>0 for r in rs)} "
              f"corr_hold9_exitd={float(np.corrcoef([r['hold9'] for r in rs],[r['exitd'] for r in rs])[0,1]) if len(rs)>2 else float('nan'):.4f}")
    joint("full", rows)
    # sign-group contribution (descriptive accounting, not a filter)
    contrib_line("full_exitd_neg", [r for r in rows if r['exitd'] < 0])
    contrib_line("full_exitd_pos", [r for r in rows if r['exitd'] > 0])
    contrib_line("full_hold9_neg", [r for r in rows if r['hold9'] < 0])
    contrib_line("full_hold9_pos", [r for r in rows if r['hold9'] > 0])
    # extremes of exitd
    for r in sorted(rows, key=lambda r: r['exitd'])[:5] + sorted(rows, key=lambda r: -r['exitd'])[:5]:
        print(f"EXTREME1244 code={r['code']} entry={r['entry']} exit={r['exit']} hold_td={r['hold_td']} "
              f"pre={r['pre']:.4f} hold9={r['hold9']:.4f} exitd={r['exitd']:.4f} gross={r['gross']:.4f} "
              f"net={r['net']:.4f} entcap={r['entcap']:.4f} contrib={r['contrib']:.4f} c_exit={r['c_exit']:.4f} "
              f"ew_exitd={r['ew_exitd']:.4f}")

    # ---- cohort-level (exitd shared within cohort exit day; independence check) ----
    coh_rows = []
    for ent_day in cohorts:
        rs = [r for r in rows if r['entry'] == ent_day]
        coh_rows.append(dict(entry=ent_day, n=len(rs), exit=rs[0]['exit'],
                             hold9=mean([r['hold9'] for r in rs]),
                             exitd=mean([r['exitd'] for r in rs]),
                             pre=mean([r['pre'] for r in rs]),
                             net=mean([r['net'] for r in rs]),
                             entcap=sum(r['entcap'] for r in rs),
                             contrib=sum(r['contrib'] for r in rs),
                             c_hold=sum(r['c_hold'] for r in rs),
                             c_exit=sum(r['c_exit'] for r in rs),
                             c_cost=sum(r['c_cost'] for r in rs),
                             ew_exitd=rs[0]['ew_exitd']))
    for key in ('pre', 'hold9', 'exitd', 'net'):
        v = np.array([r[key] for r in coh_rows], float)
        print(f"COHORTDIST1244 seg={key} n_cohorts={len(v)} mean={v.mean():.4f} med={np.median(v):.4f} "
              f"pos={int((v>0).sum())}/{len(v)} pos_rate={float((v>0).mean()):.4f} "
              f"neg={int((v<0).sum())}/{len(v)} p10={pct(v,10):.4f} p90={pct(v,90):.4f} "
              f"min={v.min():.4f} max={v.max():.4f}")
    print(f"COHORT1244 exitd_allneg_cohorts={sum(all(r['exitd']<0 for r in rows if r['entry']==c) for c in cohorts)}/{len(cohorts)} "
          f"exitd_allpos_cohorts={sum(all(r['exitd']>0 for r in rows if r['entry']==c) for c in cohorts)}/{len(cohorts)} "
          f"cohort_sizes=" + " ".join(f"{s}:{sum(1 for c in cohorts if sum(1 for r in rows if r['entry']==c)==s)}"
                                       for s in sorted(set(sum(1 for r in rows if r['entry']==c) for c in cohorts))))

    # ---- yearly by entry year ----
    # prior year-end equity (last trading day before Jan 1 of entry year; 2021 base = eq at window start)
    base_eq = {}
    for y in range(2021, 2027):
        if y == 2021:
            base_eq[y] = float(eq[0]); base_day = dates[0]
        else:
            idx = max(i for i, d in enumerate(p.days) if d < f"{y}-01-01")
            base_eq[y] = float(eq[idx - a]); base_day = p.days[idx]
        print(f"BASE1244 entry_year={y} base_day={base_day} base_eq={base_eq[y]:.4f}")
    yearly_net = {}
    for y in range(2021, 2027):
        rs = [r for r in rows if r['entry_year'] == y]
        if not rs:
            print(f"YEAR1244 entry_year={y} n=0"); continue
        print(f"YEAR1244 entry_year={y} n={len(rs)} cohorts={len(set(r['entry'] for r in rs))} "
              f"exit_days={len(set(r['exit'] for r in rs))} wins_net={sum(r['net']>0 for r in rs)}/{len(rs)} "
              f"deferred={sum(r['deferred'] for r in rs)} cross_year={sum(r['exit_year']!=y for r in rs)}")
        for key in ('pre', 'hold9', 'exitd', 'net', 'ew_exitd', 'exitd_ex'):
            dist(f"y{y}", rs, key)
        joint(f"y{y}", rs)
        _, _, _, cn_y = contrib_line(f"y{y}", rs, denom=base_eq[y], denom_name=f"base_eq{y}")
        yearly_net[y] = cn_y
        print(f"YEARSH1244 entry_year={y} c_net={cn_y:.4f} share_of_full_closed_net={cn_y/cn:.4f} "
              f"c_exit={sum(r['c_exit'] for r in rs):.4f} share_of_full_c_exit={sum(r['c_exit'] for r in rs)/ce:.4f} "
              f"c_hold={sum(r['c_hold'] for r in rs):.4f} share_of_full_c_hold={sum(r['c_hold'] for r in rs)/ch:.4f}")
    assert abs(sum(yearly_net.values()) - cn) < 1e-9
    # two segments by entry year
    for label, ys in (("seg21-23", (2021, 2022, 2023)), ("seg24-26", (2024, 2025, 2026))):
        rs = [r for r in rows if r['entry_year'] in ys]
        for key in ('hold9', 'exitd'):
            dist(label, rs, key)
        contrib_line(label, rs)

    here = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(here, "trades1244.csv")
    fields = [k for k in rows[0] if k not in ("ent_idx", "x_idx", "i_idx")]
    with open(csv_path, "w", newline="") as fh:
        wtr = csv.DictWriter(fh, fieldnames=fields); wtr.writeheader()
        for r in rows:
            wtr.writerow({k: (f"{r[k]:.6f}" if isinstance(r[k], float) else r[k]) for k in fields})
    print(f"CSV1244 wrote {csv_path} rows={len(rows)}")
    print("TRIALS1244 trials=1; descriptive full-period exitd/hold9 distribution by entry year only, "
          "0 new parameters, 0 search, no filter/rule/weight change proposed; question singled out "
          "ex post because 1239 found 2026-06-24 cohort exitd 3/3 negative; panic rule frozen via "
          "981 engine, panel 942 ext; hist ~15000 param sets selection bias not removed")
    print("NOTE1244 pre segment is not held (entry at entry-day close) and is excluded from gross; "
          "hold9 is interior to exit-1 (9 td unless deferred, then hold_td-1 td); hold9+exitd compound "
          "to gross exactly; net=gross-0.005; contrib in initial-equity units, closed sum plus implied "
          "open MTM reconciles to final_eq-1; share_of_net can exceed 1 or be negative when segment "
          "parts offset, abs_share is magnitude composition; yearly by entry year, cross-year trades "
          "counted in entry year; trades within a cohort share entry/exit days so 120 trades are not "
          "120 independent observations (41 entry cohorts); EW windows use panel mret descriptively, "
          "no excess-return claim; 2026-12-09..11 isST placeholder unverified affects full-period tail "
          "trigger check; delisted final-crash completeness, dividend adjustment, slippage beyond "
          "fixed cost unverified; deterministic single run, p10/p90 are point values; pseudo-OOS, "
          "true OOS unverified. Paper only, no orders.")
    print("DONE1244")

if __name__ == "__main__":
    main()
