#!/usr/bin/env python3
"""2416 冷门八槽相关结构: 槽间收益相关与同日入场笔收益相关 (全/奇/偶),
量化八槽有效独立赌注数。

冻结口径 (2394/2410 冷门62 canonical 八槽, 不改规则/不扫阈值/不换分半):
  主板前缀600/601/603/605/000/001/002/003含退市, 逐日真实isST剔除;
  elig限(半)宇宙: traded/nhist>=120/bad60==0/r20,off60有限/raw close_bs>=3/amt_raw>0;
  候选=(半)宇宙elig内 r20分位>0.6 且 amt_raw分位<=0.2 且 off60分位<=0.2 (elig<300跳过);
  大盘门above[s]=全主板等权水平>20日均线 (分半不改门), s收盘信号->t=s+1开盘入场
  (traded/O有限>0/开盘涨幅<9.5%可成交, 候选先过滤可成交再rng((seed,t))抽);
  8槽固定分区各初始1/8不重复持有, 每日先开盘入场后收盘退出, 持10日t+10收盘卖
  (跌停封死/停牌顺延, 期末强制), 截尾累乘价P, 成本往返卖出cap*=(1+r-cost),
  T+1可执行, seeds0..29, 成本0.25/0.5/1%三档并行 (主判0.5%)。
验收: 三档终值中位复现2410 (全3.5119/2.8759/1.9273, 奇2.1297/1.8033/1.2971,
  偶2.5594/2.2007/1.6375) 与随机中位@0.5% (全1.0585/奇0.8757/偶0.9612), assert。

相关定义 (事前写定, 二选一):
  主口径=槽净值日收益相关。理由: 组合终值=(1/8)*sum槽终值因子, 组合日净值=
  sum槽净值, 槽净值日log收益的协方差直接决定组合方差与分散化程度; 闲置日
  收益0是真实会计事实 (现金不计息), 共同空仓/共同持仓都如实进入相关。
  每槽日log收益=ln(槽净值_t/槽净值_{t-1}), 首日对初始1/8, 槽净值含未平仓盯市、
  退出日含成本。逐种子算8x8 Pearson相关矩阵 (28对), 再取30种子中位/p10/p90
  (每种子是一条真实八槽路径; 池化会重复计, 不作主口径)。
  附带口径=按入场日历周聚合: 每槽每周 sum ln(1+r-cost) (入场周归属, 无入场周=0,
  全周历含零周), 8序列两两Pearson。它测"同周入场批次"的共动, 零周由大盘门
  共同开关驱动, 预期相关被共同零/共同入场抬高, 只作对照不作主判。
有效独立赌注数 (事前写定): 主=相关矩阵特征值参与率 PR=(sum lambda)^2/sum(lambda^2)
  =64/sum(lambda^2) (lambda为8x8相关矩阵特征值, 截负为0), 取值[1,8], 等相关时
  与公式法单调对应但允许相关结构异质。附带=8/(1+7*rho_bar) 公式值作 sanity check。
  另报 rho_bar (28对均值)/中位/最小/最大, 槽日波动均值, 组合日波动,
  分散比=槽波动均值/组合波动 (权重漂移下为近似描述), 槽终值离散 (min/max/变异系数),
  平均同时持仓槽数与两两共同持仓日占比 (收盘后持仓指示)。
同日入场笔相关 (事前写定): 逐种子按入场日分组 (组>=2), 组内全部无序对
  (按槽号排序取x,y; 槽位随机分配故可交换), 单笔净收益 net=r-cost:
  配对Pearson相关 + Spearman + 同号率 (同为net>0或同为net<=0) + 同赢/同亏率,
  同号率对照独立基线 p_win^2+(1-p_win)^2 (p_win为该种子全部笔胜率), 报超额pp;
  另算入场日组内相关ICC (单因素随机效应 ANOVA: (MSB-MSW)/(MSB+(k0-1)MSW)),
  ICC不受配对排序影响, 与配对Pearson互证。逐种子统计取30种子中位/p10/p90。
分段: 槽间日相关与有效赌注数另分2021-23/2024-26两段与逐年 (逐种子内切日收益)。
对照: 随机mask=同(半)宇宙elig同门同可成交同八槽持10日 (2394原样), 同算全部
  相关指标, 分辨相关是市场/大盘门共性还是冷门选股特有; 等权只作终值锚。
判读规则 (事前): 有效赌注数 PR>=6 高独立 / 4-6 中等分散 / 2-4 有限分散 /
  <2 近单一赌注; rho_bar <0.2 低 / 0.2-0.5 中 / >0.5 高;
  同日配对相关与ICC <0.1 弱 / 0.1-0.3 中 / >0.3 强, 同号超额 <3pp 弱 / 3-8pp 中 /
  >8pp 强。奇/偶分别判, 全宇宙只参照; 冷门PR与随机PR差<0.5视为相关结构
  主要由市场/门/持仓重叠驱动而非选股特有。
试验数: 3宇宙x2maskx30种子x3成本并行; 参数搜索=0, 阈值扫描=0, 分半方式=1。
数据 cache_full5_v2 + bs_aligned_v2 sha256断言同2394/2410。纸面回测, 不动真钱。
"""
import hashlib, json, os, warnings
from collections import defaultdict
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
UNIV = [("full", None), ("odd", 1), ("even", 0)]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log(f"PARITY odd={int((parity==1).sum())} even={int((parity==0).sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())}")
log("TRIALS 3univx2maskx30seedsx3costs_parallel param_search=0 threshold_scan=0 split=code_last_digit_only")
log("DEF main=slot_NAV_daily_logret_corr(28pairs,per-seed) aux=entry_week_agg_log_corr "
    "eff_bets_main=eigenvalue_participation_ratio aux=8/(1+7*rho_bar) "
    "sameday=pair_pearson+samesign_excess+ICC")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

