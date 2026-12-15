"""4864 冷门池入选标的10日+50%命中率对基率富集倍数(按周/两段/逐年,只记录).

机制先行:低换手=被忽视/流动性折价,价>=3+非ST+epsTTM>0剔困境尾部;
若冷门池真富集爆发股,其10日+50%命中率应高于同口径全池基率.
本项只测富集倍数,不作买信号,formal_pass=0.

冷门池定义出处(4807/4808,冻结近似v2,非62冻结规则复刻):
 每ISO周最后交易日t形成(t>=20且t+10存在);当日有成交->isST已知且=0
 (缺失fail-closed)->close>=3->pubDate<=t最近一期epsTTM>0(PIT)
 ->近20交易日平均换手(含t,>=15个非空)在eps合格且换手可用池内
 横截面分位<=20%.
基率分母脚本内同算:同一形成日全池(traded+isST=0+close>=3,不含eps/
 换手门),同入场/离场/封板剔除;不引用4672的0.2984%作分母(其为
 每日close[t]口径,仅作对照引用).对照组=eps合格非冷门(分位>20%)
 与eps合格池.
入场/离场(与4672(d)同口径):T+1次日开盘open[t+1]买入,close[t+10]
 卖出,命中=close[t+10]/open[t+1]-1>=50%(毛);净命中扣往返成本
 0.25%/0.5%/1%:(1+r)*(1-cost)-1>=50%.
封板剔除计数:入场日一字涨停近似(open/prev_close-1>=9.5%且
 open>=high*0.999且low>=open*0.999)剔除;入场/出场无行/无价/
 无量剔除并计数(停牌/退市不顺延,日历口径).
两段=形成周序列时间前后半;逐年按形成年;按周等权t=周均值序列t.
trial:本项1个冻结定义,无扫描;累计trial精确数未核实.
"""
import sys, os, math
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import numpy as np, pandas as pd
from collections import Counter

