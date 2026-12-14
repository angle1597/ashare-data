#!/usr/bin/env python3
"""4056 随机对照千次(4012同口径独立种子复核): paper only, formal_pass=0.
与4012口径完全相同(同入场时序合格池随机,定义见下), 唯一差异=安慰剂rng种子:
批次A rng=100000+b 逐字复现4012(中位0.9347/99.70分位 assert不过停);
批次B rng=4056000+b 独立新1000次; 另报A+B合并2000次分位. 其余逐字同4012.

机制一句: 若冷门三过滤(20日涨幅分位>0.6+低成交额+远离60日高)真有选股信息,
同入场日同槽位换成合格池随机股后终值应系统性塌陷; 若不塌陷, 终值只是
合格池暴露+槽位时序+成本结构的产物.

随机对照定义(主口径, 匹配安慰剂, 全引擎力学非近似):
- 实际=3071变体(爆发日候选>20不进槽), 30种子0-29, 冻结引擎逐字参考
  ref3071/run.py 与 4002/run.py, 先复现中位2.7307 assert不过停.
- 每次安慰剂固定某个实际种子的入场日+槽位表(哪天哪槽进几只, 含爆发日
  跳过与候选稀缺造成的现金拖累时序), 只把股票换成入场日合格池
  elig[t]&traded[t]&~luS[t] 内均匀随机抽选(无放回, 排除安慰剂当时已持仓;
  候选股本身也在合格池内不剔除, 抽中占比另报). 非候选池内换种子.
- 其余力学与引擎完全相同: 8槽各1/8起始资本(槽内复利漂移), 持10日,
  封跌停/停牌顺延至可卖日, 窗口末强平, 未到期持仓按末日粗复权价市值
  (不扣成本, 同引擎eq口径), 往返成本在卖出时按比例扣.
- 唯一与实际的次生差异: 安慰剂股顺延更久时该槽下一次预定入场被跳过
  (现金/持仓如实保留, 跳过笔数另报); 顺延更短时现金闲置至下次预定入场.
  这是固定时序的必然结果, 不是近似误差.
- 实现为事件驱动(只处理预定入场事件+到期), 终值与逐日引擎数学等价:
  用实际30种子各自股票回放匹配引擎, 终值须与冻结引擎逐种子一致(assert).
  故1000次是1000次完整组合模拟, 不是逐笔前向收益近似.
- 1000次轮换30张时序表(b%30, 种子0-9各34次其余33次), rng种子100000+b.
  三档成本0.25/0.5/1%在同一批抽选中并行记账(卖出因子=价比-成本).
- 敏感性(非主口径): 3071原随机同形对照=合格池随机+空槽即补(入场日内生,
  现金拖累更小), 30种子复现其变体随机中位0.6881作定义差异对照.

统计: 实际终值=30种子中位2.7307(另报每种子对其时序表安慰剂子集的分位);
分位=安慰剂中<=实际的占比; z=(实际-安慰剂均值)/安慰剂sd, 是标准化距离
非t统计量(sd为安慰剂分布本身的离散度, 不是均值标准误, 不除sqrt(1000));
经验p=(1+#(安慰剂>=实际))/1001. 另报对数终值z(终值分布右偏).
试验计数: 0个新策略配置; 1个预定安慰剂定义x1000次抽选+三档成本并行
+30种子敏感性对照, 全报不挑.
"""
import sys, os, math, datetime, time, hashlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
t0 = time.time()
W = pathlib.Path.home() / "workspace"
for p in ["18w-work/data/cache_full5_v2.npz", "18w-work/bs_aligned_v2.npz"]:
    h = hashlib.sha256((W / p).read_bytes()).hexdigest()[:16]
    print(f"INPUT {p} sha256_16={h}")
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy(); isST = bs['isST']
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎信号层 (3071/4002 verbatim) ----------
main = np.array([s[2:5] in ('600', '601', '603', '605', '000', '001', '002', '003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o + 0.5) / len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P_coarse = np.cumprod(1 + Rc, axis=0)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window {days[s]}..{days[e]} days={e - s + 1}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn == 0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())}")
print(f"BURST_DAYS n={int((cn > 20).sum())}/{len(sig)}")

# ---------- 组合引擎 (3071 verbatim + 入场表记录) ----------
def cand_lists(s_, e_, random=False, skip_burst=False):
    out = {}
    for t in range(s_, e_):
        if skip_burst and int(mask[t - 1].sum()) > 20: continue
        mm = (elig[t] & traded[t] & ~luS[t]) if random else (mask[t - 1] & traded[t] & elig[t] & ~luS[t])
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out

def run(seed, cost, s_, e_, cands, Pmat):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0 / K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e_ - s_ + 1); trades = 0; entries = []
    for t in range(s_, e_ + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e_):
                r = Pmat[t, i] / Pmat[ent[j], i] - 1; cap[j] *= (1 + r - cost); hold[j] = -1; trades += 1
        if t < e_ and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + Hd; entries.append((t, j, int(i)))
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * Pmat[t, hold[j]] / Pmat[ent[j], hold[j]]
        eq[t - s_] = v.sum()
    return eq, trades, entries

def stats(seeds, cost, s_, e_, cands):
    terms, dds, ntr, curves = [], [], [], []
    for sd in seeds:
        eq, tr, _ = run(sd, cost, s_, e_, cands, P_coarse)
        terms.append(eq[-1]); curves.append(eq); ntr.append(tr)
        dds.append(np.min(eq / np.maximum.accumulate(eq) - 1))
    terms = np.array(terms); curve = np.median(curves, axis=0)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)), dd=float(np.median(dds)),
                curve_dd=float(np.min(curve / np.maximum.accumulate(curve) - 1)),
                ntr=float(np.median(ntr)), curve=curve, terms=terms)

