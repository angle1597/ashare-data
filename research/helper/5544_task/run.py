#!/usr/bin/env python3
"""5544 换手与交易次数统计:62/548/632 三池冻结种子成交(30种子)。
引擎逐字复用5540基线(源5536):62=8槽/T+1收盘买/持10日/爆发日(候选>20)不进槽,
548/632=单仓/开盘买/持5日(en..en+4)/1万整手占比f;成本加性扣 r-cost。
断言复现终值中位@0.5% 62=2.7307/548=1.9259/632=1.5274。
口径:年数=窗口交易日/252;年均笔数=每种子成交笔数均值/年数(中位并列)。
年化换手(名义):62每笔占1槽=总资金1/8,单边=年均笔数/8,双边=年均笔数/4
(不计槽位净值漂移;另印实际买入名义额/年/初始资金作对照);
548/632单仓每笔权重=f,单边=mean(Σf)/年数,双边=mean(Σf+f(1+r))/年数,
另印未加权年均笔数(f=1上限)。持有:ex-en间隔与含入场日 ex-en+1 两口径并列
(62名义持10=间隔10,548/632名义持5=含入场5)。
成本拖累log:每种子 log(终值_cost=0)-log(终值_cost),占毛log比=拖累/log(终值_0),
逐种子算后取中位;三档0.25/0.5/1%。formal_pass=0只审计。"""
import bisect, datetime as dt, glob, hashlib, math, pathlib, time
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
ANN = W / "goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
CAP = 10000.0; COSTS = (0.0025, 0.005, 0.01)
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(WORK/'bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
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
for i, s_ in enumerate(syms): code_idx.setdefault(s_[-6:], i)
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days]); jdx = np.arange(N)
s = days.index('2021-01-04'); e = days.index('2026-11-30')
WD = e - s + 1; YEARS = WD / 252.0
CALY = (dt.date(2026,11,30) - dt.date(2021,1,4)).days / 365.25
print(f'v2 T={T} N={N} window {days[s]}..{days[e]} trading_days={WD} years_td={YEARS:.4f} years_cal={CALY:.4f}', flush=True)

def med(x): return float(np.median(x))
def weekly_t(pairs):
    wk = {}
    for en, fac in pairs:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x)))) if len(x) >= 3 and x.std(ddof=1) else float('nan')

