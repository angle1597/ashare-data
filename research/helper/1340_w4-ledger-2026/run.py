#!/usr/bin/env python3
"""1340 W4 observation-line 2026 daily ledger (paper only, no orders).
W4 frozen, engine verbatim from helper981 w4_events/run_w4:
  signal day en-1: LU[en-1] & ~LU[en-2] (engine code; i.e. limit-up prior day,
  no limit-up the day before that), main board, valid, PIT non-ST, Cf>=3,
  rp60[en-1]<=0.5; entry en open with O[en]/Cf[en-1] in [0.96,0.97];
  exit en+1 close, deferred while close missing or R<=-0.095 (limit-down);
  single ticket, 10000 CNY lot fraction f=int(10000//(px*100))*100*px/10000,
  cap *= 1+f*(gross-cost) at exit.
2026 fresh-start ledger: a=first trading day >=2026-01-01, b=2026-12-11,
entry en in [a,b) (2026-12-11 entry has no exit day in panel: counted
separately, excluded). 30 seeds x costs 0.25%/0.5%/1%.
Event layer = every band event (not single-ticket constrained);
portfolio layer = run_w4 single-ticket seed picks. Layers never mixed.
92-item rule (retire if first 50 NEW signals from 2026-12-14 have net mean
<0.005) is NOT judged here: 2026 history is reference only, count resets.
Panel helper942 *_v3_ext.npz to 2026-12-11; 2026-12-09..11 isST placeholder
False / amount NaN = unverified. trials=1 descriptive, 0 new parameters."""
import os, sys, hashlib, importlib.util
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser("~/workspace/helper981/run.py"))
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
Panel, w4_events, run_w4, mdd, stats = mod.Panel, mod.w4_events, mod.run_w4, mod.mdd, mod.stats
CACHE = os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz")
BS = os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz")
COSTS = [0.0025, 0.005, 0.01]

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def dist(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) == 0: return "n=0"
    return (f"n={len(v)} mean={v.mean():.4f} med={np.median(v):.4f} "
            f"p10={np.percentile(v,10):.4f} p25={np.percentile(v,25):.4f} "
            f"p75={np.percentile(v,75):.4f} p90={np.percentile(v,90):.4f} "
            f"min={v.min():.4f} max={v.max():.4f} sd={v.std(ddof=1) if len(v)>1 else 0:.4f}")

def funnel(p, ens):
    """Candidate funnel for entry days ens (list of indices)."""
    st = dict(lu_main=0, plus_nolu2=0, plus_rp60=0, finite_open=0, in_band=0)
    bands = dict(lt096=0, band=0, gt097_le100=0, gt100=0, no_open=0)
    cand_days = 0
    for en in ens:
        base = p.LU[en-1] & p.main & p.valid[en-1] & ~p.ISST[en-1] & (p.Cf[en-1] >= 3)
        s2 = base & ~p.LU[en-2]
        s3 = s2 & np.isfinite(p.rp60[en-1]) & (p.rp60[en-1] <= 0.5)
        st['lu_main'] += int(base.sum()); st['plus_nolu2'] += int(s2.sum())
        st['plus_rp60'] += int(s3.sum())
        if s3.sum(): cand_days += 1
        for i in np.where(s3)[0]:
            if not np.isfinite(p.O[en, i]) or p.O[en, i] <= 0:
                bands['no_open'] += 1; continue
            st['finite_open'] += 1
            op = p.O[en, i] / p.Cf[en-1, i]
            if op < 0.96: bands['lt096'] += 1
            elif op <= 0.97: bands['band'] += 1; st['in_band'] += 1
            elif op <= 1.00: bands['gt097_le100'] += 1
            else: bands['gt100'] += 1
    return st, bands, cand_days

