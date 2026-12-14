#!/usr/bin/env python3
"""2440 随机对照: 冷门池规则同日随机抽同数量主板股1000次, 实际终值分位数.

事前口径(写定于跑数前, 不看结果改):
 同数量 = 候选数口径(非入选数): 每个入场日t(大盘门above[s], s=t-1开)先数实际
  冷门候选可成交数 k_t=|mask[s] & tradable_entry[t]|(同宇宙内), 随机组同日从
  同宇宙主板池无放回抽恰好 k_t 只作随机候选集, 再喂与实际完全相同的8槽引擎
  (空槽从候选集剔除已持有后均匀无放回取, 持10日t+10收盘卖, 跌停封死/停牌顺延,
  期末强制/盯市, 截尾累乘价P, 成本往返卖出cap*=(1+r-cost))。k_t=0或门关则随机
  同日亦无候选。入选笔数不强制相等: 槽位占用/退出顺延不同仍可使笔数不同, 如实报。
 随机池(同日同宇宙): main & 代码末位奇偶(全宇宙不限) & tradable_entry[t]
  (traded、O有限>0、开盘涨幅<9.5%) & 信号日非ST(~ISST[s]) & raw close_bs[s]>=3。
  不带elig的nhist/bad60/amt/r20/off60等条件, 也不带冷门mask三条件; 剔ST/价<3
  是纪律底线, 避免随机组被禁买名单 handicapped。实际候选是该池子集。
 与2391差异: 2391随机mask:=elig全池无限供给(可成交股票日2,234,460), 空槽必有
  股可填, 随机笔数中位720 vs实际623, 且只做全宇宙、实际分位100.00。本项供给
  逐日封顶为实际候选数k_t(全宇宙门开日均约7只/日量级), 池放宽到主板可成交
  非ST价>=3, 并补奇/偶两半各1000次; 两项测的不是同一零假设, 分位数不可直接比大小。
 实际: 2394引擎原样30种子rng((seed,t)), 全/奇/偶三宇宙(分位在半宇宙elig内重算,
  大盘门仍全主板原定义), 应复现2394中位@0.5%: 全2.8759/奇1.8033/偶2.2007。
 随机: 每宇宙1000模拟向量化, 主rng种子全2440/奇2441/偶2442; 候选集逐日逐模拟
  无放回抽k_t只(整数抽+行内去重重抽), 空槽逐槽从本模拟候选集均匀抽、冲突重抽
  (与shuffle取前k同分布)。
 分位定义: 实际30种子终值中位在随机1000终值中的经验CDF分位
  =随机终值<实际中位占比*100; 随机>=实际占比另报; 补报实际p10分位与
  实际30种子各自的分位中位/最小。100.00只表示超过全部1000个随机模拟
  (分辨率<0.1%), 不等于真实概率0, 更不构成过线宣称(正式过线仍以五线+分半为准,
  本项不做五线判定)。
成本往返0.25/0.5/1%三档并行记账(同交易集)。数据cache_full5_v2+bs_aligned_v2
 (sha256断言同2394), 净值2021-01-04..2026-11-30, 主板前缀
 600/601/603/605/000/001/002/003含退市, 逐日真实isST(point-in-time)。
周t: ISO周收益; 实际vs随机为全部30x1000配对t中位。等权=同宇宙main&traded&~bad
 日均Rc复利未扣成本。无参数搜索/不扫阈值/滚动样本外未做。纸面回测, 不动真钱。
试验数: 实际3宇宙x30种子 + 随机3宇宙x1000模拟, 三档成本同交易集; 参数搜索=0。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
    assert h.hexdigest() == exp, "SHA mismatch STOP"

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = np.array([0.0025, 0.005, 0.01]); NSIM = 1000
UNIV = [("full", None, 2440), ("odd", 1, 2441), ("even", 0, 2442)]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1} odd={int((parity==1).sum())} even={int((parity==0).sum())}")
log("TRIALS actual=3univx30seeds random=3univx1000sims costs=3_same_trades param_search=0 threshold_scan=0")
log("DESIGN same_count=candidate_count_k_t_per_entry_day pool=main_same_univ_tradable_entry_nonST_raw>=3 "
    "engine=8slots_hold10_same_as_actual diff_vs_2391=2391_pool_elig_unlimited_supply_full_only")
log("NOTE 分位数不构成过线宣称; 本项不做五线判定; 纸面回测不动真钱")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

# 等权(全/半) + 大盘门(全市场原定义, 2394原样)
def eqw_curve(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    mr = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    return mr, np.cumprod(1+mr[s0:e0+1])
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
EQW = {}
for uname, par, _ in UNIV:
    mr, ec = eqw_curve(par)
    ext = np.concatenate([[1.0], ec])
    ey = {}
    for y in range(2021, 2027):
        idx = [i for i in range(s0, e0+1) if yrs[i] == y]
        ey[y] = float(np.prod(1+mr[idx[0]:idx[-1]+1]))
    EQW[uname] = dict(curve=ec, terminal=float(ec[-1]),
                      mdd=float((ext/np.maximum.accumulate(ext)-1).min()), years=ey)
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f} years=" +
        " ".join(f"{y}={ey[y]:.4f}" for y in ey))

# 冷门定义(2394原样)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
amt_raw = rsum(np.where(traded & np.isfinite(AMTBS) & (AMTBS > 0), AMTBS/100.0, 0.0), 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig_base = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
             & main & (~ISST) & np.isfinite(RAW) & (RAW >= 3) & (amt_raw > 0))
def pct_within(x, elig_):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig_[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
P = np.cumprod(1+Rc, axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)

def run_actual(cands_, K=8, Hd=10, nsim=30):
    """2394 run_cold原样(实际30种子)。"""
    nc = len(COSTS); curves = []; ntrs = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-COSTS); ntr += 1; hold[j] = -1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        curves.append(eq); ntrs.append(ntr)
    return np.array(curves), ntrs

def draw_cand_sets(rng, pool, k, S):
    """每模拟从pool无放回抽k只 -> (S,k) 股票下标。整数抽+行内去重。"""
    Lp = len(pool)
    pos = rng.integers(0, Lp, size=(S, k))
    for _ in range(100):
        # 行内重复: 排序后相邻相等
        srt = np.sort(pos, axis=1)
        dup = np.zeros_like(pos, bool)
        dup[:, 1:] = srt[:, 1:] == srt[:, :-1]
        # 把重复位置映射回原矩阵: 对每行, 值出现>1次的后续位置标 dup
        # 简化: 逐行用np.unique标记(仅有重复的行, 占比小)
        bad_rows = np.where(dup.any(1))[0]
        if len(bad_rows) == 0: break
        for r_ in bad_rows:
            seen = set(); row = pos[r_]
            for c_ in range(k):
                while int(row[c_]) in seen:
                    row[c_] = rng.integers(0, Lp)
                seen.add(int(row[c_]))
    return pool[pos]

def run_random1000(day_info, K=8, Hd=10, S=NSIM, seed=2440):
    """向量化1000模拟。day_info[t]=(pool下标数组, k_t) 或 None(门关/k=0)。
    逐日逐模拟抽k_t只候选集; 空槽逐槽从本模拟候选集均匀抽、与已持有冲突重抽,
    抽不到(候选全被持有/已取)则该槽当日不填, 同实际引擎语义。"""
    rng = np.random.default_rng(seed)
    cap = np.full((S, K, len(COSTS)), 1.0/K)
    hold = np.full((S, K), -1, dtype=int); exd = np.zeros((S, K), dtype=int)
    ent_adj = np.ones((S, K)); curves = np.empty((S, e0-s0+1, len(COSTS)))
    ntr = np.zeros(S, dtype=int); nentry = np.zeros(S, dtype=int)
    for t in range(s0, e0+1):
        if t < e0 and day_info[t] is not None:
            pool, k = day_info[t]
            cand = draw_cand_sets(rng, pool, k, S)  # (S,k)
            for j in range(K):
                need = hold[:, j] < 0
                if not need.any(): continue
                chosen = cand[np.arange(S), rng.integers(0, k, size=S)]
                for _ in range(200):
                    conflict = need & np.any(hold == chosen[:, None], axis=1)
                    if not conflict.any(): break
                    idx = np.where(conflict)[0]
                    chosen[idx] = cand[idx, rng.integers(0, k, size=len(idx))]
                else:
                    need = need & ~np.any(hold == chosen[:, None], axis=1)
                if not need.any(): continue
                sub = np.where(need)[0]; iis = chosen[sub]
                exs = np.full(len(sub), t+Hd, dtype=int)
                if t+Hd <= e0:
                    while True:
                        active = exs < e0
                        if not active.any(): break
                        ok = np.zeros(len(sub), bool)
                        ok[active] = traded[exs[active], iis[active]] & ~dnS[exs[active], iis[active]]
                        badm = active & ~ok
                        if not badm.any(): break
                        exs[badm] += 1
                hold[sub, j] = iis; exd[sub, j] = exs
                ent_adj[sub, j] = P[t-1, iis]*O[t, iis]/Cf[t-1, iis]
                nentry[sub] += 1
        for j in range(K):
            exiting = (hold[:, j] >= 0) & (exd[:, j] == t)
            if exiting.any():
                ii = hold[exiting, j]
                r = P[t, ii]/ent_adj[exiting, j]-1
                cap[exiting, j] *= (1+r[:, None]-COSTS[None, :])
                ntr[exiting] += 1; hold[exiting, j] = -1
        held = hold >= 0
        mark = np.where(held, P[t][np.maximum(hold, 0)]/np.where(held, ent_adj, 1.0), 1.0)
        curves[:, t-s0, :] = (cap*mark[:, :, None]).sum(1)
    return curves, ntr, nentry

# 统计工具(2391原样)
dts = days[s0:e0+1]
def wk_groups():
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
GROUPS = wk_groups()
def weekly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
def seg_year_curve(cur):
    segs, yrs_out = [], []
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs_out.append(float(np.median(cur[:, idx[-1]]/base)))
    return segs, yrs_out
def tstat_rows(w):
    n = w.shape[1]
    return w.mean(1)/(w.std(1, ddof=1)/np.sqrt(n))

sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
results = dict(task="2440 冷门同日同候选数随机1000次分位(全/奇/偶, 不构成过线宣称)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0]),
               costs=[float(c) for c in COSTS], random_sims=NSIM, nweeks=len(GROUPS),
               design="same_count=candidate_count k_t per entry day; pool=main same-univ "
                      "tradable_entry nonST raw>=3; 8slots hold10 same engine",
               trials="actual 3univ x30 seeds; random 3univ x1000 sims; 3 costs same trades; no param search",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"],
                            years={str(y): EQW[u]["years"][y] for y in EQW[u]["years"]})
                    for u, _, _ in UNIV},
               rolling_oos="未核实（本项未做滚动样本外）", univ={})

for uname, par, seed in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    cands = [None]*T; day_info = [None]*T
    ks, pool_sizes = [], []
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask[s] & tradable_entry[t])[0]
        if len(idx) == 0: continue
        cands[t] = idx
        pool = np.where(main & pm & tradable_entry[t] & ~ISST[s]
                        & np.isfinite(RAW[s]) & (RAW[s] >= 3))[0]
        assert len(pool) >= len(idx)
        day_info[t] = (pool, len(idx)); ks.append(len(idx)); pool_sizes.append(len(pool))
    ks = np.array(ks); pool_sizes = np.array(pool_sizes)
    log(f"FUNNEL {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
        f"gate_open_days={gate_open}/{len(sig_days)} entry_days_with_cand={len(ks)} "
        f"sum_k={int(ks.sum())} k_mean={ks.mean():.2f} k_med={np.median(ks):.0f} k_max={ks.max()} "
        f"pool_size_med={np.median(pool_sizes):.0f} pool_min={pool_sizes.min()} pool_max={pool_sizes.max()}")
    curves, ntrs = run_actual(cands)
    rcurves, rntr, rnentry = run_random1000(day_info, seed=seed)
    log(f"SELECTED {uname} actual_trades_med={np.median(ntrs):.0f} range={min(ntrs)}..{max(ntrs)} "
        f"rand1000_trades_med={np.median(rntr):.0f} p5={np.percentile(rntr,5):.0f} p95={np.percentile(rntr,95):.0f} "
        f"rand_entry_med={np.median(rnentry):.0f}")
    w_eqw = weekly(EQW[uname]["curve"][None, :])[0]
    out = dict(trades_med=float(np.median(ntrs)), trades_min=int(min(ntrs)), trades_max=int(max(ntrs)),
               rand_trades_med=float(np.median(rntr)),
               rand_trades_p5=float(np.percentile(rntr, 5)),
               rand_trades_p95=float(np.percentile(rntr, 95)),
               rand_entry_med=float(np.median(rnentry)),
               sum_k=int(ks.sum()), entry_days_with_cand=int(len(ks)),
               k_mean=float(ks.mean()), k_med=float(np.median(ks)), k_max=int(ks.max()),
               pool_size_med=float(np.median(pool_sizes)),
               pool_min=int(pool_sizes.min()), pool_max=int(pool_sizes.max()),
               elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
               cand_stockdays=int(sum(mask[s].sum() for s in sig_days)), costs={})
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        rcur = rcurves[:, :, ci]; rfin = rcur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        rext = np.hstack([np.ones((len(rcur), 1)), rcur])
        rmdd = (rext/np.maximum.accumulate(rext, 1)-1).min(1)
        w = weekly(cur); wr = weekly(rcur)
        t0 = tstat_rows(w); te = tstat_rows(w-w_eqw[None, :])
        tr_eqw = tstat_rows(wr-w_eqw[None, :])
        ac = w-w.mean(1, keepdims=True); rc = wr-wr.mean(1, keepdims=True)
        cov = ac@rc.T/(w.shape[1]-1)
        var_d = w.var(1, ddof=1)[:, None]+wr.var(1, ddof=1)[None, :]-2*cov
        t_pairs = (w.mean(1)[:, None]-wr.mean(1)[None, :])/(np.sqrt(np.maximum(var_d, 1e-18))/np.sqrt(w.shape[1]))
        segs, yrs_out = seg_year_curve(cur)
        rsegs, ryrs = seg_year_curve(rcur)
        med = float(np.median(fin)); p10 = float(np.percentile(fin, 10))
        pctile = float((rfin < med).mean()*100)
        ge = float((rfin >= med).mean()*100)
        pct_p10 = float((rfin < p10).mean()*100)
        seed_pct = np.array([(rfin < x).mean()*100 for x in fin])
        rec = dict(med=med, p10=p10, p90=float(np.percentile(fin, 90)),
                   mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                   segs=segs, yrs=yrs_out,
                   wk_t_vs0_med=float(np.median(t0)),
                   wk_t_vsEQW_med=float(np.median(te)),
                   wk_t_vsEQW_p10=float(np.percentile(te, 10)),
                   wk_t_vsEQW_p90=float(np.percentile(te, 90)),
                   eqw_terminal=EQW[uname]["terminal"],
                   diff_vs_eqw=float(med-EQW[uname]["terminal"]),
                   ratio_vs_eqw=float(med/EQW[uname]["terminal"]),
                   rand_p5=float(np.percentile(rfin, 5)), rand_p25=float(np.percentile(rfin, 25)),
                   rand_p50=float(np.percentile(rfin, 50)), rand_p75=float(np.percentile(rfin, 75)),
                   rand_p95=float(np.percentile(rfin, 95)),
                   rand_p10=float(np.percentile(rfin, 10)), rand_p90=float(np.percentile(rfin, 90)),
                   rand_mean=float(rfin.mean()), rand_max=float(rfin.max()),
                   rand_mdd_med=float(np.median(rmdd)), rand_segs=rsegs, rand_yrs=ryrs,
                   actual_med_percentile=pctile, rand_ge_actual_share_pct=ge,
                   rand_ge_count=int((rfin >= med).sum()),
                   actual_p10_percentile=pct_p10,
                   seed_percentile_med=float(np.median(seed_pct)),
                   seed_percentile_min=float(seed_pct.min()),
                   rand_inc=float(med-np.median(rfin)),
                   wk_t_vsRAND_allpairs_med=float(np.median(t_pairs)),
                   wk_t_vsRAND_allpairs_p10=float(np.percentile(t_pairs, 10)),
                   wk_t_vsRAND_allpairs_p90=float(np.percentile(t_pairs, 90)),
                   rand_wk_t_vsEQW_med=float(np.median(tr_eqw)))
        out["costs"][str(float(cost))] = rec
        log(f"COLD62 {uname} cost={float(cost)} actual_med={med:.4f} p10={p10:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"wk_t_vsEQW_p10={rec['wk_t_vsEQW_p10']:.3f} wk_t_vsEQW_p90={rec['wk_t_vsEQW_p90']:.3f} "
            f"eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f}")
        log(f"RAND1000 {uname} cost={float(cost)} p5={rec['rand_p5']:.4f} p25={rec['rand_p25']:.4f} "
            f"p50={rec['rand_p50']:.4f} p75={rec['rand_p75']:.4f} p95={rec['rand_p95']:.4f} "
            f"p10={rec['rand_p10']:.4f} p90={rec['rand_p90']:.4f} mean={rec['rand_mean']:.4f} "
            f"max={rec['rand_max']:.4f} mdd_med={rec['rand_mdd_med']:.4f} "
            f"seg21-23={rsegs[0]:.4f} seg24-26={rsegs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(ryrs)) +
            f" rand_wk_t_vsEQW_med={rec['rand_wk_t_vsEQW_med']:.3f}")
        log(f"PERCENTILE {uname} cost={float(cost)} actual_med={med:.4f} percentile_in_rand1000={pctile:.2f} "
            f"rand_ge_actual={rec['rand_ge_count']}/1000 share_pct={ge:.2f} "
            f"actual_p10={p10:.4f} p10_percentile={pct_p10:.2f} "
            f"seed_percentile_med={rec['seed_percentile_med']:.2f} seed_percentile_min={rec['seed_percentile_min']:.2f} "
            f"rand_inc_med_minus_randp50={rec['rand_inc']:+.4f} "
            f"wk_t_vsRAND_allpairs_med={rec['wk_t_vsRAND_allpairs_med']:.3f} "
            f"p10={rec['wk_t_vsRAND_allpairs_p10']:.3f} p90={rec['wk_t_vsRAND_allpairs_p90']:.3f}")
    results["univ"][uname] = out

log("CHECK actual_med_0.5pct full=%.4f (2394:2.8759) odd=%.4f (2394:1.8033) even=%.4f (2394:2.2007)" %
    (results["univ"]["full"]["costs"]["0.005"]["med"],
     results["univ"]["odd"]["costs"]["0.005"]["med"],
     results["univ"]["even"]["costs"]["0.005"]["med"]))
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
