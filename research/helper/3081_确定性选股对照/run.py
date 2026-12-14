#!/usr/bin/env python3
"""3081 爆发日不进槽确定性选股对照 (只检验不调参): paper only.
引擎逐字复用3071 (粗复权, 爆发日=信号日候选>20不进槽, 8槽等权持10日,
成本0.5%, T+1收盘买/持10日收盘卖/封跌停停牌顺延). 先复现3071变体
30种子随机选股中位2.7307 (assert, 不过停下).
唯一改动: 选股改为symbol字典序升序确定性 (候选多于空槽取字典序前N;
空槽按0->7升序依次进; 已持仓跳过, 与3071一致); 其余完全一致.
注: symbol形如sh600000/sz000001, 字典序使sh代码系统性排在sz之前,
本项正是量化该确定性口径与随机口径的差异, 不作优化.
五线 (同3071定义, 确定性适配明示): (1)确定性终值>1.44 (2)确定性两段均>1
(3)30种子随机选股分布p10>1 (确定性单路径无种子p10, 此线保留3071分布口径,
不冒充确定性量) (4)确定性终值-同形随机对照中位(随机选股+同样跳爆发日)>0.2
(5)bootstrap p10>1 (按确定性路径交易, 3071同法).
formal_pass仅当全样本+代码末位奇偶两半各5/5才=1, 否则0; 即使=1也只是
样本内对照, 无真OOS, 不升级主线. 试验计数=1, 不扫阈值/不换排序键.
"""
import sys, os, math, datetime, time
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy(); isST = bs['isST']
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎信号层 (3061 verbatim) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P_coarse = np.cumprod(1+Rc, axis=0)
lastdigit = np.array([int(s[-1]) for s in syms])

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e-s+1}")
# 信号日 = s..e-1 (入场 s+1..e), 与3061 cn口径一致
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())} cand_p90={np.percentile(cn,90):.1f} cand_p99={np.percentile(cn,99):.1f}")
print(f"REPLICA_CHECK cand_median_target=4.0 cand_mean_target=5.89 zero_target=203/1430")

# ---------- 组合引擎 (3061 verbatim + 归因记录) ----------
def cand_lists(s_, e_, univ=None, random=False, skip_burst=False):
    out = {}
    for t in range(s_, e_):
        if skip_burst and int(mask[t-1].sum()) > 20: continue  # 3071唯一改动一格
        mm = (elig[t] & traded[t] & ~luS[t]) if random else (mask[t-1] & traded[t] & elig[t] & ~luS[t])
        if univ is not None: mm = mm & univ
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, record=False, deterministic=False):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    cap_ent = np.zeros(K)
    eq = np.zeros(e_-s_+1); trades = []; picks_log = []
    for t in range(s_, e_+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i]/Pmat[ent[j], i]-1; cap[j] *= (1+r-cost); hold[j] = -1
                trades.append((ent[j], t, int(i), r, r-cost, cap_ent[j]))
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            pick = []
            if free and cl:
                if deterministic:  # 3081唯一改动: symbol字典序升序取前len(free), 槽位free升序0->7
                    pick = sorted(cl, key=lambda i: syms[i])[:len(free)]
                else:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
            if record:
                picks_log.append((t, len(cands[t]), len(cl), len(free), len(pick), tuple(syms[int(i)] for i in pick)))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*Pmat[t, hold[j]]/Pmat[ent[j], hold[j]]
        eq[t-s_] = v.sum()
    open_pos = [(int(ent[j]), int(hold[j]), float(cap_ent[j]),
                 float(Pmat[e_, hold[j]]/Pmat[ent[j], hold[j]]-1))
                for j in range(K) if hold[j] >= 0]
    return eq, trades, picks_log, open_pos

def stats(seeds, cost, s_, e_, cands, Pmat):
    terms, dds, ntr, curves = [], [], [], []
    for sd in seeds:
        eq, tr, _, _ = run(sd, cost, s_, e_, cands, Pmat)
        terms.append(eq[-1]); curves.append(eq); ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms = np.array(terms)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                ntr=float(np.median(ntr)), curve=np.median(curves, axis=0), terms=terms)

