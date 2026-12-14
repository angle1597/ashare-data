#!/usr/bin/env python3
"""2430 主板等权基准（K2口径）逐年收益与最大回撤表，作所有策略统一对照组。

K2口径定义（复用2379对账口径C/D + 2394等权口径A，不新造定义）：
宇宙: cache_full5_v2 面板 N=3446，主板前缀 600/601/603/605/000/001/002/003
  main=3446，含退市（面板内保留，不按当前ST名称删历史，防幸存者偏差）。
价格/复权: C=面板调整价收盘，Cf=C前向填充（停牌日沿用），R[t]=Cf[t]/Cf[t-1]-1，
  bad=|R|>25%，Rc=bad置0；raw价为 bs_aligned_v2 的 close_bs，本基准不用raw，
  故 Cf>=3 是调整价门槛、不是 raw价>=3（与策略elig的raw>=3不同，见report差异表）。
ST: bs_aligned_v2 isST 逐日真实标记（point-in-time，当日isST）。
K2_ALL (D, 主对照): main & valid，valid=C有限 & ~bad（不要求V>0，含ST含低价）。
K2_FILT(C, 过滤版): main & valid & ~isST & Cf>=3。
对账 A_eqw2374(=2394全宇宙等权): main & traded & ~bad，traded=C有限&V>0（含ST含低价）。
对账 B_nost: A 再逐日剔 isST。2394奇/偶等权=A口径限代码末位奇/偶子宇宙。
日收益=当日成分Rc算术均值，净值=cumprod(1+日收益)，每日收盘等权再平衡，
区间2021-01-04..2026-11-30（含首日当日收益，基期=前一日收盘净值1）。
成本: 未扣（毛基准，gross）；策略对照时须注明策略已扣成本而基准未扣。
逐年因子=年内日收益连乘；年内回撤以年首前一日净值为峰值种子；
逐年波动=年内日收益sd(ddof=1)及年化 sd*sqrt(252)。两段同理。
复现assert: 与2379 output四口径终值/回撤/两段/逐年（4位小数）及2394等权
全/奇/偶终值逐项对账，任一不符即报错退出。无参数搜索、无种子。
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
ISST = bs["isST"].astype(bool)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
dts = days[s0:e0+1]; nd = len(dts)
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
    f"nav={days[s0]}..{days[e0]} ndays={nd}")
log("TRIALS definitions=6 (2_k2_primary+filt + A/B_reconcile + odd/even_eqw2394) "
    "param_search=0 seeds=0 costs=none_gross")

last_tr = np.full(N, -1)
for i in range(N):
    idx = np.where(traded[:, i])[0]
    if len(idx): last_tr[i] = idx[-1]
n_early = int(((last_tr < e0) & main & (last_tr >= s0)).sum())
inwin = traded[s0:e0+1].any(0)
log(f"UNIVERSE main={int(main.sum())} odd={int((main&(parity==1)).sum())} "
    f"even={int((main&(parity==0)).sum())} "
    f"last_traded_before_{days[e0]}_and_traded_in_window={n_early} "
    f"no_trade_in_window={int((main & ~inwin).sum())} "
    f"never_traded_in_panel={int((main & ~traded.any(0)).sum())} "
    f"st_stockdays_in_window={int(ISST[s0:e0+1][:, main].sum())}")

valid = np.isfinite(C) & ~bad
masks = {
    "K2_ALL":    main & valid,
    "K2_FILT":   main & valid & ~ISST & (Cf >= 3),
    "A_eqw2374": main & traded & ~bad,
    "B_nost":    main & traded & ~bad & ~ISST,
    "EQW_odd2394":  main & (parity == 1)[None, :] & traded & ~bad,
    "EQW_even2394": main & (parity == 0)[None, :] & traded & ~bad,
}
for k in masks: masks[k] = masks[k] & (np.arange(T)[:, None] > 0)

def series(mask):
    cnt = mask[s0:e0+1].sum(1)
    ret = np.array([Rc[t, mask[t]].mean() if mask[t].any() else 0.0
                    for t in range(s0, e0+1)])
    return cnt, ret, np.cumprod(1 + ret)

def mdd_info(nav, base=1.0):
    ext = np.concatenate([[base], nav])
    dd = ext / np.maximum.accumulate(ext) - 1
    tr = int(np.argmin(dd)); pk = int(np.argmax(ext[:tr+1]))
    dates = [dts[0] + "(base-1d)"] + dts
    return float(dd[tr]), dates[pk], dates[tr]

def wk2374(nav):
    wk = pd.Series(dts).str[:4] + "-" + pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
    groups = list(wk.groupby(wk).indices.values())
    ext = np.concatenate([[1.0], nav])
    return np.array([ext[idx[-1]+1]/ext[idx[0]] - 1 for idx in groups])

def wk_fri(nav):
    dow = pd.to_datetime(dts).dayofweek.values
    idx = [i for i in range(nd) if dow[i] == 4]
    pts = nav[idx]
    return pts[1:]/pts[:-1] - 1, len(idx)-1

def block_stats(ret, nav, idx):
    """段内: 因子/回撤(段首前日种子)/日均/日sd/年化波动/成分外信息。"""
    base = nav[idx[0]-1] if idx[0] > 0 else 1.0
    seg = np.concatenate([[base], nav[idx]])
    mdd = float((seg/np.maximum.accumulate(seg) - 1).min())
    r = ret[idx]
    return dict(factor=float(nav[idx[-1]]/base), ret=float(nav[idx[-1]]/base-1),
                mdd=mdd, nav_end=float(nav[idx[-1]]), ndays=len(idx),
                daily_mean=float(r.mean()), daily_sd=float(r.std(ddof=1)),
                ann_vol=float(r.std(ddof=1)*np.sqrt(252)),
                best_day=float(r.max()), worst_day=float(r.min()),
                pos_frac=float((r > 0).mean()))

res, navs, rets = {}, {}, {}
for name, mask in masks.items():
    cnt, ret, nav = series(mask); navs[name] = nav; rets[name] = ret
    mdd, pk, tr = mdd_info(nav)
    w = wk2374(nav); wf, nfri = wk_fri(nav)
    yrs = {}
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if int(x[:4]) == y]
        yrs[y] = block_stats(ret, nav, idx)
        yrs[y]["cnt_mean"] = float(cnt[idx].mean())
    segs = {}
    for lab, (y0, y1) in {"2021-23": (2021, 2023), "2024-26": (2024, 2026)}.items():
        idx = [i for i, x in enumerate(dts) if y0 <= int(x[:4]) <= y1]
        segs[lab] = block_stats(ret, nav, idx)
    roll = nav[252:]/nav[:-252] - 1
    # 成分进出诊断: 相邻日新进成分均值(说明每日再平衡不可零成本复制)
    mw = mask[s0:e0+1]
    churn_in = float((mw[1:] & ~mw[:-1]).sum(1).mean())
    churn_out = float((~mw[1:] & mw[:-1]).sum(1).mean())
    res[name] = dict(stockdays=int(cnt.sum()), cnt_mean=float(cnt.mean()),
                     cnt_min=int(cnt.min()), cnt_max=int(cnt.max()),
                     terminal=float(nav[-1]), mdd=mdd, mdd_peak=pk, mdd_trough=tr,
                     ann=float(nav[-1] ** (252/nd) - 1),
                     daily_mean=float(ret.mean()), daily_sd=float(ret.std(ddof=1)),
                     ann_vol=float(ret.std(ddof=1)*np.sqrt(252)),
                     wk_n=int(len(w)), wk_mean=float(w.mean()),
                     wk_sd=float(w.std(ddof=1)),
                     wk_t_vs0=float(stats.ttest_1samp(w, 0).statistic),
                     wkfri_n=int(nfri), wkfri_mean=float(wf.mean()),
                     wkfri_sd=float(wf.std(ddof=1)),
                     wkfri_t_vs0=float(stats.ttest_1samp(wf, 0).statistic),
                     churn_in_mean=churn_in, churn_out_mean=churn_out,
                     segs=segs, yrs={str(k): v for k, v in yrs.items()},
                     roll252=dict(n=int(len(roll)), med=float(np.median(roll)),
                                  p10=float(np.percentile(roll, 10)),
                                  p90=float(np.percentile(roll, 90)),
                                  min=float(roll.min()), max=float(roll.max()),
                                  frac_pos=float((roll > 0).mean())))
    r = res[name]
    log(f"{name} stockdays={r['stockdays']} cnt_mean={r['cnt_mean']:.1f} "
        f"cnt_range={r['cnt_min']}..{r['cnt_max']} terminal={r['terminal']:.4f} "
        f"ann252={r['ann']:.4f} mdd={r['mdd']:.4f} peak={pk} trough={tr} "
        f"daily_mean={r['daily_mean']:.6f} daily_sd={r['daily_sd']:.5f} "
        f"ann_vol={r['ann_vol']:.4f} churn_in/day={churn_in:.1f} churn_out/day={churn_out:.1f}")
    for lab in ("2021-23", "2024-26"):
        s = segs[lab]
        log(f"SEG {name} {lab} f={s['factor']:.4f} ret={s['ret']:+.4f} mdd={s['mdd']:.4f} "
            f"daily_sd={s['daily_sd']:.5f} ann_vol={s['ann_vol']:.4f} n={s['ndays']}")
    for y in range(2021, 2027):
        s = yrs[y]
        log(f"YEAR {name} {y} f={s['factor']:.4f} ret={s['ret']:+.4f} mdd={s['mdd']:.4f} "
            f"nav_end={s['nav_end']:.4f} daily_mean={s['daily_mean']:+.6f} "
            f"daily_sd={s['daily_sd']:.5f} ann_vol={s['ann_vol']:.4f} "
            f"best={s['best_day']:+.4f} worst={s['worst_day']:+.4f} "
            f"pos_frac={s['pos_frac']:.4f} n={s['ndays']} cnt={s['cnt_mean']:.0f}")
    log(f"WEEK {name} wk2374_n={len(w)} wk_mean={w.mean():.5f} wk_sd={w.std(ddof=1):.5f} "
        f"wk_t_vs0={r['wk_t_vs0']:.3f} wkfri_n={nfri} wkfri_mean={wf.mean():.5f} "
        f"wkfri_sd={wf.std(ddof=1):.5f} wkfri_t_vs0={r['wkfri_t_vs0']:.3f}")
    log(f"ROLL252 {name} n={len(roll)} med={np.median(roll):+.4f} "
        f"p10={np.percentile(roll,10):+.4f} p90={np.percentile(roll,90):+.4f} "
        f"min={roll.min():+.4f} max={roll.max():+.4f} frac_pos={(roll>0).mean():.4f}")

for a, b in [("K2_FILT", "K2_ALL"), ("A_eqw2374", "K2_ALL"), ("B_nost", "A_eqw2374"),
             ("B_nost", "K2_FILT")]:
    diff = rets[a] - rets[b]
    t = float(stats.ttest_1samp(diff, 0).statistic)
    log(f"DIFF {a}_minus_{b} terminal_ratio={res[a]['terminal']/res[b]['terminal']:.4f} "
        f"terminal_diff={res[a]['terminal']-res[b]['terminal']:+.4f} "
        f"daily_diff_mean={diff.mean():+.6f} daily_paired_t={t:.3f} n={nd}")

win = slice(s0, e0+1)
log(f"FUNNEL window_days={nd} main_stockdays={int(main.sum()*nd)} "
    f"valid_stockdays={int((main & valid)[win].sum())} "
    f"K2_ALL_stockdays={res['K2_ALL']['stockdays']} "
    f"valid_st_or_lowCf_excluded={int((main & valid & (ISST | (Cf < 3)))[win].sum())} "
    f"K2_FILT_stockdays={res['K2_FILT']['stockdays']} "
    f"traded_stockdays={int((main & traded)[win].sum())} "
    f"bad_excluded_stockdays={int((main & traded & bad)[win].sum())} "
    f"A_stockdays={res['A_eqw2374']['stockdays']} "
    f"st_excluded_from_A={int((main & traded & ~bad & ISST)[win].sum())} "
    f"B_stockdays={res['B_nost']['stockdays']} "
    f"valid_not_traded_stockdays={int((main & valid & ~traded)[win].sum())}")

# ---- 复现 assert: 2379 output.txt 四口径 + 2394 等权全/奇/偶 (4位小数) ----
REF2379 = {  # name: (terminal, mdd, seg21-23, seg24-26, [逐年因子])
 "K2_ALL":    (1.3631, -0.3079, 1.2165, 1.1205, [1.2536, 0.9443, 1.0276, 1.0172, 1.3055, 0.8438]),
 "K2_FILT":   (1.5202, -0.2963, 1.2701, 1.1969, [1.2586, 0.9591, 1.0522, 1.0509, 1.3271, 0.8582]),
 "A_eqw2374": (1.3631, -0.3080, 1.2168, 1.1202, [1.2537, 0.9444, 1.0278, 1.0167, 1.3058, 0.8438]),
 "B_nost":    (1.3812, -0.3033, 1.2119, 1.1397, [1.2323, 0.9466, 1.0389, 1.0308, 1.3022, 0.8491]),
}
for name, (term, mdd, s1, s2, yf) in REF2379.items():
    r = res[name]
    assert round(r["terminal"], 4) == term, (name, r["terminal"], term)
    assert round(r["mdd"], 4) == mdd, (name, r["mdd"], mdd)
    assert round(r["segs"]["2021-23"]["factor"], 4) == s1, name
    assert round(r["segs"]["2024-26"]["factor"], 4) == s2, name
    for i, y in enumerate(range(2021, 2027)):
        assert round(r["yrs"][str(y)]["factor"], 4) == yf[i], (name, y)
    log(f"ASSERT2379 {name} terminal={term} mdd={mdd} segs={s1}/{s2} years_ok=6/6 PASS")
for name, term in [("A_eqw2374", 1.3631), ("EQW_odd2394", 1.3569), ("EQW_even2394", 1.3691)]:
    assert round(res[name]["terminal"], 4) == term, (name, res[name]["terminal"])
    log(f"ASSERT2394 {name} terminal={term} mdd={res[name]['mdd']:.4f} PASS")
# 逐年连乘=终值、两段连乘=终值 自洽
for name in masks:
    py = float(np.prod([res[name]["yrs"][str(y)]["factor"] for y in range(2021, 2027)]))
    ps = res[name]["segs"]["2021-23"]["factor"] * res[name]["segs"]["2024-26"]["factor"]
    assert abs(py - res[name]["terminal"]) < 1e-9 and abs(ps - res[name]["terminal"]) < 1e-9, name
log("ASSERT_CHAIN yearly_product=segment_product=terminal all6 PASS")
log("NOTE gross_no_cost daily_rebalance_close_to_close; K2_ALL含ST含低价不要求V>0; "
    "K2_FILT另剔isST且Cf>=3(调整价); A=2394等权口径(traded); 基准非可零成本复制组合; 不称过线候选")
log("ROLLING_OOS 未核实（基准全样本重算，滚动252仅诊断分布，非样本外）")

with open(f"{HERE}/results.json", "w") as fh:
    json.dump(dict(panel=dict(T=T, N=N, first=days[0], last=days[-1],
                              main=int(main.sum()), nav_start=days[s0],
                              nav_end=days[e0], ndays=nd),
                   trials="6 definitions, no param search, gross",
                   series=res), fh, ensure_ascii=False, indent=2)
with open(f"{HERE}/output.txt", "w") as fh:
    fh.write("\n".join(LINES) + "\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
