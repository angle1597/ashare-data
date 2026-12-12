#!/usr/bin/env python3
"""1002 冷门suppressed排序带构成: 997排序128/76/35/31/28的top5后连续带(rank6-18)逐段总量与门状态, 只描述.
复用997 run.py引擎段(978口径): above[D]=主板等权lvl>MA20同日收盘; 段=极大连续翻转日串,
whipsaw=L>=2共32段/82日(断言); 段末开14/关18(断言, A=above[e], B=above[e-1]).
A主口径poolA=mask[D-1]&traded[D]&~luS[D]&elig[D](above[D]开才计); B并列poolB无elig[D](above[D-1]开才计).
raw=门前候选, pool=gate?raw:0, suppressed=raw-pool; suppressed日=门关且raw>0.
本项: A关组排序top5(128/76/35/31/28)之后rank6-18共13段, 逐段段日期/L/窗/总量/相邻间隔/累计份额/
门序k1-5(O开C关)/门关日/supp日/raw/pool/mask/漏斗drop/逐日supp/raw/mask/门偏离范围; 带合计/逐k/逐年/L分布/门序分布.
B并列同构(rank6-18). 断言997锚: A关90段-日总量389 supp日67 vals_desc全列; B关89/327/65.
越出面板/入场窗剔除(B关1日), 重复日按段-日计. 12-09..11 isST占位False未核实.
trials=1零调参零扫描不立过滤, 纸面不下单. 终值锚引947/952/978/982/997既有, 不重跑回测."""
import os, hashlib, warnings
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
SRC = os.path.expanduser('~/workspace/helper942')
CACHE, BS = f'{SRC}/cache_full5_v3_ext.npz', f'{SRC}/bs_aligned_v3_ext.npz'
for f in (CACHE, BS):
    print(f"MANIFEST1002 {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(CACHE); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(BS); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"PANEL1002 {T}x{N} {days[0]}..{days[-1]} main={int(main.sum())} ext_isST_unverified=2026-12-09..2026-12-11")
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
print(f"GATE1002 ma20_first_finite={days[19]} A_flip_computable={days[g0]}..{days[-1]} n_days={T-g0} "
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
    print(f"RUN1002 cal={cal} computable_days={T-lo} flips={int(flip[lo:].sum())} runs={len(rr)} "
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
print(f"SUPPLY1002 entry_window={days[S]}..{days[e_end]} entry_days={len(entry)} "
      f"poolA_total={int(poolA.sum())} poolA_per_day={poolA.mean():.4f} "
      f"poolB_total={int(poolB.sum())} poolB_per_day={poolB.mean():.4f} mask_prev_per_day={mask_prev.mean():.4f}")


EXPECT1002 = {
 'A': dict(group_total=389, run_days=90, supp_days=67,
           vals=[128,76,35,31,28,20,15,13,8,7,6,5,5,4,4,3,1,0]),
 'B': dict(group_total=327, run_days=89, supp_days=65, vals=None),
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
            gd = t if cal == 'A' else t-1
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
                   n_open=sum(1 for x in cnt if x['gate_open']),
                   n_supp=sum(1 for x in cnt if not x['gate_open'] and x['raw'] > 0),
                   supp=sum(x['supp'] for x in cnt), raw_tot=sum(x['raw'] for x in cnt),
                   pool_tot=sum(x['pool'] for x in cnt), mask_tot=sum(x['mask'] for x in cnt),
                   drop_nottraded=sum(x['drop_nottraded'] for x in cnt),
                   drop_lu=sum(x['drop_lu'] for x in cnt),
                   drop_notelig=sum(x['drop_notelig'] for x in cnt))
        assert rec['supp'] == sum(x['raw'] for x in cnt if not x['gate_open'])
        assert rec['supp'] + rec['pool_tot'] == rec['raw_tot']
        dsum = rec['drop_nottraded']+rec['drop_lu']+(rec['drop_notelig'] if cal=='A' else 0)
        assert rec['mask_tot'] - dsum == rec['raw_tot']
        recs.append(rec)
    exp = EXPECT1002[cal]
    tot = sum(r['supp'] for r in recs)
    assert tot == exp['group_total'] and sum(r['n'] for r in recs) == exp['run_days'] \
        and sum(r['n_supp'] for r in recs) == exp['supp_days'], f"997 anchor {cal}"
    srt = sorted(recs, key=lambda r: (-r['supp'], r['s']))
    vals = [r['supp'] for r in srt]
    if exp['vals'] is not None:
        assert vals == exp['vals'], f"A vals_desc {vals}"
    gaps = [vals[i]-vals[i+1] for i in range(len(vals)-1)]
    print(f"GROUP1002 cal={cal} group=end_closed runs=18 run_days={sum(r['n'] for r in recs)} "
          f"suppressed_total={tot} supp_days={sum(r['n_supp'] for r in recs)} "
          f"vals_desc={vals} gaps_desc={gaps} assert_997_ok")
    top5, band = srt[:5], srt[5:]
    assert len(band) == 13
    for label, part in (('top5', top5), ('band_rank6_18', band)):
        bt = sum(r['supp'] for r in part)
        print(f"BAND1002 cal={cal} part={label} runs={len(part)} supp_total={bt} share_of_group={bt/tot:.4f} "
              f"run_days={sum(r['n'] for r in part)} closed_days={sum(r['n_closed'] for r in part)} "
              f"open_days={sum(r['n_open'] for r in part)} supp_days={sum(r['n_supp'] for r in part)} "
              f"raw_total={sum(r['raw_tot'] for r in part)} pool_total={sum(r['pool_tot'] for r in part)} "
              f"mask_total={sum(r['mask_tot'] for r in part)} "
              f"drop_not_traded={sum(r['drop_nottraded'] for r in part)} drop_lu={sum(r['drop_lu'] for r in part)} "
              f"drop_not_elig={sum(r['drop_notelig'] for r in part)} "
              f"L_dist={dict(sorted(Counter(r['L'] for r in part).items()))} "
              f"gate_patterns={dict(Counter(''.join('O' if x['gate_open'] else 'C' for x in r['daily'] if x) for r in part))} "
              f"mean_supp_per_run={bt/len(part):.4f} median_supp={float(np.median([r['supp'] for r in part])):.1f} "
              f"max_supp={max(r['supp'] for r in part)} min_supp={min(r['supp'] for r in part)}")
    # full ranking context top5 (one line each) then band detail
    cum = 0
    for rank, r in enumerate(srt, 1):
        cum += r['supp']
        cnt = [x for x in r['daily'] if x is not None]
        pat = ''.join('O' if x['gate_open'] else 'C' for x in cnt)
        devs = [x['gate_dev'] for x in cnt]
        cdevs = [x['gate_dev'] for x in cnt if not x['gate_open']]
        gap_prev = vals[rank-2]-r['supp'] if rank > 1 else 0
        gap_next = r['supp']-vals[rank] if rank < len(vals) else 0
        tag = 'TOP5' if rank <= 5 else 'BAND'
        print(f"{tag}1002 cal={cal} rank={rank} run={days[r['s']]}..{days[r['e']]} L={r['L']} "
              f"win={cnt[0]['date']}..{cnt[-1]['date']} n_days={r['n']} gate_k1_5={pat} "
              f"closed_days={r['n_closed']} open_days={r['n_open']} supp_days={r['n_supp']} "
              f"suppressed_total={r['supp']} share_of_group={r['supp']/tot:.4f} cum_supp={cum} cum_share={cum/tot:.4f} "
              f"gap_from_prev={gap_prev} gap_to_next={gap_next} "
              f"mask_total={r['mask_tot']} raw_total={r['raw_tot']} pool_total={r['pool_tot']} "
              f"raw_over_mask={r['raw_tot']/r['mask_tot'] if r['mask_tot'] else float('nan'):.4f} "
              f"drop_not_traded={r['drop_nottraded']} drop_lu={r['drop_lu']} drop_not_elig={r['drop_notelig']} "
              f"daily_supp={'/'.join(str(x['supp']) for x in cnt)} daily_raw={'/'.join(str(x['raw']) for x in cnt)} "
              f"daily_mask={'/'.join(str(x['mask']) for x in cnt)} daily_pool={'/'.join(str(x['pool']) for x in cnt)} "
              f"gate_dev_min={min(devs):.4f} gate_dev_max={max(devs):.4f} gate_dev_mean={float(np.mean(devs)):.4f} "
              f"closed_dev_min={min(cdevs):.4f} closed_dev_max={max(cdevs):.4f}" if cdevs else
              f"{tag}1002 cal={cal} rank={rank} run={days[r['s']]}..{days[r['e']]} L={r['L']} supp={r['supp']} no_closed_days")
        if rank > 5:
            for x in cnt:
                print(f"DAY1002 cal={cal} rank={rank} k={x['k']} date={x['date']} mask_date={x['mask_date']} "
                      f"gate={'open' if x['gate_open'] else 'closed'} gate_date={x['gate_date']} "
                      f"gate_lvl_over_ma20_minus1={x['gate_dev']:.4f} mask_prev={x['mask']} "
                      f"after_traded={x['after_traded']} after_not_lu={x['after_notlu']} after_elig={x['after_elig']} "
                      f"drop_not_traded={x['drop_nottraded']} drop_lu={x['drop_lu']} drop_not_elig={x['drop_notelig']} "
                      f"raw={x['raw']} pool={x['pool']} suppressed={x['supp']}")
    # band aggregates: per-k, year, closed-day counts, supp concentration within band
    bt = sum(r['supp'] for r in band)
    for k in range(1, 6):
        ks = sum(r['daily'][k-1]['supp'] for r in band if r['daily'][k-1] is not None)
        kr = sum(r['daily'][k-1]['raw'] for r in band if r['daily'][k-1] is not None)
        kp = sum(r['daily'][k-1]['pool'] for r in band if r['daily'][k-1] is not None)
        kc = sum(1 for r in band if r['daily'][k-1] is not None and not r['daily'][k-1]['gate_open'])
        kn = sum(1 for r in band if r['daily'][k-1] is not None)
        gt = sum(r['daily'][k-1]['supp'] for r in recs if r['daily'][k-1] is not None)
        print(f"K1002 cal={cal} k={k} band_supp={ks} band_share_of_band={ks/bt if bt else 0:.4f} "
              f"band_raw={kr} band_pool={kp} band_closed_runs={kc}/{kn} group_supp_k={gt} band_share_of_group_k={ks/gt if gt else 0:.4f}")
    _yr, _yrn = {}, {}
    for r in band:
        y = int(days[r['e']][:4]); _yr[y] = _yr.get(y, 0)+r['supp']; _yrn[y] = _yrn.get(y, 0)+1
    _yr_all = {}
    for r in recs:
        y = int(days[r['e']][:4]); _yr_all[y] = _yr_all.get(y, 0)+r['supp']
    print(f"YEAR1002 cal={cal} band_by_run_end_year={dict(sorted(_yr.items()))} band_runs_by_year={dict(sorted(_yrn.items()))} "
          f"band_seg2021_23={sum(v for y,v in _yr.items() if y<=2023)} band_seg2024_26={sum(v for y,v in _yr.items() if y>=2024)} "
          f"group_by_year={dict(sorted(_yr_all.items()))} "
          f"group_seg2021_23={sum(v for y,v in _yr_all.items() if y<=2023)} group_seg2024_26={sum(v for y,v in _yr_all.items() if y>=2024)}")
    bvals = np.array([r['supp'] for r in band], float)
    print(f"SHAPE1002 cal={cal} band_vals_desc={[int(v) for v in bvals]} band_gaps={[int(bvals[i]-bvals[i+1]) for i in range(len(bvals)-1)]} "
          f"gap_rank5_to_6={vals[4]-vals[5]} max_gap_in_band={int(max(bvals[i]-bvals[i+1] for i in range(len(bvals)-1)))} "
          f"band_top3_share_of_band={bvals[:3].sum()/bt:.4f} band_top3_share_of_group={bvals[:3].sum()/tot:.4f} "
          f"band_hhi={float(((bvals/bt)**2).sum()):.4f} band_eff_runs={1/float(((bvals/bt)**2).sum()):.4f} "
          f"closed_days_dist_band={dict(sorted(Counter(r['n_closed'] for r in band).items()))} "
          f"supp_days_dist_band={dict(sorted(Counter(r['n_supp'] for r in band).items()))} "
          f"zero_supp_runs_band={sum(1 for r in band if r['supp']==0)}")
    print(f"IDENT1002 cal={cal} assert_ok vals_desc group_total band13 funnel supp=closed_raw supp+pool=raw mask-drop=raw")

print("ANCHOR1002 cited_not_recomputed 947/952/978/982/997 cal=A term_med(0.25/0.5/1%)=3.1533/2.5678/1.6957 "
      "p10p90_0.5=2.2130/2.9891 mdd_med=-0.1933/-0.2157/-0.2863 seg=1.1748/2.1858 "
      "yearly=0.9568/1.1758/1.0483/1.1343/1.8485/1.0405 weekly304_t=2.072 bench=1.3572 diff_t=1.345 "
      "roll24m=1.1250/1.2326/1.1891/2.0968; cal=B term_med=2.4714/1.9978/1.3029 p10p90_0.5=1.7411/2.2738 "
      "mdd_med=-0.2169/-0.2458/-0.3302 seg=1.0942/1.8259 weekly_t=1.436 diff_t_vs_bench=0.801 "
      "roll24m=1.1289/1.1868/1.2633/1.6729")
print("TRIALS1002 trials=1 descriptive only, no tuning, no scan, no filter/rule")
print("NOTE1002 A primary, B parallel, 875/952 gate timing undecided; band runs selected by full-sample ranking, "
      "5 post days within a run not independent, no inference; mask pool cause unverified; "
      "12-09..11 isST placeholder unverified; paper only, no orders")
print("DONE1002")
