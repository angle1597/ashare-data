#!/usr/bin/env python3
"""5406 退市股样本核对: 9y面板(3446主板,2018-01-02..2026-12-08)含退市股数量、
逐年/最后成交日分布、退市前最后20日价格/量特征、引擎处理方式(5402 W4与62冷池
代码核查结论以数字复核: Cf前填/卖出顺延/到期强制), 及剔除退市股对等权基准的偏差。
退市标记=meta.csv outDate非空(5339锚203只,曾成交175只为2020-09起v2面板口径,
本项9y面板口径不同,单独报); delisted.json作交叉核对。官方退市名单本地无=未核实;
退市后回收价值本地无=未核实(写零仅为上界情景)。formal_pass=0,新增试验0。"""
import csv, json, os
from collections import Counter
import numpy as np

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_9y.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
b = np.load(f"{W}/bs_aligned_9y.npz", allow_pickle=False)
ISST = b["isST"].astype(bool); AMT = b["amt"].astype(float)
assert list(b["days"]) == days and list(b["syms"]) == syms
assert (T, N) == (2167, 3446) and days[0] == "2018-01-02" and days[-1] == "2026-12-08"
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
assert main.all()

meta = {}
with open(f"{W}/data/meta.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        meta[r["code"].replace(".", "")] = r
delist_idx = [i for i, s in enumerate(syms) if meta.get(s, {}).get("outDate")]
unknown = [s for s in syms if s not in meta]
dj = json.load(open(f"{W}/delisted.json", encoding="utf-8"))
print(f"panel T={T} N={N} {days[0]}..{days[-1]} meta_rows={len(meta)} meta_missing_in_panel={len(unknown)}")
print(f"FUNNEL outDate_delist_mark={len(delist_idx)} (5339锚203) delisted_json={len(dj)} "
      f"json_not_in_meta_mark={sum(1 for s in dj if s not in {syms[i] for i in delist_idx})} "
      f"meta_mark_not_in_json={sum(1 for i in delist_idx if syms[i] not in dj)} "
      f"json_date_mismatch={sum(1 for i in delist_idx if syms[i] in dj and dj[syms[i]] != meta[syms[i]]['outDate'])}")
assert len(delist_idx) == 203

traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
last_idx = np.full(N, -1)
for i in range(N):
    w = np.where(traded[:, i])[0]
    if len(w): last_idx[i] = w[-1]
ever = [i for i in delist_idx if last_idx[i] >= 0]
never = [i for i in delist_idx if last_idx[i] < 0]
print(f"FUNNEL delist_ever_traded_9y={len(ever)} never_traded_9y={len(never)} "
      f"(5339 v2面板2020-09起曾成交175; 9y自2018起口径不同) never={[syms[i] for i in never]}")
assert len(ever) + len(never) == 203
# v2口径复核: 2020-09-28起曾成交应=175
t_v2 = days.index("2020-09-28")
ever_v2 = sum(1 for i in delist_idx if traded[t_v2:, i].any())
print(f"RECONCILE ever_traded_since_2020-09-28={ever_v2} (5339锚175)")
assert ever_v2 == 175

print("YEAR outDate_mark ever_traded_9y last_trade_in_outYear never")
for y in sorted({meta[syms[i]]["outDate"][:4] for i in delist_idx}):
    ds = [i for i in delist_idx if meta[syms[i]]["outDate"].startswith(y)]
    ev = [i for i in ds if last_idx[i] >= 0]
    same = sum(1 for i in ev if days[last_idx[i]][:4] == y)
    print(f"YEAR {y} mark={len(ds)} ever={len(ev)} last_in_year={same} never={len(ds)-len(ev)}")
lc = Counter(days[last_idx[i]][:4] for i in ever)
print("LAST_TRADE_YEAR", dict(sorted(lc.items())), f"never={len(never)}")
gaps = np.array([(np.datetime64(meta[syms[i]]["outDate"]) - np.datetime64(days[last_idx[i]])).astype(int) for i in ever], float)
print(f"GAP last_trade_to_outDate_days med={np.median(gaps):.0f} p10={np.percentile(gaps,10):.0f} "
      f"p90={np.percentile(gaps,90):.0f} max={gaps.max():.0f} neg={int((gaps<0).sum())} "
      f"outDate_after_panel_end={sum(1 for i in delist_idx if meta[syms[i]]['outDate']>days[-1])}")

# ---- 最后20日特征: 最后20个成交观测 + 最后20个面板日 ----
def feats(idxs, label):
    r20, r5, px, amt20, amtratio, ld95, ld49, frac20, stfrac, lt3, lt1 = [], [], [], [], [], [], [], [], [], 0, 0
    for i in idxs:
        li = last_idx[i]; w = np.where(traded[:li+1, i])[0]
        if len(w) < 21: continue
        c = C[w, i]
        r20.append(c[-1]/c[-21]-1); r5.append(c[-1]/c[-6]-1); px.append(c[-1])
        a = AMT[w, i]
        amt20.append(np.nanmedian(a[-20:]))
        if len(w) >= 80 and np.nanmedian(a[-80:-20]) > 0:
            amtratio.append(np.nanmedian(a[-20:])/np.nanmedian(a[-80:-20]))
        rr = c[-20:]/c[-21:-1]-1
        ld95.append(int((rr <= -0.095).sum())); ld49.append(int((rr <= -0.049).sum()))
        frac20.append(traded[max(0,li-19):li+1, i].mean())
        stfrac.append(ISST[w[-20:], i].mean())
        lt3 += c[-1] < 3; lt1 += c[-1] < 1
    q = lambda x, p=50: float(np.percentile(x, p))
    print(f"{label} n={len(r20)} ret20_med={q(r20):.4f} ret20_p10={q(r20,10):.4f} ret20_p90={q(r20,90):.4f} "
          f"ret5_med={q(r5):.4f} last_px_med={q(px):.2f} last_px_lt3={lt3} lt1={lt1} "
          f"amt20_med_yuan={q(amt20):.3e} amt_ratio_vs_prior60_med={q(amtratio):.3f}(n={len(amtratio)}) "
          f"limitdown95_days_med={q(ld95):.0f} mean={np.mean(ld95):.2f} ld49_mean={np.mean(ld49):.2f} "
          f"traded_frac_last20panel_med={q(frac20):.2f} isST_frac_med={q(stfrac):.2f} isST_frac_mean={np.mean(stfrac):.3f}")
    return r20
r20d = feats(ever, "LAST20 delisted_ever")
surv = [i for i in range(N) if i not in set(delist_idx) and traded[-20:, i].any() and last_idx[i] >= T-20]
feats(surv, "LAST20 survivor_at_panel_end(非同期对照,仅量级)")

# ---- 引擎处理复核: 前填格数 / 顺延永不到达 / 62到期强制 ----
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
after = sum(T-1-last_idx[i] for i in ever)
print(f"ENGINE ffill_cells_after_last_trade_delisted={after} share_of_panel={after/(T*N)*100:.2f}% "
      f"R_eq0_there=100%(前填价不变,5402/62同式Cf) elig_requires_traded=退市后不再入选(5402 valid/62 traded门)")
# 若在最后成交日前k日买入、计划卖出日在最后成交日之后: 5402 exit_day=None->整笔跳过(资本即时回收,真实锁定未计)
# 62: t==e强制按P(前填冻结价)结算, 槽位占用至窗末
for k in (1, 5, 10, 20):
    stuck = sum(1 for i in ever if last_idx[i] >= k)  # 买入日存在且卖出计划越过最后成交
    # 买入日(最后成交前k个成交观测)当时满足主线粗门(非ST/价>=3)的只数=真实可能买入后被锁
    elig_buy = 0
    for i in ever:
        w = np.where(traded[:last_idx[i]+1, i])[0]
        if len(w) > k:
            t = w[-1-k]
            elig_buy += bool(not ISST[t, i] and C[t, i] >= 3)
    print(f"ENGINE buy_{k}tradedObs_before_last_then_exit_after: n={stuck} elig_nonST_pxge3_at_buy={elig_buy} "
          f"5402_exit=None_dropped={stuck} 62_forced_settle_at_ffill_price_at_window_end={stuck} writeoff_not_booked={stuck}")

# ---- 等权基准偏差: 含退市 vs 剔除曾退市 vs 含退市+消失日写零(上界) ----
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
is_del = np.zeros(N, bool); is_del[delist_idx] = True
def ew(mask_cols, label, writeoff=False):
    m = valid & mask_cols[None, :]
    Rm = np.where(m, R, np.nan)
    if writeoff:  # 最后成交次日记-100%一次(回收价值未核实,上界情景), 之后不计
        for i in ever:
            if last_idx[i]+1 < T: Rm[last_idx[i]+1, i] = -1.0
    with np.errstate(invalid="ignore"):
        daily = np.nanmean(Rm[1:], axis=1)
    daily = np.nan_to_num(daily)
    term = float(np.prod(1+daily)); dd = float((np.cumprod(1+daily)/np.maximum.accumulate(np.cumprod(1+daily))-1).min())
    yr = {}
    for y in range(2018, 2027):
        idx = [t-1 for t in range(1, T) if days[t].startswith(str(y))]
        yr[y] = round(float(np.prod(1+daily[idx])), 4)
    print(f"EW {label} terminal={term:.4f} maxdd={dd:.4f} yearly={yr}")
    return term, yr
t_all, y_all = ew(main, "incl_delisted_ffill_frozen")
t_ex, y_ex = ew(main & ~is_del, "excl_ever_delisted_survivorship")
t_wo, y_wo = ew(main, "incl_delisted_writeoff_minus100pct_upperbound", writeoff=True)
elig = main[None, :] & traded & ~ISST & (Cf >= 3) & valid
# 主线可入选池中退市股占比(逐年: 非ST价>=3成交格)
for y in range(2018, 2027):
    idx = [t for t in range(T) if days[t].startswith(str(y))]
    tot = elig[idx].sum(); dl = elig[idx][:, is_del].sum()
    print(f"ELIG {y} elig_cells={int(tot)} delisted_elig_cells={int(dl)} share={dl/max(tot,1)*100:.2f}%")
print(f"BIAS excl_vs_incl_terminal_ratio={t_ex/t_all:.4f} writeoff_vs_incl_ratio={t_wo/t_all:.4f} "
      f"excl_minus_writeoff_ratio={t_ex/t_wo:.4f}")
print("CAVEAT 官方退市名单本地无=未核实; meta快照日期未核实; 同时缺席面板与meta者未核实; "
      "退市后回收价值未核实(写零为上界); 最后20日=最后20个成交观测(停牌跨度未单列); "
      "幸存者对照为面板末非同期,仅量级; EW为日等权再平衡、无成本、|R|>25%剔除")
print("formal_pass=0 新增试验0")
assert t_ex > t_all > t_wo  # 剔除退市抬高基准, 写零压低: 方向断言
