"""4873 市场状态分段(只记录,formal_pass=0).

题面:按沪深300 MA60上下、波动分位分三档看候选终值与命中率,对照等权基准.
本地无沪深300指数文件(已查 ~/workspace 无 hs300/csi300 指数序列文件),
沪深300本身未核实;代理=主板等权指数:每日全主板有成交股 close/prev_close-1
等权均值(clip[-0.11,0.11]防复权异常),累乘成指数点位.不得冒充沪深300.
状态事前可知:形成日t收盘后判定,只用<=t数据:
 trend = 代理指数[t] vs MA60(<=t的60日均值) 上/下;
 vol20 = 代理日收益近20日std(<=t); vol_pct = vol20在<=t全部历史vol20中的
         分位(扩张窗,含当期,事前可知);高波=vol_pct>=0.5.
三档(预先定义,不选优): A=MA60上+低波, B=混合(上+高波 或 下+低波),
 C=MA60下+高波.另附2x2与波动三分位作记录,不作择优/阈值扫描.
候选=冷门池v2(4864冻结近似:周末形成,isST=0 fail-closed,close>=3,
 epsTTM>0 PIT,近20日换手分位<=20%);对照=同形成日全池等权(base_all).
T+1:open[t+1]买,close[t+10]卖;命中=收益>=50%;成本0.25/0.5/1%三档;
封板(一字涨停近似)与缺失剔除计数;终值=该档周等权净收益(0.5%成本)
按周序连乘(周频10日持有重叠,描述性,非可执行组合净值),另报单笔中位/p10/p90.
两段=形成周时间前后半(在有状态周内);按周t=周序列t(重叠,t偏乐观).
trial:本项1个冻结定义,无扫描;累计精确数未核实.
"""
import sys, os, math
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import numpy as np, pandas as pd
from collections import Counter

