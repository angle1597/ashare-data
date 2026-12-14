#!/usr/bin/env python3
"""2679 主面板OHLCV追加试合并 (local trial only, original panel untouched).

Per 2671 conclusion: append 2026-12-09/10/11/14 OHLCV (V=volume_shares/100手)
from data-3y sina_kline segment to a LOCAL COPY of cache_full5_v2, generating
cache_full5_v2_plus_20261209_20261214.npz in this directory (NOT pushed).
amount/isST/turnover are all blank in the splice segment: bs_aligned_v2 /
turn_aligned_v2 are NOT extended; dependent rules stay locked to 2026-12-08.
Verifies: original trio SHA before==after, new shape/days/syms, prefix exact
equality, per-day finite/NaN counts, appended values exact vs source,
OHLC sanity, prev_close chain vs prior-day close in the new panel.
Deterministic npz (fixed zip timestamps) so file SHA is reproducible.
No crawling, no orders, formal_pass=0.
"""
import os, json, gzip, csv, hashlib, zipfile, io
from collections import Counter
import numpy as np

OUT = os.path.dirname(os.path.abspath(__file__))
WS = '/home/hatch/workspace'
PANEL = f'{WS}/18w-work/data/cache_full5_v2.npz'
BS = f'{WS}/18w-work/bs_aligned_v2.npz'
TURN = f'{WS}/18w-work/turn_aligned_v2.npz'
D3Y = f'{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
NEW_PANEL = f'{OUT}/cache_full5_v2_plus_20261209_20261214.npz'
APPEND_DAYS = ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14']

lines = []
def emit(s=''):
    lines.append(s); print(s)

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()

sha_before = {os.path.basename(p): sha256_file(p) for p in [PANEL, BS, TURN]}
for k, v in sha_before.items():
    emit(f"sha256_before {k}={v} size={os.path.getsize({'cache_full5_v2.npz':PANEL,'bs_aligned_v2.npz':BS,'turn_aligned_v2.npz':TURN}[k])}")

d = np.load(PANEL)
days = [str(x)[:10] for x in d['days']]; syms = [str(x) for x in d['syms']]
sidx = {x: i for i, x in enumerate(syms)}
O, H, L, C, V = d['O'], d['H'], d['L'], d['C'], d['V']
emit(f"original panel shape={O.shape} days {days[0]}..{days[-1]} syms={len(syms)}")
assert days[-1] == '2026-12-08', days[-1]
assert not any(x in days for x in APPEND_DAYS)

# ---- read splice segment from data-3y ----
seg = {}  # (date,sym)->row
total = 0
with gzip.open(D3Y, 'rt') as f:
    for r in csv.DictReader(f):
        total += 1
        if r['date'][:10] in APPEND_DAYS:
            seg[(r['date'][:10], r['symbol'])] = r
emit(f"data-3y total_rows_scanned={total} splice_rows_collected={len(seg)}")
per_day = {}
for dt in APPEND_DAYS:
    rows = {s: r for (dd, s), r in seg.items() if dd == dt}
    blank = Counter()
    for r in rows.values():
        for k in ['open', 'high', 'low', 'close', 'volume', 'amount', 'prev_close', 'isST', 'turnover']:
            if r[k] == '' or r[k] is None:
                blank[k] += 1
    per_day[dt] = dict(rows=len(rows), blank=dict(blank),
                       src=dict(Counter(r['source'] for r in rows.values())),
                       sym_not_in_panel=sum(1 for s in rows if s not in sidx))
    emit(f"splice {dt}: rows={len(rows)} src={per_day[dt]['src']} sym_not_in_panel={per_day[dt]['sym_not_in_panel']} "
         f"blank amount={blank['amount']} isST={blank['isST']} turnover={blank['turnover']} "
         f"volume={blank['volume']} prev_close={blank['prev_close']} "
         f"OHLCblank={blank['open']+blank['high']+blank['low']+blank['close']}")

# ---- build appended arrays (NaN init, original axis order) ----
n0, ns = O.shape
new = {}
for name, arr in [('O', O), ('H', H), ('L', L), ('C', C), ('V', V)]:
    ext = np.full((len(APPEND_DAYS), ns), np.nan, dtype=arr.dtype)
    new[name] = np.vstack([arr, ext])
new_days = days + APPEND_DAYS
field = {'O': 'open', 'H': 'high', 'L': 'low', 'C': 'close'}
for di, dt in enumerate(APPEND_DAYS):
    i = n0 + di
    for (dd, sym), r in seg.items():
        if dd != dt:
            continue
        j = sidx[sym]
        for name, k in field.items():
            new[name][i, j] = float(r[k])
        new['V'][i, j] = float(r['volume']) / 100.0  # shares -> 手, proven x100 in 2671

# ---- verification ----
emit(f"new panel shape={new['O'].shape} days {new_days[0]}..{new_days[-1]} tail={new_days[-6:]}")
prefix_exact = all(np.array_equal(new[k][:n0], orig, equal_nan=True)
                   for k, orig in [('O', O), ('H', H), ('L', L), ('C', C), ('V', V)])
