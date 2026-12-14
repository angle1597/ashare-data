#!/usr/bin/env python3
"""2500 门开低amt整手资金压力: 5万/20万八槽整手奇偶终值与买不进占比, 只标注可执行性不升级。
口径不改 (2492/2487 open_low: elig内 r20分位>0.6 且 off60分位<=0.2 的B池内低amt amt_raw分位<=0.2):
8槽固定分区各初始1/8槽内复利, 持10日, 信号s收盘候选->t=s+1开盘入场,
大盘门above[s]全主板等权>20日均线(门开817/1430日), 分位在奇/偶半宇宙elig内重算,
候选先过滤次日开盘可成交再rng((seed,t))抽不重复, seeds0..29, 截尾累乘价P, T+1可执行。
整手模型 (2465/2407主模型=同选股纯取整):
  每槽资金=总资金/8随槽净值演化 (固定分区, 槽间不调拨);
  入场股数=floor(槽可用资金/(raw_open*100))*100; 买不进(<100股)该槽现金闲置
  并占用该槽至原定退出日 (含跌停/停牌顺延, 与无整手同选股同进出日, 只差仓位;
  此为取整损耗的保守上界, 真实交易可改抽便宜候选/次日重试, 见敏感性);
  剩余现金不计息, 卖出整手全卖;
  成本往返比例只扣成交部分: 退出槽资金=resid+inv*(1+r-cost);
  期末未平仓按P盯市不扣成本 (同原口径)。
  raw_open[t]=O[t]*RAW[t-1]/Cf[t-1] (只用入场时已知量)。
敏感性 (0.5%成本): 买不进槽位不占用, 次日重新抽选 (同日不二抽), 只作下界参照。
验收: 无整手复现2492 open_low三档 (奇2.1297/1.8033/1.2971, 偶2.5594/2.2007/1.6375);
候选奇4368/偶3954, 门开可成交奇2940/偶2822, 脚本assert。
试验数: 2宇宙(奇/偶)x(无整手+2资金x3成本主模型+2资金x1成本敏感性)x30种子;
参数搜索=0 阈值扫描=0 资金档为压力格非扫描 规则改动=0 分半=代码末位1种。
只标注可执行性, 不升级/撤销2492带选择偏差注记结论, 五线不重判, 正式过线=0。纸面不动真钱。
数据 cache_full5_v2 + bs_aligned_v2 sha256断言同2492/2465。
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
CAPITALS = (50000, 200000)
UNIV = [("odd", 1), ("even", 0)]
# 2492 open_low无整手验收锚 (med, 三档 0.25/0.5/1%)
ANCHOR = {"odd": (2.1297, 1.8033, 1.2971), "even": (2.5594, 2.2007, 1.6375)}
EXPECT_CAND = {"odd": 4368, "even": 3954}
EXPECT_TRAD = {"odd": 2940, "even": 2822}
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log(f"PARITY main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())}")
log("TRIALS 2univ(odd/even) x (frac + 2capital(50k/200k)x3cost lot + 2capitalx1cost retry_sens) x30seeds "
    "param_search=0 capital_tiers=stress_grid_not_scan")
log("LOT_MODEL slot=capital/8_compound_in_slot shares=floor(slot_cash/(raw_open*100))*100 "
    "zero_share_slot_cash_idle_occupied_to_scheduled_exit resid_no_interest "
    "cost_on_invested_only exit=resid+inv*(1+r-cost) raw_open=O[t]*RAW[t-1]/Cf[t-1]")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

# 等权 + 大盘门 (2492原样)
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
    EQW[uname] = dict(curve=ec, terminal=float(ec[-1]))
    log(f"EQW {uname} terminal={ec[-1]:.4f}")

# 门开低amt池 (2492原样: elig内r20>0.6且off60<=0.2的B池内amt_raw<=0.2)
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
# raw open: 信号日真实收盘 x 开盘跳空比 (入场时已知)
RAW_OPEN = np.full_like(C, np.nan)
RAW_OPEN[1:] = O[1:] * RAW[:-1] / Cf[:-1]
# 同日因子换算 (仅量化除权日偏差, 不用于交易)
RAW_OPEN_SAME = np.where(np.isfinite(C) & (C > 0), O * RAW / np.where(C == 0, np.nan, C), np.nan)

def cands_by_entry(mask_):
    cands = [None]*T
    for t in range(s0, e0):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_frac(cands_, K=8, Hd=10, nsim=30):
    """2492 run_cold 原样 (无整手, 三档成本并行)。"""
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
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        curves.append(eq); ntrs.append(ntr)
    return np.array(curves), ntrs

def run_lot(cands_, capital, cost, retry=False, K=8, Hd=10, nsim=30):
    """整手版: 槽资金CNY, 股数整手取整, 成本只扣成交额。
    retry=False 主模型: 买不进占用槽位至原定退出; retry=True: 买不进槽位保持空闲次日重抽。"""
    curves = []; stats_l = []
    for k in range(nsim):
        slot = np.full(K, capital/K, dtype=float)   # 空闲槽现金 / 持仓槽总资金(入场时)
        resid = np.zeros(K); inv = np.zeros(K)
        hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros(e0-s0+1); n_opp = 0; n_zero = 0; n_done = 0
        utils = []; prices = []; slot_at_entry = []
        daily_inv_frac = []
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        px = RAW_OPEN[t, i]
                        assert np.isfinite(px) and px > 0, (t, i, px)
                        cash = slot[j]
                        sh = int(cash // (px*100))*100
                        n_opp += 1; prices.append(px); slot_at_entry.append(cash)
                        utils.append(sh*px/cash if cash > 0 else 0.0)
                        if sh == 0:
                            n_zero += 1
                            if retry:
                                continue  # 槽位保持空闲, 次日重抽
                            hold[j] = i; exd[j] = t+Hd
                            ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
                            resid[j] = cash; inv[j] = 0.0
                        else:
                            hold[j] = i; exd[j] = t+Hd
                            ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
                            inv[j] = sh*px; resid[j] = cash-inv[j]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    slot[j] = resid[j] + inv[j]*(1+r-cost)
                    hold[j] = -1; resid[j] = 0.0; inv[j] = 0.0; n_done += 1
            nav = 0.0; inv_mv = 0.0
            for j in range(K):
                if hold[j] >= 0:
                    mv = inv[j]*P[t, hold[j]]/ent_adj[j]
                    nav += resid[j] + mv; inv_mv += mv
                else:
                    nav += slot[j]
            eq[t-s0] = nav/capital
            daily_inv_frac.append(inv_mv/nav if nav > 0 else 0.0)
        curves.append(eq)
        stats_l.append(dict(n_opp=n_opp, n_zero=n_zero, n_done=n_done,
                            util_mean=float(np.mean(utils)) if utils else 0.0,
                            util_med=float(np.median(utils)) if utils else 0.0,
                            px_med=float(np.median(prices)) if prices else 0.0,
                            slot_entry_med=float(np.median(slot_at_entry)) if slot_at_entry else 0.0,
                            daily_inv_frac_mean=float(np.mean(daily_inv_frac))))
    return np.array(curves), stats_l

dts = days[s0:e0+1]
def wk_groups():
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
GROUPS = wk_groups()
def weekly(curves):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS]
                     for k in range(len(curves))])
def seg_year(cur):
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

def curve_stats(cur, uname):
    fin = cur[:, -1]
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    w = weekly(cur)
    w_eqw = weekly(EQW[uname]["curve"][None, :])[0]
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
    te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))]
    segs, yrs_out = seg_year(cur)
    return dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                p90=float(np.percentile(fin, 90)), fin=[float(x) for x in fin],
                mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                segs=segs, yrs=yrs_out,
                wk_t_vs0_med=float(np.median(t0)), wk_t_vsEQW_med=float(np.median(te)),
                eqw_terminal=EQW[uname]["terminal"])

results = dict(task="2500 门开低amt整手资金压力 5万/20万八槽整手奇偶终值与买不进占比 只标注可执行性不升级 正式过线=0", formal_pass=0,
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0]),
               costs=list(COSTS), capitals=list(CAPITALS), nweeks=len(GROUPS),
               trials="2univ(odd/even) x (frac + 2capitalx3cost lot + 2capitalx1cost retry) x30seeds; param_search=0; threshold_scan=0",
               lot_model="slot=capital/8 compound in slot; shares=floor(slot_cash/(raw_open*100))*100; "
                         "zero-share slot cash idle occupied to scheduled exit (main) / free next day (retry sens); "
                         "resid no interest; cost on invested only exit=resid+inv*(1+r-cost); "
                         "raw_open=O[t]*RAW[t-1]/Cf[t-1]",
               rolling_oos="未核实（本项未做滚动样本外）",
               univ={})
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(off60, elig) <= 0.2) & (pct_within(amt_raw, elig) <= 0.2)  # open_low (2492)
    cands = cands_by_entry(mask)
    cand_sd = int(sum(mask[s].sum() for s in sig_days))
    trad_sd = int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))
    assert cand_sd == EXPECT_CAND[uname], f"cand mismatch {uname} {cand_sd}"
    assert trad_sd == EXPECT_TRAD[uname], f"trad mismatch {uname} {trad_sd}"
    # raw_open 换算偏差量化 (候选可成交股票日)
    diffs = []
    for t in range(s0, e0):
        if cands[t] is not None:
            a = RAW_OPEN[t, cands[t]]; b = RAW_OPEN_SAME[t, cands[t]]
            m = np.isfinite(a) & np.isfinite(b) & (b > 0)
            diffs.append(np.abs(a[m]/b[m]-1))
    diffs = np.concatenate(diffs) if diffs else np.array([0.0])
    log(f"FUNNEL {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
        f"gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))} "
        f"rawopen_conv_diff_gt0.1pct_frac={float(np.mean(diffs>0.001)):.6f} n={len(diffs)}")
    # 无整手验收
    fcurves, fntrs = run_frac(cands)
    ures = dict(frac={}, lot={}, retry={},
                cand_stockdays=cand_sd, tradable_stockdays=trad_sd,
                elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
                frac_trades_med=float(np.median(fntrs)))
    for ci, cost in enumerate(COSTS):
        cs = curve_stats(fcurves[:, :, ci], uname)
        ures["frac"][str(cost)] = cs
        ok = abs(cs["med"] - ANCHOR[uname][ci]) < 0.00015
        log(f"FRAC {uname} cost={cost} med={cs['med']:.4f} p10={cs['p10']:.4f} p90={cs['p90']:.4f} "
            f"mdd_med={cs['mdd_med']:.4f} anchor2492={ANCHOR[uname][ci]:.4f} repro={'OK' if ok else 'FAIL'} "
            f"trades_med={np.median(fntrs):.0f}")
        assert ok, f"2492 reproduction FAIL {uname} {cost}"
    # 整手主模型
    for capital in CAPITALS:
        for cost in COSTS:
            cur, st = run_lot(cands, capital, cost, retry=False)
            cs = curve_stats(cur, uname)
            fmed = ures["frac"][str(cost)]["med"]
            paired = np.array(cs["fin"])/np.array(ures["frac"][str(cost)]["fin"])-1
            cs.update(capital=capital, cost=cost,
                      loss_vs_frac_med_pct=float((cs["med"]/fmed-1)*100),
                      paired_loss_med_pct=float(np.median(paired)*100),
                      paired_loss_p10_pct=float(np.percentile(paired, 10)*100),
                      paired_loss_p90_pct=float(np.percentile(paired, 90)*100),
                      n_opp_med=float(np.median([x["n_opp"] for x in st])),
                      n_zero_med=float(np.median([x["n_zero"] for x in st])),
                      zero_frac_med=float(np.median([x["n_zero"]/x["n_opp"] if x["n_opp"] else 0 for x in st])),
                      util_mean_med=float(np.median([x["util_mean"] for x in st])),
                      util_med_med=float(np.median([x["util_med"] for x in st])),
                      daily_inv_frac_med=float(np.median([x["daily_inv_frac_mean"] for x in st])),
                      px_med_med=float(np.median([x["px_med"] for x in st])),
                      slot_entry_med_med=float(np.median([x["slot_entry_med"] for x in st])))
            ures["lot"][f"{capital}_{cost}"] = cs
            log(f"LOT {uname} capital={capital} cost={cost} med={cs['med']:.4f} p10={cs['p10']:.4f} "
                f"p90={cs['p90']:.4f} mdd_med={cs['mdd_med']:.4f} mdd_worst={cs['mdd_worst']:.4f} "
                f"loss_vs_frac_med={cs['loss_vs_frac_med_pct']:+.2f}% paired_loss_med={cs['paired_loss_med_pct']:+.2f}% "
                f"paired_p10={cs['paired_loss_p10_pct']:+.2f}% paired_p90={cs['paired_loss_p90_pct']:+.2f}% "
                f"n_opp_med={cs['n_opp_med']:.0f} n_zero_med={cs['n_zero_med']:.0f} zero_frac={cs['zero_frac_med']:.4f} "
                f"util_mean={cs['util_mean_med']:.4f} util_med={cs['util_med_med']:.4f} "
                f"daily_inv_frac={cs['daily_inv_frac_med']:.4f} px_med={cs['px_med_med']:.2f} "
                f"slot_entry_med={cs['slot_entry_med_med']:.0f} "
                f"seg21-23={cs['segs'][0]:.4f} seg24-26={cs['segs'][1]:.4f} "
                f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(cs["yrs"])) +
                f" wk_t_vs0_med={cs['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={cs['wk_t_vsEQW_med']:.3f}")
    # 次日重试敏感性 (0.5%)
    for capital in CAPITALS:
        cur, st = run_lot(cands, capital, 0.005, retry=True)
        cs = curve_stats(cur, uname)
        fmed = ures["frac"]["0.005"]["med"]
        cs.update(capital=capital, cost=0.005,
                  loss_vs_frac_med_pct=float((cs["med"]/fmed-1)*100),
                  n_opp_med=float(np.median([x["n_opp"] for x in st])),
                  n_zero_med=float(np.median([x["n_zero"] for x in st])),
                  zero_frac_med=float(np.median([x["n_zero"]/x["n_opp"] if x["n_opp"] else 0 for x in st])),
                  util_mean_med=float(np.median([x["util_mean"] for x in st])),
                  daily_inv_frac_med=float(np.median([x["daily_inv_frac_mean"] for x in st])))
        ures["retry"][str(capital)] = cs
        log(f"RETRY {uname} capital={capital} cost=0.005 med={cs['med']:.4f} p10={cs['p10']:.4f} "
            f"p90={cs['p90']:.4f} mdd_med={cs['mdd_med']:.4f} loss_vs_frac_med={cs['loss_vs_frac_med_pct']:+.2f}% "
            f"n_opp_med={cs['n_opp_med']:.0f} n_zero_med={cs['n_zero_med']:.0f} zero_frac={cs['zero_frac_med']:.4f} "
            f"util_mean={cs['util_mean_med']:.4f} daily_inv_frac={cs['daily_inv_frac_med']:.4f}")
    results["univ"][uname] = ures

log("NOTE 只标注可执行性不升级/撤销2492带选择偏差注记结论; 五线不重判 (随机/bootstrap整手版未跑, 见2492); 正式过线=0; 滚动样本外未核实")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
