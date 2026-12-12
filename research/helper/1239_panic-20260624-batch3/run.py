#!/usr/bin/env python3
"""1239 panic 2026-06-24 entry batch 3 trades vs 2026-06-01 batch 3 trades.
1234 anchors: June 6 trades, zero wins, contrib -0.2159; 06-24 cohort share 0.6287.
Descriptive only, trials=1, 0 new params, no filter/rule/weight change, no
orders. First reproduce 1234 anchors (2026 panic factor 0.9284 at 0.5% cost;
2026-06 entry 6 trades contrib -0.2159, 0 wins), then decompose each of the
6 trades into three verifiable segments:
  pre    = Cf[entry]/Cf[trig]-1      (trigger close -> entry close, NOT held;
                                       entry is at entry-day close)
  hold9  = Cf[exit-1]/Cf[entry]-1    (holding interior, 9 trading days)
  exitd  = Cf[exit]/Cf[exit-1]-1     (exit day)
with (1+hold9)*(1+exitd)-1 == gross == Cf[exit]/Cf[entry]-1 (asserted),
net = gross - cost (engine subtracts cost once), contrib =
entcap*net/eq_2025-12-31. Main-board EW (panel mret) over the identical
windows is printed as descriptive context only. Frozen panic rule via
~/workspace/helper981/run.py run_panic; panel ~/workspace/helper942 ext to
2026-12-11 (2026-12-09..11 isST placeholder False / amount NaN unverified).
Paper only, offline."""
import os, sys, hashlib, warnings, importlib.util, csv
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

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST1239 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    start26 = max(i for i, d in enumerate(p.days) if d < "2026-01-01")
    print(f"WINDOW1239 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"panic_trigger_days_in_window={int((p.nDN[a:b]>=50).sum())} "
          f"start2026_base={p.days[start26]} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1239 panic frozen: trigger t-1 nDN>=50 (main-board LD R<=-0.095 & PIT non-ST & valid), "
          "entry close t (trigger+1 trading day) free slots of 3, picks panic_picks(t-1) "
          "r20pct+vrpct ascending filtered traded/R<0.095/not held, planned exit entry+10 close "
          "deferred if invalid/limit-down, gross=Cf[exit]/Cf[entry]-1, net=gross-cost subtracted once; "
          "segments pre=Cf[entry]/Cf[trig]-1 (not held) hold9=Cf[exit-1]/Cf[entry]-1 "
          "exitd=Cf[exit]/Cf[exit-1]-1, (1+hold9)*(1+exitd)-1=gross; contrib=entcap*net/eq_2025-12-31; "
          "June batch = entered in 2026-06 (two cohorts, triggers 2026-05-29 and 2026-06-23); "
          "trials=1 descriptive 0 new params no filter")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1239 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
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
        print(f"LEG1239 panic cost={cost:.3%} term={eq[-1]:.4f} expected1234={exp_term[cost]:.4f} "
              f"mdd={eng.mdd(eq):.4f} ntr_closed={len(tr)} n_entry_cohorts={len(set(t[0] for t in tr))} "
              f"eq_2025-12-31={eq[start26-a]:.4f} factor2026={f26:.4f} expected1234={exp_2026[cost]:.4f} "
              f"log2026={np.log(f26):.4f}")
    print("ASSERT1239 anchors panic term 2.4369/2.2082/1.8118 and 2026 factor 0.9571/0.9284/0.8734 all match 4dp (1234)")
    eq, trades, pdays = store[0.005]
    eq0 = float(eq[start26 - a]); f26 = float(eq[-1] / eq0)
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
    print(f"RAND1239 rand-panic cost=0.500% term_med={med(reqs[:,-1]):.4f} "
          f"term_p10={np.percentile(reqs[:,-1],10):.4f} term_p90={np.percentile(reqs[:,-1],90):.4f} "
          f"factor2026_med={med(rand_f26):.4f} factor2026_p10={np.percentile(rand_f26,10):.4f} "
          f"factor2026_p90={np.percentile(rand_f26,90):.4f} "
          f"panic_vs_rand_weekly_diff_t_med={med(diff_ts):.2f} "
          f"panic2026_below_rand_med={int(f26 < med(rand_f26))} "
          f"panic2026_pctile_in_rand={float((rand_f26 < f26).mean()):.4f}")

    # ---- 2026 context for shares (closed entered 2026; open MTM from 1229
    # reconstruction is not needed for June, but factor identity is printed
    # via closed contrib + implied open = factor-1) ----
    rows26 = []
    for (ent, x, i, r, cap) in trades:
        if p.days[ent].startswith("2026-"):
            rows26.append(dict(ent=ent, x=x, i=i, gross=float(r),
                               net=float(r - 0.005), entcap=float(cap),
                               contrib=float(cap * (r - 0.005) / eq0)))
    closed26_contrib = sum(r['contrib'] for r in rows26)
    print(f"CTX2026_1239 eq_2025-12-31={eq0:.4f} eq_2026-12-11={eq[-1]:.4f} factor2026={f26:.4f} "
          f"factor_minus1={f26-1:.4f} closed_entered2026_n={len(rows26)} "
          f"closed_contrib_sum={closed26_contrib:.4f} implied_open_mtm_contrib={f26-1-closed26_contrib:.4f} "
          f"closed_net_sum={sum(r['net'] for r in rows26):.4f} "
          f"closed_wins={sum(r['net']>0 for r in rows26)}/{len(rows26)}")

    # negative entry-cohort contrib sum in 2026 (closed cohorts only; the
    # 2026-12-07 open cohort is positive per 1229, so this equals 1229's
    # neg_cohort_contrib_sum -0.4147)
    from collections import defaultdict
    coh_contrib = defaultdict(float)
    for r in rows26:
        coh_contrib[p.days[r['ent']]] += r['contrib']
    neg_coh = {k: v for k, v in coh_contrib.items() if v < 0}
    print(f"NEGCOH1239 neg_closed_cohorts={len(neg_coh)} neg_cohort_contrib_sum={sum(neg_coh.values()):.4f} "
          + " ".join(f"{k}:{v:.4f}" for k, v in sorted(neg_coh.items())))

    # ---- June 2026 entry batch: the 6 trades ----
    june = [r for r in rows26 if p.days[r['ent']].startswith("2026-06")]
    june.sort(key=lambda r: (r['ent'], -r['entcap']))
    assert len(june) == 6, len(june)
    june_contrib = sum(r['contrib'] for r in june)
    june_net = sum(r['net'] for r in june)
    june_wins = sum(r['net'] > 0 for r in june)
    assert june_wins == 0 and abs(june_contrib - (-0.2159)) < 5e-5, (june_wins, june_contrib)
    print(f"ASSERT1239 june2026_entry n=6 wins=0/6 contrib={june_contrib:.4f} expected1234=-0.2159 "
          f"net_sum={june_net:.4f} expected1234=-0.6139 gross_sum={sum(r['gross'] for r in june):.4f}")
    assert abs(june_net - (-0.6139)) < 5e-5

    pick_rank = {}
    for trig_day in sorted(set(r['ent'] - 1 for r in june)):
        lst = eng.panic_picks(p, trig_day)
        for rank, i in enumerate(lst, 1):
            pick_rank[(trig_day, i)] = rank

    out_rows = []
    for k, r in enumerate(june, 1):
        ent, x, i = r['ent'], r['x'], r['i']; trig = ent - 1
        assert x - ent == 10, (p.days[ent], p.days[x])
        pre = float(p.Cf[ent, i] / p.Cf[trig, i] - 1)
        hold9 = float(p.Cf[x - 1, i] / p.Cf[ent, i] - 1)
        exitd = float(p.Cf[x, i] / p.Cf[x - 1, i] - 1)
        gross = float(p.Cf[x, i] / p.Cf[ent, i] - 1)
        assert abs(gross - r['gross']) < 1e-12
        assert abs((1 + hold9) * (1 + exitd) - 1 - gross) < 1e-12
        ew_pre = float(p.mret[ent])
        ew_hold9 = float(np.prod(1 + p.mret[ent + 1:x]) - 1)
        ew_exitd = float(p.mret[x])
        ew_hold = float(np.prod(1 + p.mret[ent + 1:x + 1]) - 1)
        cum = {kk: float(p.Cf[ent + kk, i] / p.Cf[ent, i] - 1) for kk in (1, 3, 5, 9, 10)}
        path = np.array([p.Cf[ent + kk, i] / p.Cf[ent, i] - 1 for kk in range(1, 11)])
        daily = np.array([p.R[ent + kk, i] for kk in range(1, 11)])
        row = dict(
            seq=k, seq1229=12 + k, trig=p.days[trig], nDN=int(p.nDN[trig]),
            entry=p.days[ent], exit=p.days[x], code=p.syms[i], hold_td=x - ent,
            pick_rank_trig=pick_rank.get((trig, i), -1),
            r20_trig=float(p.r20[trig, i]), vr_trig=float(p.vr[trig, i]),
            cf_trig=float(p.Cf[trig, i]), cf_entry=float(p.Cf[ent, i]),
            cf_exitm1=float(p.Cf[x - 1, i]), cf_exit=float(p.Cf[x, i]),
            r_trig=float(p.R[trig, i]), pre=pre, hold9=hold9, exitd=exitd,
            gross=gross, net=r['net'], entcap=r['entcap'],
            weight_rel_eq0=r['entcap'] / eq0, contrib=r['contrib'],
            contrib_share_june=r['contrib'] / june_contrib,
            ew_pre=ew_pre, ew_hold9=ew_hold9, ew_exitd=ew_exitd, ew_hold=ew_hold,
            excess_gross_vs_ew=gross - ew_hold,
            cum1=cum[1], cum3=cum[3], cum5=cum[5], cum9=cum[9], cum10=cum[10],
            path_min=float(path.min()), path_min_day=int(path.argmin() + 1),
            path_max=float(path.max()), path_max_day=int(path.argmax() + 1),
            worst_daily=float(daily.min()), worst_daily_day=int(daily.argmin() + 1),
            best_daily=float(daily.max()), best_daily_day=int(daily.argmax() + 1),
            down_days=int((daily < 0).sum()),
            ld_days=int((daily <= -0.095).sum()), lu_days=int((daily >= 0.095).sum()),
            valid_hold_days=int(p.valid[ent + 1:x + 1, i].sum()),
            ent_idx=ent, x_idx=x, i_idx=i)
        out_rows.append(row)
        print(f"TRADE1239 seq={k} seq1229={row['seq1229']} trig={row['trig']} nDN={row['nDN']} "
              f"entry={row['entry']} exit={row['exit']} code={row['code']} hold_td={row['hold_td']} "
              f"pick_rank_trig={row['pick_rank_trig']} r20_trig={row['r20_trig']:.4f} vr_trig={row['vr_trig']:.4f} "
              f"cf_trig={row['cf_trig']:.4f} cf_entry={row['cf_entry']:.4f} cf_exitm1={row['cf_exitm1']:.4f} cf_exit={row['cf_exit']:.4f} "
              f"r_trig={row['r_trig']:.4f} pre_notheld={pre:.4f} hold9={hold9:.4f} exitd={exitd:.4f} "
              f"gross={gross:.4f} net05={r['net']:.4f} entcap={r['entcap']:.4f} "
              f"weight_rel_eq0={row['weight_rel_eq0']:.4f} contrib={r['contrib']:.4f} "
              f"contrib_share_june={row['contrib_share_june']:.4f}")
        print(f"EWSEG1239 seq={k} code={row['code']} ew_pre={ew_pre:.4f} ew_hold9={ew_hold9:.4f} "
              f"ew_exitd={ew_exitd:.4f} ew_hold10={ew_hold:.4f} excess_gross_vs_ew={row['excess_gross_vs_ew']:.4f} "
              f"pre_minus_ew={pre-ew_pre:.4f} hold9_minus_ew={hold9-ew_hold9:.4f} exitd_minus_ew={exitd-ew_exitd:.4f}")
        print(f"PATH1239 seq={k} code={row['code']} cum1={cum[1]:.4f} cum3={cum[3]:.4f} cum5={cum[5]:.4f} "
              f"cum9={cum[9]:.4f} cum10={cum[10]:.4f} path_min={row['path_min']:.4f}@+{row['path_min_day']} "
              f"path_max={row['path_max']:.4f}@+{row['path_max_day']} worst_daily={row['worst_daily']:.4f}@+{row['worst_daily_day']} "
              f"best_daily={row['best_daily']:.4f}@+{row['best_daily_day']} down_days={row['down_days']}/10 "
              f"ld_days={row['ld_days']} lu_days={row['lu_days']} valid_hold_days={row['valid_hold_days']}/10")

    def agg(label, rows):
        w = np.array([r['entcap'] for r in rows]); w = w / w.sum()
        def wm(key): return float(np.sum(w * np.array([r[key] for r in rows])))
        print(f"{label} n={len(rows)} wins={sum(r['net']>0 for r in rows)}/{len(rows)} "
              f"gross_sum={sum(r['gross'] for r in rows):.4f} gross_mean={mean([r['gross'] for r in rows]):.4f} "
              f"gross_med={med([r['gross'] for r in rows]):.4f} net_sum={sum(r['net'] for r in rows):.4f} "
              f"net_mean={mean([r['net'] for r in rows]):.4f} net_med={med([r['net'] for r in rows]):.4f} "
              f"prod_1pnet={float(np.prod([1+r['net'] for r in rows])):.4f} "
              f"entcap_sum={sum(r['entcap'] for r in rows):.4f} contrib={sum(r['contrib'] for r in rows):.4f} "
              f"pre_mean={mean([r['pre'] for r in rows]):.4f} pre_med={med([r['pre'] for r in rows]):.4f} pre_wmean={wm('pre'):.4f} pre_neg={sum(r['pre']<0 for r in rows)}/{len(rows)} "
              f"hold9_mean={mean([r['hold9'] for r in rows]):.4f} hold9_med={med([r['hold9'] for r in rows]):.4f} hold9_wmean={wm('hold9'):.4f} hold9_neg={sum(r['hold9']<0 for r in rows)}/{len(rows)} "
              f"exitd_mean={mean([r['exitd'] for r in rows]):.4f} exitd_med={med([r['exitd'] for r in rows]):.4f} exitd_wmean={wm('exitd'):.4f} exitd_neg={sum(r['exitd']<0 for r in rows)}/{len(rows)} "
              f"ew_hold_mean={mean([r['ew_hold'] for r in rows]):.4f} excess_mean={mean([r['excess_gross_vs_ew'] for r in rows]):.4f} "
              f"excess_med={med([r['excess_gross_vs_ew'] for r in rows]):.4f}")
    for entry_day in sorted(set(r['entry'] for r in out_rows)):
        rows = [r for r in out_rows if r['entry'] == entry_day]
        agg(f"COHORT1239 entry={entry_day} trig={rows[0]['trig']} nDN={rows[0]['nDN']} exit={rows[0]['exit']}", rows)
        # entcap-weighted MTM contribution path by holding day (cost not yet
        # deducted; at k=10 subtract cost contrib to reach final contrib)
        path_c = []
        for kk in range(0, 11):
            c = sum(r['entcap'] * (p.Cf[r['ent_idx'] + kk, r['i_idx']] / p.Cf[r['ent_idx'], r['i_idx']] - 1)
                    for r in rows) / eq0
            path_c.append(c)
        print(f"COHPATH1239 entry={entry_day} mtm_contrib_k0..k10=" +
              " ".join(f"{c:.4f}" for c in path_c) +
              f" final_contrib_after_cost={sum(r['contrib'] for r in rows):.4f} "
              f"cost_contrib={sum(r['entcap'] for r in rows)*0.005/eq0:.4f}")
    agg("JUNE1239 entry_month=2026-06", out_rows)
    print(f"SHARE1239 june_contrib={june_contrib:.4f} share_of_2026_factor_minus1={june_contrib/(f26-1):.4f} "
          f"share_of_2026_closed_contrib={june_contrib/closed26_contrib:.4f} "
          f"share_of_neg_cohort_contrib={june_contrib/sum(neg_coh.values()):.4f} "
          f"june_net_sum={june_net:.4f} share_of_2026_closed_net_sum={june_net/sum(r['net'] for r in rows26):.4f} "
          f"cost_in_june_net={6*0.005:.4f} worst_trade_contrib={min(r['contrib'] for r in out_rows):.4f} "
          f"worst_trade={min(out_rows, key=lambda r: r['contrib'])['code']}@{min(out_rows, key=lambda r: r['contrib'])['entry']} "
          f"worst_share_june={min(r['contrib'] for r in out_rows)/june_contrib:.4f} "
          f"rest2026_contrib_offset={(f26-1)-june_contrib:.4f} "
          f"cohort_2026-06-01_share_june={sum(r['contrib'] for r in out_rows if r['entry']=='2026-06-01')/june_contrib:.4f} "
          f"cohort_2026-06-24_share_june={sum(r['contrib'] for r in out_rows if r['entry']=='2026-06-24')/june_contrib:.4f} "
          f"excess_neg={sum(r['excess_gross_vs_ew']<0 for r in out_rows)}/6 "
          f"down_days_total={sum(r['down_days'] for r in out_rows)}/60 "
          f"ld_days_total={sum(r['ld_days'] for r in out_rows)}")


    # ---- 1239 focus: 2026-06-24 cohort (3) vs 2026-06-01 cohort (3) ----
    c0601=[r for r in out_rows if r['entry']=='2026-06-01']
    c0624=[r for r in out_rows if r['entry']=='2026-06-24']
    assert len(c0601)==3 and len(c0624)==3
    contrib0601=sum(r['contrib'] for r in c0601); contrib0624=sum(r['contrib'] for r in c0624)
    share0624=contrib0624/june_contrib; share0601=contrib0601/june_contrib
    assert abs(share0624-0.6287)<5e-5, share0624
    assert abs(contrib0624-(-0.1357))<5e-5 and abs(contrib0601-(-0.0802))<5e-5
    # segment means anchors from 1234 (June 6)
    assert abs(mean([r['pre'] for r in out_rows])-0.0276)<5e-5
    assert abs(mean([r['hold9'] for r in out_rows])-(-0.0789))<5e-5
    assert abs(mean([r['exitd'] for r in out_rows])-(-0.0196))<5e-5
    print(f"ASSERT1239 anchors1234 june6 contrib={june_contrib:.4f} pre_mean={mean([r['pre'] for r in out_rows]):.4f} hold9_mean={mean([r['hold9'] for r in out_rows]):.4f} exitd_mean={mean([r['exitd'] for r in out_rows]):.4f} cohort0624_contrib={contrib0624:.4f} cohort0601_contrib={contrib0601:.4f} share0624_of_june6={share0624:.4f} expected1234=0.6287 share0601_of_june6={share0601:.4f}")
    print(f"DENOM1239 share0624 numerator=cohort2026-06-24_contrib={contrib0624:.4f} denominator=june2026_entry6_contrib={june_contrib:.4f} ratio={share0624:.4f}; alt_denominators neg_cohort2026_contrib={sum(neg_coh.values()):.4f} ratio={contrib0624/sum(neg_coh.values()):.4f} closed2026_contrib={closed26_contrib:.4f} ratio={contrib0624/closed26_contrib:.4f} factor2026_minus1={f26-1:.4f} ratio={contrib0624/(f26-1):.4f} june_net_sum={june_net:.4f} cohort0624_net_sum={sum(r['net'] for r in c0624):.4f} net_ratio={sum(r['net'] for r in c0624)/june_net:.4f}")
    for label,rows in (("2026-06-24",c0624),("2026-06-01",c0601)):
        tot=sum(r['contrib'] for r in rows)
        for r in rows:
            # exact contrib decomposition: net = hold9 + (1+hold9)*exitd - 0.005
            w=r['entcap']/eq0
            ch=w*r['hold9']; ce=w*(1+r['hold9'])*r['exitd']; cc=w*(-0.005)
            assert abs(ch+ce+cc-r['contrib'])<1e-12
            print(f"BATCH1239 cohort={label} code={r['code']} trig={r['trig']} nDN={r['nDN']} entry={r['entry']} exit={r['exit']} pre_notheld={r['pre']:.4f} hold9={r['hold9']:.4f} exitd={r['exitd']:.4f} gross={r['gross']:.4f} net05={r['net']:.4f} entcap={r['entcap']:.4f} weight_rel_eq0={r['weight_rel_eq0']:.4f} contrib={r['contrib']:.4f} share_within_cohort={r['contrib']/tot:.4f} share_of_june6={r['contrib']/june_contrib:.4f} contrib_hold9_part={ch:.4f} contrib_exitd_part={ce:.4f} contrib_cost_part={cc:.4f} ew_pre={r['ew_pre']:.4f} ew_hold9={r['ew_hold9']:.4f} ew_exitd={r['ew_exitd']:.4f} ew_hold10={r['ew_hold']:.4f} excess={r['excess_gross_vs_ew']:.4f}")
        w=np.array([r['entcap'] for r in rows]); wn=w/w.sum()
        def wm2(k): return float(np.sum(wn*np.array([r[k] for r in rows])))
        ch=sum(r['entcap']/eq0*r['hold9'] for r in rows)
        ce=sum(r['entcap']/eq0*(1+r['hold9'])*r['exitd'] for r in rows)
        cc=sum(r['entcap']/eq0*(-0.005) for r in rows)
        print(f"COH1239 cohort={label} n=3 wins={sum(r['net']>0 for r in rows)}/3 contrib={tot:.4f} share_of_june6={tot/june_contrib:.4f} gross_sum={sum(r['gross'] for r in rows):.4f} gross_mean={mean([r['gross'] for r in rows]):.4f} net_sum={sum(r['net'] for r in rows):.4f} net_mean={mean([r['net'] for r in rows]):.4f} entcap_sum={sum(r['entcap'] for r in rows):.4f} pre_mean={mean([r['pre'] for r in rows]):.4f} pre_med={med([r['pre'] for r in rows]):.4f} pre_wmean={wm2('pre'):.4f} pre_neg={sum(r['pre']<0 for r in rows)}/3 hold9_mean={mean([r['hold9'] for r in rows]):.4f} hold9_med={med([r['hold9'] for r in rows]):.4f} hold9_wmean={wm2('hold9'):.4f} hold9_neg={sum(r['hold9']<0 for r in rows)}/3 exitd_mean={mean([r['exitd'] for r in rows]):.4f} exitd_med={med([r['exitd'] for r in rows]):.4f} exitd_wmean={wm2('exitd'):.4f} exitd_neg={sum(r['exitd']<0 for r in rows)}/3 contrib_hold9_part={ch:.4f} contrib_exitd_part={ce:.4f} contrib_cost_part={cc:.4f} ew_pre={rows[0]['ew_pre']:.4f} ew_hold9={rows[0]['ew_hold9']:.4f} ew_exitd={rows[0]['ew_exitd']:.4f} ew_hold10={rows[0]['ew_hold']:.4f} excess_mean={mean([r['excess_gross_vs_ew'] for r in rows]):.4f} excess_med={med([r['excess_gross_vs_ew'] for r in rows]):.4f} down_days={sum(r['down_days'] for r in rows)}/30 ld_days={sum(r['ld_days'] for r in rows)}")
    def cm(rows,k): return mean([r[k] for r in rows])
    print(f"DIFF1239 cohort0624_minus_0601 contrib={contrib0624-contrib0601:.4f} share_pp={share0624-share0601:.4f} gross_mean={cm(c0624,'gross')-cm(c0601,'gross'):.4f} net_mean={cm(c0624,'net')-cm(c0601,'net'):.4f} pre_mean={cm(c0624,'pre')-cm(c0601,'pre'):.4f} hold9_mean={cm(c0624,'hold9')-cm(c0601,'hold9'):.4f} exitd_mean={cm(c0624,'exitd')-cm(c0601,'exitd'):.4f} excess_mean={cm(c0624,'excess_gross_vs_ew')-cm(c0601,'excess_gross_vs_ew'):.4f} entcap_sum={sum(r['entcap'] for r in c0624)-sum(r['entcap'] for r in c0601):.4f} ew_hold10={c0624[0]['ew_hold']-c0601[0]['ew_hold']:.4f}")
    # rank-matched pairs (pick_rank 1/2/3) descriptive only
    for rank in (1,2,3):
        a=[r for r in c0601 if r['pick_rank_trig']==rank][0]; b=[r for r in c0624 if r['pick_rank_trig']==rank][0]
        print(f"RANKPAIR1239 rank={rank} code0601={a['code']} code0624={b['code']} pre_diff={b['pre']-a['pre']:.4f} hold9_diff={b['hold9']-a['hold9']:.4f} exitd_diff={b['exitd']-a['exitd']:.4f} gross_diff={b['gross']-a['gross']:.4f} contrib_diff={b['contrib']-a['contrib']:.4f}")

    # daily detail for the two holding windows (EW + nDN context, descriptive)
    for entry_day in sorted(set(r['entry'] for r in out_rows)):
        rows = [r for r in out_rows if r['entry'] == entry_day]
        ent, x = rows[0]['ent_idx'], rows[0]['x_idx']
        for t in range(ent - 1, x + 1):
            seg = "trig" if t == ent - 1 else ("entry" if t == ent else
                  ("exit" if t == x else f"hold+{t-ent}"))
            print(f"DAY1239 cohort_entry={entry_day} date={p.days[t]} seg={seg} nDN={int(p.nDN[t])} "
                  f"ew_mret={float(p.mret[t]):.4f} " +
                  " ".join(f"{r['code']}_R={float(p.R[t, r['i_idx']]):.4f}" for r in rows))

    here = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(here, "trades1239.csv")
    fields = [k for k in out_rows[0] if k not in ("ent_idx", "x_idx", "i_idx")]
    with open(csv_path, "w", newline="") as fh:
        wtr = csv.DictWriter(fh, fieldnames=fields); wtr.writeheader()
        for r in out_rows:
            wtr.writerow({k: (f"{r[k]:.6f}" if isinstance(r[k], float) else r[k]) for k in fields})
    print(f"CSV1239 wrote {csv_path} rows={len(out_rows)}")
    print("TRIALS1239 trials=1; descriptive 2026-06-24 cohort vs 2026-06-01 cohort decomposition only, 0 new parameters, "
          "0 search, no filter/rule/weight change proposed; cohort singled out ex post because 1234 found "
          "it 0.6287 of June-6 contribution; panic rule frozen via 981 engine, "
          "panel 942 ext; hist ~15000 param sets selection bias not removed")
    print("NOTE1239 pre segment is not held (entry at entry-day close) and is excluded from gross; "
          "hold9+exitd compound to gross exactly; net=gross-0.005; prod_1pnet is per-trade descriptive "
          "compounding across parallel slots/cohorts, NOT portfolio factor; portfolio reconciliation "
          "uses entcap-weighted contrib rel to 2025-12-31 equity; EW windows use panel mret "
          "(main-board traded non-bad mean Rc) descriptively, no excess-return claim; "
          "2026-12-09..11 isST placeholder unverified does not touch June prices but affects full-period "
          "tail trigger check; delisted final-crash completeness, dividend adjustment, slippage beyond "
          "fixed cost unverified; deterministic single run, p10/p90 are point values; pseudo-OOS, "
          "true OOS unverified. Paper only, no orders.")
    print("DONE1239")

if __name__ == "__main__":
    main()