def eqw_curve(par):
    m = main & pmask(par)[None, :] & traded & ~bad
    mr = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    return mr, np.cumprod(1+mr[s0:e0+1])
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
EQW = {}
for uname, par in UNIV:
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

def run_cold(cands_, K=8, Hd=10, nsim=30):
    """2410引擎原样 + 逐槽日净值 slot_eq[seed,day,slot,cost] 与持仓指示。"""
    nc = len(COSTS); curves = []; stats_l = []
    slot_eq_all = []; invested_all = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K
        exd = [0]*K; ent_t = [0]*K
        eq = np.zeros((e0-s0+1, nc)); trades = []
        slot_eq = np.zeros((e0-s0+1, K, nc)); invested = np.zeros((e0-s0+1, K), bool)
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; ent_t[j] = t
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1
                    trades.append(dict(slot=j, entry=int(ent_t[j]), exit=int(t),
                                       i=int(i), r=float(r)))
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0); slot_eq[t-s0] = v
            invested[t-s0] = [hold[j] >= 0 for j in range(K)]
        curves.append(eq); slot_eq_all.append(slot_eq); invested_all.append(invested)
        stats_l.append(dict(ntr=len(trades), trades=trades,
                            hold_days=int(sum(x["exit"]-x["entry"] for x in trades))))
    return np.array(curves), stats_l, np.array(slot_eq_all), np.array(invested_all)

# ---------- 相关结构统计 ----------
dts = days[s0:e0+1]
dts_yr = np.array([int(x[:4]) for x in dts])
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
week_id = np.zeros(len(dts), int)
for wi, idx in enumerate(GROUPS): week_id[idx] = wi
NW = len(GROUPS)
IU = np.triu_indices(8, 1)

def corr_summary(X):
    """X: days x 8 收益矩阵 -> 28对相关汇总 + 有效赌注数。"""
    Cm = np.corrcoef(X, rowvar=False)
    pairs = Cm[IU]
    lam = np.clip(np.linalg.eigvalsh(Cm), 0, None)
    rho = float(pairs.mean())
    return dict(rho_bar=rho, rho_med=float(np.median(pairs)),
                rho_min=float(pairs.min()), rho_max=float(pairs.max()),
                rho_p10=float(np.percentile(pairs, 10)),
                rho_p90=float(np.percentile(pairs, 90)),
                eff_pr=float(lam.sum()**2/np.sum(lam**2)),
                eff_formula=float(8/(1+7*rho)) if 1+7*rho > 0 else float("nan"),
                lam_max=float(lam.max()), lam_min=float(lam.min()))

