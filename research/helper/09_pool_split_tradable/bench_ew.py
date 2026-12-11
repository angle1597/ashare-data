#!/usr/bin/env python3
"""bench_ew — main-board equal-weight benchmark for 43 (not part of prereg verdict).
Daily EW rebalance, real point-in-time isST, price>=3 at t-1, delisted included via
forward-fill, no cost. Window 2021-01-04..2026-11-30. Read-only, paper only.
Prints terminal + two segments. Also prints the no-price-filter variant for the
K2 known-answer (1.41-1.44x) discrepancy note."""
import numpy as np

DATA = '/home/hatch/workspace/18w-work/data'
WORK = '/home/hatch/workspace/18w-work'

d = np.load(f'{DATA}/cache_full5_v2.npz', allow_pickle=False)
C = d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]
b = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False)
isST = b['isST'].astype(bool)
s = [i for i, x in enumerate(days) if x == '2021-01-04'][0]
e = [i for i, x in enumerate(days) if x == '2026-11-30'][0]
Cf = C.copy()
for t in range(1, len(days)):
    m = ~np.isfinite(Cf[t])
    Cf[t, m] = Cf[t - 1, m]
R = np.zeros_like(C)
R[1:] = Cf[1:] / Cf[:-1] - 1
R[~np.isfinite(R)] = 0
for label, price_filter in (('with price>=3 (43口径)', True), ('no price filter', False)):
    eq = eq21 = eq24 = 1.0
    for t in range(s + 1, e + 1):
        ok = (~isST[t]) & np.isfinite(C[t]) & np.isfinite(C[t - 1])
        if price_filter:
            ok &= (C[t - 1] >= 3)
        r = float(np.mean(R[t, ok]))
        eq *= 1 + r
        if int(days[t][:4]) <= 2023:
            eq21 *= 1 + r
        else:
            eq24 *= 1 + r
    print(f'MAINBOARD-EW {label}: terminal={eq:.4f} seg21-23={eq21:.4f} seg24-26={eq24:.4f}', flush=True)
print('NOTE: K2 known answer 1.41-1.44x not reproduced by either variant;口径待核对, '
      'not used for the verdict (threshold 1.44x is from prereg).', flush=True)