def turnover_report(name, seeds):
    """seeds: list of dict(trades=[dict(en,ex,r,f,slot)], term={cost:term}, dd, oneway_sum, twoway_sum)
    f=每笔权重(62=1/8名义,548/632=整手占比);oneway_sum/twoway_sum=全程名义换手合计(相对资金)。"""
    ntr = np.array([len(sd['trades']) for sd in seeds], float)
    holds = np.array([tr['ex']-tr['en'] for sd in seeds for tr in sd['trades']], float)
    terms = {c: np.array([sd['term'][c] for sd in seeds]) for c in (0.0,)+COSTS}
    gross_log = np.log(terms[0.0])
    print(f"{name} TRADES per_seed mean={ntr.mean():.2f} med={med(ntr):.0f} min={ntr.min():.0f} max={ntr.max():.0f} "
          f"per_year_mean={ntr.mean()/YEARS:.2f} per_year_med={med(ntr)/YEARS:.2f}", flush=True)
    ow = np.array([sd['oneway_sum'] for sd in seeds]); tw = np.array([sd['twoway_sum'] for sd in seeds])
    print(f"{name} TURNOVER oneway_total_mean={ow.mean():.4f} oneway_annual_mean={ow.mean()/YEARS:.4f} "
          f"twoway_total_mean={tw.mean():.4f} twoway_annual_mean={tw.mean()/YEARS:.4f} "
          f"mean_f={np.mean([tr['f'] for sd in seeds for tr in sd['trades']]):.4f}", flush=True)
    occ = np.array([sum(tr['ex']-tr['en']+1 for tr in sd['trades']) for sd in seeds], float)
    print(f"{name} HOLD ex-en mean={holds.mean():.4f} med={med(holds):.0f} max={holds.max():.0f} "
          f"incl_entry mean={holds.mean()+1:.4f} defer_share={np.mean(holds>holds.min()):.4f} "
          f"hold_days_per_seed_mean={occ.mean():.1f}", flush=True)
    for c in COSTS:
        drag = gross_log - np.log(terms[c])
        print(f"{name} COST {c:.4f} term_med={med(terms[c]):.4f} drag_log_med={med(drag):.4f} "
              f"drag_log_mean={drag.mean():.4f} drag_share_gross_med={med(drag/gross_log):.4f} "
              f"drag_per_year_med={med(drag)/YEARS:.4f} drag_per_trade_med={med(drag/ntr):.6f}", flush=True)
    print(f"{name} GROSS term0_med={med(terms[0.0]):.4f} gross_log_med={med(gross_log):.4f} "
          f"net05_log_med={med(np.log(terms[0.005])):.4f} p10@05={np.percentile(terms[0.005],10):.4f} "
          f"p90@05={np.percentile(terms[0.005],90):.4f} dd_med@05={med([sd['dd'] for sd in seeds]):.4f}", flush=True)
    # yearly trades + net log contribution (62 slot/8 approx, 548/632 exact; f-weighted log fac)
    for y in range(2021, 2027):
        cn = [sum(1 for tr in sd['trades'] if yrs[tr['en']] == y) for sd in seeds]
        lg = [sum(math.log(1+tr['f']*(tr['r']-0.005)) if tr.get('exact_log') else math.log(1+tr['r']-0.005)/8
                  for tr in sd['trades'] if yrs[tr['en']] == y) for sd in seeds]
        if max(cn): print(f"{name} YEAR {y} trades_per_seed_mean={np.mean(cn):.2f} netlog_contrib_mean={np.mean(lg):+.4f}", flush=True)
    for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        lg = [sum(math.log(1+tr['f']*(tr['r']-0.005)) if tr.get('exact_log') else math.log(1+tr['r']-0.005)/8
                  for tr in sd['trades'] if cond(int(yrs[tr['en']]))) for sd in seeds]
        print(f"{name} SEG {nm} netlog_contrib_med={med(lg):+.4f} exp={math.exp(med(lg)):.4f}", flush=True)
    ms = int(np.argsort(terms[0.005])[15])
    pairs = [(tr['en'], (1+tr['f']*(tr['r']-0.005)) if tr.get('exact_log') else (1+tr['r']-0.005)**(1/8))
             for tr in seeds[ms]['trades']]
    nw, wt = weekly_t(pairs)
    print(f"{name} MEDSEED idx={ms} trades={len(seeds[ms]['trades'])} entry_weeks={nw} weekly_t={wt:.2f} "
          f"entry_range={days[min(tr['en'] for tr in seeds[ms]['trades'])]}..{days[max(tr['en'] for tr in seeds[ms]['trades'])]}", flush=True)
    return med(terms[0.005])

# ================= 62 =================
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
def pct(x, elig):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)
cn = np.array([int(mask[t].sum()) for t in range(s, e)])
print(f'62 FUNNEL cand/day median={np.median(cn):.1f} mean={cn.mean():.2f} burst_days={int((cn>20).sum())}/{len(cn)}', flush=True)
cands62 = {}
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: continue
    ii = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
    if len(ii): cands62[t] = ii
