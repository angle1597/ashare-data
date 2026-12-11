#!/usr/bin/env python3
"""43b — depth for 43 pool split tradable (H standard a-g).
Imports the FROZEN 43 module (re-runs it deterministically; verifies JSON hash
unchanged afterwards). No threshold re-tuning of the main result; variants are
diagnostics only. Paper only, no network, read-only except writing depth outputs.
"""
import hashlib, importlib.util, json, sys
import numpy as np
from scipy import stats

WORK = '/home/hatch/workspace/18w-work'
import os
OUT = os.path.dirname(os.path.abspath(__file__))

def _sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

# NOTE: run.py (frozen 43) writes its JSON to WORK/18w-work by design; the hash
# check below verifies a re-run does not change the published result.
json_before = _sha(f'{WORK}/43_pool_split_tradable.json')
print(f'JSON-BEFORE {json_before}', flush=True)
spec = importlib.util.spec_from_file_location('m43', os.path.join(OUT, 'run.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
json_after = _sha(f'{WORK}/43_pool_split_tradable.json')
print(f'JSON-AFTER {json_after} identical={json_before == json_after}', flush=True)
assert json_before == json_after, '43 re-run changed JSON — STOP'

O, C, R, Cf = m.O, m.C, m.R, m.Cf
isST, days, syms, yrs = m.isST, m.days, m.syms, m.yrs
entries, ent, T, N, LAST, s = m.entries, m.ent, m.T, m.N, m.LAST, m.s
lu40, ret20, BASE, t1_lu, t1_finite = m.lu40, m.ret20, m.BASE, m.t1_lu, m.t1_finite
CAPITAL = m.CAPITAL
COST = 0.005

# ---------- parameterized grid builder (same rules as m.build_grid, generalized) ----------
def build_grid2(pool, entry='open', hold=5, include_limdown=False, non_lu=False):
    SIG = pool & t1_finite & (~t1_lu if non_lu else t1_lu)
    trades_by_day, funnel = {}, []
    n_sig = n_noopen = n_limdown = n_limup = n_lot0 = n_exitvoid = 0
    for w, t in enumerate(entries):
        sig = np.where(SIG[w])[0]
        n_sig += len(sig)
        en = t + 2
        if len(sig) == 0:
            trades_by_day[t] = []; funnel.append(dict(date=days[t], signals=0, buyable=0)); continue
        ep_arr = O[en] if entry == 'open' else C[en]
        rel = ep_arr / C[t + 1] - 1
        entry_ok = np.isfinite(ep_arr) & (rel < 0.095)
        if not include_limdown:
            entry_ok &= (rel > -0.095)
        n_noopen += int(np.sum(~np.isfinite(ep_arr[sig])))
        n_limdown += int(np.sum(np.isfinite(ep_arr[sig]) & (rel[sig] <= -0.095)))
        n_limup += int(np.sum(np.isfinite(ep_arr[sig]) & (rel[sig] >= 0.095)))
        ex, ok = m.defer_close(np.full(N, en + hold, dtype=np.int32))
        ok &= entry_ok
        n_exitvoid += int(np.sum(entry_ok[sig] & ~ok[sig]))
        day_trades = []
        for i in sig:
            if not ok[i]: continue
            ep = ep_arr[i]
            if not np.isfinite(ep) or ep <= 0: continue
            sh = int(CAPITAL // (ep * 100)) * 100
            if sh <= 0:
                n_lot0 += 1; continue
            f = sh * ep / CAPITAL
            xp = C[ex[i], i]
            day_trades.append(dict(en=int(en), ex=int(ex[i]), kind='close', i=int(i),
                                   sym=syms[i], f=float(f),
                                   r_entry=float(xp / ep - 1),
                                   r_anchor=float(xp / C[t + 1, i] - 1),
                                   ret10=float(m.ret10[w, i]),
                                   yr=int(yrs[t]), date=days[t], t1=int(t + 1)))
        trades_by_day[t] = day_trades
        funnel.append(dict(date=days[t], signals=int(len(sig)), buyable=len(day_trades)))
    n_ev = sum(len(v) for v in trades_by_day.values())
    print(f'GRID2 pool-entry={entry} hold={hold} limdown_in={include_limdown} non_lu={non_lu}: '
          f'signals={n_sig} buyable={n_ev} skip no-open={n_noopen} limdown={n_limdown} '
          f'limup={n_limup} lot0={n_lot0} exit-void={n_exitvoid}', flush=True)
    return trades_by_day

def basket_summary(trades_by_day, cost=COST, seeds=range(30)):
    runs = [m.run_basket(trades_by_day, sd, cost) for sd in seeds]
    terms = np.array([r['terminal'] for r in runs])
    ntr = [len(r['trades']) for r in runs]
    seg = {}
    for name, mm in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = []
        for r in runs:
            fac = [1 + t['f'] * (t['r_entry'] - cost) for t in r['trades'] if mm(t['yr'])]
            vals.append(float(np.prod(fac)) if fac else np.nan)
        seg[name] = round(float(np.nanmedian(vals)), 4)
    ev = [t for v in trades_by_day.values() for t in v]
    ra = np.array([t['r_anchor'] - cost for t in ev]) if ev else np.array([])
    re_ = np.array([t['r_entry'] - cost for t in ev]) if ev else np.array([])
    out = dict(n_trades=len(ev), n_basket_median=int(np.median(ntr)),
               terminal_median=round(float(np.median(terms)), 4),
               terminal_p10=round(float(np.percentile(terms, 10)), 4),
               terminal_p90=round(float(np.percentile(terms, 90)), 4),
               max_dd_median=round(float(np.median([m.max_dd(r['eq']) for r in runs])), 4),
               seg_21_23=seg['21-23'], seg_24_26=seg['24-26'],
               event_anchor_mean=round(float(np.mean(ra)), 4) if len(ra) else None,
               event_anchor_med=round(float(np.median(ra)), 4) if len(ra) else None,
               event_entry_mean=round(float(np.mean(re_)), 4) if len(re_) else None,
               event_entry_med=round(float(np.median(re_)), 4) if len(re_) else None)
    print('BASKET-SUMMARY', json.dumps(out, ensure_ascii=False), flush=True)
    return out, runs

def year_slice(eq, y0, y1):
    """terminal factor of equity curve eq over calendar years y0..y1 (inclusive)."""
    idx_end = max(t for t in range(s, LAST + 1) if days[t].startswith(str(y1)))
    if y0 == 2021:
        base = 1.0
    else:
        idx_prev = max(t for t in range(s, LAST + 1) if days[t].startswith(str(y0 - 1)))
        base = eq[idx_prev - s]
    return float(eq[idx_end - s] / base)

# ---------- main grid A trades (rebuild, must match 43 exactly) ----------
S9 = m.S9; S2 = m.S2
gA = m.build_grid(S9, 'A')
trA = [t for v in gA['trades'].values() for t in v]
print(f'DEPTH main S9A trades={len(trA)} (43 JSON event n=647)', flush=True)
assert len(trA) == 647

# ---------- (b) yearly + rolling windows from equity curves ----------
smA, runsA = basket_summary(gA['trades'], COST)
print('YEARLY S9A 0.5% (median/p10/p90 across 30 seeds, equity-slice):', flush=True)
yearly = {}
for y in range(2021, 2027):
    vals = np.array([year_slice(r['eq'], y, y) for r in runsA])
    yearly[y] = dict(median=round(float(np.median(vals)), 4),
                     p10=round(float(np.percentile(vals, 10)), 4),
                     p90=round(float(np.percentile(vals, 90)), 4))
    print(f'  YEAR {y}: median={yearly[y]["median"]} p10={yearly[y]["p10"]} p90={yearly[y]["p90"]}', flush=True)
print('ROLLING-3Y S9A 0.5% (median across seeds):', flush=True)
roll3 = {}
for y0 in (2021, 2022, 2023, 2024):
    vals = np.array([year_slice(r['eq'], y0, y0 + 2) for r in runsA])
    roll3[f'{y0}-{y0+2}'] = round(float(np.median(vals)), 4)
    print(f'  ROLL3 {y0}-{y0+2}: median={roll3[f"{y0}-{y0+2}"]}', flush=True)
print('YEARLY-EVENT S9A (r_anchor net 0.5%, per calendar year of Friday):', flush=True)
for y in range(2021, 2027):
    a = np.array([t['r_anchor'] - COST for t in trA if t['yr'] == y])
    e_ = np.array([t['r_entry'] - COST for t in trA if t['yr'] == y])
    print(f'  EV-YEAR {y}: n={len(a)} anchor_mean={round(float(np.mean(a)),4) if len(a) else None} '
          f'anchor_med={round(float(np.median(a)),4) if len(a) else None} '
          f'entry_mean={round(float(np.mean(e_)),4) if len(e_) else None}', flush=True)

# ---------- (c) variants (diagnostics only) ----------
variants = {}
pool5 = BASE & (lu40 >= 5) & np.isfinite(ret20) & (ret20 >= 0)
pool7 = BASE & (lu40 >= 7) & np.isfinite(ret20) & (ret20 >= 0)
print(f'VARIANT pool sizes: lu40>=5 n={int(pool5.sum())} lu40>=7 n={int(pool7.sum())} (S9 lu40>=6 n={int(S9.sum())})', flush=True)
for name, td in (
        ('V1_lu40ge5', build_grid2(pool5)),
        ('V2_lu40ge7', build_grid2(pool7)),
        ('V3_entry_t2close', build_grid2(S9, entry='close')),
        ('V4_hold3d', build_grid2(S9, hold=3)),
        ('V6_include_limdown_open', build_grid2(S9, include_limdown=True))):
    print(f'--- {name} ---', flush=True)
    variants[name], _ = basket_summary(td, COST)
# V5: drop best 5% trades by r_entry from S9A
srt = sorted(trA, key=lambda t: t['r_entry'], reverse=True)
kdrop = int(np.ceil(0.05 * len(trA)))
drop_ids = {(t['date'], t['sym']) for t in srt[:kdrop]}
print(f'V5 drop best 5%: n_drop={kdrop} cutoff r_entry={round(srt[kdrop-1]["r_entry"],4)}', flush=True)
td5 = {t: [tr for tr in v if (tr['date'], tr['sym']) not in drop_ids]
       for t, v in gA['trades'].items()}
print('--- V5_excl_best5pct ---', flush=True)
variants['V5_excl_best5pct'], _ = basket_summary(td5, COST)
# cost variants already in 43 JSON; re-print from JSON for the record
j43 = json.load(open(f'{WORK}/43_pool_split_tradable.json'))
for cst, key in ((0.0025, 'basket_cost_0.0025'), (0.01, 'basket_cost_0.01')):
    smc = j43['S9']['A'][key]
    print(f"COST-VARIANT S9A {cst:.2%}: median={smc['terminal_median']} p10={smc['terminal_p10']} "
          f"seg={smc['segments']['21-23']['median']}/{smc['segments']['24-26']['median']}", flush=True)

# ---------- (e) weekly t-tests vs controls ----------
def weekly_means(trades_by_day, key='r_anchor'):
    out = {}
    for t, v in trades_by_day.items():
        if v:
            out[t] = float(np.mean([tr[key] - COST for tr in v]))
    return out

wA = weekly_means(gA['trades'], 'r_anchor')
wA_e = weekly_means(gA['trades'], 'r_entry')
ctrl = m.build_control(S9)
wC = weekly_means(ctrl, 'r_anchor')
gNL = build_grid2(S9, non_lu=True)
wNL = weekly_means(gNL, 'r_anchor')
# main-board EW Friday->Friday+5 close return
mkt = {}
for t in entries:
    ok = (~isST[t]) & np.isfinite(C[t]) & np.isfinite(C[t + 5])
    mkt[t] = float(np.mean(C[t + 5, ok] / C[t, ok] - 1))
common_AC = sorted(set(wA) & set(wC))
common_ANL = sorted(set(wA) & set(wNL))
common_AM = sorted(set(wA) & set(mkt))
def _t1(x, lab):
    a = np.array(x)
    t, p = stats.ttest_1samp(a, 0.0)
    print(f'TTEST {lab}: n={len(a)} mean={round(float(np.mean(a)),4)} t={round(float(t),3)} p={round(float(p),4)}', flush=True)
    return dict(n=len(a), mean=round(float(np.mean(a)), 4), t=round(float(t), 3), p=round(float(p), 4))
def _tp(x, y, lab):
    a, b = np.array(x), np.array(y)
    t, p = stats.ttest_rel(a, b)
    print(f'TTEST-PAIRED {lab}: n={len(a)} mean_diff={round(float(np.mean(a-b)),4)} t={round(float(t),3)} p={round(float(p),4)}', flush=True)
    return dict(n=len(a), mean_diff=round(float(np.mean(a - b)), 4), t=round(float(t), 3), p=round(float(p), 4))
t_weekly_anchor = _t1([wA[t] for t in sorted(wA)], 'S9A weekly-mean r_anchor net vs 0')
t_weekly_entry = _t1([wA_e[t] for t in sorted(wA_e)], 'S9A weekly-mean r_entry net vs 0')
t_vs_random = _tp([wA[t] for t in common_AC], [wC[t] for t in common_AC], 'S9A minus random-control weekly mean')
t_vs_nonlu = _tp([wA[t] for t in common_ANL], [wNL[t] for t in common_ANL], 'S9A minus non-LU-group weekly mean')
t_vs_mkt = _tp([wA[t] for t in common_AM], [mkt[t] for t in common_AM], 'S9A weekly r_anchor net minus mkt EW Fri->Fri+5 (anchor differs, see report)')
# non-LU group event + basket (prereg §3 control, missing from main run)
print('--- NON-LU control group (S9 pool, no t+1 limit-up, same t+2-open/en+5-close) ---', flush=True)
smNL, _ = basket_summary(gNL, COST)
print(f'NONLU funnel: signals+buyable from GRID2 line above', flush=True)

# ---------- (f) failure market states ----------
print('REGIME S9A event r_anchor net by market week (mkt EW Fri->Fri+5):', flush=True)
reg = {}
for name, cond in (('mkt_up_gt1pct', lambda v: v > 0.01),
                   ('mkt_flat', lambda v: -0.01 <= v <= 0.01),
                   ('mkt_down_lt-1pct', lambda v: v < -0.01)):
    a = np.array([t['r_anchor'] - COST for t in trA if cond(mkt[t['en'] - 2])])
    reg[name] = dict(n=int(len(a)), mean=round(float(np.mean(a)), 4) if len(a) else None,
                     med=round(float(np.median(a)), 4) if len(a) else None)
    print(f"  REGIME {name}: n={reg[name]['n']} mean={reg[name]['mean']} med={reg[name]['med']}", flush=True)
# panic weeks: limit-down count on entry Friday >= 50
def ld_count(t):
    thr = np.where(isST[t], -0.048, -0.095)
    return int(np.sum(R[t] <= thr))
panic = {}
for name, cond in (('panic_fri_ld_ge50', lambda c: c >= 50), ('nonpanic_fri', lambda c: c < 50)):
    a = np.array([t['r_anchor'] - COST for t in trA if cond(ld_count(t['en'] - 2))])
    panic[name] = dict(n=int(len(a)), mean=round(float(np.mean(a)), 4) if len(a) else None,
                       med=round(float(np.median(a)), 4) if len(a) else None)
    print(f"  PANIC {name}: n={panic[name]['n']} mean={panic[name]['mean']} med={panic[name]['med']}", flush=True)
# turnover terciles (weekly amt sum)
wk_amt = {}
for t in entries:
    wk_amt[t] = float(np.nansum(m.b['amt'][t:t + 5, :]))
qs = np.percentile(list(wk_amt.values()), [33.33, 66.67])
print(f'TURNOVER tercile cutoffs weekly amt: {qs[0]:.3e} / {qs[1]:.3e}', flush=True)
for name, cond in (('turn_low', lambda v: v <= qs[0]),
                   ('turn_mid', lambda v: qs[0] < v <= qs[1]),
                   ('turn_high', lambda v: v > qs[1])):
    a = np.array([t['r_anchor'] - COST for t in trA if cond(wk_amt[t['en'] - 2])])
    print(f"  TURNOVER {name}: n={len(a)} mean={round(float(np.mean(a)),4) if len(a) else None} "
          f"med={round(float(np.median(a)),4) if len(a) else None}", flush=True)
# entry-gap buckets (mechanism)
print('GAP-BUCKET S9A r_entry net by t+2-open gap vs t+1 close:', flush=True)
for name, cond in (('gap_lt-3pct', lambda g: g < -0.03),
                   ('gap_-3_to_0', lambda g: -0.03 <= g < 0),
                   ('gap_0_to_3pct', lambda g: 0 <= g < 0.03),
                   ('gap_3_to_9.5pct', lambda g: 0.03 <= g < 0.095)):
    a = np.array([t['r_entry'] - COST for t in trA
                  if cond(O[t['en'], t['i']] / C[t['t1'], t['i']] - 1)])
    print(f'  GAP {name}: n={len(a)} entry_mean_net={round(float(np.mean(a)),4) if len(a) else None} '
          f'entry_med_net={round(float(np.median(a)),4) if len(a) else None}', flush=True)

# ---------- (d) trade detail CSV + best/worst 10 ----------
rows = []
for tr in trA:
    en, ex, i = tr['en'], tr['ex'], tr['i']
    ep = O[en, i]
    seg_close = C[en:ex + 1, i]
    min_close = float(np.nanmin(seg_close)) if np.isfinite(seg_close).any() else float('nan')
    thr_seg = np.where(isST[en:ex + 1, i], -0.048, -0.095)
    limdown = bool(np.any(R[en:ex + 1, i] <= thr_seg))
    rows.append(dict(friday=tr['date'], sym=tr['sym'], entry_date=days[en],
                     entry_open=round(float(ep), 4), t1_close=round(float(C[tr['t1'], i]), 4),
                     gap_pct=round(float(ep / C[tr['t1'], i] - 1), 4),
                     exit_date=days[ex], exit_price=round(float(C[ex, i]), 4),
                     exit_kind=tr['kind'], hold_days=int(ex - en),
                     deferred_days=int(ex - en - 5),
                     r_entry_net=round(float(tr['r_entry'] - COST), 4),
                     r_anchor_net=round(float(tr['r_anchor'] - COST), 4),
                     ret10_fri=round(float(tr['ret10']), 4),
                     min_close_vs_entry_pct=round(float(min_close / ep - 1), 4),
                     limdown_in_hold=limdown, exit_deferred=bool(ex - en > 5)))
import csv
with open(f'{OUT}/trades_s9a.csv', 'w', newline='') as f:
    wtr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    wtr.writeheader(); wtr.writerows(rows)
print(f'TRADES-CSV rows={len(rows)} -> trades_s9a.csv', flush=True)
srt_e = sorted(rows, key=lambda r: r['r_entry_net'])
print('WORST10 S9A by r_entry net:', flush=True)
for r in srt_e[:10]:
    print('  WORST', json.dumps(r, ensure_ascii=False), flush=True)
print('BEST10 S9A by r_entry net:', flush=True)
for r in srt_e[-10:][::-1]:
    print('  BEST', json.dumps(r, ensure_ascii=False), flush=True)
with open(f'{OUT}/best_worst10.csv', 'w', newline='') as f:
    wtr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    wtr.writeheader(); wtr.writerows(srt_e[:10] + srt_e[-10:][::-1])

depth = dict(yearly=yearly, rolling_3y=roll3, variants=variants,
             t_weekly_anchor=t_weekly_anchor, t_weekly_entry=t_weekly_entry,
             t_vs_random=t_vs_random, t_vs_nonlu=t_vs_nonlu, t_vs_mkt=t_vs_mkt,
             nonlu_basket=smNL, regimes=reg, panic=panic,
             n_weeks_with_trades=len(wA), n_weeks_control_common=len(common_AC),
             n_weeks_nonlu_common=len(common_ANL))
with open(f'{OUT}/depth_summary.json', 'w') as f:
    json.dump(depth, f, indent=2, ensure_ascii=False)
print('DONE 43b — depth_summary.json + trades_s9a.csv + best_worst10.csv written', flush=True)
