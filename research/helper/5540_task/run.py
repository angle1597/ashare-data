#!/usr/bin/env python3
"""5540 >=3元价格过滤有无对照及边界3.0~3.5元分段:三池62/548/632(题目未指明,三池都做)。
基线=冻结(须复现62=2.7307/548=1.9259/632=1.5274@0.5%,assert);
去过滤版:62从elig删Cf>=3(百分位宇宙/mask/爆发日随之重算,字面去过滤),
548/632删build的Cf[t-1]<3剔除;三池均保留PIT isST剔除与封死剔除
(62 luS入场收盘涨>=9.5%贴高;548/632入场开盘>=前收*1.095)。
分段按入场价:62入场收盘Cf[t],548/632入场开盘O[t];<3 / 3.0-3.5 / >=3.5。
事件净@0.5%:62=r-0.005(槽内),548/632=f*(r-0.005)(f=1万整手占比,可执行口径)。
篮子贡献=30种子平均按段Σlog因子(548/632精确;62槽权1/8近似对数贡献)。
信号/引擎逐字复用5536 run.py(源5404/3071/548_qturn/632_bidincseq),v2冻结宇宙。
formal_pass=0(只审计,不改冻结,不立过滤)。"""
import bisect, datetime as dt, glob, hashlib, math, pathlib, time
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
ANN = W / "goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
CAP = 10000.0; COSTS = (0.0025, 0.005, 0.01)
SEGS = ('lt3', '3to3.5', 'ge3.5')
def seg(p): return 'lt3' if p < 3 else ('3to3.5' if p < 3.5 else 'ge3.5')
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
print(f'v2 T={T} N={N} window {days[s]}..{days[e]}', flush=True)
oneword = (np.isfinite(O) & np.isfinite(H) & np.isfinite(L) & np.isfinite(C)
           & (np.abs(O-H) <= 1e-9) & (np.abs(H-L) <= 1e-9) & (np.abs(L-C) <= 1e-9) & (R >= 0.095))

def weekly_t(trades):
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    if len(x) < 3 or x.std(ddof=1) == 0: return len(x), float('nan')
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

def report_pool(name, label, terms_by, dds, ntr_med, med_trades):
    meds = {c: float(np.median(terms_by[c])) for c in COSTS}
    terms = np.array(terms_by[0.005]); nw, wt = weekly_t(med_trades)
    print(f'{name} {label} med@0.25%={meds[0.0025]:.4f} med@0.5%={meds[0.005]:.4f} med@1%={meds[0.01]:.4f} '
          f'p10@0.5%={np.percentile(terms,10):.4f} p90@0.5%={np.percentile(terms,90):.4f} '
          f'dd_med@0.5%={np.median(dds):.4f} trades_med={ntr_med:.0f} weeks={nw} weekly_t={wt:.2f}', flush=True)
    return meds[0.005]

def seg_stats(name, label, events, contrib, taken):
    """events: list dict(p,net,yr); contrib/taken: dict seg->per-seed list"""
    tot_c = sum(np.mean(contrib[g]) for g in SEGS)
    for g in SEGS:
        ev = [x for x in events if seg(x['p']) == g]
        if not ev:
            print(f'{name} {label} SEGSTAT {g} n=0', flush=True); continue
        net = np.array([x['net'] for x in ev])
        print(f'{name} {label} SEGSTAT {g} n={len(ev)} share={len(ev)/len(events):.2%} '
              f'net_mean@0.5%={net.mean():+.4f} net_med={np.median(net):+.4f} win={np.mean(net>0):.2%} '
              f'contrib_log_mean={np.mean(contrib[g]):+.4f} contrib_share={np.mean(contrib[g])/tot_c if tot_c else float("nan"):.2%} '
              f'taken_mean={np.mean(taken[g]):.2f}', flush=True)
    for y in range(2021, 2027):
        ev = [x['net'] for x in events if x['yr'] == y]
        if ev: print(f'{name} {label} YEAR {y} n={len(ev)} net_mean@0.5%={np.mean(ev):+.4f} win={np.mean(np.array(ev)>0):.2%}', flush=True)

