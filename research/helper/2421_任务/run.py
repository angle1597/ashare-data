#!/usr/bin/env python3
"""2421 冷门八槽方差等效与回撤关系: 2416相关结构下八槽 vs 单槽/四槽子集
终值与回撤, 量化分散实际买到的回撤削减 (全/奇/偶)。

冻结口径 (2394/2410/2416/2418 冷门62 canonical 八槽, 不改规则/不扫阈值/不换分半):
  主板前缀600/601/603/605/000/001/002/003含退市, 逐日真实isST剔除;
  elig限(半)宇宙; 候选 r20分位>0.6 且 amt_raw分位<=0.2 且 off60分位<=0.2;
  大盘门above[s]开才 t=s+1开盘入场 (开盘涨幅<9.5%可成交, rng((seed,t))抽);
  8槽各1/8不重复持有, 持10日t+10收盘卖 (跌停封死/停牌顺延), T+1可执行,
  seeds0..29, 成本0.25/0.5/1%三档并行 (主判0.5%)。
验收: 八槽三档终值中位 assert 复现2410/2416 (全3.5119/2.8759/1.9273,
  奇2.1297/1.8033/1.2971, 偶2.5594/2.2007/1.6375), 随机八槽@0.5%
  (全1.0585/奇0.8757/偶0.9612) assert; 子集k=8曲线与组合曲线逐点对账。

预注册子集 (事前写定, 不选最优子集): 单槽=槽0, 四槽=槽0-3, 八槽=槽0-7。
  子集净值 = mean(子集内槽净值)*8 (每槽初始1/8, 故子集初始=1, 全仓压在
  子集上, 槽内闲置现金如实保留)。同一种子同一候选流的会计切片: 子集内
  每槽的入场/离场/持仓与八槽运行逐笔相同, 不重跑独立1槽/4槽引擎 (独立
  引擎的空槽时点与候选排除集不同, 不是同一批赌注的分散对照)。
  已知切片特性 (如实报告不修正): 引擎按槽号顺序填空槽, 候选稀缺日低号槽
  优先入场, 故槽0/槽0-3利用率系统性高于平均槽; 报子集平均在仓占比与
  子集内笔数中位量化之。附带防挑拣对照 (不作主判、不据此换子集):
  互补四槽=槽4-7, 全部8个单槽池化分布 (30种子x8=240条)。
对照: 随机mask同(半)宇宙elig同门同八槽, 同子集口径; 等权只作终值锚。
方差等效 (接2416): 逐种子算槽日log收益28对相关均值rho_bar, 理论等波动
  等相关下 sd_k/sd_1 = sqrt((1+(k-1)rho)/k), 有效赌注 k/(1+(k-1)rho);
  与实际子集日波动比 (逐种子配对) 对照。回撤削减逐种子配对:
  mdd差 (子集mdd - 对照mdd, 正=更浅), 报中位/p10/p90与更浅种子占比;
  终值比逐种子配对同报。另报终值<1占比、mdd<-50%占比 (尾部)。
判读 (事前): 八槽vs单槽 mdd中位差 >=10pp大 / 5-10pp中 / <5pp小;
  八槽vs四槽 >=5pp大 / 2-5pp中 / <2pp小; 实际波动比与理论值差<=0.05
  视为方差等效公式贴合。只描述分散买到什么, 不称过线、不改规则。
试验数: 3宇宙x2maskx30种子x3成本x3子集 (同路径切片); 参数搜索=0,
  阈值扫描=0, 子集选择=预注册1种, 分半方式=1。纸面回测, 不动真钱。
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
log("DEF subsets_preregistered k1=slot0 k4=slots0-3 k8=slots0-7 nav=mean(slot_nav)*8 "
    "same_seed_same_candidates accounting_slice_not_standalone_engine no_best_subset")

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

# ---------- 子集与配对统计 ----------
dts = days[s0:e0+1]
wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS = list(wk.groupby(wk).indices.values()); NW = len(GROUPS)
SUBSETS = [(1, [0]), (4, [0, 1, 2, 3]), (8, list(range(8)))]
IU = np.triu_indices(8, 1)

def subset_curves(slot_eq, slots):
    """slot_eq: seeds x days x 8 x costs -> seeds x days x costs, 初始=1。"""
    return slot_eq[:, :, slots, :].mean(axis=2) * 8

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

def mdds(cur):
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    return (ext/np.maximum.accumulate(ext, 1)-1).min(1)

def daily_vol(cur):
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    return np.diff(np.log(ext), axis=1).std(axis=1, ddof=1)

def curve_rec(cur, rcur, uname):
    """cur/rcur: seeds x days (单成本)。P2口径汇总。"""
    fin, rfin = cur[:, -1], rcur[:, -1]
    mdd = mdds(cur); vol = daily_vol(cur)
    w = weekly(cur); wr = weekly(rcur)
    w_eqw = weekly(EQW[uname]["curve"][None, :])[0]
    segs, yrs_out = seg_year(cur)
    return dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                p90=float(np.percentile(fin, 90)),
                frac_lt1=float((fin < 1).mean()),
                mdd_med=float(np.median(mdd)), mdd_p10=float(np.percentile(mdd, 10)),
                mdd_p90=float(np.percentile(mdd, 90)), mdd_worst=float(mdd.min()),
                frac_mdd_lt50=float((mdd < -0.5).mean()),
                vol_med=float(np.median(vol)),
                segs=segs, yrs=yrs_out,
                wk_t_vs0_med=float(np.median([stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))])),
                wk_t_vsEQW_med=float(np.median([stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))])),
                eqw_terminal=EQW[uname]["terminal"],
                diff_vs_eqw=float(np.median(fin)-EQW[uname]["terminal"]),
                rand_med=float(np.median(rfin)), rand_p10=float(np.percentile(rfin, 10)),
                rand_p90=float(np.percentile(rfin, 90)),
                rand_inc=float(np.median(fin)-np.median(rfin)),
                wk_t_vsRAND_med=float(np.median([stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))])))

def rho_bar_per_seed(slot_eq_ci):
    """slot_eq_ci: seeds x days x 8 (单成本) -> 逐种子28对相关均值。"""
    out = []
    for k in range(len(slot_eq_ci)):
        ext = np.vstack([np.full(8, 1/8), slot_eq_ci[k]])
        lr = np.diff(np.log(ext), axis=0)
        out.append(float(np.corrcoef(lr, rowvar=False)[IU].mean()))
    return np.array(out)

EXPECT = {"full": [3.5119, 2.8759, 1.9273], "odd": [2.1297, 1.8033, 1.2971],
          "even": [2.5594, 2.2007, 1.6375]}
EXPECT_RAND05 = {"full": 1.0585, "odd": 0.8757, "even": 0.9612}
results = dict(task="2421 冷门八槽方差等效与回撤关系 (单槽=槽0/四槽=槽0-3预注册子集)",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0]),
               costs=list(COSTS), nweeks=NW,
               subsets={"k1": [0], "k4": [0, 1, 2, 3], "k8": list(range(8))},
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"],
                            years={str(y): EQW[u]["years"][y] for y in EQW[u]["years"]})
                    for u, _ in UNIV},
               rolling_oos="未核实（本项未做）", univ={})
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
    err = float(np.abs(slot_eq.sum(axis=2)-curves).max())
    assert err < 1e-12, f"slot sum err {err}"
    subs = {k: subset_curves(slot_eq, sl) for k, sl in SUBSETS}
    rsubs = {k: subset_curves(rslot_eq, sl) for k, sl in SUBSETS}
    err8 = float(np.abs(subs[8]-curves).max()); rerr8 = float(np.abs(rsubs[8]-rcurves).max())
    assert err8 < 1e-12 and rerr8 < 1e-12
    log(f"SELECTED COLD62 {uname} trades_med={np.median([x['ntr'] for x in st]):.0f} "
        f"trades_range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
        f"rand_trades_med={np.median([x['ntr'] for x in rst]):.0f} "
        f"slot_sum_err={err:.2e} k8_recon_err={err8:.2e}/{rerr8:.2e}")
    entry = dict(subsets={}, rand_subsets={}, paired={}, rand_paired={}, aux={})
    for ci, c in enumerate(COSTS):
        rec8 = curve_rec(subs[8][:, :, ci], rsubs[8][:, :, ci], uname)
        assert round(rec8["med"], 4) == EXPECT[uname][ci], f"acceptance {uname} cost={c}"
        if c == 0.005:
            assert round(rec8["rand_med"], 4) == EXPECT_RAND05[uname]
    log(f"ACCEPTANCE {uname} k8 terminals+rand05 reproduced 2410/2416 OK")
    for label, S, RS, stats_l, inv in (("subsets", subs, rsubs, st, invested),
                                       ("rand_subsets", rsubs, subs, rst, rinvested)):
        mlabel = "cold" if label == "subsets" else "rand"
        for k, slots in SUBSETS:
            entry[label][f"k{k}"] = {}
            avg_inv = float(np.median(inv[:, :, slots].mean(axis=(1, 2))))
            frac_any = float(np.median((inv[:, :, slots].sum(axis=2) > 0).mean(axis=1)))
            ntr_sub = float(np.median([sum(1 for x in s_["trades"] if x["slot"] in slots)
                                       for s_ in stats_l]))
            for ci, c in enumerate(COSTS):
                rec = curve_rec(S[k][:, :, ci], RS[k][:, :, ci], uname)
                rec.update(avg_invested_share=avg_inv, frac_days_any=frac_any,
                           trades_in_subset_med=ntr_sub)
                entry[label][f"k{k}"][str(c)] = rec
                log(f"SUBSET {uname} {mlabel} k={k} cost={c} med={rec['med']:.4f} "
                    f"p10={rec['p10']:.4f} p90={rec['p90']:.4f} frac_lt1={rec['frac_lt1']:.4f} "
                    f"mdd_med={rec['mdd_med']:.4f} mdd_p10={rec['mdd_p10']:.4f} "
                    f"mdd_p90={rec['mdd_p90']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
                    f"frac_mdd_lt50={rec['frac_mdd_lt50']:.4f} vol_med={rec['vol_med']:.5f} "
                    f"seg21-23={rec['segs'][0]:.4f} seg24-26={rec['segs'][1]:.4f} "
                    f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(rec['yrs'])) +
                    f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
                    f"eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} "
                    f"rand_med={rec['rand_med']:.4f} rand_p10={rec['rand_p10']:.4f} "
                    f"rand_p90={rec['rand_p90']:.4f} rand_inc={rec['rand_inc']:+.4f} "
                    f"wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f} "
                    f"avg_invested_share={avg_inv:.4f} frac_days_any={frac_any:.4f} "
                    f"trades_in_subset_med={ntr_sub:.0f}")
    # 逐种子配对: 分散买到什么 + 方差等效理论对照
    for label, S, seq in (("paired", subs, slot_eq), ("rand_paired", rsubs, rslot_eq)):
        mlabel = "cold" if label == "paired" else "rand"
        for ci, c in enumerate(COSTS):
            rho = rho_bar_per_seed(seq[:, :, :, ci])
            eff = {k: k/(1+(k-1)*rho) for k in (1, 4, 8)}
            log(f"RHO {uname} {mlabel} cost={c} rho_bar_med={np.median(rho):.4f} "
                f"rho_bar_p10={np.percentile(rho,10):.4f} rho_bar_p90={np.percentile(rho,90):.4f} "
                f"eff_bets_k4_med={np.median(eff[4]):.4f} eff_bets_k8_med={np.median(eff[8]):.4f}")
            entry[label][str(c)] = dict(rho_bar_med=float(np.median(rho)),
                                        eff_bets_k4_med=float(np.median(eff[4])),
                                        eff_bets_k8_med=float(np.median(eff[8])), pairs={})
            for ka, kb in [(4, 1), (8, 1), (8, 4)]:
                ca, cb = S[ka][:, :, ci], S[kb][:, :, ci]
                tratio = ca[:, -1]/cb[:, -1]
                mdd_diff = mdds(ca)-mdds(cb)
                vratio = daily_vol(ca)/daily_vol(cb)
                theory = np.sqrt((1+(ka-1)*rho)/ka)/np.sqrt((1+(kb-1)*rho)/kb)
                rec = dict(term_ratio_med=float(np.median(tratio)),
                           term_ratio_p10=float(np.percentile(tratio, 10)),
                           term_ratio_p90=float(np.percentile(tratio, 90)),
                           frac_term_higher=float((tratio > 1).mean()),
                           mdd_diff_med=float(np.median(mdd_diff)),
                           mdd_diff_p10=float(np.percentile(mdd_diff, 10)),
                           mdd_diff_p90=float(np.percentile(mdd_diff, 90)),
                           frac_mdd_shallower=float((mdd_diff > 0).mean()),
                           vol_ratio_med=float(np.median(vratio)),
                           vol_ratio_p10=float(np.percentile(vratio, 10)),
                           vol_ratio_p90=float(np.percentile(vratio, 90)),
                           theory_vol_ratio_med=float(np.median(theory)),
                           vol_ratio_minus_theory_med=float(np.median(vratio-theory)))
                entry[label][str(c)]["pairs"][f"k{ka}_vs_k{kb}"] = rec
                log(f"PAIR {uname} {mlabel} cost={c} k{ka}_vs_k{kb} "
                    f"term_ratio_med={rec['term_ratio_med']:.4f} "
                    f"term_ratio_p10={rec['term_ratio_p10']:.4f} term_ratio_p90={rec['term_ratio_p90']:.4f} "
                    f"frac_term_higher={rec['frac_term_higher']:.4f} "
                    f"mdd_diff_med={rec['mdd_diff_med']:+.4f} mdd_diff_p10={rec['mdd_diff_p10']:+.4f} "
                    f"mdd_diff_p90={rec['mdd_diff_p90']:+.4f} "
                    f"frac_mdd_shallower={rec['frac_mdd_shallower']:.4f} "
                    f"vol_ratio_med={rec['vol_ratio_med']:.4f} "
                    f"vol_ratio_p10={rec['vol_ratio_p10']:.4f} vol_ratio_p90={rec['vol_ratio_p90']:.4f} "
                    f"theory_vol_ratio_med={rec['theory_vol_ratio_med']:.4f} "
                    f"vol_ratio_minus_theory_med={rec['vol_ratio_minus_theory_med']:+.4f}")
    # 附带防挑拣对照: 互补四槽4-7 + 全部单槽池化 (不作主判)
    comp4 = subset_curves(slot_eq, [4, 5, 6, 7])
    for ci, c in enumerate(COSTS):
        rec = curve_rec(comp4[:, :, ci], rsubs[4][:, :, ci], uname)
        pooled = np.concatenate([subset_curves(slot_eq, [j])[:, :, ci] for j in range(8)])
        pfin, pmdd = pooled[:, -1], mdds(pooled)
        aux = dict(comp4_med=rec["med"], comp4_p10=rec["p10"], comp4_p90=rec["p90"],
                   comp4_mdd_med=rec["mdd_med"],
                   pooled_single_med=float(np.median(pfin)),
                   pooled_single_p10=float(np.percentile(pfin, 10)),
                   pooled_single_p90=float(np.percentile(pfin, 90)),
                   pooled_single_frac_lt1=float((pfin < 1).mean()),
                   pooled_single_mdd_med=float(np.median(pmdd)),
                   pooled_single_mdd_p10=float(np.percentile(pmdd, 10)),
                   pooled_single_frac_mdd_lt50=float((pmdd < -0.5).mean()))
        entry["aux"][str(c)] = aux
        log(f"AUX {uname} cold cost={c} comp4_slots4-7_med={aux['comp4_med']:.4f} "
            f"comp4_p10={aux['comp4_p10']:.4f} comp4_p90={aux['comp4_p90']:.4f} "
            f"comp4_mdd_med={aux['comp4_mdd_med']:.4f} "
            f"pooled_single_n=240 pooled_single_med={aux['pooled_single_med']:.4f} "
            f"pooled_single_p10={aux['pooled_single_p10']:.4f} "
            f"pooled_single_p90={aux['pooled_single_p90']:.4f} "
            f"pooled_single_frac_lt1={aux['pooled_single_frac_lt1']:.4f} "
            f"pooled_single_mdd_med={aux['pooled_single_mdd_med']:.4f} "
            f"pooled_single_mdd_p10={aux['pooled_single_mdd_p10']:.4f} "
            f"pooled_single_frac_mdd_lt50={aux['pooled_single_frac_mdd_lt50']:.4f}")
    results["univ"][uname] = entry

log("ROLLING_OOS 未核实（本项未做）")
log("DONE")
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2, default=float)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
