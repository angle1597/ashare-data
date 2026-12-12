#!/usr/bin/env python3
"""898 — 893现金周189周逐年分布(上半为893原脚本复现门)。信号/逐笔/随机对照/周聚合逻辑逐字复用886 run.py
(其上游为881内嵌116原脚本, 30种子确定性), 先过881终值+886周t复现门, 再对同一
中位种子周序列算两种口径: A含现金周(309周, 无交易周=0, 即886原口径) vs
B仅有交易周(剔除现金周)。只描述, 不改参数、不扫参。"""
import hashlib, json, sys
import numpy as np
from datetime import date
sys.path.insert(0, '/home/hatch/workspace/18w-work')
import importlib.util
_spec = importlib.util.spec_from_file_location('rg28', '/home/hatch/workspace/18w-work/28_risk_gate.py')
rg = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(rg)

WORK = '/home/hatch/workspace/18w-work'
DATA = WORK + '/data'
CAPITAL = 10_000.0

print('RISK GATE SELFTEST:', json.dumps(rg.selftest(), ensure_ascii=False), flush=True)

def _sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

EXP_CACHE_SHA = 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
EXP_BS_SHA = '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
got_cache = _sha(f'{DATA}/cache_full5_v2.npz')
got_bs = _sha(f'{WORK}/bs_aligned_v2.npz')
print(f'SHA cache_full5_v2.npz {got_cache}', flush=True)
print(f'SHA bs_aligned_v2.npz {got_bs}', flush=True)
assert got_cache == EXP_CACHE_SHA, 'cache SHA mismatch — STOP'
assert got_bs == EXP_BS_SHA, 'bs SHA mismatch — STOP'
print('SHA GATE PASSED', flush=True)

d = np.load(f'{DATA}/cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
T, N = C.shape
assert (T, N) == (1500, 3446)
b = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False)
ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600', '601', '603', '605', '000', '001', '002', '003') for x in syms])
assert main.all(), 'universe not all main-board — STOP'
print(f'v2 universe T={T} N={N} {days[0]}..{days[-1]}', flush=True)

Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
valid = np.isfinite(C) & ~bad
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days])
didx = {x: i for i, x in enumerate(days)}
s = didx['2021-01-04']; e = didx['2026-11-30']
YEARS = 5.92

# rp60 exactly as round 28: trailing 60d max High / min Low incl. current day
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t - 59:t + 1], axis=0)
    L60[t] = np.nanmin(L[t - 59:t + 1], axis=0)
rp60 = (Cf - L60) / (H60 - L60)
print('rp60 ready', flush=True)

def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def exit_next_close(en, i):
    return exit_defer(en, i, en + 1)

def lot_fraction(open_price):
    if not np.isfinite(open_price) or open_price <= 0:
        return 0.0
    sh = int(CAPITAL // (open_price * 100)) * 100
    return (sh * open_price / CAPITAL) if sh > 0 else 0.0

def run_single(signals, exit_fn, cost=0.005, seeds=range(30)):
    """TWO-PASS, verbatim from round 28 run_single (amendment A): pass 1 picks
    trades and advances `free` (capital busy) even for trades that later fail
    the lot check; pass 2 applies the lot filter. The 29 one-pass variant
    differs exactly here and fails the W4 reproduction gate."""
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd)
        tl = []
        free = s; busy = 0
        for en in sorted(signals):
            if en < free or en >= e:
                if en >= e:
                    continue
                busy += 1
                continue
            idx = [i for i in signals[en] if np.isfinite(O[en, i])]
            if not idx:
                continue
            i = int(rng.choice(idx))
            x = exit_fn(en, i)
            if x is None or x <= en:
                continue
            tl.append(dict(en=en, ex=x, i=int(i)))
            free = x + 1
        taken = []
        free2 = s
        for tr in tl:
            en, x, i = tr['en'], tr['ex'], tr['i']
            if en < free2:
                continue
            f = lot_fraction(O[en, i])
            if f <= 0:
                continue
            taken.append(dict(en=en, ex=x, i=int(i), sym=syms[i],
                              r=float(C[x, i] / O[en, i] - 1), f=float(f),
                              cost=float(cost), hold=int(x - en), yr=int(yrs[en])))
            free2 = x + 1
        eq = 1.0
        for tr in taken:
            eq *= (1 + tr['f'] * (tr['r'] - tr['cost']))
        runs.append(dict(terminal=float(eq), trades=taken, busy_skips=int(busy)))
    return runs

