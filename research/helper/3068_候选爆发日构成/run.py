#!/usr/bin/env python3
"""3068 冷门候选爆发日构成: 只归因, 不调参. paper only.
冷门引擎信号层逐字复用3061 (粗复权口径, 与3063稀疏归因同口径):
主板前缀, 上市>=120日, 价>=3, PIT逐日isST剔除, 近60日无|单日收益|>25%,
候选=20日涨幅分位>0.6+20日均成交额分位<=0.2+相对60日高回撤分位<=0.2;
T日信号, T+1收盘买(复核资格/有成交/非封涨停), 8槽等权, 持10日收盘卖,
封跌停/停牌顺延, 成本固定往返比例, 30种子.
爆发日冻结定义(任务给定): 信号日T候选数 mask[T].sum()>20. 另报>10/>30仅描述, 全报不挑.
归因口径:
- 构成: 30种子逐入场日统计; 过滤后候选=入场日候选表剔除当时已持仓;
  进槽=实际买入笔数; 截断=过滤后候选-进槽(含空槽=0日全截断).
- 收益: 逐笔净收益=r-cost (r为粗复权持仓期收益, 入场日不计/出场日计入);
  份额一=sum(逐笔净)占比(描述性, 不含复利/槽位资本权重);
  份额二=资本加权 sum(入场时槽资本*(r-cost))/sum(全部已平仓同式) 逐种子后取中位;
  期末未平仓(原引擎市值计入终值, 未扣成本)不入逐笔统计, 单独计数.
- 等权当日收益: elig当日股票粗复权Rc均值(截尾后), 信号日与入场日分别报.
先复刻校验: 粗复权全期2.3811, 候选/日中位4.0均值5.89, 零候选203/1430.
试验计数=1冻结定义, 无阈值扫描. formal_pass=0 (奇半<2, 周t不显著已知)."""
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
def cand_lists(s_, e_, univ=None, random=False):
    out = {}
    for t in range(s_, e_):
        mm = (elig[t] & traded[t] & ~luS[t]) if random else (mask[t-1] & traded[t] & elig[t] & ~luS[t])
        if univ is not None: mm = mm & univ
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat, record=False):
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
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; cap_ent[j] = cap[j]
            if record:
                picks_log.append((t, len(cands[t]), len(cl), len(free), len(pick)))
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

seeds = list(range(30))
cand = cand_lists(s, e); cand_r = cand_lists(s, e, random=True)

# ---------- 复刻校验 ----------
coarse_full = stats(seeds, 0.005, s, e, cand, P_coarse)
print(f"COARSE_REPLICA full med={coarse_full['med']:.4f} p10={coarse_full['p10']:.4f} p90={coarse_full['p90']:.4f} dd_med={coarse_full['dd']:.4f} trades_med={coarse_full['ntr']:.0f} target=2.3811")
coarse_half = {}
for name, univ in [('odd', lastdigit % 2 == 1), ('even', lastdigit % 2 == 0)]:
    rh = stats(seeds, 0.005, s, e, cand_lists(s, e, univ=univ), P_coarse)
    coarse_half[name] = rh['med']
    print(f"COARSE_REPLICA half_{name} med={rh['med']:.4f} p10={rh['p10']:.4f} target={'1.8850' if name=='odd' else '2.1783'}")

# ---------- 爆发日分布 ----------
for thr in (10, 20, 30):
    b = cn > thr
    print(f"BURST_DIST thr>{thr} days={int(b.sum())}/{len(cn)} share={b.mean():.4f} cand_on_burst={int(cn[b].sum())} cand_share={cn[b].sum()/cn.sum():.4f} cand_per_burst_day_mean={cn[b].mean() if b.any() else float('nan'):.2f} median={np.median(cn[b]) if b.any() else float('nan'):.1f} max={int(cn[b].max()) if b.any() else 0}")
