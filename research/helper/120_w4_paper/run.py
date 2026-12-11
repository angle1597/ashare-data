#!/usr/bin/env python3
"""HELPER_TODO 120: W4 paper tracking (record only, never orders).

Daily workflow (Asia/Shanghai):
  1) Before 09:20 on entry day T: run with the daily cache updated through
     T-1. Lists candidates: T-1 limit-up (>=+9.5%), T-2 not limit-up,
     rp60(T-1)<=0.5, main-board, point-in-time non-ST, close(T-1)>=3.
     rp60 / valid / limit-up definitions are verbatim 116/116-deep/119:
     R from forward-filled close, valid=finite close & |R|<=0.25,
     rp60=(Cf-min L 60d)/(max H 60d-min L 60d), window ending T-1.
  2) 09:26: re-run with --auction-json '{"sh600000": 10.12, ...}'
     (or --auction-csv sym,price) and --auction-time 09:26. A candidate is
     a paper fill only if auction_price/close(T-1) in [0.96,0.97].
     Execution condition per 119: auction / first minute only; after
     09:31 unfilled = abandon, do not chase. Without auction data the
     field is null and status says 未核实 -- never guessed.
  3) After T+1 close (cache updated through T+1): re-run same --date;
     exit = close at T+1, deferred on missing/limit-down close (116
     exit_day), gross and net-of-0.5%-roundtrip returns filled in.
     If T itself is in the cache, its open is recorded separately as
     entry_open_in_cache (retrospective check only, not a substitute
     for a recorded 09:26 auction price).

Usage:
  python3 run.py                      # entry = next weekday after cache end
  python3 run.py --date 2026-12-14    # explicit entry day T
  python3 run.py --date 2026-12-14 --auction-json auction.json --auction-time 09:26
  python3 run.py --date 2026-12-14 --out-dir research/helper/paper

Writes <out-dir>/w4_<entry-date>.json and prints the funnel + candidates.
Data defaults: ~/workspace/18w-work/data/cache_full5_v2.npz +
~/workspace/18w-work/bs_aligned_v2.npz (override --cache/--bs/--meta).
Only records; no orders, no real money.
"""
import argparse, csv, json, os, sys, warnings
warnings.filterwarnings('ignore', category=RuntimeWarning)
from datetime import date, timedelta
import numpy as np

WORK = os.path.expanduser('~/workspace/18w-work')
MAIN_PREFIX = ('600', '601', '603', '605', '000', '001', '002', '003')
BAND = (0.96, 0.97)
COST = 0.005  # roundtrip bookkeeping only (116 baseline)