print(f"62 pool={sum(len(v) for v in cands62.values())} entry_days={len(cands62)}", flush=True)
def run62(seed, cost=0.005):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1
                trades.append(dict(en=int(ent[j]), ex=int(t), i=int(i), slot=j, r=float(r),
                                   f=1.0/8, cap_before=float(cap[j])))
                cap[j] *= 1 + r - cost; hold[j] = -1
        if t < e and t in cands62:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands62[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
    opens = [dict(slot=j, en=int(ent[j]), r_mtm=float(P_coarse[e, hold[j]]/P_coarse[ent[j], hold[j]]-1))
             for j in range(K) if hold[j] >= 0]
    return eq, trades, opens
seeds62 = []
for sd in range(30):
    eq, trades, opens = run62(sd)
    term = {}
    for c in (0.0,)+COSTS:
        # frozen terminal: closed trades net of cost; open slots marked to market at e, cost not yet deducted
        term[c] = float(sum((1/8)*np.prod([1+tr['r']-c for tr in trades if tr['slot'] == j])
                            * next((1+o['r_mtm'] for o in opens if o['slot'] == j), 1.0)
                            for j in range(8)))
    assert abs(term[0.005] - eq[-1]) < 1e-9, (term[0.005], eq[-1])
    seeds62.append(dict(trades=trades, term=term, n_open=len(opens),
                        dd=float(np.min(eq/np.maximum.accumulate(eq)-1)),
                        oneway_sum=len(trades)/8, twoway_sum=len(trades)/4))
print(f"62 ACTUAL_NOTIONAL buy_per_year_vs_initial_mean={np.mean([sum(tr['cap_before'] for tr in sd['trades']) for sd in seeds62])/YEARS:.4f} "
      f"sell_per_year_vs_initial_mean={np.mean([sum(tr['cap_before']*(1+tr['r']) for tr in sd['trades']) for sd in seeds62])/YEARS:.4f} "
      f"open_at_end_mean={np.mean([sd['n_open'] for sd in seeds62]):.2f} slot_occupancy_incl={np.mean([sum(tr['ex']-tr['en']+1 for tr in sd['trades']) for sd in seeds62])/(8*WD):.4f}", flush=True)
m62 = turnover_report('C62_burstskip', seeds62)
assert abs(m62 - 2.7307) < 0.00005; print('ASSERT 62 baseline 2.7307 OK', flush=True)

# ================= 548/632 shared =================
_sell = np.isfinite(C) & (R > -0.095)
_next = np.full((T, N), T-1, dtype=np.int32); _nxt = np.full(N, T-1, dtype=np.int32)
for _t in range(T-1, -1, -1):
    _nxt = np.where(_sell[_t], _t, _nxt); _next[_t] = _nxt
def defer(ex):
    ex = np.minimum(_next[np.minimum(ex, T-1), jdx], np.minimum(ex+60, T-1))
    return ex, (ex < T) & np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)