print("BURST_YEAR year sig_days burst>20 share cand_mean cand_max burst_cand_share")
for y in range(2021, 2027):
    idx = [k for k, t in enumerate(sig) if days[t][:4] == str(y)]
    c = cn[idx]; b = c > 20
    print(f"BURST_YEAR {y} sig_days={len(idx)} burst_days={int(b.sum())} share={b.mean():.4f} cand_mean={c.mean():.2f} cand_median={np.median(c):.1f} cand_max={int(c.max())} burst_cand={int(c[b].sum())} burst_cand_share={(c[b].sum()/c.sum() if c.sum() else float('nan')):.4f} zero_days={int((c==0).sum())}")
# 爆发日清单(>20) 日期:候选数
blist = [(days[sig[k]], int(cn[k])) for k in range(len(sig)) if cn[k] > 20]
print(f"BURST_LIST n={len(blist)} " + " ".join(f"{d}:{c}" for d, c in blist))
# 连续爆发段
runs = []; cur = []
for k in range(len(sig)):
    if cn[k] > 20: cur.append(k)
    elif cur: runs.append(cur); cur = []
if cur: runs.append(cur)
print(f"BURST_RUNS n_runs={len(runs)} lengths={[len(r) for r in runs]} max_run={max((len(r) for r in runs), default=0)}")

# ---------- 等权当日收益关系 ----------
ew = np.zeros(T); ew_n = np.zeros(T, int)
for t in sig + [e]:
    ii = np.where(elig[t])[0]; ew_n[t] = len(ii)
    ew[t] = Rc[t, ii].mean() if len(ii) else 0.0
for thr in (10, 20, 30):
    b = cn > thr
    sig_ew = np.array([ew[t] for t in sig]); ent_ew = np.array([ew[t+1] for t in sig])
    print(f"EW_REL thr>{thr} burst_sigday_ew_mean={sig_ew[b].mean():.5f} median={np.median(sig_ew[b]):.5f} nonburst_mean={sig_ew[~b].mean():.5f} median={np.median(sig_ew[~b]):.5f} burst_entday_ew_mean={ent_ew[b].mean():.5f} median={np.median(ent_ew[b]):.5f} nonburst_ent_mean={ent_ew[~b].mean():.5f} median={np.median(ent_ew[~b]):.5f}")
sig_ew = np.array([ew[t] for t in sig]); ent_ew = np.array([ew[t+1] for t in sig])
print(f"EW_REL corr(cand,sigday_ew)={np.corrcoef(cn, sig_ew)[0,1]:.4f} corr(cand,entday_ew)={np.corrcoef(cn, ent_ew)[0,1]:.4f} ew_all_mean={sig_ew.mean():.5f}")
# 逐年爆发日等权
for y in range(2021, 2027):
    idx = [k for k, t in enumerate(sig) if days[t][:4] == str(y)]
    b = cn[idx] > 20
    if b.any():
        print(f"EW_YEAR {y} burst_sigday_ew_mean={sig_ew[idx][b].mean():.5f} nonburst_mean={sig_ew[idx][~b].mean():.5f} burst_entday_ew_mean={ent_ew[idx][b].mean():.5f} nonburst_ent_mean={ent_ew[idx][~b].mean():.5f}")

# ---------- 构成与收益贡献 (30种子, 0.5%成本) ----------
all_trades = []   # (seed, ent, exit, stock, gross, net, cap_ent, sig_cand)
pick_rows = []    # (seed, ent, sig_cand, cand_raw, cand_filtered, free, picks)
terminals = []; open_all = []
for sd in seeds:
    eq, tr, pl, op = run(sd, 0.005, s, e, cand, P_coarse, record=True)
    open_all.extend((sd,)+x+(int(mask[x[0]-1].sum()),) for x in op)
    terminals.append(eq[-1])
    for (ent, ex, i, r, net, ce) in tr:
        all_trades.append((sd, ent, ex, i, r, net, ce, int(mask[ent-1].sum())))
    for (t, raw, filt, free, pk) in pl:
        pick_rows.append((sd, t, int(mask[t-1].sum()), raw, filt, free, pk))
