#!/usr/bin/env python3
"""1022 冷门rank13成员持续构成: 1017的11只门开pool成员持续天数/Jaccard与rank18成员对照, 只描述不立规则.
复用1017引擎与断言锚(1007/1012, 978口径): above[D]=主板等权lvl>MA20同日收盘; 段=极大连续翻转日串,
whipsaw=L>=2共32段/82日(断言); 段末门关18段按suppressed降序排序, 带=rank6-18.
A主口径poolA=mask[D-1]&traded[D]&~luS[D]&elig[D](above[D]开才计); B并列poolB无elig[D](above[D-1]开才计).
raw=门前候选, pool=门开日raw, suppressed=门关日raw; 两段逐日raw=mask(断言), 故门开日pool成员集=当日mask集.
本项新增: 逐成员持续天数(mask日k1-5与门开pool日k2-5两口径, 含最长连串/跨度)、成员首次/末次出现
(mask口径记mask日=D-1, pool口径记入场日=D)、相邻日Jaccard全列与均值、成员集合跨k Jaccard矩阵
(mask 5x5含空集k1: 与非空集=0/并集=0、对角两空集未定义记nan, pool为门开k2-5的4x4)、持续>=2日成员贡献份额, rank13 vs rank18同口径对照.
断言锚: rank13 pool18/门开11只成员(mask13只), rank18 pool11/6只成员(含12-09..11 isST占位False未核实,
k3-5 pool10), A带65段-日门开18/门关47 raw127=pool36+supp91, COOOO rank13/17/18 pool18/3/11合计32,
rank13占带pool0.5000, 其余pool4; B带64/17/47 raw118=pool38+supp80, COOO* pool29+其余9; A关389, B关327.
trials=1零新参数零扫描不立过滤/规则, 纸面不下单. 终值锚引947/952既有, 不重跑回测."""
import os, hashlib, warnings
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
SRC = os.path.expanduser('~/workspace/helper942')
CACHE, BS = f'{SRC}/cache_full5_v3_ext.npz', f'{SRC}/bs_aligned_v3_ext.npz'
for f in (CACHE, BS):
    print(f"MANIFEST1022 {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(CACHE); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(BS); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"PANEL1022 {T}x{N} {days[0]}..{days[-1]} main={int(main.sum())} ext_isST_unverified=2026-12-09..2026-12-11")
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
g0 = 20
print(f"GATE1022 ma20_first_finite={days[19]} A_flip_computable={days[g0]}..{days[-1]} n_days={T-g0} "
      f"above_open_days={int(above[g0:].sum())} above_open_share={above[g0:].mean():.4f} "
      f"B_flip_entry_computable={days[21]}..{days[-1]} n_days={T-21}")
flipA = np.zeros(T, bool); flipA[g0:] = above[g0:] != above[g0-1:-1]
flipB = np.zeros(T, bool); flipB[21:] = above[20:-1] != above[19:-2]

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
for cal, flip, lo in (('A', flipA, g0), ('B', flipB, 21)):
    rr = runs_of(flip, lo)
    whip = [(s, e) for s, e in rr if e-s+1 >= 2]
    CAL[cal] = whip
    print(f"RUN1022 cal={cal} computable_days={T-lo} flips={int(flip[lo:].sum())} runs={len(rr)} "
          f"whipsaw_runs_Lge2={len(whip)} flips_in_whipsaw={sum(e-s+1 for s,e in whip)}")
    assert len(whip) == 32 and sum(e-s+1 for s, e in whip) == 82, "1012 alignment: 32 runs / 82 days"

S, e_end = di['2021-01-04'], di['2026-12-11']
entry = np.arange(S, e_end+1)
rawA = np.array([int((mask[t-1] & traded[t] & ~luS[t] & elig[t]).sum()) for t in entry])
rawB = np.array([int((mask[t-1] & traded[t] & ~luS[t]).sum()) for t in entry])
poolA = np.where(above[entry], rawA, 0)
poolB = np.where(above[entry-1], rawB, 0)
print(f"SUPPLY1022 entry_window={days[S]}..{days[e_end]} entry_days={len(entry)} "
      f"poolA_total={int(poolA.sum())} poolB_total={int(poolB.sum())}")

EXPECT = {
 'A': dict(group_total=389, run_days=90, supp_days=67,
           vals=[128,76,35,31,28,20,15,13,8,7,6,5,5,4,4,3,1,0],
           band_days=65, band_open=18, band_closed=47, band_raw=127, band_pool=36, band_supp=91,
           conc_ranks=[13,17,18], conc_pool=32, rest_pool=4),
 'B': dict(group_total=327, run_days=89, supp_days=65, vals=None,
           band_days=64, band_open=17, band_closed=47, band_raw=118, band_pool=38, band_supp=80,
           conc_ranks=None, conc_pool=29, rest_pool=9),
}
BAND = {}
for cal, pool, raw, gate in (('A', poolA, rawA, above[entry]), ('B', poolB, rawB, above[entry-1])):
    whip = CAL[cal]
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
            rawset = st_elig if cal == 'A' else st_notlu
            assert int(rawset.sum()) == int(raw[i])
            gd = t if cal == 'A' else t-1
            daily.append(dict(k=k, t=t, date=days[t], mask_date=days[t-1],
                              gate_open=bool(gate[i]), gate_date=days[gd],
                              gate_dev=float(lvl[gd]/ma20[gd]-1),
                              mask_set=set(np.where(m)[0].tolist()),
                              raw_set=set(np.where(rawset)[0].tolist()),
                              mask=int(m.sum()), after_traded=int(st_traded.sum()),
                              after_notlu=int(st_notlu.sum()), after_elig=int(st_elig.sum()),
                              drop_nottraded=int(m.sum()-st_traded.sum()),
                              drop_lu=int(st_traded.sum()-st_notlu.sum()),
                              drop_notelig=int(st_notlu.sum()-st_elig.sum()),
                              raw=int(raw[i]), pool=int(pool[i]), supp=int(raw[i]-pool[i])))
        cnt = [x for x in daily if x is not None]
        rec = dict(s=s, e=e, L=e-s+1, daily=daily, n=len(cnt),
                   n_open=sum(1 for x in cnt if x['gate_open']),
                   n_supp=sum(1 for x in cnt if not x['gate_open'] and x['raw'] > 0),
                   supp=sum(x['supp'] for x in cnt), raw_tot=sum(x['raw'] for x in cnt),
                   pool_tot=sum(x['pool'] for x in cnt), mask_tot=sum(x['mask'] for x in cnt))
        assert rec['supp'] + rec['pool_tot'] == rec['raw_tot']
        recs.append(rec)
    exp = EXPECT[cal]
    tot = sum(r['supp'] for r in recs)
    assert tot == exp['group_total'] and sum(r['n'] for r in recs) == exp['run_days'] \
        and sum(r['n_supp'] for r in recs) == exp['supp_days'], f"1012 anchor {cal}"
    srt = sorted(recs, key=lambda r: (-r['supp'], r['s']))
    vals = [r['supp'] for r in srt]
    if exp['vals'] is not None:
        assert vals == exp['vals'], f"A vals_desc {vals}"
    print(f"GROUP1022 cal={cal} group=end_closed runs=18 run_days={sum(r['n'] for r in recs)} "
          f"suppressed_total={tot} supp_days={sum(r['n_supp'] for r in recs)} vals_desc={vals} assert_1012_ok")
    band = srt[5:]
    assert len(band) == 13
    def pat_of(r): return ''.join('O' if x['gate_open'] else 'C' for x in r['daily'] if x is not None)
    band_days = [x for r in band for x in r['daily'] if x is not None]
    conc_ranks = [i+6 for i, r in enumerate(band) if pat_of(r).startswith('COOO')]
    conc_pool = sum(band[rk-6]['pool_tot'] for rk in conc_ranks)
    band_pool = sum(x['pool'] for x in band_days)
    print(f"BAND1022 cal={cal} band_ranks=6-18 seg_days={len(band_days)} "
          f"open_days={sum(1 for x in band_days if x['gate_open'])} "
          f"closed_days={sum(1 for x in band_days if not x['gate_open'])} "
          f"raw={sum(x['raw'] for x in band_days)} pool={band_pool} suppressed={sum(x['supp'] for x in band_days)} "
          f"conc_ranks={conc_ranks} conc_pats={[pat_of(band[rk-6]) for rk in conc_ranks]} "
          f"conc_pool={conc_pool} rest_pool={band_pool-conc_pool}")
    assert len(band_days) == exp['band_days']
    assert sum(1 for x in band_days if x['gate_open']) == exp['band_open']
    assert sum(1 for x in band_days if not x['gate_open']) == exp['band_closed']
    assert sum(x['raw'] for x in band_days) == exp['band_raw'] and band_pool == exp['band_pool']
    assert sum(x['supp'] for x in band_days) == exp['band_supp']
    assert conc_pool == exp['conc_pool'] and band_pool - conc_pool == exp['rest_pool']
    if exp['conc_ranks'] is not None:
        assert conc_ranks == exp['conc_ranks']
    BAND[cal] = dict(srt=srt, band=band, pat_of=pat_of, band_pool=band_pool)

# ---- 1022 focus: A rank13 daily composition vs A rank18 ----
band, pat_of, band_pool = BAND['A']['band'], BAND['A']['pat_of'], BAND['A']['band_pool']
assert band_pool == 36
FOCUS = {}
for rank in (13, 18):
    r = band[rank-6]; xs = [x for x in r['daily'] if x is not None]
    FOCUS[rank] = (r, xs)
    print(f"SEG1022 cal=A rank={rank} run={days[r['s']]}..{days[r['e']]} L={r['L']} pat={pat_of(r)} "
          f"win={xs[0]['date']}..{xs[-1]['date']} seg_days={len(xs)} open_days={r['n_open']} "
          f"mask_seq={'/'.join(str(x['mask']) for x in xs)} raw_seq={'/'.join(str(x['raw']) for x in xs)} "
          f"pool_seq={'/'.join(str(x['pool']) for x in xs)} supp_seq={'/'.join(str(x['supp']) for x in xs)} "
          f"mask={r['mask_tot']} raw={r['raw_tot']} pool={r['pool_tot']} suppressed={r['supp']} "
          f"pool_share_band_pool={r['pool_tot']/band_pool:.4f} mask_per_day={r['mask_tot']/len(xs):.4f} "
          f"pool_per_open_day={r['pool_tot']/r['n_open']:.4f} "
          f"gate_dev_seq={'/'.join(format(x['gate_dev'],'.4f') for x in xs)}")
    cum_pool = 0; prev_mask = None; prev_raw = None
    for x in xs:
        cum_pool += x['pool']
        codes = lambda s: ','.join(syms[j] for j in sorted(s)) if s else '-'
        if prev_mask is None:
            overlap = "prev=none"
        else:
            inter_m = len(x['mask_set'] & prev_mask); union_m = len(x['mask_set'] | prev_mask)
            inter_r = len(x['raw_set'] & prev_raw); union_r = len(x['raw_set'] | prev_raw)
            overlap = (f"mask_overlap_prev={inter_m} mask_new_vs_prev={len(x['mask_set']-prev_mask)} "
                       f"mask_gone_vs_prev={len(prev_mask-x['mask_set'])} "
                       f"mask_jaccard_prev={inter_m/union_m if union_m else 0:.4f} "
                       f"raw_overlap_prev={inter_r} raw_jaccard_prev={inter_r/union_r if union_r else 0:.4f}")
        unverified = x['date'] in ('2026-12-09', '2026-12-10', '2026-12-11')
        print(f"DAY1022 cal=A rank={rank} k={x['k']} date={x['date']} mask_date={x['mask_date']} "
              f"gate={'open' if x['gate_open'] else 'closed'} gate_date={x['gate_date']} gate_dev={x['gate_dev']:.4f} "
              f"mask_prev={x['mask']} after_traded={x['after_traded']} after_not_lu={x['after_notlu']} "
              f"after_elig={x['after_elig']} drop_not_traded={x['drop_nottraded']} drop_lu={x['drop_lu']} "
              f"drop_not_elig={x['drop_notelig']} raw={x['raw']} pool={x['pool']} suppressed={x['supp']} "
              f"pool_share_band_pool={x['pool']/band_pool:.4f} pool_share_seg_pool={x['pool']/r['pool_tot'] if r['pool_tot'] else 0:.4f} "
              f"cum_pool={cum_pool} cum_share_seg_pool={cum_pool/r['pool_tot'] if r['pool_tot'] else 0:.4f} "
              f"isST_placeholder_unverified={int(unverified)} {overlap} "
              f"mask_codes={codes(x['mask_set'])} raw_codes={codes(x['raw_set'])}")
        prev_mask, prev_raw = x['mask_set'], x['raw_set']
    # member persistence within segment (mask sets and pool-day raw sets)
    for label, sets in (('mask', [x['mask_set'] for x in xs]),
                        ('pool_open_raw', [x['raw_set'] for x in xs if x['gate_open']]),
                        ('all_raw', [x['raw_set'] for x in xs])):
        cnt = Counter()
        for s in sets: cnt.update(s)
        dist = dict(sorted(Counter(cnt.values()).items()))
        total = sum(len(s) for s in sets)
        print(f"MEMBER1022 cal=A rank={rank} set={label} days={len(sets)} member_days={total} "
              f"unique_members={len(cnt)} repeat_member_days={total-len(cnt)} "
              f"appear_days_dist={dist} max_appear_days={max(cnt.values()) if cnt else 0} "
              f"members_ge2days={sum(1 for v in cnt.values() if v >= 2)} "
              f"member_days_from_ge2={sum(v for v in cnt.values() if v >= 2)} "
              f"top_members={','.join(f'{syms[j]}x{v}' for j, v in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[:8]) if cnt else '-'}")
    # first-open-day concentration etc, descriptive only
    op = [x for x in xs if x['gate_open']]
    print(f"CONC1022 cal=A rank={rank} pool={r['pool_tot']} pool_share_band_pool={r['pool_tot']/band_pool:.4f} "
          f"open_pool_desc={sorted((x['pool'] for x in op), reverse=True)} "
          f"top1_open_day_share_seg_pool={max(x['pool'] for x in op)/r['pool_tot']:.4f} "
          f"top2_open_day_share_seg_pool={sum(sorted((x['pool'] for x in op), reverse=True)[:2])/r['pool_tot']:.4f} "
          f"gate_dev_open_mean={float(np.mean([x['gate_dev'] for x in op])):.4f} "
          f"gate_dev_open_median={float(np.median([x['gate_dev'] for x in op])):.4f} "
          f"gate_dev_closed_k1={xs[0]['gate_dev']:.4f} zero_mask_days={sum(1 for x in xs if x['mask']==0)}")

r13, x13 = FOCUS[13]; r18, x18 = FOCUS[18]
r17 = band[17-6]
# k-by-k contrast rank13 vs rank18
for k in range(1, 6):
    a, c = x13[k-1], x18[k-1]
    print(f"KCONTRAST1022 k={k} rank13_date={a['date']} rank13_gate={'open' if a['gate_open'] else 'closed'} "
          f"rank13_mask={a['mask']} rank13_pool={a['pool']} rank13_supp={a['supp']} rank13_dev={a['gate_dev']:.4f} "
          f"rank18_date={c['date']} rank18_gate={'open' if c['gate_open'] else 'closed'} "
          f"rank18_mask={c['mask']} rank18_pool={c['pool']} rank18_supp={c['supp']} rank18_dev={c['gate_dev']:.4f} "
          f"mask_diff_13_minus_18={a['mask']-c['mask']} pool_diff_13_minus_18={a['pool']-c['pool']}")
placeholder_pool18 = sum(x['pool'] for x in x18 if x['date'] in ('2026-12-09', '2026-12-10', '2026-12-11'))
print(f"CONTRAST1022 rank13_pool={r13['pool_tot']} rank18_pool={r18['pool_tot']} pool_diff={r13['pool_tot']-r18['pool_tot']} "
      f"rank13_mask={r13['mask_tot']} rank18_mask={r18['mask_tot']} mask_diff={r13['mask_tot']-r18['mask_tot']} "
      f"rank13_supp={r13['supp']} rank18_supp={r18['supp']} "
      f"rank13_pool_share_band={r13['pool_tot']/band_pool:.4f} rank18_pool_share_band={r18['pool_tot']/band_pool:.4f} "
      f"rank13_plus_rank18_pool={r13['pool_tot']+r18['pool_tot']} share_band={(r13['pool_tot']+r18['pool_tot'])/band_pool:.4f} "
      f"rank17_pool={r17['pool_tot']} coooo_pool={r13['pool_tot']+r17['pool_tot']+r18['pool_tot']} "
      f"rank18_placeholder_pool_k3_5={placeholder_pool18} rank18_nonplaceholder_pool={r18['pool_tot']-placeholder_pool18} "
      f"placeholder_share_rank18_pool={placeholder_pool18/r18['pool_tot']:.4f} "
      f"placeholder_share_band_pool={placeholder_pool18/band_pool:.4f}")

# ---- 1022 focus: member persistence, rank13 vs rank18 (descriptive only) ----
def jac(a, b):
    u = len(a | b)
    return len(a & b) / u if u else float('nan')  # empty vs non-empty = 0; both-empty (rank18 k1 diag) undefined

def max_consec(ks):
    best = cur = 1
    for i in range(1, len(ks)):
        cur = cur + 1 if ks[i] == ks[i-1] + 1 else 1
        best = max(best, cur)
    return best if ks else 0

PERSIST = {}
for rank in (13, 18):
    r, xs = FOCUS[rank]
    mask_sets = [x['mask_set'] for x in xs]                       # k1..k5
    open_xs = [x for x in xs if x['gate_open']]                  # k2..k5
    pool_sets = [x['raw_set'] for x in open_xs]
    assert all(x['raw_set'] == x['mask_set'] for x in xs)        # funnel drop 0 (1017)
    members = sorted(set().union(*mask_sets))
    rows = []
    for j in members:
        m_ks = [x['k'] for x in xs if j in x['mask_set']]
        p_ks = [x['k'] for x in open_xs if j in x['raw_set']]
        rows.append(dict(j=j, code=syms[j], m_ks=m_ks, p_ks=p_ks,
                         m_first=xs[m_ks[0]-1], m_last=xs[m_ks[-1]-1],
                         p_first=open_xs[p_ks[0]-2] if p_ks else None,
                         p_last=open_xs[p_ks[-1]-2] if p_ks else None))
    rows.sort(key=lambda z: (-len(z['p_ks']), -len(z['m_ks']), z['code']))
    for z in rows:
        print(f"PERSIST1022 cal=A rank={rank} code={z['code']} "
              f"mask_days={len(z['m_ks'])}/5 mask_ks={','.join(map(str, z['m_ks']))} "
              f"mask_first_k={z['m_ks'][0]} mask_first_date={z['m_first']['mask_date']} "
              f"mask_last_k={z['m_ks'][-1]} mask_last_date={z['m_last']['mask_date']} "
              f"mask_span_k={z['m_ks'][-1]-z['m_ks'][0]+1} mask_max_consec={max_consec(z['m_ks'])} "
              f"pool_days={len(z['p_ks'])}/4 pool_ks={','.join(map(str, z['p_ks'])) if z['p_ks'] else '-'} "
              f"pool_first_k={z['p_ks'][0] if z['p_ks'] else '-'} "
              f"pool_first_date={z['p_first']['date'] if z['p_first'] else '-'} "
              f"pool_last_k={z['p_ks'][-1] if z['p_ks'] else '-'} "
              f"pool_last_date={z['p_last']['date'] if z['p_last'] else '-'} "
              f"pool_span_k={z['p_ks'][-1]-z['p_ks'][0]+1 if z['p_ks'] else 0} "
              f"pool_max_consec={max_consec(z['p_ks'])}")
    summ = {}
    for label, sets, ks_all in (('mask', mask_sets, [x['k'] for x in xs]),
                                ('pool', pool_sets, [x['k'] for x in open_xs])):
        cnt = Counter()
        for s in sets: cnt.update(s)
        md, uniq = sum(len(s) for s in sets), len(cnt)
        ge2 = {j: v for j, v in cnt.items() if v >= 2}
        ge3 = {j: v for j, v in cnt.items() if v >= 3}
        adj = [jac(sets[i], sets[i+1]) for i in range(len(sets)-1)]
        off = [jac(sets[i], sets[j]) for i in range(len(sets)) for j in range(i+1, len(sets))]
        summ[label] = dict(md=md, uniq=uniq, adj=adj, off=off, cnt=cnt)
        print(f"PERSUM1022 cal=A rank={rank} set={label} days={len(sets)} ks={','.join(map(str, ks_all))} "
              f"member_days={md} unique_members={uniq} mean_days_per_member={md/uniq:.4f} "
              f"median_days_per_member={float(np.median(list(cnt.values()))):.4f} "
              f"max_days={max(cnt.values())} appear_days_dist={dict(sorted(Counter(cnt.values()).items()))} "
              f"ge2_members={len(ge2)} ge2_member_share={len(ge2)/uniq:.4f} "
              f"ge2_member_days={sum(ge2.values())} ge2_member_day_share={sum(ge2.values())/md:.4f} "
              f"eq1_members={sum(1 for v in cnt.values() if v == 1)} "
              f"eq1_member_day_share={sum(1 for v in cnt.values() if v == 1)/md:.4f} "
              f"ge3_members={len(ge3)} ge3_member_days={sum(ge3.values())} "
              f"ge3_member_day_share={sum(ge3.values())/md:.4f} "
              f"adj_jaccard={','.join(format(v, '.4f') for v in adj)} "
              f"adj_jaccard_mean={float(np.mean(adj)):.4f} adj_jaccard_median={float(np.median(adj)):.4f} "
              f"adj_jaccard_min={min(adj):.4f} adj_jaccard_max={max(adj):.4f} "
              f"offdiag_pairs={len(off)} offdiag_jaccard_mean={float(np.mean(off)):.4f} "
              f"offdiag_jaccard_median={float(np.median(off)):.4f} "
              f"offdiag_jaccard_min={min(off):.4f} offdiag_jaccard_max={max(off):.4f}")
        for i, s in enumerate(sets):
            print(f"JACMAT1022 cal=A rank={rank} set={label} row_k={ks_all[i]} set_size={len(s)} "
                  f"jaccard_vs_k{','.join(map(str, ks_all))}="
                  f"{','.join(format(jac(s, t), '.4f') for t in sets)}")
    PERSIST[rank] = summ

for label in ('mask', 'pool'):
    a, c = PERSIST[13][label], PERSIST[18][label]
    print(f"PERCONTRAST1022 set={label} rank13_member_days={a['md']} rank18_member_days={c['md']} "
          f"rank13_unique={a['uniq']} rank18_unique={c['uniq']} "
          f"rank13_mean_days={a['md']/a['uniq']:.4f} rank18_mean_days={c['md']/c['uniq']:.4f} "
          f"mean_days_diff_13_minus_18={a['md']/a['uniq']-c['md']/c['uniq']:.4f} "
          f"rank13_adj_jaccard_mean={float(np.mean(a['adj'])):.4f} "
          f"rank18_adj_jaccard_mean={float(np.mean(c['adj'])):.4f} "
          f"adj_mean_diff_13_minus_18={float(np.mean(a['adj']))-float(np.mean(c['adj'])):.4f} "
          f"rank13_offdiag_jaccard_mean={float(np.mean(a['off'])):.4f} "
          f"rank18_offdiag_jaccard_mean={float(np.mean(c['off'])):.4f} "
          f"offdiag_mean_diff_13_minus_18={float(np.mean(a['off']))-float(np.mean(c['off'])):.4f} "
          f"rank13_ge2_day_share={sum(v for v in a['cnt'].values() if v >= 2)/a['md']:.4f} "
          f"rank18_ge2_day_share={sum(v for v in c['cnt'].values() if v >= 2)/c['md']:.4f}")
assert PERSIST[13]['pool']['md'] == 18 and PERSIST[13]['pool']['uniq'] == 11
assert PERSIST[13]['mask']['md'] == 23 and PERSIST[13]['mask']['uniq'] == 13
assert PERSIST[18]['pool']['md'] == 11 and PERSIST[18]['pool']['uniq'] == 6
assert PERSIST[18]['mask']['md'] == 11 and PERSIST[18]['mask']['uniq'] == 6
print("PERIDENT1022 assert_ok rank13_pool18_member_days_11_members mask23_13_members "
      "rank18_pool11_member_days_6_members mask11_6_members_isST_placeholder_unverified")

# anchors from 1012 (hard assertions)
assert r13['pool_tot'] == 18 and abs(r13['pool_tot']/band_pool - 0.5000) < 1e-12
assert [x['mask'] for x in x13] == [5, 6, 5, 3, 4] and [x['pool'] for x in x13] == [0, 6, 5, 3, 4]
assert [x['supp'] for x in x13] == [5, 0, 0, 0, 0] and r13['mask_tot'] == 23 and r13['supp'] == 5
assert r18['pool_tot'] == 11 and [x['mask'] for x in x18] == [0, 1, 3, 3, 4]
assert [x['pool'] for x in x18] == [0, 1, 3, 3, 4] and r18['mask_tot'] == 11 and r18['supp'] == 0
assert placeholder_pool18 == 10 and r17['pool_tot'] == 3
assert r13['pool_tot'] + r17['pool_tot'] + r18['pool_tot'] == 32
assert all(x['drop_nottraded'] == 0 and x['drop_lu'] == 0 and x['drop_notelig'] == 0 for x in x13 + x18)
assert all(x['raw'] == x['mask'] for x in x13 + x18)
print("IDENT1022 assert_ok rank13_pool18_share_band0.5000 rank18_pool11_placeholder10 rank17_pool3 "
      "coooo32 band36 funnel_drop0_both_segs raw=mask_each_day")
print("ANCHOR1022 cited_not_recomputed 947/952 cal=A term_med(0.25/0.5/1%)=3.1533/2.5678/1.6957 "
      "p10p90_0.5=2.2130/2.9891 mdd_med=-0.1933/-0.2157/-0.2863 seg=1.1748/2.1858 "
      "yearly=0.9568/1.1758/1.0483/1.1343/1.8485/1.0405 weekly304_t=2.072 bench=1.3572 diff_t=1.345 "
      "roll24m=1.1250/1.2326/1.1891/2.0968; cal=B term_med=2.4714/1.9978/1.3029 p10p90_0.5=1.7411/2.2738 "
      "mdd_med=-0.2169/-0.2458/-0.3302 seg=1.0942/1.8259 weekly_t=1.436 diff_t_vs_bench=0.801 "
      "roll24m=1.1289/1.1868/1.2633/1.6729")
print("TRIALS1022 trials=1 descriptive only, no tuning, no scan, no filter/rule")
print("NOTE1022 A primary, B anchors only, 875/952 gate timing undecided; segments selected by full-sample ranking, "
      "5 days within a segment not independent, no inference; persistence/Jaccard descriptive only, cause unverified; "
      "mask Jaccard includes empty k1 set for rank18 (vs non-empty 0, diag nan undefined), pool Jaccard over open k2-5 only; "
      "rank18 k3-5 pool10 contains 12-09..11 isST placeholder unverified; paper only, no orders")
print("DONE1022")
