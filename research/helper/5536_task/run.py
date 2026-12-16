#!/usr/bin/env python3
"""5536 涨停封死买不进比例:三候选逐年封死占比与剔除前后篮子终值差审计,不改冻结。
封死=冻结口径(62:luS=入场收盘涨幅>=9.5%且收盘贴最高价0.1%内;
548/632:入场开盘>=前收*1.095)。剔除前=反事实池:封死票强行按入场日
收盘价买入(不可成交、仅对照;548非封死仍开盘价,62本为收盘买);
剔除后=冻结基线,须复现62=2.7307/548=1.9259/632=1.5274@0.5%(assert)。
同30种子重跑冻结引擎(补位+重选),逐年信号/封死/占比+逐年子篮子
(仅当年入场、槽位重置)终值中位@0.5%差。ST入场已剔,9.5%为非ST主板阈;
ST涨停2026-07-06起5%->10%不影响本三池。只审计。
数据偏差说明:三候选冻结于v2宇宙cache_full5_v2+bs_aligned_v2(1500x3446,
2021-01-04..2026-11-30窗,主板PIT isST含退市价>=3);任务提示的9y面板
(cache_full5_9y+bs_aligned_9y,2167x3446)与v2重叠段收盘价有版本漂移
(脚本实测打印),换9y无法逐位复现冻结基线,故终值按冻结v2口径、9y仅作版本核对。
信号/事件构造逐字复用5404 run.py(源3071/548_qturn/632_bidincseq)。
formal_pass=0(约束敏感性审计,不产生过线判定)。"""
import bisect, datetime as dt, glob, hashlib, math, pathlib, time
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
ANN = W / "goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
CAP = 10000.0
TOLS = (0.001, 0.003, 0.005)
COSTS = (0.0025, 0.005, 0.01)

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

assert sha(DATA/'cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605', 'v2 cache SHA STOP'
assert sha(WORK/'bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf', 'v2 bs SHA STOP'
print('SHA GATE PASSED v2', flush=True)

d = np.load(DATA/'cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
bs = np.load(WORK/'bs_aligned_v2.npz', allow_pickle=False)
isST = bs['isST'].astype(bool); ISST = bs['isST'].astype(float)
assert list(bs['days']) == days and list(bs['syms']) == syms
day_idx = {x: i for i, x in enumerate(days)}
code_idx = {}
for i, s_ in enumerate(syms):
    code_idx.setdefault(s_[-6:], i)
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days]); jdx = np.arange(N)
s = days.index('2021-01-04'); e = days.index('2026-11-30')
print(f'v2 T={T} N={N} {days[0]}..{days[-1]} window {days[s]}..{days[e]}', flush=True)

# 9y panel version-drift check (not used for terminal values)
d9 = np.load(DATA/'cache_full5_9y.npz', allow_pickle=False)
days9 = [str(x)[:10] for x in d9['days']]
assert d9['C'].shape == (2167, 3446) and list(d9['syms']) == syms
i0 = days9.index(days[0]); C9 = d9['C'][i0:i0+T].astype(float)
mm = np.isfinite(C) & np.isfinite(C9)
rel = np.abs(C[mm]/C9[mm]-1)
print(f'9y CHECK shape={d9["C"].shape} {days9[0]}..{days9[-1]} syms_equal=1 '
      f'overlap_C_cells={int(mm.sum())} diff_gt0.1pct_frac={float(np.mean(rel>0.001)):.6f} max_rel_diff={float(rel.max()):.4f}', flush=True)
del d9, C9

# one-word board: O=H=L=C (finite) and close return >= 9.5%
oneword = (np.isfinite(O) & np.isfinite(H) & np.isfinite(L) & np.isfinite(C)
           & (np.abs(O-H) <= 1e-9) & (np.abs(H-L) <= 1e-9) & (np.abs(L-C) <= 1e-9)
           & (R >= 0.095))

def weekly_t(trades):
    """trades: list of (en_idx, factor). ISO-week summed log factor t vs 0."""
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    if len(x) < 3 or x.std(ddof=1) == 0:
        return len(x), float('nan')
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

def report_pool(name, label, terms_by_cost, dds, ntr_med, med_trades):
    meds = {}
    for cost in COSTS:
        terms = np.array(terms_by_cost[cost])
        meds[cost] = float(np.median(terms))
    terms = np.array(terms_by_cost[0.005])
    nw, wt = weekly_t(med_trades)
    print(f'{name} {label} med@0.25%={meds[0.0025]:.4f} med@0.5%={meds[0.005]:.4f} med@1%={meds[0.01]:.4f} '
          f'p10@0.5%={np.percentile(terms,10):.4f} p90@0.5%={np.percentile(terms,90):.4f} '
          f'dd_med@0.5%={np.median(dds):.4f} trades_med={ntr_med:.0f} weeks={nw} weekly_t={wt:.2f}', flush=True)
    return meds[0.005]

# ================= 62 爆发日不进槽 (5404/3071 verbatim signal layer) =================
main = np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300:
            continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)