seeds = list(range(30))
cand_v = cand_lists(s, e, skip_burst=True)
var05 = stats(seeds, 0.005, s, e, cand_v)
print(f"VARIANT_REPLICA med={var05['med']:.4f} p10={var05['p10']:.4f} p90={var05['p90']:.4f} dd_seedmed={var05['dd']:.4f} curve_dd={var05['curve_dd']:.4f} trades_med={var05['ntr']:.0f} target=2.7307")
assert abs(var05['med'] - 2.7307) < 0.00005, "variant replica failed, stop"
print("REPLICA_OK variant=2.7307")

# 实际30张入场时序表 + 终值 (0.5%引擎逐种子)
schedules, actual_terms = [], []
for sd in seeds:
    eq, tr, entries = run(sd, 0.005, s, e, cand_v, P_coarse)
    schedules.append(entries); actual_terms.append(eq[-1])
actual_terms = np.array(actual_terms)
assert np.allclose(actual_terms, var05['terms'])
ent_counts = [len(x) for x in schedules]
print(f"SCHEDULE entries_per_seed min={min(ent_counts)} median={np.median(ent_counts):.0f} max={max(ent_counts)} entry_days_median={np.median([len(set(t for t, _, _ in x)) for x in schedules]):.0f}")
print(f"ACTUAL terms seed_min={actual_terms.min():.4f} p10={np.percentile(actual_terms,10):.4f} median={np.median(actual_terms):.4f} p90={np.percentile(actual_terms,90):.4f} seed_max={actual_terms.max():.4f}")

# ---------- 匹配安慰剂事件引擎 ----------
# next_exit[t,i]=t起第一个可卖日(traded&非封跌停), 无则T(哨兵)
exitable = traded & ~dnS
next_exit = np.full((T + 1, N), T, dtype=np.int32)
for t in range(T - 1, -1, -1):
    next_exit[t] = np.where(exitable[t], t, next_exit[t + 1])
pools = {t: np.where(elig[t] & traded[t] & ~luS[t])[0].tolist() for t in range(s, e)}
pool_sizes = [len(pools[t]) for t in pools]
print(f"POOL elig_entry_pool/day median={np.median(pool_sizes):.0f} min={min(pool_sizes)} max={max(pool_sizes)} (入场日口径 elig&traded&非封涨停)")
COSTS = [0.0025, 0.005, 0.01]

