"""2459 只amt剔2025拼接奇偶五线 (2423法, 复用2455只amt曲线).
事前定义: 剔2025=净值拼接剔2025年段(不重跑模拟、不改持仓路径): 每种子每成本
全期日净值删2025段(2025首日至末日243日), 2026段按因子缩放拼接, 拼接终值=
全期终值/(曲线[last2025]/曲线[pre2025]); 随机与等权同法拼接; 跨年界持仓2025
年内盯市变化随年段剔除。五线同2394/2455定义阈值(0.5%主判, 不因期限缩短改):
①拼接终值中位>1.44 ②两段均>1(段1=2021-23不变, 段2'=2024因子x2026因子逐种子
相乘取中位) ③拼接p10>1 ④随机增量=拼接策略中位-拼接随机中位>0.2
⑤bootstrap p10>1(中位种子按拼接终值选、槽内剔离场2025年笔、保各槽笔数500次
rng20261211、终值=8槽均值、期末未平仓盯市固定乘入; 入场年剔除敏感性非主判)。
只amt=elig内amt_raw分位<=0.2单因子(2455版, 2446消融+2452单因子看过结果后挑出,
选择偏差注记不因本项消失)。判定: 奇/偶每半单独五线; 任一半<5/5加年代依赖
注记、不称剔2025后过线; 两半5/5只说维持候选带注记(不升级)。全宇宙只参照。
本项敏感性复核, 不撤销2455原口径结论、不报新过线。不换分半、不扫阈值。
引擎2455原样: 8槽各1/8持10日, s收盘->t=s+1开盘, 大盘门above[s], 候选先过滤
可成交再rng((seed,t))抽, elig限(半)宇宙分位重算, 随机mask=(半)elig同门同可成交,
30种子, 截尾累乘价P, 成本cap*=(1+r-cost), T+1可执行; 仅多记录入场/离场日。
验收assert复现2455三档终值中位/随机中位/boot_p10/等权/笔数720。
三档0.25/0.5/1%并行报拼接值, 五线只判0.5%。数据sha断言同2455。
试验数: 1变体x3宇宙x2maskx30种子x3档并行+bootstrap3x3x500; 参数搜索=0,
阈值扫描=0, 分半=1(代码末位), 剔年=2025一年。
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
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
COSTS = (0.0025, 0.005, 0.01)
UNIV = [("full", None), ("odd", 1), ("even", 0)]
dts = days[s0:e0+1]
i25 = [i for i, x in enumerate(dts) if x[:4] == "2025"]   # 2025段在净值曲线内下标
pre25, last25 = i25[0]-1, i25[-1]
keep = [i for i in range(len(dts)) if i not in set(i25)]
dts_sp = [dts[i] for i in keep]
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1} main_odd={int((main&(parity==1)).sum())} "
    f"main_even={int((main&(parity==0)).sum())}")
log(f"SPLICE drop2025 segment={dts[i25[0]]}..{dts[last25]} ndays={len(i25)} "
    f"pre_day={dts[pre25]} spliced_ndays={len(keep)} spliced_range={dts_sp[0]}..{dts_sp[-1]}")
log("METHOD nav_splice_drop2025 terminal=full/(curve[last2025]/curve[pre2025]) "
    "rand_eqw_same_splice seg2prime=2024factor*2026factor boot=median_seed_by_spliced_"
    "slot_resample_excl_exit2025 rng20261211x500")
log("FIVE_LINES cost=0.5% med>1.44 seg1>1&seg2prime>1 p10>1 rand_inc>0.2 boot_p10>1 "
    "(2455 thresholds unchanged)")
log("TRIALS 3univx2maskx30seedsx3costs_parallel bootstrap=3univx3x500 param_search=0 "
    "threshold_scan=0 split=code_last_digit_only drop_year=2025_only")

def pmask(par):
    return np.ones(N, bool) if par is None else (parity == par)

def splice(cur):
    """cur: (..., ndays) 全期曲线 -> 剔2025拼接曲线 (末轴)。"""
    cur = np.asarray(cur, float)
    fac = cur[..., last25] / cur[..., pre25]
    out = cur[..., keep].copy()
    tail = [j for j, i in enumerate(keep) if i > last25]
    out[..., tail] = out[..., tail] / fac[..., None]
    return out

# 等权 (全/半) + 大盘门 (全市场, 原定义)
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
    esp = splice(ec[None, :])[0]
    ey = {}
    for y in range(2021, 2027):
        idx = [i for i in range(s0, e0+1) if yrs[i] == y]
        ey[y] = float(np.prod(1+mr[idx[0]:idx[-1]+1]))
    EQW[uname] = dict(curve=ec, spliced=esp, terminal=float(ec[-1]),
                      spliced_terminal=float(esp[-1]), years=ey)
    log(f"EQW {uname} terminal={ec[-1]:.4f} spliced_terminal={esp[-1]:.4f} "
        f"factor2025={ey[2025]:.4f} years=" + " ".join(f"{y}={ey[y]:.4f}" for y in ey))

# ---------- 冷门池 (2394引擎原样) ----------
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
    """2394引擎原样 + 记录每笔入场/离场日 (bootstrap剔2025用, 不改抽样记账)。"""
    nc = len(COSTS); curves = []; stats_l = []
    ci05 = COSTS.index(0.005)
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K
        exd = [0]*K; ent_day = [0]*K
        eq = np.zeros((e0-s0+1, nc)); ntr = 0
        slot_tr = [[] for _ in range(K)]   # (entry_t, exit_t, factor@0.5%)
        for t in range(s0, e0+1):
            if t < e0 and cands_[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands_[t] if int(i) not in held]
                    rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                    for j, i in zip(free, cl):
                        hold[j] = i; exd[j] = t+Hd; ent_day[j] = t
                        ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                    r = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r-np.array(COSTS)); ntr += 1; hold[j] = -1
                    slot_tr[j].append((ent_day[j], t, 1+r-COSTS[ci05]))
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-s0] = v.sum(0)
        open_mark = [float(P[e0, hold[j]]/ent_adj[j]) if hold[j] >= 0 else 1.0
                     for j in range(K)]
        curves.append(eq)
        stats_l.append(dict(ntr=ntr, slot_tr=slot_tr, open_mark=open_mark,
                            n_open=int(sum(1 for j in range(K) if hold[j] >= 0))))
    return np.array(curves), stats_l

def boot_from_factors(slot_facs, open_mark):
    rng = np.random.default_rng(20261211)
    slot_terms = []
    for j, fac in enumerate(slot_facs):
        fac = np.array(fac)
        if len(fac) == 0:
            slot_terms.append(np.full(500, open_mark[j])); continue
        idx = rng.integers(0, len(fac), size=(500, len(fac)))
        slot_terms.append(np.prod(fac[idx], axis=1)*open_mark[j])
    boot = np.mean(np.array(slot_terms), axis=0)
    return float(np.percentile(boot, 10)), float(np.median(boot))

def boot_baseline(curves05, stats_l):
    terms = curves05[:, -1]
    mi = int(np.argsort(terms)[len(terms)//2]); mrun = stats_l[mi]
    facs = [[f for (_, _, f) in tr] for tr in mrun["slot_tr"]]
    p10, med = boot_from_factors(facs, mrun["open_mark"])
    return p10, med, mi, mrun

def boot_spliced(spliced05, stats_l, excl="exit"):
    terms = spliced05[:, -1]
    mi = int(np.argsort(terms)[len(terms)//2]); mrun = stats_l[mi]
    pos = 1 if excl == "exit" else 0
    facs, n_excl, n_keep = [], 0, 0
    for tr in mrun["slot_tr"]:
        kept = [f for tup in tr if yrs[tup[pos]] != 2025 for f in [tup[2]]]
        facs.append(kept); n_keep += len(kept); n_excl += len(tr)-len(kept)
    p10, med = boot_from_factors(facs, mrun["open_mark"])
    return p10, med, mi, mrun, n_keep, n_excl

# ---------- 统计 ----------
def wk_groups(dates):
    wk = pd.Series(dates).str[:4] + "-" + pd.Series(pd.to_datetime(dates)).dt.isocalendar().week.astype(str).str.zfill(2)
    return list(wk.groupby(wk).indices.values())
G_FULL = wk_groups(dts); G_SP = wk_groups(dts_sp)
def weekly(curves, groups):
    ext = np.hstack([np.ones((len(curves), 1)), curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in groups]
                     for k in range(len(curves))])

def seg_year(cur, dates, spliced=False):
    """段1=2021-23; 段2=2024-26 (拼接时2025不在dates内, 段比自动=2024x2026因子)。"""
    segs, yrs_out = [], {}
    for y0, y1 in [(2021, 2023), (2024, 2026)]:
        idx = [i for i, x in enumerate(dates) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        segs.append(float(np.median(cur[:, idx[-1]]/base)))
    for y in range(2021, 2027):
        if spliced and y == 2025: continue
        idx = [i for i, x in enumerate(dates) if int(x[:4]) == y]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        yrs_out[y] = float(np.median(cur[:, idx[-1]]/base))
    return segs, yrs_out

def summarize(cur, rcur, eqw_cur, dates, groups, spliced=False):
    fin, rfin = cur[:, -1], rcur[:, -1]
    ext = np.hstack([np.ones((len(cur), 1)), cur])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    w = weekly(cur, groups); wr = weekly(rcur, groups)
    we = weekly(eqw_cur[None, :], groups)[0]
    t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
    te = [stats.ttest_rel(w[k], we).statistic for k in range(len(cur))]
    tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))]
    segs, yrs_out = seg_year(cur, dates, spliced)
    return dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                p90=float(np.percentile(fin, 90)),
                mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                segs=segs, yrs={str(y): v for y, v in yrs_out.items()},
                wk_t_vs0_med=float(np.median(t0)),
                wk_t_vsEQW_med=float(np.median(te)),
                wk_t_vsEQW_p10=float(np.percentile(te, 10)),
                wk_t_vsEQW_p90=float(np.percentile(te, 90)),
                eqw_terminal=float(eqw_cur[-1]),
                diff_vs_eqw=float(np.median(fin)-eqw_cur[-1]),
                ratio_vs_eqw=float(np.median(fin)/eqw_cur[-1]),
                rand_med=float(np.median(rfin)),
                rand_p10=float(np.percentile(rfin, 10)),
                rand_p90=float(np.percentile(rfin, 90)),
                rand_inc=float(np.median(fin)-np.median(rfin)),
                wk_t_vsRAND_med=float(np.median(tr)))

# 2455只amt基线验收值 (report.md逐数)
BASE = {
 "full": dict(med=[2.0533, 1.6415, 1.0473], rand=[1.3254, 1.0585, 0.6739],
              boot=1.3964, eqw=1.3631, trades=720),
 "odd":  dict(med=[2.2048, 1.7629, 1.1252], rand=[1.0965, 0.8757, 0.5577],
              boot=1.4222, eqw=1.3569, trades=720),
 "even": dict(med=[2.3340, 1.8667, 1.1919], rand=[1.2041, 0.9612, 0.6114],
              boot=1.5263, eqw=1.3691, trades=720),
}

results = dict(task="2459 只amt剔2025拼接奇偶五线 (2423法, 复用2455只amt曲线)",
               splice=dict(segment=f"{dts[i25[0]]}..{dts[last25]}", ndays=len(i25),
                           spliced_ndays=len(keep), nweeks_full=len(G_FULL),
                           nweeks_spliced=len(G_SP)),
               costs=list(COSTS), universes={},
               rolling_oos="未核实（本项未做滚动样本外）")
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    mask = elig & (pct_within(amt_raw, elig) <= 0.2)  # only_amt (2455)
    log(f"FUNNEL {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} "
        f"cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
        f"gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={int(sum((mask[s] & tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    curves, st = run_cold(cands_by_entry(mask))
    rcurves, rst = run_cold(cands_by_entry(elig))
    by = {c: curves[:, :, i] for i, c in enumerate(COSTS)}
    rby = {c: rcurves[:, :, i] for i, c in enumerate(COSTS)}
    sp = {c: splice(by[c]) for c in COSTS}
    rsp = {c: splice(rby[c]) for c in COSTS}
    trades_med = float(np.median([x["ntr"] for x in st]))
    log(f"SELECTED {uname} trades_med={trades_med:.0f} "
        f"trades_range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
        f"rand_trades_med={np.median([x['ntr'] for x in rst]):.0f} nweeks_full={len(G_FULL)} "
        f"nweeks_spliced={len(G_SP)}")
    rec = dict(trades_med=trades_med,
               trades_min=int(min(x["ntr"] for x in st)),
               trades_max=int(max(x["ntr"] for x in st)),
               rand_trades_med=float(np.median([x["ntr"] for x in rst])),
               elig_stockdays=int(sum(elig[s].sum() for s in sig_days)),
               cand_stockdays=int(sum(mask[s].sum() for s in sig_days)),
               eqw_terminal=EQW[uname]["terminal"],
               eqw_spliced_terminal=EQW[uname]["spliced_terminal"],
               baseline={}, spliced={})
    for ci, cost in enumerate(COSTS):
        b = summarize(by[cost], rby[cost], EQW[uname]["curve"], dts, G_FULL)
        s_ = summarize(sp[cost], rsp[cost], EQW[uname]["spliced"], dts_sp, G_SP, spliced=True)
        # 2025段因子中位 (逐种子)
        fac25 = by[cost][:, last25]/by[cost][:, pre25]
        s_["factor2025_med"] = float(np.median(fac25))
        s_["factor2025_p10"] = float(np.percentile(fac25, 10))
        s_["factor2025_p90"] = float(np.percentile(fac25, 90))
        rec["baseline"][str(cost)] = b; rec["spliced"][str(cost)] = s_
        log(f"BASE {uname} cost={cost} med={b['med']:.4f} p10={b['p10']:.4f} p90={b['p90']:.4f} "
            f"mdd_med={b['mdd_med']:.4f} mdd_worst={b['mdd_worst']:.4f} "
            f"seg21-23={b['segs'][0]:.4f} seg24-26={b['segs'][1]:.4f} "
            f"yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in b["yrs"].items()) +
            f" wk_t_vs0={b['wk_t_vs0_med']:.3f} wk_t_vsEQW={b['wk_t_vsEQW_med']:.3f} "
            f"({b['wk_t_vsEQW_p10']:.3f}/{b['wk_t_vsEQW_p90']:.3f}) eqw={b['eqw_terminal']:.4f} "
            f"diff_eqw={b['diff_vs_eqw']:+.4f} ratio_eqw={b['ratio_vs_eqw']:.4f} "
            f"rand_med={b['rand_med']:.4f} rand_inc={b['rand_inc']:+.4f} "
            f"wk_t_vsRAND={b['wk_t_vsRAND_med']:.3f}")
        log(f"SPLICED {uname} cost={cost} med={s_['med']:.4f} p10={s_['p10']:.4f} p90={s_['p90']:.4f} "
            f"mdd_med={s_['mdd_med']:.4f} mdd_worst={s_['mdd_worst']:.4f} "
            f"seg21-23={s_['segs'][0]:.4f} seg24+26prime={s_['segs'][1]:.4f} "
            f"yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in s_["yrs"].items()) +
            f" factor2025_med={s_['factor2025_med']:.4f} "
            f"({s_['factor2025_p10']:.4f}/{s_['factor2025_p90']:.4f}) "
            f"wk_t_vs0={s_['wk_t_vs0_med']:.3f} wk_t_vsEQW={s_['wk_t_vsEQW_med']:.3f} "
            f"({s_['wk_t_vsEQW_p10']:.3f}/{s_['wk_t_vsEQW_p90']:.3f}) "
            f"eqw_sp={s_['eqw_terminal']:.4f} diff_eqw={s_['diff_vs_eqw']:+.4f} "
            f"ratio_eqw={s_['ratio_vs_eqw']:.4f} rand_med={s_['rand_med']:.4f} "
            f"rand_p10={s_['rand_p10']:.4f} rand_p90={s_['rand_p90']:.4f} "
            f"rand_inc={s_['rand_inc']:+.4f} wk_t_vsRAND={s_['wk_t_vsRAND_med']:.3f}")
        # 验收 assert
        assert round(b["med"], 4) == BASE[uname]["med"][ci], (uname, cost, b["med"])
        assert round(b["rand_med"], 4) == BASE[uname]["rand"][ci], (uname, cost, b["rand_med"])
    assert round(EQW[uname]["terminal"], 4) == BASE[uname]["eqw"]
    assert trades_med == BASE[uname]["trades"]
    bp, bmed, bmi, bmrun = boot_baseline(by[0.005], st)
    assert round(bp, 4) == BASE[uname]["boot"], (uname, bp)
    log(f"ACCEPT {uname} med_3costs={[round(rec['baseline'][str(c)]['med'],4) for c in COSTS]} "
        f"rand_3costs={[round(rec['baseline'][str(c)]['rand_med'],4) for c in COSTS]} "
        f"boot_p10={bp:.4f} eqw={EQW[uname]['terminal']:.4f} trades_med={trades_med:.0f} "
        f"== 2455only_amt OK boot_median_seed_idx={bmi} boot_seed_trades={bmrun['ntr']} "
        f"boot_seed_open_slots={bmrun['n_open']}")
    sp_p10, sp_med, smi, smrun, n_keep, n_excl = boot_spliced(sp[0.005], st, "exit")
    se_p10, se_med, _, _, nk2, ne2 = boot_spliced(sp[0.005], st, "entry")
    log(f"BOOT {uname} baseline_p10={bp:.4f} baseline_med={bmed:.4f} | "
        f"spliced_exit_excl_p10={sp_p10:.4f} spliced_boot_med={sp_med:.4f} "
        f"median_seed_idx={smi} seed_trades={smrun['ntr']} kept={n_keep} excl_exit2025={n_excl} "
        f"open_slots={smrun['n_open']} | sensitivity_entry_excl_p10={se_p10:.4f} "
        f"kept={nk2} excl_entry2025={ne2}")
    rec.update(boot_baseline_p10=bp, boot_baseline_med=bmed, boot_baseline_seed=bmi,
               boot_spliced_p10=sp_p10, boot_spliced_med=sp_med, boot_spliced_seed=smi,
               boot_spliced_kept=n_keep, boot_spliced_excl_exit2025=n_excl,
               boot_sensitivity_entry_p10=se_p10)
    # 五线: 基线与拼接 (@0.5%)
    for tag, src, bootp in (("baseline", rec["baseline"]["0.005"], bp),
                            ("spliced", rec["spliced"]["0.005"], sp_p10)):
        lines = dict(med=src["med"] > 1.44,
                     seg=src["segs"][0] > 1 and src["segs"][1] > 1,
                     p10=src["p10"] > 1,
                     rand=src["rand_inc"] > 0.2,
                     boot=bootp > 1)
        rec[f"five_{tag}"] = lines; rec[f"five_{tag}_pass"] = int(sum(lines.values()))
        log(f"FIVE {tag} {uname} med={src['med']:.4f}(>1.44:{lines['med']}) "
            f"seg1={src['segs'][0]:.4f} seg2={src['segs'][1]:.4f}(both>1:{lines['seg']}) "
            f"p10={src['p10']:.4f}(>1:{lines['p10']}) rand_inc={src['rand_inc']:+.4f}"
            f"(>0.2:{lines['rand']}) boot_p10={bootp:.4f}(>1:{lines['boot']}) "
            f"pass={rec[f'five_{tag}_pass']}/5")
    results["universes"][uname] = rec

o = results["universes"]["odd"]["five_spliced_pass"]
e = results["universes"]["even"]["five_spliced_pass"]
if o == 5 and e == 5:
    verdict = "两半剔2025后均5/5: 维持候选, 注记判读见report (不升级)"
else:
    verdict = "任一半剔2025后<5/5: 候选标注加年代依赖降级注记, 不称剔2025后过线"
log(f"VERDICT spliced odd={o}/5 even={e}/5 full_ref="
    f"{results['universes']['full']['five_spliced_pass']}/5 {verdict}")
results["verdict"] = verdict
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