def slot_metrics(slot_eq_seed, invested_seed, trades, cost):
    """单种子单成本: slot_eq_seed days x 8。"""
    ext = np.vstack([np.full(8, 1/8), slot_eq_seed])
    lr = np.diff(np.log(ext), axis=0)              # days x 8, 日期=dts
    out = corr_summary(lr)
    slot_sd = lr.std(axis=0, ddof=1)
    port = slot_eq_seed.sum(axis=1)
    port_lr = np.diff(np.log(np.concatenate([[1.0], port])))
    out.update(slot_sd_mean=float(slot_sd.mean()), slot_sd_min=float(slot_sd.min()),
               slot_sd_max=float(slot_sd.max()), port_sd=float(port_lr.std(ddof=1)),
               div_ratio=float(slot_sd.mean()/port_lr.std(ddof=1)),
               slot_term_min=float((slot_eq_seed[-1]*8).min()),
               slot_term_max=float((slot_eq_seed[-1]*8).max()),
               slot_term_cv=float((slot_eq_seed[-1]*8).std(ddof=1)/(slot_eq_seed[-1]*8).mean()),
               avg_invested=float(invested_seed.sum(axis=1).mean()),
               frac_days_any=float((invested_seed.sum(axis=1) > 0).mean()),
               frac_days_full8=float((invested_seed.sum(axis=1) == 8).mean()))
    both = [(invested_seed[:, a] & invested_seed[:, b]).mean()
            for a, b in zip(IU[0], IU[1])]
    out["pair_both_invested"] = float(np.mean(both))
    # 分段/逐年 (切日收益行)
    for lab, m in (("seg2123", dts_yr <= 2023), ("seg2426", dts_yr >= 2024)):
        cs = corr_summary(lr[m])
        out[f"{lab}_rho_bar"] = cs["rho_bar"]; out[f"{lab}_eff_pr"] = cs["eff_pr"]
    for y in range(2021, 2027):
        cs = corr_summary(lr[dts_yr == y])
        out[f"y{y}_rho_bar"] = cs["rho_bar"]; out[f"y{y}_eff_pr"] = cs["eff_pr"]
    # 附带: 入场周聚合
    Wm = np.zeros((NW, 8))
    for x in trades:
        Wm[week_id[x["entry"]-s0], x["slot"]] += np.log1p(x["r"]-cost)
    cs = corr_summary(Wm)
    out.update(wk_rho_bar=cs["rho_bar"], wk_rho_med=cs["rho_med"],
               wk_eff_pr=cs["eff_pr"], wk_eff_formula=cs["eff_formula"],
               wk_frac_zero=float((Wm == 0).mean()))
    return out

def sameday_metrics(trades, cost):
    net_all = np.array([x["r"]-cost for x in trades])
    p_win = float((net_all > 0).mean())
    groups = defaultdict(list)
    for x in trades: groups[x["entry"]].append((x["slot"], x["r"]-cost))
    multi = {t: sorted(v) for t, v in groups.items() if len(v) >= 2}
    xs, ys = [], []
    for v in multi.values():
        for a in range(len(v)):
            for b in range(a+1, len(v)):
                xs.append(v[a][1]); ys.append(v[b][1])
    xs, ys = np.array(xs), np.array(ys)
    n_multi_trades = sum(len(v) for v in multi.values())
    same = ((xs > 0) & (ys > 0)) | ((xs <= 0) & (ys <= 0))
    # ICC 单因素随机效应 (组=入场日, 含单笔组? 事前: 只用多笔组, 单笔组不提供组内信息)
    vals = [np.array([z[1] for z in v]) for v in multi.values()]
    ns = np.array([len(v) for v in vals], float); G = len(vals); Ntot = ns.sum()
    grand = np.concatenate(vals).mean()
    ssb = float(sum(n*(v.mean()-grand)**2 for n, v in zip(ns, vals)))
    ssw = float(sum(((v-v.mean())**2).sum() for v in vals))
    msb, msw = ssb/(G-1), ssw/(Ntot-G)
    k0 = (Ntot - (ns**2).sum()/Ntot)/(G-1)
    icc = (msb-msw)/(msb+(k0-1)*msw)
    return dict(n_trades=len(trades), n_entry_days=len(groups),
                n_multi_days=G, n_pairs=len(xs), n_multi_trades=n_multi_trades,
                frac_trades_multi=float(n_multi_trades/len(trades)),
                avg_group_size=float(ns.mean()), max_group=int(ns.max()),
                pair_pearson=float(np.corrcoef(xs, ys)[0, 1]),
                pair_spearman=float(stats.spearmanr(xs, ys).statistic),
                same_sign=float(same.mean()),
                both_win=float(((xs > 0) & (ys > 0)).mean()),
                both_loss=float(((xs <= 0) & (ys <= 0)).mean()),
                p_win=p_win, same_sign_indep=float(p_win**2+(1-p_win)**2),
                same_sign_excess=float(same.mean()-(p_win**2+(1-p_win)**2)),
                icc=float(icc), pair_mean_net=float(np.concatenate([xs, ys]).mean()))