def summarize_runs(name, runs, cost=0.005):
    terms = np.array([r['terminal'] for r in runs])
    med_i = int(np.argsort(terms)[15]); mrun = runs[med_i]
    tr = mrun['trades']; rs = np.array([t['r'] for t in tr]) if tr else np.array([])
    seg = {}
    for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = []
        for r in runs:
            fac = [1 + t['f'] * (t['r'] - t['cost']) for t in r['trades'] if m(t['yr'])]
            vals.append(float(np.prod(fac)) if fac else np.nan)
        seg[nm] = round(float(np.nanmedian(vals)), 4)
    return dict(rule=name, cost=cost, n_trades_median=int(np.median([len(r['trades']) for r in runs])),
                terminal_median=round(float(np.median(terms)), 4),
                terminal_p10=round(float(np.percentile(terms, 10)), 4),
                terminal_p90=round(float(np.percentile(terms, 90)), 4),
                win_gross=round(float(np.mean(rs > 0)), 3) if len(rs) else None,
                mean_trade_gross=round(float(np.mean(rs)), 4) if len(rs) else None,
                median_trade_gross=round(float(np.median(rs)), 4) if len(rs) else None,
                segments=seg, median_seed_trades=len(tr),
                busy_skips_median_seed=int(mrun['busy_skips']),
                busy_skips_median=int(np.median([r['busy_skips'] for r in runs])))

def random_control(signals, exit_fn, allpool, cost=0.005):
    """TWO-PASS, verbatim from round 28 random_control_full (amendment A)."""
    terms = []
    for sd in range(30):
        rng = np.random.default_rng(1000 + sd)
        tl = []
        free = s
        for en in sorted(signals):
            if en < free or en >= e:
                continue
            idx = [i for i in allpool.get(en, []) if np.isfinite(O[en, i])]
            if not idx:
                continue
            i = int(rng.choice(idx))
            x = exit_fn(en, i)
            if x is None or x <= en:
                continue
            tl.append(dict(en=en, ex=x, i=int(i)))
            free = x + 1
        eq = 1.0
        free2 = s
        for tr in tl:
            if tr['en'] < free2:
                continue
            f = lot_fraction(O[tr['en'], tr['i']])
            if f <= 0:
                continue
            eq *= (1 + f * (float(C[tr['ex'], tr['i']] / O[tr['en'], tr['i']] - 1) - cost))
            free2 = tr['ex'] + 1
        terms.append(eq)
    return dict(terminal_median=round(float(np.median(terms)), 4),
                terminal_p10=round(float(np.percentile(terms, 10)), 4))

def bootstrap_p10(runs, seed=20261211):
    terms = np.array([r['terminal'] for r in runs])
    mrun = runs[int(np.argsort(terms)[15])]
    tr = mrun['trades']
    if not tr:
        return None
    fac = np.array([1 + t['f'] * (t['r'] - t['cost']) for t in tr])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(fac), size=(500, len(fac)))
    vals = np.prod(fac[idx], axis=1)
    return round(float(np.percentile(vals, 10)), 4)

def passes_lines(summ):
    return bool(summ['terminal_median'] > 1.44 and summ['segments']['21-23'] > 1
                and summ['segments']['24-26'] > 1 and summ['terminal_p10'] > 1.0
                and summ['random_increment'] > 0.2
                and (summ['bootstrap_p10_median_seed'] or 0) > 1.0)

# ---- W4 signals, verbatim from round 28 build_signals('W4') ----
sig, allpool = {}, {}
funnel = dict(n_cand=0, n_band=0, buckets=dict(open_missing=0, lt_0905=0,
             band_low_0905_096=0, band_hit=0, band_high_097_1095=0, sealed_ge_1095=0))
