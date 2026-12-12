#!/usr/bin/env python3
"""978 冷门whipsaw段末关组suppressed日构成: 关组段后1-5日门关但mask>0日逐日计数/mask分布与开组对照, 只描述.
复用973引擎口径(引擎段逐字复用973 run.py, 仅标签973->978): above[D]=主板等权lvl>MA20同日收盘;
段=极大连续翻转日串, whipsaw=L>=2, 共32段/82日(断言); 段末开14/关18(断言, A=above[e], B=above[e-1]).
A主口径poolA=mask[D-1]&traded[D]&~luS[D]&elig[D](above[D]开才计); B并列口径poolB无elig[D](above[D-1]开才计, 875/952门时点未定版).
raw=门前候选(mask[D-1]过滤后、门开关前), pool=gate?raw:0, suppressed量=raw-pool(978定义).
suppressed日(主定义)=段后窗内门关且raw>0, 即suppressed量>0之日; mask>0口径=门关且mask[D-1]>0,
两者差=门关且mask>0但raw=0日(mask候选当日全被traded/~luS(/elig)滤掉, 未被门机械零化任何raw).
因raw为mask[D-1]子集, raw>0必mask>0(逐日断言raw<=mask), 故mask口径恒>=raw口径.
逐k=1..5+窗1-5, 关组为主、开组同口径对照、全体=all; 计数/占比/raw与mask分布(直方图+均值/中位/min/max)/
suppressed总量与份额; 恒等式断言: 日数=门开+门关, 门关=suppressed日+门关raw0日,
门关mask>0日=suppressed日+门关mask>0raw0日, suppressed总量=门关raw总量, 窗=逐k和, 开+关=全体.
越出面板/入场窗计数后剔除, 落入另一段/孤立翻转不剔除并计数, 窗内重复日按段-日计并报unique/dup.
对照段内/非段/孤立/非翻转同口径suppressed构成(978锚断言). mask/elig同952/958/963/973.
12-09..11 isST占位False未核实. trials=1零调参零扫描不立过滤, 纸面不下单. 终值锚引947/952/958/963/968/973既有, 不重跑回测."""
import os, hashlib, warnings
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
SRC = os.path.expanduser('~/workspace/helper942')
CACHE, BS = f'{SRC}/cache_full5_v3_ext.npz', f'{SRC}/bs_aligned_v3_ext.npz'
for f in (CACHE, BS):
    print(f"MANIFEST978 {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(CACHE); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(BS); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"PANEL978 {T}x{N} {days[0]}..{days[-1]} main={int(main.sum())} ext_isST_unverified=2026-12-09..2026-12-11")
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
print(f"GATE978 ma20_first_finite={days[19]} A_flip_computable={days[g0]}..{days[-1]} n_days={T-g0} "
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
    print(f"RUN978 cal={cal} computable_days={T-lo} flips={int(flip[lo:].sum())} runs={len(rr)} "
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
print(f"SUPPLY978 entry_window={days[S]}..{days[e_end]} entry_days={len(entry)} "
      f"poolA_total={int(poolA.sum())} poolA_per_day={poolA.mean():.4f} "
      f"poolB_total={int(poolB.sum())} poolB_per_day={poolB.mean():.4f} mask_prev_per_day={mask_prev.mean():.4f}")

import datetime as _dt
assert (rawA <= mask_prev).all() and (rawB <= mask_prev).all(), "raw subset of mask_prev"
# 973 POST 锚: (cal,group,klab)->(days,pool_total,n_gate_closed,mask_per_day,raw_per_day,suppressed_per_day)
EXPECT973 = {
 ('A','open','post1'):(14,103,0,7.5714,7.3571,0.0000), ('A','closed','post1'):(18,0,18,6.3889,6.3333,6.3333),
 ('A','open','post2'):(14,85,1,7.0714,7.0000,0.9286), ('A','closed','post2'):(18,9,12,5.1667,4.8333,4.3333),
 ('A','open','post3'):(14,72,2,5.4286,5.4286,0.2857), ('A','closed','post3'):(18,8,15,5.0000,5.0000,4.5556),
 ('A','open','post4'):(14,83,1,6.2143,6.0000,0.0714), ('A','closed','post4'):(18,7,15,4.0556,3.9444,3.5556),
 ('A','open','post5'):(14,63,4,5.4286,5.2857,0.7857), ('A','closed','post5'):(18,12,12,3.6111,3.5000,2.8333),
 ('A','open','win1_5'):(70,406,8,6.3429,6.2143,0.4143), ('A','closed','win1_5'):(90,36,72,4.8444,4.7222,4.3222),
 ('B','open','post1'):(14,98,0,7.0714,7.0000,0.0000), ('B','closed','post1'):(18,0,18,5.1667,4.8333,4.8333),
 ('B','open','post2'):(14,67,1,5.4286,5.4286,0.6429), ('B','closed','post2'):(18,13,12,5.0000,5.0000,4.2778),
 ('B','open','post3'):(14,82,2,6.2143,6.0000,0.1429), ('B','closed','post3'):(18,7,15,4.0556,3.9444,3.5556),
 ('B','open','post4'):(14,73,1,5.4286,5.2857,0.0714), ('B','closed','post4'):(18,10,15,3.6111,3.5000,2.9444),
 ('B','open','post5'):(14,77,4,6.4286,6.3571,0.8571), ('B','closed','post5'):(17,8,12,3.2941,3.1765,2.7059),
 ('B','open','win1_5'):(70,397,8,6.1143,6.0143,0.3429), ('B','closed','win1_5'):(89,38,72,4.2360,4.1011,3.6742)}
EXPECT_BASE = {('A','whipsaw'):(82,2.9634), ('A','non_whipsaw'):(1358,3.9941),
          ('A','isolated'):(77,3.1558), ('A','nonflip'):(1281,4.0445),
          ('B','whipsaw'):(82,3.6098), ('B','non_whipsaw'):(1358,4.0331),
          ('B','isolated'):(77,3.2208), ('B','nonflip'):(1281,4.0820)}

def stats(x):
    x = np.asarray(x, float)
    if len(x) == 0: return (float('nan'),)*4
    return float(x.mean()), float(np.median(x)), float(x.min()), float(x.max())

def comp(ts, pool, raw, gate):
    idx = np.array([t-S for t in ts], int)
    p, r, g, m = pool[idx], raw[idx], gate[idx], mask_prev[idx]
    assert (r <= m).all() and (p == np.where(g, r, 0)).all()
    cl, op = ~g, g
    supp = cl & (r > 0)                      # 主定义: 门关且raw>0
    mpos_cl = cl & (m > 0)                   # mask口径: 门关且mask>0
    mpos_raw0 = cl & (m > 0) & (r == 0)      # 两口径差
    both0 = cl & (m == 0)
    d = dict(n=len(idx), uniq=len(set(ts)), pool_tot=int(p.sum()), pool=p.mean() if len(idx) else float('nan'),
             mask=m.mean() if len(idx) else float('nan'), raw=r.mean() if len(idx) else float('nan'),
             raw_tot=int(r.sum()), mask_tot=int(m.sum()),
             n_open=int(op.sum()), n_closed=int(cl.sum()),
             n_supp=int(supp.sum()), supp_tot=int((r-p).sum()),
             n_mpos_closed=int(mpos_cl.sum()), n_mpos_raw0=int(mpos_raw0.sum()),
             n_closed_raw0=int((cl & (r == 0)).sum()), n_both0=int(both0.sum()),
             n_rawpos=int((r > 0).sum()), n_maskpos=int((m > 0).sum()),
             raw_closed_tot=int(r[cl].sum()), mask_closed_tot=int(m[cl].sum()),
             mask_supp_tot=int(m[supp].sum()), mask_mposraw0_tot=int(m[mpos_raw0].sum()),
             supp_raw=stats(r[supp]), supp_mask=stats(m[supp]),
             closed_raw=stats(r[cl]), closed_mask=stats(m[cl]),
             open_raw=stats(r[op]), open_mask=stats(m[op]),
             supp_raw_hist=dict(sorted(Counter(r[supp].tolist()).items())),
             supp_mask_hist=dict(sorted(Counter(m[supp].tolist()).items())),
             closed_raw_hist=dict(sorted(Counter(r[cl].tolist()).items())),
             closed_mask_hist=dict(sorted(Counter(m[cl].tolist()).items())))
    # 恒等式
    assert d['n'] == d['n_open'] + d['n_closed']
    assert d['n_closed'] == d['n_supp'] + d['n_closed_raw0']
    assert d['n_mpos_closed'] == d['n_supp'] + d['n_mpos_raw0'], "mask口径=raw口径+mask>0raw0"
    assert d['n_closed_raw0'] == d['n_mpos_raw0'] + d['n_both0']
    assert d['supp_tot'] == d['raw_closed_tot'] == int(r[supp].sum())
    assert d['mask_closed_tot'] == d['mask_supp_tot'] + d['mask_mposraw0_tot']
    return d

def fmt4(x): return f"{x:.4f}"
def line(tag, cal, lab, d, extra=""):
    n, nc = d['n'], d['n_closed']
    print(f"{tag} cal={cal} cat={lab} days={n} unique_days={d['uniq']} pool_total={d['pool_tot']} "
          f"pool_per_day={d['pool']:.4f} mask_per_day={d['mask']:.4f} raw_per_day={d['raw']:.4f} "
          f"n_gate_open={d['n_open']} n_gate_closed={nc} gate_closed_share={nc/n if n else float('nan'):.4f} "
          f"n_supp_day_rawpos={d['n_supp']} supp_share_of_days={d['n_supp']/n if n else float('nan'):.4f} "
          f"supp_share_of_closed={d['n_supp']/nc if nc else float('nan'):.4f} "
          f"n_maskpos_closed={d['n_mpos_closed']} maskpos_share_of_closed={d['n_mpos_closed']/nc if nc else float('nan'):.4f} "
          f"n_maskpos_raw0_closed={d['n_mpos_raw0']} n_closed_raw0={d['n_closed_raw0']} n_closed_mask0={d['n_both0']} "
          f"n_rawpos_all={d['n_rawpos']} n_maskpos_all={d['n_maskpos']} "
          f"suppressed_total={d['supp_tot']} suppressed_per_day={d['supp_tot']/n if n else float('nan'):.4f} "
          f"suppressed_per_supp_day={d['supp_tot']/d['n_supp'] if d['n_supp'] else float('nan'):.4f} "
          f"suppressed_per_closed_day={d['supp_tot']/nc if nc else float('nan'):.4f} "
          f"raw_total={d['raw_tot']} supp_share_of_raw_total={d['supp_tot']/d['raw_tot'] if d['raw_tot'] else float('nan'):.4f} "
          f"mask_total={d['mask_tot']} mask_on_supp_days={d['mask_supp_tot']} "
          f"mask_on_maskpos_raw0_days={d['mask_mposraw0_tot']} "
          f"supp_day_raw_mean_med_min_max={d['supp_raw'][0]:.4f}/{d['supp_raw'][1]:.1f}/{d['supp_raw'][2]:.0f}/{d['supp_raw'][3]:.0f} "
          f"supp_day_mask_mean_med_min_max={d['supp_mask'][0]:.4f}/{d['supp_mask'][1]:.1f}/{d['supp_mask'][2]:.0f}/{d['supp_mask'][3]:.0f} "
          f"closed_day_raw_mean_med={d['closed_raw'][0]:.4f}/{d['closed_raw'][1]:.1f} "
          f"closed_day_mask_mean_med={d['closed_mask'][0]:.4f}/{d['closed_mask'][1]:.1f} "
          f"open_day_raw_mean_med={d['open_raw'][0]:.4f}/{d['open_raw'][1]:.1f} "
          f"open_day_mask_mean_med={d['open_mask'][0]:.4f}/{d['open_mask'][1]:.1f} {extra}")
    print(f"DIST978 cal={cal} cat={lab} supp_day_raw_hist={d['supp_raw_hist']} supp_day_mask_hist={d['supp_mask_hist']} "
          f"closed_day_raw_hist={d['closed_raw_hist']} closed_day_mask_hist={d['closed_mask_hist']}")

for cal, pool, raw, gate in (('A', poolA, rawA, above[entry]), ('B', poolB, rawB, above[entry-1])):
    flip, rr, whip = CAL[cal]['flip'], CAL[cal]['runs'], CAL[cal]['whip']
    in_whip = np.zeros(T, bool); in_iso = np.zeros(T, bool)
    for s, e in rr:
        if e-s+1 >= 2: in_whip[s:e+1] = True
        else: in_iso[s] = True
    def end_gate(e, cal=cal): return bool(above[e]) if cal == 'A' else bool(above[e-1])
    groups = {'open': [(s, e) for s, e in whip if end_gate(e)],
              'closed': [(s, e) for s, e in whip if not end_gate(e)]}
    assert len(groups['open']) == 14 and len(groups['closed']) == 18, \
        f"973 endgate alignment {cal} {len(groups['open'])}/{len(groups['closed'])} vs 14/18"
    wk = lambda e: _dt.date.fromisoformat(days[e]).isocalendar()[:2]
    print(f"ENDGATE978 cal={cal} runs_end_gate_open=14 runs_end_gate_closed=18 assert_973_ok "
          f"open_end_weeks_unique={len(set(wk(e) for s,e in groups['open']))} "
          f"closed_end_weeks_unique={len(set(wk(e) for s,e in groups['closed']))} "
          f"all_end_weeks_unique={len(set(wk(e) for s,e in whip))}")
    for lab, sel in (('whipsaw', in_whip[entry]), ('non_whipsaw', ~in_whip[entry]),
                     ('isolated', in_iso[entry]), ('nonflip', ~flip[entry])):
        ts = [int(t) for t in entry[sel]]; d = comp(ts, pool, raw, gate)
        line('BASE978', cal, lab, d)
        en, em = EXPECT_BASE[(cal, lab)]
        assert d['n'] == en and round(d['pool'], 4) == em, f"973 base align {cal} {lab}"

    def collect(runs, ks):
        ts, cnt = [], Counter()
        for s, e in runs:
            for k in ks:
                t = e + k; cnt['attempted'] += 1
                if t >= T: cnt['out_of_panel'] += 1; continue
                if t < S or t > e_end: cnt['out_of_entry'] += 1; continue
                ts.append(t); cnt['counted'] += 1
                if in_whip[t]: cnt['in_other_whipsaw'] += 1
                elif in_iso[t]: cnt['in_isolated_flip'] += 1
                else: cnt['in_nonflip'] += 1
        cnt['dup_extra'] = len(ts) - len(set(ts))
        return ts, cnt
    def cnt_str(cnt):
        return (f"attempted={cnt['attempted']} out_of_panel={cnt['out_of_panel']} out_of_entry={cnt['out_of_entry']} "
                f"in_other_whipsaw={cnt['in_other_whipsaw']} in_isolated_flip={cnt['in_isolated_flip']} "
                f"in_nonflip={cnt['in_nonflip']} dup_extra={cnt['dup_extra']}")

    res = {}
    for klab, ks in [('post1',[1]),('post2',[2]),('post3',[3]),('post4',[4]),('post5',[5]),
                     ('win1_5',[1,2,3,4,5])]:
        for gname in ('closed','open','all'):
            runs = whip if gname == 'all' else groups[gname]
            ts, cnt = collect(runs, ks); d = comp(ts, pool, raw, gate); res[(gname, klab)] = d
            line('SUPP978', cal, f'end_{gname}_{klab}', d, extra=f"runs={len(runs)} {cnt_str(cnt)}")
            if gname != 'all':
                en, ep, enc, em, er, es = EXPECT973[(cal, gname, klab)]
                assert d['n'] == en and d['pool_tot'] == ep and d['n_closed'] == enc \
                    and round(d['mask'],4) == em and round(d['raw'],4) == er \
                    and round(d['supp_tot']/d['n'],4) == es, f"973 post align {cal} {gname} {klab}"
        o, c, a = res[('open',klab)], res[('closed',klab)], res[('all',klab)]
        for key in ('n','n_open','n_closed','n_supp','n_mpos_closed','n_mpos_raw0','n_closed_raw0',
                    'supp_tot','raw_tot','mask_tot','pool_tot'):
            assert o[key] + c[key] == a[key], f"open+closed=all {cal} {klab} {key}"
        print(f"DIFF978 cal={cal} cat={klab} closed_minus_open_supp_days={c['n_supp']-o['n_supp']} "
              f"supp_share_of_days_diff={c['n_supp']/c['n']-o['n_supp']/o['n']:+.4f} "
              f"suppressed_per_day_diff={c['supp_tot']/c['n']-o['supp_tot']/o['n']:+.4f} "
              f"suppressed_total_closed={c['supp_tot']} suppressed_total_open={o['supp_tot']} "
              f"closed_share_of_all_suppressed={c['supp_tot']/a['supp_tot'] if a['supp_tot'] else float('nan'):.4f} "
              f"closed_share_of_all_supp_days={c['n_supp']/a['n_supp'] if a['n_supp'] else float('nan'):.4f} "
              f"maskpos_closed_diff={c['n_mpos_closed']-o['n_mpos_closed']} "
              f"supp_day_raw_mean_diff={c['supp_raw'][0]-o['supp_raw'][0]:+.4f} "
              f"supp_day_mask_mean_diff={c['supp_mask'][0]-o['supp_mask'][0]:+.4f}")
    for gname in ('closed','open','all'):
        w = res[(gname,'win1_5')]
        for key in ('n','n_closed','n_supp','n_mpos_closed','n_mpos_raw0','supp_tot','raw_tot','mask_tot'):
            assert w[key] == sum(res[(gname,f'post{k}')][key] for k in range(1,6)), \
                f"win=sum_k {cal} {gname} {key}"
    print(f"IDENT978 cal={cal} assert_ok n=open+closed closed=supp+closed_raw0 "
          f"maskpos_closed=supp+maskpos_raw0 closed_raw0=maskpos_raw0+mask0 "
          f"suppressed_total=closed_raw_total win1_5=sum_post1_5 open+closed=all raw_le_mask_all_entry")
    # 集中度: 各组窗1-5逐段suppressed日数/量
    for gname in ('closed','open'):
        runs = groups[gname]; per_day, per_tot = [], []
        for s, e in runs:
            ts = [e+k for k in range(1,6) if S <= e+k <= e_end]
            idx = [t-S for t in ts]
            per_day.append(int(((~gate[idx]) & (raw[idx] > 0)).sum()))
            per_tot.append(int((raw[idx]-pool[idx]).sum()))
        imax = int(np.argmax(per_tot))
        print(f"CONC978 cal={cal} cat=end_{gname}_win1_5 runs={len(runs)} "
              f"runs_with_supp_day={sum(1 for x in per_day if x>0)} supp_days_per_run_dist={dict(sorted(Counter(per_day).items()))} "
              f"supp_total_per_run_median={float(np.median(per_tot)):.1f} max_run_suppressed_total={per_tot[imax]} "
              f"max_run={days[runs[imax][0]]}..{days[runs[imax][1]]} "
              f"max_run_share={per_tot[imax]/sum(per_tot) if sum(per_tot) else float('nan'):.4f} "
              f"win_suppressed_total={sum(per_tot)} win_supp_days={sum(per_day)}")
        assert sum(per_tot) == res[(gname,'win1_5')]['supp_tot'] and sum(per_day) == res[(gname,'win1_5')]['n_supp']
    # 两段/逐年: 按段结束年, 各组窗1-5
    for lab, pred in [('seg2021_23', lambda e: 2021 <= yrs_all[e] <= 2023),
                      ('seg2024_26', lambda e: 2024 <= yrs_all[e] <= 2026)] + \
                     [(str(y), (lambda y: lambda e: yrs_all[e] == y)(y)) for y in range(2021, 2027)]:
        for gname in ('closed','open'):
            runs = [(s, e) for s, e in groups[gname] if pred(e)]
            if not runs:
                print(f"SEG978 cal={cal} cat={lab}_end_{gname}_win1_5 runs=0 days=0"); continue
            ts, cnt = collect(runs, [1,2,3,4,5]); d = comp(ts, pool, raw, gate)
            line('SEG978', cal, f'{lab}_end_{gname}_win1_5', d, extra=f"runs={len(runs)} {cnt_str(cnt)}")

print("ANCHOR978 cited_not_recomputed 947/952/958/963/968/973 cal=A term_med(0.25/0.5/1%)=3.1533/2.5678/1.6957 "
      "p10p90_0.5=2.2130/2.9891 mdd_med=-0.1933/-0.2157/-0.2863 seg=1.1748/2.1858 "
      "yearly=0.9568/1.1758/1.0483/1.1343/1.8485/1.0405 weekly304_t=2.072 bench=1.3572 diff_t=1.345 "
      "roll24m=1.1250/1.2326/1.1891/2.0968; cal=B term_med=2.4714/1.9978/1.3029 p10p90_0.5=1.7411/2.2738 "
      "mdd_med=-0.2169/-0.2458/-0.3302 seg=1.0942/1.8259 weekly_t=1.436 diff_t_vs_bench=0.801 "
      "roll24m=1.1289/1.1868/1.2633/1.6729")
print("TRIALS978 trials=1 descriptive only, no tuning, no scan, no filter/rule")
print("NOTE978 A primary, B parallel, 875/952 gate timing undecided; suppressed_day=gate_closed&raw>0 (973 raw=pre-gate, "
      "suppressed=raw-pool), maskpos_closed=gate_closed&mask_prev>0, diff=mask>0&raw=0 days filtered before gate; "
      "raw subset of mask_prev asserted so mask caliber >= raw caliber; open14/closed18 asserted vs 973; "
      "post1 gate equals end gate mechanically; overlap days kept and counted, out-of-panel excluded; "
      "runs=32 small sample, post days within a run not independent; 12-09..11 isST placeholder unverified; "
      "paper only, no orders")
print("DONE978")