def risk_stats(name, label, pre_events, post_events):
    """pre/post dicts: p,sealed,ow,st_hold,defer"""
    for g in SEGS:
        pre = [x for x in pre_events if seg(x['p']) == g]
        post = [x for x in post_events if seg(x['p']) == g]
        if not pre:
            print(f'{name} {label} RISK {g} pre_n=0', flush=True); continue
        ps = np.array([x['p'] for x in post]) if post else np.array([np.nan])
        print(f"{name} {label} RISK {g} pre_n={len(pre)} sealed={sum(x['sealed'] for x in pre)} "
              f"sealed_share={np.mean([x['sealed'] for x in pre]):.2%} oneword={sum(x['ow'] for x in pre)} "
              f"post_n={len(post)} st_in_hold_share={np.mean([x['st_hold'] for x in post]) if post else float('nan'):.2%} "
              f"exit_defer_share={np.mean([x['defer'] for x in post]) if post else float('nan'):.2%} "
              f"p_min={np.nanmin(ps):.2f} lt2={int(np.nansum(ps<2))} lt1={int(np.nansum(ps<1))} "
              f"hold_mean={np.mean([x['hold'] for x in post]) if post else float('nan'):.1f} hold_max={max([x['hold'] for x in post], default=0)}", flush=True)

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
elig_base = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig_np = main & traded & (nhist >= 120) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, elig):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
def make_mask(elig):
    return elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
mask_base, mask_np = make_mask(elig_base), make_mask(elig_np)
P_coarse = np.cumprod(1+Rc, axis=0)
for lab, mk in [('baseline', mask_base), ('noprice', mask_np)]:
    cn = np.array([int(mk[t].sum()) for t in range(s, e)])
    print(f'62 FUNNEL {lab} cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} burst_days={int((cn>20).sum())}/{len(cn)}', flush=True)
def cand_lists62(mask, elig, sealed_excl=True):
    out = {}
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t]
        if sealed_excl: mm = mm & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out
def pool_count(c): return sum(len(v) for v in c.values())
def exit62(t, i):
    for u in range(t+10, e+1):
        if traded[u, i] and not dnS[u, i]: return u
    return e
def events62(cands):
    ev = []
    for t, ii in cands.items():
        for i in ii:
            ex = exit62(t, int(i)); r = P_coarse[ex, i]/P_coarse[t, i]-1
            ev.append(dict(p=float(Cf[t, i]), net=float(r-0.005), yr=int(yrs[t]),
                           sealed=bool(luS[t, i]), ow=bool(oneword[t, i]),
                           st_hold=bool(isST[t:ex+1, i].any()), defer=bool(ex > t+10), hold=int(ex-t)))
    return ev
def run62(seed, cands, cost):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; fac = 1 + r - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac))); hold[j] = -1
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
            if hold[j] >= 0: v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, trades