print(f"OPEN_END n={len(open_all)} per_seed={len(open_all)/30:.2f} burst_open={sum(1 for x in open_all if x[5]>20)} mark_contrib_sum={sum(x[3]*x[4] for x in open_all):.4f}")
# 爆发日逐日明细(30种子合计)
from collections import defaultdict
bd = defaultdict(list)
for r in pick_rows:
    if r[2] > 20: bd[r[1]].append(r)
for t in sorted(bd):
    rows = bd[t]
    print(f"BURST_DAY {days[t-1]}->{days[t]} sig_cand={rows[0][2]} raw_mean={np.mean([r[3] for r in rows]):.1f} filt_mean={np.mean([r[4] for r in rows]):.1f} picks_total30={sum(r[6] for r in rows)} nofree_seeds={sum(1 for r in rows if r[5]==0)}/30")
print(f"TRADES_ALL n={len(all_trades)} per_seed_median={np.median([sum(1 for x in all_trades if x[0]==sd) for sd in seeds]):.0f} terminal_med={np.median(terminals):.4f}")

def composition(thr):
    for lab, sel in [('burst', lambda c: c > thr), ('nonburst', lambda c: c <= thr)]:
        rows = [r for r in pick_rows if sel(r[2])]
        # 入场日口径: 仅候选表非空日 (cand_lists只含非空); 信号日总数另报
        filt = sum(r[4] for r in rows); pk = sum(r[6] for r in rows); raw = sum(r[3] for r in rows)
        nofree = sum(1 for r in rows if r[5] == 0); trunc_days = sum(1 for r in rows if r[4] > r[6])
        print(f"COMPOSITION thr>{thr} {lab} seed_entry_days_with_cand={len(rows)} per_seed={len(rows)/30:.1f} cand_raw={raw} cand_filtered_excl_held={filt} picks={pk} pick_rate={pk/max(filt,1):.4f} trunc_rate={1-pk/max(filt,1):.4f} trunc_n={filt-pk} nofree_days={nofree} nofree_share={nofree/max(len(rows),1):.4f} trunc_days={trunc_days} trunc_day_share={trunc_days/max(len(rows),1):.4f} filt_per_day={filt/max(len(rows),1):.2f} picks_per_day={pk/max(len(rows),1):.2f}")
for thr in (10, 20, 30):
    composition(thr)

def trade_stats(thr):
    for lab, sel in [('burst', lambda c: c > thr), ('nonburst', lambda c: c <= thr), ('all', lambda c: True)]:
        tr = [x for x in all_trades if sel(x[7])]
        net = np.array([x[5] for x in tr]); gross = np.array([x[4] for x in tr])
        hold = np.array([x[2]-x[1] for x in tr])
        print(f"TRADE_RET thr>{thr} {lab} n={len(tr)} n_share={len(tr)/len(all_trades):.4f} net_mean={net.mean():.5f} net_median={np.median(net):.5f} gross_mean={gross.mean():.5f} win_rate={(net>0).mean():.4f} sum_net={net.sum():.4f} hold_median={np.median(hold):.0f}")
    # 份额
    tot_sum = sum(x[5] for x in all_trades)
    b_sum = sum(x[5] for x in all_trades if x[7] > thr)
    print(f"TRADE_SHARE thr>{thr} sum_net_share_burst={b_sum/tot_sum:.4f} sum_net_burst={b_sum:.4f} sum_net_all={tot_sum:.4f}")
    cap_shares = []
    for sd in seeds:
        tr = [x for x in all_trades if x[0] == sd]
        bcap = sum(x[6]*x[5] for x in tr if x[7] > thr)
        acap = sum(x[6]*x[5] for x in tr)
        cap_shares.append(bcap/acap if acap != 0 else float('nan'))
        if sd == 0 and thr == 20:
            op0 = [x for x in open_all if x[0] == 0]
            print(f"CAP_CHECK seed0 closed_cap_net={acap:.6f} open_mark={sum(x[3]*x[4] for x in op0):.6f} sum={acap+sum(x[3]*x[4] for x in op0):.6f} terminal_minus1={terminals[0]-1:.6f}")
    cap_shares = np.array(cap_shares)
    print(f"CAP_SHARE thr>{thr} burst_cap_weighted_share_of_closed_cap_net median={np.median(cap_shares):.4f} p10={np.percentile(cap_shares,10):.4f} p90={np.percentile(cap_shares,90):.4f} mean={cap_shares.mean():.4f}")
