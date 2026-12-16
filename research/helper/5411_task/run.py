#!/usr/bin/env python3
"""5411 熊市段单独收益与最大回撤:62爆发日不进槽/548/632 + 主板等权对照,只审计。
段:2022全年(2022-01-01..2022-12-31内交易日)、2024Q1(2024-01-01..2024-03-31内交易日)。
口径:入场日落段内才计;段首净值重置为1、空仓重启(62八槽空、548/632顺序篮子free重置);
终值=段内入场交易全部按冻结离场完成后的复利中位(30种子,@0.5%往返成本,离场可溢出段外数日);
最大回撤=段内逐日盯市净值[a,b]的最大回撤中位(段末未平仓按市价盯市,另报段末盯市净值中位);
事件数:62=段内候选实例/候选日+成交中位,548/632=段内可买事件/事件日+成交中位。
等权对照照5217/5222:主板前缀、含退市、当日traded、|单日|>25%剔除当日成分,每日等权再平衡;
报毛终值/毛回撤,及漂移换手成本模型@0.5%净终值(与策略净口径对照的敏感性,暴露仍不同)。
信号/事件构造逐字复用5404 run.py(源3071/548_qturn_lowcold/632_bidincseq_lowcold),不改冻结不调参。
基线断言:全期2021-01-04..2026-11-30须复现62=2.7307/548=1.9259/632=1.5274。
formal_pass=0(熊市段审计,不产生过线判定)。"""
import bisect, datetime as dt, glob, hashlib, pathlib, time
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
ANN = W / "goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
CAP = 10000.0; COST = 0.005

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

SEGS = []
for nm, d0, d1 in (('2022', '2022-01-01', '2022-12-31'), ('2024Q1', '2024-01-01', '2024-03-31')):
    a = next(i for i, x in enumerate(days) if x >= d0)
    b = max(i for i, x in enumerate(days) if x <= d1)
    SEGS.append((nm, a, b))
    print(f'SEG {nm} {days[a]}..{days[b]} ndays={b-a+1}', flush=True)

def dd_of(eq):
    eq = np.asarray(eq, float)
    return float(np.min(eq/np.maximum.accumulate(eq)-1))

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

def cand_lists62():
    out = {}
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20:
            continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii):
            out[t] = ii
    return out

cand62 = cand_lists62()

