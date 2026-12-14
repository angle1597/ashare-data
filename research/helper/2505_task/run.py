#!/usr/bin/env python3
"""2505 门开低amt周收益尾部: 奇偶周收益分位/最差10周/周VaR与等权对照, 只描述尾部.

策略同2492/2499 open_low(原三因子冷门): elig(主板/逐日真实isST剔除/含退市,traded,
nhist>=120,bad60==0,r20/off60有限,raw close>=3,amt_raw>0)内 r20分位>0.6 且
off60分位<=0.2 的B池内 amt_raw分位<=0.2, 分位各半elig内重算; 大盘门above[s]
(全主板等权>MA20,门开817/1430)才开仓; 8槽各1/8持10日,信号s收盘->t=s+1开盘入
(可成交先过滤剔已持仓再rng((seed,t))抽),截尾累乘价P,成本卖出cap*=(1+r-cost),T+1.
尾部口径(主): 全期2021-01-04..2026-11-30, 30种子逐日净值逐日取中位得中位曲线,
按ISO年-周分组周收益(nweeks=303, 周收益=该周末日净值/上周末日净值-1, 首周以1为基),
报p1/p5/p10/p50/p90/p95、最差10周(ISO周标签+周收益+同周等权)、周VaR95=-p5/
VaR99=-p1(历史分位, 线性插值np.percentile默认)、ES95/ES99(<=对应分位周均值取负)、
均值/标准差/负周占比; 三档成本0.25/0.5/1%同口径, 0.5%为主. 对照: 同半等权
(main&traded&~bad日均Rc复利未扣成本)同一ISO周口径. 敏感性(另标): 逐种子周收益
30x303=9090个种子-周合并分位/VaR(同周30种子高度相关, 非独立样本, 只看种子离散
对尾部的放大), 及各种子VaR95/99/最差周的中位(p10/p90).
只描述尾部: 不立规则、不扫阈值、不换分半(代码末位奇偶)、不选档、不升级;
open_low经多轮消融/对照看过全期后形成(2492选择偏差注记), 正式过线=0, 纸面不动真钱.
验收assert: 全期奇1.8033/偶2.2007@0.5%、五线5/5 boot_p10奇1.4346/偶1.6897(2492);
漏斗奇elig1999421/cand4368/trad2940、偶1913930/3954/2822; 等权奇1.3569/偶1.3691.
滚动样本外不重跑, P2表引2499拼接数(奇1.4982/偶1.5288, 等权1.1152/1.1252).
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
log("TRIALS 1variant(open_low_2492)x2halvesxfull30seeds + rand_elig 2halvesx30 + boot2x500 3costs_parallel param_search=0 threshold_scan=0 selection=0 split=code_last_digit_only tail_descriptive_only=1")
log("NOTE tail description only; open_low formed after seeing full period (2492 selection-bias note); no new rule/threshold/split; no upgrade; formal_pass=0")
log("TAIL_DEF primary=median-curve(30seeds daily median) ISO year-week returns nweeks=303; VaR95=-p5 VaR99=-p1 historical percentile linear interp; ES=neg mean of weeks <=quantile; eqw same half same weeks; sensitivity=pooled seed-weeks 30x303 correlated")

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
    K = 8; nc = len(COSTS); curves = []; ntrs = []; nents = []; slot_all = []; open_all = []
    costs = np.array(COSTS)
    for k in range(nsim):
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent_adj = [0.0]*K; exd = [0]*K
        eq = np.zeros((b-a+1, nc)); ntr = 0; nent = 0; slot_fac=[[] for _ in range(K)]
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
            eq[t-a] = v.sum(0)
        curves.append(eq); ntrs.append(ntr); nents.append(nent)
        slot_all.append(slot_fac)
        open_all.append([float(P[b, hold[j]]/ent_adj[j]) if hold[j]>=0 else 1.0 for j in range(K)])
    return np.array(curves), np.array(ntrs), np.array(nents), slot_all, open_all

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
results = dict(task="2505 open_low(2492/2499) weekly-return tail odd/even quantiles/worst10/VaR vs EQW, descriptive only, formal_pass=0",
               panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=e0-s0+1,
                          odd=int((main&(parity==1)).sum()), even=int((main&(parity==0)).sum())),
               costs=list(COSTS),
               trials="1variant(open_low) x2halves xfull30 + rand 2halves x30 + boot2x500, 3costs parallel; param_search=0 threshold_scan=0 selection=0 split=code_last_digit; tail descriptive only",
               tail_def="primary median-curve ISO year-week returns; VaR95=-p5 VaR99=-p1; ES neg mean <=quantile; eqw same half/weeks; pooled seed-week sensitivity correlated; no rule/threshold/split change; no upgrade",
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
    curves, ntrs, nents, slot_all, open_all = run_segment(cands, 10, s0, e0, nsim=30)
    rcurves, rntrs, rnents, _, _ = run_segment(rand_cands, 10, s0, e0, nsim=30)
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


    # ===== 尾部 (本项唯一新增, 只描述) =====
    labels = weekly_labels(s0, e0)
    assert len(labels) == len(we) == 303, "week labels mismatch STOP"
    eqw_tail = tail_stats(we)
    eqw_worst_idx = np.argsort(we)[:10]
    log(f"TAIL_EQW {hname} nweeks={eqw_tail['nweeks']} mean={eqw_tail['mean']:.5f} std={eqw_tail['std']:.5f} "
        f"p1={eqw_tail['p1']:.4f} p5={eqw_tail['p5']:.4f} p10={eqw_tail['p10']:.4f} p50={eqw_tail['p50']:.4f} "
        f"p90={eqw_tail['p90']:.4f} p95={eqw_tail['p95']:.4f} min={eqw_tail['min']:.4f} max={eqw_tail['max']:.4f} "
        f"neg_share={eqw_tail['neg_share']:.4f} zero_share={eqw_tail['zero_share']:.4f} VaR95={eqw_tail['var95']:.4f} VaR99={eqw_tail['var99']:.4f} "
        f"ES95={eqw_tail['es95']:.4f}(n={eqw_tail['n_le_p5']}) ES99={eqw_tail['es99']:.4f}(n={eqw_tail['n_le_p1']}) "
        f"worst10_mean={eqw_tail['worst10_mean']:.4f}")
    tail_by_cost = []
    med_wr05 = None
    for c, cost in enumerate(COSTS):
        med_curve_c = np.median(curves[:, :, c], axis=0)
        wr = weekly(med_curve_c, s0, e0)
        if c == CI: med_wr05 = wr
        ts = tail_stats(wr)
        widx = np.argsort(wr)[:10]
        worst10 = [dict(week=labels[i], ret=float(wr[i]), eqw_ret=float(we[i]),
                        diff=float(wr[i]-we[i])) for i in widx]
        tail_by_cost.append(dict(cost=cost, **ts, worst10=worst10,
                                 diff_vs_eqw_p5=float(ts["p5"]-eqw_tail["p5"]),
                                 diff_vs_eqw_p1=float(ts["p1"]-eqw_tail["p1"]),
                                 var95_diff_vs_eqw=float(ts["var95"]-eqw_tail["var95"]),
                                 var99_diff_vs_eqw=float(ts["var99"]-eqw_tail["var99"])))
        log(f"TAIL_MEDCURVE {hname} cost={cost} nweeks={ts['nweeks']} mean={ts['mean']:.5f} std={ts['std']:.5f} "
            f"p1={ts['p1']:.4f} p5={ts['p5']:.4f} p10={ts['p10']:.4f} p50={ts['p50']:.4f} "
            f"p90={ts['p90']:.4f} p95={ts['p95']:.4f} min={ts['min']:.4f} max={ts['max']:.4f} "
            f"neg_share={ts['neg_share']:.4f} zero_share={ts['zero_share']:.4f} VaR95={ts['var95']:.4f} VaR99={ts['var99']:.4f} "
            f"ES95={ts['es95']:.4f}(n={ts['n_le_p5']}) ES99={ts['es99']:.4f}(n={ts['n_le_p1']}) "
            f"worst10_mean={ts['worst10_mean']:.4f} "
            f"vsEQW p5diff={ts['p5']-eqw_tail['p5']:+.4f} p1diff={ts['p1']-eqw_tail['p1']:+.4f} "
            f"VaR95diff={ts['var95']-eqw_tail['var95']:+.4f} VaR99diff={ts['var99']-eqw_tail['var99']:+.4f}")
        if c == CI:
            for rank, w_ in enumerate(worst10, 1):
                log(f"WORST10 {hname} rank={rank} week={w_['week']} ret={w_['ret']:.4f} "
                    f"eqw_same_week={w_['eqw_ret']:.4f} diff={w_['diff']:+.4f}")
    eqw_worst10 = [dict(week=labels[i], ret=float(we[i]), open_low_same_week=float(med_wr05[i]),
                        diff=float(med_wr05[i]-we[i])) for i in eqw_worst_idx]
    for rank, w_ in enumerate(eqw_worst10, 1):
        log(f"WORST10_EQW {hname} rank={rank} week={w_['week']} eqw_ret={w_['ret']:.4f} "
            f"open_low_same_week={w_['open_low_same_week']:.4f} diff={w_['diff']:+.4f}")
    overlap = len(set(labels[i] for i in np.argsort(med_wr05)[:10]) & set(labels[i] for i in eqw_worst_idx))
    diff_wr = med_wr05 - we
    diff_tail = tail_stats(diff_wr)
    log(f"TAIL_DIFF {hname} open_low_minus_eqw_weekly mean={diff_tail['mean']:.5f} std={diff_tail['std']:.5f} "
        f"p1={diff_tail['p1']:.4f} p5={diff_tail['p5']:.4f} p10={diff_tail['p10']:.4f} p50={diff_tail['p50']:.4f} "
        f"p90={diff_tail['p90']:.4f} p95={diff_tail['p95']:.4f} min={diff_tail['min']:.4f} "
        f"neg_share={diff_tail['neg_share']:.4f} worst10_overlap_weeks={overlap}/10")
    # 分段尾部 (ISO年<=2023 vs >=2024, 只描述)
    seg_tail = {}
    for seg_name, sel in (("2021-2023", [i for i,l in enumerate(labels) if int(l[:4])<=2023]),
                          ("2024-2026", [i for i,l in enumerate(labels) if int(l[:4])>=2024])):
        a_ = tail_stats(med_wr05[sel]); b_ = tail_stats(we[sel])
        seg_tail[seg_name] = dict(open_low=a_, eqw=b_)
        log(f"TAIL_SEG {hname} {seg_name} nweeks={a_['nweeks']} open_low p5={a_['p5']:.4f} p1={a_['p1']:.4f} "
            f"VaR95={a_['var95']:.4f} VaR99={a_['var99']:.4f} min={a_['min']:.4f} neg_share={a_['neg_share']:.4f} | "
            f"eqw p5={b_['p5']:.4f} p1={b_['p1']:.4f} VaR95={b_['var95']:.4f} VaR99={b_['var99']:.4f} "
            f"min={b_['min']:.4f} neg_share={b_['neg_share']:.4f}")
    # 敏感性: 逐种子周收益合并 (相关, 非独立)
    seed_wr = np.array([weekly(curves[k, :, CI], s0, e0) for k in range(30)])
    pooled = tail_stats(seed_wr.ravel())
    per_seed = [tail_stats(seed_wr[k]) for k in range(30)]
    def seed_agg(key):
        v = np.array([d[key] for d in per_seed])
        return dict(med=float(np.median(v)), p10=float(np.percentile(v,10)), p90=float(np.percentile(v,90)))
    pooled_rec = dict(cost=COSTS[CI], n_seed_weeks=int(seed_wr.size), **pooled,
                      per_seed_var95=seed_agg("var95"), per_seed_var99=seed_agg("var99"),
                      per_seed_min=seed_agg("min"), per_seed_p5=seed_agg("p5"),
                      note="30 seeds x 303 weeks pooled; same-week seeds correlated, not independent")
    log(f"TAIL_POOLED_SEEDWEEK {hname} cost=0.005 n={seed_wr.size} mean={pooled['mean']:.5f} std={pooled['std']:.5f} "
        f"p1={pooled['p1']:.4f} p5={pooled['p5']:.4f} p10={pooled['p10']:.4f} p50={pooled['p50']:.4f} "
        f"p90={pooled['p90']:.4f} p95={pooled['p95']:.4f} min={pooled['min']:.4f} neg_share={pooled['neg_share']:.4f} "
        f"VaR95={pooled['var95']:.4f} VaR99={pooled['var99']:.4f} ES95={pooled['es95']:.4f} ES99={pooled['es99']:.4f} "
        f"(correlated seed-weeks, sensitivity only)")
    log(f"TAIL_PERSEED {hname} VaR95 med={pooled_rec['per_seed_var95']['med']:.4f} "
        f"p10={pooled_rec['per_seed_var95']['p10']:.4f} p90={pooled_rec['per_seed_var95']['p90']:.4f} | "
        f"VaR99 med={pooled_rec['per_seed_var99']['med']:.4f} p10={pooled_rec['per_seed_var99']['p10']:.4f} "
        f"p90={pooled_rec['per_seed_var99']['p90']:.4f} | worst_week med={pooled_rec['per_seed_min']['med']:.4f} "
        f"p10={pooled_rec['per_seed_min']['p10']:.4f} p90={pooled_rec['per_seed_min']['p90']:.4f}")

    results["halves"][hname] = dict(
        parity=par, main_n=int((main&(parity==par)).sum()),
        funnel=dict(elig_stockdays=elig_sd, cand_stockdays=cand_sd,
                    cand_per_signalday=cand_sd/len(sig_days), gate_open_days=gate_open,
                    signal_days=len(sig_days), tradable_stockdays=trad_sd,
                    rand_tradable_stockdays=rand_trad_sd),
        eqw_yearly={str(y): eqw_year[y] for y in years},
        tail_median_curve_by_cost=tail_by_cost,
        tail_eqw=dict(**eqw_tail, worst10=eqw_worst10),
        tail_diff_vs_eqw=dict(**diff_tail, worst10_overlap_weeks=int(overlap)),
        tail_segments=seg_tail,
        tail_pooled_seedweek=pooled_rec,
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

log("NOTE descriptive tail only; no new rule/threshold/split; open_low only with selection-bias note (2492/2499); formal_pass=0")
log("DONE")
results["formal_pass"]=0
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