def bootstrap_p10(trades, cost, nb=500):
    f = np.array([1+t[3]-cost for t in trades]); n = len(f)
    if n < 16: return float('nan')
    rng = np.random.default_rng(7); out = []; per = n//8
    for _ in range(nb):
        samp = rng.choice(f, size=per*8, replace=True).reshape(8, per)
        out.append(np.prod(samp, axis=1).mean())
    return float(np.percentile(out, 10))


# ---------- 3081 主流程 ----------
seeds = list(range(30))
cand_v = cand_lists(s, e, skip_burst=True)
cand_vr = cand_lists(s, e, random=True, skip_burst=True)
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} share={len(burst_sig)/len(sig):.4f} cand_on_burst={int(sum(int(mask[t].sum()) for t in burst_sig))} skipped_entry_days_in_window={sum(1 for t in burst_sig if s < t+1 < e)}")

def det(s_, e_, cands, record=False):
    eq, tr, log, open_pos = run(0, 0.005, s_, e_, cands, P_coarse, record=record, deterministic=True)
    return dict(term=float(eq[-1]), dd=float(np.min(eq/np.maximum.accumulate(eq)-1)),
                ntr=len(tr), eq=eq, trades=tr, log=log, open=open_pos)

def pctile_of(terms, x):
    terms = np.asarray(terms, float)
    return float((np.sum(terms < x) + 0.5*np.sum(terms == x))/len(terms)*100), int(np.sum(terms < x))

def seg_bounds(a, b):
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    return ss, ee

# 先复现3071变体 (30种子随机选股, 爆发日不进槽)
var = stats(seeds, 0.005, s, e, cand_v, P_coarse)
print(f"REPLICA_3071_VARIANT med={var['med']:.4f} p10={var['p10']:.4f} p90={var['p90']:.4f} dd_med={var['dd']:.4f} trades_med={var['ntr']:.0f} target_med=2.7307 target_p10=2.1614 target_dd=-0.2797")
assert abs(var['med'] - 2.7307) < 0.00005, "3071 variant replica failed, stop"
print("REPLICA_OK variant med=2.7307")

# 确定性全样本 + 确定性自检 (换种子结果不变 / 选股字典序审计)
D = det(s, e, cand_v, record=True)
eq2, tr2, _, _ = run(999, 0.005, s, e, cand_v, P_coarse, deterministic=True)
assert float(eq2[-1]) == D['term'] and len(tr2) == D['ntr'], "deterministic seed-invariance failed"
for (t, ncand, ncl, nfree, npick, picks) in D['log']:
    assert list(picks) == sorted(picks) and npick == min(nfree, ncl), f"lex audit failed t={t}"
burst_entries = sum(1 for x in D['trades'] if int(mask[x[0]-1].sum()) > 20)
pc, nbelow = pctile_of(var['terms'], D['term'])
print(f"DET_FULL term={D['term']:.4f} dd={D['dd']:.4f} trades={D['ntr']} open_at_end={len(D['open'])} burst_entry_trades={burst_entries}")
print(f"DET_VS_RANDOM30 med={var['med']:.4f} p10={var['p10']:.4f} p90={var['p90']:.4f} min={var['terms'].min():.4f} max={var['terms'].max():.4f} det_minus_med={D['term']-var['med']:+.4f} ratio={D['term']/var['med']:.4f} det_percentile={pc:.1f} seeds_below={nbelow}/30")
print(f"DET_DD_VS_RANDOM dd_med={var['dd']:.4f} det_dd={D['dd']:.4f} trades_med={var['ntr']:.0f} det_trades={D['ntr']}")
# 入场构成: 字典序sh优先的量化 (已平仓+期末未平仓)
det_entries = [syms[x[2]] for x in D['trades']] + [syms[x[1]] for x in D['open']]
sh_share_det = np.mean([x.startswith('sh') for x in det_entries])
sh_shares_rnd = []
for sd in seeds:
    _, trr, _, opr = run(sd, 0.005, s, e, cand_v, P_coarse)
    ent_r = [syms[x[2]] for x in trr] + [syms[x[1]] for x in opr]
    sh_shares_rnd.append(np.mean([x.startswith('sh') for x in ent_r]))