def matched_run(entries, rng=None, replay=False):
    """固定入场表(entries=[(t,slot,stock)]按t升序); replay=True用原股, 否则合格池随机.
    返回三档成本终值, 实际进槽数, 跳过数, 抽中候选数."""
    K = 8
    caps = [[1.0 / K] * len(COSTS) for _ in range(K)]
    hold = [None] * K  # (stock, ent_t, exit_t or None=未到期市值)
    n_in = n_skip = n_cand_hit = 0
    # 按日分组以便同日无放回+排除已持仓
    by_day = {}
    for (t, j, i) in entries: by_day.setdefault(t, []).append((j, i))
    for t in sorted(by_day):
        # 到期卖出(exit_t<=t者, 含同日先卖后买, 同冻结引擎)
        for j in range(K):
            if hold[j] is not None and hold[j][2] is not None and hold[j][2] <= t:
                i, ent_t, ex_t = hold[j]
                ratio = P_coarse[ex_t, i] / P_coarse[ent_t, i]
                for ci, c in enumerate(COSTS): caps[j][ci] *= (ratio - c)
                hold[j] = None
        held = set(h[0] for h in hold if h is not None)
        drawn = set()
        for (j, orig_i) in by_day[t]:
            if hold[j] is not None:
                n_skip += 1; continue
            if replay:
                i = orig_i
            else:
                pool = pools[t]; m = len(pool)
                while True:
                    i = pool[int(rng.integers(m))]
                    if i not in held and i not in drawn: break
                drawn.add(i)
                if mask[t - 1, i]: n_cand_hit += 1
            exd = t + 10
            if exd > e:
                ex_t = None  # 未到期, 末日市值不扣成本(同引擎)
            else:
                ex_t = min(int(next_exit[exd, i]), e)  # 无可卖日则末日强平
            hold[j] = (i, t, ex_t); n_in += 1
    terms = [0.0] * len(COSTS)
    for j in range(K):
        if hold[j] is not None:
            i, ent_t, ex_t = hold[j]
            if ex_t is None:
                ratio = P_coarse[e, i] / P_coarse[ent_t, i]
                for ci in range(len(COSTS)): terms[ci] += caps[j][ci] * ratio
            else:
                ratio = P_coarse[ex_t, i] / P_coarse[ent_t, i]
                for ci, c in enumerate(COSTS): terms[ci] += caps[j][ci] * (ratio - c)
        else:
            for ci in range(len(COSTS)): terms[ci] += caps[j][ci]
    return terms, n_in, n_skip, n_cand_hit

# 等价性验证: 实际原股回放须逐种子复现冻结引擎终值(0.5%列)
max_err = 0.0
for sd in seeds:
    terms, n_in, n_skip, _ = matched_run(schedules[sd], replay=True)
    max_err = max(max_err, abs(terms[1] - actual_terms[sd]))
    assert n_skip == 0, f"replay skip seed={sd}"
print(f"MATCHED_ENGINE_EQUIVALENCE replay30 max_abs_err_vs_frozen={max_err:.3e} skip=0")
assert max_err < 1e-9

# ---------- 安慰剂两批各1000次: A复现4012种子, B独立新种子 ----------
NB = 1000
def placebo_batch(seed0, label):
    pl = np.zeros((NB, len(COSTS))); sid = np.zeros(NB, int)
    ins_, skips_, hits_ = [], [], []
    for b in range(NB):
        sd = b % 30; sid[b] = sd
        rng = np.random.default_rng(seed0 + b)
        terms, n_in, n_skip, n_hit = matched_run(schedules[sd], rng=rng)
        pl[b] = terms; ins_.append(n_in); skips_.append(n_skip); hits_.append(n_hit)
    ins_, skips_, hits_ = map(np.array, (ins_, skips_, hits_))
    print(f"PLACEBO_RUNS batch={label} seed0={seed0} n={NB} entries_in median={np.median(ins_):.0f} min={ins_.min()} max={ins_.max()} skipped_due_delay median={np.median(skips_):.0f} mean={skips_.mean():.2f} max={skips_.max()} cand_hit_total={hits_.sum()} cand_hit_share={hits_.sum()/ins_.sum():.5f}")
    return pl, sid
