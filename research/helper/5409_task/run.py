#!/usr/bin/env python3
"""5409 按月份季节性拆分:62/548/632(+W4附带)入场自然月1-12事件净收益@0.5%审计,不改冻结/不立过滤。
事件层定义见文末季节性段;信号/事件构造与基线断言逐字复用5404(其源头3071/548/632/5402)。
以下为5404引擎口径原文:已冻结候选62(爆发日不进槽)/548/632 + W4(可得)审计,不改冻结。
滑点口径:单边s,入场成交价=信号价*(1+s),离场成交价=信号价*(1-s),两边都计;
每笔净收益 r_slip=(1+r)*(1-s)/(1+s)-1,再按冻结口径扣0.5%往返成本
(单票篮子因子1+f*(r_slip-0.005),f按滑点后入场价100股取整重算;62为8槽cap*(1+r_slip-0.005))。
s in {0,0.3%,0.5%,1%};s=0须复现冻结基线62=2.7307/548=1.9259/632=1.5274(assert)。
数据:62/548/632冻结于v2宇宙cache_full5_v2+bs_aligned_v2(1500x3446,2021-01-04..2026-11-30,
主板PIT isST含退市价>=3);W4冻结于9y cache_full5_9y+bs_aligned_9y(2167x3446),窗口同上对齐。
信号/事件构造逐字复用3071 run.py / 548_qturn_lowcold.py / 632_bidincseq_lowcold.py / 5402 run.py。
最大回撤:逐日盯市净值(持仓按入场滑点价计成本、市价盯市,离场滑点在卖出日计入),30种子中位。
formal_pass=0(本项为季节性审计,不产生过线判定)。"""
import bisect, datetime as dt, glob, hashlib, math, pathlib, time
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
ANN = W / "goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
CAP = 10000.0; COST = 0.005
TIERS = (0.0,)  # 5409: baseline only (cost 0.5% inside engine)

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

def r_slip(r, sl):
    return (1.0 + r) * (1.0 - sl) / (1.0 + sl) - 1.0

def summ(name, terms_by_tier, dds_by_tier, ntr_med):
    out = {}
    for sl in TIERS:
        terms = np.array(terms_by_tier[sl]); dds = np.array(dds_by_tier[sl])
        out[sl] = dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                       p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)))
        print(f'{name} slip={sl:.3%} med={out[sl]["med"]:.4f} p10={out[sl]["p10"]:.4f} '
              f'p90={out[sl]["p90"]:.4f} dd_med={out[sl]["dd"]:.4f} trades_med={ntr_med:.0f}', flush=True)
    meds = [out[sl]['med'] for sl in TIERS]
    assert all(meds[i] >= meds[i+1] for i in range(len(meds)-1)), f'{name} slip monotonicity fail'
    for thr in (1.44, 1.0):
        cross = 'not_crossed_in_[0,1%]'
        if meds[0] <= thr:
            cross = 'already_below_at_baseline'
        else:
            for i in range(len(meds)-1):
                if meds[i] > thr >= meds[i+1]:
                    f = (math.log(meds[i]) - math.log(thr)) / (math.log(meds[i]) - math.log(meds[i+1]))
                    cross = f'{TIERS[i] + f*(TIERS[i+1]-TIERS[i]):.3%} (log-linear interp between tiers)'
                    break
        print(f'{name} critical_slip med_cross_{thr}: {cross}', flush=True)
    return out

# ================= 62 爆发日不进槽 (3071 verbatim signal layer) =================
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

def cand_lists62(skip_burst=True):
    out = {}
    for t in range(s, e):
        if skip_burst and int(mask[t-1].sum()) > 20:
            continue
        mm = mask[t-1] & traded[t] & elig[t] & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii):
            out[t] = ii
    return out

def run62(seed, sl, cands):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); ntr = 0
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1
                cap[j] *= (1 + r_slip(r, sl) - COST); hold[j] = -1; ntr += 1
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
                v[j] = cap[j] * P_coarse[t, hold[j]] / (P_coarse[ent[j], hold[j]] * (1+sl))
        eq[t-s] = v.sum()
    return eq, ntr

cand62 = cand_lists62()
terms62, dds62, ntr62 = {}, {}, []
for sl in TIERS:
    terms, dds = [], []
    for sd in range(30):
        eq, ntr = run62(sd, sl, cand62)
        terms.append(eq[-1]); dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
        if sl == 0.0:
            ntr62.append(ntr)
    terms62[sl], dds62[sl] = terms, dds
res62 = summ('C62_burstskip', terms62, dds62, float(np.median(ntr62)))
assert abs(res62[0.0]['med'] - 2.7307) < 0.00005, f"62 baseline replica fail {res62[0.0]['med']:.4f} != 2.7307"
print('ASSERT 62 baseline 2.7307 OK', flush=True)