WS = os.path.expanduser("~/workspace")
DAILY = os.environ.get("ASHARE_DAILY", f"{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
FIN = os.environ.get("ASHARE_FIN", f"{WS}/ashare-data/research/data/cache_fin_bs.parquet")
COSTS = (0.0025, 0.005, 0.01)
GROUPS = ("cold", "base_all", "eps_pool", "noncold")

d = pd.read_csv(DAILY, usecols=["date", "code", "open", "high", "low", "close",
                                "volume", "prev_close", "isST", "turnover"],
                dtype={"code": str})
d["code"] = d["code"].str.zfill(6)
d["date"] = pd.to_datetime(d["date"])
print(f"DAILY rows={len(d)} dates={d.date.min().date()}..{d.date.max().date()} "
      f"ndates={d.date.nunique()} codes={d.code.nunique()}")
miss = d[d.isST.isna()]
print(f"ISST_MISSING rows={len(miss)} "
      f"range={(str(miss.date.min().date())+'..'+str(miss.date.max().date())) if len(miss) else 'none'} "
      f"policy=fail_closed_exclude")

def piv(col):
    return d.pivot_table(index="date", columns="code", values=col, aggfunc="last").sort_index()
panels = {c: piv(c) for c in ["open", "high", "low", "close", "volume", "prev_close", "isST", "turnover"]}
dates = list(panels["close"].index); codes = list(panels["close"].columns)
T, N = panels["close"].shape
O, H, L, C, V, PC, ST, TO = [panels[c].values.astype(float)
                             for c in ["open", "high", "low", "close", "volume", "prev_close", "isST", "turnover"]]
print(f"PANEL T={T} N={N} {dates[0].date()}..{dates[-1].date()} delisted_included=未核实(数据内全部代码)")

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
    """Return dict counts + gross returns array for used names."""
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

recs = []
funnel_tot = Counter()
ret_store = {g: [] for g in GROUPS}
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
        cold = cand[ranks <= 0.20]; noncold = cand[ranks > 0.20]
    else:
        cold = noncold = cand
    stages = dict(traded=int(traded.sum()), nonST=int(st_ok.sum()), price3=int(price_ok.sum()),
                  eps_pos=int(eps_ok.sum()), to20_avail=int(len(cand)), pool=int(len(cold)))
    funnel_tot.update(stages)
    idx_map = dict(cold=cold, base_all=np.where(price_ok)[0],
                   eps_pool=np.where(eps_ok)[0], noncold=noncold)
    rec = dict(t=t, date=dates[t], year=dates[t].year, **stages)
    for g in GROUPS:
        cnt, r = evaluate(t, idx_map[g])
        ret_store[g].append(r)
        for k, v in cnt.items():
            rec[f"{g}_{k}"] = v
        rec[f"{g}_hitrate"] = cnt["hits"] / cnt["used"] if cnt["used"] else np.nan
        rec[f"{g}_meanret"] = float(np.mean(r)) if len(r) else np.nan
        for c in COSTS:
            rec[f"{g}_hits_c{c}"] = int((((1 + r) * (1 - c) - 1) >= 0.50).sum()) if len(r) else 0
    recs.append(rec)

R = pd.DataFrame(recs)
print("FUNNEL_TOTAL stock_weeks " + " ".join(f"{k}={funnel_tot[k]}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))
print("FUNNEL_MEDIAN_PER_WEEK " + " ".join(f"{k}={R[k].median():.1f}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))
for g in GROUPS:
    print(f"EXEC {g} formed={int(R[g+'_formed'].sum())} sealed_excluded={int(R[g+'_sealed'].sum())} "
          f"dropped_missing={int(R[g+'_dropped'].sum())} used={int(R[g+'_used'].sum())} "
          f"used_med_per_week={R[g+'_used'].median():.1f}")

def tstat(s):
    s = pd.Series(s).dropna()
    if len(s) < 2 or s.std(ddof=1) == 0:
        return np.nan
    return float(s.mean() / (s.std(ddof=1) / math.sqrt(len(s))))

def segment(label, g):
    out = [f"SEG {label} weeks={len(g)} {g.date.min().date()}..{g.date.max().date()}"]
    rates = {}
    for grp in GROUPS:
        used = int(g[grp + "_used"].sum()); hits = int(g[grp + "_hits"].sum())
        rates[grp] = hits / used if used else np.nan
        out.append(f"{grp}:hits={hits}/{used} rate={rates[grp]:.6f}")
    for grp in ("base_all", "eps_pool", "noncold"):
        out.append(f"enrich_cold_vs_{grp}={rates['cold']/rates[grp]:.4f}" if rates[grp] > 0 else
                   f"enrich_cold_vs_{grp}=NA")
    # weekly paired hit-rate diff + weekly mean-return t (gross and net costs)
    out.append(f"weekly_hitrate_diff_cold-base_mean={float((g.cold_hitrate-g.base_all_hitrate).mean()):.6f} "
               f"t={tstat(g.cold_hitrate-g.base_all_hitrate):.2f}")
    wk_enrich = (g.cold_hitrate / g.base_all_hitrate).replace([np.inf], np.nan)
    out.append(f"weekly_enrich_med={wk_enrich.median():.4f} mean={wk_enrich.mean():.4f} "
               f"weeks_base_hits_gt0={int((g.base_all_hits>0).sum())}/{len(g)} "
               f"weeks_cold_hits_gt0={int((g.cold_hits>0).sum())}/{len(g)}")
    for c in COSTS:
        ch = int(g[f"cold_hits_c{c}"].sum()); bh = int(g[f"base_all_hits_c{c}"].sum())
        cu = int(g.cold_used.sum()); bu = int(g.base_all_used.sum())
        out.append(f"cost{c:.4f}:cold_hits={ch} rate={ch/cu:.6f} base_hits={bh} rate={bh/bu:.6f} "
                   f"enrich={(ch/cu)/(bh/bu):.4f}" if bh else f"cost{c:.4f}:base_hits=0 enrich=NA")
        cm = (1 + g.cold_meanret) * (1 - c) - 1
        bm = (1 + g.base_all_meanret) * (1 - c) - 1
        out.append(f"weekly_ret_net{c:.4f}:cold_mean={cm.mean():.4f} t={tstat(cm):.2f} "
                   f"base_mean={bm.mean():.4f} t={tstat(bm):.2f} diff_mean={(cm-bm).mean():.4f} t={tstat(cm-bm):.2f}")
    print("\n".join(out))

print()
segment("OVERALL", R)
half = len(R) // 2
segment("SEG1_first_half", R.iloc[:half])
segment("SEG2_second_half", R.iloc[half:])
for y, g in R.groupby("year"):
    segment(f"YEAR{y}", g)

print()
for g in GROUPS:
    r = np.concatenate(ret_store[g]) if ret_store[g] else np.array([])
    for c in (0.0,) + COSTS:
        net = (1 + r) * (1 - c) - 1
        print(f"TERM {g} cost={c:.4f} n={len(net)} mean={net.mean():.4f} "
              f"p10={np.quantile(net,0.10):.4f} med={np.quantile(net,0.50):.4f} "
              f"p90={np.quantile(net,0.90):.4f} hit50={float((net>=0.50).mean()):.6f}")
print("MAXDD overlapping_weekly_10d_holds=不适用/未核实(非单一组合净值)")
print("REF4672 daily_close_base_rate=0.2984% nextopen_variant=0.2897% (引用对照,非本项分母)")
print("TRIALS this_item=1 frozen_definition no_scan cumulative_exact=未核实")
print("FORMAL_PASS=0")
