#!/usr/bin/env python3
"""982 冷门suppressed总量集中度: 978关组suppressed总量389逐段贡献分布/最大一段128构成与开组对照, 只描述.
复用978引擎口径(引擎段逐字复用978 run.py, 仅标签978->982): above[D]=主板等权lvl>MA20同日收盘;
段=极大连续翻转日串, whipsaw=L>=2, 共32段/82日(断言); 段末开14/关18(断言, A=above[e], B=above[e-1]).
A主口径poolA=mask[D-1]&traded[D]&~luS[D]&elig[D](above[D]开才计); B并列口径poolB无elig[D](above[D-1]开才计, 875/952门时点未定版).
raw=门前候选, pool=gate?raw:0, suppressed量=raw-pool; suppressed日=门关且raw>0 (978定义).
本项: 窗1-5逐段(关18/开14)suppressed总量排序/份额/累计份额/top1/top3/top5/HHI/有效段数/Gini/逐日(k1..5)构成,
最大一段逐日明细, 两段(段结束年2021-23/2024-26)与逐年集中对照. 断言978锚: A关90段-日总量389最大段2024-04-08..10贡献128,
A开70/29/13, B关89/327/77, B开70/24/9; 逐段和=组总量, 份额和=1, 逐日和=逐段总量.
越出面板/入场窗剔除(B关1日), 重复日按段-日计. 12-09..11 isST占位False未核实.
trials=1零调参零扫描不立过滤, 纸面不下单. 终值锚引947/952/978既有, 不重跑回测."""
import os, hashlib, warnings
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
SRC = os.path.expanduser('~/workspace/helper942')
CACHE, BS = f'{SRC}/cache_full5_v3_ext.npz', f'{SRC}/bs_aligned_v3_ext.npz'
for f in (CACHE, BS):
    print(f"MANIFEST982 {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(CACHE); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(BS); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"PANEL982 {T}x{N} {days[0]}..{days[-1]} main={int(main.sum())} ext_isST_unverified=2026-12-09..2026-12-11")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all='ignore'): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(off60) <= 0.2) & (pct(amt20) <= 0.2)
Rc = np.where(bad, 0., R)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma20
di = {x: i for i, x in enumerate(days)}
yrs_all = np.array([int(x[:4]) for x in days])
g0 = 20
print(f"GATE982 ma20_first_finite={days[19]} A_flip_computable={days[g0]}..{days[-1]} n_days={T-g0} "
      f"above_open_days={int(above[g0:].sum())} above_open_share={above[g0:].mean():.4f} "
      f"B_flip_entry_computable={days[21]}..{days[-1]} n_days={T-21}")
flipA = np.zeros(T, bool); flipA[g0:] = above[g0:] != above[g0-1:-1]
openA = np.zeros(T, bool); openA[g0:] = (~above[g0-1:-1]) & above[g0:]
flipB = np.zeros(T, bool); flipB[21:] = above[20:-1] != above[19:-2]
openB = np.zeros(T, bool); openB[21:] = (~above[19:-2]) & above[20:-1]

def runs_of(flip, lo):
    out, t = [], lo
    while t < T:
        if flip[t]:
            s = t
            while t + 1 < T and flip[t+1]: t += 1
            out.append((s, t))
        t += 1
    return out

CAL = {}
for cal, flip, opn, lo in (('A', flipA, openA, g0), ('B', flipB, openB, 21)):
    rr = runs_of(flip, lo); lens = [e-s+1 for s, e in rr]
    whip = [(s, e) for s, e in rr if e-s+1 >= 2]
    CAL[cal] = dict(flip=flip, open=opn, runs=rr, whip=whip)
    print(f"RUN982 cal={cal} computable_days={T-lo} flips={int(flip[lo:].sum())} runs={len(rr)} "
          f"isolated_L1={sum(1 for x in lens if x==1)} whipsaw_runs_Lge2={len(whip)} "
          f"flips_in_whipsaw={sum(e-s+1 for s,e in whip)} L_dist_whipsaw={dict(sorted(Counter(e-s+1 for s,e in whip).items()))} "
          f"whipsaw_start_open={sum(1 for s,e in whip if opn[s])} whipsaw_start_close={sum(1 for s,e in whip if not opn[s])}")
    assert len(whip) == 32 and sum(e-s+1 for s, e in whip) == 82, "963 alignment: 32 runs / 82 days"

S, e_end = di['2021-01-04'], di['2026-12-11']
entry = np.arange(S, e_end+1)
mask_prev = np.array([int(mask[t-1].sum()) for t in entry])
rawA = np.array([int((mask[t-1] & traded[t] & ~luS[t] & elig[t]).sum()) for t in entry])
rawB = np.array([int((mask[t-1] & traded[t] & ~luS[t]).sum()) for t in entry])
poolA = np.where(above[entry], rawA, 0)
poolB = np.where(above[entry-1], rawB, 0)
print(f"SUPPLY982 entry_window={days[S]}..{days[e_end]} entry_days={len(entry)} "
      f"poolA_total={int(poolA.sum())} poolA_per_day={poolA.mean():.4f} "
      f"poolB_total={int(poolB.sum())} poolB_per_day={poolB.mean():.4f} mask_prev_per_day={mask_prev.mean():.4f}")


import datetime as _dt
assert (rawA <= mask_prev).all() and (rawB <= mask_prev).all(), "raw subset of mask_prev"
# 978锚: (cal,group)->(段-日, suppressed总量, supp日, 最大段总量, 最大段起, 最大段止)
EXPECT982 = {('A','closed'):(90,389,67,128,'2024-04-08','2024-04-10'),
             ('A','open'):(70,29,8,13,'2022-07-12','2022-07-13'),
             ('B','closed'):(89,327,65,77,'2024-04-09','2024-04-11'),
             ('B','open'):(70,24,7,9,'2022-07-13','2022-07-14')}

def gini(x):
    x = np.sort(np.asarray(x, float)); n = len(x)
    if x.sum() == 0: return float('nan')
    return float((2*np.sum((np.arange(1, n+1))*x))/(n*x.sum()) - (n+1)/n)

for cal, pool, raw, gate in (('A', poolA, rawA, above[entry]), ('B', poolB, rawB, above[entry-1])):
    flip, rr, whip = CAL[cal]['flip'], CAL[cal]['runs'], CAL[cal]['whip']
    def end_gate(e, cal=cal): return bool(above[e]) if cal == 'A' else bool(above[e-1])
    groups = {'open': [(s, e) for s, e in whip if end_gate(e)],
              'closed': [(s, e) for s, e in whip if not end_gate(e)]}
    assert len(groups['open']) == 14 and len(groups['closed']) == 18
    wk = lambda e: _dt.date.fromisoformat(days[e]).isocalendar()[:2]
    print(f"ENDGATE982 cal={cal} runs_end_gate_open=14 runs_end_gate_closed=18 assert_978_ok "
          f"open_end_weeks_unique={len(set(wk(e) for s,e in groups['open']))} "
          f"closed_end_weeks_unique={len(set(wk(e) for s,e in groups['closed']))}")
    for gname in ('closed','open'):
        runs = groups[gname]; recs = []
        for s, e in runs:
            daily = []  # (k, date, gate_open or None if excluded, mask, raw, pool, supp)
            for k in range(1, 6):
                t = e + k
                if t >= T or t < S or t > e_end:
                    daily.append((k, None, None, None, None, None, None)); continue
                i = t - S
                daily.append((k, days[t], bool(gate[i]), int(mask_prev[i]), int(raw[i]),
                              int(pool[i]), int(raw[i]-pool[i])))
            cnt = [x for x in daily if x[1] is not None]
            rec = dict(s=s, e=e, L=e-s+1, daily=daily, n=len(cnt),
                       n_closed=sum(1 for x in cnt if not x[2]),
                       n_supp=sum(1 for x in cnt if not x[2] and x[4] > 0),
                       supp=sum(x[6] for x in cnt), raw_tot=sum(x[4] for x in cnt),
                       pool_tot=sum(x[5] for x in cnt), mask_tot=sum(x[3] for x in cnt),
                       max_day=max((x[6] for x in cnt), default=0))
            assert rec['supp'] == sum(x[4] for x in cnt if not x[2])  # supp总量=门关raw总量
            assert rec['supp'] + rec['pool_tot'] == rec['raw_tot']
            recs.append(rec)
        tot = sum(r['supp'] for r in recs); ndays = sum(r['n'] for r in recs)
        nsupp = sum(r['n_supp'] for r in recs)
        srt = sorted(recs, key=lambda r: (-r['supp'], r['s']))
        en, et, es, em, ems, eme = EXPECT982[(cal, gname)]
        assert (ndays, tot, nsupp) == (en, et, es), f"978 anchor {cal} {gname} {(ndays,tot,nsupp)}"
        assert srt[0]['supp'] == em and days[srt[0]['s']] == ems and days[srt[0]['e']] == eme, \
            f"978 max-run anchor {cal} {gname}"
        vals = np.array([r['supp'] for r in srt], float)
        shares = vals/tot if tot else vals*0
        assert abs(shares.sum() - 1) < 1e-12
        cum = np.cumsum(shares)
        def top(k): return int(vals[:k].sum()), float(shares[:k].sum())
        hhi = float((shares**2).sum())
        print(f"CONC982 cal={cal} group=end_{gname} runs={len(runs)} run_days={ndays} "
              f"suppressed_total={tot} supp_days={nsupp} runs_with_supp={int((vals>0).sum())} "
              f"runs_zero={int((vals==0).sum())} per_run_mean={vals.mean():.4f} per_run_median={float(np.median(vals)):.1f} "
              f"per_run_min={int(vals.min())} per_run_max={int(vals.max())} "
              f"top1={top(1)[0]} top1_share={top(1)[1]:.4f} top3={top(3)[0]} top3_share={top(3)[1]:.4f} "
              f"top5={top(5)[0]} top5_share={top(5)[1]:.4f} "
              f"bottom_half_runs={len(vals)//2} bottom_half_total={int(vals[len(vals)//2:].sum())} "
              f"bottom_half_share={float(shares[len(vals)//2:].sum()):.4f} "
              f"hhi={hhi:.4f} eff_runs={1/hhi if hhi else float('nan'):.4f} gini={gini(vals):.4f} "
              f"vals_desc={[int(v) for v in vals]}")
        for rank, r in enumerate(srt, 1):
            ds = '/'.join('X' if x[1] is None else str(x[6]) for x in r['daily'])
            dg = ''.join('X' if x[1] is None else ('O' if x[2] else 'C') for x in r['daily'])
            dr = '/'.join('X' if x[1] is None else str(x[4]) for x in r['daily'])
            print(f"RUN982 cal={cal} group=end_{gname} rank={rank} run={days[r['s']]}..{days[r['e']]} L={r['L']} "
                  f"end_year={yrs_all[r['e']]} win_days={r['n']} gate_closed_days={r['n_closed']} supp_days={r['n_supp']} "
                  f"suppressed_total={r['supp']} share={r['supp']/tot:.4f} cum_share={float(cum[rank-1]):.4f} "
                  f"raw_total={r['raw_tot']} pool_total={r['pool_tot']} mask_total={r['mask_tot']} "
                  f"max_day_supp={r['max_day']} daily_gate_k1_5={dg} daily_raw_k1_5={dr} daily_supp_k1_5={ds}")
        # 最大一段逐日明细
        r = srt[0]
        print(f"MAX982 cal={cal} group=end_{gname} run={days[r['s']]}..{days[r['e']]} L={r['L']} "
              f"suppressed_total={r['supp']} share={r['supp']/tot:.4f} supp_days={r['n_supp']} "
              f"gate_closed_days={r['n_closed']} raw_total={r['raw_tot']} pool_total={r['pool_tot']}")
        for k, dt_, g, m, rw, p, sp in r['daily']:
            if dt_ is None:
                print(f"DAY982 cal={cal} group=end_{gname} k={k} excluded_out_of_panel_or_entry"); continue
            print(f"DAY982 cal={cal} group=end_{gname} k={k} date={dt_} gate={'open' if g else 'closed'} "
                  f"mask_prev={m} raw={rw} pool={p} suppressed={sp} "
                  f"share_of_run={sp/r['supp'] if r['supp'] else float('nan'):.4f} "
                  f"share_of_group_total={sp/tot:.4f}")
        assert sum(x[6] for x in r['daily'] if x[1] is not None) == r['supp']
        # 两段/逐年(段结束年): 段数/总量/份额/top1段
        for lab, pred in [('seg2021_23', lambda e: 2021 <= yrs_all[e] <= 2023),
                          ('seg2024_26', lambda e: 2024 <= yrs_all[e] <= 2026)] + \
                         [(str(y), (lambda y: lambda e: yrs_all[e] == y)(y)) for y in range(2021, 2027)]:
            sub = [r for r in recs if pred(r['e'])]
            st = sum(r['supp'] for r in sub)
            mx = max(sub, key=lambda r: r['supp']) if sub else None
            print(f"SEG982 cal={cal} group=end_{gname} cat={lab} runs={len(sub)} "
                  f"run_days={sum(r['n'] for r in sub)} supp_days={sum(r['n_supp'] for r in sub)} "
                  f"suppressed_total={st} share_of_group={st/tot:.4f} "
                  f"max_run_total={mx['supp'] if mx else 0} "
                  f"max_run={days[mx['s']]+'..'+days[mx['e']] if mx else 'none'} "
                  f"max_share_of_seg={mx['supp']/st if mx and st else float('nan'):.4f} "
                  f"vals_desc={sorted((r['supp'] for r in sub), reverse=True)}")
        # 逐k总量(组内)与最大段逐k对照锚
        for k in range(1, 6):
            kt = sum(r['daily'][k-1][6] for r in recs if r['daily'][k-1][1] is not None)
            print(f"K982 cal={cal} group=end_{gname} k={k} suppressed_total={kt} share_of_group={kt/tot:.4f} "
                  f"max_run_k_supp={srt[0]['daily'][k-1][6]}")
    print(f"IDENT982 cal={cal} assert_ok per_run_sum=group_total shares_sum=1 daily_sum=per_run_total "
          f"supp=closed_raw supp+pool=raw 978_anchors_closed_open")

print("ANCHOR982 cited_not_recomputed 947/952/978 cal=A term_med(0.25/0.5/1%)=3.1533/2.5678/1.6957 "
      "p10p90_0.5=2.2130/2.9891 mdd_med=-0.1933/-0.2157/-0.2863 seg=1.1748/2.1858 "
      "yearly=0.9568/1.1758/1.0483/1.1343/1.8485/1.0405 weekly304_t=2.072 bench=1.3572 diff_t=1.345 "
      "roll24m=1.1250/1.2326/1.1891/2.0968; cal=B term_med=2.4714/1.9978/1.3029 p10p90_0.5=1.7411/2.2738 "
      "mdd_med=-0.2169/-0.2458/-0.3302 seg=1.0942/1.8259 weekly_t=1.436 diff_t_vs_bench=0.801 "
      "roll24m=1.1289/1.1868/1.2633/1.6729")
print("TRIALS982 trials=1 descriptive only, no tuning, no scan, no filter/rule")
print("NOTE982 A primary, B parallel, 875/952 gate timing undecided; per-run suppressed over post1-5 window, "
      "runs=32 small sample, post days within a run not independent, windows overlap across runs (dup days counted per run-day); "
      "concentration shares/HHI/Gini descriptive only; 12-09..11 isST placeholder unverified; paper only, no orders")
print("DONE982")
