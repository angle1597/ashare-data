#!/usr/bin/env python3
"""1229 panic-leg 2026 drag trades. Descriptive only, trials=1, 0 new params,
no filter/rule proposed. Background: 1224 eps-two-leg 2026 panic factor 0.9284
(0.5% cost) dragged the combo. This item lists every panic trade entered in
2026 (trigger day in 2026; entry = next trading day close) trade by trade,
clusters them by entry month (and, attached, by trigger month), and reconciles
the 2026 panic factor exactly: closed-trade contributions + open-at-2026-12-11
MTM contribution (cost not yet deducted by engine) == factor-1, relative to
2025-12-31 close equity. No carry-in position existed at 2025-12-31 (asserted
via slot reconstruction identical to engine trades/equity).

Frozen panic rule (engine ~/workspace/helper981/run.py run_panic, verbatim):
trigger day t-1 with main-board limit-down count nDN>=50 (LD & PIT non-ST);
entry at close of t (t+1 relative to trigger) into free slots of 3, picks =
panic_picks(t-1) ranking (r20 pct + volume-ratio pct ascending, main-board,
valid, PIT non-ST, close>=3) filtered to traded at t and R[t]<0.095, not held;
planned exit t+10 close, deferred while exit day invalid or limit-down
(R<=-0.095), forced only if t==b and planned exit reached; gross =
Cf[exit]/Cf[entry]-1 (forward-filled close), slot cap *= (1+gross-cost),
i.e. net return = gross-cost (cost subtracted once, roundtrip tier
0.25/0.5/1%). Positions whose planned exit is beyond 2026-12-11 stay open:
equity marks them to Cf[2026-12-11], no cost deducted, absent from engine
trade list; reconstructed here and asserted identical otherwise.
Panel ~/workspace/helper942 ext to 2026-12-11; 2026-12-09..11 isST placeholder
False / amount NaN unverified (942). Anchors asserted: full-period panic term
2.4369/2.2082/1.8118, 2026 factor 0.9571/0.9284/0.8734 (1224), monthly 2026
panic factors vs 1224. Paper only, offline."""
import os, sys, hashlib, warnings, importlib.util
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

