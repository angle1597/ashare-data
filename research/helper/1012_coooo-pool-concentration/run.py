#!/usr/bin/env python3
"""1012 冷门带内pool集中段构成: 1007的COOOO三段(rank13/17/18,A)逐段逐日pool/mask与带内其余10段对照, 只描述. 复用1002/997引擎(978口径): above[D]=主板等权lvl>MA20同日收盘;
段=极大连续翻转日串, whipsaw=L>=2共32段/82日(断言); 段末开14/关18(断言, A=above[e], B=above[e-1]).
A主口径poolA=mask[D-1]&traded[D]&~luS[D]&elig[D](above[D]开才计); B并列poolB无elig[D](above[D-1]开才计).
raw=门前候选, pool=门开日raw, suppressed=门关日raw; suppressed日=门关且raw>0.
本项: COOOO三段(A rank13/17/18; B为COOO*三段)逐段逐日pool/mask/漏斗/门偏离, 与带内其余段(全门关+非COOOO混合)对照; 逐k/逐年/集中度. B并列同构.
断言1002锚: A带65段-日门开18/门关47 raw127=pool36+supp91; B带64段-日门开17/门关47 raw118=pool38+supp80.
越出面板剔除(B带1日), 重复日按段-日计(另报唯一日期). 12-09..11 isST占位False未核实.
trials=1零新参数零扫描不立过滤/规则, 纸面不下单. 终值锚引947/952既有, 不重跑回测."""
import os, hashlib, warnings
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
SRC = os.path.expanduser('~/workspace/helper942')
CACHE, BS = f'{SRC}/cache_full5_v3_ext.npz', f'{SRC}/bs_aligned_v3_ext.npz'
for f in (CACHE, BS):
    print(f"MANIFEST1012 {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(CACHE); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(BS); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"PANEL1012 {T}x{N} {days[0]}..{days[-1]} main={int(main.sum())} ext_isST_unverified=2026-12-09..2026-12-11")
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
print(f"GATE1012 ma20_first_finite={days[19]} A_flip_computable={days[g0]}..{days[-1]} n_days={T-g0} "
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
    print(f"RUN1012 cal={cal} computable_days={T-lo} flips={int(flip[lo:].sum())} runs={len(rr)} "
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
print(f"SUPPLY1012 entry_window={days[S]}..{days[e_end]} entry_days={len(entry)} "
      f"poolA_total={int(poolA.sum())} poolA_per_day={poolA.mean():.4f} "
      f"poolB_total={int(poolB.sum())} poolB_per_day={poolB.mean():.4f} mask_prev_per_day={mask_prev.mean():.4f}")


EXPECT1012 = {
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
    exp = EXPECT1012[cal]
    tot = sum(r['supp'] for r in recs)
    assert tot == exp['group_total'] and sum(r['n'] for r in recs) == exp['run_days'] \
        and sum(r['n_supp'] for r in recs) == exp['supp_days'], f"997 anchor {cal}"
    srt = sorted(recs, key=lambda r: (-r['supp'], r['s']))
    vals = [r['supp'] for r in srt]
    if exp['vals'] is not None:
        assert vals == exp['vals'], f"A vals_desc {vals}"
    gaps = [vals[i]-vals[i+1] for i in range(len(vals)-1)]
    print(f"GROUP1012 cal={cal} group=end_closed runs=18 run_days={sum(r['n'] for r in recs)} "
          f"suppressed_total={tot} supp_days={sum(r['n_supp'] for r in recs)} "
          f"vals_desc={vals} gaps_desc={gaps} assert_997_ok")
    top5, band = srt[:5], srt[5:]
    assert len(band) == 13
    for label, part in (('top5', top5), ('band_rank6_18', band)):
        bt = sum(r['supp'] for r in part)
        print(f"BAND1012 cal={cal} part={label} runs={len(part)} supp_total={bt} share_of_group={bt/tot:.4f} "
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
        print(f"{tag}1012 cal={cal} rank={rank} run={days[r['s']]}..{days[r['e']]} L={r['L']} "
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
              f"{tag}1012 cal={cal} rank={rank} run={days[r['s']]}..{days[r['e']]} L={r['L']} supp={r['supp']} no_closed_days")
        if rank > 5:
            for x in cnt:
                print(f"DAY1012 cal={cal} rank={rank} k={x['k']} date={x['date']} mask_date={x['mask_date']} "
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
        print(f"K1012 cal={cal} k={k} band_supp={ks} band_share_of_band={ks/bt if bt else 0:.4f} "
              f"band_raw={kr} band_pool={kp} band_closed_runs={kc}/{kn} group_supp_k={gt} band_share_of_group_k={ks/gt if gt else 0:.4f}")
    _yr, _yrn = {}, {}
    for r in band:
        y = int(days[r['e']][:4]); _yr[y] = _yr.get(y, 0)+r['supp']; _yrn[y] = _yrn.get(y, 0)+1
    _yr_all = {}
    for r in recs:
        y = int(days[r['e']][:4]); _yr_all[y] = _yr_all.get(y, 0)+r['supp']
    print(f"YEAR1012 cal={cal} band_by_run_end_year={dict(sorted(_yr.items()))} band_runs_by_year={dict(sorted(_yrn.items()))} "
          f"band_seg2021_23={sum(v for y,v in _yr.items() if y<=2023)} band_seg2024_26={sum(v for y,v in _yr.items() if y>=2024)} "
          f"group_by_year={dict(sorted(_yr_all.items()))} "
          f"group_seg2021_23={sum(v for y,v in _yr_all.items() if y<=2023)} group_seg2024_26={sum(v for y,v in _yr_all.items() if y>=2024)}")
    bvals = np.array([r['supp'] for r in band], float)
    print(f"SHAPE1012 cal={cal} band_vals_desc={[int(v) for v in bvals]} band_gaps={[int(bvals[i]-bvals[i+1]) for i in range(len(bvals)-1)]} "
          f"gap_rank5_to_6={vals[4]-vals[5]} max_gap_in_band={int(max(bvals[i]-bvals[i+1] for i in range(len(bvals)-1)))} "
          f"band_top3_share_of_band={bvals[:3].sum()/bt:.4f} band_top3_share_of_group={bvals[:3].sum()/tot:.4f} "
          f"band_hhi={float(((bvals/bt)**2).sum()):.4f} band_eff_runs={1/float(((bvals/bt)**2).sum()):.4f} "
          f"closed_days_dist_band={dict(sorted(Counter(r['n_closed'] for r in band).items()))} "
          f"supp_days_dist_band={dict(sorted(Counter(r['n_supp'] for r in band).items()))} "
          f"zero_supp_runs_band={sum(1 for r in band if r['supp']==0)}")

    # ---- 1012: band gate-open day composition vs all-closed segments ----
    def pat_of(r): return ''.join('O' if x['gate_open'] else 'C' for x in r['daily'] if x is not None)
    dayrecs=[]
    for rank,r in enumerate(srt,1):
        for x in r['daily']:
            if x is None: continue
            dayrecs.append(dict(rank=rank, part=('top5' if rank<=5 else 'band'), pat=pat_of(r),
                                run_end=days[r['e']], L=r['L'], **x))
    band_days=[x for x in dayrecs if x['part']=='band']
    band_open=[x for x in band_days if x['gate_open']]
    band_closed=[x for x in band_days if not x['gate_open']]
    allclosed_ranks=[i+6 for i,r in enumerate(band) if r['n_open']==0]
    mixed_ranks=[i+6 for i,r in enumerate(band) if r['n_open']>0]
    def agg(label, xs):
        n=len(xs); raw=sum(x['raw'] for x in xs); pool=sum(x['pool'] for x in xs); supp=sum(x['supp'] for x in xs)
        maskt=sum(x['mask'] for x in xs); devs=[x['gate_dev'] for x in xs]
        assert pool+supp==raw
        print(f"AGG1012 cal={cal} subset={label} segs={len(set(x['rank'] for x in xs))} seg_days={n} "
              f"unique_dates={len(set(x['date'] for x in xs))} dup_seg_days={n-len(set(x['date'] for x in xs))} "
              f"open_days={sum(1 for x in xs if x['gate_open'])} closed_days={sum(1 for x in xs if not x['gate_open'])} "
              f"mask={maskt} drop_not_traded={sum(x['drop_nottraded'] for x in xs)} drop_lu={sum(x['drop_lu'] for x in xs)} "
              f"drop_not_elig={sum(x['drop_notelig'] for x in xs)} raw={raw} pool={pool} suppressed={supp} "
              f"pool_over_raw={pool/raw if raw else 0:.4f} supp_over_raw={supp/raw if raw else 0:.4f} "
              f"mask_per_day={maskt/n if n else 0:.4f} raw_per_day={raw/n if n else 0:.4f} "
              f"pool_per_day={pool/n if n else 0:.4f} supp_per_day={supp/n if n else 0:.4f} "
              f"zero_raw_days={sum(1 for x in xs if x['raw']==0)} pool_pos_days={sum(1 for x in xs if x['pool']>0)} "
              f"supp_pos_days={sum(1 for x in xs if x['supp']>0)} raw_desc={sorted((x['raw'] for x in xs),reverse=True)} "
              f"gate_dev_mean={float(np.mean(devs)) if devs else 0:.4f} gate_dev_median={float(np.median(devs)) if devs else 0:.4f} "
              f"gate_dev_min={min(devs) if devs else 0:.4f} gate_dev_max={max(devs) if devs else 0:.4f} "
              f"k_dist={dict(sorted(Counter(x['k'] for x in xs).items()))} "
              f"entry_year_dist={dict(sorted(Counter(int(x['date'][:4]) for x in xs).items()))} "
              f"raw_by_entry_year={dict(sorted((y,sum(x['raw'] for x in xs if int(x['date'][:4])==y)) for y in set(int(x['date'][:4]) for x in xs)))}")
        return raw,pool,supp
    agg('band_all',band_days); agg('band_open',band_open); agg('band_closed',band_closed)
    agg('band_allclosed_seg',[x for x in band_days if x['rank'] in allclosed_ranks])
    agg('band_mixed_seg',[x for x in band_days if x['rank'] in mixed_ranks])
    agg('band_mixed_open',[x for x in band_open if x['rank'] in mixed_ranks])
    agg('band_mixed_closed',[x for x in band_closed if x['rank'] in mixed_ranks])
    agg('top5_allclosed_ref',[x for x in dayrecs if x['part']=='top5'])
    agg('group_all',dayrecs)
    print(f"SEGTYPE1012 cal={cal} band_allclosed_ranks={allclosed_ranks} band_mixed_ranks={mixed_ranks} "
          f"patterns_allclosed={dict(Counter(pat_of(band[i-6]) for i in allclosed_ranks))} "
          f"patterns_mixed={dict(Counter(pat_of(band[i-6]) for i in mixed_ranks))}")
    for rank,r in enumerate(srt,1):
        if rank<=5: continue
        xs=[x for x in band_days if x['rank']==rank]
        op=[x for x in xs if x['gate_open']]; cl=[x for x in xs if not x['gate_open']]
        assert sum(x['pool'] for x in op)+sum(x['supp'] for x in cl)==r['raw_tot']
        print(f"SEG1012 cal={cal} rank={rank} run={days[r['s']]}..{days[r['e']]} L={r['L']} pat={pat_of(r)} "
              f"segtype={'allclosed' if r['n_open']==0 else 'mixed'} closed_days={len(cl)} open_days={len(op)} "
              f"mask={r['mask_tot']} raw={r['raw_tot']} pool_open_raw={sum(x['raw'] for x in op)} "
              f"supp_closed_raw={sum(x['raw'] for x in cl)} pool_share_of_seg_raw={sum(x['raw'] for x in op)/r['raw_tot'] if r['raw_tot'] else 0:.4f} "
              f"pool_share_of_band_pool={sum(x['pool'] for x in op)/sum(x['pool'] for x in band_days) if sum(x['pool'] for x in band_days) else 0:.4f} "
              f"supp_share_of_band_supp={r['supp']/bt if bt else 0:.4f} open_ks={[x['k'] for x in op]} "
              f"open_dates={[x['date'] for x in op]} open_raw_desc={sorted((x['raw'] for x in op),reverse=True)} "
              f"closed_raw_desc={sorted((x['raw'] for x in cl),reverse=True)}")
    for x in sorted(band_open,key=lambda z:(-z['pool'],z['date'],z['rank'])):
        print(f"OPENDAY1012 cal={cal} rank={x['rank']} pat={x['pat']} k={x['k']} date={x['date']} gate_date={x['gate_date']} "
              f"gate_dev={x['gate_dev']:.4f} mask_prev={x['mask']} drop_lu={x['drop_lu']} raw={x['raw']} pool={x['pool']} "
              f"pool_share_of_band_pool={x['pool']/sum(y['pool'] for y in band_days):.4f}")
    for k in range(1,6):
        xs=[x for x in band_days if x['k']==k]; op=[x for x in xs if x['gate_open']]; cl=[x for x in xs if not x['gate_open']]
        print(f"KOPEN1012 cal={cal} k={k} seg_days={len(xs)} open_days={len(op)} closed_days={len(cl)} "
              f"raw={sum(x['raw'] for x in xs)} pool={sum(x['pool'] for x in xs)} suppressed={sum(x['supp'] for x in xs)} "
              f"pool_over_raw={sum(x['pool'] for x in xs)/sum(x['raw'] for x in xs) if sum(x['raw'] for x in xs) else 0:.4f} "
              f"open_raw_per_open_day={sum(x['raw'] for x in op)/len(op) if op else 0:.4f} "
              f"closed_raw_per_closed_day={sum(x['raw'] for x in cl)/len(cl) if cl else 0:.4f}")
    for pat in sorted(set(pat_of(r) for r in band)):
        xs=[x for x in band_days if x['pat']==pat]
        print(f"PAT1012 cal={cal} pat={pat} segs={len(set(x['rank'] for x in xs))} seg_days={len(xs)} "
              f"open_days={sum(1 for x in xs if x['gate_open'])} closed_days={sum(1 for x in xs if not x['gate_open'])} "
              f"mask={sum(x['mask'] for x in xs)} raw={sum(x['raw'] for x in xs)} pool={sum(x['pool'] for x in xs)} "
              f"suppressed={sum(x['supp'] for x in xs)} pool_over_raw={sum(x['pool'] for x in xs)/sum(x['raw'] for x in xs) if sum(x['raw'] for x in xs) else 0:.4f}")
    pool_by_rank=sorted(((sum(x['pool'] for x in band_days if x['rank']==rk),rk) for rk in range(6,19)),reverse=True)
    pool_tot=sum(x['pool'] for x in band_days); supp_tot=sum(x['supp'] for x in band_days)
    pool_days_desc=sorted((x['pool'] for x in band_open),reverse=True)
    supp_days_desc=sorted((x['supp'] for x in band_closed),reverse=True)
    print(f"CONC1012 cal={cal} pool_by_rank_desc={pool_by_rank} pool_top1_share={pool_by_rank[0][0]/pool_tot:.4f} "
          f"pool_top2_share={sum(v for v,_ in pool_by_rank[:2])/pool_tot:.4f} pool_pos_segs={sum(1 for v,_ in pool_by_rank if v>0)} "
          f"pool_hhi_seg={sum((v/pool_tot)**2 for v,_ in pool_by_rank):.4f} "
          f"pool_open_day_top1_share={pool_days_desc[0]/pool_tot:.4f} pool_open_day_top3_share={sum(pool_days_desc[:3])/pool_tot:.4f} "
          f"supp_closed_day_top1_share={supp_days_desc[0]/supp_tot:.4f} supp_closed_day_top3_share={sum(supp_days_desc[:3])/supp_tot:.4f}")
    def _seg(xs,lo,hi): return sum(x['raw'] for x in xs if lo<=int(x['date'][:4])<=hi)
    print(f"SHARE1012 cal={cal} open_day_share_of_band={len(band_open)/len(band_days):.4f} "
          f"allclosed_supp_share_of_band_supp={sum(x['supp'] for x in band_days if x['rank'] in allclosed_ranks)/supp_tot:.4f} "
          f"mixed_supp_share_of_band_supp={sum(x['supp'] for x in band_days if x['rank'] in mixed_ranks)/supp_tot:.4f} "
          f"coooo_pool_share_of_band_pool={sum(x['pool'] for x in band_days if x['pat'].startswith('COOO'))/pool_tot:.4f} "
          f"pool_entry_seg2021_23={_seg(band_open,2021,2023)} pool_entry_seg2024_26={_seg(band_open,2024,2026)} "
          f"supp_entry_seg2021_23={_seg(band_closed,2021,2023)} supp_entry_seg2024_26={_seg(band_closed,2024,2026)} "
          f"band_raw_entry_seg2021_23={_seg(band_days,2021,2023)} band_raw_entry_seg2024_26={_seg(band_days,2024,2026)}")
    exp1012={'A':dict(days=65,open=18,closed=47,raw=127,pool=36,supp=91,allclosed=6,mixed=7),
             'B':dict(days=64,open=17,closed=47,raw=118,pool=38,supp=80,allclosed=6,mixed=7)}[cal]
    assert len(band_days)==exp1012['days'] and len(band_open)==exp1012['open'] and len(band_closed)==exp1012['closed']
    assert sum(x['raw'] for x in band_days)==exp1012['raw'] and pool_tot==exp1012['pool'] and supp_tot==exp1012['supp']
    assert len(allclosed_ranks)==exp1012['allclosed'] and len(mixed_ranks)==exp1012['mixed']
    assert all(x['pool']==x['raw'] and x['supp']==0 for x in band_open)
    assert all(x['supp']==x['raw'] and x['pool']==0 for x in band_closed)
    print(f"IDENT1012 cal={cal} assert_ok band_days/open/closed raw=pool+supp allclosed6+mixed7 open_pool=raw closed_supp=raw")

    # ---- 1012: COOOO concentrated segs vs rest of band, per-seg per-day ----
    conc_ranks=[i+6 for i,r in enumerate(band) if pat_of(r).startswith('COOO')]
    rest_ranks=[i+6 for i,r in enumerate(band) if not pat_of(r).startswith('COOO')]
    conc_days=[x for x in band_days if x['rank'] in conc_ranks]
    rest_days=[x for x in band_days if x['rank'] in rest_ranks]
    rest_allclosed=[x for x in rest_days if x['rank'] in allclosed_ranks]
    rest_mixed=[x for x in rest_days if x['rank'] in mixed_ranks]
    def agg2(label,xs):
        n=len(xs); raw=sum(x['raw'] for x in xs); pool=sum(x['pool'] for x in xs); supp=sum(x['supp'] for x in xs)
        maskt=sum(x['mask'] for x in xs); devs=[x['gate_dev'] for x in xs]
        op=[x for x in xs if x['gate_open']]; cl=[x for x in xs if not x['gate_open']]
        assert pool+supp==raw
        print(f"AGG1012 cal={cal} subset={label} ranks={sorted(set(x['rank'] for x in xs))} segs={len(set(x['rank'] for x in xs))} seg_days={n} "
              f"unique_dates={len(set(x['date'] for x in xs))} dup={n-len(set(x['date'] for x in xs))} open_days={len(op)} closed_days={len(cl)} "
              f"mask={maskt} drop_not_traded={sum(x['drop_nottraded'] for x in xs)} drop_lu={sum(x['drop_lu'] for x in xs)} drop_not_elig={sum(x['drop_notelig'] for x in xs)} "
              f"raw={raw} pool={pool} suppressed={supp} pool_over_raw={pool/raw if raw else 0:.4f} "
              f"share_band_raw={raw/sum(y['raw'] for y in band_days):.4f} share_band_pool={pool/pool_tot if pool_tot else 0:.4f} share_band_supp={supp/supp_tot if supp_tot else 0:.4f} share_band_mask={maskt/sum(y['mask'] for y in band_days):.4f} "
              f"mask_per_day={maskt/n if n else 0:.4f} raw_per_day={raw/n if n else 0:.4f} pool_per_open_day={pool/len(op) if op else 0:.4f} supp_per_closed_day={supp/len(cl) if cl else 0:.4f} "
              f"open_mask_per_day={sum(x['mask'] for x in op)/len(op) if op else 0:.4f} closed_mask_per_day={sum(x['mask'] for x in cl)/len(cl) if cl else 0:.4f} "
              f"zero_raw_days={sum(1 for x in xs if x['raw']==0)} zero_mask_days={sum(1 for x in xs if x['mask']==0)} pool_pos_days={sum(1 for x in xs if x['pool']>0)} supp_pos_days={sum(1 for x in xs if x['supp']>0)} "
              f"mask_desc={sorted((x['mask'] for x in xs),reverse=True)} raw_desc={sorted((x['raw'] for x in xs),reverse=True)} pool_open_desc={sorted((x['pool'] for x in op),reverse=True)} "
              f"gate_dev_mean={float(np.mean(devs)) if devs else 0:.4f} gate_dev_median={float(np.median(devs)) if devs else 0:.4f} gate_dev_min={min(devs) if devs else 0:.4f} gate_dev_max={max(devs) if devs else 0:.4f} "
              f"open_dev_mean={float(np.mean([x['gate_dev'] for x in op])) if op else 0:.4f} open_dev_median={float(np.median([x['gate_dev'] for x in op])) if op else 0:.4f} "
              f"closed_dev_mean={float(np.mean([x['gate_dev'] for x in cl])) if cl else 0:.4f} closed_dev_median={float(np.median([x['gate_dev'] for x in cl])) if cl else 0:.4f} "
              f"k_open_dist={dict(sorted(Counter(x['k'] for x in op).items()))} entry_year_dist={dict(sorted(Counter(int(x['date'][:4]) for x in xs).items()))} "
              f"pool_by_entry_year={dict(sorted((y,sum(x['pool'] for x in xs if int(x['date'][:4])==y)) for y in set(int(x['date'][:4]) for x in xs)))} "
              f"raw_by_entry_year={dict(sorted((y,sum(x['raw'] for x in xs if int(x['date'][:4])==y)) for y in set(int(x['date'][:4]) for x in xs)))}")
    agg2('coooo_conc',conc_days); agg2('rest_band',rest_days); agg2('rest_allclosed',rest_allclosed); agg2('rest_mixed_noncoooo',rest_mixed)
    agg2('coooo_open',[x for x in conc_days if x['gate_open']]); agg2('coooo_closed_k1',[x for x in conc_days if not x['gate_open']])
    agg2('rest_open',[x for x in rest_days if x['gate_open']]); agg2('rest_closed',[x for x in rest_days if not x['gate_open']])
    print(f"CONCRANKS1012 cal={cal} conc_ranks={conc_ranks} conc_pats={[pat_of(band[i-6]) for i in conc_ranks]} rest_ranks={rest_ranks}")
    for rank in conc_ranks+rest_ranks:
        r=band[rank-6]; xs=[x for x in band_days if x['rank']==rank]
        op=[x for x in xs if x['gate_open']]
        print(f"SEG1012 cal={cal} group={'COOOO' if rank in conc_ranks else 'REST'} rank={rank} run={days[r['s']]}..{days[r['e']]} L={r['L']} pat={pat_of(r)} "
              f"win={xs[0]['date']}..{xs[-1]['date']} seg_days={len(xs)} open_days={len(op)} mask_seq={'/'.join(str(x['mask']) for x in xs)} raw_seq={'/'.join(str(x['raw']) for x in xs)} "
              f"pool_seq={'/'.join(str(x['pool']) for x in xs)} supp_seq={'/'.join(str(x['supp']) for x in xs)} mask={r['mask_tot']} raw={r['raw_tot']} pool={r['pool_tot']} suppressed={r['supp']} "
              f"pool_share_band_pool={r['pool_tot']/pool_tot if pool_tot else 0:.4f} pool_share_conc_pool={r['pool_tot']/sum(x['pool'] for x in conc_days) if rank in conc_ranks and sum(x['pool'] for x in conc_days) else 0:.4f} "
              f"mask_per_day={r['mask_tot']/len(xs):.4f} pool_per_open_day={r['pool_tot']/len(op) if op else 0:.4f} zero_raw_days={sum(1 for x in xs if x['raw']==0)} "
              f"gate_dev_seq={'/'.join(format(x['gate_dev'],'.4f') for x in xs)} drop_lu={r['drop_lu']}")
        for x in xs:
            print(f"DAY1012 cal={cal} group={'COOOO' if rank in conc_ranks else 'REST'} rank={rank} pat={x['pat']} k={x['k']} date={x['date']} mask_date={x['mask_date']} "
                  f"gate={'open' if x['gate_open'] else 'closed'} gate_date={x['gate_date']} gate_dev={x['gate_dev']:.4f} mask_prev={x['mask']} "
                  f"after_traded={x['after_traded']} after_not_lu={x['after_notlu']} after_elig={x['after_elig']} drop_lu={x['drop_lu']} drop_not_elig={x['drop_notelig']} "
                  f"raw={x['raw']} pool={x['pool']} suppressed={x['supp']} pool_share_band_pool={x['pool']/pool_tot if pool_tot else 0:.4f}")
    for k in range(1,6):
        for label,xs0 in (('coooo',conc_days),('rest',rest_days)):
            xs=[x for x in xs0 if x['k']==k]
            print(f"K1012 cal={cal} group={label} k={k} seg_days={len(xs)} open_days={sum(1 for x in xs if x['gate_open'])} mask={sum(x['mask'] for x in xs)} "
                  f"mask_per_day={sum(x['mask'] for x in xs)/len(xs) if xs else 0:.4f} raw={sum(x['raw'] for x in xs)} pool={sum(x['pool'] for x in xs)} suppressed={sum(x['supp'] for x in xs)} "
                  f"mask_seq_by_rank={'/'.join(str(x['mask']) for x in sorted(xs,key=lambda z:z['rank']))} pool_seq_by_rank={'/'.join(str(x['pool']) for x in sorted(xs,key=lambda z:z['rank']))}")
    conc_pool=sum(x['pool'] for x in conc_days); rest_pool=sum(x['pool'] for x in rest_days)
    conc_pool_by_seg=sorted(((sum(x['pool'] for x in conc_days if x['rank']==rk),rk) for rk in conc_ranks),reverse=True)
    print(f"CONC1012 cal={cal} conc_pool={conc_pool} rest_pool={rest_pool} conc_share_band_pool={conc_pool/pool_tot:.4f} "
          f"conc_pool_by_seg_desc={conc_pool_by_seg} conc_top1_share_conc={conc_pool_by_seg[0][0]/conc_pool if conc_pool else 0:.4f} "
          f"conc_top2_share_conc={sum(v for v,_ in conc_pool_by_seg[:2])/conc_pool if conc_pool else 0:.4f} conc_hhi_within={sum((v/conc_pool)**2 for v,_ in conc_pool_by_seg) if conc_pool else 0:.4f} "
          f"conc_open_days={sum(1 for x in conc_days if x['gate_open'])} rest_open_days={sum(1 for x in rest_days if x['gate_open'])} "
          f"conc_pool_per_open_day={conc_pool/sum(1 for x in conc_days if x['gate_open']):.4f} rest_pool_per_open_day={rest_pool/sum(1 for x in rest_days if x['gate_open']) if sum(1 for x in rest_days if x['gate_open']) else 0:.4f} "
          f"conc_mask_per_day={sum(x['mask'] for x in conc_days)/len(conc_days):.4f} rest_mask_per_day={sum(x['mask'] for x in rest_days)/len(rest_days):.4f}")
    exp1012={'A':dict(conc_ranks=[13,17,18],conc_days=15,conc_open=12,conc_mask=38,conc_raw=38,conc_pool=32,conc_supp=6,
                      rest_days=50,rest_open=6,rest_mask=93,rest_raw=89,rest_pool=4,rest_supp=85),
             'B':dict(conc_ranks=None,conc_days=None,conc_open=None,conc_mask=None,conc_raw=None,conc_pool=29,conc_supp=None,
                      rest_days=None,rest_open=None,rest_mask=None,rest_raw=None,rest_pool=9,rest_supp=None)}[cal]
    if cal=='A':
        assert conc_ranks==exp1012['conc_ranks'] and len(conc_days)==15 and sum(1 for x in conc_days if x['gate_open'])==12
        assert sum(x['mask'] for x in conc_days)==38 and sum(x['raw'] for x in conc_days)==38 and conc_pool==32 and sum(x['supp'] for x in conc_days)==6
        assert len(rest_days)==50 and sum(1 for x in rest_days if x['gate_open'])==6 and sum(x['mask'] for x in rest_days)==93
        assert sum(x['raw'] for x in rest_days)==89 and rest_pool==4 and sum(x['supp'] for x in rest_days)==85
        assert [sum(x['pool'] for x in conc_days if x['rank']==rk) for rk in (13,17,18)]==[18,3,11]
    else:
        assert len(conc_ranks)==3 and conc_pool==29 and rest_pool==9, (conc_ranks,conc_pool,rest_pool)
    assert conc_pool+rest_pool==pool_tot and len(conc_days)+len(rest_days)==len(band_days)
    assert sum(x['raw'] for x in conc_days)+sum(x['raw'] for x in rest_days)==sum(x['raw'] for x in band_days)
    print(f"IDENT1012 cal={cal} assert_ok coooo_vs_rest conc+rest=band pool/raw/days")

    print(f"IDENT1012 cal={cal} assert_ok vals_desc group_total band13 funnel supp=closed_raw supp+pool=raw mask-drop=raw")

print("ANCHOR1012 cited_not_recomputed 947/952/978/982/997 cal=A term_med(0.25/0.5/1%)=3.1533/2.5678/1.6957 "
      "p10p90_0.5=2.2130/2.9891 mdd_med=-0.1933/-0.2157/-0.2863 seg=1.1748/2.1858 "
      "yearly=0.9568/1.1758/1.0483/1.1343/1.8485/1.0405 weekly304_t=2.072 bench=1.3572 diff_t=1.345 "
      "roll24m=1.1250/1.2326/1.1891/2.0968; cal=B term_med=2.4714/1.9978/1.3029 p10p90_0.5=1.7411/2.2738 "
      "mdd_med=-0.2169/-0.2458/-0.3302 seg=1.0942/1.8259 weekly_t=1.436 diff_t_vs_bench=0.801 "
      "roll24m=1.1289/1.1868/1.2633/1.6729")
print("TRIALS1012 trials=1 descriptive only, no tuning, no scan, no filter/rule")
print("NOTE1012 A primary, B parallel, 875/952 gate timing undecided; band runs selected by full-sample ranking, "
      "5 post days within a run not independent, no inference; mask pool cause unverified; "
      "12-09..11 isST placeholder unverified; paper only, no orders")
print("DONE1012")