# ================= 548 / 632 shared basket engine (frozen) =================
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

def eval_basket(name, by, target):
    runs = [basket_trades(by, sd) for sd in range(30)]
    ntr_med = float(np.median([len(r) for r in runs]))
    terms_by, dds_by = {}, {}
    for sl in TIERS:
        terms, dds = [], []
        for trades in runs:
            eq = np.ones(e-s+1); cap = 1.0
            for tr in trades:
                p_s = tr['p']*(1+sl)
                sh = int(CAP//(p_s*100))*100
                f = sh*p_s/CAP if sh > 0 else 0.0
                en, ex, i = tr['en'], tr['ex'], tr['i']
                if ex > en:
                    eq[en-s:ex-s] = cap*(1 + f*(Cf[en:ex, i]/p_s - 1))
                cap *= 1 + f*(r_slip(tr['r'], sl) - COST)
                eq[ex-s:] = cap
            terms.append(cap); dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
        terms_by[sl], dds_by[sl] = terms, dds
    res = summ(name, terms_by, dds_by, ntr_med)
    assert abs(res[0.0]['med'] - target) < 0.00005, f"{name} baseline replica fail {res[0.0]['med']:.4f} != {target}"
    print(f'ASSERT {name} baseline {target} OK events={sum(len(v) for v in by.values())} days={len(by)}', flush=True)
    # segments by entry year (trade-factor product, 548 seg() style) at each tier
    for sl in TIERS:
        segv = {}
        for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
            vals = []
            for trades in runs:
                fac = []
                for tr in trades:
                    if not cond(tr['yr']):
                        continue
                    p_s = tr['p']*(1+sl); sh = int(CAP//(p_s*100))*100
                    f = sh*p_s/CAP if sh > 0 else 0.0
                    fac.append(1 + f*(r_slip(tr['r'], sl) - COST))
                vals.append(float(np.prod(fac)) if fac else np.nan)
            segv[nm] = float(np.nanmedian(vals))
        print(f"{name} SEG slip={sl:.3%} 21-23={segv['21-23']:.4f} 24-26={segv['24-26']:.4f}", flush=True)
    return res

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
res548 = eval_basket('C548_qturn', by548, 1.9259)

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
res632 = eval_basket('C632_bidincseq', by632, 1.5274)

# ================= W4 (5402 engine, 9y, window aligned 2021-01-04..2026-11-30) =================
d9 = np.load(DATA/'cache_full5_9y.npz', allow_pickle=False)
O9, C9, H9, L9, V9 = (d9[k].astype(float) for k in 'OCHLV')
days9 = [str(x)[:10] for x in d9['days']]; syms9 = [str(x) for x in d9['syms']]
T9, N9 = C9.shape; assert (T9, N9) == (2167, 3446), (T9, N9)
b9 = np.load(WORK/'bs_aligned_9y.npz', allow_pickle=False)
ISST9 = b9['isST'].astype(bool)
assert list(b9['days']) == days9 and list(b9['syms']) == syms9
Cf9 = C9.copy()
for t in range(1, T9):
    mm = ~np.isfinite(Cf9[t]); Cf9[t, mm] = Cf9[t-1, mm]
R9 = np.zeros_like(C9); R9[1:] = Cf9[1:]/Cf9[:-1]-1; R9[~np.isfinite(R9)] = 0; R9[0] = 0
valid9 = np.isfinite(C9) & (np.abs(R9) <= 0.25)
LU9 = valid9 & (R9 >= 0.095)
H60 = np.full_like(C9, np.nan); L60 = np.full_like(C9, np.nan)
for t in range(60, T9):
    H60[t] = np.nanmax(H9[t-59:t+1], axis=0); L60[t] = np.nanmin(L9[t-59:t+1], axis=0)
with np.errstate(invalid='ignore', divide='ignore'):
    rp60 = (Cf9 - L60) / (H60 - L60)
sigW = {}
for t in range(2, T9):
    cand = np.where(LU9[t-1] & ~LU9[t-2] & valid9[t-1] & ~ISST9[t-1]
                    & (Cf9[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(cand) == 0:
        continue
    op = O9[t, cand] / Cf9[t-1, cand]
    keepw = cand[(op >= 0.96) & (op <= 0.97)]
    if len(keepw):
        sigW[t] = [int(i) for i in keepw]
print(f'W4 signals total 9y={sum(len(v) for v in sigW.values())} days={len(sigW)} data {days9[0]}..{days9[-1]}', flush=True)
t0w = next(i for i, x in enumerate(days9) if x >= '2021-01-04')
t1w = next(i for i, x in enumerate(days9) if x >= '2026-12-01')
def exit_day9(en, i):
    x = en + 1
    while x < T9 and (not np.isfinite(C9[x, i]) or (valid9[x, i] and R9[x, i] <= -0.095)):
        x += 1
    return x if x < T9 and np.isfinite(C9[x, i]) else None
runsW = []
for sd in range(30):
    rng = np.random.default_rng(sd); free = t0w; trades = []
    for en in sorted(t for t in sigW if t0w <= t < t1w):
        if en < free:
            continue
        idx = [i for i in sigW[en] if np.isfinite(O9[en, i])]
        if not idx:
            continue
        i = int(rng.choice(idx)); x = exit_day9(en, i)
        if x is None or x <= en:
            continue
        p = float(O9[en, i])
        if int(CAP//(p*100))*100 <= 0:
            continue
        trades.append(dict(en=int(en), ex=int(x), i=int(i), p=p,
                           r=float(C9[x, i]/p-1), yr=int(days9[en][:4])))
        free = x + 1
    runsW.append(trades)
print(f'W4 window {days9[t0w]}..entry<{days9[t1w]} signals={sum(len(v) for t, v in sigW.items() if t0w <= t < t1w)} '
      f'trades_med={int(np.median([len(r) for r in runsW]))}', flush=True)
termsW, ddsW = {}, {}
for sl in TIERS:
    terms, dds = [], []
    for trades in runsW:
        eq = np.ones(t1w-t0w); cap = 1.0
        for tr in trades:
            p_s = tr['p']*(1+sl); sh = int(CAP//(p_s*100))*100
            f = sh*p_s/CAP if sh > 0 else 0.0
            en, ex, i = tr['en'], tr['ex'], tr['i']
            ex_c = min(ex, t1w-1)
            if ex_c > en:
                eq[en-t0w:ex_c-t0w] = cap*(1 + f*(Cf9[en:ex_c, i]/p_s - 1))
            cap *= 1 + f*(r_slip(tr['r'], sl) - COST)
            if ex-t0w < len(eq):
                eq[ex-t0w:] = cap
        terms.append(cap); dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    termsW[sl], ddsW[sl] = terms, dds
resW = summ('W4', termsW, ddsW, float(np.median([len(r) for r in runsW])))
for sl in TIERS:
    segv = {}
    for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = []
        for trades in runsW:
            fac = []
            for tr in trades:
                if not cond(tr['yr']):
                    continue
                p_s = tr['p']*(1+sl); sh = int(CAP//(p_s*100))*100
                f = sh*p_s/CAP if sh > 0 else 0.0
                fac.append(1 + f*(r_slip(tr['r'], sl) - COST))
            vals.append(float(np.prod(fac)) if fac else np.nan)
        segv[nm] = float(np.nanmedian(vals))
    print(f"W4 SEG slip={sl:.3%} 21-23={segv['21-23']:.4f} 24-26={segv['24-26']:.4f}", flush=True)


# ================= 5409 季节性:入场自然月事件净收益@0.5% =================
# 事件层定义(审计口径,非组合):净收益 = 毛收益 r - 0.005(往返成本0.5%),不乘100股取整比例f、
# 不做槽位/单票串行筛选;对象为全部可买信号事件:
#  62: cand62全部候选(爆发日不进槽已剔),入场t收盘价比(P_coarse),离场t+10起首个成交非跌停日(至e强制);
#  548/632: build_events全部buyable事件,入场en开盘/离场ex收盘(顺延已含);
#  W4: 窗口内全部信号(开盘带已含,剔lot0/无离场),入场开盘/离场en+1起首个可卖收盘。
# t为事件层单样本t(对0);事件重叠持有/同日多事件/跨年同月共享行情regime,非独立,t与ANOVA p均偏乐观(反保守)。
from scipy import stats as _st
ev62 = []
for t in sorted(cand62):
    for i in cand62[t]:
        x = min(t + 10, e)  # mirror run62 forced exit at e
        while x < e and not (traded[x, i] and not dnS[x, i]):
            x += 1
        r = P_coarse[x, i] / P_coarse[t, i] - 1
        ev62.append((days[t], float(r - COST)))
def ev_basket(by):
    return [(days[tr['en']], float(tr['r'] - COST)) for t in sorted(by) for tr in by[t]]
ev548, ev632 = ev_basket(by548), ev_basket(by632)
evW, w4_lot0, w4_noexit = [], 0, 0
for en in sorted(t for t in sigW if t0w <= t < t1w):
    for i in sigW[en]:
        if not np.isfinite(O9[en, i]):
            continue
        x = exit_day9(en, i)
        if x is None or x <= en:
            w4_noexit += 1; continue
        p = float(O9[en, i])
        if int(CAP // (p * 100)) * 100 <= 0:
            w4_lot0 += 1; continue
        evW.append((days9[en], float(C9[x, i] / p - 1 - COST)))
print(f'EVENTS 62={len(ev62)} 548={len(ev548)} 632={len(ev632)} W4={len(evW)} (W4 lot0_skip={w4_lot0} noexit_skip={w4_noexit})', flush=True)

def tstat(a):
    a = np.asarray(a, float); n = len(a)
    if n < 2:
        return float(a.mean()) if n else float('nan'), float(np.median(a)) if n else float('nan'), float('nan'), float('nan')
    sd = a.std(ddof=1); t = a.mean() / (sd / math.sqrt(n)) if sd > 0 else float('nan')
    p = 2 * _st.t.sf(abs(t), n - 1) if np.isfinite(t) else float('nan')
    return float(a.mean()), float(np.median(a)), float(t), float(p)

for name, ev in (('C62_burstskip', ev62), ('C548_qturn', ev548), ('C632_bidincseq', ev632), ('W4', evW)):
    months = {m: [r for d, r in ev if int(d[5:7]) == m] for m in range(1, 13)}
    ym = {}
    for d, r in ev:
        ym.setdefault(d[:7], []).append(r)
    ym_mean = {m: [float(np.mean(v)) for k, v in sorted(ym.items()) if int(k[5:7]) == m] for m in range(1, 13)}
    allr = [r for _, r in ev]; mu, med, t_all, p_all = tstat(allr)
    print(f'SEASON {name} ALL n={len(allr)} mean={mu:.4%} med={med:.4%} t={t_all:.2f} p={p_all:.4g} '
          f'entry {min(d for d, _ in ev)}..{max(d for d, _ in ev)} yearmonths={len(ym)}', flush=True)
    print(f'SEASON {name} month n mean med t p p_bonf12 ym_n ym_t', flush=True)
    surv12, surv48 = [], []
    for m in range(1, 13):
        a = months[m]; mu, med, t, p = tstat(a)
        _, _, t_ym, _ = tstat(ym_mean[m])
        pb = min(1.0, 12 * p) if np.isfinite(p) else float('nan')
        if np.isfinite(pb) and pb < 0.05:
            surv12.append(m)
        if np.isfinite(p) and min(1.0, 48 * p) < 0.05:
            surv48.append(m)
        print(f'SEASON {name} m{m:02d} n={len(a)} mean={mu:.4%} med={med:.4%} t={t:.2f} p={p:.4g} '
              f'p_bonf12={pb:.4g} ym_n={len(ym_mean[m])} ym_t={t_ym:.2f}', flush=True)
    groups = [np.array(months[m]) for m in range(1, 13) if len(months[m]) >= 2]
    F, pF = _st.f_oneway(*groups)
    # Kruskal-Wallis as distribution-free cross-check (same independence caveat)
    H, pH = _st.kruskal(*groups)
    means = {m: float(np.mean(months[m])) for m in range(1, 13) if months[m]}
    best = max(means, key=means.get); worst = min(means, key=means.get)
    yg = [np.array(ym_mean[m]) for m in range(1, 13) if len(ym_mean[m]) >= 2]
    Fy, pFy = _st.f_oneway(*yg) if len(yg) >= 2 else (float('nan'), float('nan'))
    print(f'SEASON {name} YM_ANOVA F={Fy:.3f} p={pFy:.4g} ym_groups={len(yg)} ym_obs={sum(len(g) for g in yg)}', flush=True)
    print(f'SEASON {name} ANOVA F={F:.3f} p={pF:.4g} KW H={H:.2f} p={pH:.4g} '
          f'best_m{best:02d}={means[best]:.4%} worst_m{worst:02d}={means[worst]:.4%} spread={means[best]-means[worst]:.4%} '
          f'bonf12_survivors={surv12} bonf48_survivors={surv48}', flush=True)
    seg = {}
    for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        a = [r for d, r in ev if cond(int(d[:4]))]
        mu, med, t, p = tstat(a); seg[nm] = (len(a), mu, med, t)
    print(f"SEASON {name} SEG21-23 n={seg['21-23'][0]} mean={seg['21-23'][1]:.4%} med={seg['21-23'][2]:.4%} t={seg['21-23'][3]:.2f} "
          f"SEG24-26 n={seg['24-26'][0]} mean={seg['24-26'][1]:.4%} med={seg['24-26'][2]:.4%} t={seg['24-26'][3]:.2f}", flush=True)
    yr = {}
    for d, r in ev:
        yr.setdefault(int(d[:4]), []).append(r)
    print(f"SEASON {name} YEAR " + ' '.join(f"{y}:n{len(v)}/{np.mean(v):.2%}" for y, v in sorted(yr.items())), flush=True)
print('NOTE t/ANOVA/KW assume independence; overlapping holds, same-day clusters and cross-year same-month regime sharing violate it -> p anti-conservative. Audit only, no month filter.', flush=True)

print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5409')
