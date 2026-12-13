"""2096: W4 parameter-neighborhood heatmap (+/-1 grid step).
W4 engine verbatim from ~/workspace/2086_task/run.py (W4 block + data load):
  signal day t: LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
    & Cf[t-1]>=3 & rp60[t-1]<=RP, LU=valid&(R>=0.095), R=Cf ratio-1 zero-filled,
    rp60=(Cf-L60)/(H60-L60), H60/L60 = trailing 60d (incl. day) max H / min L.
  entry: open of t if O[t]/Cf[t-1] in [LO,HI] (inclusive); single position,
    random pick among same-day band candidates, 30 seeds (rng seed=sd).
  exit: close of en+1, deferred while no close or limit-down (R<=-0.095);
    next entry allowed ex+1. Position fraction = 100-share lot on 10000 at
    entry open (lot_fraction verbatim). Cost flat 0.5%: base*=(1+f*(r-cost)).
  Window 2021-01-04..2026-11-30. Center (LO,HI,RP)=(0.96,0.97,0.5),
    anchor 0.5% terminal median must be 3.7996 or stop.
Grid: LO in {0.95,0.96,0.97} x HI in {0.96,0.97,0.98} (LO<HI only, 6 bands)
  x RP in {0.4,0.5,0.6} = 18 cells. Trials = 18 (grid cells). No best-cell
  rule, no pass claim (292: no split-half run here, descriptive only).
Per cell: terminal median/p10 (30 seeds), segment factors 2021-23 / 2024-26
  (median over seeds, 2086 curve_stats caliber), trades median, signal count,
  MDD median/worst (equity with base 1.0 prepended).
Neighbor = differs from center in exactly one of (LO,HI,RP) by one grid step
  and is a valid cell.
"""
import os, warnings, hashlib, itertools
warnings.filterwarnings("ignore")
import numpy as np

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
for _p in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
           os.path.expanduser("~/workspace/2086_task/run.py")]:
    _h = hashlib.sha256()
    with open(_p, "rb") as _f:
        for _chunk in iter(lambda: _f.read(1 << 20), b""): _h.update(_chunk)
    print(f"MANIFEST2096 sha256={_h.hexdigest()} bytes={os.path.getsize(_p)} path={_p}")

# ---------- W4 pieces verbatim from 2086 ----------
valid = np.isfinite(C) & ~bad; LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf - L60) / (H60 - L60)
def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(op):
    if not np.isfinite(op) or op <= 0: return 0.0
    sh = int(10000 // (op * 100)) * 100
    return sh * op / 10000 if sh > 0 else 0.0

# candidate pool per RP (pre-band), open ratio cached
def build_sig(lo, hi, rp):
    sig = {}; n_cand = 0
    for t in range(s0+1, e0):
        cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                        & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= rp))[0]
        if len(cand) == 0: continue
        n_cand += len(cand); op = O[t, cand] / Cf[t-1, cand]
        kb = cand[(op >= lo) & (op <= hi)]
        if len(kb): sig[t] = [int(i) for i in kb]
    return sig, n_cand

def run_w4(sig_band, cost=0.005):
    runs = []
    for sd in range(30):
        rng = np.random.default_rng(sd); tl = []; free = s0
        for en in sorted(sig_band):
            if en < free or en >= e0: continue
            idx = [i for i in sig_band[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_defer(en, i, en+1)
            if x is None or x <= en: continue
            tl.append(dict(en=en, ex=x, i=i)); free = x + 1
        taken = []; free2 = s0
        for tr in tl:
            en, x, i = tr['en'], tr['ex'], tr['i']
            if en < free2: continue
            f = lot_fraction(O[en, i])
            if f <= 0: continue
            taken.append(dict(en=en, ex=x, i=i, r=float(C[x, i]/O[en, i]-1), f=float(f))); free2 = x + 1
        curve = np.ones(e0-s0+1); base = 1.0; ti = 0
        for t in range(s0, e0+1):
            while ti < len(taken) and taken[ti]['ex'] < t: ti += 1
            if ti < len(taken) and taken[ti]['en'] <= t <= taken[ti]['ex']:
                tr = taken[ti]
                if t < tr['ex']: curve[t-s0] = base*(1+tr['f']*(Cf[t, tr['i']]/O[tr['en'], tr['i']]-1))
                else: base *= (1+tr['f']*(tr['r']-cost)); curve[t-s0] = base
            else: curve[t-s0] = base
        runs.append((curve, len(taken)))
    return runs

def cell_stats(curves):
    fin = curves[:, -1]
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    segs = []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = curves[:, idx[0]-1] if idx[0] > 0 else np.ones(len(curves))
        segs.append(curves[:, idx[-1]]/base)
    return dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                seg1=float(np.median(segs[0])), seg2=float(np.median(segs[1])),
                seg_prod_err=float(np.abs(segs[0]*segs[1]-fin).max()),
                mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()))

