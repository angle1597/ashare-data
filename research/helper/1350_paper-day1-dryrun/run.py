#!/usr/bin/env python3
"""1350 paper day-1 dry run: signal day 2026-12-11 (latest panel day),
planned entry day 2026-12-14 (Mon; trading calendar unverified).
Rehearses 1345 ledger spec: eps two legs (1339) + W4 (1340), engine
helper981 verbatim, panel helper942 ext, fin cache_fin_bs.parquet.
Prefills one template_daily row for 2026-12-14 + template_signals rows
for eps/W4 candidates; trades stays header-only (entry-day open/close
filters unknown pre-open). Paper only, no orders, 0 new params."""
import os, sys, csv, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, panic_picks = h.Panel, h.panic_picks
HERE = os.path.dirname(os.path.abspath(__file__))
SPEC_DIR = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-0557-1213/1345_paper-ledger-spec")
SIG, ENTRY = "2026-12-11", "2026-12-14"

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def template(name):
    with open(os.path.join(SPEC_DIR, name)) as f:
        return next(csv.reader(f))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser(
        '~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1350 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    s = p.di[SIG]
    assert p.days[-1] == SIG and s == p.T - 1, (p.days[-1], s, p.T)
    print(f"WINDOW1350 signal_day={SIG} idx={s} prev_day={p.days[s-1]} "
          f"planned_entry={ENTRY} panel={p.days[0]}..{p.days[-1]} T={p.T} "
          f"N={p.N} main={int(p.main.sum())} entry_calendar=unverified_Monday_assumed")
    print("CONV1350 eps=maskA&PIT_epsTTM>0(pubDate<=2026-12-11) gate_above[s] "
          "8slot hold10 entry_close; panic nDN[s]>=50 3slot hold10 entry_close; "
          "W4 LU[s]&~LU[s-1]&rp60[s]<=0.5 open_ratio[0.960,0.970] entry_open "
          "exit_next_close; isST 2026-12-09..11 placeholder False unverified; "
          "trials=0 new params; paper only")

    # ---- PIT epsTTM + pubDate as-of signal day (1339 lineage) ----
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    eps_s = np.full(p.N, np.nan); pub_s = np.array([''] * p.N, dtype=object)
    sym_idx = {x: i for i, x in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = int(np.searchsorted(g['pubDate'].values, SIG, side='right') - 1)
        if k >= 0:
            eps_s[sym_idx[sym]] = float(g['epsTTM'].values[k])
            pub_s[sym_idx[sym]] = str(g['pubDate'].values[k])
    gate = bool(p.above[s])
    mask_a = p.maskA[s]
    eps_cand = mask_a & np.isfinite(eps_s) & (eps_s > 0)
    eps_idx = [int(i) for i in np.where(eps_cand)[0]]
    print(f"EPS1350 fin_matched={matched}/{fin['code'].nunique()} "
          f"elig_s={int(p.elig[s].sum())} maskA_s={int(mask_a.sum())} "
          f"maskA_eps_pos_candidates={len(eps_idx)} gate_above_s={int(gate)} "
          f"entry_filter_pending=traded[entry]&~luS[entry]&not_held(empty_start) "
          f"free_slots=8")
    for i in eps_idx:
        print(f"EPSCAND1350 sym={p.syms[i]} price_s={p.Cf[s,i]:.4f} "
              f"epsTTM={eps_s[i]:.4f} pubDate={pub_s[i]} isST_s={int(p.ISST[s,i])} "
              f"traded_s={int(p.traded[s,i])}")

    # ---- panic leg ----
    ndn = int(p.nDN[s]); trig = ndn >= 50
    pool = panic_picks(p, s)
    print(f"PANIC1350 nDN_s={ndn} threshold=50 entry_signal_for_{ENTRY}={int(trig)} "
          f"panic_pool_ranked_s={len(pool)} top5={[p.syms[i] for i in pool[:5]]} "
          f"(pool ranked for field check only; no trigger => no entries, "
          f"entry-day filters C/R pending if triggered)")
    # cross-check 1339 ledger last row nDN_t
    led39 = pd.read_csv(os.path.expanduser(
        "~/workspace/goals/goal-4/hidden_files/helper-0507-1213/"
        "1339_eps-twoleg-ledger-2026/ledger.csv"))
    r39 = led39[led39.date == SIG].iloc[0]
    print(f"XCHECK1350 1339_ledger_{SIG} nDN_t={int(r39.nDN_t)} "
          f"gate_above_t_1={r39.gate_above_t_1} eps_candidates_t_1="
          f"{int(r39.eps_candidates_t_1)} (t_1=2026-12-10, differs from s by design)")
    assert int(r39.nDN_t) == ndn

    # ---- W4 candidates for entry day ----
    base = p.LU[s] & p.main & p.valid[s] & ~p.ISST[s] & (p.Cf[s] >= 3)
    s2 = base & ~p.LU[s-1]
    s3 = s2 & np.isfinite(p.rp60[s]) & (p.rp60[s] <= 0.5)
    w4_idx = [int(i) for i in np.where(s3)[0]]
    print(f"W4FUNNEL1350 lu_main_valid_nonst_pge3={int(base.sum())} "
          f"plus_noLU_sminus1={int(s2.sum())} plus_rp60le05_candidates={len(w4_idx)} "
          f"band_events=pending_open_{ENTRY}")
    for i in w4_idx:
        print(f"W4CAND1350 sym={p.syms[i]} prev_close_s={p.Cf[s,i]:.4f} "
              f"rp60={p.rp60[s,i]:.4f} lu_s={int(p.LU[s,i])} "
              f"lu_sminus1={int(p.LU[s-1,i])} isST_s={int(p.ISST[s,i])} "
              f"band_open_range=[{0.96*p.Cf[s,i]:.4f},{0.97*p.Cf[s,i]:.4f}]")
    led40 = pd.read_csv(os.path.expanduser(
        "~/workspace/goals/goal-4/hidden_files/helper-0507-1213/"
        "1340_w4-ledger-2026/ledger.csv"))
    r40 = led40[led40.date == SIG].iloc[0]
    print(f"XCHECK1350 1340_ledger_{SIG} candidates={int(r40.candidates)} "
          f"in_band={int(r40.in_band_events)} entry_excluded={int(r40.entry_excluded)} "
          f"(entry day {SIG}, signal 2026-12-10; not the {ENTRY} candidate set)")

    # ---- fill template_daily: one prefilled row for ENTRY ----
    cols_d = template('template_daily.csv')
    row = {c: '' for c in cols_d}
    row.update(
        date=ENTRY, is_trading_day=1, data_status='placeholder_st',
        data_source='helper942_panel_ext+cache_fin_bs_dryrun',
        data_asof=SIG, isst_pit_status='placeholder',
        eps_gate_above_tminus1=int(gate), eps_candidates_tminus1=len(eps_idx),
        eps_exits_today=0,
        eps_sleeve_weight_open=0.5,
        panic_ndn_tminus1=ndn, panic_entry_signal=int(trig),
        panic_slots_occupied_eod=0 if not trig else '',
        panic_entries_today=0 if not trig else '', panic_exits_today=0,
        panic_sleeve_weight_open=0.5,
        rebalance_flag=0, rebalance_tau=0, rebalance_cost_cost050=0,
        w4_candidates_today=len(w4_idx),
        w4_cum_events_since_20261214=0, w4_cum_combo_trades_since_20261214=0,
        notes=(f'DRYRUN prefill from signal {SIG}; entry-day open/close pending; '
               f'isST placeholder unverified; calendar/nav_base/rng_seed unconfirmed; '
               f'panic no trigger; exits 0 = empty start'))
    if not gate or not eps_idx:
        row['eps_entries_today'] = 0; row['eps_slots_occupied_eod'] = 0
    with open(os.path.join(HERE, 'ledger_daily_dryrun.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols_d); w.writeheader(); w.writerow(row)
    filled = [c for c in cols_d if str(row[c]) != '']
    blank = [c for c in cols_d if str(row[c]) == '']
    print(f"DAILY1350 fields={len(cols_d)} prefilled={len(filled)} blank_pending={len(blank)}")
    print(f"DAILY1350 filled={','.join(filled)}")
    print(f"DAILY1350 blank={','.join(blank)}")

    # ---- fill template_signals: eps + W4 candidate rows ----
    cols_s = template('template_signals.csv'); srows = []
    for n, i in enumerate(eps_idx, 1):
        r = {c: '' for c in cols_s}
        r.update(signal_id=f"{ENTRY}-eps_cold-{p.syms[i]}-{n}", date=SIG,
                 line='eps_cold', code=p.syms[i], stage_reached='eps_positive',
                 pass_universe=1, pass_pit_nonst=1,
                 price_signal_day=f"{p.Cf[s,i]:.4f}", pass_price_ge3=1,
                 mask_a=1, eps_ttm=f"{eps_s[i]:.4f}", eps_pub_date=pub_s[i],
                 pass_eps_positive=1, gate_above_tminus1=int(gate),
                 source_snapshot=f'panel_ext_asof_{SIG}',
                 notes=f'DRYRUN entry planned {ENTRY} close; selected pending '
                       f'entry-day traded/luS/selection; name missing source; '
                       f'isST placeholder unverified')
        srows.append(r)
    for n, i in enumerate(w4_idx, 1):
        r = {c: '' for c in cols_s}
        r.update(signal_id=f"{ENTRY}-w4-{p.syms[i]}-{n}", date=SIG, line='w4',
                 code=p.syms[i], stage_reached='rp60_le05',
                 pass_universe=1, pass_pit_nonst=1,
                 price_signal_day=f"{p.Cf[s,i]:.4f}", pass_price_ge3=1,
                 prev_limit_up=1, limit_up_two_days_ago=int(p.LU[s-1, i]),
                 pass_no_lu_before=1, rp60=f"{p.rp60[s,i]:.4f}",
                 pass_rp60_le05=1, prev_close=f"{p.Cf[s,i]:.4f}",
                 source_snapshot=f'panel_ext_asof_{SIG}',
                 notes=f'DRYRUN entry planned {ENTRY} open; open_ratio/band/'
                       f'selected pending auction; name missing source; '
                       f'isST placeholder unverified')
        srows.append(r)
    with open(os.path.join(HERE, 'ledger_signals_dryrun.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols_s); w.writeheader(); w.writerows(srows)
    print(f"SIGNALS1350 rows={len(srows)} eps={len(eps_idx)} w4={len(w4_idx)} "
          f"panic=0(no trigger; pool rows omitted per spec selected-only fallback) "
          f"fields={len(cols_s)} name_filled=0/{len(srows)}")

    # ---- trades: header only, justified ----
    cols_t = template('template_trades.csv')
    with open(os.path.join(HERE, 'ledger_trades_dryrun.csv'), 'w', newline='') as f:
        csv.writer(f).writerow(cols_t)
    print(f"TRADES1350 rows=0 fields={len(cols_t)} reason=entry prices/selection "
          f"unknown pre-open; eps entry close {ENTRY}, W4 band at auction, "
          f"panic no trigger")

    print(f"SUMMARY1350 eps_candidates={len(eps_idx)} gate={int(gate)} "
          f"panic_ndn={ndn} panic_trigger={int(trig)} w4_candidates={len(w4_idx)} "
          f"w4_band=pending daily_prefilled={len(filled)}/{len(cols_d)}")
    print("NOTE1350 gaps: name source absent in panel/data-3y; rng_seed, nav base "
          "2026-12-11=1.0, eps notional/lots, W4 count layer, eps retire line, "
          "trading calendar, exit due dates (+10 trading days) unconfirmed; "
          "signals.date=signal day vs entry day ambiguous in 1345; "
          "w4_position_code_eod blank ambiguous pending vs no-position; "
          "isST placeholder 2026-12-09..11 unverified; auction fill unverified. "
          "Paper only, no orders, no repo push, TODO untouched.")
    print("DONE1350")

if __name__ == "__main__":
    main()
