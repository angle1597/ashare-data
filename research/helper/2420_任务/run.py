"""2420 冷门右尾年代倾斜对照: 2414右尾2024-25厚/2023薄 vs 等权同年收益/门开天数 (全/奇/偶)。

冻结口径同2414/2394/2410 (不改规则/不扫阈值/分半只用代码末位奇偶):
  主板含退市逐日isST剔除; elig限(半)宇宙; 候选r20分位>0.6且amt_raw分位<=0.2
  且off60分位<=0.2; 大盘门above[s]=全主板等权水平>20日均线(分半不改门);
  s收盘信号->t=s+1开盘入场(开盘涨幅<9.5%可成交先过滤再抽); 8槽各1/8不重复,
  持10日t+10收盘卖(跌停/停牌顺延,期末强制), 成本往返cap*=(1+r-cost),
  T+1可执行, seeds0..29, 成本0.25/0.5/1%三档(主判0.5%)。
验收assert: 三档终值中位复现2394/2410/2414 (全3.5119/2.8759/1.9273,
  奇2.1297/1.8033/1.2971, 偶2.5594/2.2007/1.6375), 随机中位@0.5%
  (全1.0585/奇0.8757/偶0.9612), 2410前5%占净log总@0.5%
  (全1.7281/奇1.9076/偶1.5129) 与笔数中位(全623/奇513/偶495)。

本项定义(事前写定):
  右尾集=每种子净收益net=r-cost(@0.5%)前k5=ceil(0.05n)笔(同2410/2414),
  入场年2021..2026(2026至11-30, 非完整年); 逐年报: 右尾log份额
  (逐种子份额取30种子中位, 各年中位和不必=1)、右尾log绝对贡献中位
  (sum ln(1+net), 及/8槽均摊)、右尾笔数份额、全部交易笔数基线份额、
  全部交易log贡献中位。随机mask(同(半)宇宙elig同门同八槽)同法逐年右尾份额。
  环境逐年(按入场年t, s=t-1, t=s0..e0-1): 等权逐年收益(同(半)宇宙
  main&traded&~bad日均Rc复利未扣成本, 另报全宇宙等权)、门开天数/入场日数
  及门开率、候选stock-days(信号日mask计数, 分全部信号日与门开且t可成交)、
  门开可成交候选/门开日、候选不同股票数、elig stock-days。
  归一对照: 右尾份额 / 门开天数份额、/ 门开可成交候选stock-days份额、
  / 全部交易笔数基线份额 (份额中位除以环境份额)。
  相关: 6个年份点(2026非完整年, 仅描述不作显著性结论): 逐种子右尾份额向量
  与等权log收益/门开率/候选每门开日/随机右尾份额(同种子序号配对)的
  Spearman与Pearson, 取30种子中位; 另报中位向量相关。2024-25合计份额与
  2023份额逐种子算再取中位, 冷门-随机差逐种子配对取中位。
事前判据(奇/偶分别判, 全只参照):
  市场环境为主: 两半均满足 |冷门-随机 2024-25合计份额差|中位<0.10 且
    |2023份额差|<0.10 且冷门-随机逐年份额Spearman中位>=0.70
    => 倾斜为随机抽 elig 也有的共同年代结构, 非冷门候选特有。
  候选特有: 任一半 2024-25差>=0.10 或2023差<=-0.10 且该半Spearman<0.50
    => 冷门倾斜显著超出随机对照。
  其余 => 混合/未定, 如实写。等权/门开解释力另判: Spearman中位>=0.50
    称同向可解释, 0..0.50弱同向, <0反向; 不以6点相关单独定因果。
试验数: 3宇宙x2maskx30种子x3成本并行; 参数搜索=0, 阈值扫描=0, 分半=1。
不称过线、不改2394标注。纸面回测, 不动真钱、不下单。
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


# ---------- 2414 右尾集中度分解 ----------
from collections import Counter, defaultdict
_ISO = None
def _iso_keys():
    global _ISO
    if _ISO is None:
        _ISO = []
        for dstr in days:
            iso = pd.Timestamp(dstr).isocalendar()
            _ISO.append(f"{iso[0]}-W{int(iso[1]):02d}")
    return _ISO

def _bucket_shares(keys, w):
    """keys/w等长 -> {key: w份额}, 总w>0。"""
    tot = float(np.sum(w)); agg = defaultdict(float)
    for k, v in zip(keys, w): agg[k] += float(v)
    return {k: v/tot for k, v in agg.items()}

def _conc(shares):
    vals = sorted(shares.values(), reverse=True)
    hhi = float(sum(v*v for v in vals))
    return dict(max=float(vals[0]), top3=float(sum(vals[:3])), hhi=hhi,
                eff=float(1.0/hhi), ndistinct=len(vals))

def decomp_seed(trades, cost):
    r = np.array([x["r"] for x in trades], float)
    entry = np.array([x["entry"] for x in trades], int)
    exit_ = np.array([x["exit"] for x in trades], int)
    sym_i = np.array([x["i"] for x in trades], int)
    slot = np.array([x["slot"] for x in trades], int)
    net = r-cost; lg = np.log1p(net); n = len(r)
    k5 = int(np.ceil(0.05*n)); top = np.argsort(-net)[:k5]
    assert (lg[top] > 0).all(), "top5 log not all positive"
    iso = _iso_keys()
    e_year = [int(days[t][:4]) for t in entry]
    e_month = [int(days[t][5:7]) for t in entry]
    e_ym = [days[t][:7] for t in entry]
    e_week = [iso[t] for t in entry]
    x_year = [int(days[t][:4]) for t in exit_]
    out = dict(n=n, k5=k5, top_log=float(lg[top].sum()),
               top_share_net=float(lg[top].sum()/lg.sum()),
               top_thr=float(net[top].min()), top_mean_net=float(net[top].mean()))
    # 年/月/年月/周: 右尾log份额 + 笔数份额
    for name, keys_all, fixed in (
            ("year", e_year, list(range(2021, 2027))),
            ("month", e_month, list(range(1, 13))),
            ("ym", e_ym, None), ("week", e_week, None),
            ("exityear", x_year, list(range(2021, 2027)))):
        tkeys = [keys_all[m] for m in top]
        lsh = _bucket_shares(tkeys, lg[top])
        csh = _bucket_shares(tkeys, np.ones(k5))
        c = _conc(lsh)
        out[f"{name}_max_logshare"] = c["max"]; out[f"{name}_top3_logshare"] = c["top3"]
        out[f"{name}_hhi"] = c["hhi"]; out[f"{name}_eff"] = c["eff"]
        out[f"{name}_ndistinct"] = c["ndistinct"]
        out[f"{name}_max_countshare"] = float(max(csh.values()))
        if fixed is not None:
            for kk in fixed:
                out[f"{name}{kk}_logshare"] = float(lsh.get(kk, 0.0))
                out[f"{name}{kk}_countshare"] = float(csh.get(kk, 0.0))
    # 基线: 全部交易入场年/周笔数份额; 右尾最大年 vs 同年基线比
    all_year_csh = _bucket_shares(e_year, np.ones(n))
    top_year_lsh = _bucket_shares([e_year[m] for m in top], lg[top])
    ymax = max(top_year_lsh, key=top_year_lsh.get)
    out["base_year_max_countshare"] = float(max(all_year_csh.values()))
    out["base_year_of_topmax_countshare"] = float(all_year_csh.get(ymax, 0.0))
    out["year_max_over_base"] = float(top_year_lsh[ymax]/all_year_csh[ymax]) if all_year_csh.get(ymax) else float("nan")
    for y in range(2021, 2027):
        out[f"base_year{y}_countshare"] = float(all_year_csh.get(y, 0.0))
    all_week_csh = _bucket_shares(e_week, np.ones(n))
    out["base_week_top3_countshare"] = float(sum(sorted(all_week_csh.values(), reverse=True)[:3]))
    out["base_week_max_countshare"] = float(max(all_week_csh.values()))
    # 入场聚集窗 10/20 交易日 + 半数跨度
    te = entry[top]; tl = lg[top]; tot = tl.sum()
    for w_ in (10, 20):
        best_log = best_cnt = 0.0
        for t0 in te:
            m_ = (te >= t0) & (te <= t0+w_-1)
            best_log = max(best_log, float(tl[m_].sum()/tot))
            best_cnt = max(best_cnt, float(m_.sum()/k5))
        out[f"win{w_}_max_logshare"] = best_log
        out[f"win{w_}_max_countshare"] = best_cnt
    se = np.sort(te); half = int(np.ceil(k5/2))
    out["half_span_tradedays"] = int(min(se[i+half-1]-se[i] for i in range(k5-half+1)))
    out["entry_span_tradedays"] = int(se[-1]-se[0])
    out["entry_ndistinct_days"] = int(len(set(te.tolist())))
    # 持有重叠
    tx = exit_[top]; pairs = ov = 0; ov_per = np.zeros(k5)
    for a in range(k5):
        for b in range(a+1, k5):
            pairs += 1
            if te[a] <= tx[b] and te[b] <= tx[a]:
                ov += 1; ov_per[a] += 1; ov_per[b] += 1
    out["overlap_pair_share"] = float(ov/pairs) if pairs else float("nan")
    out["overlap_per_trade_mean"] = float(ov_per.mean())
    out["overlap_per_trade_max"] = float(ov_per.max())
    conc = Counter()
    for a in range(k5):
        for dd in range(int(te[a]), int(tx[a])+1): conc[dd] += 1
    cv = np.array(list(conc.values()), float)
    out["concurrent_max"] = float(cv.max()); out["concurrent_mean_held_days"] = float(cv.mean())
    out["held_union_days"] = int(len(conc))
    out["days_conc_ge3"] = int((cv >= 3).sum()); out["days_conc_ge5"] = int((cv >= 5).sum())
    sym_c = Counter(sym_i[top].tolist()); slot_c = Counter(slot[top].tolist())
    out["distinct_syms"] = int(len(sym_c)); out["max_same_sym"] = int(max(sym_c.values()))
    out["distinct_slots"] = int(len(slot_c)); out["max_same_slot"] = int(max(slot_c.values()))
    out["hold_len_mean"] = float((tx-te).mean())
    # 最大桶身份 (描述用, 循环里pop出再聚合, 报30种子众数)
    out["_argmax_year"] = str(ymax)
    _ml = _bucket_shares([e_month[m] for m in top], lg[top])
    out["_argmax_month"] = str(max(_ml, key=_ml.get))
    _yl = _bucket_shares([e_ym[m] for m in top], lg[top])
    out["_argmax_ym"] = str(max(_yl, key=_yl.get))
    _wl = _bucket_shares([e_week[m] for m in top], lg[top])
    out["_argmax_week"] = str(max(_wl, key=_wl.get))
    return out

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
results = dict(task="2420 冷门右尾年代倾斜对照 (全/奇/偶, 不改规则)",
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
    # ---- 2414 分解 (主判0.5%) + 2410右尾复现断言 ----
    EXPECT_TOP = {"full": (623, 1.7281), "odd": (513, 1.9076), "even": (495, 1.5129)}
    entry["decomp"] = {}; entry["decomp_rand"] = {}
    for label, stats_l, dest in (("cold", st, "decomp"), ("rand", rst, "decomp_rand")):
        per_seed = [decomp_seed(x["trades"], 0.005) for x in stats_l]
        modes = {}
        for kk in ("_argmax_year", "_argmax_month", "_argmax_ym", "_argmax_week"):
            modes[kk] = Counter(x.pop(kk) for x in per_seed).most_common(3)
        entry[dest]["argmax_modes"] = {k: [[a, b] for a, b in v] for k, v in modes.items()}
        log(f"DECOMP_MODE {uname} {label} " + " ".join(
            f"{kk}=" + ",".join(f"{a}:{b}/30" for a, b in modes[kk]) for kk in modes))
        agg = agg_seed_stats(per_seed); entry[dest]["0.005"] = agg
        m = lambda k: agg[k]["med"]
        if label == "cold":
            assert round(m("n")) == EXPECT_TOP[uname][0], f"2410 n {uname}"
            assert round(m("top_share_net"), 4) == EXPECT_TOP[uname][1], f"2410 top_share {uname} {m('top_share_net')}"
            log(f"ACCEPTANCE2410 {uname} n_med={m('n'):.0f} top5_share_net_med={m('top_share_net'):.4f} reproduced OK")
        log(f"DECOMP {uname} {label} cost=0.005 k5_med={m('k5'):.0f} top_thr_med={m('top_thr'):+.4f} "
            f"top_mean_net_med={m('top_mean_net'):+.4f} top_log_med={m('top_log'):+.4f}")
        log(f"DECOMP_YEAR {uname} {label} " +
            " ".join(f"{y}:log={m(f'year{y}_logshare'):.4f}/cnt={m(f'year{y}_countshare'):.4f}/base={m(f'base_year{y}_countshare'):.4f}" for y in range(2021, 2027)) +
            f" max_logshare_med={m('year_max_logshare'):.4f} max_p10={agg['year_max_logshare']['p10']:.4f} max_p90={agg['year_max_logshare']['p90']:.4f} "
            f"top3_med={m('year_top3_logshare'):.4f} hhi_med={m('year_hhi'):.4f} eff_med={m('year_eff'):.2f} "
            f"ndistinct_med={m('year_ndistinct'):.0f} max_over_base_med={m('year_max_over_base'):.3f} "
            f"exityear_max_med={m('exityear_max_logshare'):.4f}")
        log(f"DECOMP_MONTH {uname} {label} " +
            " ".join(f"{mo:02d}:log={m(f'month{mo}_logshare'):.4f}" for mo in range(1, 13)) +
            f" max_logshare_med={m('month_max_logshare'):.4f} top3_med={m('month_top3_logshare'):.4f} "
            f"hhi_med={m('month_hhi'):.4f} eff_med={m('month_eff'):.2f} ndistinct_med={m('month_ndistinct'):.0f} "
            f"ym_max_med={m('ym_max_logshare'):.4f} ym_top3_med={m('ym_top3_logshare'):.4f} ym_hhi_med={m('ym_hhi'):.4f} "
            f"ym_eff_med={m('ym_eff'):.2f} ym_ndistinct_med={m('ym_ndistinct'):.0f}")
        log(f"DECOMP_WEEK {uname} {label} week_max_med={m('week_max_logshare'):.4f} week_top3_med={m('week_top3_logshare'):.4f} "
            f"week_top3_p10={agg['week_top3_logshare']['p10']:.4f} week_top3_p90={agg['week_top3_logshare']['p90']:.4f} "
            f"week_hhi_med={m('week_hhi'):.4f} week_eff_med={m('week_eff'):.2f} week_ndistinct_med={m('week_ndistinct'):.0f} "
            f"base_week_max_med={m('base_week_max_countshare'):.4f} base_week_top3_med={m('base_week_top3_countshare'):.4f} "
            f"win10_max_log_med={m('win10_max_logshare'):.4f} win20_max_log_med={m('win20_max_logshare'):.4f} "
            f"win20_p10={agg['win20_max_logshare']['p10']:.4f} win20_p90={agg['win20_max_logshare']['p90']:.4f} "
            f"win10_max_cnt_med={m('win10_max_countshare'):.4f} win20_max_cnt_med={m('win20_max_countshare'):.4f} "
            f"half_span_med={m('half_span_tradedays'):.0f} entry_span_med={m('entry_span_tradedays'):.0f} "
            f"entry_distinct_days_med={m('entry_ndistinct_days'):.0f}")
        log(f"DECOMP_OVERLAP {uname} {label} pair_share_med={m('overlap_pair_share'):.4f} "
            f"per_trade_mean_med={m('overlap_per_trade_mean'):.3f} per_trade_max_med={m('overlap_per_trade_max'):.0f} "
            f"concurrent_max_med={m('concurrent_max'):.0f} concurrent_max_p90={agg['concurrent_max']['p90']:.1f} "
            f"concurrent_mean_held_med={m('concurrent_mean_held_days'):.3f} held_union_days_med={m('held_union_days'):.0f} "
            f"days_ge3_med={m('days_conc_ge3'):.0f} days_ge5_med={m('days_conc_ge5'):.0f} "
            f"distinct_syms_med={m('distinct_syms'):.0f} max_same_sym_med={m('max_same_sym'):.0f} "
            f"distinct_slots_med={m('distinct_slots'):.0f} max_same_slot_med={m('max_same_slot'):.0f} "
            f"hold_len_mean_med={m('hold_len_mean'):.2f}")
    # 三档成本核对: 年/周最大份额 (排序不变, log权重微变)
    for c in COSTS:
        _ps = [decomp_seed(x["trades"], c) for x in st]
        for x in _ps:
            for kk in [k for k in x if k.startswith("_")]: x.pop(kk)
        agg_c = agg_seed_stats(_ps)
        entry["decomp"][str(c)] = agg_c
        log(f"DECOMP_COST {uname} cold cost={c} year_max_med={agg_c['year_max_logshare']['med']:.4f} "
            f"week_top3_med={agg_c['week_top3_logshare']['med']:.4f} win20_max_med={agg_c['win20_max_logshare']['med']:.4f} "
            f"month_max_med={agg_c['month_max_logshare']['med']:.4f}")

    # ---- 2420 年代倾斜对照: 环境逐年 + 冷门/随机右尾逐年 + 相关 ----
    YEARS = list(range(2021, 2027))
    env = {}
    for y in YEARS:
        ts = [t for t in range(s0, e0) if yrs[t] == y]  # 入场日 t, 信号 s=t-1
        gate_ts = [t for t in ts if above[t-1]]
        cand_all = int(sum(mask[t-1].sum() for t in ts))
        cand_gate_trad = int(sum((mask[t-1] & tradable_entry[t]).sum() for t in gate_ts))
        elig_sd = int(sum(elig[t-1].sum() for t in ts))
        distinct_cand = int(len(set(np.concatenate(
            [np.where(mask[t-1])[0] for t in ts]).tolist()))) if ts and cand_all else 0
        env[y] = dict(entry_days=len(ts), gate_open=len(gate_ts),
                      gate_rate=float(len(gate_ts)/len(ts)) if ts else float("nan"),
                      cand_stockdays=cand_all, cand_gate_trad_stockdays=cand_gate_trad,
                      cand_per_gate_day=float(cand_gate_trad/len(gate_ts)) if gate_ts else float("nan"),
                      cand_distinct=distinct_cand, elig_stockdays=elig_sd,
                      eqw_factor=float(EQW[uname]["years"][y]),
                      eqw_ret=float(EQW[uname]["years"][y]-1),
                      eqw_log=float(np.log(EQW[uname]["years"][y])),
                      eqw_full_factor=float(EQW["full"]["years"][y]),
                      eqw_full_log=float(np.log(EQW["full"]["years"][y])))
    tot_gate = sum(env[y]["gate_open"] for y in YEARS)
    assert tot_gate == gate_open == 817, tot_gate
    tot_cgt = sum(env[y]["cand_gate_trad_stockdays"] for y in YEARS)
    tot_cand = sum(env[y]["cand_stockdays"] for y in YEARS)
    for y in YEARS:
        env[y]["gate_share"] = env[y]["gate_open"]/tot_gate
        env[y]["cand_gate_trad_share"] = env[y]["cand_gate_trad_stockdays"]/tot_cgt if tot_cgt else float("nan")
        env[y]["cand_share"] = env[y]["cand_stockdays"]/tot_cand if tot_cand else float("nan")
        log(f"ENV2420 {uname} year={y} entry_days={env[y]['entry_days']} gate_open={env[y]['gate_open']} "
            f"gate_rate={env[y]['gate_rate']:.4f} gate_share={env[y]['gate_share']:.4f} "
            f"eqw_factor={env[y]['eqw_factor']:.4f} eqw_ret={env[y]['eqw_ret']:+.4f} eqw_log={env[y]['eqw_log']:+.4f} "
            f"eqw_full_factor={env[y]['eqw_full_factor']:.4f} eqw_full_log={env[y]['eqw_full_log']:+.4f} "
            f"cand_stockdays={env[y]['cand_stockdays']} cand_gate_trad={env[y]['cand_gate_trad_stockdays']} "
            f"cand_gate_trad_share={env[y]['cand_gate_trad_share']:.4f} cand_per_gate_day={env[y]['cand_per_gate_day']:.2f} "
            f"cand_distinct={env[y]['cand_distinct']} elig_stockdays={env[y]['elig_stockdays']}")
    def yearly_seed(stats_l, cost=0.005):
        rows = []
        for x in stats_l:
            tr = x["trades"]; r = np.array([z["r"] for z in tr], float)
            entry_y = np.array([yrs[z["entry"]] for z in tr], int)
            net = r-cost; lg = np.log1p(net); n = len(r)
            k5 = int(np.ceil(0.05*n)); top = np.argsort(-net)[:k5]
            row = {}
            for y in YEARS:
                mt = entry_y[top] == y; ma_ = entry_y == y
                row[y] = dict(top_logshare=float(lg[top][mt].sum()/lg[top].sum()),
                              top_log=float(lg[top][mt].sum()),
                              top_count=int(mt.sum()), top_countshare=float(mt.mean()),
                              all_count=int(ma_.sum()), all_countshare=float(ma_.mean()),
                              all_log=float(lg[ma_].sum()))
            row["share_2425"] = row[2024]["top_logshare"]+row[2025]["top_logshare"]
            row["share_2023"] = row[2023]["top_logshare"]
            row["share_2123"] = sum(row[y]["top_logshare"] for y in (2021,2022,2023))
            rows.append(row)
        return rows
    cold_y = yearly_seed(st); rand_y = yearly_seed(rst)
    def medv(rows, y, k): return float(np.median([r[y][k] for r in rows]))
    entry["env2420"] = {str(y): env[y] for y in YEARS}
    entry["yearly2420"] = {}
    for label, rows in (("cold", cold_y), ("rand", rand_y)):
        entry["yearly2420"][label] = {str(y): {k: medv(rows, y, k) for k in
            ("top_logshare","top_log","top_count","top_countshare","all_count","all_countshare","all_log")}
            for y in YEARS}
        entry["yearly2420"][label]["share_2425_med"] = float(np.median([r["share_2425"] for r in rows]))
        entry["yearly2420"][label]["share_2023_med"] = float(np.median([r["share_2023"] for r in rows]))
        entry["yearly2420"][label]["share_2123_med"] = float(np.median([r["share_2123"] for r in rows]))
        for y in YEARS:
            d_ = entry["yearly2420"][label][str(y)]
            log(f"YEAR2420 {uname} {label} year={y} top_logshare_med={d_['top_logshare']:.4f} "
                f"top_log_med={d_['top_log']:+.4f} top_log_per_slot={d_['top_log']/8:+.4f} "
                f"top_count_med={d_['top_count']:.0f} top_countshare_med={d_['top_countshare']:.4f} "
                f"all_count_med={d_['all_count']:.0f} all_countshare_med={d_['all_countshare']:.4f} "
                f"all_log_med={d_['all_log']:+.4f} "
                f"share_over_gate={d_['top_logshare']/env[y]['gate_share']:.3f} "
                f"share_over_candgt={d_['top_logshare']/env[y]['cand_gate_trad_share']:.3f} "
                f"share_over_base={d_['top_logshare']/d_['all_countshare']:.3f}")
        log(f"CONTRAST2420 {uname} {label} share2425_med={entry['yearly2420'][label]['share_2425_med']:.4f} "
            f"share2023_med={entry['yearly2420'][label]['share_2023_med']:.4f} "
            f"share2123_med={entry['yearly2420'][label]['share_2123_med']:.4f} "
            f"ratio2425_over_2023={entry['yearly2420'][label]['share_2425_med']/max(entry['yearly2420'][label]['share_2023_med'],1e-9):.3f}")
    diff2425 = float(np.median([c["share_2425"]-r["share_2425"] for c, r in zip(cold_y, rand_y)]))
    diff2023 = float(np.median([c["share_2023"]-r["share_2023"] for c, r in zip(cold_y, rand_y)]))
    diff_y = {y: float(np.median([c[y]["top_logshare"]-r[y]["top_logshare"] for c, r in zip(cold_y, rand_y)])) for y in YEARS}
    log(f"DIFF2420 {uname} cold_minus_rand_share2425_med={diff2425:+.4f} share2023_med={diff2023:+.4f} " +
        " ".join(f"{y}={diff_y[y]:+.4f}" for y in YEARS))
    # 相关: 逐种子向量(6年) vs 环境/随机, 中位; 中位向量相关附
    def corr_pair(a, b):
        a = np.asarray(a, float); b = np.asarray(b, float)
        if np.std(a) == 0 or np.std(b) == 0: return float("nan"), float("nan")
        return float(stats.spearmanr(a, b).statistic), float(np.corrcoef(a, b)[0, 1])
    env_vecs = dict(eqw_log=[env[y]["eqw_log"] for y in YEARS],
                    eqw_full_log=[env[y]["eqw_full_log"] for y in YEARS],
                    gate_rate=[env[y]["gate_rate"] for y in YEARS],
                    gate_share=[env[y]["gate_share"] for y in YEARS],
                    cand_per_gate_day=[env[y]["cand_per_gate_day"] for y in YEARS],
                    cand_gate_trad_share=[env[y]["cand_gate_trad_share"] for y in YEARS])
    corr_out = {}
    for label, rows, other in (("cold", cold_y, rand_y), ("rand", rand_y, cold_y)):
        for ename, evec in env_vecs.items():
            sp = [corr_pair([r[y]["top_logshare"] for y in YEARS], evec) for r in rows]
            med_vec = [medv(rows, y, "top_logshare") for y in YEARS]
            msp, mpe = corr_pair(med_vec, evec)
            corr_out[f"{label}_vs_{ename}"] = dict(
                spearman_seed_med=float(np.median([x[0] for x in sp])),
                pearson_seed_med=float(np.median([x[1] for x in sp])),
                spearman_medvec=msp, pearson_medvec=mpe)
            log(f"CORR2420 {uname} {label}_share_vs_{ename} spearman_seed_med={corr_out[f'{label}_vs_{ename}']['spearman_seed_med']:+.3f} "
                f"pearson_seed_med={corr_out[f'{label}_vs_{ename}']['pearson_seed_med']:+.3f} "
                f"spearman_medvec={msp:+.3f} pearson_medvec={mpe:+.3f} n_years=6")
    sp_cr = [corr_pair([c[y]["top_logshare"] for y in YEARS],
                       [r[y]["top_logshare"] for y in YEARS]) for c, r in zip(cold_y, rand_y)]
    msp, mpe = corr_pair([medv(cold_y, y, "top_logshare") for y in YEARS],
                         [medv(rand_y, y, "top_logshare") for y in YEARS])
    corr_out["cold_vs_rand"] = dict(spearman_seed_med=float(np.median([x[0] for x in sp_cr])),
        pearson_seed_med=float(np.median([x[1] for x in sp_cr])),
        spearman_medvec=msp, pearson_medvec=mpe)
    log(f"CORR2420 {uname} cold_share_vs_rand_share spearman_seed_med={corr_out['cold_vs_rand']['spearman_seed_med']:+.3f} "
        f"pearson_seed_med={corr_out['cold_vs_rand']['pearson_seed_med']:+.3f} "
        f"spearman_medvec={msp:+.3f} pearson_medvec={mpe:+.3f} n_years=6")
    entry["corr2420"] = corr_out
    entry["diff2420"] = dict(share2425=diff2425, share2023=diff2023,
                             by_year={str(y): diff_y[y] for y in YEARS})

    results["univ"][uname] = entry

log("ROLLING_OOS 未核实（本项未做; 2404奇拼接1.3238/偶1.9874为既有记录）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2, default=float)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