def agg(per_seed):
    out = {}
    for k in per_seed[0]:
        vals = np.array([s[k] for s in per_seed], float)
        out[k] = dict(med=float(np.median(vals)), p10=float(np.percentile(vals, 10)),
                      p90=float(np.percentile(vals, 90)))
    return out

# ---------- P2 汇总 (2410 summarize口径) ----------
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

def summarize(uname, by, rby):
    out = {"costs": {}}
    w_eqw = weekly(EQW[uname]["curve"][None, :])[0]
    for cost in COSTS:
        cur = by[cost]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly(cur); wr = weekly(rby[cost]); rfin = rby[cost][:, -1]
        segs, yrs_out = seg_year_curve(cur)
        rec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                   p90=float(np.percentile(fin, 90)),
                   mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                   segs=segs, yrs=yrs_out,
                   wk_t_vs0_med=float(np.median([stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))])),
                   wk_t_vsEQW_med=float(np.median([stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))])),
                   eqw_terminal=EQW[uname]["terminal"],
                   diff_vs_eqw=float(np.median(fin)-EQW[uname]["terminal"]),
                   rand_med=float(np.median(rfin)), rand_p10=float(np.percentile(rfin, 10)),
                   rand_p90=float(np.percentile(rfin, 90)),
                   rand_inc=float(np.median(fin)-np.median(rfin)),
                   wk_t_vsRAND_med=float(np.median([stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))])))
        out["costs"][str(cost)] = rec
        log(f"COLD62 {uname} cost={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} "
            f"rand_med={rec['rand_med']:.4f} rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f} "
            f"rand_inc={rec['rand_inc']:+.4f} wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f}")
    return out

EXPECT = {"full": [3.5119, 2.8759, 1.9273], "odd": [2.1297, 1.8033, 1.2971],
          "even": [2.5594, 2.2007, 1.6375]}