LOS = [0.95, 0.96, 0.97]; HIS = [0.96, 0.97, 0.98]; RPS = [0.4, 0.5, 0.6]
cells = [(lo, hi, rp) for lo, hi, rp in itertools.product(LOS, HIS, RPS) if lo < hi]
print(f"GRID2096 n_cells={len(cells)} trials={len(cells)} center=(0.96,0.97,0.5) cost=0.005 seeds=30")
RES = {}
for lo, hi, rp in cells:
    sig, n_cand = build_sig(lo, hi, rp)
    nb = sum(len(v) for v in sig.values())
    runs = run_w4(sig)
    curves = np.array([r[0] for r in runs]); ntr = [r[1] for r in runs]
    st = cell_stats(curves); st.update(nb=nb, ndays=len(sig), n_cand=n_cand,
                                       ntr_med=float(np.median(ntr)))
    RES[(lo, hi, rp)] = st
    print(f"CELL2096 lo={lo:.2f} hi={hi:.2f} rp={rp:.1f} med={st['med']:.4f} p10={st['p10']:.4f} "
          f"seg21_23={st['seg1']:.4f} seg24_26={st['seg2']:.4f} trades_med={st['ntr_med']:.0f} "
          f"signals={nb} sig_days={len(sig)} cand={n_cand} mdd_med={st['mdd_med']:.4f} mdd_worst={st['mdd_worst']:.4f}")

cen = RES[(0.96, 0.97, 0.5)]
anchor_ok = abs(cen['med'] - 3.7996) < 5e-5 and cen['nb'] == 247
print(f"ANCHOR2096 center_med={cen['med']:.4f} must=3.7996 center_signals={cen['nb']} must=247 match={anchor_ok}")
if not anchor_ok:
    print("STOP anchor mismatch"); raise SystemExit(1)

meds = np.array([RES[c]['med'] for c in cells])
rank = int((meds < cen['med']).sum()) + 1  # 1=lowest
pct = float((meds <= cen['med']).mean())
def is_neighbor(c):
    d = [abs(c[0]-0.96)/0.01, abs(c[1]-0.97)/0.01, abs(c[2]-0.5)/0.1]
    return sum(1 for x in d if x > 0.5) == 1 and all(x <= 1.5 for x in d)
nbrs = [c for c in cells if is_neighbor(c)]
nbr_meds = [RES[c]['med'] for c in nbrs]
ge2 = [c for c in cells if RES[c]['med'] >= 2]
both1 = [c for c in cells if RES[c]['seg1'] > 1 and RES[c]['seg2'] > 1]
both1_ge2 = [c for c in cells if RES[c]['med'] >= 2 and RES[c]['seg1'] > 1 and RES[c]['seg2'] > 1]
print(f"SUMMARY2096 center_med={cen['med']:.4f} center_rank_low_to_high={rank}/{len(cells)} "
      f"center_pctile_le={pct:.4f} grid_med_of_meds={np.median(meds):.4f} grid_min={meds.min():.4f} grid_max={meds.max():.4f}")
print(f"SUMMARY2096 neighbors={[(f'{c[0]:.2f}', f'{c[1]:.2f}', f'{c[2]:.1f}', round(RES[c]['med'],4)) for c in nbrs]} "
      f"neighbor_med={np.median(nbr_meds):.4f} neighbor_min={min(nbr_meds):.4f} neighbor_max={max(nbr_meds):.4f}")
print(f"SUMMARY2096 cells_ge2={len(ge2)}/{len(cells)} cells_both_seg_gt1={len(both1)}/{len(cells)} "
      f"cells_ge2_and_both_seg_gt1={len(both1_ge2)}/{len(cells)}")
for rp in RPS:
    row = [(lo, hi) for lo, hi in itertools.product(LOS, HIS) if lo < hi]
    print(f"HEAT2096 rp={rp:.1f} " + " ".join(f"[{lo:.2f},{hi:.2f}]={RES[(lo,hi,rp)]['med']:.4f}" for lo, hi in row))

checks = []
checks.append(("anchor_center_3.7996_signals247", bool(anchor_ok)))
checks.append(("grid_18_cells", bool(len(cells) == 18)))
checks.append(("center_in_grid", bool((0.96, 0.97, 0.5) in RES)))
checks.append(("seg_product_eq_terminal_all_cells",
               bool(max(RES[c]['seg_prod_err'] for c in cells) < 1e-9)))
checks.append(("neighbor_count_4", bool(len(nbrs) == 4)))
checks.append(("counts_recomputed",
               bool(len(ge2) == int((meds >= 2).sum()))))
checks.append(("all_cells_finite",
               bool(all(np.isfinite(RES[c]['med']) and RES[c]['nb'] > 0 for c in cells))))
for nm_, okc in checks: print(f"CHECK {nm_} {'PASS' if okc else 'FAIL'}")
print(f"CHECKS all_pass={all(o for _, o in checks)} n={len(checks)} trials={len(cells)}")
