#!/usr/bin/env python3
"""2671 主面板增量衔接验证 (local only, no crawling, no panel modification).
Splice candidate: data-3y (to 2026-12-11) + gap_20261214 (2026-12-14)
vs main panel cache_full5_v2 (to 2026-12-08).
1) Overlap OHLCV逐值核对: every data-3y row with date<=2026-12-08 vs panel
   (full overlap 2023-12-12..2026-12-08), plus last-5-trading-day detail.
2) Splice segment 2026-12-09/10/11/14: row counts, field blanks
   (amount/isST/turnover), OHLC sanity, prev_close chain, coverage vs prior day.
3) gap_20261214 done/failures accounting.
Note 2026-12-12/13 are Sat/Sun (verified via date), so splice trading days
are 09,10,11,14 only. Diagnostic only, formal_pass=0.
"""
import os, json, gzip, csv, math
from collections import Counter, defaultdict
import numpy as np

OUT = os.path.dirname(os.path.abspath(__file__))
WS = '/home/hatch/workspace'
PANEL = f'{WS}/18w-work/data/cache_full5_v2.npz'
BS = f'{WS}/18w-work/bs_aligned_v2.npz'
TURN = f'{WS}/18w-work/turn_aligned_v2.npz'
D3Y = f'{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
GAP14 = f'{WS}/data-3y/gap_20261214.csv'
GAPSINA = f'{WS}/data-3y/gap_sina.csv'

d = np.load(PANEL); days = [str(x)[:10] for x in d['days']]
syms = [str(x) for x in d['syms']]
didx = {x: i for i, x in enumerate(days)}; sidx = {x: i for i, x in enumerate(syms)}
O, H, L, C, V = d['O'], d['H'], d['L'], d['C'], d['V']
bs = np.load(BS); turn = np.load(TURN)
assert [str(x)[:10] for x in bs['days']] == days and [str(x) for x in bs['syms']] == syms
assert [str(x)[:10] for x in turn['days']] == days and [str(x) for x in turn['syms']] == syms

lines = []
def emit(s=''):
    lines.append(s); print(s)

emit(f"panel cache_full5_v2 shape={O.shape} days {days[0]}..{days[-1]} syms={len(syms)}")
emit(f"bs_aligned_v2 keys={list(bs.files)} isST{bs['isST'].shape} amt{bs['amt'].shape} days {str(bs['days'][0])[:10]}..{str(bs['days'][-1])[:10]}")
emit(f"turn_aligned_v2 keys={list(turn.files)} turn{turn['turn'].shape} days {str(turn['days'][0])[:10]}..{str(turn['days'][-1])[:10]}")
last5 = days[-5:]
emit(f"panel last5 trading days={last5}")
for dt in last5:
    i = didx[dt]
    emit(f"panel {dt}: finite C={int(np.isfinite(C[i]).sum())} finite V={int(np.isfinite(V[i]).sum())} "
         f"bs amt finite={int(np.isfinite(bs['amt'][i]).sum())} isST True={int(bs['isST'][i].sum())} "
         f"turn finite={int(np.isfinite(turn['turn'][i]).sum())}")

# ---- scan data-3y once ----
FIELDS = ['open', 'high', 'low', 'close']
ov = dict(rows=0, compared=0, exact=Counter(), diff_gt_0005=Counter(), maxdiff={f: 0.0 for f in FIELDS},
          panel_nan=0, sym_not_in_panel=0, date_not_in_panel=0,
          vol_compared=0, vol_exact100=0, vol_maxreldiff=0.0, vol_panel_nan=0, vol_blank=0)