EXPECT_RAND05 = {"full": 1.0585, "odd": 0.8757, "even": 0.9612}
results = dict(task="2416 冷门八槽相关结构 (全/奇/偶, 不改规则)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0]),
               costs=list(COSTS), nweeks=NW,
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"],
                            years={str(y): EQW[u]["years"][y] for y in EQW[u]["years"]})
                    for u, _ in UNIV},
               rolling_oos="未核实（本项未做; 2404奇/偶滚动拼接为既有记录）",
               univ={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt_raw, elig) <= 0.2) \
           & (pct_within(off60, elig) <= 0.2)
    log(f"FUNNEL COLD62 {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
        f"gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    curves, st, slot_eq, invested = run_cold(cands_by_entry(mask))
    rcurves, rst, rslot_eq, rinvested = run_cold(cands_by_entry(elig))
    # 对账: 槽净值和 == 组合曲线
    err = float(np.abs(slot_eq.sum(axis=2)-curves).max())
    assert err < 1e-12, f"slot sum err {err}"
    by = {c: curves[:, :, i] for i, c in enumerate(COSTS)}
    rby = {c: rcurves[:, :, i] for i, c in enumerate(COSTS)}
    log(f"SELECTED COLD62 {uname} trades_med={np.median([x['ntr'] for x in st]):.0f} "
        f"trades_range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
        f"rand_trades_med={np.median([x['ntr'] for x in rst]):.0f} slot_sum_err={err:.2e}")
    summ = summarize(uname, by, rby)
    for i, c in enumerate(COSTS):
        assert round(summ["costs"][str(c)]["med"], 4) == EXPECT[uname][i], \
            f"acceptance {uname} cost={c} med != {EXPECT[uname][i]}"
    assert round(summ["costs"]["0.005"]["rand_med"], 4) == EXPECT_RAND05[uname]
    log(f"ACCEPTANCE {uname} terminals+rand05 reproduced 2410 OK")

    entry = dict(summary=summ, slot={}, rand_slot={}, sameday={}, rand_sameday={})
    for label, stats_l, seq, inv in (("slot", st, slot_eq, invested),
                                     ("rand_slot", rst, rslot_eq, rinvested)):
        sd_label = "sameday" if label == "slot" else "rand_sameday"
        for ci, c in enumerate(COSTS):
            per = [slot_metrics(seq[k, :, :, ci], inv[k], stats_l[k]["trades"], c)
                   for k in range(30)]
            a = agg(per); entry[label][str(c)] = a
            m = lambda k: a[k]["med"]
            log(f"SLOTCORR {uname} {label} cost={c} rho_bar_med={m('rho_bar'):.4f} "
                f"rho_bar_p10={a['rho_bar']['p10']:.4f} rho_bar_p90={a['rho_bar']['p90']:.4f} "
                f"rho_med_med={m('rho_med'):.4f} rho_min_med={m('rho_min'):.4f} "
                f"rho_max_med={m('rho_max'):.4f} rho_p10_med={m('rho_p10'):.4f} rho_p90_med={m('rho_p90'):.4f} "
                f"eff_pr_med={m('eff_pr'):.4f} eff_pr_p10={a['eff_pr']['p10']:.4f} eff_pr_p90={a['eff_pr']['p90']:.4f} "
                f"eff_formula_med={m('eff_formula'):.4f} lam_max_med={m('lam_max'):.4f} lam_min_med={m('lam_min'):.4f}")
            log(f"SLOTVOL {uname} {label} cost={c} slot_sd_mean_med={m('slot_sd_mean'):.5f} "
                f"slot_sd_min_med={m('slot_sd_min'):.5f} slot_sd_max_med={m('slot_sd_max'):.5f} "
                f"port_sd_med={m('port_sd'):.5f} div_ratio_med={m('div_ratio'):.4f} "
                f"slot_term_min_med={m('slot_term_min'):.4f} slot_term_max_med={m('slot_term_max'):.4f} "
                f"slot_term_cv_med={m('slot_term_cv'):.4f} avg_invested_med={m('avg_invested'):.4f} "
                f"frac_days_any_med={m('frac_days_any'):.4f} frac_days_full8_med={m('frac_days_full8'):.4f} "
                f"pair_both_invested_med={m('pair_both_invested'):.4f}")
            log(f"SLOTSEG {uname} {label} cost={c} seg2123_rho_med={m('seg2123_rho_bar'):.4f} "
                f"seg2123_eff_pr_med={m('seg2123_eff_pr'):.4f} seg2426_rho_med={m('seg2426_rho_bar'):.4f} "
                f"seg2426_eff_pr_med={m('seg2426_eff_pr'):.4f} " +
                " ".join(f"y{y}_rho={m(f'y{y}_rho_bar'):.4f}/eff={m(f'y{y}_eff_pr'):.4f}"
                         for y in range(2021, 2027)))
            log(f"SLOTWK_AUX {uname} {label} cost={c} wk_rho_bar_med={m('wk_rho_bar'):.4f} "
                f"wk_rho_med_med={m('wk_rho_med'):.4f} wk_eff_pr_med={m('wk_eff_pr'):.4f} "
                f"wk_eff_formula_med={m('wk_eff_formula'):.4f} wk_frac_zero_med={m('wk_frac_zero'):.4f}")
            per_sd = [sameday_metrics(stats_l[k]["trades"], c) for k in range(30)]
            a2 = agg(per_sd); entry[sd_label][str(c)] = a2
            m2 = lambda k: a2[k]["med"]
            log(f"SAMEDAY {uname} {sd_label} cost={c} n_trades_med={m2('n_trades'):.0f} "
                f"n_entry_days_med={m2('n_entry_days'):.0f} n_multi_days_med={m2('n_multi_days'):.0f} "
                f"n_pairs_med={m2('n_pairs'):.0f} frac_trades_multi_med={m2('frac_trades_multi'):.4f} "
                f"avg_group_size_med={m2('avg_group_size'):.4f} max_group_med={m2('max_group'):.0f} "
                f"pair_pearson_med={m2('pair_pearson'):.4f} pair_pearson_p10={a2['pair_pearson']['p10']:.4f} "
                f"pair_pearson_p90={a2['pair_pearson']['p90']:.4f} pair_spearman_med={m2('pair_spearman'):.4f} "
                f"icc_med={m2('icc'):.4f} icc_p10={a2['icc']['p10']:.4f} icc_p90={a2['icc']['p90']:.4f}")
            log(f"SAMEDAY2 {uname} {sd_label} cost={c} same_sign_med={m2('same_sign'):.4f} "
                f"same_sign_indep_med={m2('same_sign_indep'):.4f} same_sign_excess_med={m2('same_sign_excess'):+.4f} "
                f"both_win_med={m2('both_win'):.4f} both_loss_med={m2('both_loss'):.4f} "
                f"p_win_med={m2('p_win'):.4f} pair_mean_net_med={m2('pair_mean_net'):+.4f}")
    results["univ"][uname] = entry

log("ROLLING_OOS 未核实（本项未做; 2404奇拼接1.3238/偶1.9874为既有记录）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2, default=float)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