print(f"ENTRY_SH_SHARE det={sh_share_det:.4f} (n={len(det_entries)}) random30_median={np.median(sh_shares_rnd):.4f} random30_min={np.min(sh_shares_rnd):.4f} random30_max={np.max(sh_shares_rnd):.4f}")

# 两段 (确定性独立重跑 + 随机30种子分布对照)
seg_det, seg_rnd = {}, {}
for lab, a, b in [('2021-23','2021-01-04','2023-12-31'), ('2024-26','2024-01-01','2026-11-30')]:
    ss, ee = seg_bounds(a, b); cc = cand_lists(ss, ee, skip_burst=True)
    seg_det[lab] = det(ss, ee, cc); seg_rnd[lab] = stats(seeds, 0.005, ss, ee, cc, P_coarse)
    p_, nb_ = pctile_of(seg_rnd[lab]['terms'], seg_det[lab]['term'])
    print(f"SEG {lab} det_term={seg_det[lab]['term']:.4f} det_dd={seg_det[lab]['dd']:.4f} det_trades={seg_det[lab]['ntr']} | random_med={seg_rnd[lab]['med']:.4f} p10={seg_rnd[lab]['p10']:.4f} p90={seg_rnd[lab]['p90']:.4f} det_minus_med={seg_det[lab]['term']-seg_rnd[lab]['med']:+.4f} det_percentile={p_:.1f} seeds_below={nb_}/30")

# 逐年 (确定性独立重跑 + 随机30种子分布对照)
for y in range(2021, 2027):
    ss, ee = seg_bounds(f'{y}-01-01', f'{y}-12-31' if y < 2026 else '2026-11-30')
    cc = cand_lists(ss, ee, skip_burst=True)
    dy = det(ss, ee, cc); ry = stats(seeds, 0.005, ss, ee, cc, P_coarse)
    p_, nb_ = pctile_of(ry['terms'], dy['term'])
    nb_burst = sum(1 for t in burst_sig if days[t][:4] == str(y))
    print(f"YEAR {y} {days[ss]}..{days[ee]} burst_sig_days={nb_burst} det_term={dy['term']:.4f} det_dd={dy['dd']:.4f} det_trades={dy['ntr']} | random_med={ry['med']:.4f} p10={ry['p10']:.4f} p90={ry['p90']:.4f} det_minus_med={dy['term']-ry['med']:+.4f} det_percentile={p_:.1f} seeds_below={nb_}/30")

# 随机同形对照 (随机选股elig + 同样跳爆发日) 与 bootstrap (确定性交易)
rnd = stats(seeds, 0.005, s, e, cand_vr, P_coarse)
boot = bootstrap_p10(D['trades'], 0.005)
print(f"RANDOM_CONTROL med={rnd['med']:.4f} p10={rnd['p10']:.4f} det_incr={D['term']-rnd['med']:.4f} (3071随机版增量=2.0426)")
print(f"BOOTSTRAP det_trades_p10={boot:.4f} det_trades={D['ntr']} (3071 seed0随机版=1.8054)")

# 周t vs elig粗复权等权 (确定性曲线; 随机版中位曲线对照)
ew = np.zeros(T)
for t in range(s, e+1):
    ii = np.where(elig[t])[0]; ew[t] = Rc[t, ii].mean() if len(ii) else 0.0