def reconstruct_slots(p, a, b, cost):
    """Slot-state reconstruction of run_panic (deterministic, rand=False) to
    expose open positions and per-trigger free slots. Asserted identical to
    engine trades and equity by caller; not a rule change."""
    K = 3
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K
    exd = [0] * K; entcap = [0.0] * K
    eq = np.zeros(b - a + 1); trades = []; trig_log = []
    for t in range(a, b + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b):
                r = p.Cf[t, i] / p.Cf[ent[j], i] - 1; cap[j] *= (1 + r - cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and t - 1 >= 0 and p.nDN[t - 1] >= 50:
            free = [j for j in range(K) if hold[j] < 0]
            pick = []
            if free:
                pool = [i for i in eng.panic_picks(p, t - 1)
                        if np.isfinite(p.C[t, i]) and p.R[t, i] < 0.095
                        and i not in {h for h in hold if h >= 0}]
                pick = pool[:len(free)]
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]
            trig_log.append(dict(trig=t - 1, entry=t, nDN=int(p.nDN[t - 1]),
                                 free=len(free), entered=len(pick)))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = cap[j] * p.Cf[t, hold[j]] / p.Cf[ent[j], hold[j]]
        eq[t - a] = v.sum()
    open_pos = [dict(slot=j, ent=ent[j], exd=exd[j], i=hold[j],
                     entcap=float(entcap[j]))
                for j in range(K) if hold[j] >= 0]
    return eq, trades, trig_log, open_pos

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST1229 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    start26 = max(i for i, d in enumerate(p.days) if d < "2026-01-01")
    print(f"WINDOW1229 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"panic_trigger_days_in_window={int((p.nDN[a:b]>=50).sum())} "
          f"start2026_base={p.days[start26]} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1229 panic frozen: trigger t-1 nDN>=50 (main-board limit-down, PIT non-ST), "
          "entry close t (trigger+1 trading day) free slots of 3, picks panic_picks(t-1) "
          "r20pct+vrpct ascending filtered traded/R<0.095/not held, planned exit entry+10 close "
          "deferred if invalid/limit-down, gross=Cf[exit]/Cf[entry]-1, net=gross-cost subtracted once; "
          "open beyond 2026-12-11 marked to Cf[2026-12-11] cost not deducted; "
          "2026 cohort = entered in 2026 (trigger in 2026); contrib rel to 2025-12-31 equity; "
          "trials=1 descriptive 0 new params no filter")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1229 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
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
        print(f"LEG1229 panic cost={cost:.3%} term={eq[-1]:.4f} expected1224={exp_term[cost]:.4f} "
              f"mdd={eng.mdd(eq):.4f} ntr_closed={len(tr)} n_entry_cohorts={len(set(t[0] for t in tr))} "
              f"eq_2025-12-31={eq[start26-a]:.4f} factor2026={f26:.4f} expected1224={exp_2026[cost]:.4f} "
              f"log2026={np.log(f26):.4f}")
    print("ASSERT1229 anchors panic term 2.4369/2.2082/1.8118 and 2026 factor 0.9571/0.9284/0.8734 all match 4dp (1224)")

    eq, trades, pdays = store[0.005]
    eq0 = float(eq[start26 - a]); f26 = float(eq[-1] / eq0)
    eng.summarize("panic cost=0.500%", eq[None, :], dates, ret_yrs, ew_w)

    # random-panic control (same trigger/slots/hold, random picks, 30 seeds)
    reqs = []
    for sd in range(30):
        e_r, _, _ = eng.run_panic(p, a, b, 0.005, sd, rand=True); reqs.append(e_r)
    reqs = np.array(reqs)
    eng.summarize("rand-panic cost=0.500%", reqs, dates, ret_yrs, ew_w)
    pan_w = eng.weekly_log(eq, dates)
    diff_ts = []
    for sd in range(30):
        rw = eng.weekly_log(reqs[sd], dates)
        df = pd.concat([pan_w, rw], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        diff_ts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    rand_f26 = reqs[:, -1] / reqs[:, start26 - a]
    print(f"RAND1229 rand-panic cost=0.500% term_med={med(reqs[:,-1]):.4f} "
          f"term_p10={np.percentile(reqs[:,-1],10):.4f} term_p90={np.percentile(reqs[:,-1],90):.4f} "
          f"factor2026_med={med(rand_f26):.4f} factor2026_p10={np.percentile(rand_f26,10):.4f} "
          f"factor2026_p90={np.percentile(rand_f26,90):.4f} "
          f"panic_vs_rand_weekly_diff_t_med={med(diff_ts):.2f} "
          f"panic2026_below_rand_med={int(f26 < med(rand_f26))} "
          f"panic2026_pctile_in_rand={float((rand_f26 < f26).mean()):.4f}")

    # slot reconstruction: open positions + trigger log, asserted identical
    eq_r, tr_r, trig_log, open_pos = reconstruct_slots(p, a, b, 0.005)
    assert tr_r == trades and np.max(np.abs(eq_r - eq)) < 1e-12
    carry = [t for t in trades if t[0] <= start26 and t[1] > start26]
    print(f"RECON1229 reconstruction_trades_identical=1 equity_maxdiff={np.max(np.abs(eq_r-eq)):.2e} "
          f"carryin_open_at_2025-12-31={len(carry)} open_at_2026-12-11={len(open_pos)} "
          f"trigger_days_total={len(trig_log)}")
    for op in open_pos:
        print(f"OPENSLOT1229 slot={op['slot']} sym={p.syms[op['i']]} entry={p.days[op['ent']]} "
              f"planned_exit_idx={op['exd']} panel_last_idx={b} entcap={op['entcap']:.4f}")

    # placeholder days: nDN under placeholder isST (unverified), no trigger check
    for d in ("2026-12-09", "2026-12-10", "2026-12-11"):
        t = p.di[d]
        print(f"PLACEHOLDER1229 date={d} nDN_placeholder_isST={int(p.nDN[t])} "
              f"trigger_ge50={int(p.nDN[t]>=50)} isST_unverified=1")

    # ---- 2026 entered trades: closed + open ----
    rows = []
    for (ent, x, i, r, cap) in trades:
        if not p.days[ent].startswith("2026-"):
            continue
        rows.append(dict(trig=p.days[ent - 1], nDN=int(p.nDN[ent - 1]),
                         entry=p.days[ent], exit=p.days[x], code=p.syms[i],
                         hold_td=x - ent, gross=float(r), net=float(r - 0.005),
                         entcap=float(cap), contrib=float(cap * (r - 0.005) / eq0),
                         entry_month=p.days[ent][:7], trig_month=p.days[ent - 1][:7],
                         status="closed"))
    for op in open_pos:
        ent, i, cap = op['ent'], op['i'], op['entcap']
        assert p.days[ent].startswith("2026-")
        r = float(p.Cf[b, i] / p.Cf[ent, i] - 1)
        rows.append(dict(trig=p.days[ent - 1], nDN=int(p.nDN[ent - 1]),
                         entry=p.days[ent], exit="open@2026-12-11", code=p.syms[i],
                         hold_td=b - ent, gross=r, net=float(r - 0.005),
                         entcap=float(cap), contrib=float(cap * r / eq0),
                         entry_month=p.days[ent][:7], trig_month=p.days[ent - 1][:7],
                         status="open_mtm_cost_not_deducted"))
    rows.sort(key=lambda r: (r['entry'], -r['entcap']))
    for k, r in enumerate(rows, 1):
        r['seq'] = k
        print(f"TRADE1229 seq={k} trig={r['trig']} nDN={r['nDN']} entry={r['entry']} "
              f"exit={r['exit']} code={r['code']} hold_td={r['hold_td']} "
              f"gross={r['gross']:.4f} net05={r['net']:.4f} entcap={r['entcap']:.4f} "
              f"contrib_rel2026start={r['contrib']:.4f} entry_month={r['entry_month']} "
              f"trig_month={r['trig_month']} status={r['status']}")
    closed = [r for r in rows if r['status'] == 'closed']
    openr = [r for r in rows if r['status'] != 'closed']
    sum_closed_contrib = sum(r['contrib'] for r in closed)
    sum_open_contrib = sum(r['contrib'] for r in openr)
    assert abs(sum_closed_contrib + sum_open_contrib - (f26 - 1)) < 1e-12
    assert len(carry) == 0
    hypo_cost = sum(r['entcap'] for r in openr) * 0.005 / eq0
    print(f"RECONCILE1229 eq_2025-12-31={eq0:.4f} eq_2026-12-11={eq[-1]:.4f} factor2026={f26:.4f} "
          f"factor_minus1={f26-1:.4f} closed_contrib_sum={sum_closed_contrib:.4f} "
          f"open_mtm_contrib_sum={sum_open_contrib:.4f} sum={sum_closed_contrib+sum_open_contrib:.4f} "
          f"diff={sum_closed_contrib+sum_open_contrib-(f26-1):.2e} carryin=0 "
          f"hypo_factor_if_open_cost_deducted={f26-hypo_cost:.4f} hypo_open_cost_rel={hypo_cost:.4f}")
    nets = np.array([r['net'] for r in closed]); grosses = np.array([r['gross'] for r in closed])
    print(f"STATS1229 entered2026={len(rows)} closed={len(closed)} open={len(openr)} "
          f"entry_cohorts={len(set(r['entry'] for r in rows))} "
          f"closed_wins_net={int((nets>0).sum())}/{len(closed)} winrate={float((nets>0).mean()):.4f} "
          f"closed_net_sum={nets.sum():.4f} closed_net_mean={nets.mean():.4f} closed_net_med={med(nets):.4f} "
          f"closed_gross_sum={grosses.sum():.4f} cost_sum_in_net={len(closed)*0.005:.4f} "
          f"closed_prod_1pnet={float(np.prod(1+nets)):.4f} closed_log_sum={float(np.log1p(nets).sum()):.4f} "
          f"open_mtm_gross_sum={sum(r['gross'] for r in openr):.4f} "
          f"open_hypo_net_sum={sum(r['net'] for r in openr):.4f} "
          f"all39_hypo_net_sum={nets.sum()+sum(r['net'] for r in openr):.4f} "
          f"neg_contrib_closed_sum={sum(r['contrib'] for r in closed if r['contrib']<0):.4f} "
          f"pos_contrib_closed_sum={sum(r['contrib'] for r in closed if r['contrib']>0):.4f} "
          f"hold_td_closed_min={min(r['hold_td'] for r in closed)} hold_td_closed_max={max(r['hold_td'] for r in closed)}")

    # trigger-day clustering 2026: entered vs slots-full
    trig26 = [t for t in trig_log if p.days[t['trig']].startswith("2026-")]
    for t in trig26:
        print(f"TRIG1229 trig={p.days[t['trig']]} nDN={t['nDN']} entry_day={p.days[t['entry']]} "
              f"free_slots={t['free']} entered={t['entered']}")
    print(f"TRIGSUM1229 trigger_days2026={len(trig26)} with_entry={sum(t['entered']>0 for t in trig26)} "
          f"no_entry_slots_full={sum(t['entered']==0 for t in trig26)} "
          f"entered_trades={sum(t['entered'] for t in trig26)} "
          f"nDN2026_min={min(t['nDN'] for t in trig26)} nDN2026_max={max(t['nDN'] for t in trig26)} "
          f"nDN2026_med={med([t['nDN'] for t in trig26]):.1f}")

    # ---- monthly clustering: entry month primary, trigger month attached ----
    def cluster(key, label):
        bym = defaultdict(list)
        for r in rows:
            bym[r[key]].append(r)
        out = {}
        for mo in [f"2026-{m:02d}" for m in range(1, 13)]:
            rs = bym.get(mo, [])
            cl = [r for r in rs if r['status'] == 'closed']
            op = [r for r in rs if r['status'] != 'closed']
            cn = np.array([r['net'] for r in cl]) if cl else np.array([])
            d = dict(month=mo, n=len(rs), n_closed=len(cl), n_open=len(op),
                     wins=int((cn > 0).sum()) if len(cl) else 0,
                     winrate=float((cn > 0).mean()) if len(cl) else float('nan'),
                     net_sum=float(cn.sum()) if len(cl) else 0.0,
                     net_mean=float(cn.mean()) if len(cl) else float('nan'),
                     net_med=float(np.median(cn)) if len(cl) else float('nan'),
                     prod_1pnet=float(np.prod(1 + cn)) if len(cl) else 1.0,
                     log_sum=float(np.log1p(cn).sum()) if len(cl) else 0.0,
                     contrib_closed=sum(r['contrib'] for r in cl),
                     contrib_open=sum(r['contrib'] for r in op),
                     contrib_total=sum(r['contrib'] for r in rs),
                     trig_days=sum(1 for t in trig26 if p.days[t['trig']][:7] == mo))
            out[mo] = d
            print(f"{label} month={mo} n={d['n']} closed={d['n_closed']} open={d['n_open']} "
                  f"wins={d['wins']}/{d['n_closed']} winrate={d['winrate']:.4f} "
                  f"net_sum={d['net_sum']:.4f} net_mean={d['net_mean']:.4f} net_med={d['net_med']:.4f} "
                  f"prod_1pnet_closed={d['prod_1pnet']:.4f} log_sum_closed={d['log_sum']:.4f} "
                  f"contrib_closed={d['contrib_closed']:.4f} contrib_open_mtm={d['contrib_open']:.4f} "
                  f"contrib_total={d['contrib_total']:.4f} trigger_days_in_month={d['trig_days']}")
        return out
    by_entry = cluster('entry_month', 'ENTRYMONTH1229')
    by_trig = cluster('trig_month', 'TRIGMONTH1229')
    assert abs(sum(d['contrib_total'] for d in by_entry.values()) - (f26 - 1)) < 1e-12
    assert abs(sum(d['contrib_total'] for d in by_trig.values()) - (f26 - 1)) < 1e-12

    # entry cohorts (each trigger that filled slots), ranked by contribution
    byc = defaultdict(list)
    for r in rows:
        byc[(r['trig'], r['entry'])].append(r)
    cohorts = []
    for (tg, en), rs in sorted(byc.items()):
        cl = [r for r in rs if r['status'] == 'closed']
        cohorts.append(dict(trig=tg, entry=en, n=len(rs), n_closed=len(cl),
                            wins=sum(r['net'] > 0 for r in cl),
                            net_sum=sum(r['net'] for r in cl),
                            contrib=sum(r['contrib'] for r in rs),
                            codes=",".join(r['code'] for r in rs)))
    for c in cohorts:
        print(f"COHORT1229 trig={c['trig']} entry={c['entry']} n={c['n']} closed={c['n_closed']} "
              f"wins={c['wins']}/{c['n_closed']} net_sum_closed={c['net_sum']:.4f} "
              f"contrib_total={c['contrib']:.4f} codes={c['codes']}")
    worst_c = sorted(cohorts, key=lambda c: c['contrib'])
    neg_contrib_all = sum(c['contrib'] for c in cohorts if c['contrib'] < 0)
    print("WORSTCOHORT1229 " + " ".join(
        f"{c['entry']}:{c['contrib']:.4f}" for c in worst_c[:5]) +
        f" worst3_contrib_sum={sum(c['contrib'] for c in worst_c[:3]):.4f} "
        f"neg_cohort_contrib_sum={neg_contrib_all:.4f} "
        f"worst3_share_of_neg={sum(c['contrib'] for c in worst_c[:3])/neg_contrib_all:.4f} "
        f"best_cohort={worst_c[-1]['entry']}:{worst_c[-1]['contrib']:.4f} "
        f"neg_cohorts={sum(c['contrib']<0 for c in cohorts)}/{len(cohorts)}")
    worst_t = sorted(closed, key=lambda r: r['contrib'])
    print("WORSTTRADE1229 " + " ".join(
        f"{r['code']}@{r['entry']}:{r['contrib']:.4f}/net{r['net']:.4f}" for r in worst_t[:5]) +
        " best=" + " ".join(
            f"{r['code']}@{r['entry']}:{r['contrib']:.4f}/net{r['net']:.4f}" for r in worst_t[-3:][::-1]))

    # calendar monthly panic factors 2026 (MTM, vs 1224) + overlap counts
    exp_m = {"2026-01": 0.9696, "2026-02": 1.0247, "2026-03": 1.0366, "2026-04": 1.0366,
             "2026-05": 1.0000, "2026-06": 0.9009, "2026-07": 0.9170, "2026-08": 1.1612,
             "2026-09": 0.9830, "2026-10": 0.8229, "2026-11": 1.0374, "2026-12": 1.0803}
    ret_months = [x[:7] for x in ret_dates]
    cum = 1.0
    for mo in [f"2026-{m:02d}" for m in range(1, 13)]:
        idx = [t for t, x in enumerate(ret_months) if x == mo]
        fac = float(eq[idx[-1] + 1] / eq[idx[0]])
        assert abs(fac - exp_m[mo]) < 5e-5, (mo, fac)
        cum *= fac
        m_start = a + idx[0] + 1; m_end = a + idx[-1] + 1
        ov = sum(1 for (ent, x, i, r, cap) in trades if ent <= m_end and x >= m_start)
        ov_open = sum(1 for op in open_pos if op['ent'] <= m_end)
        ent_n = sum(1 for r in rows if r['entry_month'] == mo)
        exit_n = sum(1 for r in closed if r['exit'][:7] == mo)
        print(f"CALMONTH1229 month={mo} ndays={len(idx)} {p.days[m_start]}..{p.days[m_end]} "
              f"panic_factor={fac:.4f} expected1224={exp_m[mo]:.4f} log={np.log(fac):.4f} "
              f"cum2026={cum:.4f} trigger_days={by_entry[mo]['trig_days']} "
              f"entered={ent_n} exited_closed={exit_n} overlap_closed={ov} overlap_incl_open={ov+ov_open}")
    assert abs(cum - f26) < 1e-12
    print(f"ASSERT1229 calendar monthly panic factors match 1224 4dp; prod={cum:.4f} factor2026={f26:.4f}")

    csv_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trades2026.csv")
    pd.DataFrame(rows, columns=["seq", "trig", "nDN", "entry", "exit", "code", "hold_td",
                                "gross", "net", "entcap", "contrib", "entry_month",
                                "trig_month", "status"]).to_csv(
        csv_path, index=False, float_format="%.6f")
    print(f"CSV1229 wrote {csv_path} rows={len(rows)}")

    print("TRIALS1229 trials=1; descriptive 2026 panic trade decomposition only, 0 new parameters, "
          "0 search, no filter/rule/weight change proposed; panic rule frozen via 981 engine, panel 942 ext; "
          "2026 singled out ex post because 1224 panic 2026 factor 0.9284 dragged two-leg; "
          "hist ~15000 param sets selection bias not removed")
    print("NOTE1229 net=gross-0.005 (engine subtracts cost once from slot multiplier, not (1+gross)*(1-cost)); "
          "prod_1pnet/log_sum are per-trade descriptive compounding across parallel 3 slots, NOT portfolio factor; "
          "exact portfolio reconciliation uses entcap-weighted contrib rel to 2025-12-31 equity; "
          "entry-month cohort contrib assigns whole trade to entry month while calendar monthly factor is MTM by day, "
          "the two differ when holding crosses month-end (e.g. 2026-09-29 cohort exits 2026-10-20, drag lands in Oct calendar factor); "
          "open 3 trades entered 2026-12-07 planned exit beyond panel, MTM to 2026-12-11, cost not deducted, "
          "hypothetical cost-deducted factor printed; 2026-12-09..11 isST placeholder False/amount NaN unverified (942) "
          "affects nDN trigger check and open MTM eligibility unverified; delisted final-crash completeness, "
          "dividend adjustment, slippage beyond fixed cost unverified; deterministic single run, p10/p90 are point values; "
          "pseudo-OOS, true OOS unverified. Paper only, no orders.")
    print("DONE1229")

if __name__ == "__main__":
    main()