def build_events(sig, hold=5):
    by = {}; sk = dict(no_open=0, st_en=0, lot0=0, exit_void=0, lowprice=0)
    for t in [t for t in range(s, e+1) if sig[t].any()]:
        en = t; ex_tgt = en+hold-1
        if ex_tgt >= T: continue
        sel = np.where(sig[t])[0]
        ex_all, ok = defer(np.full(N, ex_tgt, dtype=np.int32)); lst = []
        for i in sel:
            o = O[en, i]
            if not np.isfinite(o) or o <= 0: sk['no_open'] += 1; continue
            if isST[en, i]: sk['st_en'] += 1; continue
            if Cf[t-1, i] < 3: sk['lowprice'] += 1; continue
            sh = int(CAP//(o*100))*100
            if sh <= 0: sk['lot0'] += 1; continue
            if not ok[i]: sk['exit_void'] += 1; continue
            if o/Cf[t-1, i]-1 >= 0.095: continue  # sealed-open exclusion (5540 by-filter)
            lst.append(dict(en=int(en), ex=int(ex_all[i]), i=int(i), p=float(o),
                            r=float(C[ex_all[i], i]/o-1), yr=int(yrs[t])))
        if lst: by[t] = lst
    return by, sk
def lotf(p):
    sh = int(CAP//(p*100))*100
    return sh*p/CAP if sh > 0 else 0.0
def eval_pool(name, sig, target, target_n):
    by, sk = build_events(sig, 5)
    n = sum(len(v) for v in by.values())
    print(f'{name} pool={n} days={len(by)} skips={sk}', flush=True)
    assert n == target_n, f'{name} pool {n}!={target_n}'
    seeds = []
    for sd in range(30):
        rng = np.random.default_rng(sd); taken = []; free = -1
        for t in sorted(by):
            if t <= free: continue
            tr = dict(by[t][int(rng.integers(len(by[t])))])
            tr['f'] = lotf(tr['p']); tr['exact_log'] = True
            taken.append(tr); free = tr['ex']
        eq = np.ones(e-s+1); cap = 1.0
        for tr in taken:
            f, en, ex, i = tr['f'], tr['en'], tr['ex'], tr['i']
            if ex > en: eq[en-s:ex-s] = cap*(1 + f*(Cf[en:ex, i]/tr['p'] - 1))
            cap *= 1 + f*(tr['r'] - 0.005); eq[ex-s:] = cap
        term = {c: float(np.prod([1+tr['f']*(tr['r']-c) for tr in taken])) for c in (0.0,)+COSTS}
        assert abs(term[0.005] - cap) < 1e-12
        seeds.append(dict(trades=taken, term=term,
                          dd=float(np.min(eq/np.maximum.accumulate(eq)-1)),
                          oneway_sum=sum(tr['f'] for tr in taken),
                          twoway_sum=sum(tr['f'] + tr['f']*(1+tr['r']) for tr in taken)))
    print(f"{name} OCCUPANCY incl={np.mean([sum(tr['ex']-tr['en']+1 for tr in sd['trades']) for sd in seeds])/WD:.4f} "
          f"unweighted_oneway_annual={np.mean([len(sd['trades']) for sd in seeds])/YEARS:.4f}", flush=True)
    m = turnover_report(name, seeds)
    assert abs(m - target) < 0.00005; print(f'ASSERT {name} baseline {target} OK', flush=True)

# ---- 548 signal (verbatim 5540) ----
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
    if c not in last or (dd-last[c]).days > 180: keep.append((c, sd_)); last[c] = dd
inc = np.zeros((T, N), bool)
for code, sd_ in keep:
    bi = bisect.bisect_right(days, sd_)
    if bi >= T or code not in code_idx: continue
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
eval_pool('C548_qturn', sig548 & lowcold, 1.9259, 153)

# ---- 632 signal (verbatim 5540) ----
rows = []
for fpath in sorted(glob.glob(str(ANN/'ann_classified_20??.csv'))):
    rows.append(pd.read_csv(fpath, usecols=['code', 'signal_date', 'category', 'stage', 'title'], dtype={'code': str}))
allr = pd.concat(rows, ignore_index=True)
allr['code'] = allr.code.astype(str).str.zfill(6); allr['signal_date'] = allr.signal_date.astype(str).str[:10]
prior = allr[(allr.category == 'contract') & (allr.title.str.contains('中标', na=False)) &
             (~allr.title.str.contains('终止|取消|候选人|预中标|拟中标', na=False))]
pmap = {}
for c, sd_ in zip(prior.code, prior.signal_date): pmap.setdefault(c, []).append(dt.date.fromisoformat(sd_))
trig = allr[(allr.category == 'increase') & (allr.stage == 'plan') &
            (~allr.title.str.contains('终止|取消', na=False))].sort_values(['code', 'signal_date']).drop_duplicates(['code', 'signal_date'])
seq = []
for _, row in trig.iterrows():
    dd = dt.date.fromisoformat(row.signal_date)
    if any(31 <= (dd-d0).days <= 365 for d0 in pmap.get(row.code, [])): seq.append((row.code, row.signal_date))
keep, last = [], {}
for c, sd_ in seq:
    dd = dt.date.fromisoformat(sd_)
    if c not in last or (dd-last[c]).days > 180: keep.append((c, sd_)); last[c] = dd
pos60b = np.full((T, N), np.nan)
for j0 in range(0, N, 512):
    w = sw(Cf[:, j0:j0+512], 60, axis=0)
    mn = np.nanmin(w, axis=2); mx = np.nanmax(w, axis=2)
    pos60b[59:, j0:j0+512] = np.where(mx > mn, (Cf[59:, j0:j0+512]-mn)/np.where(mx > mn, mx-mn, np.nan), np.nan)
inc = np.zeros((T, N), bool)
for code, sd_ in keep:
    if sd_ not in day_idx or code not in code_idx: continue
    t, i = day_idx[sd_], code_idx[code]
    if t < 61 or not (np.isfinite(pos60b[t-1, i]) and pos60b[t-1, i] <= 0.40 and Cf[t-1, i]/Cf[t-21, i]-1 <= 0): continue
    inc[t, i] = True
sig632 = inc.copy(); sig632[:s] = False; sig632[e+1:] = False
print(f'632 signal={int(sig632.sum())} days={int((sig632.sum(1)>0).sum())}', flush=True)
eval_pool('C632_bidincseq', sig632, 1.5274, 35)
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5544')