cand_days = set()
for t in range(s + 1, e):
    cand = np.where(LU[t - 1] & ~LU[t - 2] & main & valid[t - 1] & ~ISST[t - 1]
                    & (Cf[t - 1] >= 3) & np.isfinite(rp60[t - 1]) & (rp60[t - 1] <= 0.5))[0]
    if len(cand) == 0:
        continue
    funnel['n_cand'] += len(cand)
    cand_days.add(t)
    op = O[t, cand] / Cf[t - 1, cand]
    for j, i in enumerate(cand):
        r = op[j]
        if not np.isfinite(r):
            funnel['buckets']['open_missing'] += 1
        elif r < 0.905:
            funnel['buckets']['lt_0905'] += 1
        elif r < 0.96:
            funnel['buckets']['band_low_0905_096'] += 1
        elif r <= 0.97:
            funnel['buckets']['band_hit'] += 1
        elif r < 1.095:
            funnel['buckets']['band_high_097_1095'] += 1
        else:
            funnel['buckets']['sealed_ge_1095'] += 1
    keep = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keep):
        sig[t] = [int(i) for i in keep]
    U = np.where(main & valid[t - 1] & ~ISST[t - 1] & (Cf[t - 1] >= 3))[0]
    allpool[t] = [int(i) for i in U]
funnel['n_band'] = funnel['buckets']['band_hit']
funnel['n_cand_days'] = len(cand_days)
funnel['band_hit_rate'] = round(funnel['n_band'] / funnel['n_cand'], 4) if funnel['n_cand'] else None
print('FUNNEL:', json.dumps(funnel, ensure_ascii=False), flush=True)
print('SIGNALS: days', len(sig), 'total', sum(len(v) for v in sig.values()), flush=True)

n_sig_total = int(sum(len(v) for v in sig.values()))
n_sig_days = len(sig)
assert n_sig_total == 247, f'signal total mismatch: {n_sig_total} != 247 — STOP'
assert n_sig_days == 186, f'signal days mismatch: {n_sig_days} != 186 — STOP'
print('SIGNAL COUNT REPRODUCTION GATE PASSED (247 / 186)', flush=True)