cn = np.array([int(mask[t].sum()) for t in range(s, e)])
print(f'62 FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} burst_days={int((cn>20).sum())}/{len(cn)}', flush=True)

def cand_lists62(tol):
    """tol=None: pre-sealed pool (no luS exclusion); tol=0: frozen baseline (~luS);
    tol>0: baseline minus entry-close return>=9.5%-tol or one-word."""
    out = {}
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20:
            continue
        mm = mask[t-1] & traded[t] & elig[t]
        if tol is not None:
            mm = mm & ~luS[t]
            if tol > 0:
                mm = mm & (R[t] < 0.095-tol) & ~oneword[t]
        ii = np.where(mm)[0]
        if len(ii):
            out[t] = ii
    return out

def pool_count(cands):
    return sum(len(v) for v in cands.values())

def run62(seed, cands, cost):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1
                fac = 1 + r - cost
                cap[j] *= fac; trades.append((int(ent[j]), float(fac))); hold[j] = -1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0:
                v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, trades

pre62 = cand_lists62(None); base62 = cand_lists62(0.0)
n_pre, n_base = pool_count(pre62), pool_count(base62)
ow62 = sum(int(oneword[t, ii].sum()) for t, ii in pre62.items())
print(f'62 POOL pre_sealed={n_pre} baseline={n_base} frozen_luS_excluded={n_pre-n_base} '
      f'({(n_pre-n_base)/n_pre:.2%} of pre) oneword_in_pre={ow62}', flush=True)
med62 = {}
for label, tol in [('counterfactual_pre_sealed_close', None), ('baseline_post_exclusion', 0.0)]:
    cands = pre62 if tol is None else base62
    n = pool_count(cands)
    sealed_pre = n_pre-n_base
    terms_by, dds, ntrs, all_trades = {}, [], [], []
    for cost in COSTS:
        terms = []
        for sd in range(30):
            eq, trades = run62(sd, cands, cost)
            terms.append(eq[-1])
            if cost == 0.005:
                dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
                ntrs.append(len(trades)); all_trades.append(trades)
        terms_by[cost] = terms
    med_seed = int(np.argsort(terms_by[0.005])[15])
    print(f'62 {label} pool={n} sealed_in_pre={sealed_pre} ({sealed_pre/n_pre:.2%} of pre) '
          f'incremental_removed_from_baseline={n_base-n} ({(n_base-n)/n_base:.2%} of baseline)', flush=True)
    med62[label] = report_pool('C62_burstskip', label, terms_by, dds,
                               float(np.median(ntrs)), all_trades[med_seed])
assert abs(med62['baseline_post_exclusion'] - 2.7307) < 0.00005, f"62 baseline replica fail {med62['baseline_post_exclusion']:.4f}"
print('ASSERT 62 baseline 2.7307 OK', flush=True)
print(f"62 DELTA post_minus_pre_counterfactual med {med62['counterfactual_pre_sealed_close']:.4f}->"
      f"{med62['baseline_post_exclusion']:.4f} diff={med62['baseline_post_exclusion']-med62['counterfactual_pre_sealed_close']:+.4f} "
      f"({med62['baseline_post_exclusion']/med62['counterfactual_pre_sealed_close']-1:+.2%})", flush=True)