med62 = {}
for label, mask, elig in [('baseline_ge3', mask_base, elig_base), ('noprice', mask_np, elig_np)]:
    cands = cand_lists62(mask, elig); pre = cand_lists62(mask, elig, sealed_excl=False)
    print(f'62 {label} pool={pool_count(cands)} pre_sealed={pool_count(pre)} sealed_excl={pool_count(pre)-pool_count(cands)}', flush=True)
    terms_by, dds, ntrs, all_tr = {}, [], [], []
    for cost in COSTS:
        terms = []
        for sd in range(30):
            eq, trades = run62(sd, cands, cost); terms.append(eq[-1])
            if cost == 0.005:
                dds.append(np.min(eq/np.maximum.accumulate(eq)-1)); ntrs.append(len(trades)); all_tr.append(trades)
        terms_by[cost] = terms
    ms = int(np.argsort(terms_by[0.005])[15])
    med62[label] = report_pool('C62_burstskip', label, terms_by, dds, float(np.median(ntrs)),
                               [(en, fac) for en, i, fac in all_tr[ms]])
    for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        vals = [float(np.prod([fac for en, i, fac in tr if cond(int(yrs[en]))]) ** (1/8)) if any(cond(int(yrs[en])) for en, i, fac in tr) else np.nan for tr in all_tr]
        print(f'C62_burstskip {label} SEG {nm} approx_slotlog={float(np.nanmedian(vals)):.4f}', flush=True)
    contrib = {g: [] for g in SEGS}; taken = {g: [] for g in SEGS}
    for tr in all_tr:
        for g in SEGS:
            sel = [(en, i, fac) for en, i, fac in tr if seg(float(Cf[en, i])) == g]
            contrib[g].append(sum(math.log(fac)/8 for en, i, fac in sel)); taken[g].append(len(sel))
    ev, evpre = events62(cands), events62(pre)
    seg_stats('C62_burstskip', label, ev, contrib, taken)
    risk_stats('C62_burstskip', label, evpre, ev)
assert abs(med62['baseline_ge3'] - 2.7307) < 0.00005
print(f"ASSERT 62 baseline 2.7307 OK DELTA noprice-baseline med {med62['baseline_ge3']:.4f}->{med62['noprice']:.4f} "
      f"diff={med62['noprice']-med62['baseline_ge3']:+.4f} ({med62['noprice']/med62['baseline_ge3']-1:+.2%})", flush=True)

# ================= 548/632 shared =================
_sell = np.isfinite(C) & (R > -0.095)
_next = np.full((T, N), T-1, dtype=np.int32); _nxt = np.full(N, T-1, dtype=np.int32)
for _t in range(T-1, -1, -1):
    _nxt = np.where(_sell[_t], _t, _nxt); _next[_t] = _nxt
def defer(ex):
    ex = np.minimum(_next[np.minimum(ex, T-1), jdx], np.minimum(ex+60, T-1))
    return ex, (ex < T) & np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)
