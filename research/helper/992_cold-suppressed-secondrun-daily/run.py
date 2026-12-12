#!/usr/bin/env python3
"""992 冷门suppressed次大段逐日构成: 987次大段2024-08-14~16窗5日mask/raw/门状态与第三大段对照, 只描述.
复用982 run.py引擎段(978口径, 仅标签982->992): above[D]=主板等权lvl>MA20同日收盘;
段=极大连续翻转日串, whipsaw=L>=2, 共32段/82日(断言); 段末开14/关18(断言, A=above[e], B=above[e-1]).
A主口径poolA=mask[D-1]&traded[D]&~luS[D]&elig[D](above[D]开才计); B并列口径poolB无elig[D](above[D-1]开才计, 875/952门时点未定版).
raw=门前候选, pool=gate?raw:0, suppressed量=raw-pool; suppressed日=门关且raw>0 (978定义).
本项: A关组top2(2024-08-14..16,76)与top3(2023-05-22..23,35)窗k1..5逐日mask[D-1]/顺序漏斗
(mask->traded->~luS->elig, B止于~luS)/raw/pool/supp/门状态及门偏离lvl/MA20-1/份额累计, 两段形态对照
(前1/2/3日与后2日份额, 逐日HHI/有效日数), 逐k组总量中top1/top2份额; B并列同构(top1 77/top2 68).
断言982/987锚: A关90段-日总量389 supp日67 次大76逐日16/16/15/16/13 mask16/16/15/17/13, 第三大35逐日5/7/8/9/6 mask同;
B关89/327/65 次大68逐日16/15/16/13/8, 第三大38逐日7/8/9/6/8; 漏斗恒等式mask-drop=raw.
越出面板/入场窗剔除(B关1日), 重复日按段-日计. 12-09..11 isST占位False未核实.
trials=1零调参零扫描不立过滤, 纸面不下单. 终值锚引947/952/978/982既有, 不重跑回测."""
import os, hashlib, warnings
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
SRC = os.path.expanduser('~/workspace/helper942')
CACHE, BS = f'{SRC}/cache_full5_v3_ext.npz', f'{SRC}/bs_aligned_v3_ext.npz'
for f in (CACHE, BS):
    print(f"MANIFEST992 {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(CACHE); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(BS); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"PANEL992 {T}x{N} {days[0]}..{days[-1]} main={int(main.sum())} ext_isST_unverified=2026-12-09..2026-12-11")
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
print(f"GATE992 ma20_first_finite={days[19]} A_flip_computable={days[g0]}..{days[-1]} n_days={T-g0} "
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
    print(f"RUN992 cal={cal} computable_days={T-lo} flips={int(flip[lo:].sum())} runs={len(rr)} "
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
print(f"SUPPLY992 entry_window={days[S]}..{days[e_end]} entry_days={len(entry)} "
      f"poolA_total={int(poolA.sum())} poolA_per_day={poolA.mean():.4f} "
      f"poolB_total={int(poolB.sum())} poolB_per_day={poolB.mean():.4f} mask_prev_per_day={mask_prev.mean():.4f}")


import datetime as _dt
assert (rawA <= mask_prev).all() and (rawB <= mask_prev).all(), "raw subset of mask_prev"
# 982/987锚: A关次大76逐日16/16/15/16/13; 第三大35逐日5/7/8/9/6 (本项实算, vals_desc断言组总量)
# B关次大68逐日16/15/16/13/8; 第三大38逐日7/8/9/6/8
EXPECT992 = {
 'A': dict(group_total=389, run_days=90, supp_days=67,
           top=[('2024-08-14','2024-08-16',76,[16,16,15,16,13],[16,16,15,17,13]),
                ('2023-05-22','2023-05-23',35,[5,7,8,9,6],[5,7,8,9,6])]),
 'B': dict(group_total=327, run_days=89, supp_days=65,
           top=[('2024-08-15','2024-08-19',68,[16,15,16,13,8],[16,15,17,13,8]),
                ('2023-05-23','2023-05-24',38,[7,8,9,6,8],[7,8,9,6,8])]),
}

for cal, pool, raw, gate in (('A', poolA, rawA, above[entry]), ('B', poolB, rawB, above[entry-1])):
    whip = CAL[cal]['whip']
    def end_gate(e, cal=cal): return bool(above[e]) if cal == 'A' else bool(above[e-1])
    closed = [(s, e) for s, e in whip if not end_gate(e)]
    opened = [(s, e) for s, e in whip if end_gate(e)]
    assert len(closed) == 18 and len(opened) == 14
    recs = []
    for s, e in closed:
        daily = []
        for k in range(1, 6):
            t = e + k
            if t >= T or t < S or t > e_end:
                daily.append(None); continue
            i = t - S
            m = mask[t-1]
            st_traded = m & traded[t]
            st_notlu = st_traded & ~luS[t]
            st_elig = st_notlu & elig[t]
            raw_calc = int(st_elig.sum()) if cal == 'A' else int(st_notlu.sum())
            assert raw_calc == int(raw[i]) and int(m.sum()) == int(mask_prev[i])
            gd = t if cal == 'A' else t-1  # 门判定日
            daily.append(dict(k=k, t=t, date=days[t], mask_date=days[t-1],
                              gate_open=bool(gate[i]), gate_date=days[gd],
                              gate_dev=float(lvl[gd]/ma20[gd]-1),
                              mask=int(m.sum()), after_traded=int(st_traded.sum()),
                              after_notlu=int(st_notlu.sum()), after_elig=int(st_elig.sum()),
                              drop_nottraded=int(m.sum()-st_traded.sum()),
                              drop_lu=int(st_traded.sum()-st_notlu.sum()),
                              drop_notelig=int(st_notlu.sum()-st_elig.sum()),
                              raw=int(raw[i]), pool=int(pool[i]), supp=int(raw[i]-pool[i])))
        cnt = [x for x in daily if x is not None]
        rec = dict(s=s, e=e, L=e-s+1, daily=daily, n=len(cnt),
                   n_closed=sum(1 for x in cnt if not x['gate_open']),
                   n_supp=sum(1 for x in cnt if not x['gate_open'] and x['raw'] > 0),
                   supp=sum(x['supp'] for x in cnt), raw_tot=sum(x['raw'] for x in cnt),
                   pool_tot=sum(x['pool'] for x in cnt), mask_tot=sum(x['mask'] for x in cnt))
        assert rec['supp'] == sum(x['raw'] for x in cnt if not x['gate_open'])
        assert rec['supp'] + rec['pool_tot'] == rec['raw_tot']
        recs.append(rec)
    exp = EXPECT992[cal]
    tot = sum(r['supp'] for r in recs)
    assert tot == exp['group_total'] and sum(r['n'] for r in recs) == exp['run_days'] \
        and sum(r['n_supp'] for r in recs) == exp['supp_days'], f"982 anchor {cal}"
    srt = sorted(recs, key=lambda r: (-r['supp'], r['s']))
    print(f"GROUP992 cal={cal} group=end_closed runs=18 run_days={sum(r['n'] for r in recs)} "
          f"suppressed_total={tot} supp_days={sum(r['n_supp'] for r in recs)} "
          f"vals_desc={[r['supp'] for r in srt]} assert_982_ok")
    tops = srt[1:3]  # rank2, rank3
    for rank, (r, (es, ee, etot, edaily, emask)) in enumerate(zip(tops, exp['top']), 2):
        assert days[r['s']] == es and days[r['e']] == ee and r['supp'] == etot
        assert [x['supp'] for x in r['daily']] == edaily, f"{cal} rank{rank} daily supp"
        assert [x['raw'] for x in r['daily']] == edaily  # 两段窗内全门关 raw=supp
        if emask is not None:
            assert [x['mask'] for x in r['daily']] == emask
        assert all(not x['gate_open'] for x in r['daily']) and r['pool_tot'] == 0
        vals = np.array(edaily, float); shares = vals/etot
        hhi = float((shares**2).sum())
        print(f"RUN992 cal={cal} rank={rank} run={days[r['s']]}..{days[r['e']]} L={r['L']} "
              f"win={r['daily'][0]['date']}..{r['daily'][-1]['date']} gate_k1_5=CCCCC "
              f"gate_closed_days={r['n_closed']} supp_days={r['n_supp']} "
              f"suppressed_total={r['supp']} share_of_group={r['supp']/tot:.4f} "
              f"mask_total={r['mask_tot']} raw_total={r['raw_tot']} pool_total={r['pool_tot']} "
              f"raw_over_mask={r['raw_tot']/r['mask_tot']:.4f} mask_minus_raw={r['mask_tot']-r['raw_tot']} "
              f"daily_mask={'/'.join(str(x['mask']) for x in r['daily'])} "
              f"daily_raw={'/'.join(str(x['raw']) for x in r['daily'])} "
              f"daily_supp={'/'.join(str(x['supp']) for x in r['daily'])} "
              f"mean={vals.mean():.4f} median={float(np.median(vals)):.1f} min={int(vals.min())} max={int(vals.max())} "
              f"pstdev={float(vals.std()):.4f} max_over_min={vals.max()/vals.min():.4f} k5_over_k1={vals[-1]/vals[0]:.4f} "
              f"first1={int(vals[:1].sum())} first1_share={shares[:1].sum():.4f} "
              f"first2={int(vals[:2].sum())} first2_share={shares[:2].sum():.4f} "
              f"first3={int(vals[:3].sum())} first3_share={shares[:3].sum():.4f} "
              f"last2={int(vals[3:].sum())} last2_share={shares[3:].sum():.4f} "
              f"top1day_share={shares.max():.4f} top3days_sorted={int(np.sort(vals)[-3:].sum())} "
              f"top3days_share={float(np.sort(shares)[-3:].sum()):.4f} "
              f"daily_hhi={hhi:.4f} eff_days={1/hhi:.4f}")
        cum = 0
        for j, x in enumerate(r['daily']):
            cum += x['supp']
            prev = r['daily'][j-1] if j else None
            print(f"DAY992 cal={cal} rank={rank} k={x['k']} date={x['date']} mask_date={x['mask_date']} "
                  f"gate=closed gate_date={x['gate_date']} gate_lvl_over_ma20_minus1={x['gate_dev']:.4f} "
                  f"mask_prev={x['mask']} after_traded={x['after_traded']} after_not_lu={x['after_notlu']} "
                  f"after_elig={x['after_elig']} drop_not_traded={x['drop_nottraded']} drop_lu={x['drop_lu']} "
                  f"drop_not_elig={x['drop_notelig']} raw={x['raw']} pool={x['pool']} suppressed={x['supp']} "
                  f"raw_over_mask={x['raw']/x['mask'] if x['mask'] else float('nan'):.4f} "
                  f"share_of_run={x['supp']/r['supp']:.4f} cum_supp={cum} cum_share_of_run={cum/r['supp']:.4f} "
                  f"share_of_group={x['supp']/tot:.4f} "
                  f"mask_chg_vs_prev_k={x['mask']-prev['mask'] if prev else 'na'} "
                  f"raw_chg_vs_prev_k={x['raw']-prev['raw'] if prev else 'na'}")
        # 漏斗恒等式: mask - 各段drop = raw(A含elig段, B不含)
        dsum = sum(x['drop_nottraded']+x['drop_lu']+(x['drop_notelig'] if cal=='A' else 0)
                   for x in r['daily'])
        assert r['mask_tot'] - dsum == r['raw_tot']
        print(f"FUNNEL992 cal={cal} rank={rank} mask_total={r['mask_tot']} "
              f"drop_not_traded={sum(x['drop_nottraded'] for x in r['daily'])} "
              f"drop_lu={sum(x['drop_lu'] for x in r['daily'])} "
              f"drop_not_elig={sum(x['drop_notelig'] for x in r['daily'])} "
              f"{'counted_in_raw_A' if cal=='A' else 'not_counted_in_raw_B'} raw_total={r['raw_tot']} assert_ok")
    a, bb = tops
    ratios = '/'.join('%.4f' % (x['supp']/y['supp']) for x, y in zip(a['daily'], bb['daily']))
    print(f"COMPARE992 cal={cal} top2_minus_top3_total={a['supp']-bb['supp']} "
          f"top2_over_top3={a['supp']/bb['supp']:.4f} top3_share_of_top2={bb['supp']/a['supp']:.4f} "
          f"top2plus3={a['supp']+bb['supp']} top2plus3_share_of_group={(a['supp']+bb['supp'])/tot:.4f} "
          f"mask_diff={a['mask_tot']-bb['mask_tot']} mask_ratio={a['mask_tot']/bb['mask_tot']:.4f} "
          f"daily_supp_diff_k1_5={'/'.join(str(x['supp']-y['supp']) for x,y in zip(a['daily'],bb['daily']))} "
          f"daily_mask_diff_k1_5={'/'.join(str(x['mask']-y['mask']) for x,y in zip(a['daily'],bb['daily']))} "
          f"daily_supp_ratio_k1_5={ratios} "
          f"first3_diff={sum(x['supp'] for x in a['daily'][:3])-sum(x['supp'] for x in bb['daily'][:3])} "
          f"last2_diff={sum(x['supp'] for x in a['daily'][3:])-sum(x['supp'] for x in bb['daily'][3:])}")
    for k in range(1, 6):
        kt = sum(r['daily'][k-1]['supp'] for r in recs if r['daily'][k-1] is not None)
        print(f"K992 cal={cal} k={k} group_supp_total={kt} share_of_group={kt/tot:.4f} "
              f"top2_k={a['daily'][k-1]['supp']} top2_share_of_k={a['daily'][k-1]['supp']/kt:.4f} "
              f"top3_k={bb['daily'][k-1]['supp']} top3_share_of_k={bb['daily'][k-1]['supp']/kt:.4f} "
              f"top2plus3_share_of_k={(a['daily'][k-1]['supp']+bb['daily'][k-1]['supp'])/kt:.4f}")
    _yr={}
    for r in recs: _yr[int(days[r['e']][:4])]=_yr.get(int(days[r['e']][:4]),0)+r['supp']
    print(f"YEAR992 cal={cal} by_run_end_year={dict(sorted(_yr.items()))} seg2021_23={sum(v for y,v in _yr.items() if y<=2023)} seg2024_26={sum(v for y,v in _yr.items() if y>=2024)} vals_desc={[r['supp'] for r in srt]}")
    print(f"IDENT992 cal={cal} assert_ok group_total_top2top3_daily_mask_gate funnel supp=closed_raw supp+pool=raw")

print("ANCHOR992 cited_not_recomputed 947/952/978/982 cal=A term_med(0.25/0.5/1%)=3.1533/2.5678/1.6957 "
      "p10p90_0.5=2.2130/2.9891 mdd_med=-0.1933/-0.2157/-0.2863 seg=1.1748/2.1858 "
      "yearly=0.9568/1.1758/1.0483/1.1343/1.8485/1.0405 weekly304_t=2.072 bench=1.3572 diff_t=1.345 "
      "roll24m=1.1250/1.2326/1.1891/2.0968; cal=B term_med=2.4714/1.9978/1.3029 p10p90_0.5=1.7411/2.2738 "
      "mdd_med=-0.2169/-0.2458/-0.3302 seg=1.0942/1.8259 weekly_t=1.436 diff_t_vs_bench=0.801 "
      "roll24m=1.1289/1.1868/1.2633/1.6729")
print("TRIALS992 trials=1 descriptive only, no tuning, no scan, no filter/rule")
print("NOTE992 A primary, B parallel, 875/952 gate timing undecided; top2/top3 are two single runs, "
      "5 post days within a run not independent, no inference; mask pool enlargement cause unverified; "
      "12-09..11 isST placeholder unverified; paper only, no orders")
print("DONE992")
