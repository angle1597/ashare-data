#!/usr/bin/env python3
"""2411 冷门候选持有期路径: 入场后第1/3/5/10日累计超额(vs等权) 全/奇/偶。

只判别边际在持有期哪段产生, 不改持有期、不选新持有期、不扫阈值。
引擎/口径冻结复用2394/2404-2408冷门62 canonical八槽: 分位在(半)宇宙elig内
(r20分位>0.6且amt_raw分位<=0.2且off60分位<=0.2, elig<300跳过), 大盘门
above[s]全主板等权水平>20日均线(分半不改门), 信号s收盘候选->t=s+1开盘入场
(候选先过滤开盘可成交: traded/O有限>0/开盘涨幅<9.5%, 再rng((seed,t))shuffle,
8槽固定分区各1/8不重复持有, 每日先入场后退出), 持10日t+10收盘卖, 跌停封死/
停牌顺延, 截尾累乘价P, 成本往返卖出cap*=(P/ent_adj-cost), T+1可执行, seeds0-29。
验收: 全期终值中位复现2394 全2.8759/奇1.8033/偶2.2007@0.5%(assert)。

路径定义(事前写死):
  h in {1,3,5,10}: 入场日t开盘(ent_adj=P[t-1]*O[t]/Cf[t-1]) -> t+h日收盘,
  个股累计毛收益 g_h = P[t+h]/ent_adj-1。h=10即原定退出日(顺延前), 与冻结
  持有期对齐; h=1为T+1后首个可卖收盘。路径为盯市诊断, 不是改持有期的回测:
  中间日不扣成本、不假设可无摩擦卖出(跌停/停牌日P为截尾盯市价)。
  等权同窗累计(同宇宙main&traded&~bad, 未扣成本): 入场日用开盘->收盘等权
  收益 mean_i[(1+Rc[t,i])*Cf[t-1,i]/O[t,i]-1](仅O有限>0者), 其后t+1..t+h用
  日均Rc连乘; 超额 e_h = g_h - eqw_h(算术差, pp)。敏感性: 等权close-to-close
  prod_{d=t..t+h}(1+mret[d])-1(含入场日隔夜跳空, 与个股开盘入场不对齐)一并报。
  主样本=共同样本: t+10<=e0(2026-11-30)的入选交易, 四个h同批交易比增量,
  避免样本构成变化; 另报每h全部可用样本(t+h<=e0)作对照。交易池化30种子
  (同信号可跨种子重复, 明标; 朴素t因此偏大, 另报种子层均值分布与按入场日
  聚类t)。段增量: e1, e3-e1, e5-e3, e10-e5(均值pp为主, 占e10份额为辅)。
  净口径参照: g_h-0.5% (若在h卖的往返成本, 仅参照不作选期依据)。
试验数: 3宇宙x30种子x3档成本并行(同交易集) + 路径4点诊断; 参数搜索=0,
阈值扫描=0, 持有期只取冻结10日。数据sha256 assert同2394。纸面, 不下单。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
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
yrs_arr = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01); CI = COSTS.index(0.005)
UNIV = [("full", None), ("odd", 1), ("even", 0)]
YEARS = list(range(2021, 2027)); HORIZ = [1, 3, 5, 10]
EXPECT = {"full": 2.8759, "odd": 1.8033, "even": 2.2007}
EQW_EXPECT = {"full": 1.3631, "odd": 1.3569, "even": 1.3691}
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1} main_odd={int((main&(parity==1)).sum())} "
    f"main_even={int((main&(parity==0)).sum())}")
log("METHOD path h=1/3/5/10 entry_open_t -> close_t+h, excess vs same-univ EQW same window; "
    "common sample t+10<=e0 main; diagnostic only, hold unchanged=10d")
log("TRIALS 3univ x30seeds x3costs_parallel + path4pts; param_search=0 threshold_scan=0 hold_search=0")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

def eqw_mret(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma

EQW = {}
for uname, par in UNIV:
    mr = eqw_mret(par)
    curve = np.cumprod(1+mr[s0:e0+1])
    assert round(float(curve[-1]), 4) == EQW_EXPECT[uname], (uname, curve[-1])
    # 入场日开盘->收盘等权收益
    m = main & pmask(par)[None, :] & traded & ~bad & np.isfinite(O) & (O > 0)
    m[1:] &= np.isfinite(Cf[:-1]) & (Cf[:-1] > 0); m[0] = False
    oc = np.zeros(T)
    for t in range(1, T):
        idx = np.where(m[t])[0]
        if len(idx):
            oc[t] = np.mean((1+Rc[t, idx])*Cf[t-1, idx]/O[t, idx]-1)
    EQW[uname] = dict(mret=mr, curve=curve, term=float(curve[-1]), oc=oc,
                      years={y: float(np.prod(1+mr[[i for i in range(s0, e0+1)
                              if yrs_arr[i] == y]])) for y in YEARS})
    log(f"EQW {uname} term={EQW[uname]['term']:.4f} years=" +
        " ".join(f"{y}={EQW[uname]['years'][y]:.4f}" for y in YEARS))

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

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_full(cands_, K=8, Hd=10, nsim=30):
    """2394/2405 run_segment全期原样 + 记录入选交易(seed,t,i,ent_adj,exd,actual_exit)。"""
    a, b = s0, e0; nc = len(COSTS); curves = []; ntrs = []; entries = []
    costs = np.array(COSTS)
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K
        exd = [0]*K; ent_t = [0]*K
        eq = np.zeros((b-a+1, nc)); ntr = 0
        for t in range(a, b+1):
            if t < b and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    if cl:
                        rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                        for j, i in zip(free, cl):
                            hold[j] = i; exd[j] = t+Hd; ent_t[j] = t
                            ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
                            entries.append(dict(seed=k, t=t, i=i, ent_adj=float(ent_adj[j]),
                                                exd=int(exd[j]), exit=None))
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                    cap[j] *= (P[t, i]/ent_adj[j] - costs)
                    for e in reversed(entries):
                        if e["seed"] == k and e["t"] == ent_t[j] and e["i"] == i and e["exit"] is None:
                            e["exit"] = t; break
                    hold[j] = -1; ntr += 1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-a] = v.sum(0)
        curves.append(eq); ntrs.append(ntr)
    return np.array(curves), np.array(ntrs), entries

dts = days[s0:e0+1]
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])

def cluster_t(vals, clusters):
    """按入场日聚类的一样本t(均值/SE_cluster), clusters=入场日数组。"""
    vals = np.asarray(vals, float); n = len(vals); mu = vals.mean()
    df = pd.DataFrame({"v": vals-mu, "c": clusters})
    g = df.groupby("c")["v"].sum().values; G = len(g)
    if G < 2 or n < 2: return float("nan"), G
    var = (G/(G-1)) * np.sum(g**2) / n**2
    return float(mu/np.sqrt(var)) if var > 0 else float("nan"), G

results = dict(task="2411 冷门持有期路径 h=1/3/5/10累计超额vs等权 全/奇/偶(诊断,不改持有期)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0]),
               costs=list(COSTS), horiz=HORIZ, nweeks=len(GROUPS),
               trials="3univ x30seeds x3costs parallel + path4pts; param_search=0",
               eqw={u: dict(term=EQW[u]["term"],
                            years={str(y): EQW[u]["years"][y] for y in YEARS}) for u, _ in UNIV},
               univ={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    funnel = dict(univ_main=int((main & pm).sum()), signal_days=len(sig_days),
                  elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
                  cand_stockdays=int(sum(mask[s].sum() for s in sig_days)),
                  gate_open_days=gate_open,
                  tradable_stockdays=int(sum((mask[s] & tradable_entry[s+1]).sum()
                                             for s in sig_days if above[s])))
    log(f"FUNNEL {uname} univ_main={funnel['univ_main']} elig={funnel['elig_stockdays']} "
        f"cand={funnel['cand_stockdays']} gate_open={gate_open}/{len(sig_days)} "
        f"tradable={funnel['tradable_stockdays']}")
    cands = cands_by_entry(mask)
    curves, ntrs, entries = run_full(cands)
    full = {}
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        segs, yratio = [], []
        for y0, y1 in [(2021, 2023), (2024, 2026)]:
            idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
            base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
            segs.append(float(np.median(cur[:, idx[-1]]/base)))
        for y in YEARS:
            idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
            base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
            yratio.append(float(np.median(cur[:, idx[-1]]/base)))
        full[str(cost)] = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                               p90=float(np.percentile(fin, 90)),
                               mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                               segs=segs, year_ratio_med=yratio)
        log(f"FULL {uname} cost={cost} med={full[str(cost)]['med']:.4f} "
            f"p10={full[str(cost)]['p10']:.4f} p90={full[str(cost)]['p90']:.4f} "
            f"mdd_med={full[str(cost)]['mdd_med']:.4f} mdd_worst={full[str(cost)]['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"year_ratio=" + ",".join(f"{y}:{r:.4f}" for y, r in zip(YEARS, yratio)) +
            f" trades_med={np.median(ntrs):.0f} entries_pooled={len(entries)}")
    assert round(full["0.005"]["med"], 4) == EXPECT[uname], (uname, full["0.005"]["med"])
    log(f"ACCEPT {uname} full_med_0.5={full['0.005']['med']:.4f} == 2394 {EXPECT[uname]} OK")
    w = weekly(curves[:, :, CI]); w_eqw = weekly(EQW[uname]["curve"][None, :])[0]
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(w))]
    te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(w))]
    wk_t = dict(vs0_med=float(np.median(t0)), vsEQW_med=float(np.median(te)),
                vsEQW_p10=float(np.percentile(te, 10)), vsEQW_p90=float(np.percentile(te, 90)))
    log(f"WKT {uname} cost=0.005 nweeks={len(GROUPS)} vs0_med={wk_t['vs0_med']:.3f} "
        f"vsEQW_med={wk_t['vsEQW_med']:.3f} vsEQW_p10={wk_t['vsEQW_p10']:.3f} vsEQW_p90={wk_t['vsEQW_p90']:.3f}")

    # ---- 路径 ----
    mr, oc = EQW[uname]["mret"], EQW[uname]["oc"]
    # 等权累计因子前缀: close-to-close 与 open对齐版逐h现算(样本量小)
    def eqw_cum(t, h):
        f = (1+oc[t]) * float(np.prod(1+mr[t+1:t+h+1])) if h >= 1 else (1+oc[t])
        return f-1
    def eqw_cum_cc(t, h):
        return float(np.prod(1+mr[t:t+h+1]))-1
    for e in entries:
        e["yr"] = int(yrs_arr[e["t"]])
        for h in HORIZ:
            if e["t"]+h <= e0:
                e[f"g{h}"] = float(P[e["t"]+h, e["i"]]/e["ent_adj"]-1)
                e[f"e{h}"] = e[f"g{h}"] - eqw_cum(e["t"], h)
                e[f"ecc{h}"] = e[f"g{h}"] - eqw_cum_cc(e["t"], h)
    common = [e for e in entries if e["t"]+10 <= e0]
    deferred = [e for e in common if e["exit"] is not None and e["exit"] > e["exd"]]
    log(f"PATH_N {uname} entries_pooled={len(entries)} common_t+10<={days[e0]} n={len(common)} "
        f"per_seed_med={np.median([sum(1 for e in common if e['seed']==k) for k in range(30)]):.0f} "
        f"unique_entry_dates={len(set(e['t'] for e in common))} "
        f"exit_deferred_beyond_t+10={len(deferred)} ({len(deferred)/max(len(common),1):.2%}) "
        f"excluded_tail={len(entries)-len(common)}")
    path = {}
    for label, pool in (("common", common),):
        rows = {}
        for h in HORIZ:
            g = np.array([e[f"g{h}"] for e in pool]); ex = np.array([e[f"e{h}"] for e in pool])
            ecc = np.array([e[f"ecc{h}"] for e in pool])
            cl = np.array([e["t"] for e in pool])
            ct, G = cluster_t(ex, cl)
            seed_means = np.array([np.mean([e[f"e{h}"] for e in pool if e["seed"] == k])
                                   for k in range(30)])
            rows[h] = dict(n=len(pool), gross_mean=float(g.mean()), gross_med=float(np.median(g)),
                           eqw_mean=float((g-ex).mean()), excess_mean=float(ex.mean()),
                           excess_med=float(np.median(ex)), excess_win=float((ex > 0).mean()),
                           excess_sd=float(ex.std(ddof=1)),
                           t_naive=float(ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex)))),
                           t_cluster_entrydate=float(ct), n_entry_dates=int(G),
                           seed_mean_med=float(np.median(seed_means)),
                           seed_mean_p10=float(np.percentile(seed_means, 10)),
                           seed_mean_p90=float(np.percentile(seed_means, 90)),
                           excess_cc_mean=float(ecc.mean()),
                           net05_gross_mean=float(g.mean()-0.005))
            log(f"PATH {uname} {label} h={h} n={len(pool)} gross_mean={g.mean()*100:+.4f}% "
                f"gross_med={np.median(g)*100:+.4f}% eqw_mean={(g-ex).mean()*100:+.4f}% "
                f"excess_mean={ex.mean()*100:+.4f}pp excess_med={np.median(ex)*100:+.4f}pp "
                f"excess_win={(ex>0).mean():.4f} sd={ex.std(ddof=1)*100:.4f}pp "
                f"t_naive={rows[h]['t_naive']:+.3f} t_cluster={ct:+.3f} dates={G} "
                f"seed_mean_med={np.median(seed_means)*100:+.4f}pp "
                f"seed_p10={np.percentile(seed_means,10)*100:+.4f} seed_p90={np.percentile(seed_means,90)*100:+.4f} "
                f"excess_cc_mean={ecc.mean()*100:+.4f}pp net05_gross_mean={(g.mean()-0.005)*100:+.4f}%")
        # 段增量
        bounds = [(0, 1), (1, 3), (3, 5), (5, 10)]
        e10 = rows[10]["excess_mean"]
        segs_inc = []
        for a_, b_ in bounds:
            if a_ == 0:
                inc = np.array([e[f"e{b_}"] for e in pool])
            else:
                inc = np.array([e[f"e{b_}"]-e[f"e{a_}"] for e in pool])
            ct, G = cluster_t(inc, np.array([e["t"] for e in pool]))
            rec = dict(seg=f"{a_}-{b_}", inc_mean=float(inc.mean()),
                       inc_med=float(np.median(inc)), inc_win=float((inc > 0).mean()),
                       share_of_e10=float(inc.mean()/e10) if e10 != 0 else float("nan"),
                       t_cluster=float(ct),
                       per_day_pp=float(inc.mean()/(b_-a_)))
            segs_inc.append(rec)
            log(f"SEGINC {uname} {label} seg={a_}-{b_} inc_mean={inc.mean()*100:+.4f}pp "
                f"inc_med={np.median(inc)*100:+.4f}pp win={(inc>0).mean():.4f} "
                f"share_of_e10={rec['share_of_e10']*100:.2f}% per_day={rec['per_day_pp']*100:+.4f}pp "
                f"t_cluster={ct:+.3f}")
        path[label] = dict(rows={str(h): rows[h] for h in HORIZ}, seg_inc=segs_inc)
    # 每h全部可用样本(对照)
    avail = {}
    for h in HORIZ:
        pool = [e for e in entries if e["t"]+h <= e0]
        ex = np.array([e[f"e{h}"] for e in pool]); g = np.array([e[f"g{h}"] for e in pool])
        avail[h] = dict(n=len(pool), gross_mean=float(g.mean()), excess_mean=float(ex.mean()),
                        excess_med=float(np.median(ex)))
        log(f"PATH_AVAIL {uname} h={h} n={len(pool)} gross_mean={g.mean()*100:+.4f}% "
            f"excess_mean={ex.mean()*100:+.4f}pp excess_med={np.median(ex)*100:+.4f}pp")
    # 两段(入场年)共同样本路径
    period_path = {}
    for lab, y0, y1 in (("2021-23", 2021, 2023), ("2024-26", 2024, 2026)):
        pool = [e for e in common if y0 <= e["yr"] <= y1]
        rec = {}
        for h in HORIZ:
            ex = np.array([e[f"e{h}"] for e in pool])
            rec[h] = dict(n=len(pool), excess_mean=float(ex.mean()),
                          excess_med=float(np.median(ex)))
        period_path[lab] = {str(h): rec[h] for h in HORIZ}
        log(f"PATH_PERIOD {uname} {lab} n={len(pool)} " +
            " ".join(f"e{h}_mean={rec[h]['excess_mean']*100:+.4f}pp" for h in HORIZ))
    # 逐年共同样本 e10 与 e1
    year_path = {}
    for y in YEARS:
        pool = [e for e in common if e["yr"] == y]
        if pool:
            year_path[y] = dict(n=len(pool),
                                e1_mean=float(np.mean([e["e1"] for e in pool])),
                                e10_mean=float(np.mean([e["e10"] for e in pool])))
            log(f"PATH_YEAR {uname} {y} n={len(pool)} e1_mean={year_path[y]['e1_mean']*100:+.4f}pp "
                f"e10_mean={year_path[y]['e10_mean']*100:+.4f}pp")
    results["univ"][uname] = dict(funnel=funnel, full=full, wk_t_05=wk_t,
                                  trades_med=float(np.median(ntrs)),
                                  entries_pooled=len(entries), common_n=len(common),
                                  deferred_n=len(deferred),
                                  path=path, avail={str(h): avail[h] for h in HORIZ},
                                  period_path=period_path,
                                  year_path={str(y): year_path[y] for y in year_path})

log("ROLLING_OOS 未核实（本项未做滚动样本外; 2404滚动OOS拼接奇1.3238/偶1.9874为既有记录）")
log("RANDOM_CTRL 未核实（本项未重跑随机对照; 2394奇/偶五线5/5为既有记录）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