def build_events(sig, hold=5, price_filter=True):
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
            if price_filter and Cf[t-1, i] < 3: sk['lowprice'] += 1; continue
            sh = int(CAP//(o*100))*100
            if sh <= 0: sk['lot0'] += 1; continue
            if not ok[i]: sk['exit_void'] += 1; continue
            lst.append(dict(en=int(en), ex=int(ex_all[i]), i=int(i), p=float(o), pprev=float(Cf[t-1, i]),
                            r=float(C[ex_all[i], i]/o-1), yr=int(yrs[t]),
                            open_ret=float(o/Cf[t-1, i]-1), ow=bool(oneword[en, i]),
                            st_hold=bool(isST[en:int(ex_all[i])+1, i].any()), defer=bool(int(ex_all[i]) > ex_tgt)))
        if lst: by[t] = lst
    return by, sk
def basket_trades(by, seed):
    rng = np.random.default_rng(seed); taken = []; free = -1
    for t in sorted(by):
        if t <= free: continue
        tr = by[t][int(rng.integers(len(by[t])))]; taken.append(tr); free = tr['ex']
    return taken
def lotf(p):
    sh = int(CAP//(p*100))*100
    return sh*p/CAP if sh > 0 else 0.0
def eval_basket(name, sig, target, target_n):
    meds = {}
    for label, pf in [('baseline_ge3', True), ('noprice', False)]:
        by_all, sk = build_events(sig, 5, price_filter=pf)
        by = {t: [tr for tr in lst if tr['open_ret'] < 0.095] for t, lst in by_all.items()}
        by = {t: lst for t, lst in by.items() if lst}
        n_pre = sum(len(v) for v in by_all.values()); n = sum(len(v) for v in by.values())
        print(f'{name} {label} pool={n} days={len(by)} pre_sealed={n_pre} sealed_excl={n_pre-n} skips={sk}', flush=True)
        if pf: assert n == target_n, f'{name} baseline count {n}!={target_n}'
        runs = [basket_trades(by, sd) for sd in range(30)]
        terms_by, dds = {}, []
        for cost in COSTS:
            terms = []
            for trades in runs:
                eq = np.ones(e-s+1); cap = 1.0
                for tr in trades:
                    f = lotf(tr['p']); en, ex, i = tr['en'], tr['ex'], tr['i']
                    if ex > en: eq[en-s:ex-s] = cap*(1 + f*(Cf[en:ex, i]/tr['p'] - 1))
                    cap *= 1 + f*(tr['r'] - cost); eq[ex-s:] = cap
                terms.append(cap)
                if cost == 0.005: dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
            terms_by[cost] = terms
        ms = int(np.argsort(terms_by[0.005])[15])
        med_trades = [(tr['en'], float(1 + lotf(tr['p'])*(tr['r']-0.005))) for tr in runs[ms]]
        meds[label] = report_pool(name, label, terms_by, dds, float(np.median([len(r) for r in runs])), med_trades)
        for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
            vals = []
            for trades in runs:
                fac = [1 + lotf(tr['p'])*(tr['r']-0.005) for tr in trades if cond(tr['yr'])]
                vals.append(float(np.prod(fac)) if fac else np.nan)
            print(f'{name} {label} SEG {nm}={float(np.nanmedian(vals)):.4f}', flush=True)
        contrib = {g: [] for g in SEGS}; taken = {g: [] for g in SEGS}
        for trades in runs:
            for g in SEGS:
                sel = [tr for tr in trades if seg(tr['p']) == g]
                contrib[g].append(sum(math.log(1 + lotf(tr['p'])*(tr['r']-0.005)) for tr in sel)); taken[g].append(len(sel))
        ev = [dict(p=tr['p'], net=lotf(tr['p'])*(tr['r']-0.005), yr=tr['yr'], sealed=False, ow=tr['ow'],
                   st_hold=tr['st_hold'], defer=tr['defer'], hold=tr['ex']-tr['en']+1) for v in by.values() for tr in v]
        evpre = [dict(p=tr['p'], sealed=tr['open_ret'] >= 0.095, ow=tr['ow'], st_hold=tr['st_hold'], defer=tr['defer'])
                 for v in by_all.values() for tr in v]
        seg_stats(name, label, ev, contrib, taken)
        risk_stats(name, label, evpre, ev)
        # filter-criterion (prev close) vs entry-open segment cross-check
        alltr = [tr for v in by.values() for tr in v]
        print(f"{name} {label} PREVSEG lt3={sum(tr['pprev']<3 for tr in alltr)} 3to3.5={sum(3<=tr['pprev']<3.5 for tr in alltr)} "
              f"ge3.5={sum(tr['pprev']>=3.5 for tr in alltr)} entry_lt3_but_prev_ge3={sum(tr['p']<3 and tr['pprev']>=3 for tr in alltr)} "
              f"entry_ge3_but_prev_lt3={sum(tr['p']>=3 and tr['pprev']<3 for tr in alltr)}", flush=True)
    assert abs(meds['baseline_ge3'] - target) < 0.00005
    print(f"ASSERT {name} baseline {target} OK DELTA noprice-baseline med {meds['baseline_ge3']:.4f}->{meds['noprice']:.4f} "
          f"diff={meds['noprice']-meds['baseline_ge3']:+.4f} ({meds['noprice']/meds['baseline_ge3']-1:+.2%})", flush=True)

# ---- 548 signal (verbatim 5536) ----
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
eval_basket('C548_qturn', sig548 & lowcold, 1.9259, 153)

# ---- 632 signal (verbatim 5536) ----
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
eval_basket('C632_bidincseq', sig632, 1.5274, 35)
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5540')