placeboA, sched_idA = placebo_batch(100000, "A_recheck4012")
placebo, sched_id = placebo_batch(4056000, "B_new4056")

# 实际三档成本终值中位(30种子)
actual_med = {}
for ci, c in enumerate(COSTS):
    st = var05 if c == 0.005 else stats(seeds, c, s, e, cand_v)
    actual_med[c] = st
    print(f"COST {c:.4f} actual_med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_seedmed={st['dd']:.4f} curve_dd={st['curve_dd']:.4f} trades_med={st['ntr']:.0f}")

for ci, c in enumerate(COSTS):
    x = placebo[:, ci]; a = actual_med[c]['med']
    pctile = float((x <= a).mean() * 100)
    z = (a - x.mean()) / x.std(ddof=1)
    lz = (math.log(a) - np.log(x).mean()) / np.log(x).std(ddof=1)
    p_emp = (1 + int((x >= a).sum())) / (NB + 1)
    print(f"PLACEBO cost={c:.4f} mean={x.mean():.4f} sd={x.std(ddof=1):.4f} median={np.median(x):.4f} p5={np.percentile(x,5):.4f} p10={np.percentile(x,10):.4f} p90={np.percentile(x,90):.4f} p95={np.percentile(x,95):.4f} p99={np.percentile(x,99):.4f} max={x.max():.4f} frac_gt1={float((x>1).mean()):.4f}")
    print(f"ACTUAL_VS_PLACEBO cost={c:.4f} actual_median={a:.4f} percentile={pctile:.2f} z_raw={z:.4f} z_log={lz:.4f} p_emp={p_emp:.4f} diff_vs_placebo_median={a-np.median(x):+.4f} ratio_vs_placebo_median={a/np.median(x):.4f} n_placebo_ge_actual={int((x>=a).sum())}")

# 每实际种子 vs 其时序表安慰剂子集分位(0.5%)
seed_pcts = []
for sd in seeds:
    x = placebo[sched_id == sd, 1]
    seed_pcts.append(float((x <= actual_terms[sd]).mean() * 100))
seed_pcts = np.array(seed_pcts)
print(f"SEEDWISE_PERCENTILE cost=0.0050 n_subsets=30 subset_n=33or34 median={np.median(seed_pcts):.2f} min={seed_pcts.min():.2f} max={seed_pcts.max():.2f} seeds_at_100={int((seed_pcts==100).sum())}/30")

# ---------- 批次A复核4012 + A/B合并2000 ----------
for ci, c in enumerate(COSTS):
    for lab, pl in [('A_recheck4012', placeboA), ('POOLED_AB_2000', np.vstack([placeboA, placebo]))]:
        x = pl[:, ci]; a = actual_med[c]['med']; nn = len(x)
        pctile = float((x <= a).mean() * 100)
        z = (a - x.mean()) / x.std(ddof=1)
        lz = (math.log(a) - np.log(x).mean()) / np.log(x).std(ddof=1)
        p_emp = (1 + int((x >= a).sum())) / (nn + 1)
        print(f"PLACEBO_{lab} cost={c:.4f} n={nn} mean={x.mean():.4f} sd={x.std(ddof=1):.4f} median={np.median(x):.4f} p5={np.percentile(x,5):.4f} p95={np.percentile(x,95):.4f} p99={np.percentile(x,99):.4f} max={x.max():.4f} frac_gt1={float((x>1).mean()):.4f}")
        print(f"ACTUAL_VS_PLACEBO_{lab} cost={c:.4f} actual_median={a:.4f} percentile={pctile:.2f} z_raw={z:.4f} z_log={lz:.4f} p_emp={p_emp:.4f} diff_vs_placebo_median={a-np.median(x):+.4f} ratio_vs_placebo_median={a/np.median(x):.4f} n_placebo_ge_actual={int((x>=a).sum())}")
