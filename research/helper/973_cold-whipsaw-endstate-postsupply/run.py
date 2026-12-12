#!/usr/bin/env python3
"""973 冷门whipsaw段末门状态与段后供给: 段末开14段vs关18段段后1-5日逐日拆分, 只描述.
复用968/963口径/数据/引擎(引擎段逐字复用968 run.py): above[D]=主板等权lvl>MA20同日收盘;
段=极大连续翻转日串, whipsaw=L>=2, 共32段/82日(断言). A主口径翻转日above[D]!=above[D-1],
poolA=mask[D-1]&traded[D]&~luS[D]&elig[D](above[D]开才计, 关则机械记0);
B并列口径(875/952门时点未定版)翻转入场日above[D-1]!=above[D-2](后移1日),
poolB=mask[D-1]&traded[D]&~luS[D](above[D-1]开才计).
段末门状态: A=above[e], B=above[e-1](该段末入场日所用门); 断言开14/关18(968 ENDGATE).
段后第k日=e+k(k=1..5逐日+窗1-5); 越出面板/入场窗计数后剔除, 落入另一段/孤立翻转不剔除并计数,
窗内重复日主口径按段-日计并报unique/dup.
机械效应与供给差分开记: raw=门前候选数(mask过滤后、门开关前), pool=gate? raw:0,
suppressed=raw-pool=门关日被机械零化的raw日均; 两组pool差 = raw差(供给差) + (关组suppressed-开组suppressed)(机械差),
恒等式逐项断言. 另报门开日条件pool/raw/mask、门关日raw/mask, 及mask[D-1]日均差(更上游供给).
对照: 段内(全体及按段末门分组的本组段内日)/非段/孤立/非翻转(963/968锚断言).
mask/elig同952/958/963. 12-09..11 isST占位False未核实. trials=1零调参零扫描不立过滤, 纸面不下单.
终值等P2锚引947/952/958/963/968既有数, 本脚本不重跑回测."""
import os, hashlib, warnings
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
SRC = os.path.expanduser('~/workspace/helper942')
CACHE, BS = f'{SRC}/cache_full5_v3_ext.npz', f'{SRC}/bs_aligned_v3_ext.npz'
for f in (CACHE, BS):
    print(f"MANIFEST973 {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(CACHE); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(BS); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"PANEL973 {T}x{N} {days[0]}..{days[-1]} main={int(main.sum())} ext_isST_unverified=2026-12-09..2026-12-11")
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
print(f"GATE973 ma20_first_finite={days[19]} A_flip_computable={days[g0]}..{days[-1]} n_days={T-g0} "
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
    print(f"RUN973 cal={cal} computable_days={T-lo} flips={int(flip[lo:].sum())} runs={len(rr)} "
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
print(f"SUPPLY973 entry_window={days[S]}..{days[e_end]} entry_days={len(entry)} "
      f"poolA_total={int(poolA.sum())} poolA_per_day={poolA.mean():.4f} "
      f"poolB_total={int(poolB.sum())} poolB_per_day={poolB.mean():.4f} mask_prev_per_day={mask_prev.mean():.4f}")

import datetime as _dt
EXPECT = {('A','whipsaw'): (82, 2.9634), ('A','non_whipsaw'): (1358, 3.9941),
          ('A','isolated'): (77, 3.1558), ('A','nonflip'): (1281, 4.0445),
          ('B','whipsaw'): (82, 3.6098), ('B','non_whipsaw'): (1358, 4.0331),
          ('B','isolated'): (77, 3.2208), ('B','nonflip'): (1281, 4.0820)}
# 968 SPLIT end_gate 锚: (cal,group,klab)->(days,pool_per_day,gate_share,mask_per_day)
EXPECT968 = {
 ('A','open','post1'):(14,7.3571,1.0000,7.5714), ('A','open','post3'):(14,5.1429,0.8571,5.4286),
 ('A','open','post5'):(14,4.5000,0.7143,5.4286), ('A','open','win1_5'):(70,5.8000,0.8857,6.3429),
 ('A','closed','post1'):(18,0.0000,0.0000,6.3889), ('A','closed','post3'):(18,0.4444,0.1667,5.0000),
 ('A','closed','post5'):(18,0.6667,0.3333,3.6111), ('A','closed','win1_5'):(90,0.4000,0.2000,4.8444),
 ('B','open','post1'):(14,7.0000,1.0000,7.0714), ('B','open','post3'):(14,5.8571,0.8571,6.2143),
 ('B','open','post5'):(14,5.5000,0.7143,6.4286), ('B','open','win1_5'):(70,5.6714,0.8857,6.1143),
 ('B','closed','post1'):(18,0.0000,0.0000,5.1667), ('B','closed','post3'):(18,0.3889,0.1667,4.0556),
 ('B','closed','post5'):(17,0.4706,0.2941,3.2941), ('B','closed','win1_5'):(89,0.4270,0.1910,4.2360)}

def summ(ts, pool, raw, gate):
    idx = np.array([t-S for t in ts], int)
    p, r, g, m = pool[idx], raw[idx], gate[idx], mask_prev[idx]
    o, c = g, ~g
    return dict(n=len(idx), uniq=len(set(ts)), pool=p.mean(), pool_tot=int(p.sum()),
                pool_med=float(np.median(p)), sig=(p>0).mean(), gate=g.mean(),
                mask=m.mean(), raw=r.mean(), supp=(r-p).mean(),
                n_open=int(o.sum()), pool_open=p[o].mean() if o.any() else float('nan'),
                raw_open=r[o].mean() if o.any() else float('nan'),
                mask_open=m[o].mean() if o.any() else float('nan'),
                n_closed=int(c.sum()), raw_closed=r[c].mean() if c.any() else float('nan'),
                mask_closed=m[c].mean() if c.any() else float('nan'))

def line(tag, cal, lab, d, extra=""):
    print(f"{tag} cal={cal} cat={lab} days={d['n']} unique_days={d['uniq']} pool_total={d['pool_tot']} "
          f"pool_per_day={d['pool']:.4f} pool_median_day={d['pool_med']:.1f} signal_day_share={d['sig']:.4f} "
          f"gate_open_share={d['gate']:.4f} mask_prev_per_day={d['mask']:.4f} raw_per_day={d['raw']:.4f} "
          f"suppressed_per_day={d['supp']:.4f} n_gate_open={d['n_open']} pool_per_gateopen_day={d['pool_open']:.4f} "
          f"raw_per_gateopen_day={d['raw_open']:.4f} mask_per_gateopen_day={d['mask_open']:.4f} "
          f"n_gate_closed={d['n_closed']} raw_per_gateclosed_day={d['raw_closed']:.4f} "
          f"mask_per_gateclosed_day={d['mask_closed']:.4f} {extra}")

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
        f"968 endgate alignment {cal} {len(groups['open'])}/{len(groups['closed'])} vs 14/18"
    wk = lambda e: _dt.date.fromisoformat(days[e]).isocalendar()[:2]
    print(f"ENDGATE973 cal={cal} runs_end_gate_open=14 runs_end_gate_closed=18 assert_968_ok "
          f"open_end_weeks_unique={len(set(wk(e) for s,e in groups['open']))} "
          f"closed_end_weeks_unique={len(set(wk(e) for s,e in groups['closed']))} "
          f"all_end_weeks_unique={len(set(wk(e) for s,e in whip))} "
          f"open_L_dist={dict(sorted(Counter(e-s+1 for s,e in groups['open']).items()))} "
          f"closed_L_dist={dict(sorted(Counter(e-s+1 for s,e in groups['closed']).items()))} "
          f"open_end_years={dict(sorted(Counter(yrs_all[e] for s,e in groups['open']).items()))} "
          f"closed_end_years={dict(sorted(Counter(yrs_all[e] for s,e in groups['closed']).items()))}")
    base = {}
    for lab, sel in (('whipsaw', in_whip[entry]), ('non_whipsaw', ~in_whip[entry]),
                     ('isolated', in_iso[entry]), ('nonflip', ~flip[entry])):
        ts = [int(t) for t in entry[sel]]; base[lab] = summ(ts, pool, raw, gate)
        line('BASE973', cal, lab, base[lab])
        en, em = EXPECT[(cal, lab)]
        assert base[lab]['n'] == en and round(base[lab]['pool'], 4) == em, f"963/968 align {cal} {lab}"
    # 本组段内日(段末开组段的段内日 vs 段末关组段的段内日)
    for gname, runs in groups.items():
        ts = [t for s, e in runs for t in range(s, e+1) if S <= t <= e_end]
        d = summ(ts, pool, raw, gate); base[f'in_{gname}'] = d
        line('INGROUP973', cal, f'in_whipsaw_end_{gname}', d,
             extra=f"runs={len(runs)} attempted={sum(e-s+1 for s,e in runs)}")
    print(f"ALIGN973 cal={cal} assert_963_968_ok whipsaw_runs=32 whipsaw_days=82 end_open=14 end_closed=18 "
          f"in_pool_per_day={base['whipsaw']['pool']:.4f} non_pool_per_day={base['non_whipsaw']['pool']:.4f}")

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
        for gname in ('open','closed','all'):
            runs = whip if gname == 'all' else groups[gname]
            ts, cnt = collect(runs, ks); d = summ(ts, pool, raw, gate); res[(gname, klab)] = d
            line('POST973', cal, f'end_{gname}_{klab}', d, extra=f"runs={len(runs)} {cnt_str(cnt)}")
            if gname != 'all' and (cal, gname, klab) in EXPECT968:
                en, ep, eg, em = EXPECT968[(cal, gname, klab)]
                assert d['n'] == en and round(d['pool'],4) == ep and round(d['gate'],4) == eg \
                    and round(d['mask'],4) == em, f"968 split align {cal} {gname} {klab}"
        o, c = res[('open',klab)], res[('closed',klab)]
        pool_diff = o['pool'] - c['pool']; raw_diff = o['raw'] - c['raw']
        mask_diff = o['mask'] - c['mask']; mech = c['supp'] - o['supp']
        assert abs(pool_diff - (raw_diff + mech)) < 1e-9, "decomposition identity"
        print(f"DECOMP973 cal={cal} cat={klab} pool_diff_open_minus_closed={pool_diff:+.4f} "
              f"raw_supply_diff={raw_diff:+.4f} mask_supply_diff={mask_diff:+.4f} "
              f"mech_diff_closed_supp_minus_open_supp={mech:+.4f} identity_raw_plus_mech={raw_diff+mech:+.4f} "
              f"mech_share_of_pool_diff={mech/pool_diff if pool_diff else float('nan'):.4f} "
              f"raw_share_of_pool_diff={raw_diff/pool_diff if pool_diff else float('nan'):.4f} "
              f"gate_share_diff={o['gate']-c['gate']:+.4f} "
              f"pool_per_gateopen_day_diff={o['pool_open']-c['pool_open']:+.4f} "
              f"open_pool_vs_in={o['pool']-base['whipsaw']['pool']:+.4f} open_pool_vs_non={o['pool']-base['non_whipsaw']['pool']:+.4f} "
              f"open_pool_vs_own_in={o['pool']-base['in_open']['pool']:+.4f} "
              f"closed_pool_vs_in={c['pool']-base['whipsaw']['pool']:+.4f} closed_pool_vs_non={c['pool']-base['non_whipsaw']['pool']:+.4f} "
              f"closed_pool_vs_own_in={c['pool']-base['in_closed']['pool']:+.4f} "
              f"open_mask_vs_non={o['mask']-base['non_whipsaw']['mask']:+.4f} closed_mask_vs_non={c['mask']-base['non_whipsaw']['mask']:+.4f} "
              f"open_raw_vs_non={o['raw']-base['non_whipsaw']['raw']:+.4f} closed_raw_vs_non={c['raw']-base['non_whipsaw']['raw']:+.4f}")
    # 集中度: 各组窗1-5逐段
    for gname in ('open','closed'):
        runs = groups[gname]
        tot = [sum(pool[e+k-S] for k in range(1,6) if S <= e+k <= e_end) for s, e in runs]
        imax = int(np.argmax(tot))
        print(f"CONC973 cal={cal} cat=end_{gname}_win1_5 runs={len(runs)} zero_pool_runs={sum(1 for x in tot if x==0)} "
              f"per_run_win_mean_median={np.median([x/5 for x in tot]):.4f} max_run_pool_total={tot[imax]} "
              f"max_run={days[runs[imax][0]]}..{days[runs[imax][1]]} "
              f"max_run_share={tot[imax]/sum(tot) if sum(tot) else float('nan'):.4f} win_pool_total={sum(tot)}")
    # 两段/逐年: 段数构成 + 各组窗1-5 (按段结束年)
    for lab, pred in [('seg2021_23', lambda e: 2021 <= yrs_all[e] <= 2023),
                      ('seg2024_26', lambda e: 2024 <= yrs_all[e] <= 2026)] + \
                     [(str(y), (lambda y: lambda e: yrs_all[e] == y)(y)) for y in range(2021, 2027)]:
        for gname in ('open','closed'):
            runs = [(s, e) for s, e in groups[gname] if pred(e)]
            if not runs:
                print(f"SEG973 cal={cal} cat={lab}_end_{gname}_win1_5 runs=0 days=0"); continue
            ts, cnt = collect(runs, [1,2,3,4,5]); d = summ(ts, pool, raw, gate)
            line('SEG973', cal, f'{lab}_end_{gname}_win1_5', d, extra=f"runs={len(runs)} {cnt_str(cnt)}")

print("ANCHOR973 cited_not_recomputed 947/952/958/963/968 cal=A term_med(0.25/0.5/1%)=3.1533/2.5678/1.6957 "
      "p10p90_0.5=2.2130/2.9891 mdd_med=-0.1933/-0.2157/-0.2863 seg=1.1748/2.1858 "
      "yearly=0.9568/1.1758/1.0483/1.1343/1.8485/1.0405 weekly304_t=2.072 bench=1.3572 diff_t=1.345 "
      "roll24m=1.1250/1.2326/1.1891/2.0968; cal=B term_med=2.4714/1.9978/1.3029 p10p90_0.5=1.7411/2.2738 "
      "mdd_med=-0.2169/-0.2458/-0.3302 seg=1.0942/1.8259 weekly_t=1.436 diff_t_vs_bench=0.801 "
      "roll24m=1.1289/1.1868/1.2633/1.6729")
print("TRIALS973 trials=1 descriptive only, no tuning, no scan, no filter/rule")
print("NOTE973 A primary, B parallel, 875/952 gate timing undecided; end gate A=above[e] B=above[e-1], "
      "open14/closed18 asserted vs 968; post1 gate equals end gate mechanically (post1 nonflip by definition); "
      "pool=gate?raw:0 so suppressed=raw-pool is mechanical zeroing, raw/mask diffs are supply diffs, "
      "identity pool_diff=raw_diff+mech_diff asserted; overlap days kept and counted, out-of-panel excluded; "
      "runs=32 small sample, post days within a run not independent; 12-09..11 isST placeholder unverified; "
      "paper only, no orders")
print("DONE973")
