#!/usr/bin/env python3
"""2427 冷门池候选按流通市值五档分层: 收益是否集中小市值(容量风险)。

预注册口径(事前写定):
- 流通市值 = liqaShare(信号日s及之前最近pubDate披露值,PIT) * close_bs[s]
  (fin_bs.csv.gz, 同2387; 面板本身无股本字段, 流通股本字段可得, 非代理口径。
   liqaShare<=0/缺失记缺失, 不用总市值冒充)。
- 分位在全宇宙内(不用候选池内): 每信号日s, 主板&traded&非ST&流通市值有限>0
  横截面五分位 Q1最小..Q5最大。理由: 候选池内分位会人为把每档供给均分到20%,
  恰好掩盖本项要测的集中度/容量; 且单日候选仅约7只, 日内五分位噪声大;
  全样本候选池分位切点含未来分布信息(非PIT)。全宇宙分位PIT、绝对含义明确,
  档内供给稀缺本身即容量证据。代价: 高档八槽终值混入闲置效应, 须与逐笔
  强度分开读(报告明标)。
- 冷门canonical引擎同2394不改: 8槽各1/8持10日, s收盘候选->t=s+1开盘入场,
  大盘门above[s]全主板, 候选先过滤次日可成交再rng((seed,t))抽, seeds0..29,
  截尾累乘价P, 成本卖出cap*=(1+r-cost), 0.25/0.5/1%并行, T+1可执行。
  基线assert: 全2.8759/奇1.8033/偶2.2007 @0.5% (2394)。
- 分层三层: (1)候选层=门开且可成交候选股票日, 假想逐笔(t开盘买,t+10收盘
  卖顺延,同引擎退出规则,净=gross-0.5%); (2)入选层=基线全宇宙30种子入选
  逐笔汇总(同信号多种子重复,同2387); (3)只取该档候选八槽终值(同引擎同种子)
  +档内随机对照(elig且属该档,同门同可成交同引擎)+档内等权对照(档位滞后
  一日s=t-1定档, 主板&traded&~bad日均Rc复利未扣成本, 同2394等权定义加档位)。
- log收益贡献份额 = 该档 sum(log(1+净)) / 全部 sum(log(1+净)) (0.5%成本,
  因子=1+gross-0.005); 同时报sum净贡献份额对照2387。
- 五档全报不选最优; 分层不产生新宣称, 不重判五线, 不报新过线。
试验数: 基线3宇宙x30种子 + 5档x(候选+随机)x30种子 (3档成本并行);
参数搜索=0, 阈值扫描=0, 分层方式=1(全宇宙流通市值五分位)。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1, F2 = f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"
FFIN = f"{W}/data/fin_bs.csv.gz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)

for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"),
               (FFIN, "a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e")):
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
COSTS = (0.0025, 0.005, 0.01)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS baseline=3univx30seeds tier=5x(cand+rand)x30seeds costs3_parallel param_search=0 threshold_scan=0 stratify=floatcap_universe_quintile_only")
log("NOTE 分层不产生新宣称; 不重判五线; 不报新过线; 五档全报不选最优")

# ---------- 流通股本 PIT (2387同法) ----------
fin = pd.read_csv(FFIN, usecols=["code","pubDate","statDate","totalShare","liqaShare"])
fin["sym"] = fin.code.str.replace(".", "", regex=False)
log(f"FIN rows={len(fin)} codes={fin.code.nunique()} pubDate={fin.pubDate.min()}..{fin.pubDate.max()} "
    f"liqaShare_null={fin.liqaShare.isna().mean():.4f} liqaShare_le0={float((fin.liqaShare<=0).mean()):.4f}")
sym_idx = {s: i for i, s in enumerate(syms)}
fin = fin[fin.sym.isin(sym_idx)].copy()
log(f"FIN_IN_PANEL rows={len(fin)} codes={fin.sym.nunique()}/{N}")
LQ = np.full((T, N), np.nan); days_arr = np.array(days)
for sym, g in fin.groupby("sym"):
    i = sym_idx[sym]; g = g.sort_values("pubDate")
    pos = np.searchsorted(g.pubDate.values, days_arr, side="right") - 1
    ok = pos >= 0; LQ[ok, i] = g.liqaShare.values[pos[ok]]
CAPF = LQ * RAW
CAPF = np.where(CAPF > 0, CAPF, np.nan)
den = main & traded[s0:e0+1] & ~ISST[s0:e0+1]
cov = np.isfinite(CAPF[s0:e0+1]) & den
log(f"FLOATCAP_COVERAGE window main&traded&nonST stockdays={int(den.sum())} with_floatcap={int(cov.sum())} rate={cov.sum()/den.sum():.4f}")

def quintiles(x):
    Q = np.full((T, N), -1, dtype=int)
    for t in range(T):
        idx = np.where(main & traded[t] & ~ISST[t] & np.isfinite(x[t]) & (x[t] > 0))[0]
        if len(idx) < 100: continue
        o = np.argsort(np.argsort(x[t, idx]))
        Q[t, idx] = np.minimum((o*5)//len(idx), 4)
    return Q
Q = quintiles(CAPF)
meds = [float(np.nanmedian(CAPF[s0:e0+1][Q[s0:e0+1] == q])) for q in range(5)]
log("QUINTILE_LEVEL floatcap medians_Q1_Q5_yi=" + ",".join(f"{m/1e8:.1f}" for m in meds))

# ---------- 冷门池 (2394引擎) ----------
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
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

# 大盘门 + 全宇宙等权 (2394)
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
def eqw_curve(extra=None):
    """extra: (T,N) bool附加条件(已按t对齐); 定义同2394: main&traded&~bad日均Rc。"""
    m = main & traded & ~bad
    if extra is not None: m = m & extra
    mr = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    return mr, np.cumprod(1+mr[s0:e0+1]), m
mr_full, eqw_full, _ = eqw_curve()
log(f"EQW full terminal={eqw_full[-1]:.4f}")
# 档内等权: 档位滞后一日定档
TIER_EQW = {}
for q in range(5):
    extra = np.zeros((T, N), bool); extra[1:] = (Q[:-1] == q)
    mr, ec, m = eqw_curve(extra)
    cnt = m[s0:e0+1].sum(1)
    TIER_EQW[q] = dict(mr=mr, curve=ec, terminal=float(ec[-1]),
                       stocks_per_day_med=float(np.median(cnt)))
    log(f"TIER_EQW Q{q+1} terminal={ec[-1]:.4f} stocks_per_day_med={np.median(cnt):.0f}")

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_cold(cands_, K=8, Hd=10, nsim=30):
    """2394引擎原样 + 记录逐笔(入场/退出/股票/gross)与槽占用率。选股逻辑不变。"""
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K
        ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0; trades = []; occ = 0
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1
                    trades.append(dict(seed=k, sig=ent[j]-1, en=ent[j], ex=t, i=i, gross=float(r)))
                    hold[j] = -1
            occ += sum(1 for j in range(K) if hold[j] >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, trades=trades,
                            occupancy=occ/(K*(e0-s0+1)),
                            n_open=int(sum(1 for j in range(K) if hold[j] >= 0))))
    return np.array(curves), stats_l

# 周分组 / 段年 (2394)
dts = days[s0:e0+1]
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
def weekly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
W_EQW_FULL = weekly(eqw_full[None, :])[0]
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

def summarize(name, curves, rand_curves, tier_q=None):
    """curves/rand_curves: (30, ndays, 3costs)。tier_q=None为基线。"""
    out = {"costs": {}}
    w_tier = weekly(TIER_EQW[tier_q]["curve"][None, :])[0] if tier_q is not None else None
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly(cur)
        t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
        te = [stats.ttest_rel(w[k], W_EQW_FULL).statistic for k in range(len(cur))]
        segs, yrs_out = seg_year_curve(cur)
        rcur = rand_curves[:, :, ci]; rfin = rcur[:, -1]
        wr = weekly(rcur)
        tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))]
        rec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                   p90=float(np.percentile(fin, 90)),
                   mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                   segs=segs, yrs=yrs_out,
                   wk_t_vs0_med=float(np.median(t0)),
                   wk_t_vsEQW_med=float(np.median(te)),
                   wk_t_vsEQW_p10=float(np.percentile(te, 10)),
                   wk_t_vsEQW_p90=float(np.percentile(te, 90)),
                   eqw_terminal=float(eqw_full[-1]),
                   diff_vs_eqw=float(np.median(fin)-eqw_full[-1]),
                   ratio_vs_eqw=float(np.median(fin)/eqw_full[-1]),
                   rand_med=float(np.median(rfin)),
                   rand_p10=float(np.percentile(rfin, 10)),
                   rand_p90=float(np.percentile(rfin, 90)),
                   rand_inc=float(np.median(fin)-np.median(rfin)),
                   wk_t_vsRAND_med=float(np.median(tr)))
        if tier_q is not None:
            tt = [stats.ttest_rel(w[k], w_tier).statistic for k in range(len(cur))]
            rec.update(tier_eqw_terminal=TIER_EQW[tier_q]["terminal"],
                       diff_vs_tier_eqw=float(np.median(fin)-TIER_EQW[tier_q]["terminal"]),
                       ratio_vs_tier_eqw=float(np.median(fin)/TIER_EQW[tier_q]["terminal"]),
                       wk_t_vsTIEREQW_med=float(np.median(tt)),
                       wk_t_vsTIEREQW_p10=float(np.percentile(tt, 10)),
                       wk_t_vsTIEREQW_p90=float(np.percentile(tt, 90)))
        out["costs"][str(cost)] = rec
        extra = (f" tier_eqw={rec['tier_eqw_terminal']:.4f} wk_t_vsTIEREQW_med={rec['wk_t_vsTIEREQW_med']:.3f}"
                 if tier_q is not None else "")
        log(f"{name} cost={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} "
            f"rand_med={rec['rand_med']:.4f} rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f} "
            f"rand_inc={rec['rand_inc']:+.4f} wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f}" + extra)
    return out

sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
results = dict(task="2427 冷门候选流通市值五档分层(全宇宙五分位,PIT liqaShare)",
               stratify="信号日全宇宙(main&traded&nonST&floatcap>0)流通市值五分位 Q1最小..Q5最大; 候选池内分位不用(理由见run.py docstring)",
               floatcap="liqaShare(pubDate<=信号日最近披露)*close_bs[信号日]; 缺失不代理",
               log_contrib="sum(log(1+net05))档/sum(log(1+net05))全部",
               nweeks=len(GROUPS), gate_open=gate_open, signal_days=len(sig_days),
               quintile_level_yi=[m/1e8 for m in meds],
               eqw_full_terminal=float(eqw_full[-1]),
               tier_eqw={f"Q{q+1}": dict(terminal=TIER_EQW[q]["terminal"],
                                         stocks_per_day_med=TIER_EQW[q]["stocks_per_day_med"])
                         for q in range(5)},
               rolling_oos="未核实（本项未做滚动样本外）",
               baseline={}, tiers={})

def mask_for(par):
    pm = np.ones(N, bool) if par is None else (parity == par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    return elig, mask

# ---------- 基线三宇宙 + assert ----------
EXPECT = {"full": 2.8759, "odd": 1.8033, "even": 2.2007}
base_trades = None; elig_full = mask_full = None
for uname, par in [("full", None), ("odd", 1), ("even", 0)]:
    elig, mask = mask_for(par)
    if uname == "full": elig_full, mask_full = elig, mask
    log(f"FUNNEL BASE {uname} elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    curves, st = run_cold(cands_by_entry(mask))
    rcurves, rst = run_cold(cands_by_entry(elig))
    med05 = float(np.median(curves[:, -1, 1]))
    log(f"BASELINE {uname} med05={med05:.4f} expect={EXPECT[uname]:.4f} "
        f"trades_med={np.median([x['ntr'] for x in st]):.0f} occupancy_med={np.median([x['occupancy'] for x in st]):.4f}")
    assert abs(round(med05, 4) - EXPECT[uname]) < 1e-9, f"baseline assert FAIL {uname}"
    res = summarize(f"BASE_{uname}", curves, rcurves)
    res.update(trades_med=float(np.median([x["ntr"] for x in st])),
               occupancy_med=float(np.median([x["occupancy"] for x in st])),
               rand_trades_med=float(np.median([x["ntr"] for x in rst])))
    results["baseline"][uname] = res
    if uname == "full":
        base_trades = [tr for x in st for tr in x["trades"]]
log("BASELINE_ASSERT PASS full=2.8759 odd=1.8033 even=2.2007 @0.5%")

# ---------- 候选层假想逐笔 + 漏斗分档 ----------
cand_trades = []  # 门开且可成交候选, 假想10日
for s in sig_days:
    if not above[s]: continue
    t = s+1
    for i in np.where(mask_full[s] & tradable_entry[t])[0]:
        i = int(i); ent_adj = P[t-1, i]*O[t, i]/Cf[t-1, i]
        x = t+10
        while x < e0 and not (traded[x, i] and not dnS[x, i]): x += 1
        x = min(x, e0)
        cand_trades.append(dict(sig=s, en=t, ex=x, i=i, gross=float(P[x, i]/ent_adj-1)))
log(f"CAND_LAYER gate_tradable_candidates={len(cand_trades)}")
# 全候选(含门关/不可成交)分档漏斗
for label, cond in [("all_cand", lambda s: mask_full[s]),
                    ("gate_tradable_cand", None)]:
    if cond is not None:
        qs = [int(Q[s, i]) for s in sig_days for i in np.where(cond(s))[0]]
    else:
        qs = [int(Q[tr["sig"], tr["i"]]) for tr in cand_trades]
    qs = np.array(qs)
    log(f"FUNNEL_TIER {label} n={len(qs)} " +
        " ".join(f"Q{q+1}={int((qs==q).sum())}({(qs==q).mean():.3f})" for q in range(5)) +
        f" missing={int((qs<0).sum())}")

def layer_table(name, trades):
    """逐笔分档: n/净均值中位胜率/log贡献/sum净贡献/流通市值中位/价格中位/amt中位。"""
    for tr in trades: tr["net"] = tr["gross"] - 0.005; tr["q"] = int(Q[tr["sig"], tr["i"]])
    ok = [tr for tr in trades if tr["q"] >= 0]
    tot_log = sum(np.log1p(tr["net"]) for tr in ok)
    tot_net = sum(tr["net"] for tr in ok)
    rows = []
    log(f"LAYER {name} n={len(trades)} missing_q={len(trades)-len(ok)} tot_net={tot_net:+.4f} tot_log={tot_log:+.4f} "
        f"net_mean={np.mean([tr['net'] for tr in ok]):+.4f} net_med={np.median([tr['net'] for tr in ok]):+.4f}")
    for q in range(5):
        sub = [tr for tr in ok if tr["q"] == q]
        if not sub:
            rows.append(dict(q=q+1, n=0)); log(f"  Q{q+1} n=0"); continue
        net = np.array([tr["net"] for tr in sub])
        capv = CAPF[[tr["sig"] for tr in sub], [tr["i"] for tr in sub]]/1e8
        price = RAW[[tr["sig"] for tr in sub], [tr["i"] for tr in sub]]
        amtv = amt_raw[[tr["sig"] for tr in sub], [tr["i"] for tr in sub]]
        row = dict(q=q+1, n=len(sub), share_n=len(sub)/len(ok),
                   mean=float(net.mean()), med=float(np.median(net)),
                   win=float((net > 0).mean()), sum_net=float(net.sum()),
                   contrib_net=float(net.sum()/tot_net) if tot_net else None,
                   sum_log=float(np.log1p(net).sum()),
                   contrib_log=float(np.log1p(net).sum()/tot_log) if tot_log else None,
                   floatcap_med_yi=float(np.nanmedian(capv)),
                   price_med=float(np.nanmedian(price)),
                   amt_raw_med=float(np.nanmedian(amtv)))
        rows.append(row)
        log(f"  Q{q+1} n={row['n']} share={row['share_n']:.3f} mean={row['mean']:+.4f} med={row['med']:+.4f} "
            f"win={row['win']:.3f} sum_net={row['sum_net']:+.4f} contrib_net={row['contrib_net']:+.3f} "
            f"sum_log={row['sum_log']:+.4f} contrib_log={row['contrib_log']:+.3f} "
            f"floatcap_med_yi={row['floatcap_med_yi']:.1f} price_med={row['price_med']:.2f} amt_raw_med={row['amt_raw_med']:.4g}")
    return dict(rows=rows, n=len(trades), n_ok=len(ok), tot_net=float(tot_net), tot_log=float(tot_log))

results["cand_layer"] = layer_table("cand_gate_tradable_hypothetical", cand_trades)
results["selected_layer"] = layer_table("selected_pooled_seed0_29", base_trades)

# ---------- 只取该档候选八槽 + 档内随机 ----------
for q in range(5):
    tier_mask = mask_full & (Q == q)
    tier_elig = elig_full & (Q == q)
    cand_days = sum(1 for s in sig_days if above[s] and (tier_mask[s] & tradable_entry[s+1]).any())
    trad_n = int(sum((tier_mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))
    log(f"FUNNEL TIER Q{q+1} cand_stockdays={int(sum(tier_mask[s].sum() for s in sig_days))} "
        f"gate_tradable={trad_n} gate_days_with_cand={cand_days}/{gate_open} "
        f"per_gate_day={trad_n/gate_open:.2f} elig_stockdays={int(sum(tier_elig[s].sum() for s in sig_days))}")
    curves, st = run_cold(cands_by_entry(tier_mask))
    rcurves, rst = run_cold(cands_by_entry(tier_elig))
    log(f"TIER Q{q+1} trades_med={np.median([x['ntr'] for x in st]):.0f} "
        f"trades_range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
        f"occupancy_med={np.median([x['occupancy'] for x in st]):.4f} "
        f"rand_trades_med={np.median([x['ntr'] for x in rst]):.0f} "
        f"rand_occupancy_med={np.median([x['occupancy'] for x in rst]):.4f}")
    res = summarize(f"TIER_Q{q+1}", curves, rcurves, tier_q=q)
    res.update(trades_med=float(np.median([x["ntr"] for x in st])),
               trades_min=int(min(x["ntr"] for x in st)), trades_max=int(max(x["ntr"] for x in st)),
               occupancy_med=float(np.median([x["occupancy"] for x in st])),
               rand_trades_med=float(np.median([x["ntr"] for x in rst])),
               rand_occupancy_med=float(np.median([x["occupancy"] for x in rst])),
               gate_tradable_cand=trad_n, gate_days_with_cand=int(cand_days),
               cand_stockdays=int(sum(tier_mask[s].sum() for s in sig_days)))
    results["tiers"][f"Q{q+1}"] = res

# 集中度速记
for name in ("cand_layer", "selected_layer"):
    rows = results[name]["rows"]
    log(f"CONC {name} Q1Q2_share_n={sum(r.get('share_n',0) for r in rows[:2]):.3f} "
        f"Q1Q2_contrib_log={sum(r.get('contrib_log') or 0 for r in rows[:2]):+.3f} "
        f"Q1_contrib_log={rows[0].get('contrib_log'):+.3f} "
        f"Q3Q4Q5_share_n={sum(r.get('share_n',0) for r in rows[2:]):.3f}")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
