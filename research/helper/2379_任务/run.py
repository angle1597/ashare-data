#!/usr/bin/env python3
"""2379 主板等权基准重核：统一口径逐年收益与回撤表（含退市），作所有结论对照组。

统一口径（同2374，勿改）：cache_full5_v2 + bs_aligned_v2；主板前缀
600/601/603/605/000/001/002/003，含退市（面板内，不按当前名称删历史）。
主口径 A_eqw2374：每日等权收益 = main & traded & ~bad 股 Rc 的算术均值，
traded = C有限 & V>0；Cf 为 C 前向填充，R[t]=Cf[t]/Cf[t-1]-1，
bad=|R|>25%，Rc 为 bad 置0（且 bad 当日不纳入均值）；净值 =
cumprod(1+日均Rc)，区间 2021-01-04..2026-11-30（含首日当日收益，
基期为 2021-01-04 前一日收盘=1），未扣成本、每日再平衡。
对照 B_nost：A 再逐日剔真实 isST（当日 isST，point-in-time）。
对账 C_k2filt / D_k2all（仅解释与K2差异，非主口径）：valid=C有限&|R|<=25%
（不要求 V>0）；D=valid 全纳入；C=valid & ~isST & Cf>=3（K2的FILT写法）。
逐年/两段因子 = 段内日收益连乘（=段末净值/段首前一日净值，2021段基期1）；
年内回撤以年首前一日净值为起点峰值种子。按周 t 用2374写法（日历年末位+
ISO周分组，n周，周收益=周末净值/周首前一日净值-1，单样本t对0）；
另给K2写法（周五采样）作对账。滚动为252日滚动收益分布（诊断，非样本外）。
无参数搜索、无种子。试验数：4个口径定义（1主+1对照+2对账），0参数。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
F1 = f"{W}/data/cache_full5_v2.npz"; F2 = f"{W}/bs_aligned_v2.npz"
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s)

for f in (F1, F2):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")

d = np.load(F1, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(F2, allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]; nd = len(dts)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={nd}")
log("TRIALS definitions=4 (1_primary+1_nost+2_k2_reconcile) param_search=0 seeds=0 costs=none_gross")

# 退市/停牌诊断：主板股在区间内最后交易日早于区间末（面板内含退市的可见证据，
# 不能仅凭面板区分退市与长停牌，标注为 last_traded_before_end）
last_tr = np.full(N, -1)
for i in range(N):
    idx = np.where(traded[:, i])[0]
    if len(idx): last_tr[i] = idx[-1]
n_early_end = int(((last_tr < e0) & main & (last_tr >= s0)).sum())
inwin = traded[s0:e0+1].any(0)
n_no_in = int((main & ~inwin).sum())
n_never_any = int((main & ~traded.any(0)).sum())
log(f"UNIVERSE main={int(main.sum())} last_traded_before_{days[e0]}_and_traded_in_window={n_early_end} "
    f"no_trade_in_window={n_no_in} never_traded_in_panel={n_never_any} "
    f"st_stockdays_in_window={int(ISST[s0:e0+1][:, main].sum())}")

valid_k2 = np.isfinite(C) & ~bad
masks = {
    "A_eqw2374": main & traded & ~bad,
    "B_nost":    main & traded & ~bad & ~ISST,
    "C_k2filt":  main & valid_k2 & ~ISST & (Cf >= 3),
    "D_k2all":   main & valid_k2,
}
# 首日收益需 t>0（s0>0 恒满足，与2374的 arange(T)>0 一致）
for k in masks: masks[k] = masks[k] & (np.arange(T)[:, None] > 0)

def series(mask):
    cnt = mask[s0:e0+1].sum(1)
    ret = np.array([Rc[t, mask[t]].mean() if mask[t].any() else 0.0
                    for t in range(s0, e0+1)])
    nav = np.cumprod(1 + ret)
    return cnt, ret, nav

def mdd_info(nav):
    ext = np.concatenate([[1.0], nav])
    dd = ext / np.maximum.accumulate(ext) - 1
    tr = int(np.argmin(dd)); pk = int(np.argmax(ext[:tr+1]))
    dates = [dts[0] + "(base-1d)"] + dts  # ext[0]=基期
    return float(dd[tr]), dates[pk], dates[tr]

def wk2374(nav):
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    groups = list(wk.groupby(wk).indices.values())
    ext = np.concatenate([[1.0], nav])
    w = np.array([ext[idx[-1]+1]/ext[idx[0]] - 1 for idx in groups])
    return w

def wk_fri(nav):
    # K2写法：周五收盘采样，相邻周五净值比（284个周五->283个周收益；
    # 不含首个不完整周与末周五2026-11-27之后尾段，与K2 n=283一致）
    dow = pd.to_datetime(dts).dayofweek.values
    idx = [i for i in range(nd) if dow[i] == 4]
    pts = nav[idx]
    return pts[1:]/pts[:-1] - 1, len(idx)-1

res = {}
navs = {}
for name, mask in masks.items():
    cnt, ret, nav = series(mask); navs[name] = nav
    mdd, pk, tr = mdd_info(nav)
    w = wk2374(nav); wf, nfri = wk_fri(nav)
    t_w = float(stats.ttest_1samp(w, 0).statistic)
    t_wf = float(stats.ttest_1samp(wf, 0).statistic)
    yrs = {}
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        base = nav[idx[0]-1] if idx[0] > 0 else 1.0
        seg = np.concatenate([[base], nav[idx]])
        ydd = float((seg/np.maximum.accumulate(seg) - 1).min())
        yrs[y] = dict(factor=float(nav[idx[-1]]/base), ret=float(nav[idx[-1]]/base-1),
                      mdd_in_year=ydd, nav_end=float(nav[idx[-1]]), ndays=len(idx),
                      cnt_mean=float(cnt[idx].mean()))
    segs = {}
    for lab, (y0, y1) in {"2021-23": (2021, 2023), "2024-26": (2024, 2026)}.items():
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        base = nav[idx[0]-1] if idx[0] > 0 else 1.0
        segs[lab] = float(nav[idx[-1]]/base)
    roll = nav[252:]/nav[:-252] - 1 if nd > 252 else np.array([])
    res[name] = dict(stockdays=int(cnt.sum()), cnt_mean=float(cnt.mean()),
                     cnt_min=int(cnt.min()), cnt_max=int(cnt.max()),
                     terminal=float(nav[-1]), mdd=mdd, mdd_peak=pk, mdd_trough=tr,
                     segs=segs, yrs={str(k): v for k, v in yrs.items()},
                     wk_n=int(len(w)), wk_mean=float(w.mean()), wk_sd=float(w.std(ddof=1)),
                     wk_t_vs0=t_w, wkfri_n=int(nfri), wkfri_mean=float(wf.mean()),
                     wkfri_sd=float(wf.std(ddof=1)), wkfri_t_vs0=t_wf,
                     daily_mean=float(ret.mean()), daily_sd=float(ret.std(ddof=1)),
                     roll252=dict(n=int(len(roll)), med=float(np.median(roll)),
                                  p10=float(np.percentile(roll, 10)),
                                  p90=float(np.percentile(roll, 90)),
                                  min=float(roll.min()), max=float(roll.max()),
                                  frac_pos=float((roll > 0).mean())),
                     ann=float(nav[-1] ** (252/nd) - 1))
    r = res[name]
    log(f"{name} stockdays={r['stockdays']} cnt_mean={r['cnt_mean']:.1f} cnt_range={r['cnt_min']}..{r['cnt_max']} "
        f"terminal={r['terminal']:.4f} ann252={r['ann']:.4f} mdd={r['mdd']:.4f} peak={pk} trough={tr}")
    log(f"SEG {name} 2021-23={segs['2021-23']:.4f} 2024-26={segs['2024-26']:.4f}")
    log(f"YEAR {name} " + " ".join(
        f"{y}:f={yrs[y]['factor']:.4f},ret={yrs[y]['ret']:+.4f},mdd={yrs[y]['mdd_in_year']:.4f},"
        f"nav={yrs[y]['nav_end']:.4f},n={yrs[y]['ndays']},cnt={yrs[y]['cnt_mean']:.0f}"
        for y in range(2021, 2027)))
    log(f"WEEK {name} wk2374_n={len(w)} wk_mean={w.mean():.5f} wk_sd={w.std(ddof=1):.5f} wk_t_vs0={t_w:.3f} "
        f"wkfri_n={nfri} wkfri_mean={wf.mean():.5f} wkfri_sd={wf.std(ddof=1):.5f} wkfri_t_vs0={t_wf:.3f} "
        f"daily_mean={ret.mean():.6f} daily_sd={ret.std(ddof=1):.5f}")
    log(f"ROLL252 {name} n={len(roll)} med={np.median(roll):+.4f} p10={np.percentile(roll,10):+.4f} "
        f"p90={np.percentile(roll,90):+.4f} min={roll.min():+.4f} max={roll.max():+.4f} frac_pos={(roll>0).mean():.4f}")

# 差值（日收益配对 t）
def daily_ret(mask):
    return np.array([Rc[t, mask[t]].mean() if mask[t].any() else 0.0
                     for t in range(s0, e0+1)])
rets = {k: daily_ret(m) for k, m in masks.items()}
for a, b in [("B_nost", "A_eqw2374"), ("C_k2filt", "D_k2all"), ("A_eqw2374", "D_k2all"),
             ("B_nost", "C_k2filt")]:
    diff = rets[a] - rets[b]
    t = float(stats.ttest_1samp(diff, 0).statistic)
    log(f"DIFF {a}_minus_{b} terminal_ratio={res[a]['terminal']/res[b]['terminal']:.4f} "
        f"terminal_diff={res[a]['terminal']-res[b]['terminal']:+.4f} "
        f"daily_diff_mean={diff.mean():+.6f} daily_paired_t={t:.3f} n={nd}")
    res[f"diff_{a}_minus_{b}"] = dict(ratio=res[a]['terminal']/res[b]['terminal'],
                                      daily_diff_mean=float(diff.mean()), paired_t=t)

# 漏斗：A 口径逐级
win = slice(s0, e0+1)
log(f"FUNNEL window_days={nd} main_stockdays={int(main.sum()*nd)} "
    f"traded_stockdays={int((main & traded)[win].sum())} "
    f"bad_excluded_stockdays={int((main & traded & bad)[win].sum())} "
    f"A_stockdays={res['A_eqw2374']['stockdays']} "
    f"st_excluded_from_A={int((main & traded & ~bad & ISST)[win].sum())} "
    f"B_stockdays={res['B_nost']['stockdays']} "
    f"valid_not_traded_stockdays={int((main & valid_k2 & ~traded)[win].sum())} "
    f"D_stockdays={res['D_k2all']['stockdays']}")
log("K2_REF local=~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/K1K2/k2_report.md "
    "ALL_gross=1.3631 mdd=-0.3079 FILT_gross=1.5202 mdd=-0.2963 "
    "ALL_segs=1.2165/1.1205 FILT_segs=1.2701/1.1969 wkfri_t_ALL=0.87 wkfri_t_FILT=1.08 nfri=283")
log("NOTE gross_no_cost daily_rebalance; A=2374口径含ST含低价; B=逐日剔isST; "
    "C/D仅K2对账(valid不要求V>0,C另Cf>=3); 不称过线候选; 滚动252为诊断非样本外")

nav_df = pd.DataFrame(dict(date=dts, **{k: navs[k] for k in masks}))
nav_df.to_csv(f"{HERE}/daily_nav.csv", index=False)
log(f"DAILY_NAV_CSV rows={len(nav_df)} {dts[0]}..{dts[-1]} "
    + " ".join(f"{k}_last={navs[k][-1]:.4f}" for k in masks))

results = dict(panel=dict(T=T, N=N, first=days[0], last=days[-1], main=int(main.sum()),
                          nav_start=days[s0], nav_end=days[e0], ndays=nd),
               trials="4 definitions (1 primary + 1 nost + 2 K2 reconcile), no param search, gross",
               universe=dict(last_traded_before_end=n_early_end,
                             no_trade_in_window=n_no_in,
                             never_traded_in_panel=n_never_any),
               series=res)
with open(f"{HERE}/results.json", "w") as fh:
    json.dump(results, fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json {HERE}/daily_nav.csv")
