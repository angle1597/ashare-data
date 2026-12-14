"""2514 门开低amt最好10周持仓归因奇偶: 与2510镜像, 最好周持仓个股贡献集中度与同期等权差, 只归因不立规则.

策略/引擎同2492/2499/2505/2510 open_low(原三因子冷门): elig(主板/逐日真实isST剔除/含退市,
traded,nhist>=120,bad60==0,r20/off60有限,raw close>=3,amt_raw>0)内 r20分位>0.6 且
off60分位<=0.2 的B池内 amt_raw分位<=0.2, 分位各半elig内重算; 大盘门above[s]
(全主板等权>MA20,门开817/1430)才开仓; 8槽各1/8持10日,信号s收盘->t=s+1开盘入
(可成交先过滤剔已持仓再rng((seed,t))抽),截尾累乘价P,成本卖出cap*=(1+r-cost),T+1.
归因口径(2510镜像, @0.5%): 最好10周=中位曲线(30种子逐日中位)ISO年-周周收益最大10周
(rank1最大; 2510为最小10周); 中位曲线非单账户无持仓, 故持仓归因在30种子逐种子账户上做:
每日每槽净值变化归到当日该槽持仓股(入场日开盘->收盘、持有日、退出日含卖出成本
cap*=(1+r-cost)全归退出股, 空槽变化=0), 周内按股汇总再除以周前净值=该股对种子周收益
的贡献(pp), 逐种子贡献和=种子周收益(assert 1e-9).
逐周报: 持仓数(逐种子周内不同持仓股数中位/范围 + 30种子合并不同股数)、最大单股
正贡献占比与前3正贡献占比(分母=毛正贡献和; 两口径: ①逐种子占比取30种子中位=单账户
口径 ②30种子平均贡献按股汇总后的占比=合并口径, 稀释不可与①混读)、合并口径最大正
贡献股代码/平均贡献/持有种子数、毛正/毛负贡献(种子平均)、中位曲线周收益/种子平均
周收益、同期同半等权周收益与差(中位曲线-等权、种子平均-等权).
另报全部303周合并口径正贡献占比中位作机械基线(8槽下前3占比本就高), 只作对照不立规则.
只归因: 不立规则、不扫阈值、不换分半(代码末位奇偶)、不选档、不升级;
open_low经多轮消融/对照看过全期后形成(2492选择偏差注记), 正式过线=0, 纸面不动真钱.
验收assert: 全期奇1.8033/偶2.2007@0.5%、五线5/5 boot_p10奇1.4346/偶1.6897(2492);
漏斗奇elig1999421/cand4368/trad2940、偶1913930/3954/2822; 等权奇1.3569/偶1.3691;
最好周max与2505中位曲线max奇0.1315/偶0.0855@0.5%一致(四舍五入), 标签硬编码assert.
滚动样本外不重跑, P2表引2499拼接数(奇1.4982/偶1.5288).
试验数: 1变体x2半x全期30种子+随机elig2半x30+boot2x500, 3档并行; 参数搜索=0.
sha256 assert.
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
COSTS = (0.0025, 0.005, 0.01); CI = 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log("TRIALS 1variant(open_low_2492)x2halvesxfull30seeds + rand_elig 2halvesx30 + boot2x500 3costs_parallel param_search=0 threshold_scan=0 selection=0 split=code_last_digit_only attribution_only=1")
log("NOTE best10 holdings attribution only (mirror of 2510 worst10); open_low formed after seeing full period (2492 selection-bias note); no new rule/threshold/split; no upgrade; formal_pass=0")
log("ATTR_DEF best10=median-curve ISO week returns @0.5% largest10 (mirror 2510 worst10); attribution per-seed daily slot NAV delta -> stock held that day (entry open-close, exit incl cost), weekly sum/base NAV = contribution pp, sum=seed weekly ret; concentration shares denom=gross POSITIVE contributions; per-seed median (single account) + pooled mean-contribution (diluted) both reported; eqw same half/week")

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
# 门: 全主板 (原定义, 分半不改)
m_gate = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret_g = np.array([Rc[t, m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret_g); ma = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:]/Cf[:-1]-1
exec_ok = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)

def half_mret(par):
    m = main & (parity == par)[None, :] & traded & ~bad & (np.arange(T)[:, None] > 0)
    return np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])

def cand_lists(mask):
    cands = [None]*T
    for t in range(1, T):
        s = t-1
        if not above[s]: continue
        idx = np.where(mask[s] & exec_ok[t])[0]
        if len(idx): cands[t] = idx
    return cands

def run_segment(cands, Hd, a, b, nsim):
    """2404原样: entries a<=t<b open before close exits, curve a..b."""
    K = 8; nc = len(COSTS); curves = []; ntrs = []; nents = []; slot_all = []; open_all = []; hold_all = []; sval_all = []
    costs = np.array(COSTS)
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; slot_fac=[[] for _ in range(K)]
        hold_hist = np.full((b-a+1, K), -1, dtype=int); sval_hist = np.zeros((b-a+1, K))
        for t in range(a, b+1):
            if t < b and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cands[t] if int(i) not in held]
                    if cl:
                        rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                        for j, i in zip(free, cl):
                            hold[j] = i; exd[j] = t+Hd; nent += 1
                            ent_adj[j] = P[t-1, i]*O[t, i]/Cf[t-1, i]
            hold_hist[t-a] = hold  # 当日归因股: 入场/持有/退出股 (退出在下方收盘)
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == b):
                    r_ = P[t, i]/ent_adj[j]-1
                    cap[j] *= (1+r_-costs)
                    slot_fac[j].append(1+r_-COSTS[CI])
                    hold[j] = -1; ntr += 1
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/ent_adj[j]
            eq[t-a] = v.sum(0); sval_hist[t-a] = v[:, CI]
        curves.append(eq); ntrs.append(ntr); nents.append(nent)
        slot_all.append(slot_fac); hold_all.append(hold_hist); sval_all.append(sval_hist)
        open_all.append([float(P[b, hold[j]]/ent_adj[j]) if hold[j]>=0 else 1.0 for j in range(K)])
    return np.array(curves), np.array(ntrs), np.array(nents), slot_all, open_all, np.array(hold_all), np.array(sval_all)

years = list(range(2021, 2027))
seg = {}
for y in years:
    idx = [i for i in range(s0, e0+1) if yrs[i] == y]
    seg[y] = (idx[0], idx[-1])
    log(f"SEGMENT {y} {days[idx[0]]}..{days[idx[-1]]} ndays={len(idx)}")
tests = [(2024, [2021, 2022, 2023]), (2025, [2022, 2023, 2024]), (2026, [2023, 2024, 2025])]
sig_days = list(range(s0-1, e0-1))
gate_open = int(sum(1 for s in sig_days if above[s]))
log(f"FUNNEL gate_above_s_days={gate_open}/{len(sig_days)} signal_window={days[sig_days[0]]}..{days[sig_days[-1]]}")

def summ(curves, ntrs, nents, *extra):
    fin_ = curves[:, -1, CI]
    ext = np.hstack([np.ones((len(curves), 1)), curves[:, :, CI]])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    med_curve = np.median(curves[:, :, CI], axis=0)
    extm = np.concatenate([[1.0], med_curve])
    return dict(med=float(np.median(fin_)), p10=float(np.percentile(fin_, 10)),
                p90=float(np.percentile(fin_, 90)),
                med_by_cost=[float(np.median(curves[:, -1, c])) for c in range(3)],
                p10_by_cost=[float(np.percentile(curves[:, -1, c], 10)) for c in range(3)],
                p90_by_cost=[float(np.percentile(curves[:, -1, c], 90)) for c in range(3)],
                mdd_seed_med=float(np.median(mdd)),
                mdd_med_curve=float((extm/np.maximum.accumulate(extm)-1).min()),
                mdd_worst=float(mdd.min()),
                mdd_by_cost=[float(np.median((np.hstack([np.ones((len(curves),1)), curves[:,:,c]]) /
                              np.maximum.accumulate(np.hstack([np.ones((len(curves),1)), curves[:,:,c]]),1)-1).min(1)))
                             for c in range(3)],
                trades_med=float(np.median(ntrs)), trades_min=int(ntrs.min()), trades_max=int(ntrs.max()),
                entries_med=float(np.median(nents)),
                fin=fin_, fin_by_cost=curves[:, -1, :], med_curve=med_curve)

def weekly(curve, a, b):
    """ISO年-周分组 (2447修正); assert周连乘=终值."""
    dts = pd.to_datetime(days[a:b+1])
    iso = dts.isocalendar()
    wk = iso["year"].astype(str) + "-" + iso["week"].astype(str).str.zfill(2)
    groups = list(wk.groupby(wk.values).indices.values())
    ext = np.concatenate([[1.0], curve])
    wr = np.array([ext[idx[-1]+1]/ext[idx[0]]-1 for idx in groups])
    assert abs(np.prod(1+wr) - curve[-1]) < 1e-9, "weekly product != terminal"
    return wr

def weekly_labels(a, b):
    dts = pd.to_datetime(days[a:b+1]); iso = dts.isocalendar()
    wk = iso["year"].astype(str) + "-" + iso["week"].astype(str).str.zfill(2)
    return list(dict.fromkeys(wk.values))

def tail_stats(wr):
    qs = {f"p{q}": float(np.percentile(wr, q)) for q in (1,5,10,50,90,95)}
    return dict(nweeks=int(len(wr)), mean=float(wr.mean()), std=float(wr.std(ddof=1)),
                min=float(wr.min()), max=float(wr.max()), neg_share=float((wr<0).mean()), zero_share=float((wr==0).mean()),
                **qs, var95=-qs["p5"], var99=-qs["p1"],
                es95=float(-wr[wr<=qs["p5"]].mean()), es99=float(-wr[wr<=qs["p1"]].mean()),
                n_le_p5=int((wr<=qs["p5"]).sum()), n_le_p1=int((wr<=qs["p1"]).sum()),
                worst10_mean=float(np.sort(wr)[:10].mean()))

def tt(x, y):
    r = stats.ttest_rel(x, y)
    return float(r.statistic), float(r.pvalue), float(np.mean(x-y))

EXPECT = {"odd": dict(med=1.8033, eqw=1.3569, elig=1999421, cand=4368, trad=2940,
                      splice=1.4982, rand_splice=1.1220, eqw_prod=1.1152, boot_p10=1.4346),
          "even": dict(med=2.2007, eqw=1.3691, elig=1913930, cand=3954, trad=2822,
                       splice=1.5288, rand_splice=1.1339, eqw_prod=1.1252, boot_p10=1.6897)}
results = dict(task="2514 open_low(2492/2505) best10-week holdings attribution odd/even (mirror 2510 worst10): per-stock positive-contribution concentration + same-week EQW diff, attribution only, formal_pass=0",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=e0-s0+1,
                          odd=int((main&(parity==1)).sum()), even=int((main&(parity==0)).sum())),
               costs=list(COSTS),
               trials="1variant(open_low) x2halves xfull30 + rand 2halves x30 + boot2x500, 3costs parallel; param_search=0 threshold_scan=0 selection=0 split=code_last_digit; best10 attribution only",
               attr_def="best10 = largest median-curve weekly returns @0.5% (mirror 2510 worst10; max asserted vs 2505 odd0.1315/even0.0855, labels asserted); per-seed daily slot NAV delta attributed to stock held that day (entry/exit incl cost), weekly sum/base=contribution pp, sum=seed weekly ret (assert); shares denom=gross POSITIVE contributions; per-seed median + pooled mean-contribution; eqw same half/week; no rule/threshold/split change; no upgrade",
               cited_2499_splice=dict(odd=dict(splice=1.4982, eqw_prod=1.1152, rand_splice=1.1220, wk_t_vs_eqw=0.756, p=0.4507), even=dict(splice=1.5288, eqw_prod=1.1252, rand_splice=1.1339, wk_t_vs_eqw=0.720, p=0.4726), note="cited from 2499, not rerun"),
               halves={})

for hname, par in [("odd", 1), ("even", 0)]:
    log(f"===== HALF {hname} parity={par} main_n={int((main&(parity==par)).sum())} =====")
    elig = elig_base & (parity == par)[None, :]
    mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(off60, elig) <= 0.2) & (pct_within(amt_raw, elig) <= 0.2)
    elig_sd = int(sum(elig[s].sum() for s in sig_days))
    cand_sd = int(sum(mask[s].sum() for s in sig_days))
    trad_sd = int(sum((mask[s] & exec_ok[s+1]).sum() for s in sig_days if above[s]))
    rand_trad_sd = int(sum((elig[s] & exec_ok[s+1]).sum() for s in sig_days if above[s]))
    log(f"FUNNEL {hname} elig_stockdays={elig_sd} cand_stockdays={cand_sd} "
        f"cand_per_signalday={cand_sd/len(sig_days):.2f} gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_stockdays={trad_sd} rand_tradable_stockdays={rand_trad_sd}")
    exp = EXPECT[hname]
    assert (elig_sd, cand_sd, trad_sd) == (exp["elig"], exp["cand"], exp["trad"]), "2492 funnel mismatch STOP"

    hmret = half_mret(par)
    eqw_year = {y: float(np.prod(1+hmret[seg[y][0]:seg[y][1]+1])) for y in years}
    eqw_curve_full = np.cumprod(1+hmret[s0:e0+1])
    ext_eq = np.concatenate([[1.0], eqw_curve_full])
    eqw_mdd = float((ext_eq/np.maximum.accumulate(ext_eq)-1).min())
    log(f"EQW {hname} terminal={eqw_curve_full[-1]:.4f} mdd={eqw_mdd:.4f} years=" +
        " ".join(f"{y}={eqw_year[y]:.4f}" for y in years) + f" expect2492={exp['eqw']}")
    assert round(float(eqw_curve_full[-1]), 4) == exp["eqw"], "EQW repro mismatch STOP"

    cands = cand_lists(mask); rand_cands = cand_lists(elig)
    # 全期 30种子 (验收2492 + P2表)
    curves, ntrs, nents, slot_all, open_all, hold_all, sval_all = run_segment(cands, 10, s0, e0, nsim=30)
    rcurves, rntrs, rnents, _, _, _, _ = run_segment(rand_cands, 10, s0, e0, nsim=30)
    full = summ(curves, ntrs, nents); rfull = summ(rcurves, rntrs, rnents)
    dts_full = days[s0:e0+1]
    we = weekly(eqw_curve_full, s0, e0)
    wr_seeds = [weekly(rcurves[k, :, CI], s0, e0) for k in range(30)]
    t_seed_eq, t_seed_ra, t_seed_0 = [], [], []
    for k in range(30):
        wk_ = weekly(curves[k, :, CI], s0, e0)
        t_seed_eq.append(stats.ttest_rel(wk_, we).statistic)
        t_seed_ra.append(stats.ttest_rel(wk_, wr_seeds[k]).statistic)
        t_seed_0.append(stats.ttest_1samp(wk_, 0).statistic)
    def ratio_med(cur, y0, y1):
        idx = [i for i, x in enumerate(dts_full) if y0 <= int(x[:4]) <= y1]
        base = cur[:, idx[0]-1] if idx[0] > 0 else np.ones(len(cur))
        return float(np.median(cur[:, idx[-1]]/base))
    full_by_cost = []
    for c, cost in enumerate(COSTS):
        cur = curves[:, :, c]; rcur = rcurves[:, :, c]
        rec = dict(cost=cost, med=float(np.median(cur[:, -1])),
                   p10=float(np.percentile(cur[:, -1], 10)), p90=float(np.percentile(cur[:, -1], 90)),
                   mdd_seed_med=full["mdd_by_cost"][c],
                   segs=[ratio_med(cur, 2021, 2023), ratio_med(cur, 2024, 2026)],
                   yearly=[ratio_med(cur, y, y) for y in years],
                   rand_med=float(np.median(rcur[:, -1])),
                   rand_p10=float(np.percentile(rcur[:, -1], 10)),
                   rand_p90=float(np.percentile(rcur[:, -1], 90)))
        rec["rand_inc"] = rec["med"] - rec["rand_med"]
        rec["diff_vs_eqw"] = rec["med"] - float(eqw_curve_full[-1])
        rec["ratio_vs_eqw"] = rec["med"] / float(eqw_curve_full[-1])
        full_by_cost.append(rec)
        log(f"FULL {hname} cost={cost} med={rec['med']:.4f} p10={rec['p10']:.4f} p90={rec['p90']:.4f} "
            f"mdd_seed_med={rec['mdd_seed_med']:.4f} seg21-23={rec['segs'][0]:.4f} seg24-26={rec['segs'][1]:.4f} "
            f"yrs=" + ",".join(f"{y}:{v:.4f}" for y, v in zip(years, rec["yearly"])) +
            f" eqw={eqw_curve_full[-1]:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} "
            f"rand_med={rec['rand_med']:.4f} rand_p10={rec['rand_p10']:.4f} rand_p90={rec['rand_p90']:.4f} "
            f"rand_inc={rec['rand_inc']:+.4f} trades_med={full['trades_med']:g} "
            f"trades_range={full['trades_min']}..{full['trades_max']} rand_trades_med={rfull['trades_med']:g}")
    log(f"FULL_WEEKLY {hname} nweeks={len(we)} wk_t_vs0_seed_med={np.median(t_seed_0):.3f} "
        f"wk_t_vsEQW_seed_med={np.median(t_seed_eq):.3f} wk_t_vsEQW_seed_p10={np.percentile(t_seed_eq,10):.3f} "
        f"wk_t_vsEQW_seed_p90={np.percentile(t_seed_eq,90):.3f} wk_t_vsRAND_seed_med={np.median(t_seed_ra):.3f} "
        f"(ISO year-week; ISO year-week grouping)")
    log(f"REPRO_ASSERT {hname} full_med05={full['med']:.4f} expect2492={exp['med']} "
        f"mdd_worst={full['mdd_worst']:.4f}")
    assert round(full["med"], 4) == exp["med"], "2492 repro mismatch STOP"
    # bootstrap 2492/2394原样: 中位种子槽内重抽500 rng20261211
    terms05 = curves[:, -1, CI]; midx = int(np.argsort(terms05)[len(terms05)//2])
    rngb = np.random.default_rng(20261211); slot_terms=[]
    for j, fac in enumerate(slot_all[midx]):
        fac=np.array(fac)
        if len(fac)==0: slot_terms.append(np.full(500, open_all[midx][j])); continue
        idxb=rngb.integers(0,len(fac),size=(500,len(fac)))
        slot_terms.append(np.prod(fac[idxb],axis=1)*open_all[midx][j])
    boot=np.mean(np.array(slot_terms),axis=0); boot_p10=float(np.percentile(boot,10))
    r05=full_by_cost[CI]
    five=dict(med=r05["med"]>1.44, seg=(r05["segs"][0]>1 and r05["segs"][1]>1),
              p10=r05["p10"]>1, rand=r05["rand_inc"]>0.2, boot=boot_p10>1)
    five_pass=int(sum(five.values()))
    log(f"FIVE {hname} med={r05['med']:.4f} seg={r05['segs'][0]:.4f}/{r05['segs'][1]:.4f} p10={r05['p10']:.4f} "
        f"rand_inc={r05['rand_inc']:+.4f} boot_p10={boot_p10:.4f} expect2492={exp['boot_p10']} pass={five_pass}/5 "
        f"boot_median_seed={midx} boot_open_slots={sum(1 for x in open_all[midx] if x!=1.0)}")
    assert round(boot_p10,4)==exp['boot_p10'] and five_pass==5, "2492 five/boot repro mismatch STOP"


    # ===== 最好10周持仓归因 (2510镜像, 只归因 @0.5%) =====
    labels = weekly_labels(s0, e0)
    assert len(labels) == len(we) == 303, "week labels mismatch STOP"
    dts_ = pd.to_datetime(days[s0:e0+1]); iso_ = dts_.isocalendar()
    wk_ = iso_["year"].astype(str) + "-" + iso_["week"].astype(str).str.zfill(2)
    groups = [np.array(v) for v in wk_.groupby(wk_.values).indices.values()]
    assert [labels[i] for i in range(303)] == list(dict.fromkeys(wk_.values))
    med_wr05 = weekly(np.median(curves[:, :, CI], axis=0), s0, e0)
    EXPECT_BEST = {"odd": ['2024-43', '2024-39', '2025-32', '2022-26', '2024-40', '2023-05', '2025-34', '2025-11', '2022-20', '2025-19'], "even": ['2024-40', '2022-44', '2024-39', '2025-43', '2021-50', '2026-04', '2024-48', '2025-19', '2022-48', '2026-05']}
    EXPECT_MAX05 = {"odd": 0.1315, "even": 0.0855}  # 2505 median-curve max @0.5%
    assert round(float(med_wr05.max()), 4) == EXPECT_MAX05[hname], "2505 medcurve max mismatch STOP"
    best_idx = np.argsort(-med_wr05)[:10]
    assert np.all(np.diff(med_wr05[best_idx]) <= 0), "best10 not descending STOP"
    assert [labels[i] for i in best_idx] == EXPECT_BEST[hname], "best10 labels mismatch STOP"

    def week_attr(wi):
        idxs = groups[wi]; prev_rel = int(idxs[0]) - 1
        seed_rets = []; seed_nhold = []; seed_top1 = []; seed_top3 = []
        seed_gross_loss = []; seed_gross_gain = []; seed_occ = []
        pooled = {}; holders = {}
        for k in range(30):
            base = 1.0 if prev_rel < 0 else float(curves[k, prev_rel, CI])
            endv = float(curves[k, idxs[-1], CI])
            sret = endv/base - 1; seed_rets.append(sret)
            contrib = {}; held = set(); occ_days = []
            for d_rel in idxs:
                occ = 0
                for j in range(8):
                    delta = float(sval_all[k, d_rel, j] - (1.0/8 if d_rel == 0 else sval_all[k, d_rel-1, j]))
                    i = int(hold_all[k, d_rel, j])
                    if i >= 0:
                        occ += 1; held.add(i)
                        contrib[i] = contrib.get(i, 0.0) + delta/base
                    else:
                        assert abs(delta) < 1e-12, "empty slot NAV delta nonzero STOP"
                occ_days.append(occ)
            assert abs(sum(contrib.values()) - sret) < 1e-9, "contribution sum != seed weekly ret STOP"
            seed_nhold.append(len(held)); seed_occ.append(float(np.mean(occ_days)))
            poss = sorted([c for c in contrib.values() if c > 0], reverse=True)
            gl = -sum(c for c in contrib.values() if c < 0); gg = sum(poss)
            seed_gross_loss.append(gl); seed_gross_gain.append(gg)
            if gg > 0:
                seed_top1.append(poss[0]/gg); seed_top3.append(sum(poss[:3])/gg)
            for i, c in contrib.items():
                pooled[i] = pooled.get(i, 0.0) + c/30.0
            for i in held:
                holders[i] = holders.get(i, 0) + 1
        assert abs(sum(pooled.values()) - float(np.mean(seed_rets))) < 1e-9, "pooled contrib sum STOP"
        pposs = sorted([(c, i) for i, c in pooled.items() if c > 0], reverse=True)
        pgl = -sum(c for c in pooled.values() if c < 0); pgg = sum(c for c, _ in pposs)
        def agg(v):
            v = np.array(v, dtype=float)
            return dict(med=float(np.median(v)), min=float(v.min()), max=float(v.max()),
                        p10=float(np.percentile(v, 10)), p90=float(np.percentile(v, 90)),
                        mean=float(v.mean()))
        top_pos = [dict(code=syms[i], mean_contrib=float(c), holder_seeds=int(holders.get(i, 0)),
                        share_gross_gain=float(c/pgg) if pgg > 0 else None) for c, i in pposs[:5]]
        return dict(week=labels[wi], week_start=days[s0+int(idxs[0])], week_end=days[s0+int(idxs[-1])],
                    ndays=int(len(idxs)),
                    medcurve_ret=float(med_wr05[wi]), eqw_ret=float(we[wi]),
                    diff_medcurve_minus_eqw=float(med_wr05[wi]-we[wi]),
                    seed_ret_mean=float(np.mean(seed_rets)), seed_ret_med=float(np.median(seed_rets)),
                    diff_seedmean_minus_eqw=float(np.mean(seed_rets)-we[wi]),
                    seed_neg_share=float(np.mean(np.array(seed_rets) < 0)),
                    seed_pos_share=float(np.mean(np.array(seed_rets) > 0)),
                    nhold_per_seed=agg(seed_nhold), nhold_pooled_distinct=int(len(pooled)),
                    occ_slots_per_seed=agg(seed_occ),
                    gross_loss_seedmean=float(np.mean(seed_gross_loss)),
                    gross_gain_seedmean=float(np.mean(seed_gross_gain)),
                    pooled_gross_loss=float(pgl), pooled_gross_gain=float(pgg),
                    pooled_top1_share=float(pposs[0][0]/pgg) if pgg > 0 else None,
                    pooled_top3_share=float(sum(c for c, _ in pposs[:3])/pgg) if pgg > 0 else None,
                    perseed_top1_share=agg(seed_top1) if seed_top1 else None,
                    perseed_top3_share=agg(seed_top3) if seed_top3 else None,
                    n_seeds_with_gross_gain=int(len(seed_top1)),
                    top_pos_pooled=top_pos)

    best10_attr = []
    for rank, wi in enumerate(best_idx, 1):
        rec = week_attr(int(wi)); rec["rank"] = rank; best10_attr.append(rec)
        t1 = rec["top_pos_pooled"][0] if rec["top_pos_pooled"] else dict(code="-", mean_contrib=0.0, holder_seeds=0)
        log(f"BEST10_ATTR {hname} rank={rank} week={rec['week']} {rec['week_start']}..{rec['week_end']} ndays={rec['ndays']} "
            f"medcurve_ret={rec['medcurve_ret']:.4f} eqw={rec['eqw_ret']:.4f} diff={rec['diff_medcurve_minus_eqw']:+.4f} "
            f"seed_ret_mean={rec['seed_ret_mean']:.4f} seed_ret_med={rec['seed_ret_med']:.4f} diff_seedmean_eqw={rec['diff_seedmean_minus_eqw']:+.4f} "
            f"seed_pos_share={rec['seed_pos_share']:.4f} "
            f"nhold_perseed_med={rec['nhold_per_seed']['med']:g} nhold_range={rec['nhold_per_seed']['min']:g}..{rec['nhold_per_seed']['max']:g} "
            f"nhold_pooled={rec['nhold_pooled_distinct']} occ_med={rec['occ_slots_per_seed']['med']:.2f} "
            f"gross_gain_mean={rec['gross_gain_seedmean']:.4f} gross_loss_mean={rec['gross_loss_seedmean']:.4f} "
            f"top1_pooled_share={rec['pooled_top1_share']:.4f} top3_pooled_share={rec['pooled_top3_share']:.4f} "
            f"top1_perseed_med={rec['perseed_top1_share']['med']:.4f} top3_perseed_med={rec['perseed_top3_share']['med']:.4f} "
            f"top1_stock={t1['code']} top1_mean_contrib={t1['mean_contrib']:.4f} top1_holder_seeds={t1['holder_seeds']}/30")
        log(f"BEST10_TOPPOS {hname} rank={rank} week={rec['week']} " +
            " ".join(f"{x['code']}:{x['mean_contrib']:.4f}(holders={x['holder_seeds']},share={x['share_gross_gain']:.4f})" for x in rec["top_pos_pooled"]))
    # 机械基线: 全部303周合并口径正贡献占比 (只对照, 不立规则)
    base_top1 = []; base_top3 = []; base_nhold = []
    for wi in range(303):
        r_ = week_attr(wi)
        if r_["pooled_top1_share"] is not None:
            base_top1.append(r_["pooled_top1_share"]); base_top3.append(r_["pooled_top3_share"])
            base_nhold.append(r_["nhold_per_seed"]["med"])
    def med_range(v):
        v = np.array(v, dtype=float)
        return dict(med=float(np.median(v)), min=float(v.min()), max=float(v.max()), mean=float(v.mean()))
    attr_summary = dict(
        n_best_weeks=10,
        pooled_top1_share=med_range([r["pooled_top1_share"] for r in best10_attr]),
        pooled_top3_share=med_range([r["pooled_top3_share"] for r in best10_attr]),
        perseed_top1_share_med_of_weekmed=med_range([r["perseed_top1_share"]["med"] for r in best10_attr]),
        perseed_top3_share_med_of_weekmed=med_range([r["perseed_top3_share"]["med"] for r in best10_attr]),
        nhold_perseed_med=med_range([r["nhold_per_seed"]["med"] for r in best10_attr]),
        nhold_pooled_distinct=med_range([r["nhold_pooled_distinct"] for r in best10_attr]),
        diff_medcurve_minus_eqw=med_range([r["diff_medcurve_minus_eqw"] for r in best10_attr]),
        n_weeks_diff_neg=int(sum(1 for r in best10_attr if r["diff_medcurve_minus_eqw"] < 0)),
        n_weeks_diff_pos=int(sum(1 for r in best10_attr if r["diff_medcurve_minus_eqw"] > 0)),
        gross_loss_seedmean=med_range([r["gross_loss_seedmean"] for r in best10_attr]),
        gross_gain_seedmean=med_range([r["gross_gain_seedmean"] for r in best10_attr]),
        baseline_all303_pooled_top1_share=med_range(base_top1),
        baseline_all303_pooled_top3_share=med_range(base_top3),
        baseline_all303_nhold_perseed_med=med_range(base_nhold),
        baseline_nweeks=int(len(base_top1)))
    log(f"ATTR_SUMMARY {hname} best10 pooled_top1_share med={attr_summary['pooled_top1_share']['med']:.4f} "
        f"range={attr_summary['pooled_top1_share']['min']:.4f}..{attr_summary['pooled_top1_share']['max']:.4f} "
        f"pooled_top3_share med={attr_summary['pooled_top3_share']['med']:.4f} "
        f"range={attr_summary['pooled_top3_share']['min']:.4f}..{attr_summary['pooled_top3_share']['max']:.4f} "
        f"perseed_top1_med med={attr_summary['perseed_top1_share_med_of_weekmed']['med']:.4f} "
        f"range={attr_summary['perseed_top1_share_med_of_weekmed']['min']:.4f}..{attr_summary['perseed_top1_share_med_of_weekmed']['max']:.4f} "
        f"perseed_top3_med med={attr_summary['perseed_top3_share_med_of_weekmed']['med']:.4f} "
        f"range={attr_summary['perseed_top3_share_med_of_weekmed']['min']:.4f}..{attr_summary['perseed_top3_share_med_of_weekmed']['max']:.4f} "
        f"nhold_perseed_med med={attr_summary['nhold_perseed_med']['med']:g} "
        f"range={attr_summary['nhold_perseed_med']['min']:g}..{attr_summary['nhold_perseed_med']['max']:g} "
        f"nhold_pooled med={attr_summary['nhold_pooled_distinct']['med']:g} "
        f"range={attr_summary['nhold_pooled_distinct']['min']:g}..{attr_summary['nhold_pooled_distinct']['max']:g} "
        f"diff_med={attr_summary['diff_medcurve_minus_eqw']['med']:+.4f} n_diff_pos={attr_summary['n_weeks_diff_pos']}/10 n_diff_neg={attr_summary['n_weeks_diff_neg']}/10 "
        f"gross_gain_mean med={attr_summary['gross_gain_seedmean']['med']:.4f} gross_loss_mean med={attr_summary['gross_loss_seedmean']['med']:.4f}")
    log(f"ATTR_BASELINE_ALL303 {hname} nweeks={len(base_top1)} pooled_top1_share med={attr_summary['baseline_all303_pooled_top1_share']['med']:.4f} "
        f"pooled_top3_share med={attr_summary['baseline_all303_pooled_top3_share']['med']:.4f} "
        f"nhold_perseed_med med={attr_summary['baseline_all303_nhold_perseed_med']['med']:g} (mechanical 8-slot baseline, descriptive only)")

    results["halves"][hname] = dict(
        parity=par, main_n=int((main&(parity==par)).sum()),
        funnel=dict(elig_stockdays=elig_sd, cand_stockdays=cand_sd,
                    cand_per_signalday=cand_sd/len(sig_days), gate_open_days=gate_open,
                    signal_days=len(sig_days), tradable_stockdays=trad_sd,
                    rand_tradable_stockdays=rand_trad_sd),
        eqw_yearly={str(y): eqw_year[y] for y in years},
        best10_attr=best10_attr,
        attr_summary=attr_summary,
        boot_p10=boot_p10, five_lines=five, five_pass=five_pass, formal_pass=0,
        full=dict(seeds="0-29", by_cost=full_by_cost, med=full["med"], p10=full["p10"],
                  p90=full["p90"], mdd_seed_med=full["mdd_seed_med"], mdd_worst=full["mdd_worst"],
                  trades_med=full["trades_med"], trades_min=full["trades_min"],
                  trades_max=full["trades_max"], entries_med=full["entries_med"],
                  rand_med=rfull["med"], rand_p10=rfull["p10"], rand_p90=rfull["p90"],
                  rand_trades_med=rfull["trades_med"],
                  weekly_nweeks=int(len(we)),
                  wk_t_vs0_seed_med=float(np.median(t_seed_0)),
                  wk_t_vsEQW_seed_med=float(np.median(t_seed_eq)),
                  wk_t_vsEQW_seed_p10=float(np.percentile(t_seed_eq, 10)),
                  wk_t_vsEQW_seed_p90=float(np.percentile(t_seed_eq, 90)),
                  wk_t_vsRAND_seed_med=float(np.median(t_seed_ra)),
                  expect2492=exp["med"]),
        eqw_full=dict(terminal=float(eqw_curve_full[-1]), mdd=eqw_mdd, expect2492=exp["eqw"]),
    )

log("NOTE attribution only; no new rule/threshold/split; open_low only with selection-bias note (2492/2505); formal_pass=0")
log("DONE")
results["formal_pass"]=0
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