per_day = {}          # date -> dict for Dec days
seg = {}              # (date,symbol) -> row for 2026-12-08..11
d3y_dates = Counter(); d3y_total = 0
src_counter = Counter()
with gzip.open(D3Y, 'rt') as f:
    rd = csv.DictReader(f); hdr = rd.fieldnames
    for r in rd:
        d3y_total += 1; dt = r['date'][:10]; sym = r['symbol']
        d3y_dates[dt] += 1; src_counter[r['source']] += 1
        if dt >= '2026-12-01':
            pd_ = per_day.setdefault(dt, dict(rows=0, blank=Counter(), src=Counter()))
            pd_['rows'] += 1; pd_['src'][r['source']] += 1
            for k in ['open','high','low','close','volume','amount','prev_close','isST','turnover']:
                if r[k] == '' or r[k] is None: pd_['blank'][k] += 1
        if dt >= '2026-12-08':
            seg[(dt, sym)] = r
        if dt <= '2026-12-08':
            ov['rows'] += 1
            if dt not in didx: ov['date_not_in_panel'] += 1; continue
            if sym not in sidx: ov['sym_not_in_panel'] += 1; continue
            i, j = didx[dt], sidx[sym]
            panel_vals = dict(open=O[i, j], high=H[i, j], low=L[i, j], close=C[i, j])
            if not all(math.isfinite(panel_vals[k]) for k in FIELDS):
                ov['panel_nan'] += 1; continue
            ov['compared'] += 1
            for k in FIELDS:
                diff = abs(float(r[k]) - panel_vals[k])
                if diff == 0: ov['exact'][k] += 1
                if diff > 0.005: ov['diff_gt_0005'][k] += 1
                if diff > ov['maxdiff'][k]: ov['maxdiff'][k] = diff
            if r['volume'] == '': ov['vol_blank'] += 1
            elif not math.isfinite(V[i, j]): ov['vol_panel_nan'] += 1
            else:
                ov['vol_compared'] += 1
                if abs(float(r['volume']) - V[i, j] * 100) < 0.5: ov['vol_exact100'] += 1
                if V[i, j] > 0:
                    rd_ = abs(float(r['volume']) / 100 - V[i, j]) / V[i, j]
                    if rd_ > ov['vol_maxreldiff']: ov['vol_maxreldiff'] = rd_

emit(f"data-3y header={hdr}")
emit(f"data-3y total_rows={d3y_total} dates {min(d3y_dates)}..{max(d3y_dates)} n_dates={len(d3y_dates)} source={dict(src_counter)}")
emit(f"OVERLAP <=2026-12-08: data3y_rows={ov['rows']} compared={ov['compared']} panel_nan_skipped={ov['panel_nan']} "
     f"sym_not_in_panel={ov['sym_not_in_panel']} date_not_in_panel={ov['date_not_in_panel']}")
for k in FIELDS:
    emit(f" overlap {k}: exact={ov['exact'][k]}/{ov['compared']} diff>0.005={ov['diff_gt_0005'][k]} maxdiff={ov['maxdiff'][k]:.6g}")
emit(f" overlap volume: compared={ov['vol_compared']} exact_x100={ov['vol_exact100']} blank={ov['vol_blank']} "
     f"panel_nan={ov['vol_panel_nan']} max_reldiff_vs_V100={ov['vol_maxreldiff']:.6g}")

# panel finite cells in overlap window not present as data-3y rows (last5 detail + total)
ov_days = [x for x in days if '2023-12-12' <= x <= '2026-12-08']
panel_finite_ov = int(sum(np.isfinite(C[didx[x]]).sum() for x in ov_days))
emit(f"panel finite-C cells in overlap window {ov_days[0]}..{ov_days[-1]} ({len(ov_days)} days)={panel_finite_ov} "
     f"vs data3y overlap rows={ov['rows']} diff={panel_finite_ov - ov['rows']}")
for dt in last5:
    i = didx[dt]
    emit(f" {dt}: panel finiteC={int(np.isfinite(C[i]).sum())} data3y_rows={d3y_dates.get(dt,0)}")