ew_full = float(np.prod(1+ew[s:e+1]))
print(f"EW_ELIG_COARSE terminal={ew_full:.4f} det_excess_ratio={D['term']/ew_full-1:+.4f} random_med_excess_ratio={var['med']/ew_full-1:+.4f}")
def weekly_vals(curve_at_t, ss, ee):
    wk = {}
    for t in range(ss, ee+1):
        key = datetime.date.fromisoformat(days[t]).isocalendar()[:2]; wk[key] = curve_at_t(t)
    return np.diff(np.log(np.array([wk[k] for k in sorted(wk)])))
cum_b = np.cumprod(1+ew)
w_b = weekly_vals(lambda t: cum_b[t]/cum_b[s-1], s, e)
for lab, cur in [('deterministic', D['eq']), ('random_median_curve', var['curve'])]:
    w_s = weekly_vals(lambda t, cur=cur: cur[t-s], s, e)
    m = min(len(w_s), len(w_b)); diff = w_s[:m]-w_b[:m]
    tstat = diff.mean()/(diff.std(ddof=1)/math.sqrt(m)); pval = math.erfc(abs(tstat)/math.sqrt(2))
    print(f"WEEKLY {lab} vs elig_coarseEW n={m} excess={diff.mean():.5f} t={tstat:.4f} p~{pval:.4f}")

def five_det(term, a, b, p10_rnd, incr, bt):
    return [term > 1.44, a > 1 and b > 1, p10_rnd > 1, incr > 0.2, bt > 1]
fl = five_det(D['term'], seg_det['2021-23']['term'], seg_det['2024-26']['term'], var['p10'], D['term']-rnd['med'], boot)
print(f"FIVE deterministic lines={fl} score={sum(fl)}/5 (det_term>1.44, det_seg_both>1, random30_p10>1, det_incr>0.2, boot_det_p10>1)")

# 代码末位奇偶两半 (爆发日仍按全候选计数>20判定, 同3071)
half_lines, half_det = {}, {}
for name, univ in [('odd', lastdigit % 2 == 1), ('even', lastdigit % 2 == 0)]:
    ch = cand_lists(s, e, univ=univ, skip_burst=True)
    chr_ = cand_lists(s, e, univ=univ, random=True, skip_burst=True)
    dh = det(s, e, ch); rh = stats(seeds, 0.005, s, e, ch, P_coarse); rr = stats(seeds, 0.005, s, e, chr_, P_coarse)
    hseg = {}
    for lab, a, b in [('2021-23','2021-01-04','2023-12-31'), ('2024-26','2024-01-01','2026-11-30')]:
        ss, ee = seg_bounds(a, b); hseg[lab] = det(ss, ee, cand_lists(ss, ee, univ=univ, skip_burst=True))
    bh = bootstrap_p10(dh['trades'], 0.005)
    lh = five_det(dh['term'], hseg['2021-23']['term'], hseg['2024-26']['term'], rh['p10'], dh['term']-rr['med'], bh)
    half_lines[name] = lh; half_det[name] = dh['term']
    p_, nb_ = pctile_of(rh['terms'], dh['term'])
    print(f"HALF {name} det_term={dh['term']:.4f} det_dd={dh['dd']:.4f} det_trades={dh['ntr']} det_seg={hseg['2021-23']['term']:.4f}/{hseg['2024-26']['term']:.4f} | random_med={rh['med']:.4f} p10={rh['p10']:.4f} p90={rh['p90']:.4f} det_minus_med={dh['term']-rh['med']:+.4f} det_percentile={p_:.1f} seeds_below={nb_}/30 random_control={rr['med']:.4f} det_incr={dh['term']-rr['med']:.4f} boot_det_p10={bh:.4f} lines={lh} score={sum(lh)}/5")

formal = int(all(fl) and all(all(v) for v in half_lines.values()))
print(f"GATE det_full_five={all(fl)} both_halves_five={all(all(v) for v in half_lines.values())} odd_det={half_det['odd']:.4f} even_det={half_det['even']:.4f}")
print("TRIALS configs=1 (lexicographic deterministic selection vs 3071 random); no threshold/sort-key scan, all reported")
print(f"formal_pass={formal}")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