for thr in (10, 20, 30):
    trade_stats(thr)

# 逐年爆发笔收益 (thr>20)
print("TRADE_YEAR thr>20 by entry year")
for y in range(2021, 2027):
    for lab, sel in [('burst', lambda c: c > 20), ('nonburst', lambda c: c <= 20)]:
        tr = [x for x in all_trades if days[x[1]][:4] == str(y) and sel(x[7])]
        if tr:
            net = np.array([x[5] for x in tr])
            print(f"TRADE_YEAR {y} {lab} n={len(tr)} net_mean={net.mean():.5f} net_median={np.median(net):.5f} sum_net={net.sum():.4f} win_rate={(net>0).mean():.4f}")
        else:
            print(f"TRADE_YEAR {y} {lab} n=0")

# ---------- P2 固定表素材 (粗复权) ----------
for cost in (0.0025, 0.005, 0.01):
    r = coarse_full if cost == 0.005 else stats(seeds, cost, s, e, cand, P_coarse)
    print(f"COST {cost:.4f} med={r['med']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} dd_med={r['dd']:.4f} trades_med={r['ntr']:.0f}")
def seg(a, b, univ=None):
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    return stats(seeds, 0.005, ss, ee, cand_lists(ss, ee, univ=univ), P_coarse), ss, ee
seg1, _, _ = seg('2021-01-04', '2023-12-31'); seg2, _, _ = seg('2024-01-01', '2026-11-30')
print(f"SEG 2021-23 med={seg1['med']:.4f} p10={seg1['p10']:.4f} dd={seg1['dd']:.4f} | 2024-26 med={seg2['med']:.4f} p10={seg2['p10']:.4f} dd={seg2['dd']:.4f}")
years = {}
for y in range(2021, 2027):
    r, ss, ee = seg(f'{y}-01-01', f'{y}-12-31' if y < 2026 else '2026-11-30'); years[y] = (r, ss, ee)
    print(f"YEAR {y} {days[ss]}..{days[ee]} ndays={ee-ss+1} med={r['med']:.4f} p10={r['p10']:.4f} dd={r['dd']:.4f}")
# 等权(elig粗复权)全期/逐年, 本项自有锚, 与3061精确等权不可直接比
ew_full = float(np.prod(1+ew[s:e+1])); nav = np.cumprod(1+ew[s:e+1])
print(f"EW_ELIG_COARSE terminal={ew_full:.4f} mdd={float((nav/np.maximum.accumulate(nav)-1).min()):.4f} mean_daily={ew[s:e+1].mean():.5f} n_med={int(np.median(ew_n[s:e+1]))} excess_ratio={coarse_full['med']/ew_full-1:+.4f} diff={coarse_full['med']-ew_full:+.4f}")
for y in range(2021, 2027):
    r, ss, ee = years[y]; en = float(np.prod(1+ew[ss:ee+1]))
    print(f"YEARCMP_EW {y} cold_med={r['med']:.4f} ew_elig_coarse={en:.4f} excess={r['med']/en-1:+.4f} win={int(r['med']>en)}")