def events_list(p, by, b):
    evs = []
    for en in sorted(by):
        for (i, op, x) in by[en]:
            px = float(p.O[en, i]); sh = int(10000 // (px * 100)) * 100
            f = sh * px / 10000 if sh > 0 else 0.0
            xc = min(x, b)
            evs.append(dict(en=en, i=int(i), sym=p.syms[i], op=float(op), x=int(x), xc=int(xc),
                            px=px, f=float(f), gross=float(p.Cf[xc, i] / px - 1),
                            deferred=int(x - (en + 1)), truncated=int(x > b)))
    return evs

def main():
    p = Panel(CACHE, BS)
    for f in (CACHE, BS): print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = next(i for i, d in enumerate(p.days) if d >= "2026-01-01")
    b = p.di["2026-12-11"]; dates = p.days[a:b+1]
    print(f"WINDOW2026 {dates[0]}..{dates[-1]} ndays={b-a+1} entry_range={dates[0]}..{p.days[b-1]} "
          f"(entry on {dates[-1]} excluded: no exit day in panel)")
    print("NOTE paper only; historical replay, rule selected on full sample (pseudo-OOS); "
          "2026-12-09..11 isST placeholder False/amount NaN unverified; auction-band fill unverified; "
          "dividend adjustment unverified; slippage beyond fixed cost unverified")

    # ---------- funnel + event layer 2026 ----------
    by = w4_events(p, a, b)
    st, bands, cand_days = funnel(p, range(a, b))
    evs = events_list(p, by, b)
    print(f"FUNNEL2026 lu_main_nonst_pge3={st['lu_main']} plus_noLU_tminus2={st['plus_nolu2']} "
          f"plus_rp60le05_candidates={st['plus_rp60']} finite_open={st['finite_open']} in_band={st['in_band']} "
          f"events_exit_avail={len(evs)} candidate_days={cand_days} signal_days={len(by)}")
    print(f"BAND2026 lt096={bands['lt096']} band096_097={bands['band']} gt097_le100={bands['gt097_le100']} "
          f"gt100={bands['gt100']} no_open={bands['no_open']}")
    print(f"FILL2026 in_band/candidates={st['in_band']/st['plus_rp60']:.4f} "
          f"in_band/finite_open={st['in_band']/st['finite_open']:.4f} "
          f"in_band/lu_main={st['in_band']/st['lu_main']:.4f} "
          f"signal_days/entry_days={len(by)/(b-a):.4f} events_per_signal_day={len(evs)/len(by):.4f} "
          f"candidates_per_entry_day={st['plus_rp60']/(b-a):.4f}")
    per_day = [len(v) for v in by.values()]
    print(f"SIGNALDAY2026 days_with_1={sum(x==1 for x in per_day)} days_with_2={sum(x==2 for x in per_day)} "
          f"days_with_ge3={sum(x>=3 for x in per_day)} max_events_day={max(per_day)}")
    # 2026-12-11 entry (excluded) funnel
    st11, bands11, cd11 = funnel(p, [b])
    print(f"EXCLUDED_ENTRY_{dates[-1]} candidates={st11['plus_rp60']} in_band={st11['in_band']} "
          f"lu_main={st11['lu_main']} (no exit day in panel, excluded from ledger, outcome unverified)")
    g = np.array([e['gross'] for e in evs]); f = np.array([e['f'] for e in evs])
    print(f"EVENT2026 gross {dist(g)}")
    for c in COSTS:
        net = g - c; fnet = f * (g - c)
        print(f"EVENT2026 cost={c:.3%} net_unweighted_mean={net.mean():.4f} net_med={np.median(net):.4f} "
              f"win_net={np.mean(net>0):.4f} fweighted_contrib_mean={fnet.mean():.4f} "
              f"fweighted_excl_f0_mean={fnet[f>0].mean():.4f} logsum_fnet={np.sum(np.log1p(fnet)):.4f} "
              f"exp_logsum={np.exp(np.sum(np.log1p(fnet))):.4f}")
    print(f"EVENT2026 f0_n={int((f==0).sum())} f_med={np.median(f):.4f} f_mean={f.mean():.4f} "
          f"deferred_exit_n={sum(e['deferred']>0 for e in evs)} max_defer_days={max(e['deferred'] for e in evs)} "
          f"truncated_at_b_n={sum(e['truncated'] for e in evs)} "
          f"left_gross_le_m005={int((g<=-0.05).sum())} right_gross_ge_005={int((g>=0.05).sum())} "
          f"entry_ge_2026-12-09_n={sum(p.days[e['en']]>='2026-12-09' for e in evs)} "
          f"exit_ge_2026-12-09_n={sum(p.days[e['xc']]>='2026-12-09' for e in evs)}")

    # ---------- portfolio layer 2026 fresh-start, 30 seeds x 3 costs ----------
    port = {}
    for c in COSTS:
        eqs, trs = [], []
        for sd in range(30):
            eq, tr = run_w4(p, a, b, c, sd, by); eqs.append(eq); trs.append(tr)
        eqs = np.array(eqs); port[c] = (eqs, trs)
        tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
        ntr = np.array([len(t) for t in trs], float)
        # per-seed net means: unweighted (r-c) and f-weighted f*(r-c)
        nm_u = np.array([np.mean([t[3]-c for t in tr]) if tr else np.nan for tr in trs])
        nm_f = np.array([np.mean([t[5]*(t[3]-c) for t in tr]) if tr else np.nan for tr in trs])
        win = np.array([np.mean([t[3]-c > 0 for t in tr]) if tr else np.nan for tr in trs])
        print(f"PORT2026 cost={c:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
              f"trades_per_seed_med={np.median(ntr):.1f} mean={ntr.mean():.2f} min={ntr.min():.0f} max={ntr.max():.0f} "
              f"seed0_trades={len(trs[0])} seed0_term={eqs[0,-1]:.4f}")
        print(f"PORT2026NET cost={c:.3%} per_seed_netmean_unweighted med={np.median(nm_u):.4f} mean={np.nanmean(nm_u):.4f} "
              f"p10={np.percentile(nm_u,10):.4f} p90={np.percentile(nm_u,90):.4f} | "
              f"per_seed_netmean_fweighted med={np.median(nm_f):.4f} mean={np.nanmean(nm_f):.4f} | "
              f"per_seed_win med={np.median(win):.4f} mean={np.nanmean(win):.4f}")
    eqs05, trs05 = port[0.005]
    med_eq = np.median(eqs05, axis=0)
    # EW benchmark + weekly t (fresh median curve)
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a:b+1])])  # eq[0]=1 before a, then dated a..b
    ew_dated = float(np.prod(1 + p.mret[a:b+1]))
    def weekly(eq, dts):
        s = pd.Series(eq, index=pd.to_datetime(dts)); w = s.resample('W-FRI').last()
        return w.pct_change(fill_method=None).dropna()
    # median eq dated a..b; prepend 1.0 at prior trading day for weekly alignment
    med_ext = np.concatenate([[1.0], med_eq]); ew_ext = ew
    dts_ext = [p.days[a-1]] + dates
    wr, we = weekly(med_ext, dts_ext), weekly(ew_ext, dts_ext)
    df = pd.concat([wr, we], axis=1, join='inner').dropna(); diff = (df.iloc[:,0]-df.iloc[:,1]).values
    print(f"EW2026 factor_prod_mret_dated2026={ew_dated:.4f} mdd={mdd(ew_ext):.4f} "
          f"median_curve_term={med_eq[-1]:.4f} median_curve_mdd={mdd(med_ext):.4f} "
          f"weekly_n={len(wr)} weekly_mean={wr.mean():.4f} weekly_t={wr.mean()/(wr.std(ddof=1)/np.sqrt(len(wr))):.2f} "
          f"vsEW_weekly_diff_mean={diff.mean():.4f} vsEW_t={diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))):.2f}")

    # ---------- monthly 2026 ----------
    print("MONTH2026 cols: month entry_days candidates events signal_days fill gross_mean gross_med net05_mean win05 "
          "port_month_factor_med port_cum_med_eq trades_entered_per_seed_med")
    for m in range(1, 13):
        mo = f"2026-{m:02d}"
        ens = [t for t in range(a, b) if p.days[t][:7] == mo]
        stm, _, _ = funnel(p, ens)
        evm = [e for e in evs if p.days[e['en']][:7] == mo]
        gm = np.array([e['gross'] for e in evm])
        idx = [t-a for t in range(a, b+1) if p.days[t][:7] == mo]
        prev_eq = eqs05[:, idx[0]-1] if idx[0] > 0 else np.ones(30)
        mf = eqs05[:, idx[-1]] / prev_eq
        nent = np.median([sum(1 for t in tr if p.days[t[0]][:7] == mo) for tr in trs05])
        print(f"MONTH2026 {mo} entry_days={len(ens)} candidates={stm['plus_rp60']} events={len(evm)} "
              f"signal_days={sum(1 for en in by if p.days[en][:7]==mo)} "
              f"fill={len(evm)/stm['plus_rp60'] if stm['plus_rp60'] else float('nan'):.4f} "
              f"gross_mean={gm.mean() if len(gm) else float('nan'):.4f} gross_med={np.median(gm) if len(gm) else float('nan'):.4f} "
              f"net05_mean={gm.mean()-0.005 if len(gm) else float('nan'):.4f} "
              f"win05={np.mean(gm-0.005>0) if len(gm) else float('nan'):.4f} "
              f"port_month_factor_med={np.median(mf):.4f} port_cum_med_eq={med_eq[idx[-1]]:.4f} "
              f"trades_entered_per_seed_med={nent:.1f}")

    # ---------- 92-item reference progress (NOT a retirement judgement) ----------
    n_ev = len(evs); ntr_med = float(np.median([len(t) for t in trs05]))
    print(f"REF92 rule=new signals from 2026-12-14 only, first50 net_mean<0.005 retire, >=0.01 and weekly_t>2 keep; "
          f"official_count_asof_2026-12-11=0/50 (not started) progress=0.0000 remaining=50")
    print(f"REF92_2026_REFERENCE_ONLY event_n={n_ev} event_n_over_50={n_ev/50:.4f} remaining_if_counted={max(0,50-n_ev)} "
          f"event_net05_unweighted_mean={g.mean()-0.005:.4f} event_net05_fweighted_mean={np.mean(f*(g-0.005)):.4f} "
          f"port_trades_per_seed_med={ntr_med:.1f} port_over_50={ntr_med/50:.4f} "
          f"remaining_port_if_counted={max(0,50-ntr_med):.1f} "
          f"note=2026 history does NOT count toward 92, no retire/keep judgement; which layer 92 counts (event vs single-ticket) unverified")

    # ---------- full-period validation ----------
    a21 = p.di["2021-01-04"]; by_full = w4_events(p, a21, b)
    print(f"FULL signal_days={len(by_full)} signals={sum(len(v) for v in by_full.values())} window={p.days[a21]}..{p.days[b]}")
    for c in COSTS:
        eqs, trs = [], []
        for sd in range(30):
            eq, tr = run_w4(p, a21, b, c, sd, by_full); eqs.append(eq); trs.append(tr)
        eqs = np.array(eqs); tm, t10, t90 = stats(eqs[:, -1])
        print(f"FULLW4 cost={c:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
              f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} seed0_trades={len(trs[0])}")
        if c == 0.005:
            rets = eqs[:, 1:] / eqs[:, :-1] - 1; rd = p.days[a21+1:b+1]
            yrs = {y: float(np.median([np.prod(1+rets[k, [i for i,d in enumerate(rd) if int(d[:4])==y]])
                                        for k in range(30)])) for y in range(2021, 2027)}
            seg1 = float(np.median([np.prod(1+rets[k, [i for i,d in enumerate(rd) if int(d[:4])<=2023]]) for k in range(30)]))
            seg2 = float(np.median([np.prod(1+rets[k, [i for i,d in enumerate(rd) if int(d[:4])>=2024]]) for k in range(30)]))
            print(f"FULLW4SEG cost=0.500% seg21-23={seg1:.4f} seg24-26={seg2:.4f} " +
                  " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027)) +
                  " (2026 factor inside full run; differs from fresh-start: carried occupancy + RNG sequence)")
    b30 = p.di["2026-11-30"]; by30 = w4_events(p, a21, b30)
    eqs30 = np.array([run_w4(p, a21, b30, 0.005, sd, by30)[0] for sd in range(30)])
    print(f"ANCHOR trunc2026-11-30 cost=0.500% w4_term_med={np.median(eqs30[:,-1]):.4f} expected_center=3.7996 "
          f"diff={np.median(eqs30[:,-1])-3.7996:.4f}")

    # ---------- ledger.csv (daily) ----------
    seed0_in = {t[0]: t for t in trs05[0]}; seed0_out = {t[1]: t for t in trs05[0]}
    rows = []; cum_ev = 0; cum_cand = 0
    for t in range(a, b+1):
        if t < b:
            stt, _, _ = funnel(p, [t]); cand = stt['plus_rp60']; inband = stt['in_band']
        else:
            cand = st11['plus_rp60']; inband = st11['in_band']  # excluded entry, flagged below
        ev_t = by.get(t, []) if t < b else []
        if t < b: cum_ev += len(ev_t); cum_cand += cand
        tin = seed0_in.get(t); tout = seed0_out.get(t)
        rows.append(dict(
            date=p.days[t], candidates=cand, in_band_events=len(ev_t) if t < b else inband,
            entry_excluded=int(t == b),
            event_syms=";".join(p.syms[i] for i, op, x in ev_t),
            cum_candidates=cum_cand, cum_events=cum_ev,
            cum_fill=round(cum_ev/cum_cand, 4) if cum_cand else "",
            seed0_entry_sym=p.syms[tin[2]] if tin else "",
            seed0_exit_sym=p.syms[tout[2]] if tout else "",
            seed0_exit_gross=round(tout[3], 4) if tout else "",
            seed0_eq_05=round(float(eqs05[0, t-a]), 4),
            median_eq_05=round(float(med_eq[t-a]), 4),
            p10_eq_05=round(float(np.percentile(eqs05[:, t-a], 10)), 4),
            p90_eq_05=round(float(np.percentile(eqs05[:, t-a], 90)), 4)))
    pd.DataFrame(rows).to_csv(os.path.join(HERE, "ledger.csv"), index=False)
    print(f"LEDGER rows={len(rows)} file=ledger.csv cols={list(rows[0].keys())}")
    # seed0 trades detail printed for audit (also in ledger entry/exit cols)
    for t in trs05[0]:
        print(f"SEED0TRADE entry={p.days[t[0]]} exit={p.days[t[1]]} sym={p.syms[t[2]]} gross={t[3]:.4f} "
              f"net05_unweighted={t[3]-0.005:.4f} f={t[5]:.4f} px={t[6]:.4f}")
    print("TRIALS trials=1 descriptive ledger only, 0 new parameters, 0 search; W4 frozen helper981, panel helper942 ext; "
          "history ~15000 param sets background, 2026 replay is pseudo-OOS not true OOS")
    print("DONE1340")

if __name__ == "__main__":
    main()