# yearly sub-baskets: entries restricted to year, slots reset, @0.5% only, 30 seeds
for y in range(2021,2027):
    vals={}
    for lab,pool in [('pre',pre62),('post',base62)]:
        sub={t:ii for t,ii in pool.items() if int(days[t][:4])==y}
        vals[lab]=float(np.median([run62(sd,sub,0.005)[0][-1] for sd in range(30)]))
    print(f"62 YEARBASKET {y} pre_counterfactual_med@0.5%={vals['pre']:.4f} post_med@0.5%={vals['post']:.4f} diff_post-pre={vals['post']-vals['pre']:+.4f} ({vals['post']/vals['pre']-1:+.2%})",flush=True)
yr62 = {}
for t, ii in pre62.items():
    y = int(days[t][:4]); a = yr62.setdefault(y, [0, 0, 0])
    a[0] += len(ii); a[1] += int(luS[t, ii].sum())
    a[2] += int(((R[t, ii] >= 0.095-0.005) | oneword[t, ii]).sum())
print('62 YEARLY pre/frozen_luS/sealed_tol0.5%: ' +
      ' '.join(f'{y}:{a[0]}/{a[1]}/{a[2]}' for y, a in sorted(yr62.items())), flush=True)
for y,a in sorted(yr62.items()):
    print(f'62 YEAR {y} signals_pre={a[0]} sealed={a[1]} sealed_share={a[1]/a[0]:.2%} post={a[0]-a[1]}',flush=True)

# ================= 548 / 632 shared basket engine (frozen, sealed kept flagged) =================
_sell = np.isfinite(C) & (R > -0.095)
_next = np.full((T, N), T-1, dtype=np.int32); _nxt = np.full(N, T-1, dtype=np.int32)
for _t in range(T-1, -1, -1):
    _nxt = np.where(_sell[_t], _t, _nxt); _next[_t] = _nxt
def defer(ex):
    ex = np.minimum(_next[np.minimum(ex, T-1), jdx], np.minimum(ex+60, T-1))
    return ex, (ex < T) & np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)