# 周t vs elig粗复权等权 (3061精确锚t=1.1840已知, 本锚不同仅描述)
def weekly_vals(curve_at_t, ss, ee):
    wk = {}
    for t in range(ss, ee+1):
        key = datetime.date.fromisoformat(days[t]).isocalendar()[:2]; wk[key] = curve_at_t(t)
    return np.diff(np.log(np.array([wk[k] for k in sorted(wk)])))
cum_b = np.cumprod(1+ew)
w_b = weekly_vals(lambda t: cum_b[t]/cum_b[s-1], s, e)
w_strat = weekly_vals(lambda t: coarse_full['curve'][t-s], s, e)
m = min(len(w_strat), len(w_b)); diff = w_strat[:m]-w_b[:m]
tstat = diff.mean()/(diff.std(ddof=1)/math.sqrt(m)); pval = math.erfc(abs(tstat)/math.sqrt(2))
print(f"WEEKLY vs elig_coarseEW n={m} strat_mean={w_strat[:m].mean():.5f} bench_mean={w_b[:m].mean():.5f} excess={diff.mean():.5f} t={tstat:.4f} p~{pval:.4f} (3061 exact-anchor t=1.1840 known)")
rnd = stats(seeds, 0.005, s, e, cand_r, P_coarse)
print(f"RANDOM med={rnd['med']:.4f} p10={rnd['p10']:.4f} increment={coarse_full['med']-rnd['med']:.4f}")
roll = [years[y][0]['med'] for y in range(2023, 2027)]
print(f"ROLL fixed-param cum2023-26={np.prod(roll):.4f} years={[f'{x:.4f}' for x in roll]}")
_, tr0, _, _ = run(0, 0.005, s, e, cand, P_coarse); boot = bootstrap_p10(tr0, 0.005)
def five(med, a, b, p10, incr, bt): return [med > 1.44, a > 1 and b > 1, p10 > 1, incr > 0.2, bt > 1]
fl = five(coarse_full['med'], seg1['med'], seg2['med'], coarse_full['p10'], coarse_full['med']-rnd['med'], boot)
print(f"FIVE full lines={fl} score={sum(fl)}/5 boot_p10={boot:.4f} seed0_trades={len(tr0)}")
half_med, half_lines = {}, {}
for name, univ in [('odd', lastdigit % 2 == 1), ('even', lastdigit % 2 == 0)]:
    ch = cand_lists(s, e, univ=univ); chr_ = cand_lists(s, e, univ=univ, random=True)
    rh = stats(seeds, 0.005, s, e, ch, P_coarse); rr = stats(seeds, 0.005, s, e, chr_, P_coarse)
    h1, _, _ = seg('2021-01-04', '2023-12-31', univ=univ)
    h2, _, _ = seg('2024-01-01', '2026-11-30', univ=univ)
    _, trh, _, _ = run(0, 0.005, s, e, ch, P_coarse); bh = bootstrap_p10(trh, 0.005)
    lh = five(rh['med'], h1['med'], h2['med'], rh['p10'], rh['med']-rr['med'], bh)
    half_med[name] = rh['med']; half_lines[name] = lh
    print(f"HALF {name} med={rh['med']:.4f} p10={rh['p10']:.4f} p90={rh['p90']:.4f} dd={rh['dd']:.4f} seg={h1['med']:.4f}/{h2['med']:.4f} random={rr['med']:.4f} incr={rh['med']-rr['med']:.4f} boot_p10={bh:.4f} trades_med={rh['ntr']:.0f} lines={lh} score={sum(lh)}/5")
print(f"GATE full_five={all(fl)} both_halves_five={all(all(v) for v in half_lines.values())} odd_med={half_med['odd']:.4f} even_med={half_med['even']:.4f} both_halves>=2:{all(v>=2 for v in half_med.values())} weekly_t_eligEW={tstat:.4f} weekly_t_3061exact=1.1840 true_OOS=failed_prior_not_rerun")
print("TRIALS configs=1 frozen burst definition (>20 task-given); >10/>30 descriptive only, all reported, no selection")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