assert abs(np.median(placeboA[:,1]) - 0.9347) < 0.00005, "4012 median recheck failed"
assert abs(float((placeboA[:,1] <= actual_med[0.005]['med']).mean()*100) - 99.70) < 0.005, "4012 percentile recheck failed"
print("RECHECK_4012_OK median=0.9347 percentile=99.70")

# ---------- 敏感性: 3071原随机同形(合格池随机+空槽即补, 入场日内生) 30种子 ----------
cand_vr = cand_lists(s, e, random=True, skip_burst=True)
rnd = stats(seeds, 0.005, s, e, cand_vr)
print(f"SENSITIVITY_REFILL_RANDOM cost=0.0050 seeds=30 med={rnd['med']:.4f} p10={rnd['p10']:.4f} p90={rnd['p90']:.4f} dd_seedmed={rnd['dd']:.4f} trades_med={rnd['ntr']:.0f} target3071=0.6881 (入场日内生/空槽即补, 非主口径)")

# ---------- 两段 / 逐年 (独立重跑, 0.5%, 同3071口径) ----------
def seg_stats(a, b):
    ss = days.index(next(x for x in days if x >= a)); ee = max(i for i, x in enumerate(days) if x <= b)
    return stats(seeds, 0.005, ss, ee, cand_lists(ss, ee, skip_burst=True)), ss, ee
for lab, a, b in [('2021-23', '2021-01-04', '2023-12-31'), ('2024-26', '2024-01-01', '2026-11-30')]:
    st, ss, ee = seg_stats(a, b)
    print(f"SEG {lab} {days[ss]}..{days[ee]} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_seedmed={st['dd']:.4f} trades_med={st['ntr']:.0f}")
for y in range(2021, 2027):
    st, ss, ee = seg_stats(f'{y}-01-01', f'{y}-12-31' if y < 2026 else '2026-11-30')
    print(f"YEAR {y} {days[ss]}..{days[ee]} med={st['med']:.4f} p10={st['p10']:.4f} dd_seedmed={st['dd']:.4f} trades_med={st['ntr']:.0f}")

# ---------- elig等权 + 周t ----------
ew_daily = np.zeros(e - s + 1)
for k, t in enumerate(range(s, e + 1)):
    ii = np.where(elig[t])[0]
    ew_daily[k] = Rc[t, ii].mean() if len(ii) else 0.0
ew_nav = np.cumprod(1 + ew_daily)
print(f"EW_ELIG terminal={ew_nav[-1]:.4f} curve_dd={float((ew_nav/np.maximum.accumulate(ew_nav)-1).min()):.4f}")
def weekly_logrets(curve):
    wk = {}
    for k in range(len(curve)):
        key = datetime.date.fromisoformat(days[s + k]).isocalendar()[:2]; wk[key] = curve[k]
    vals = np.array([wk[k] for k in sorted(wk)])
    return np.diff(np.log(vals))
w_b = weekly_logrets(ew_nav)
for c in COSTS:
    w_s = weekly_logrets(actual_med[c]['curve'])
    m = min(len(w_s), len(w_b)); diff = w_s[:m] - w_b[:m]
    tstat = diff.mean() / (diff.std(ddof=1) / math.sqrt(m)); pval = math.erfc(abs(tstat) / math.sqrt(2))
    print(f"WEEKLY cost={c:.4f} vs ew_elig n={m} excess={diff.mean():.5f} excess_sd={diff.std(ddof=1):.5f} t={tstat:.4f} p~{pval:.4f}")

print("NOTE in_sample_only=1 true_oos=0 rolling_oos=not_done (规则由同一样本启发, 滚动切分仍在样本内选择之后, 不构成真样本外)")
print("TRIALS new_configs=0 placebo_definition=1 (same as 4012) x1000 recheck +1000 new-seed draws, pooled2000 reported, costs=3 parallel, sensitivity=30 seeds refill-random; all reported; NOT adjusted for rule-search multiple trials")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time() - t0:.1f}")
