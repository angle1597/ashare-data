#!/usr/bin/env python3
"""2481 冷门候选门开日成交额环境: 门开日候选amt水平与门关日对照(全/奇/偶), 判amt边际是否门环境代理. 只诊断.
复用2394冷门引擎(经2452/2458/2476同口径): elig内 r20分位>0.6 且 amt_raw分位<=0.2 且 off60分位<=0.2
(分位各宇宙elig内重算; amt_raw=20日均额/100, 折亿元=amt_raw/1e6), 大盘门above[s]=全主板等权水平>20日均线.
信号日s in [2020-12-31, 2026-11-26]共1430日, 门开817/门关613(脚本assert候选8289/4368/3954,
门开可成交5744/2940/2822, 基线终值中位@0.5%全2.8759/奇1.8033/偶2.2007).
事前写定诊断(不扫阈值/不选档/不改规则): 按门开/门关分层报 (a) elig与候选amt_raw水平(股票日池化中位+
日中位再取中位)、候选amt分位、候选/当日elig中位额比、候选密度(只/日、占elig比)、band1-5构成(2458等宽档);
(b) 事件收益: 次日开盘可成交者 t=s+1开盘入/t+10收盘出(跌停封死/停牌顺延, 期末e0强制), net=r-0.5%,
门关事件为假设计价(策略不交易)只作对照; 分候选整体/band1-5;
(c) amt边际x门: 池A=elig全池、池B=elig&r20>0.6&off60<=0.2(去amt条件), 各分amt分位<=0.2 vs >0.2,
报两门状态下低-高事件净均值差与差中差(DiD=门开差-门关差), 及amt分位与事件r的Spearman;
(d) 日层: 门距 lvl/ma-1 与当日elig中位额/候选中位额/候选数的Spearman.
判读事前写定: 若amt为门环境代理, 应见候选相对amt(分位/相对比)与构成随门大幅移, 且低amt优势只在门开、
门关消失/反转(DiD与门开差同量级); 若相对量近似不变且低amt差两门状态同向同量级, 则amt边际非纯门代理,
门为独立择时层. 事件重叠/同日多票, t_naive只作量级. 不报新过线, 正式过线=0. 纸面诊断不动真钱.
试验数: 基线3宇宙x30种子(3档成本并行, P2固定表对账)+随机elig 3宇宙x30种子+门分层诊断3宇宙x2门状态
x(水平/构成/band事件)+amt边际2池x2门x2组x3宇宙; 参数搜索=0 阈值扫描=0 选档=0 规则改动=0 分半=代码末位1种.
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
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log(f"PARITY odd={int((parity==1).sum())} even={int((parity==0).sum())}")
log("TRIALS baseline 3univx30seeds(3costs_parallel,P2) + rand_elig 3univx30seeds + gate_strat_diag 3univx2gate + amt_marginal 2poolsx2gatex2groupsx3univ; param_search=0 threshold_scan=0 band_select=0 rule_change=0 split=code_last_digit")
log("NOTE 只诊断门开/门关成交额环境与amt边际x门; 门关事件假设计价非策略交易; 不改规则不选档不报新过线; 正式过线=0; 纸面不动真钱")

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
    nc = len(COSTS); curves = []; stats_l = []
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
        curves.append(eq); stats_l.append(dict(ntr=ntr))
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

def summarize(name, uname, curves, rcurves):
    out = {"costs": {}}
    w_eqw = weekly(EQW[uname]["curve"][None, :])[0]
    for ci, cost in enumerate(COSTS):
        cur = curves[:, :, ci]; fin = cur[:, -1]
        ext = np.hstack([np.ones((len(cur), 1)), cur])
        mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
        w = weekly(cur)
        t0 = [stats.ttest_1samp(w[k], 0).statistic for k in range(len(cur))]
        te = [stats.ttest_rel(w[k], w_eqw).statistic for k in range(len(cur))]
        segs, yrs_out = seg_year_curve(cur)
        rcur = rcurves[:, :, ci]; rfin = rcur[:, -1]; wr = weekly(rcur)
        tr = [stats.ttest_rel(w[k], wr[k]).statistic for k in range(len(cur))]
        rec = dict(med=float(np.median(fin)), p10=float(np.percentile(fin, 10)),
                   p90=float(np.percentile(fin, 90)),
                   mdd_med=float(np.median(mdd)), mdd_worst=float(mdd.min()),
                   segs=segs, yrs=yrs_out,
                   wk_t_vs0_med=float(np.median(t0)),
                   wk_t_vsEQW_med=float(np.median(te)),
                   wk_t_vsEQW_p10=float(np.percentile(te, 10)),
                   wk_t_vsEQW_p90=float(np.percentile(te, 90)),
                   eqw_terminal=EQW[uname]["terminal"],
                   diff_vs_eqw=float(np.median(fin)-EQW[uname]["terminal"]),
                   ratio_vs_eqw=float(np.median(fin)/EQW[uname]["terminal"]),
                   rand_med=float(np.median(rfin)),
                   rand_p10=float(np.percentile(rfin, 10)),
                   rand_p90=float(np.percentile(rfin, 90)),
                   rand_inc=float(np.median(fin)-np.median(rfin)),
                   wk_t_vsRAND_med=float(np.median(tr)))
        out["costs"][str(cost)] = rec
        log(f"{name} {uname} cost={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_med={rec['mdd_med']:.4f} mdd_worst={rec['mdd_worst']:.4f} "
            f"seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs=" + ",".join(f"{2021+i}:{y:.4f}" for i, y in enumerate(yrs_out)) +
            f" wk_t_vs0_med={rec['wk_t_vs0_med']:.3f} wk_t_vsEQW_med={rec['wk_t_vsEQW_med']:.3f} "
            f"wk_t_vsEQW_p10={rec['wk_t_vsEQW_p10']:.3f} wk_t_vsEQW_p90={rec['wk_t_vsEQW_p90']:.3f} "
            f"eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} "
            f"rand_med={rec['rand_med']:.4f} rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f} "
            f"rand_inc={rec['rand_inc']:+.4f} wk_t_vsRAND_med={rec['wk_t_vsRAND_med']:.3f}")
    return out



# ---- 2481 main: gate-open vs gate-closed amount environment + amt marginal x gate ----
results = dict(task="2481 冷门候选门开日成交额环境 门开/门关候选amt水平对照 判amt边际是否门环境代理 全/奇/偶 只诊断",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0],
                          odd=int((parity == 1).sum()), even=int((parity == 0).sum())),
               costs=list(COSTS), nweeks=len(GROUPS),
               trials="baseline 3univx30seeds(3costs parallel,P2)+rand_elig 3univx30seeds+gate_strat 3univx2gate+amt_marginal 2poolsx2gatex2groupsx3univ; param_search=0 threshold_scan=0 band_select=0 rule_change=0",
               eqw={u: dict(terminal=EQW[u]["terminal"], mdd=EQW[u]["mdd"],
                            years={str(y): EQW[u]["years"][y] for y in EQW[u]["years"]})
                    for u, _ in UNIV},
               rolling_oos="未核实（本项未做滚动样本外）",
               universes={})
sig_days = list(range(s0 - 1, e0 - 1))
gate_open_days = [s for s in sig_days if above[s]]
gate_closed_days = [s for s in sig_days if not above[s]]
log(f"SIGDAYS {days[sig_days[0]]}..{days[sig_days[-1]]} n={len(sig_days)} gate_open={len(gate_open_days)} gate_closed={len(gate_closed_days)}")
assert len(sig_days) == 1430 and len(gate_open_days) == 817 and len(gate_closed_days) == 613
EXPECT = {"full": 2.8759, "odd": 1.8033, "even": 2.2007}
EXPECT_CAND = {"full": 8289, "odd": 4368, "even": 3954}
EXPECT_TRAD_OPEN = {"full": 5744, "odd": 2940, "even": 2822}
BANDS = [(0.0, 0.04), (0.04, 0.08), (0.08, 0.12), (0.12, 0.16), (0.16, 0.20)]
gate_dist = lvl / ma - 1.0

def dist(a):
    a = np.asarray(a, float); a = a[np.isfinite(a)]
    if len(a) == 0:
        return dict(n=0)
    return dict(n=int(len(a)), mean=float(a.mean()), p10=float(np.percentile(a, 10)),
                p25=float(np.percentile(a, 25)), med=float(np.median(a)),
                p75=float(np.percentile(a, 75)), p90=float(np.percentile(a, 90)),
                min=float(a.min()), max=float(a.max()))

def ev_stats(rs):
    rs = np.asarray(rs, float)
    if len(rs) == 0:
        return dict(n=0)
    net = rs - 0.005
    return dict(n=int(len(rs)), gross_mean=float(rs.mean()),
                net05_mean=float(net.mean()), net05_med=float(np.median(net)),
                net025_mean=float((rs - 0.0025).mean()), net10_mean=float((rs - 0.01).mean()),
                win05=float((net > 0).mean()), p10=float(np.percentile(net, 10)),
                p90=float(np.percentile(net, 90)), sd=float(net.std(ddof=1)),
                t_naive=float(stats.ttest_1samp(net, 0).statistic))

def event_returns(mask_, day_list, pa_=None):
    """次日开盘可成交事件: t=s+1开盘入, t+10收盘出(跌停/停牌顺延, 期末e0强制). 返回(r数组, amt分位数组)."""
    rs, pcts = [], []
    for s in day_list:
        t = s + 1
        idx = np.where(mask_[s] & tradable_entry[t])[0]
        for i in idx:
            x = t + 10
            while x < e0 and not (traded[x, i] and not dnS[x, i]):
                x += 1
            if x > e0:
                x = e0
            ent = P[t - 1, i] * O[t, i] / Cf[t - 1, i]
            rs.append(P[x, i] / ent - 1)
            if pa_ is not None:
                pcts.append(pa_[s, i])
    return np.array(rs), np.array(pcts)

for uname, par in UNIV:
    pm = pmask(par)
    elig = elig_base & pm[None, :]
    pr, pa, po = pct_within(r20, elig), pct_within(amt_raw, elig), pct_within(off60, elig)
    mask = elig & (pr > 0.6) & (pa <= 0.2) & (po <= 0.2)
    cand_sd = int(sum(mask[s].sum() for s in sig_days))
    elig_sd = int(sum(elig[s].sum() for s in sig_days))
    trad_open = int(sum((mask[s] & tradable_entry[s + 1]).sum() for s in gate_open_days))
    log(f"FUNNEL {uname} univ_main={int((main & pm).sum())} signal_days={len(sig_days)} elig_stockdays={elig_sd} "
        f"cand_stockdays={cand_sd} gate_open={len(gate_open_days)}/{len(sig_days)} tradable_gateopen={trad_open}")
    assert cand_sd == EXPECT_CAND[uname], f"cand mismatch {uname} {cand_sd}"
    assert trad_open == EXPECT_TRAD_OPEN[uname], f"trad mismatch {uname} {trad_open}"

    # daily elig median amt (for relative ratio + day layer)
    elig_med_day = {}
    for s in sig_days:
        idx = np.where(elig[s])[0]
        elig_med_day[s] = float(np.median(amt_raw[s, idx])) if len(idx) else np.nan

    gate_rec = {}
    for gname, gdays in (("open", gate_open_days), ("closed", gate_closed_days)):
        elig_amt = np.concatenate([amt_raw[s, elig[s]] for s in gdays])
        cand_amt = np.concatenate([amt_raw[s, mask[s]] for s in gdays]) if sum(mask[s].sum() for s in gdays) else np.array([])
        cand_pct = np.concatenate([pa[s, mask[s]] for s in gdays])
        cand_rel = np.concatenate([amt_raw[s, mask[s]] / elig_med_day[s] for s in gdays])
        cand_per_day = np.array([mask[s].sum() for s in gdays], float)
        elig_per_day = np.array([elig[s].sum() for s in gdays], float)
        elig_med_daily = np.array([elig_med_day[s] for s in gdays])
        cand_med_daily = np.array([np.median(amt_raw[s, mask[s]]) if mask[s].any() else np.nan for s in gdays])
        band_counts = []
        for lo, hi in BANDS:
            bm = mask & (pa > lo) & (pa <= hi)
            band_counts.append(int(sum(bm[s].sum() for s in gdays)))
        trad_n = int(sum((mask[s] & tradable_entry[s + 1]).sum() for s in gdays))
        rs_cand, _ = event_returns(mask, gdays)
        rec = dict(days=len(gdays), elig_stockdays=int(elig_per_day.sum()),
                   cand_stockdays=int(cand_per_day.sum()),
                   cand_per_day=dist(cand_per_day), elig_per_day=dist(elig_per_day),
                   cand_share_elig=float(cand_per_day.sum() / elig_per_day.sum()),
                   days_with_cand=int((cand_per_day > 0).sum()),
                   elig_amt_yi=dist(elig_amt / 1e6), cand_amt_yi=dist(cand_amt / 1e6),
                   elig_med_daily_yi=dist(elig_med_daily / 1e6),
                   cand_med_daily_yi=dist(cand_med_daily / 1e6),
                   cand_amt_pct=dist(cand_pct), cand_rel_eligmed=dist(cand_rel),
                   band_counts=band_counts,
                   band_shares=[float(c / cand_per_day.sum()) for c in band_counts],
                   tradable_next=trad_n,
                   tradable_rate=float(trad_n / cand_per_day.sum()),
                   cand_events=ev_stats(rs_cand))
        # band events within gate
        rec["band_events"] = []
        for bi, (lo, hi) in enumerate(BANDS):
            bm = mask & (pa > lo) & (pa <= hi)
            rs_b, _ = event_returns(bm, gdays)
            rec["band_events"].append(ev_stats(rs_b))
        gate_rec[gname] = rec
        ea, ca = rec["elig_amt_yi"], rec["cand_amt_yi"]
        log(f"GATE {uname} {gname} days={rec['days']} elig_sd={rec['elig_stockdays']} cand_sd={rec['cand_stockdays']} "
            f"cand/day_med={rec['cand_per_day']['med']:.1f} mean={rec['cand_per_day']['mean']:.2f} "
            f"elig/day_med={rec['elig_per_day']['med']:.0f} cand_share_elig={rec['cand_share_elig']:.5f} "
            f"days_with_cand={rec['days_with_cand']}")
        log(f"AMT {uname} {gname} elig_amt_yi med={ea['med']:.4f} mean={ea['mean']:.4f} p10={ea['p10']:.4f} p90={ea['p90']:.4f} "
            f"elig_med_daily_yi med={rec['elig_med_daily_yi']['med']:.4f} | cand_amt_yi med={ca['med']:.4f} mean={ca['mean']:.4f} "
            f"p10={ca['p10']:.4f} p90={ca['p90']:.4f} cand_med_daily_yi med={rec['cand_med_daily_yi']['med']:.4f} "
            f"cand_pct med={rec['cand_amt_pct']['med']:.4f} mean={rec['cand_amt_pct']['mean']:.4f} "
            f"cand_rel med={rec['cand_rel_eligmed']['med']:.4f} mean={rec['cand_rel_eligmed']['mean']:.4f}")
        log(f"BANDMIX {uname} {gname} counts={band_counts} shares=" +
            ",".join(f"{x:.4f}" for x in rec["band_shares"]) +
            f" tradable_next={trad_n} rate={rec['tradable_rate']:.4f}")
        ce = rec["cand_events"]
        log(f"CANDEVENT {uname} {gname} n={ce['n']} net05_mean={ce['net05_mean']:+.4f} med={ce['net05_med']:+.4f} "
            f"win={ce['win05']:.4f} t_naive={ce['t_naive']:+.3f} net025_mean={ce['net025_mean']:+.4f} net10_mean={ce['net10_mean']:+.4f}")
        for bi, be in enumerate(rec["band_events"]):
            log(f"BANDEVENT {uname} {gname} band{bi+1} n={be['n']} net05_mean={be['net05_mean']:+.4f} "
                f"med={be['net05_med']:+.4f} win={be['win05']:.4f} t_naive={be['t_naive']:+.3f}")

    o, c = gate_rec["open"], gate_rec["closed"]
    ratios = dict(
        cand_amt_med_open_closed=o["cand_amt_yi"]["med"] / c["cand_amt_yi"]["med"],
        elig_amt_med_open_closed=o["elig_amt_yi"]["med"] / c["elig_amt_yi"]["med"],
        cand_med_daily_open_closed=o["cand_med_daily_yi"]["med"] / c["cand_med_daily_yi"]["med"],
        elig_med_daily_open_closed=o["elig_med_daily_yi"]["med"] / c["elig_med_daily_yi"]["med"],
        cand_rel_med_diff=o["cand_rel_eligmed"]["med"] - c["cand_rel_eligmed"]["med"],
        cand_pct_med_diff=o["cand_amt_pct"]["med"] - c["cand_amt_pct"]["med"],
        cand_per_day_mean_ratio=o["cand_per_day"]["mean"] / c["cand_per_day"]["mean"],
        cand_share_elig_ratio=o["cand_share_elig"] / c["cand_share_elig"],
        cand_event_net05_diff=o["cand_events"]["net05_mean"] - c["cand_events"]["net05_mean"],
        band_share_max_absdiff=float(max(abs(a - b) for a, b in zip(o["band_shares"], c["band_shares"]))))
    log(f"GATERATIO {uname} cand_amt_med_o/c={ratios['cand_amt_med_open_closed']:.4f} elig_amt_med_o/c={ratios['elig_amt_med_open_closed']:.4f} "
        f"cand_med_daily_o/c={ratios['cand_med_daily_open_closed']:.4f} elig_med_daily_o/c={ratios['elig_med_daily_open_closed']:.4f} "
        f"cand_rel_med_diff={ratios['cand_rel_med_diff']:+.4f} cand_pct_med_diff={ratios['cand_pct_med_diff']:+.4f} "
        f"cand_per_day_mean_o/c={ratios['cand_per_day_mean_ratio']:.4f} cand_share_o/c={ratios['cand_share_elig_ratio']:.4f} "
        f"cand_event_net05_o-c={ratios['cand_event_net05_diff']:+.4f} band_share_max_absdiff={ratios['band_share_max_absdiff']:.4f}")

    # amt marginal x gate: pool A elig-wide, pool B r20/off60-conditioned
    pools = {"A_elig": elig, "B_r20off60": elig & (pr > 0.6) & (po <= 0.2)}
    marginal = {}
    for pname, pool in pools.items():
        low = pool & (pa <= 0.2); high = pool & (pa > 0.2)
        prec = {}
        for gname, gdays in (("open", gate_open_days), ("closed", gate_closed_days)):
            rs_lo, pct_lo = event_returns(low, gdays, pa)
            rs_hi, pct_hi = event_returns(high, gdays, pa)
            rs_all = np.concatenate([rs_lo, rs_hi]); pct_all = np.concatenate([pct_lo, pct_hi])
            rho = float(stats.spearmanr(pct_all, rs_all).statistic) if len(rs_all) > 2 else None
            elo, ehi = ev_stats(rs_lo), ev_stats(rs_hi)
            prec[gname] = dict(low=elo, high=ehi,
                               low_minus_high_net05=elo["net05_mean"] - ehi["net05_mean"],
                               low_minus_high_med=elo["net05_med"] - ehi["net05_med"],
                               spearman_pct_r=rho)
            log(f"MARGINAL {uname} {pname} {gname} low_n={elo['n']} low_net05={elo['net05_mean']:+.4f} "
                f"high_n={ehi['n']} high_net05={ehi['net05_mean']:+.4f} "
                f"low-high={prec[gname]['low_minus_high_net05']:+.4f} low-high_med={prec[gname]['low_minus_high_med']:+.4f} "
                f"spearman_pct_r={rho:+.4f}")
        prec["did"] = prec["open"]["low_minus_high_net05"] - prec["closed"]["low_minus_high_net05"]
        log(f"MARGINAL_DID {uname} {pname} open_low-high={prec['open']['low_minus_high_net05']:+.4f} "
            f"closed_low-high={prec['closed']['low_minus_high_net05']:+.4f} DiD={prec['did']:+.4f}")
        marginal[pname] = prec

    # day layer: gate distance vs daily amounts / cand count
    gd = np.array([gate_dist[s] for s in sig_days])
    elig_med_all = np.array([elig_med_day[s] for s in sig_days])
    cand_med_all = np.array([np.median(amt_raw[s, mask[s]]) if mask[s].any() else np.nan for s in sig_days])
    cand_cnt_all = np.array([mask[s].sum() for s in sig_days], float)
    day_layer = {}
    for nm, arr in (("elig_med_amt", elig_med_all), ("cand_med_amt", cand_med_all), ("cand_count", cand_cnt_all)):
        ok = np.isfinite(arr)
        rho = float(stats.spearmanr(gd[ok], arr[ok]).statistic)
        day_layer[nm] = dict(spearman_gate_dist=rho, n=int(ok.sum()))
        log(f"DAYLAYER {uname} spearman(gate_dist,{nm})={rho:+.4f} n={int(ok.sum())}")

    # yearly gate share + cand amt med by gate (context)
    yearly = {}
    for y in range(2021, 2027):
        yd = [s for s in sig_days if yrs[s] == y]
        yo = [s for s in yd if above[s]]; yc = [s for s in yd if not above[s]]
        def _med(gdays):
            v = np.concatenate([amt_raw[s, mask[s]] for s in gdays]) if gdays and sum(mask[s].sum() for s in gdays) else np.array([])
            return float(np.median(v) / 1e6) if len(v) else None
        yearly[str(y)] = dict(days=len(yd), open_days=len(yo),
                              cand_open=int(sum(mask[s].sum() for s in yo)),
                              cand_closed=int(sum(mask[s].sum() for s in yc)),
                              cand_amt_med_open_yi=_med(yo), cand_amt_med_closed_yi=_med(yc))
        log(f"YEAR {uname} {y} days={len(yd)} open={len(yo)} cand_open={yearly[str(y)]['cand_open']} "
            f"cand_closed={yearly[str(y)]['cand_closed']} cand_amt_med_open_yi={yearly[str(y)]['cand_amt_med_open_yi']} "
            f"cand_amt_med_closed_yi={yearly[str(y)]['cand_amt_med_closed_yi']}")

    # baseline engine (P2 anchor, assert) + random elig control
    rcurves, rst = run_cold(cands_by_entry(elig))
    curves, st = run_cold(cands_by_entry(mask))
    log(f"SELECTED baseline {uname} trades_med={np.median([x['ntr'] for x in st]):.0f} "
        f"trades_range={min(x['ntr'] for x in st)}..{max(x['ntr'] for x in st)} "
        f"rand_trades_med={np.median([x['ntr'] for x in rst]):.0f}")
    res = summarize("baseline", uname, curves, rcurves)
    med05 = res["costs"]["0.005"]["med"]
    log(f"BASELINE_ASSERT {uname} med05={med05:.4f} expect={EXPECT[uname]:.4f}")
    assert round(med05, 4) == EXPECT[uname], f"baseline mismatch {uname} {med05}"
    res.update(trades_med=float(np.median([x["ntr"] for x in st])),
               trades_min=int(min(x["ntr"] for x in st)), trades_max=int(max(x["ntr"] for x in st)),
               rand_trades_med=float(np.median([x["ntr"] for x in rst])),
               cand_stockdays=cand_sd, tradable_stockdays=trad_open, elig_stockdays=elig_sd,
               gate_open_days=len(gate_open_days), gate_closed_days=len(gate_closed_days),
               signal_days=len(sig_days), gate=gate_rec, gate_ratios=ratios,
               marginal=marginal, day_layer=day_layer, yearly=yearly)
    results["universes"][uname] = res

log(f"EQW_REF full_terminal={EQW['full']['terminal']:.4f} nweeks={len(GROUPS)} cost=none")
log("ROLLING_OOS 未核实（本项未做滚动样本外）")
log("DONE")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