def load(cache, bs, meta):
    d = np.load(cache, allow_pickle=False)
    O, C, H, L = (d[k].astype(float) for k in 'OCHL')
    days = [str(x)[:10] for x in d['days']]
    syms = [str(s) for s in d['syms']]
    b = np.load(bs, allow_pickle=False)
    assert list(b['days']) == days and list(b['syms']) == syms, 'cache/bs misaligned'
    isST, amt = b['isST'].astype(bool), b['amt'].astype(float)
    Cf = C.copy()
    for t in range(1, len(days)):
        m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
    R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1
    R[~np.isfinite(R)] = 0; R[0] = 0
    valid = np.isfinite(C) & (np.abs(R) <= 0.25)
    LU = valid & (R >= 0.095)
    main = np.array([s[-6:][:3] in MAIN_PREFIX for s in syms])
    names = {}
    if meta and os.path.exists(meta):
        with open(meta, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                names[row['code'].replace('.', '')] = row['name']
    return dict(O=O, C=C, H=H, L=L, Cf=Cf, R=R, valid=valid, LU=LU,
                isST=isST, amt=amt, main=main, days=days, syms=syms, names=names)


def rp60_at(D, t):
    """rp60 at day index t, 60-day window ending t (116 definition)."""
    if t < 59:
        return np.full(len(D['syms']), np.nan)
    h = np.nanmax(D['H'][t - 59:t + 1], axis=0)
    l = np.nanmin(D['L'][t - 59:t + 1], axis=0)
    with np.errstate(invalid='ignore', divide='ignore'):
        return (D['Cf'][t] - l) / (h - l)


def exit_day(D, en, i):
    x = en + 1
    while x < len(D['days']) and (not np.isfinite(D['C'][x, i])
                                  or (D['valid'][x, i] and D['R'][x, i] <= -0.095)):
        x += 1
    return x if x < len(D['days']) and np.isfinite(D['C'][x, i]) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date', help='entry day T, YYYY-MM-DD (default: next weekday after cache end)')
    ap.add_argument('--cache', default=f'{WORK}/data/cache_full5_v2.npz')
    ap.add_argument('--bs', default=f'{WORK}/bs_aligned_v2.npz')
    ap.add_argument('--meta', default=f'{WORK}/data/meta.csv')
    ap.add_argument('--auction-json', help='file or inline JSON {sym: price}')
    ap.add_argument('--auction-csv', help='csv with sym,price columns')
    ap.add_argument('--auction-time', help='HH:MM the auction prices were taken, e.g. 09:26')
    ap.add_argument('--out-dir', default='.')
    a = ap.parse_args()

    D = load(a.cache, a.bs, a.meta)
    days = D['days']; didx = {x: i for i, x in enumerate(days)}
    if a.date:
        entry = a.date
    else:
        d = date.fromisoformat(days[-1]) + timedelta(days=1)
        while d.weekday() >= 5:
            d += timedelta(days=1)
        entry = d.isoformat()
    # signal day T-1: last cached trading day strictly before entry
    prior = [x for x in days if x < entry]
    if len(prior) < 61:
        print(f'ERROR: cache has <61 days before {entry}'); return 1
    t1 = didx[prior[-1]]           # T-1 index
    t2 = t1 - 1                    # T-2 index
    en = didx.get(entry)           # entry index if already cached
    stale = prior[-1] != entry and en is None and \
        (date.fromisoformat(entry) - date.fromisoformat(prior[-1])).days > 4
    rp = rp60_at(D, t1)

    # funnel, in code, every stage printed
    stages = []
    m = np.ones(len(D['syms']), bool); stages.append(('universe', m))
    m = m & D['main']; stages.append(('main_board', m))
    m = m & D['valid'][t1] & ~D['isST'][t1]; stages.append(('valid_nonST_T-1', m))
    m = m & (D['Cf'][t1] >= 3); stages.append(('price>=3', m))
    m = m & D['LU'][t1]; stages.append(('T-1_limit_up>=9.5%', m))
    m = m & ~D['LU'][t2]; stages.append(('T-2_not_limit_up', m))
    m = m & np.isfinite(rp) & (rp <= 0.5); stages.append(('rp60<=0.5', m))
    funnel = {k: int(v.sum()) for k, v in stages}
    cand = np.where(m)[0]

    auction = {}
    if a.auction_json:
        raw = open(a.auction_json).read() if os.path.exists(a.auction_json) else a.auction_json
        auction = {k.replace('.', ''): float(v) for k, v in json.loads(raw).items()}
    if a.auction_csv:
        with open(a.auction_csv) as f:
            for row in csv.DictReader(f):
                auction[row['sym'].replace('.', '')] = float(row['price'])
    late = bool(a.auction_time and a.auction_time > '09:31')

    rows = []
    for i in cand:
        sym, pc = D['syms'][i], float(D['Cf'][t1, i])
        apx = auction.get(sym)
        ratio = apx / pc if apx else None
        in_band = (BAND[0] <= ratio <= BAND[1]) if ratio is not None else None
        if apx is None:
            status = 'candidate_auction_未核实'
        elif late:
            status = 'abandon_after_0931_per_119'
        elif in_band:
            status = 'paper_fill_auction_in_band'
        else:
            status = 'no_fill_auction_out_of_band'
        row = dict(
            sym=sym, name=D['names'].get(sym), signal_date=days[t1],
            ret_Tminus1=round(float(D['R'][t1, i]), 6),
            ret_Tminus2=round(float(D['R'][t2, i]), 6),
            close_Tminus1=pc, rp60=round(float(rp[i]), 6),
            isST_Tminus1=bool(D['isST'][t1, i]),
            amt_prior5_mean=(round(float(np.nanmean(D['amt'][t1 - 4:t1 + 1, i])), 2)
                             if np.isfinite(np.nanmean(D['amt'][t1 - 4:t1 + 1, i])) else None),
            band_price_low=round(BAND[0] * pc, 4), band_price_high=round(BAND[1] * pc, 4),
            auction_price=apx, auction_ratio=(round(ratio, 6) if ratio else None),
            auction_in_band=in_band, auction_time=a.auction_time, status=status,
            entry_open_in_cache=(float(D['O'][en, i]) if en is not None and np.isfinite(D['O'][en, i]) else None),
            exit_date=None, exit_close=None, gross_ret=None, net_ret_cost0p5=None)
        row['cap1pct_prior5_amt'] = (round(0.01 * row['amt_prior5_mean'], 2)
                                     if row['amt_prior5_mean'] else None)
        # exit bookkeeping once T+1 is cached; entry price = auction if
        # recorded, else cached open (labelled), else unknown
        entry_px = apx if (apx and in_band and not late) else row['entry_open_in_cache']
        if en is not None and entry_px:
            x = exit_day(D, en, i)
            if x is not None:
                row['exit_date'] = days[x]
                row['exit_close'] = float(D['C'][x, i])
                row['gross_ret'] = round(float(D['C'][x, i] / entry_px - 1), 6)
                row['net_ret_cost0p5'] = round(row['gross_ret'] - COST, 6)
                row['exit_basis'] = 'auction_price' if entry_px == apx else 'cached_open_retrospective'
        rows.append(row)

    out = dict(
        item=120, strategy='W4 paper tracking (record only, no orders)',
        entry_date=entry, signal_date=days[t1], prev_signal_date=days[t2],
        cache_range=[days[0], days[-1]], cache_n_days=len(days), cache_n_syms=len(D['syms']),
        data_stale_warning=('cache ends %s; if entry is not the next trading day after '
                            'that, candidates are NOT live for entry_date' % days[-1]) if stale else None,
        rules=dict(candidate='T-1 limit-up>=9.5%, T-2 not, rp60<=0.5, main-board, '
                             'point-in-time non-ST, close(T-1)>=3',
                   band='auction/close(T-1) in [0.96,0.97]',
                   execution='per 119: auction/first minute only; after 09:31 abandon, do not chase; '
                             'single name <=1% of prior-5-day mean amount',
                   exit='close at T+1, defer on missing/limit-down close; net = gross - 0.5% roundtrip bookkeeping'),
        funnel=funnel, n_candidates=len(rows),
        n_paper_fills=sum(r['status'] == 'paper_fill_auction_in_band' for r in rows),
        auction_data='provided' if auction else '未核实 (no auction data supplied)',
        candidates=rows)
    os.makedirs(a.out_dir, exist_ok=True)
    path = os.path.join(a.out_dir, f'w4_{entry}.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"cache {days[0]}..{days[-1]} ({len(days)}d x {len(D['syms'])} syms)")
    print(f"entry {entry}  signal T-1 {days[t1]}  T-2 {days[t2]}  entry_in_cache={en is not None}")
    if stale:
        print(f"WARNING stale cache: ends {days[-1]}, entry {entry} is not its next trading day")
    print('funnel', json.dumps(funnel, ensure_ascii=False))
    print(f"candidates {len(rows)}  paper_fills {out['n_paper_fills']}  auction {out['auction_data']}")
    for r in rows:
        print(f"  {r['sym']} {r['name']} close_T-1={r['close_Tminus1']} rp60={r['rp60']} "
              f"band=[{r['band_price_low']},{r['band_price_high']}] auction={r['auction_price']} "
              f"status={r['status']} exit={r['exit_date']} gross={r['gross_ret']}")
    print('wrote', path)
    return 0


if __name__ == '__main__':
    sys.exit(main())
