#!/usr/bin/env python3
"""2410 冷门候选交易层收益分布: 全/奇/偶单笔净收益分位/胜率/右尾贡献。

冻结口径 (2394/2404-2408 冷门62 canonical 八槽, 不改规则/不扫阈值/不换分半):
  主板前缀600/601/603/605/000/001/002/003含退市, 逐日真实isST剔除;
  elig限(半)宇宙: traded/nhist>=120/bad60==0/r20,off60有限/raw close_bs>=3/amt_raw>0;
  候选=(半)宇宙elig内 r20分位>0.6 且 amt_raw分位<=0.2 且 off60分位<=0.2 (elig<300跳过);
  大盘门above[s]=全主板等权水平>20日均线 (分半不改门), s收盘信号->t=s+1开盘入场
  (traded/O有限>0/开盘涨幅<9.5%可成交, 候选先过滤可成交再rng((seed,t))抽);
  8槽固定分区各初始1/8不重复持有, 每日先开盘入场后收盘退出, 持10日t+10收盘卖
  (跌停封死/停牌顺延, 期末强制), 截尾累乘价P, 成本往返卖出cap*=(1+r-cost),
  T+1可执行, seeds0..29, 成本0.25/0.5/1%三档并行 (主判0.5%)。
  奇偶=代码末位分半 (奇1761/偶1685), 分位/随机池/等权均限同(半)宇宙。
验收: 三档终值中位复现2394 (全3.5119/2.8759/1.9273, 奇2.1297/1.8033/1.2971,
  偶2.5594/2.2007/1.6375) 与随机中位@0.5% (全1.0585/奇0.8757/偶0.9612), assert。

交易层定义 (事前写定):
  单笔净收益 net=r-cost, 单笔log=ln(1+net) (r=P[exit]/ent_adj-1, 同引擎)。
  主口径=逐种子分布再取30种子中位 (每种子是一条真实八槽路径, 约495-623笔;
  池化30种子会重复计同候选, 只作附带对照并明标)。
  分位 p1/p5/p10/p25/p50/p75/p90/p95/p99/min/max (numpy线性插值), 均值/标准差/
  偏度, 胜率 net>0 (另报毛r>0), 盈亏比=平均盈利/|平均亏损|, >+10%/>+20%/<-10%占比。
  右尾: 前5%笔数 k5=ceil(0.05n) 按net降序 (排序与成本档无关, r同序);
  贡献双分母: sum(log前5%)/sum(log全部) [净总, 负笔抵消后] 与
  sum(log前5%)/sum(正log) [正总]; 另报后5%同式、剩余95% log和与单笔均log。
  辅助集中度 (纯描述, 非阈值扫描): 前1% (ceil) 与前5笔的log份额。
  终值反事实: 把前5% (及前1%/前5笔) 交易因子换成1 (现金, 不重选股/不改其余
  进出日与槽位), 终值=8槽终值均值 (期末未平仓盯市因子原样乘入); 这是会计
  剔除, 不是可执行策略 (事前不知道哪笔是右尾)。
判读规则 (事前): 前5%占净log总>50% 且剔前5%终值中位<=1 => 终值靠右尾撑起;
  份额30-50% 或剔后终值仍>1但大幅缩水 => 右尾重要但非唯一支柱;
  份额<30% 且剔后终值仍明显>1 => 不靠少数右尾。奇/偶分别判, 全宇宙只参照。
口径差异 (必须说明): 八槽终值=(1/8)*sum_j exp(sum_{i in 槽j} log_i)*open_mark_j,
  不是 exp(sum全部log) 也不是 exp(mean全部log): 单笔log和约=8*槽均log (槽笔数
  均衡时), 终值log=槽均log+Jensen间隙 (槽间离散) +盯市项; 槽内复利使同槽
  后续笔的绝对权重随槽净值放大/缩小, 闲置现金不计息但不稀释槽因子 (只少笔数/
  少占用天数), 故前5%占log和的份额 != 前5%对终值的百分比贡献, 后者以剔除
  反事实为准。脚本逐种子对账: 重构终值 vs 曲线终值 assert。
对照: 随机mask:=同(半)宇宙elig同门同可成交同八槽持10日 (2394原样), 同算
  交易层分布, 看右尾集中度是否冷门特有; 等权=同(半)宇宙main&traded&~bad
  日均Rc复利未扣成本, 只作锚。滚动样本外本项未做 (2404奇/偶既有记录另引)。
试验数: 3宇宙x2maskx30种子x3成本并行; 参数搜索=0, 阈值扫描=0, 分半方式=1。
数据 cache_full5_v2 + bs_aligned_v2 sha256断言同2394。纸面回测, 不动真钱。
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
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
UNIV = [("full", None), ("odd", 1), ("even", 0)]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log(f"PARITY odd={int((parity==1).sum())} even={int((parity==0).sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())}")
log("TRIALS 3univx2maskx30seedsx3costs_parallel param_search=0 threshold_scan=0 split=code_last_digit_only")
log("DEF net=r-cost log=ln(1+net) k5=ceil(0.05n) share_net=sumlog_top5/sumlog_all share_pos=sumlog_top5/sum_pos_log")
log("DEF ex_top terminal: top factors->1 cash, no reselection, accounting removal not executable")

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
    """2394引擎原样 + 逐笔记录 (slot/entry/exit/i/r) 与占用天数。"""
    nc = len(COSTS); curves = []; stats_l = []
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K
        exd = [0]*K; ent_t = [0]*K
        eq = np.zeros((e0-s0+1, nc)); trades = []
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
            eq[t-s0] = v.sum(0)
        open_mark = [float(P[e0, hold[j]]/ent_adj[j]) if hold[j] >= 0 else 1.0
                     for j in range(K)]
        open_trades = [dict(slot=j, entry=int(ent_t[j]), i=int(hold[j]),
                            mark=open_mark[j]) for j in range(K) if hold[j] >= 0]
        curves.append(eq)
        stats_l.append(dict(ntr=len(trades), trades=trades, open_mark=open_mark,
                            n_open=len(open_trades), open_trades=open_trades,
                            hold_days=int(sum(x["exit"]-x["entry"] for x in trades))))
    return np.array(curves), stats_l

# ---------- 交易层统计 ----------
QS = (1, 5, 10, 25, 50, 75, 90, 95, 99)
def trade_stats(trades, open_mark, cost):
    r = np.array([x["r"] for x in trades], float)
    slot = np.array([x["slot"] for x in trades], int)
    net = r-cost; lg = np.log1p(net); n = len(r)
    order = np.argsort(-net)
    def top_share(k):
        idx = order[:k]
        return dict(k=int(k), thr=float(net[idx[-1]]) if k else float("nan"),
                    sum_log=float(lg[idx].sum()),
                    share_net=float(lg[idx].sum()/lg.sum()),
                    share_pos=float(lg[idx].sum()/lg[lg > 0].sum()),
                    mean_net=float(net[idx].mean()))
    def ex_terminal(k):
        drop = set(order[:k].tolist())
        terms = []
        for j in range(8):
            s = sum(lg[m] for m in range(n) if slot[m] == j and m not in drop)
            terms.append(np.exp(s)*open_mark[j])
        return float(np.mean(terms))
    k5 = int(np.ceil(0.05*n)); k1 = int(np.ceil(0.01*n))
    bot = order[-k5:]
    slot_log = np.array([lg[slot == j].sum() for j in range(8)])
    slot_n = np.array([int((slot == j).sum()) for j in range(8)])
    recon = float(np.mean(np.exp(slot_log)*np.array(open_mark)))
    wins = net[net > 0]; losses = net[net <= 0]
    return dict(
        n=n, mean=float(net.mean()), sd=float(net.std(ddof=1)),
        skew=float(stats.skew(net)), gross_mean=float(r.mean()),
        win=float((net > 0).mean()), win_gross=float((r > 0).mean()),
        avg_win=float(wins.mean()) if len(wins) else float("nan"),
        avg_loss=float(losses.mean()) if len(losses) else float("nan"),
        payoff=float(wins.mean()/abs(losses.mean())) if len(wins) and len(losses) else float("nan"),
        q={str(q): float(np.percentile(net, q)) for q in QS},
        min=float(net.min()), max=float(net.max()),
        gt10=float((net > 0.10).mean()), gt20=float((net > 0.20).mean()),
        lt_10=float((net < -0.10).mean()),
        sum_log=float(lg.sum()), mean_log=float(lg.mean()),
        pos_log=float(lg[lg > 0].sum()), neg_log=float(lg[lg <= 0].sum()),
        top5=top_share(k5), top1=top_share(k1), top5trades=top_share(5),
        bot5=dict(k=k5, thr=float(net[bot[0]]), sum_log=float(lg[bot].sum()),
                  share_net=float(lg[bot].sum()/lg.sum()), mean_net=float(net[bot].mean())),
        rest95_sum_log=float(lg[order[k5:]].sum()),
        rest95_mean_log=float(lg[order[k5:]].mean()),
        rest95_win=float((net[order[k5:]] > 0).mean()),
        ex_top5_term=ex_terminal(k5), ex_top1_term=ex_terminal(k1),
        ex_top5trades_term=ex_terminal(5),
        slot_log_mean=float(slot_log.mean()), slot_log_min=float(slot_log.min()),
        slot_log_max=float(slot_log.max()), slot_n_min=int(slot_n.min()),
        slot_n_max=int(slot_n.max()), recon_term=recon,
        ln_term=float(np.log(recon)),
        jensen_gap=float(np.log(recon)-slot_log.mean()))

def agg_seed_stats(per_seed):
    """逐种子统计 -> 中位/p10/p90 (嵌套dict展平)。"""
    flat = []
    for s in per_seed:
        f = {}
        for k, v in s.items():
            if isinstance(v, dict):
                for kk, vv in v.items(): f[f"{k}.{kk}"] = vv
            else:
                f[k] = v
        flat.append(f)
    out = {}
    for k in flat[0]:
        vals = np.array([f[k] for f in flat], float)
        out[k] = dict(med=float(np.median(vals)), p10=float(np.percentile(vals, 10)),
                      p90=float(np.percentile(vals, 90)))
    return out

def pooled_stats(all_trades_by_seed, cost):
    """池化 (重复计, 附带): 只算分布/份额, 无终值反事实 (跨种子槽位无意义)。"""
    r = np.concatenate([[x["r"] for x in st["trades"]] for st in all_trades_by_seed])
    net = r-cost; lg = np.log1p(net); n = len(net)
    order = np.argsort(-net); k5 = int(np.ceil(0.05*n))
    return dict(n=int(n), mean=float(net.mean()), win=float((net > 0).mean()),
                q={str(q): float(np.percentile(net, q)) for q in QS},
                top5_share_net=float(lg[order[:k5]].sum()/lg.sum()),
                top5_share_pos=float(lg[order[:k5]].sum()/lg[lg > 0].sum()),
                sum_log=float(lg.sum()))

# ---------- P2 汇总 (2394 summarize口径) ----------
dts = days[s0:e0+1]
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values())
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
results = dict(task="2410 冷门交易层收益分布 (全/奇/偶, 不改规则)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0]),
               costs=list(COSTS), nweeks=len(GROUPS),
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
    curves, st = run_cold(cands_by_entry(mask))
    rcurves, rst = run_cold(cands_by_entry(elig))
    by = {c: curves[:, :, i] for i, c in enumerate(COSTS)}
    rby = {c: rcurves[:, :, i] for i, c in enumerate(COSTS)}
    log(f"SELECTED COLD62 {uname} trades_med={np.median([x['ntr'] for x in st]):.0f} "
        f"trades_range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
        f"rand_trades_med={np.median([x['ntr'] for x in rst]):.0f} "
        f"open_slots_med={np.median([x['n_open'] for x in st]):.0f} "
        f"hold_days_med={np.median([x['hold_days'] for x in st]):.0f} "
        f"slot_day_occupancy_med={np.median([x['hold_days'] for x in st])/(8*(e0-s0+1)):.4f}")
    summ = summarize(uname, by, rby)
    for i, c in enumerate(COSTS):
        assert round(summ["costs"][str(c)]["med"], 4) == EXPECT[uname][i], \
            f"acceptance {uname} cost={c} med != {EXPECT[uname][i]}"
    assert round(summ["costs"]["0.005"]["rand_med"], 4) == EXPECT_RAND05[uname]
    log(f"ACCEPTANCE {uname} terminals+rand05 reproduced 2394 OK")

    entry = dict(summary=summ, trades={}, rand_trades={}, pooled={})
    for label, stats_l, cur_by in (("trades", st, by), ("rand_trades", rst, rby)):
        for c in COSTS:
            per_seed = [trade_stats(x["trades"], x["open_mark"], c) for x in stats_l]
            # 对账: 重构终值 vs 曲线终值 (逐种子)
            fin = cur_by[c][:, -1]
            err = max(abs(per_seed[k]["recon_term"]-fin[k]) for k in range(len(fin)))
            assert err < 1e-9, f"recon err {err}"
            agg = agg_seed_stats(per_seed)
            entry[label][str(c)] = agg
            m = lambda k: agg[k]["med"]
            log(f"TRADE {uname} {label} cost={c} n_med={m('n'):.0f} "
                f"net_mean_med={m('mean'):+.4f} net_sd_med={m('sd'):.4f} skew_med={m('skew'):+.3f} "
                f"win_med={m('win'):.4f} win_gross_med={m('win_gross'):.4f} "
                f"avg_win_med={m('avg_win'):+.4f} avg_loss_med={m('avg_loss'):+.4f} payoff_med={m('payoff'):.3f}")
            log(f"TRADEQ {uname} {label} cost={c} " +
                " ".join(f"p{q}={m(f'q.{q}'):+.4f}" for q in QS) +
                f" min_med={m('min'):+.4f} max_med={m('max'):+.4f} "
                f"gt10_med={m('gt10'):.4f} gt20_med={m('gt20'):.4f} lt-10_med={m('lt_10'):.4f}")
            log(f"TAIL {uname} {label} cost={c} sum_log_med={m('sum_log'):+.4f} "
                f"mean_log_med={m('mean_log'):+.5f} pos_log_med={m('pos_log'):+.4f} neg_log_med={m('neg_log'):+.4f} "
                f"top5_k_med={m('top5.k'):.0f} top5_thr_med={m('top5.thr'):+.4f} "
                f"top5_sum_log_med={m('top5.sum_log'):+.4f} top5_share_net_med={m('top5.share_net'):.4f} "
                f"top5_share_net_p10={agg['top5.share_net']['p10']:.4f} top5_share_net_p90={agg['top5.share_net']['p90']:.4f} "
                f"top5_share_pos_med={m('top5.share_pos'):.4f} top5_mean_net_med={m('top5.mean_net'):+.4f}")
            log(f"TAIL2 {uname} {label} cost={c} top1_k_med={m('top1.k'):.0f} "
                f"top1_share_net_med={m('top1.share_net'):.4f} top1_share_pos_med={m('top1.share_pos'):.4f} "
                f"top5trades_share_net_med={m('top5trades.share_net'):.4f} "
                f"top5trades_share_pos_med={m('top5trades.share_pos'):.4f} "
                f"bot5_sum_log_med={m('bot5.sum_log'):+.4f} bot5_share_net_med={m('bot5.share_net'):.4f} "
                f"bot5_mean_net_med={m('bot5.mean_net'):+.4f} rest95_sum_log_med={m('rest95_sum_log'):+.4f} "
                f"rest95_mean_log_med={m('rest95_mean_log'):+.5f} rest95_win_med={m('rest95_win'):.4f}")
            log(f"EXCL {uname} {label} cost={c} recon_term_med={m('recon_term'):.4f} "
                f"ex_top5_term_med={m('ex_top5_term'):.4f} ex_top5_term_p10={agg['ex_top5_term']['p10']:.4f} "
                f"ex_top5_term_p90={agg['ex_top5_term']['p90']:.4f} "
                f"ex_top1_term_med={m('ex_top1_term'):.4f} ex_top5trades_term_med={m('ex_top5trades_term'):.4f}")
            log(f"RECON {uname} {label} cost={c} sum_log_med={m('sum_log'):+.4f} "
                f"sum_log_div8_med={m('sum_log')/8:+.4f} slot_log_mean_med={m('slot_log_mean'):+.4f} "
                f"slot_log_min_med={m('slot_log_min'):+.4f} slot_log_max_med={m('slot_log_max'):+.4f} "
                f"slot_n_min_med={m('slot_n_min'):.0f} slot_n_max_med={m('slot_n_max'):.0f} "
                f"ln_term_med={m('ln_term'):+.4f} jensen_gap_med={m('jensen_gap'):+.4f} recon_err_max={err:.2e}")
    for c in COSTS:
        ps = pooled_stats(st, c)
        entry["pooled"][str(c)] = ps
        log(f"POOLED {uname} cost={c} n={ps['n']} (30种子重复计) mean={ps['mean']:+.4f} "
            f"win={ps['win']:.4f} " + " ".join(f"p{q}={ps['q'][str(q)]:+.4f}" for q in QS) +
            f" top5_share_net={ps['top5_share_net']:.4f} top5_share_pos={ps['top5_share_pos']:.4f} "
            f"sum_log={ps['sum_log']:+.4f}")
    results["univ"][uname] = entry

log("ROLLING_OOS 未核实（本项未做; 2404奇拼接1.3238/偶1.9874为既有记录）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2, default=float)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