# ===== 886 extraction (no new parameters; definitions below) =====
# random twin: identical logic/seeds to random_control, additionally keeps trades
def random_runs(signals, exit_fn, allpool, cost=0.005):
    runs=[]
    for sd in range(30):
        rng=np.random.default_rng(1000+sd); tl=[]; free=s
        for en in sorted(signals):
            if en<free or en>=e: continue
            idx=[i for i in allpool.get(en,[]) if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_fn(en,i)
            if x is None or x<=en: continue
            tl.append(dict(en=en,ex=x,i=int(i))); free=x+1
        taken=[]; free2=s; eq=1.0
        for tr in tl:
            if tr['en']<free2: continue
            f=lot_fraction(O[tr['en'],tr['i']])
            if f<=0: continue
            r=float(C[tr['ex'],tr['i']]/O[tr['en'],tr['i']]-1)
            taken.append(dict(en=tr['en'],ex=tr['ex'],i=tr['i'],r=r,f=float(f),cost=float(cost),yr=int(yrs[tr['en']])))
            eq*=(1+f*(r-cost)); free2=tr['ex']+1
        runs.append(dict(terminal=float(eq),trades=taken))
    return runs

def factors(trades): return np.array([1+t['f']*(t['r']-t['cost']) for t in trades])
def maxdd(trades):
    eq=np.cumprod(factors(trades)); eq=np.concatenate([[1.0],eq])
    return float(np.min(eq/np.maximum.accumulate(eq)-1))
def med_p10_p90(vals):
    v=np.array(vals,float); return [round(float(np.median(v)),4),round(float(np.percentile(v,10)),4),round(float(np.percentile(v,90)),4)]
def yearly(runs):
    out={}
    for y in range(2021,2027):
        vals=[]
        for r in runs:
            fac=[1+t['f']*(t['r']-t['cost']) for t in r['trades'] if t['yr']==y]
            vals.append(float(np.prod(fac)) if fac else np.nan)
        out[str(y)]=round(float(np.nanmedian(vals)),4)
    return out
def weekly_series(trades):
    # ISO weeks covering window; cash weeks=0; trade attributed to entry ISO week
    from datetime import date as _d, timedelta as _td
    d0=_d.fromisoformat(days[s]); d1=_d.fromisoformat(days[e])
    mondays=[]; cur=d0-_td(days=d0.weekday())
    while cur<=d1: mondays.append(cur); cur+=_td(days=7)
    idx={m:k for k,m in enumerate(mondays)}
    fac=np.ones(len(mondays)); cnt=np.zeros(len(mondays),int)
    for t in trades:
        dd=_d.fromisoformat(days[t['en']]); m=dd-_td(days=dd.weekday())
        fac[idx[m]]*=1+t['f']*(t['r']-t['cost']); cnt[idx[m]]+=1
    return fac-1, cnt
def tstat(x):
    x=np.array(x,float); return round(float(np.mean(x)/(np.std(x,ddof=1)/np.sqrt(len(x)))),2)

EXP={0.0025:dict(term=5.3617,p10=4.0772,p90=6.6792,seg=[3.1037,1.6952],rc=0.9643,
        wk_t=2.63,wk_mean=0.006279,rwk_t=0.17,diff_t=2.22,diff_mean=0.006009,n_trade_weeks=120),
     0.005:dict(term=3.7996,p10=2.8857,p90=4.7325,seg=[2.6825,1.3892],rc=0.6756,
        wk_t=2.17,wk_mean=0.005143,rwk_t=-0.64,diff_t=2.45,diff_mean=0.006073,n_trade_weeks=120),
     0.01:dict(term=1.9034,p10=1.4421,p90=2.3701,seg=[2.0017,0.9317],rc=0.3303,
        wk_t=1.24,wk_mean=0.00289,rwk_t=-2.35,diff_t=2.46,diff_mean=0.006162,n_trade_weeks=120)}
def stats(x):
    x=np.array(x,float)
    return dict(n=int(len(x)),mean=round(float(np.mean(x)),6),
                std=round(float(np.std(x,ddof=1)),6),t_vs_0=tstat(x))
result={}
for c in (0.0025,0.005,0.01):
    runs=run_single(sig,exit_next_close,cost=c)
    sm=summarize_runs('W4',runs,cost=c)
    rruns=random_runs(sig,exit_next_close,allpool,cost=c)
    rc_med=round(float(np.median([r['terminal'] for r in rruns])),4)
    med_i=int(np.argsort([r['terminal'] for r in runs])[15]); mrun=runs[med_i]
    rmed_i=int(np.argsort([r['terminal'] for r in rruns])[15]); rmrun=rruns[rmed_i]
    wk,cnt=weekly_series(mrun['trades']); rwk,rcnt=weekly_series(rmrun['trades'])
    diff=wk-rwk; exp=EXP[c]
    gate=dict(term=sm['terminal_median']==exp['term'],p10=sm['terminal_p10']==exp['p10'],
              p90=sm['terminal_p90']==exp['p90'],seg21=sm['segments']['21-23']==exp['seg'][0],
              seg24=sm['segments']['24-26']==exp['seg'][1],rc=rc_med==exp['rc'],
              wk_t=tstat(wk)==exp['wk_t'],wk_mean=round(float(np.mean(wk)),6)==exp['wk_mean'],
              rwk_t=tstat(rwk)==exp['rwk_t'],diff_t=tstat(diff)==exp['diff_t'],
              diff_mean=round(float(np.mean(diff)),6)==exp['diff_mean'],
              n_weeks=len(wk)==309,n_trade_weeks=int(np.sum(cnt>0))==exp['n_trade_weeks'])
    print(f"REPRO cost={c}: {json.dumps(gate)}",flush=True)
    assert all(gate.values()), f"REPRODUCTION FAILED cost={c} {gate} — STOP"
    # B caliber masks: strategy trade weeks / random own trade weeks /
    # diff paired on strategy-trade weeks (headline), plus union & intersection sensitivities
    m_strat=cnt>0; m_rand=rcnt>0; m_union=m_strat|m_rand; m_inter=m_strat&m_rand
    entry=dict(cost=c,terminal_median=sm['terminal_median'],terminal_p10=sm['terminal_p10'],
      terminal_p90=sm['terminal_p90'],segments=sm['segments'],random_median=rc_med,
      maxdd_median_p10_p90=med_p10_p90([maxdd(r['trades']) for r in runs]),
      yearly_median_across_seeds=yearly(runs),
      median_seed_index=med_i,median_seed_trades=len(mrun['trades']),
      random_median_seed_index=rmed_i,random_median_seed_trades=len(rmrun['trades']),
      A_cash_weeks_included=dict(strategy=stats(wk),random=stats(rwk),diff_paired=stats(diff)),
      B_trade_weeks_only=dict(
        strategy_on_own_trade_weeks=stats(wk[m_strat]),
        random_on_own_trade_weeks=stats(rwk[m_rand]),
        diff_on_strategy_trade_weeks=stats(diff[m_strat]),
        diff_on_union_trade_weeks=stats(diff[m_union]),
        diff_on_intersection_trade_weeks=stats(diff[m_inter]),
        n_strategy_trade_weeks=int(np.sum(m_strat)),
        n_random_trade_weeks=int(np.sum(m_rand)),
        n_union=int(np.sum(m_union)),n_intersection=int(np.sum(m_inter)),
        n_cash_weeks_strategy=int(np.sum(~m_strat))))
    result[str(c)]=entry
    print(f"893 cost={c}: {json.dumps(entry,ensure_ascii=False)}",flush=True)
print("893 RESULT_JSON:",json.dumps(result,ensure_ascii=False),flush=True)
print("893 DONE reproduction gates (881 terminal + 886 weekly) all passed",flush=True)

# ===== 898: 893现金周189周逐年分布 + 连续空仓最长段 + 同期主板等权对照 =====
# 只描述, 不改参数, trials=0。主口径: 0.5%成本中位种子(893同)的周序列,
# 现金周 = 该周无成交(cnt==0), 共309周中189周。另报三档成本中位种子现金周集合
# 一致性、30种子现金周数范围、以及现金周中有信号但未成交 vs 无信号的拆分。
from datetime import date as _d898, timedelta as _td898
_d0 = _d898.fromisoformat(days[s]); _d1 = _d898.fromisoformat(days[e])
mondays = []; _cur = _d0 - _td898(days=_d0.weekday())
while _cur <= _d1:
    mondays.append(_cur); _cur += _td898(days=7)
assert len(mondays) == 309, len(mondays)
_midx = {m: k for k, m in enumerate(mondays)}

# 主板等权日收益: 当日 valid(收盘有限且|R|<=0.25) 的全部3446只主板股 R 均值
# (含ST、含退市至消失; R为前向填充收盘的close-to-close, 停牌日C缺失被剔除、
# 复牌日收益含停牌期跳空; 无成本)。周收益 = 该ISO周内交易日等权日收益连乘-1。
daily_ew = np.full(T, np.nan); n_valid_day = np.zeros(T, int)
for t in range(s, e + 1):
    m = valid[t]
    n_valid_day[t] = int(np.sum(m))
    daily_ew[t] = float(np.mean(R[t, m])) if np.any(m) else 0.0
ew_week = np.zeros(len(mondays)); ew_ndays = np.zeros(len(mondays), int)
for t in range(s, e + 1):
    dd = _d898.fromisoformat(days[t]); mk = _midx[dd - _td898(days=dd.weekday())]
    ew_week[mk] = (1 + ew_week[mk]) * (1 + daily_ew[t]) - 1
    ew_ndays[mk] += 1

def _med_run(cost):
    runs = run_single(sig, exit_next_close, cost=cost)
    mi = int(np.argsort([r['terminal'] for r in runs])[15])
    return runs, mi, runs[mi]

cash_sets = {}; seed_cash_counts = None; primary = None
for c in (0.0025, 0.005, 0.01):
    runs_c, mi_c, mrun_c = _med_run(c)
    _, cnt_c = weekly_series(mrun_c['trades'])
    cash_sets[str(c)] = set(np.where(cnt_c == 0)[0].tolist())
    if c == 0.005:
        primary = (mi_c, mrun_c, cnt_c)
        seed_cash_counts = []
        for r in runs_c:
            _, cnt_r = weekly_series(r['trades'])
            seed_cash_counts.append(int(np.sum(cnt_r == 0)))
med_i898, mrun898, cnt898 = primary
cash_mask = cnt898 == 0
assert int(np.sum(cash_mask)) == 189 and int(np.sum(~cash_mask)) == 120
# 信号周: 有>=1个信号入场日的周
sig_week_mask = np.zeros(len(mondays), bool)
for en in sig:
    dd = _d898.fromisoformat(days[en]); sig_week_mask[_midx[dd - _td898(days=dd.weekday())]] = True

def _ew_stats(mask):
    x = ew_week[mask]
    return dict(n=int(len(x)), mean=round(float(np.mean(x)), 6),
                median=round(float(np.median(x)), 6),
                cum=round(float(np.prod(1 + x) - 1), 6),
                pos_share=round(float(np.mean(x > 0)), 4)) if len(x) else None

years898 = {}
for y in range(2021, 2027):
    ym = np.array([m.year == y for m in mondays])
    years898[str(y)] = dict(
        weeks=int(np.sum(ym)), cash=int(np.sum(ym & cash_mask)),
        trade=int(np.sum(ym & ~cash_mask)),
        cash_share=round(float(np.mean(cash_mask[ym])), 4),
        cash_ew=_ew_stats(ym & cash_mask), trade_ew=_ew_stats(ym & ~cash_mask),
        all_ew=_ew_stats(ym))
# 连续现金段
streaks = []; i = 0
while i < len(mondays):
    if cash_mask[i]:
        j = i
        while j + 1 < len(mondays) and cash_mask[j + 1]:
            j += 1
        streaks.append(dict(start=str(mondays[i]), end=str(mondays[j]), len=int(j - i + 1),
                            ew_cum=round(float(np.prod(1 + ew_week[i:j + 1]) - 1), 6),
                            ew_mean=round(float(np.mean(ew_week[i:j + 1])), 6)))
        i = j + 1
    else:
        i += 1
streaks_sorted = sorted(streaks, key=lambda z: (-z['len'], z['start']))
hist = {}
for st in streaks:
    hist[str(st['len'])] = hist.get(str(st['len']), 0) + 1
res898 = dict(
    primary_cost=0.005, median_seed_index=med_i898, median_seed_trades=len(mrun898['trades']),
    n_weeks=309, n_cash=189, n_trade=120, cash_share=round(189 / 309, 4),
    week_range=[str(mondays[0]), str(mondays[-1])],
    cash_set_symdiff_vs_primary={k: int(len(v ^ cash_sets['0.005'])) for k, v in cash_sets.items()},
    seed_cash_week_count_30=dict(min=int(min(seed_cash_counts)), max=int(max(seed_cash_counts)),
                                 median=float(np.median(seed_cash_counts))),
    signal_weeks=int(np.sum(sig_week_mask)),
    cash_weeks_with_signal=int(np.sum(cash_mask & sig_week_mask)),
    cash_weeks_no_signal=int(np.sum(cash_mask & ~sig_week_mask)),
    ew_daily_valid_n=dict(min=int(np.min(n_valid_day[s:e + 1])),
                          max=int(np.max(n_valid_day[s:e + 1])),
                          median=float(np.median(n_valid_day[s:e + 1]))),
    ew_all_weeks=_ew_stats(np.ones(len(mondays), bool)),
    ew_cash_weeks=_ew_stats(cash_mask), ew_trade_weeks=_ew_stats(~cash_mask),
    yearly=years898,
    n_cash_streaks=len(streaks), streak_len_hist=hist,
    streak_len_median=float(np.median([st['len'] for st in streaks])),
    top_streaks=streaks_sorted[:8],
    cash_weeks_list=[str(mondays[k]) for k in np.where(cash_mask)[0]])
print('898 RESULT_JSON:', json.dumps(res898, ensure_ascii=False), flush=True)
print('898 yearly (year weeks cash cash_share cash_ew_mean cash_ew_cum trade_ew_mean trade_ew_cum all_ew_cum):', flush=True)
for y, v in years898.items():
    print(f"898Y {y} {v['weeks']} {v['cash']} {v['cash_share']} "
          f"{v['cash_ew']['mean']} {v['cash_ew']['cum']} "
          f"{v['trade_ew']['mean']} {v['trade_ew']['cum']} {v['all_ew']['cum']}", flush=True)
print('898 DONE', flush=True)