emit("data-3y Dec per-day (rows / blanks amount,isST,turnover,volume,prev_close / source):")
for dt in sorted(per_day):
    p = per_day[dt]
    emit(f" {dt}: rows={p['rows']} blank amount={p['blank']['amount']} isST={p['blank']['isST']} "
         f"turnover={p['blank']['turnover']} volume={p['blank']['volume']} prev_close={p['blank']['prev_close']} "
         f"OHLCblank={p['blank']['open']+p['blank']['high']+p['blank']['low']+p['blank']['close']} src={dict(p['src'])}")

# ---- splice segment checks 09/10/11 from data-3y + gap_sina equality ----
def sanity(rows):
    bad_hl = bad_oc = nonpos = vol_nonpos = 0
    for r in rows:
        o, h, l, c = (float(r[k]) for k in FIELDS)
        if h < l: bad_hl += 1
        if h < max(o, c) - 1e-9 or l > min(o, c) + 1e-9: bad_oc += 1
        if min(o, h, l, c) <= 0: nonpos += 1
        v = r.get('volume', r.get('volume_shares', ''))
        if v == '' or float(v) <= 0: vol_nonpos += 1
    return dict(n=len(rows), h_lt_l=bad_hl, h_l_not_bracket_oc=bad_oc, price_nonpos=nonpos, vol_blank_or_nonpos=vol_nonpos)

seg_by_day = defaultdict(dict)
for (dt, sym), r in seg.items(): seg_by_day[dt][sym] = r
for dt in ['2026-12-09', '2026-12-10', '2026-12-11']:
    emit(f"splice data-3y {dt}: sanity={sanity(list(seg_by_day[dt].values()))}")
# prev_close chain
for dt, prev_dt in [('2026-12-09', '2026-12-08'), ('2026-12-10', '2026-12-09'), ('2026-12-11', '2026-12-10')]:
    ok = bad = noprev = 0
    for sym, r in seg_by_day[dt].items():
        pr = seg_by_day.get(prev_dt, {}).get(sym)
        if pr is None: noprev += 1; continue
        if abs(float(r['prev_close']) - float(pr['close'])) < 0.005: ok += 1
        else: bad += 1
    emit(f"prev_close chain {dt} vs {prev_dt} close: match={ok} mismatch={bad} no_prev_row={noprev} of {len(seg_by_day[dt])}")
# coverage changes
for a, b in [('2026-12-08','2026-12-09'),('2026-12-09','2026-12-10'),('2026-12-10','2026-12-11')]:
    sa, sb = set(seg_by_day[a]), set(seg_by_day[b])
    emit(f"coverage {a}->{b}: {len(sa)}->{len(sb)} dropped={len(sa-sb)} added={len(sb-sa)}")

gs = list(csv.DictReader(open(GAPSINA)))
gs_map = {(r['date'][:10], r['symbol']): r for r in gs}
match = mismatch = missing = 0
for dt in ['2026-12-09', '2026-12-10', '2026-12-11']:
    for sym, r in seg_by_day[dt].items():
        g = gs_map.get((dt, sym))
        if g is None: missing += 1; continue
        if all(abs(float(r[k]) - float(g[k])) < 1e-9 for k in FIELDS) and abs(float(r['volume']) - float(g['volume_shares'])) < 0.5:
            match += 1
        else: mismatch += 1
emit(f"gap_sina rows={len(gs)} vs data-3y 09-11 segment: match={match} mismatch={mismatch} missing_in_gap_sina={missing}")

# ---- gap 2026-12-14 ----
g14 = list(csv.DictReader(open(GAP14)))
emit(f"gap_20261214 header={list(g14[0].keys()) if g14 else []} rows={len(g14)} dates={Counter(r['date'][:10] for r in g14)}")
g14_map = {r['symbol']: r for r in g14}
emit(f"gap14 unique_syms={len(g14_map)} dup_rows={len(g14)-len(g14_map)} sanity={sanity(g14)}")
s11 = set(seg_by_day['2026-12-11']); s14 = set(g14_map)
emit(f"coverage 2026-12-11(data-3y {len(s11)}) -> 2026-12-14(gap {len(s14)}): dropped={len(s11-s14)} added={len(s14-s11)}")
emit(f"gap14 syms not in panel universe={len([s for s in s14 if s not in sidx])} "
     f"panel universe not in gap14={len(syms)-len(s14 & set(syms))}")