def build_events_all(sig, hold=5):
    """5404 build_events but sealed events kept with open_ret/oneword flags
    (all other skip reasons identical and in identical order)."""
    by = {}; sk = dict(no_open=0, st_en=0, lot0=0, exit_void=0, lowprice=0)
    for t in [t for t in range(s, e+1) if sig[t].any()]:
        en = t; ex_tgt = en+hold-1
        if ex_tgt >= T:
            continue
        sel = np.where(sig[t])[0]
        ex_all, ok = defer(np.full(N, ex_tgt, dtype=np.int32)); lst = []
        for i in sel:
            o = O[en, i]
            if not np.isfinite(o) or o <= 0:
                sk['no_open'] += 1; continue
            if isST[en, i]:
                sk['st_en'] += 1; continue
            if Cf[t-1, i] < 3:
                sk['lowprice'] += 1; continue
            sh = int(CAP//(o*100))*100
            if sh <= 0:
                sk['lot0'] += 1; continue
            if not ok[i]:
                sk['exit_void'] += 1; continue
            lst.append(dict(en=int(en), ex=int(ex_all[i]), i=int(i), p=float(o),
                            r=float(C[ex_all[i], i]/o-1), yr=int(yrs[t]),
                            open_ret=float(o/Cf[t-1, i]-1), ow=bool(oneword[en, i]), p_close=float(C[en,i]), r_close=float(C[ex_all[i],i]/C[en,i]-1)))
        if lst:
            by[t] = lst
    return by, sk

def filter_pool(by, tol):
    """tol=0: frozen baseline (open_ret<9.5%); tol>0: open_ret<9.5%-tol and not one-word."""
    out = {}
    for t, lst in by.items():
        keep = [tr for tr in lst if tr['open_ret'] < 0.095-tol and not (tol > 0 and tr['ow'])]
        if keep:
            out[t] = keep
    return out

def basket_trades(by, seed):
    rng = np.random.default_rng(seed); taken = []; free = -1
    for t in sorted(by):
        if t <= free:
            continue
        tr = by[t][int(rng.integers(len(by[t])))]
        taken.append(tr); free = tr['ex']
    return taken

def eval_basket(name, by_all, target, target_n):
    n_pre = sum(len(v) for v in by_all.values())
    ow = sum(1 for v in by_all.values() for tr in v if tr['ow'])
    base = filter_pool(by_all, 0.0); n_base = sum(len(v) for v in base.values())
    print(f'{name} POOL pre_sealed={n_pre} days={len(by_all)} baseline={n_base} '
          f'frozen_sealed_excluded={n_pre-n_base} ({(n_pre-n_base)/n_pre:.2%} of pre) oneword_in_pre={ow}', flush=True)
    assert n_base == target_n, f'{name} baseline count {n_base} != {target_n}'
    # counterfactual: non-sealed at frozen open; sealed forced at entry close (NOT executable)
    counter={}
    for t,lst in by_all.items():
        counter[t]=[dict(tr,p=tr['p_close'],r=tr['r_close']) if tr['open_ret']>=0.095 else tr for tr in lst]
    meds = {}
    for label, tol in [('counterfactual_pre_sealed_close', None), ('baseline_post_exclusion', 0.0)]:
        by = counter if tol is None else base
        n = sum(len(v) for v in by.values())
        sealed_pre = n_pre-n_base
        runs = [basket_trades(by, sd) for sd in range(30)]
        terms_by, dds = {}, []
        for cost in COSTS:
            terms = []
            for trades in runs:
                eq = np.ones(e-s+1); cap = 1.0
                for tr in trades:
                    sh = int(CAP//(tr['p']*100))*100
                    f = sh*tr['p']/CAP if sh > 0 else 0.0
                    en, ex, i = tr['en'], tr['ex'], tr['i']
                    if ex > en:
                        eq[en-s:ex-s] = cap*(1 + f*(Cf[en:ex, i]/tr['p'] - 1))
                    cap *= 1 + f*(tr['r'] - cost)
                    eq[ex-s:] = cap
                terms.append(cap)
                if cost == 0.005:
                    dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
            terms_by[cost] = terms
        med_seed = int(np.argsort(terms_by[0.005])[15])
        med_trades = []
        for tr in runs[med_seed]:
            sh = int(CAP//(tr['p']*100))*100
            f = sh*tr['p']/CAP if sh > 0 else 0.0
            med_trades.append((tr['en'], float(1 + f*(tr['r'] - 0.005))))
        print(f'{name} {label} pool={n} days={len(by)} sealed_in_pre={sealed_pre} ({sealed_pre/n_pre:.2%} of pre) '
              f'incremental_removed_from_baseline={n_base-n} ({(n_base-n)/n_base:.2%} of baseline)', flush=True)
        meds[label] = report_pool(name, label, terms_by, dds,
                                  float(np.median([len(r) for r in runs])), med_trades)
        # segments + yearly factor-product medians @0.5%
        for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
            vals = []
            for trades in runs:
                fac = []
                for tr in trades:
                    if not cond(tr['yr']):
                        continue
                    sh = int(CAP//(tr['p']*100))*100
                    f = sh*tr['p']/CAP if sh > 0 else 0.0
                    fac.append(1 + f*(tr['r'] - 0.005))
                vals.append(float(np.prod(fac)) if fac else np.nan)
            print(f"{name} {label} SEG {nm}={float(np.nanmedian(vals)):.4f}", flush=True)
    assert abs(meds['baseline_post_exclusion'] - target) < 0.00005, f"{name} baseline replica fail {meds['baseline_post_exclusion']:.4f} != {target}"
    print(f'ASSERT {name} baseline {target} OK', flush=True)
    print(f"{name} DELTA post_minus_pre_counterfactual med {meds['counterfactual_pre_sealed_close']:.4f}->"
          f"{meds['baseline_post_exclusion']:.4f} diff={meds['baseline_post_exclusion']-meds['counterfactual_pre_sealed_close']:+.4f} "
          f"({meds['baseline_post_exclusion']/meds['counterfactual_pre_sealed_close']-1:+.2%})", flush=True)
    # yearly sub-baskets (entries in year only, slot reset) @0.5%
    for y in range(2021,2027):
        vals={}
        for lab,pool in [('pre',counter),('post',base)]:
            sub={t:[tr for tr in lst if tr['yr']==y] for t,lst in pool.items()}
            sub={t:lst for t,lst in sub.items() if lst}
            if not sub: vals[lab]=float('nan'); continue
            terms=[]
            for sd in range(30):
                cap=1.0
                for tr in basket_trades(sub,sd):
                    sh=int(CAP//(tr['p']*100))*100; f=sh*tr['p']/CAP if sh>0 else 0.0
                    cap*=1+f*(tr['r']-0.005)
                terms.append(cap)
            vals[lab]=float(np.median(terms))
        print(f"{name} YEARBASKET {y} pre_counterfactual_med@0.5%={vals['pre']:.4f} post_med@0.5%={vals['post']:.4f} diff_post-pre={vals['post']-vals['pre']:+.4f} ({vals['post']/vals['pre']-1:+.2%})",flush=True)
    yr = {}
    for v in by_all.values():
        for tr in v:
            a = yr.setdefault(tr['yr'], [0, 0, 0]); a[0] += 1
            a[1] += int(tr['open_ret'] >= 0.095)
            a[2] += int(tr['open_ret'] >= 0.095-0.005 or tr['ow'])
    print(f'{name} YEARLY pre/frozen_sealed/sealed_tol0.5%: ' +
          ' '.join(f'{y}:{a[0]}/{a[1]}/{a[2]}' for y, a in sorted(yr.items())), flush=True)
    for y,a in sorted(yr.items()):
        print(f'{name} YEAR {y} signals_pre={a[0]} sealed={a[1]} sealed_share={a[1]/a[0]:.2%} post={a[0]-a[1]}',flush=True)
    return meds

# ---- 548 signal (verbatim 5404) ----
fin = pd.read_csv(DATA/'fin_bs.csv.gz', dtype={'code': str})
fin = fin.dropna(subset=['epsTTM', 'pubDate', 'statDate'])
fin['statDate'] = pd.to_datetime(fin.statDate); fin['pubDate'] = pd.to_datetime(fin.pubDate)
fin = fin.sort_values(['code', 'statDate', 'pubDate']).drop_duplicates(subset=['code', 'statDate'], keep='first')
fin['eps_prev'] = fin.groupby('code').epsTTM.shift(1)
m = fin[(fin.statDate.dt.month.isin([3, 6, 9])) & (fin.epsTTM > 0) & (fin.eps_prev < 0)]
m = m.sort_values('pubDate').drop_duplicates(subset=['code', 'statDate'], keep='first')
m['code6'] = m.code.str[-6:]; m['pub'] = m.pubDate.dt.strftime('%Y-%m-%d')
allr = m[['code6', 'pub']].rename(columns={'code6': 'code', 'pub': 'signal_date'}).sort_values(['code', 'signal_date'])
keep, last = [], {}
for c, sd_ in zip(allr.code, allr.signal_date):
    dd = dt.date.fromisoformat(sd_)
    if c not in last or (dd-last[c]).days > 180:
        keep.append((c, sd_)); last[c] = dd
inc = np.zeros((T, N), bool)
for code, sd_ in keep:
    bi = bisect.bisect_right(days, sd_)
    if bi >= T or code not in code_idx:
        continue
    inc[bi, code_idx[code]] = True
sig548 = inc.copy(); sig548[:s] = False; sig548[e+1:] = False
pos60 = np.full((T, N), np.nan)
for j0 in range(0, N, 512):
    w = sw(C[:, j0:j0+512], 60, axis=0)
    mn = np.nanmin(w, axis=2); mx = np.nanmax(w, axis=2)
    pos60[59:, j0:j0+512] = np.where(mx > mn, (C[59:, j0:j0+512]-mn)/np.where(mx > mn, mx-mn, np.nan), np.nan)
lowcold = np.zeros((T, N), bool)
lowcold[61:] = (pos60[60:-1] <= 0.40) & (Cf[60:-1]/Cf[40:-21]-1 <= 0)
print(f'548 LOWCOLD {int(sig548.sum())} -> {int((sig548&lowcold).sum())}', flush=True)
sig548 = sig548 & lowcold
by548, sk548 = build_events_all(sig548, 5)
print(f'548 pre_sealed_events={sum(len(v) for v in by548.values())} days={len(by548)} skips={sk548}', flush=True)
eval_basket('C548_qturn', by548, 1.9259, 153)

# ---- 632 signal (verbatim 5404) ----
rows = []
for fpath in sorted(glob.glob(str(ANN/'ann_classified_20??.csv'))):
    rows.append(pd.read_csv(fpath, usecols=['code', 'signal_date', 'category', 'stage', 'title'], dtype={'code': str}))
allr = pd.concat(rows, ignore_index=True)
allr['code'] = allr.code.astype(str).str.zfill(6); allr['signal_date'] = allr.signal_date.astype(str).str[:10]
prior = allr[(allr.category == 'contract') & (allr.title.str.contains('中标', na=False)) &
             (~allr.title.str.contains('终止|取消|候选人|预中标|拟中标', na=False))]
pmap = {}
for c, sd_ in zip(prior.code, prior.signal_date):
    pmap.setdefault(c, []).append(dt.date.fromisoformat(sd_))
trig = allr[(allr.category == 'increase') & (allr.stage == 'plan') &
            (~allr.title.str.contains('终止|取消', na=False))].sort_values(['code', 'signal_date']).drop_duplicates(['code', 'signal_date'])
seq = []
for _, row in trig.iterrows():
    dd = dt.date.fromisoformat(row.signal_date)
    if any(31 <= (dd-d0).days <= 365 for d0 in pmap.get(row.code, [])):
        seq.append((row.code, row.signal_date))
keep, last = [], {}
for c, sd_ in seq:
    dd = dt.date.fromisoformat(sd_)
    if c not in last or (dd-last[c]).days > 180:
        keep.append((c, sd_)); last[c] = dd
pos60b = np.full((T, N), np.nan)
for j0 in range(0, N, 512):
    w = sw(Cf[:, j0:j0+512], 60, axis=0)
    mn = np.nanmin(w, axis=2); mx = np.nanmax(w, axis=2)
    pos60b[59:, j0:j0+512] = np.where(mx > mn, (Cf[59:, j0:j0+512]-mn)/np.where(mx > mn, mx-mn, np.nan), np.nan)
inc = np.zeros((T, N), bool)
for code, sd_ in keep:
    if sd_ not in day_idx or code not in code_idx:
        continue
    t, i = day_idx[sd_], code_idx[code]
    if t < 61 or not (np.isfinite(pos60b[t-1, i]) and pos60b[t-1, i] <= 0.40 and Cf[t-1, i]/Cf[t-21, i]-1 <= 0):
        continue
    inc[t, i] = True
sig632 = inc.copy(); sig632[:s] = False; sig632[e+1:] = False
print(f'632 signal={int(sig632.sum())} days={int((sig632.sum(1)>0).sum())}', flush=True)
by632, sk632 = build_events_all(sig632, 5)
print(f'632 pre_sealed_events={sum(len(v) for v in by632.values())} days={len(by632)} skips={sk632}', flush=True)
eval_basket('C632_bidincseq', by632, 1.5274, 35)

print('ST_NOTE pools exclude ST at entry (62 elig ISST<0.5; 548/632 st_en skip), sealed=9.5% non-ST main-board; ST limit 5%->10% from 2026-07-06 does not affect these pools')
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5536')