def run62_range(seed, a, b):
    """段[a,b]入场、段首空仓重置;离场延至全部平仓(上限b+60/e);返回(终值,段内DD,段末盯市,成交数,最后离场日)。"""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    end = min(e, b+60); eq = np.zeros(b-a+1); ntr = 0; last_ex = a
    for t in range(a, end+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1
                cap[j] *= (1 + r - COST); hold[j] = -1; ntr += 1; last_ex = max(last_ex, t)
        if a <= t <= b and t < e and t in cand62:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cand62[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        if t <= b:
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0:
                    v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
            eq[t-a] = v.sum()
    # 终值:已平仓cap+未平仓按end日盯市(全期基线与5404 eq[-1]同口径;熊市段end=b+60一般全平)
    term = 0.0
    for j in range(K):
        term += cap[j] * (P_coarse[end, hold[j]]/P_coarse[ent[j], hold[j]] if hold[j] >= 0 else 1.0)
    return float(term), dd_of(eq), float(eq[-1]), ntr, last_ex

# 全期基线(段口径退化为全窗:入场s..e-1与5404一致)
terms = [run62_range(sd, s, e-1)[0] for sd in range(30)]
med62 = float(np.median(terms))
print(f'C62_burstskip FULL med={med62:.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f}', flush=True)
assert abs(med62 - 2.7307) < 0.00005, f'62 baseline replica fail {med62:.4f} != 2.7307'
print('ASSERT 62 baseline 2.7307 OK', flush=True)

# ================= 548 / 632 shared basket engine (5404 frozen) =================
_sell = np.isfinite(C) & (R > -0.095)
_next = np.full((T, N), T-1, dtype=np.int32); _nxt = np.full(N, T-1, dtype=np.int32)
for _t in range(T-1, -1, -1):
    _nxt = np.where(_sell[_t], _t, _nxt); _next[_t] = _nxt
def defer(ex):
    ex = np.minimum(_next[np.minimum(ex, T-1), jdx], np.minimum(ex+60, T-1))
    return ex, (ex < T) & np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)

def build_events(sig, hold=5):
    by = {}; sk = dict(no_open=0, st_en=0, sealed=0, lot0=0, exit_void=0, lowprice=0)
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
            if o >= 1.095*Cf[t-1, i]:
                sk['sealed'] += 1; continue
            sh = int(CAP//(o*100))*100
            if sh <= 0:
                sk['lot0'] += 1; continue
            if not ok[i]:
                sk['exit_void'] += 1; continue
            lst.append(dict(en=int(en), ex=int(ex_all[i]), i=int(i), p=float(o),
                            r=float(C[ex_all[i], i]/o-1), yr=int(yrs[t])))
        if lst:
            by[t] = lst
    return by, sk

def basket_trades(by, seed):
    rng = np.random.default_rng(seed); taken = []; free = -1
    for t in sorted(by):
        if t <= free:
            continue
        tr = by[t][int(rng.integers(len(by[t])))]
        taken.append(tr); free = tr['ex']
    return taken

def basket_range(by, a, b):
    """段内事件、段首重置顺序篮子;返回30种子(终值,段内DD,段末盯市,成交数,最后离场日)。"""
    by_seg = {t: v for t, v in by.items() if a <= t <= b}
    out = []
    for sd in range(30):
        trades = basket_trades(by_seg, sd)
        eq = np.ones(b-a+1); cap = 1.0; last_ex = a
        for tr in trades:
            sh = int(CAP//(tr['p']*100))*100
            f = sh*tr['p']/CAP if sh > 0 else 0.0
            en, ex, i = tr['en'], tr['ex'], tr['i']
            hi = min(ex, b+1)
            if hi > en:
                eq[en-a:hi-a] = cap*(1 + f*(Cf[en:hi, i]/tr['p'] - 1))
            cap *= 1 + f*(tr['r'] - COST)
            if ex <= b:
                eq[ex-a:] = cap
            last_ex = max(last_ex, ex)
        out.append((float(cap), dd_of(eq), float(eq[-1]), len(trades), last_ex))
    return by_seg, out

def basket_full_assert(name, by, target):
    _, out = basket_range(by, s, e)
    terms = [x[0] for x in out]; med = float(np.median(terms))
    print(f'{name} FULL med={med:.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} '
          f'trades_med={np.median([x[3] for x in out]):.0f}', flush=True)
    assert abs(med - target) < 0.00005, f'{name} baseline replica fail {med:.4f} != {target}'
    print(f'ASSERT {name} baseline {target} OK events={sum(len(v) for v in by.values())} days={len(by)}', flush=True)

# ---- 548 signal (verbatim) ----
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
by548, sk548 = build_events(sig548, 5)
print(f'548 buyable={sum(len(v) for v in by548.values())} days={len(by548)} skips={sk548}', flush=True)
basket_full_assert('C548_qturn', by548, 1.9259)

# ---- 632 signal (verbatim) ----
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
by632, sk632 = build_events(sig632, 5)
print(f'632 buyable={sum(len(v) for v in by632.values())} days={len(by632)} skips={sk632}', flush=True)
basket_full_assert('C632_bidincseq', by632, 1.5274)

# ================= 等权对照 (5217/5222 口径) =================
mask_ew = main & traded & ~bad
def ew_seg(a, b):
    vals, tos, ns = [], [], []
    for t in range(a, b+1):
        idx = np.where(mask_ew[t])[0]; ns.append(len(idx))
        if len(idx) == 0:
            vals.append(0.0); tos.append(0.0); continue
        r = Rc[t, idx]; vals.append(float(r.mean()))
        tos.append(float(0.5*np.abs(1/len(idx) - (1/len(idx))*(1+r)/(1+r.mean())).sum()))
    vals = np.array(vals); tos = np.array(tos)
    nav = np.cumprod(1+vals)
    nav_net = np.cumprod((1+vals)*(1-COST*tos))
    return dict(gross=float(nav[-1]), dd=dd_of(np.concatenate([[1.0], nav])),
                net05=float(nav_net[-1]), dd_net=dd_of(np.concatenate([[1.0], nav_net])),
                avgN=float(np.mean(ns)), driftTO=float(tos.mean()))

# ================= 熊市段 =================
for nm, a, b in SEGS:
    ew = ew_seg(a, b)
    print(f'EW {nm} {days[a]}..{days[b]} ndays={b-a+1} avgN={ew["avgN"]:.0f} gross={ew["gross"]:.4f} '
          f'dd={ew["dd"]:.4f} net05_drift={ew["net05"]:.4f} dd_net={ew["dd_net"]:.4f} driftTO_day={ew["driftTO"]:.5f}', flush=True)
    # 62
    cand_seg = {t: v for t, v in cand62.items() if a <= t <= b}
    out = [run62_range(sd, a, b) for sd in range(30)]
    terms = [x[0] for x in out]
    print(f'C62_burstskip {nm} events_cand={sum(len(v) for v in cand_seg.values())} cand_days={len(cand_seg)} '
          f'trades_med={np.median([x[3] for x in out]):.0f} med@0.5%={np.median(terms):.4f} '
          f'p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} '
          f'dd_med={np.median([x[1] for x in out]):.4f} nav_seg_end_med={np.median([x[2] for x in out]):.4f} '
          f'last_exit_max={days[max(x[4] for x in out)]} ratio_vs_EWgross={np.median(terms)/ew["gross"]:.4f}', flush=True)
    # 548 / 632
    for name, by in (('C548_qturn', by548), ('C632_bidincseq', by632)):
        by_seg, out = basket_range(by, a, b)
        terms = [x[0] for x in out]
        print(f'{name} {nm} events_buyable={sum(len(v) for v in by_seg.values())} event_days={len(by_seg)} '
              f'trades_med={np.median([x[3] for x in out]):.0f} med@0.5%={np.median(terms):.4f} '
              f'p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} '
              f'dd_med={np.median([x[1] for x in out]):.4f} nav_seg_end_med={np.median([x[2] for x in out]):.4f} '
              f'last_exit_max={days[max(x[4] for x in out)]} ratio_vs_EWgross={np.median(terms)/ew["gross"]:.4f}', flush=True)

print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5411')
