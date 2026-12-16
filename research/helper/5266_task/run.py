#!/usr/bin/env python3
"""5266 R2 announcement-narrow (topic46 ctrl_change/earn_up) cost x entry-slip sensitivity.
Frozen definition: 18w-work/46_ann_narrow_prereg.md. Cost=round-trip fraction deducted
as f*(r-cost) (original). Slip=single-sided, entry open only: buy price O*(1+s),
lot/f recomputed at slipped price; eligibility/sealed-limit skip unchanged (slip
never makes a sealed open buyable). Control bears same cost+slip. Seeds 0-29.
"""
import hashlib, glob, json, math
from collections import defaultdict
import numpy as np, pandas as pd

WORK = '/home/hatch/workspace/18w-work'; DATA = WORK + '/data'
ANN = '/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann'
CAP = 10000.0
COSTS = [0.0025, 0.005, 0.01]; SLIPS = [0.0, 0.003, 0.006]

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

assert sha(f'{DATA}/cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605', 'cache SHA STOP'
assert sha(f'{WORK}/bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf', 'bs SHA STOP'
print('SHA GATE PASSED')
d = np.load(f'{DATA}/cache_full5_v2.npz', allow_pickle=False)
O, C = d['O'].astype(float), d['C'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
b = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False); isST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
day_idx = {x: i for i, x in enumerate(days)}
code_idx = {}
for i, s in enumerate(syms): code_idx.setdefault(s[-6:], i)
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
print(f'universe T={T} N={N} days {days[0]}..{days[-1]} prefixes={sorted(set(s[:2] for s in syms))}')

# yearly CSV shards of same classified set (no parquet engine on this box);
# anchor asserts below verify equivalence with topic46 parquet run
cls = pd.concat([pd.read_csv(f, dtype={'code': str, 'signal_date': str}) for f in sorted(glob.glob(f'{ANN}/classified/ann_classified_20??.csv'))], ignore_index=True)
print('classified rows', len(cls), cls.category.value_counts().to_dict())

def exit_day(en, i):
    ex = en + 5
    for _ in range(60):
        if ex >= T: return None
        if np.isfinite(C[ex, i]) and R[ex, i] > -0.095: return ex
        ex += 1
    return None

def make_trade(en, i):
    if en < 1 or en + 5 >= T: return None, 'window'
    prev, o = C[en - 1, i], O[en, i]
    if not np.isfinite(prev) or prev < 3: return None, 'price_lt3_or_missing'
    if isST[en, i]: return None, 'st'
    if not np.isfinite(o) or o <= 0: return None, 'no_open'
    rel = o / prev - 1
    if rel >= 0.095: return None, 'limup_open'
    if rel <= -0.095: return None, 'limdown_open'
    if int(CAP // (o * 100)) * 100 <= 0: return None, 'lot0'
    ex = exit_day(en, i)
    if ex is None: return None, 'exit_void'
    return dict(en=int(en), ex=int(ex), i=int(i), sym=syms[i], o=float(o),
                cx=float(C[ex, i]), yr=int(yrs[en]), date=days[en]), None

def build(cat):
    sub = cls[cls.category == cat].copy(); raw = len(sub)
    sub = sub.dropna(subset=['signal_date'])
    sub['code6'] = sub.code.astype(str).str.zfill(6)
    sub = sub.drop_duplicates(['code6', 'signal_date'], keep='first')
    funnel = dict(raw=raw, dedup=len(sub), stage={k: int(v) for k, v in sub.stage.value_counts().items()})
    by_day, skips = {}, {}
    for _, row in sub.iterrows():
        sd = str(row.signal_date)[:10]
        if sd not in day_idx: skips['signal_not_in_calendar'] = skips.get('signal_not_in_calendar', 0) + 1; continue
        if row.code6 not in code_idx: skips['code_not_in_universe'] = skips.get('code_not_in_universe', 0) + 1; continue
        tr, why = make_trade(day_idx[sd], code_idx[row.code6])
        if tr is None: skips[why] = skips.get(why, 0) + 1; continue
        by_day.setdefault(tr['en'], []).append(tr)
    funnel['skips'] = skips; funnel['buyable'] = sum(len(v) for v in by_day.values()); funnel['signal_days'] = len(by_day)
    print(cat, 'funnel', json.dumps(funnel, ensure_ascii=False))
    return by_day, funnel

def control_candidates(signal_days):
    by_day = {}
    for en in signal_days:
        if en < 1 or en + 5 >= T: continue
        prev, o = C[en - 1], O[en]; rel = o / prev - 1
        ok = np.isfinite(prev) & (prev >= 3) & (~isST[en]) & np.isfinite(o) & (o > 0) & (rel > -0.095) & (rel < 0.095)
        lst = []
        for i in np.where(ok)[0]:
            tr, _ = make_trade(en, int(i))
            if tr: lst.append(tr)
        if lst: by_day[en] = lst
    return by_day

def factor(tr, cost, slip):
    """Net equity factor for one trade; slip single-sided on entry open only."""
    p = tr['o'] * (1 + slip)
    sh = int(CAP // (p * 100)) * 100
    if sh <= 0: return 1.0, 0.0, 0  # cannot form a lot at slipped price: cash, counted by caller
    f = sh * p / CAP
    r = tr['cx'] / p - 1
    return 1 + f * (r - cost), f, sh

def run_basket(by_day, seed, cost, slip):
    rng = np.random.default_rng(seed); taken, free, cap, eq = [], -1, 1.0, [1.0]
    for en in sorted(by_day):
        if en <= free: continue
        lst = by_day[en]; tr = lst[int(rng.integers(0, len(lst)))]
        taken.append(tr); free = tr['ex']; cap *= factor(tr, cost, slip)[0]; eq.append(cap)
    return dict(seed=seed, terminal=cap, trades=taken, eq=np.array(eq))

def seg_median(runs, cost, slip, pred):
    vals = []
    for r in runs:
        fac = [factor(t, cost, slip)[0] for t in r['trades'] if pred(t['yr'])]
        vals.append(float(np.prod(fac)) if fac else np.nan)
    return float(np.nanmedian(vals))

def summarize(runs, cost, slip):
    terms = np.array([r['terminal'] for r in runs])
    def dd(eq):
        peak = np.maximum.accumulate(eq); return float((eq / np.maximum(peak, 1e-12) - 1).min())
    return dict(median=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)),
                n_med=int(np.median([len(r['trades']) for r in runs])),
                hold0=int(sum(1 for r in runs for t in r['trades'] if t['ex'] - t['en'] == 0)),
                maxdd_med=float(np.median([dd(r['eq']) for r in runs])),
                seg21=seg_median(runs, cost, slip, lambda y: y <= 2023),
                seg24=seg_median(runs, cost, slip, lambda y: y >= 2024))

def bootstrap(runs, cost, slip):
    rng = np.random.default_rng(20261211); terms = []  # reset per cell: comparable across cells
    for r in runs:
        fac = np.array([factor(t, cost, slip)[0] for t in r['trades']])
        idx = rng.integers(0, len(fac), size=(500, len(fac)))
        terms.extend(np.prod(fac[idx], axis=1).tolist())
    terms = np.array(terms)
    return float(np.percentile(terms, 10)), len(terms)

# anchors from topic46 (cost 0.5%, slip 0)
ANCHOR = {'ctrl_change': dict(median=0.0484, buyable=2210, limup=97, n_med=225),
          'earn_up': dict(median=0.3710, buyable=2435, limup=95, n_med=86)}
all_pass = []
for cat in ('ctrl_change', 'earn_up'):
    by_day, funnel = build(cat)
    ctrl_by = control_candidates(sorted(by_day))
    ev = [t for v in by_day.values() for t in v]
    print(f'\n== {cat} ==  (cost=round-trip; slip=single-sided entry-open only; control same cost+slip)')
    print('cost% slip% | median p10 p90 maxDDmed nmed seg21-23 seg24-26 | ctrl_med incr boot_p10 pass/5 | event_mean_fnet event_med_fnet lot0_slip')
    for cost in COSTS:
        for slip in SLIPS:
            runs = [run_basket(by_day, s, cost, slip) for s in range(30)]
            ctrl = [run_basket(ctrl_by, s, cost, slip) for s in range(30)]
            s, cs = summarize(runs, cost, slip), summarize(ctrl, cost, slip)
            bp10, nb = bootstrap(runs, cost, slip)
            incr = s['median'] - cs['median']
            lines = [s['median'] > 1.44, s['seg21'] > 1 and s['seg24'] > 1, s['p10'] > 1.0, incr > 0.2, bp10 > 1.0]
            all_pass.append(sum(lines))
            evnet = np.array([factor(t, cost, slip)[0] - 1 for t in ev])
            lot0 = sum(1 for t in ev if factor(t, cost, slip)[2] <= 0)
            print(f"{cost*100:.2f} {slip*100:.1f} | {s['median']:.4f} {s['p10']:.4f} {s['p90']:.4f} {s['maxdd_med']:.4f} {s['n_med']} "
                  f"{s['seg21']:.4f} {s['seg24']:.4f} | {cs['median']:.4f} {incr:+.4f} {bp10:.4f} {sum(lines)}/5 | "
                  f"{evnet.mean()*100:+.4f}% {np.median(evnet)*100:+.4f}% {lot0}")
            assert s['hold0'] == 0 and nb == 15000
            if cost == 0.005 and slip == 0.0:
                a = ANCHOR[cat]
                assert abs(s['median'] - a['median']) < 5e-5, (cat, s['median'], a)
                assert funnel['buyable'] == a['buyable'] and funnel['skips']['limup_open'] == a['limup']
                assert s['n_med'] == a['n_med']
                print(f"  anchor OK {cat}: median={s['median']:.4f} buyable={funnel['buyable']} limup_skip={funnel['skips']['limup_open']} n_med={s['n_med']}")
                # base-cell extras for P2 table: yearly, weekly t, paired-seed diff t
                yearly = {y: round(seg_median(runs, cost, slip, lambda yy, y=y: yy == y), 4) for y in range(2021, 2027)}
                wk = defaultdict(list)
                for t in ev:
                    iso = pd.Timestamp(t['date']).isocalendar(); wk[(int(iso[0]), int(iso[1]))].append(factor(t, cost, slip)[0] - 1)
                wm = np.array([np.mean(v) for v in wk.values()])
                wt = float(wm.mean() / (wm.std(ddof=1) / math.sqrt(len(wm)))) if len(wm) > 1 else float('nan')
                diff = np.log([r['terminal'] for r in runs]) - np.log([r['terminal'] for r in ctrl])
                dt = float(diff.mean() / (diff.std(ddof=1) / math.sqrt(len(diff))))
                print(f"  base yearly_median={yearly} weekly_event_t={wt:.4f} n_weeks={len(wm)} paired_seed_logdiff_t={dt:.4f} ctrl_median={cs['median']:.4f}")

print(f"\ntrials this item: 18 strategy cells (2 cats x 3 cost x 3 slip) + 18 controls + 18 bootstrap x15000; global cumulative trials unverified")
print(f"max pass_count over 18 cells = {max(all_pass)}/5 -> split-half trigger (5/5) not met, no split-half run")
assert max(all_pass) < 5
print('formal_pass=0')
print('DONE 5266')