WS = os.path.expanduser("~/workspace")
DAILY = os.environ.get("ASHARE_DAILY", f"{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
FIN = os.environ.get("ASHARE_FIN", f"{WS}/ashare-data/research/data/cache_fin_bs.parquet")
COSTS = (0.0025, 0.005, 0.01)
GROUPS = ("cold", "base_all")

d = pd.read_csv(DAILY, usecols=["date", "code", "open", "high", "low", "close",
                                "volume", "prev_close", "isST", "turnover"],
                dtype={"code": str})
d["code"] = d["code"].str.zfill(6); d["date"] = pd.to_datetime(d["date"])
print(f"DAILY rows={len(d)} dates={d.date.min().date()}..{d.date.max().date()} "
      f"ndates={d.date.nunique()} codes={d.code.nunique()}")
miss = d[d.isST.isna()]
print(f"ISST_MISSING rows={len(miss)} "
      f"range={(str(miss.date.min().date())+'..'+str(miss.date.max().date())) if len(miss) else 'none'} "
      f"policy=fail_closed_exclude")
print("HS300_INDEX_FILE=none_found_locally 沪深300=未核实 proxy=主板等权指数")

def piv(col):
    return d.pivot_table(index="date", columns="code", values=col, aggfunc="last").sort_index()
panels = {c: piv(c) for c in ["open", "high", "low", "close", "volume", "prev_close", "isST", "turnover"]}
dates = list(panels["close"].index); codes = list(panels["close"].columns)
T, N = panels["close"].shape
O, H, L, C, V, PC, ST, TO = [panels[c].values.astype(float)
                             for c in ["open", "high", "low", "close", "volume", "prev_close", "isST", "turnover"]]
print(f"PANEL T={T} N={N} {dates[0].date()}..{dates[-1].date()} delisted_included=未核实(数据内全部代码)")

# --- 代理等权指数与事前状态 ---
with np.errstate(invalid="ignore", divide="ignore"):
    stk_ret = np.where(np.isfinite(C) & np.isfinite(PC) & (PC > 0) & (V > 0),
                       np.clip(C / PC - 1, -0.11, 0.11), np.nan)
ew_ret = np.nanmean(stk_ret, axis=1)
ew_n = np.isfinite(stk_ret).sum(axis=1)
level = np.cumprod(1 + np.where(np.isfinite(ew_ret), ew_ret, 0.0)) * 1000.0
ma60 = pd.Series(level).rolling(60).mean().values
vol20 = pd.Series(ew_ret).rolling(20).std(ddof=1).values
vol_pct = np.full(T, np.nan)
hist = []
for i in range(T):  # 扩张窗分位,只用<=i
    if np.isfinite(vol20[i]):
        hist.append(vol20[i])
        vol_pct[i] = float(np.mean(np.array(hist) <= vol20[i]))
print(f"PROXY ew_n_med={np.median(ew_n):.0f} level_last={level[-1]:.1f} "
      f"ma60_avail_from={dates[int(np.argmax(np.isfinite(ma60)))].date()} "
      f"vol20_med={np.nanmedian(vol20):.4f}")

fin = pd.read_parquet(FIN)
fin["code6"] = fin["code"].astype(str).str[-6:]
fin["pubDate"] = pd.to_datetime(fin["pubDate"], errors="coerce")
fin["epsTTM"] = pd.to_numeric(fin["epsTTM"], errors="coerce")
fin = fin.dropna(subset=["pubDate"]).sort_values(["code6", "pubDate"])
print(f"FIN rows={len(fin)} codes={fin.code6.nunique()} pubDate={fin.pubDate.min().date()}..{fin.pubDate.max().date()}")
fin_by = {c: (g.pubDate.values.astype("datetime64[ns]").astype(np.int64), g.epsTTM.values.astype(float))
          for c, g in fin.groupby("code6")}

iso = pd.DataFrame({"date": dates})
iso["key"] = [f"{x.isocalendar()[0]}-W{x.isocalendar()[1]:02d}" for x in dates]
form_idx = [int(g.index.max()) for _, g in iso.groupby("key", sort=True)]
form_idx = [t for t in form_idx if t >= 20 and t + 10 < T]
print(f"FORMATIONS weeks={len(form_idx)} first={dates[form_idx[0]].date()} last={dates[form_idx[-1]].date()}")

to_f = np.where(np.isfinite(TO), TO, 0.0); to_n = np.isfinite(TO).astype(float)
cs = np.vstack([np.zeros((1, N)), np.cumsum(to_f, 0)])
cn = np.vstack([np.zeros((1, N)), np.cumsum(to_n, 0)])
def to20(t):
    s = cs[t + 1] - cs[t - 19]; n = cn[t + 1] - cn[t - 19]
    return np.where(n >= 15, s / np.maximum(n, 1), np.nan)

def eps_at(t):
    ts = np.datetime64(dates[t]).astype("datetime64[ns]").astype(np.int64)
    out = np.full(N, np.nan)
    for j, c in enumerate(codes):
        if c in fin_by:
            pdts, eps = fin_by[c]
            k = np.searchsorted(pdts, ts, side="right") - 1
            if k >= 0:
                out[j] = eps[k]
    return out

def evaluate(t, idx):
    e, x = t + 1, t + 10
    if len(idx) == 0:
        return dict(formed=0, sealed=0, dropped=0, used=0, hits=0), np.array([])
    with np.errstate(invalid="ignore", divide="ignore"):
        sealed = (O[e, idx] / PC[e, idx] - 1 >= 0.095) & (O[e, idx] >= H[e, idx] * 0.999) \
                 & (L[e, idx] >= O[e, idx] * 0.999)
    sealed = np.where(np.isfinite(sealed), sealed, False)
    ok = (~sealed) & np.isfinite(O[e, idx]) & (O[e, idx] > 0) & np.isfinite(C[x, idx]) \
         & (C[x, idx] > 0) & (V[e, idx] > 0) & (V[x, idx] > 0)
    used = idx[ok]
    r = C[x, used] / O[e, used] - 1 if len(used) else np.array([])
    return (dict(formed=int(len(idx)), sealed=int(sealed.sum()),
                 dropped=int((~ok & ~sealed).sum()), used=int(len(used)),
                 hits=int((r >= 0.50).sum())), r)

recs = []; funnel_tot = Counter(); ret_store = []
for t in form_idx:
    traded = np.isfinite(C[t]) & (V[t] > 0)
    st_ok = traded & np.isfinite(ST[t]) & (ST[t] == 0)
    price_ok = st_ok & (C[t] >= 3)
    eps = eps_at(t)
    eps_ok = price_ok & np.isfinite(eps) & (eps > 0)
    tv = to20(t)
    cand = np.where(eps_ok & np.isfinite(tv))[0]
    if len(cand):
        ranks = pd.Series(tv[cand]).rank(pct=True).values
        cold = cand[ranks <= 0.20]
    else:
        cold = cand
    stages = dict(traded=int(traded.sum()), nonST=int(st_ok.sum()), price3=int(price_ok.sum()),
                  eps_pos=int(eps_ok.sum()), to20_avail=int(len(cand)), pool=int(len(cold)))
    funnel_tot.update(stages)
    above = bool(level[t] >= ma60[t]) if np.isfinite(ma60[t]) else None
    hivol = bool(vol_pct[t] >= 0.5) if np.isfinite(vol_pct[t]) else None
    if above is None or hivol is None:
        regime = "NA"
    elif above and not hivol:
        regime = "A_up_lowvol"
    elif (not above) and hivol:
        regime = "C_down_hivol"
    else:
        regime = "B_mixed"
    rec = dict(t=t, date=dates[t], year=dates[t].year, regime=regime,
               above=("up" if above else "down") if above is not None else "NA",
               hivol=("hivol" if hivol else "lowvol") if hivol is not None else "NA",
               vol_pct=vol_pct[t], vol20=vol20[t],
               level_vs_ma60=(level[t] / ma60[t] - 1) if np.isfinite(ma60[t]) else np.nan,
               **stages)
    store = {}
    for g, idx in dict(cold=cold, base_all=np.where(price_ok)[0]).items():
        cnt, r = evaluate(t, idx)
        store[g] = r
        for k, v in cnt.items():
            rec[f"{g}_{k}"] = v
        rec[f"{g}_hitrate"] = cnt["hits"] / cnt["used"] if cnt["used"] else np.nan
        rec[f"{g}_meanret"] = float(np.mean(r)) if len(r) else np.nan
        for c in COSTS:
            rec[f"{g}_hits_c{c}"] = int((((1 + r) * (1 - c) - 1) >= 0.50).sum()) if len(r) else 0
    recs.append(rec); ret_store.append(store)

R = pd.DataFrame(recs)
print("FUNNEL_TOTAL stock_weeks " + " ".join(f"{k}={funnel_tot[k]}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))
print("FUNNEL_MEDIAN_PER_WEEK " + " ".join(f"{k}={R[k].median():.1f}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))
for g in GROUPS:
    print(f"EXEC {g} formed={int(R[g+'_formed'].sum())} sealed_excluded={int(R[g+'_sealed'].sum())} "
          f"dropped_missing={int(R[g+'_dropped'].sum())} used={int(R[g+'_used'].sum())}")
print("REGIME_WEEKS " + " ".join(f"{k}={v}" for k, v in R.regime.value_counts().sort_index().items()))

def tstat(s):
    s = pd.Series(s).dropna()
    if len(s) < 2 or s.std(ddof=1) == 0:
        return np.nan
    return float(s.mean() / (s.std(ddof=1) / math.sqrt(len(s))))

def segment(label, mask):
    g = R[mask]
    if len(g) == 0:
        print(f"SEG {label} weeks=0"); return
    idxs = list(g.index)
    out = [f"SEG {label} weeks={len(g)} {g.date.min().date()}..{g.date.max().date()}"]
    for grp in GROUPS:
        used = int(g[grp + "_used"].sum()); hits = int(g[grp + "_hits"].sum())
        r = np.concatenate([ret_store[i][grp] for i in idxs]) if idxs else np.array([])
        wk_net = (1 + g[grp + "_meanret"]) * (1 - 0.005) - 1
        term = float(np.prod(1 + wk_net.dropna()))
        out.append(f"{grp}:hits={hits}/{used} hitrate={hits/used if used else float('nan'):.6f} "
                   f"trade_med={np.median(r):.4f} p10={np.quantile(r,0.10):.4f} p90={np.quantile(r,0.90):.4f} "
                   f"mean={r.mean():.4f} wk_mean_net0.5={wk_net.mean():.4f} t={tstat(wk_net):.2f} "
                   f"term_compound_net0.5={term:.4f}")
        for c in COSTS:
            ch = int(g[f"{grp}_hits_c{c}"].sum())
            out.append(f"  cost{c:.4f}:{grp}_hits={ch} hitrate={ch/used if used else float('nan'):.6f}")
    diff = ((1 + g.cold_meanret) - (1 + g.base_all_meanret)) * (1 - 0.005)
    out.append(f"wk_diff_cold-base_net0.5 mean={diff.mean():.4f} t={tstat(diff):.2f} "
               f"hitrate_diff={(g.cold_hitrate-g.base_all_hitrate).mean():.6f} "
               f"t={tstat(g.cold_hitrate-g.base_all_hitrate):.2f}")
    print("\n".join(out))

print()
segment("OVERALL_all_weeks", R.regime.notna())
has = R.regime != "NA"
segment("HAS_REGIME", has)
for reg in ["A_up_lowvol", "B_mixed", "C_down_hivol"]:
    segment(f"REGIME_{reg}", R.regime == reg)
for ab in ["up", "down"]:
    for hv in ["lowvol", "hivol"]:
        segment(f"CELL_{ab}_{hv}", (R.above == ab) & (R.hivol == hv))
# 波动三分位(记录,不择优):用事前vol_pct切 1/3,2/3
segment("VOLPCT_low_third", has & (R.vol_pct < 1/3))
segment("VOLPCT_mid_third", has & (R.vol_pct >= 1/3) & (R.vol_pct < 2/3))
segment("VOLPCT_high_third", has & (R.vol_pct >= 2/3))
# 两段(有状态周内时间前后半) x 三档
Rh = R[has].reset_index(drop=True)
half = len(Rh) // 2
print(f"\nHALVES has_regime_weeks={len(Rh)} half={half} "
      f"seg1={Rh.date.iloc[0].date()}..{Rh.date.iloc[half-1].date()} "
      f"seg2={Rh.date.iloc[half].date()}..{Rh.date.iloc[-1].date()}")
orig_idx = list(R[has].index)
for lab, pos in [("SEG1", range(0, half)), ("SEG2", range(half, len(Rh)))]:
    sel = [orig_idx[i] for i in pos]
    segment(f"{lab}_all", R.index.isin(sel))
    for reg in ["A_up_lowvol", "B_mixed", "C_down_hivol"]:
        segment(f"{lab}_{reg}", R.index.isin(sel) & (R.regime == reg))
print("\nMAXDD overlapping_weekly_10d_holds=不适用/未核实(非单一组合净值;终值连乘为描述性)")
print("TRIALS this_item=1 frozen_definition no_scan cumulative_exact=未核实")
print("FORMAL_PASS=0")