emit(f"prefix_exact_vs_original(1500 days, equal_nan)={prefix_exact}")
checks = {}
for di, dt in enumerate(APPEND_DAYS):
    i = n0 + di
    fin = {k: int(np.isfinite(new[k][i]).sum()) for k in 'OHLCV'}
    nan = {k: int(np.isnan(new[k][i]).sum()) for k in 'OHLCV'}
    # exact vs source + sanity + prev_close chain vs prior close in new panel
    maxdiff = 0.0; vmaxdiff = 0.0; bad = 0
    pc_match = pc_mismatch = pc_no_prev = 0
    for (dd, sym), r in seg.items():
        if dd != dt:
            continue
        j = sidx[sym]
        for name, k in field.items():
            maxdiff = max(maxdiff, abs(new[name][i, j] - float(r[k])))
        vmaxdiff = max(vmaxdiff, abs(new['V'][i, j] * 100 - float(r['volume'])))
        o, h, l, c = (float(r[k]) for k in ['open', 'high', 'low', 'close'])
        if h < l or h < max(o, c) - 1e-9 or l > min(o, c) + 1e-9 or min(o, h, l, c) <= 0 or float(r['volume']) <= 0:
            bad += 1
        prev_c = new['C'][i - 1, j]
        if not np.isfinite(prev_c):
            pc_no_prev += 1
        elif abs(float(r['prev_close']) - prev_c) < 0.005:
            pc_match += 1
        else:
            pc_mismatch += 1
    checks[dt] = dict(finite=fin, nan=nan, maxdiff_vs_source=maxdiff,
                      vol_maxdiff_shares=vmaxdiff, ohlc_sanity_bad=bad,
                      prev_close_match=pc_match, prev_close_mismatch=pc_mismatch,
                      prev_close_no_prev_finite=pc_no_prev)
    emit(f"appended {dt}: finite={fin} nan={nan} maxdiff_vs_source={maxdiff:.6g} "
         f"vol_maxdiff_shares={vmaxdiff:.6g} ohlc_sanity_bad={bad} "
         f"prev_close_chain match={pc_match} mismatch={pc_mismatch} no_prev_finite={pc_no_prev}")

total_finite_new = int(sum(np.isfinite(new['C'][n0 + di]).sum() for di in range(len(APPEND_DAYS))))
emit(f"appended finite-C total={total_finite_new} vs splice rows={len(seg)} diff={total_finite_new - len(seg)}")

# ---- deterministic npz write (fixed zip date) + reload verify ----
def save_npz_deterministic(path, arrays):
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for name in ['O', 'C', 'H', 'L', 'V', 'days', 'syms']:
            buf = io.BytesIO()
            np.lib.format.write_array(buf, arrays[name], allow_pickle=False)
            info = zipfile.ZipInfo(f'{name}.npy', date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            z.writestr(info, buf.getvalue())

arrays = dict(O=new['O'], C=new['C'], H=new['H'], L=new['L'], V=new['V'],
              days=np.array(new_days), syms=np.array(syms))
save_npz_deterministic(NEW_PANEL, arrays)
new_sha = sha256_file(NEW_PANEL); new_size = os.path.getsize(NEW_PANEL)
emit(f"new_panel_file={os.path.basename(NEW_PANEL)} size={new_size} sha256={new_sha} (local only, not pushed)")

# content hash (array bytes, order-fixed) — stable independent of zip container
h = hashlib.sha256()
for name in ['O', 'C', 'H', 'L', 'V']:
    h.update(name.encode()); h.update(np.ascontiguousarray(arrays[name]).tobytes())
h.update('|'.join(new_days).encode()); h.update('|'.join(syms).encode())
content_sha = h.hexdigest()
emit(f"new_panel_content_sha256={content_sha}")

r = np.load(NEW_PANEL)
reload_ok = (list(r.files) and r['O'].shape == new['O'].shape
             and [str(x)[:10] for x in r['days']] == new_days
             and [str(x) for x in r['syms']] == syms
             and all(np.array_equal(r[k], new[k], equal_nan=True) for k in 'OHLCV'))
emit(f"reload_verify_ok={bool(reload_ok)} keys={sorted(r.files)}")

sha_after = {os.path.basename(p): sha256_file(p) for p in [PANEL, BS, TURN]}
for k in sha_before:
    emit(f"sha256_after {k}={sha_after[k]} unchanged={sha_after[k] == sha_before[k]}")
emit("FIELD GAPS: amount/isST/turnover blank for all splice rows (see per-day above); "
     "bs_aligned_v2/turn_aligned_v2 NOT extended (still end 2026-12-08, sha unchanged); "
     "new panel carries OHLCV only; amt/turn/isST-dependent rules locked to 2026-12-08")
emit("prev_close is prior close, not official preclose (manifest); ex-div days unverified")
emit("formal_pass=0")

res = dict(task='2679 panel OHLCV trial merge', formal_pass=0,
           original=dict(shape=list(O.shape), days=[days[0], days[-1]], syms=len(syms),
                         sha256_before=sha_before, sha256_after=sha_after,
                         unchanged={k: sha_after[k] == sha_before[k] for k in sha_before}),
           new_panel=dict(file=os.path.basename(NEW_PANEL), shape=list(new['O'].shape),
                          days=[new_days[0], new_days[-1]], appended_days=APPEND_DAYS,
                          size_bytes=new_size, sha256=new_sha, content_sha256=content_sha,
                          prefix_exact=bool(prefix_exact), reload_ok=bool(reload_ok),
                          pushed=False),
           splice_per_day=per_day, checks=checks,
           appended_finite_C_total=total_finite_new, splice_rows=len(seg))
with open(f'{OUT}/results.json', 'w') as f:
    json.dump(res, f, indent=2, ensure_ascii=False)
with open(f'{OUT}/output.txt', 'w') as f:
    f.write('\n'.join(lines) + '\n')
