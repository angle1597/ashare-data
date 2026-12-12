#!/usr/bin/env python3
"""968 冷门whipsaw段后供给恢复: 32段结束后1/3/5日pool日均与段内/非段对照, 只描述.
复用963口径: above[D]=主板等权lvl>MA20同日收盘; 段=极大连续翻转日串, whipsaw=L>=2.
A主口径: 翻转日above[D]!=above[D-1], poolA=mask[D-1]&traded[D]&~luS[D]&elig[D](above[D]开才计).
B并列口径(875/952门时点未定版): 翻转入场日above[D-1]!=above[D-2](同事件后移1交易日),
  poolB=mask[D-1]&traded[D]&~luS[D](无elig[D], above[D-1]开才计).
段后第k日=段结束日e之后第k个交易日e+k(k=1..5全列, 主看1/3/5); 窗1-3/1-5=段后第1..3/1..5日.
供给只计958入场窗2021-01-04..2026-12-11内日; 段后日越出面板/入场窗者计数后剔除(不填0不外推).
段后日若落入另一whipsaw段/孤立翻转日不剔除(主口径原样计), 逐项计数其构成;
  同一日被多个段的段后窗重复计数时主口径按段-日计(重复保留), 另报unique日数与重复额外计数,
  并报去重口径pool日均作对照. 窗均值报两种: 段-日 pooled 日均 与 逐段窗均值再平均(完整段数单列).
拆分: 段长L=2/3/>=4、段首方向(关->开/开->关)、段末门状态(机械解释: 段后第1日必为非翻转日,
  故其门状态=段末门状态, 段末关门则poolA/B机械为0)、两段2021-23/2024-26(按段结束年)、逐年(按段结束年).
mask/elig同952/958/963. 12-09..11 isST占位False未核实. trials=1零调参零扫描不立规则, 纸面不下单.
终值等P2锚引947/952/958/963既有数, 本脚本不重跑回测."""
import os, hashlib, warnings
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
SRC = os.path.expanduser('~/workspace/helper942')
CACHE, BS = f'{SRC}/cache_full5_v3_ext.npz', f'{SRC}/bs_aligned_v3_ext.npz'
for f in (CACHE, BS):
    print(f"MANIFEST968 {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(CACHE); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(BS); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"PANEL968 {T}x{N} {days[0]}..{days[-1]} main={int(main.sum())} ext_isST_unverified=2026-12-09..2026-12-11")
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
print(f"GATE968 ma20_first_finite={days[19]} A_flip_computable={days[g0]}..{days[-1]} n_days={T-g0} "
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
    print(f"RUN968 cal={cal} computable_days={T-lo} flips={int(flip[lo:].sum())} runs={len(rr)} "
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
print(f"SUPPLY968 entry_window={days[S]}..{days[e_end]} entry_days={len(entry)} "
      f"poolA_total={int(poolA.sum())} poolA_per_day={poolA.mean():.4f} "
      f"poolB_total={int(poolB.sum())} poolB_per_day={poolB.mean():.4f} mask_prev_per_day={mask_prev.mean():.4f}")

# 963 对照锚(段内/非段/孤立/非翻转), 断言对齐
EXPECT = {('A','whipsaw'): (82, 2.9634), ('A','non_whipsaw'): (1358, 3.9941),
          ('A','isolated'): (77, 3.1558), ('A','nonflip'): (1281, 4.0445),
          ('B','whipsaw'): (82, 3.6098), ('B','non_whipsaw'): (1358, 4.0331),
          ('B','isolated'): (77, 3.2208), ('B','nonflip'): (1281, 4.0820)}

def stats_line(tag, cal, lab, ts, pool, raw, gate, extra=""):
    """ts=面板日索引列表(可含重复, 均须在入场窗内); 按段-日 pooled 统计."""
    idx = np.array([t - S for t in ts], int) if ts else np.array([], int)
    if len(idx) == 0:
        print(f"{tag} cal={cal} cat={lab} days=0 pool_per_day=nan {extra}"); return None
    p = pool[idx]
    print(f"{tag} cal={cal} cat={lab} days={len(idx)} unique_days={len(set(ts))} "
          f"pool_total={int(p.sum())} pool_per_day={p.mean():.4f} pool_median_day={np.median(p):.1f} "
          f"signal_day_share={(p>0).mean():.4f} gate_open_share={gate[idx].mean():.4f} "
          f"mask_prev_per_day={mask_prev[idx].mean():.4f} raw_per_day={raw[idx].mean():.4f} {extra}")
    return p.mean()

for cal, pool, raw, gate in (('A', poolA, rawA, above[entry]), ('B', poolB, rawB, above[entry-1])):
    flip, rr, whip = CAL[cal]['flip'], CAL[cal]['runs'], CAL[cal]['whip']
    opn = CAL[cal]['open']
    in_whip = np.zeros(T, bool); in_iso = np.zeros(T, bool)
    for s, e in rr:
        if e-s+1 >= 2: in_whip[s:e+1] = True
        else: in_iso[s] = True
    base = {}
    for lab, sel in (('whipsaw', in_whip[entry]), ('non_whipsaw', ~in_whip[entry]),
                     ('isolated', in_iso[entry]), ('nonflip', ~flip[entry])):
        ts = [int(t) for t in entry[sel]]
        base[lab] = stats_line('BASE968', cal, lab, ts, pool, raw, gate)
        en, em = EXPECT[(cal, lab)]
        assert len(ts) == en and round(base[lab], 4) == em, f"963 alignment {cal} {lab} {len(ts)} {base[lab]:.4f} vs {en} {em}"
    print(f"ALIGN968 cal={cal} assert_963_ok whipsaw_runs=32 whipsaw_days=82 "
          f"in_pool_per_day={base['whipsaw']:.4f} non_pool_per_day={base['non_whipsaw']:.4f} "
          f"isolated_pool_per_day={base['isolated']:.4f} nonflip_pool_per_day={base['nonflip']:.4f}")

    # 段末门状态(A: above[e]; B: above[e-1], 即该入场日所用门)
    def end_gate(e): return bool(above[e]) if cal == 'A' else bool(above[e-1])
    print(f"ENDGATE968 cal={cal} runs_end_gate_open={sum(1 for s,e in whip if end_gate(e))} "
          f"runs_end_gate_closed={sum(1 for s,e in whip if not end_gate(e))} "
          f"note=post1_is_nonflip_by_definition_so_gate_equals_end_gate")

    def collect(runs, ks):
        """返回 (入场窗内段-日索引列表, 计数dict). 越界/窗外剔除并计数."""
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
        cnt['unique_days'] = len(set(ts)); cnt['dup_extra'] = len(ts) - len(set(ts))
        return ts, cnt

    def cnt_str(cnt):
        return (f"attempted={cnt['attempted']} out_of_panel={cnt['out_of_panel']} "
                f"out_of_entry={cnt['out_of_entry']} in_other_whipsaw={cnt['in_other_whipsaw']} "
                f"in_isolated_flip={cnt['in_isolated_flip']} in_nonflip={cnt['in_nonflip']} "
                f"dup_extra={cnt['dup_extra']}")

    # 主表: 段后第1..5日 + 窗1-3/1-5
    for lab, ks in [('post1', [1]), ('post2', [2]), ('post3', [3]), ('post4', [4]), ('post5', [5]),
                    ('post_win1_3', [1, 2, 3]), ('post_win1_5', [1, 2, 3, 4, 5])]:
        ts, cnt = collect(whip, ks)
        m = stats_line('POST968', cal, lab, ts, pool, raw, gate,
                       extra=f"runs={len(whip)} {cnt_str(cnt)}")
        if m is not None:
            uniq = sorted(set(ts))
            pu = pool[np.array([t-S for t in uniq])]
            print(f"POSTDIFF968 cal={cal} cat={lab} pool_per_day={m:.4f} "
                  f"diff_vs_in_whipsaw={m-base['whipsaw']:+.4f} diff_vs_non_whipsaw={m-base['non_whipsaw']:+.4f} "
                  f"diff_vs_isolated={m-base['isolated']:+.4f} diff_vs_nonflip={m-base['nonflip']:+.4f} "
                  f"ratio_vs_non_whipsaw={m/base['non_whipsaw']:.4f} "
                  f"dedup_unique_pool_per_day={pu.mean():.4f} dedup_unique_days={len(uniq)}")
        if len(ks) > 1:  # 逐段窗均值再平均 + 完整段数 + 集中度
            per_run, complete = [], 0
            for s, e in whip:
                vals = [pool[e+k-S] for k in ks if S <= e+k <= e_end]
                if len(vals) == len(ks): complete += 1
                if vals: per_run.append(np.mean(vals))
            tot_run = [sum(pool[e+k-S] for k in ks if S <= e+k <= e_end) for s, e in whip]
            imax = int(np.argmax(tot_run))
            print(f"POSTWIN968 cal={cal} cat={lab} runs_with_any={len(per_run)} complete_runs={complete} "
                  f"per_run_window_mean_of_means={np.mean(per_run):.4f} per_run_window_median={np.median(per_run):.4f} "
                  f"max_run_window_pool_total={tot_run[imax]} max_run={days[whip[imax][0]]}..{days[whip[imax][1]]} "
                  f"max_run_share_of_window_pool={tot_run[imax]/sum(tot_run) if sum(tot_run) else float('nan'):.4f} "
                  f"zero_pool_runs={sum(1 for x in tot_run if x==0)}")
    # 单日集中度(post1/3/5 最大单日pool占比)
    for k in (1, 3, 5):
        ts, cnt = collect(whip, [k])
        vals = [(int(pool[t-S]), days[t]) for t in ts]
        mx = max(vals) if vals else (0, 'none')
        print(f"POSTCONC968 cal={cal} post{k} max_single_day_pool={mx[0]} max_day={mx[1]} "
              f"share_of_post{k}_pool={mx[0]/sum(v for v,_ in vals) if vals and sum(v for v,_ in vals) else float('nan'):.4f} "
              f"zero_pool_days={sum(1 for v,_ in vals if v==0)}/{len(vals)}")

    # 拆分: L / 段首方向 / 段末门 / 两段 / 逐年 (post1/3/5 + win1_5)
    splits = []
    for lab, pred in [('L2', lambda s, e: e-s+1 == 2), ('L3', lambda s, e: e-s+1 == 3),
                      ('Lge4', lambda s, e: e-s+1 >= 4),
                      ('start_open', lambda s, e: opn[s]), ('start_close', lambda s, e: not opn[s]),
                      ('end_gate_open', lambda s, e: end_gate(e)),
                      ('end_gate_closed', lambda s, e: not end_gate(e)),
                      ('seg2021_23', lambda s, e: 2021 <= yrs_all[e] <= 2023),
                      ('seg2024_26', lambda s, e: 2024 <= yrs_all[e] <= 2026)]:
        splits.append((lab, [(s, e) for s, e in whip if pred(s, e)]))
    for lab, runs in splits:
        for klab, ks in [('post1', [1]), ('post3', [3]), ('post5', [5]), ('post_win1_5', [1, 2, 3, 4, 5])]:
            ts, cnt = collect(runs, ks)
            stats_line('SPLIT968', cal, f"{lab}_{klab}", ts, pool, raw, gate,
                       extra=f"runs={len(runs)} {cnt_str(cnt)}")
    for y in range(2021, 2027):
        runs = [(s, e) for s, e in whip if yrs_all[e] == y]
        for klab, ks in [('post1', [1]), ('post3', [3]), ('post5', [5])]:
            ts, cnt = collect(runs, ks)
            stats_line('YEAR968', cal, f"{y}_{klab}", ts, pool, raw, gate,
                       extra=f"runs_end_in_year={len(runs)} {cnt_str(cnt)}")

print("ANCHOR968 cited_not_recomputed 947/952/958/963 cal=A term_med(0.25/0.5/1%)=3.1533/2.5678/1.6957 "
      "p10p90_0.5=2.2130/2.9891 mdd_med=-0.1933/-0.2157/-0.2863 seg=1.1748/2.1858 "
      "yearly=0.9568/1.1758/1.0483/1.1343/1.8485/1.0405 weekly304_t=2.072 bench=1.3572 diff_t=1.345 "
      "roll24m=1.1250/1.2326/1.1891/2.0968; cal=B term_med=2.4714/1.9978/1.3029 p10p90_0.5=1.7411/2.2738 "
      "mdd_med=-0.2169/-0.2458/-0.3302 seg=1.0942/1.8259 weekly_t=1.436 diff_t_vs_bench=0.801 "
      "roll24m=1.1289/1.1868/1.2633/1.6729")
print("TRIALS968 trials=1 descriptive only, no tuning, no scan, no rule")
print("NOTE968 A primary, B parallel, 875/952 gate timing undecided; post day=e+k trading days after "
      "whipsaw run end; out-of-panel/out-of-entry excluded and counted, overlap with other runs kept "
      "and counted, duplicates kept in main pooled mean with dedup mean also printed; post1 gate equals "
      "end gate mechanically; runs=32 small sample, post days within a run not independent; "
      "12-09..11 isST placeholder unverified; paper only, no orders")
print("DONE968")