ok = bad = noprev = 0; bad_ex = []
for sym, r in g14_map.items():
    pr = seg_by_day['2026-12-11'].get(sym)
    if pr is None: noprev += 1; continue
    if abs(float(r['prev_close']) - float(pr['close'])) < 0.005: ok += 1
    else:
        bad += 1
        if len(bad_ex) < 5: bad_ex.append((sym, r['prev_close'], pr['close']))
emit(f"prev_close chain 2026-12-14 vs 2026-12-11 close: match={ok} mismatch={bad} no_prev_row={noprev} of {len(g14_map)} bad_examples={bad_ex}")
for name, p in [('gap_20261214_done', f'{WS}/data-3y/gap_20261214_done.txt'),
                ('gap_20261214_failures', f'{WS}/data-3y/gap_20261214_failures.txt')]:
    ls = [x.strip() for x in open(p) if x.strip()] if os.path.exists(p) else []
    emit(f"{name}: lines={len(ls)} head={[x.split(chr(9))[0] for x in ls[:5]]}")
done = set(x.strip() for x in open(f'{WS}/data-3y/gap_20261214_done.txt') if x.strip())
emit(f"gap14 accounting: universe={len(syms)} done_list={len(done)} rows={len(g14_map)} "
     f"done_but_no_row={len(done - s14)} row_not_in_done={len(s14 - done)} neither_done_nor_row={len(set(syms) - done - s14)}")

# data-3y file may already include 2026-12-14 (appended by concurrent crawl 2026-12-14);
# if so verify it equals gap_20261214 row-for-row.
if '2026-12-14' in seg_by_day:
    m = mm = miss = 0
    for sym, r in seg_by_day['2026-12-14'].items():
        g = g14_map.get(sym)
        if g is None: miss += 1; continue
        if all(abs(float(r[k]) - float(g[k])) < 1e-9 for k in FIELDS) and abs(float(r['volume']) - float(g['volume_shares'])) < 0.5:
            m += 1
        else: mm += 1
    emit(f"data-3y already contains 2026-12-14 rows={len(seg_by_day['2026-12-14'])} vs gap_20261214: match={m} mismatch={mm} missing_in_gap={miss}")
else:
    emit("data-3y does not yet contain 2026-12-14 rows")
emit("FIELD GAPS for splice days 2026-12-09/10/11/14 vs panel trio:")
emit(" cache_full5_v2 needs O/H/L/C/V(手): splice has OHLC + volume_shares(/100=手) -> fillable")
emit(" bs_aligned_v2 needs isST(bool)+amt(元): splice amount/isST all blank/absent -> NOT fillable from splice")
emit(" turn_aligned_v2 needs turn: splice turnover all blank/absent -> NOT fillable from splice")
emit(" prev_close is prior close, not official preclose (manifest); ex-div days unverified")
emit("formal_pass=0")

res = dict(task='2671 panel splice verification', formal_pass=0,
           overlap=dict(rows=ov['rows'], compared=ov['compared'], panel_nan=ov['panel_nan'],
                        exact=dict(ov['exact']), diff_gt_0005=dict(ov['diff_gt_0005']),
                        maxdiff=ov['maxdiff'], vol_compared=ov['vol_compared'],
                        vol_exact100=ov['vol_exact100'], panel_finite_ov=panel_finite_ov),
           dec_per_day={k: dict(rows=v['rows'], blank=dict(v['blank']), src=dict(v['src'])) for k, v in sorted(per_day.items())},
           gap14_rows=len(g14), gap14_unique=len(g14_map))
with open(f'{OUT}/results.json', 'w') as f: json.dump(res, f, indent=2, ensure_ascii=False)
with open(f'{OUT}/output.txt', 'w') as f: f.write('\n'.join(lines) + '\n')
