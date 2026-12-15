"""4872 资金容量粗估(只记录,formal_pass=0).

机制先行:冷门池=低换手被忽视票,成交额天然偏低;单笔占当日成交额
比例越高,冲击/排队/无法足额成交风险越大。容量不是方向信号,不产生
alpha,只决定10万/50万/100万单笔在候选上是否物理可执行。
口径:冷门池v2冻结近似(4864:周频形成t,traded->isST=0缺失fail-closed
->close>=3->PIT epsTTM>0->近20日均换手分位<=20%);候选日=形成日t,
主口径amount[t];辅口径入场日amount[t+1](T+1 open买入,close[t+10]卖,
一字涨停近似剔除同4864)。amount缺失/<=0 fail-closed剔除并计数。
对照组:同形成日全池(base_all:traded+isST=0+close>=3)与eps合格非冷门
(noncold分位>20%),同amount有效要求。
指标:amount分位;单笔10/50/100万占amount比例中位/p90;>2%占比
(等价amount<500万/2500万/5000万)。逐年/两段/按周配对t差(冷门-全池)。
收益仅为P2统一表背景(成本0.25/0.5/1%),非本题判定。trial=1冻结口径无扫描。
4803对照:全样本日频amount中位1.22亿、<0.5亿层占21.91%(日频全池口径,
与本项周频冷门池不可直接等同,仅量级对照)。
"""
import sys, os, math
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import numpy as np, pandas as pd
from collections import Counter

WS = os.path.expanduser("~/workspace")
DAILY = os.environ.get("ASHARE_DAILY", f"{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
FIN = os.environ.get("ASHARE_FIN", f"{WS}/ashare-data/research/data/cache_fin_bs.parquet")
COSTS = (0.0025, 0.005, 0.01)
SIZES = (100_000, 500_000, 1_000_000)
GROUPS = ("cold", "base_all", "noncold")

d = pd.read_csv(DAILY, usecols=["date", "code", "open", "high", "low", "close",
                                "volume", "amount", "prev_close", "isST", "turnover"],
                dtype={"code": str})
d["code"] = d["code"].str.zfill(6)
d["date"] = pd.to_datetime(d["date"])
print(f"DAILY rows={len(d)} dates={d.date.min().date()}..{d.date.max().date()} "
      f"ndates={d.date.nunique()} codes={d.code.nunique()}")
for col in ("isST", "amount"):
    miss = d[d[col].isna() | (d[col] <= 0)] if col == "amount" else d[d[col].isna()]
    print(f"MISSING {col} rows={len(miss)} "
          f"range={(str(miss.date.min().date())+'..'+str(miss.date.max().date())) if len(miss) else 'none'} "
          f"policy=fail_closed_exclude")

def piv(col):
    return d.pivot_table(index="date", columns="code", values=col, aggfunc="last").sort_index()
panels = {c: piv(c) for c in ["open", "high", "low", "close", "volume", "amount",
                              "prev_close", "isST", "turnover"]}
dates = list(panels["close"].index); codes = list(panels["close"].columns)
T, N = panels["close"].shape
O, H, L, C, V, AMT, PC, ST, TO = [panels[c].values.astype(float) for c in
    ["open", "high", "low", "close", "volume", "amount", "prev_close", "isST", "turnover"]]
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
    e, x = t + 1, t + 10
    if len(idx) == 0:
        return dict(formed=0, sealed=0, dropped=0, used=0), np.array([])
    with np.errstate(invalid="ignore", divide="ignore"):
        sealed = (O[e, idx] / PC[e, idx] - 1 >= 0.095) & (O[e, idx] >= H[e, idx] * 0.999) \
                 & (L[e, idx] >= O[e, idx] * 0.999)
    sealed = np.where(np.isfinite(sealed), sealed, False)
    ok = (~sealed) & np.isfinite(O[e, idx]) & (O[e, idx] > 0) & np.isfinite(C[x, idx]) \
         & (C[x, idx] > 0) & (V[e, idx] > 0) & (V[x, idx] > 0)
    used = idx[ok]
    r = C[x, used] / O[e, used] - 1 if len(used) else np.array([])
    return (dict(formed=int(len(idx)), sealed=int(sealed.sum()),
                 dropped=int((~ok & ~sealed).sum()), used=int(len(used))), r)

recs = []
funnel_tot = Counter()
amt_store = {g: [] for g in GROUPS}       # formation-day amount arrays per week
amt_entry_store = {g: [] for g in GROUPS} # entry-day amount (formed, amount valid)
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
    idx_map = dict(cold=cold, base_all=np.where(price_ok)[0], noncold=noncold)
    rec = dict(t=t, date=dates[t], year=dates[t].year, **stages)
    for g in GROUPS:
        idx = idx_map[g]
        a = AMT[t, idx]; valid = np.isfinite(a) & (a > 0)
        amt_store[g].append(a[valid])
        rec[f"{g}_amt_formed"] = int(len(idx)); rec[f"{g}_amt_valid"] = int(valid.sum())
        rec[f"{g}_amt_missing"] = int((~valid).sum())
        ae = AMT[t + 1, idx]; ve = np.isfinite(ae) & (ae > 0)
        amt_entry_store[g].append(ae[ve])
        rec[f"{g}_amt_entry_valid"] = int(ve.sum()); rec[f"{g}_amt_entry_missing"] = int((~ve).sum())
        for s in SIZES:
            rec[f"{g}_gt2_{s}"] = int((a[valid] < s / 0.02).sum())
            rec[f"{g}_entry_gt2_{s}"] = int((ae[ve] < s / 0.02).sum())
        cnt, r = evaluate(t, idx)
        ret_store[g].append(r)
        for k, v in cnt.items():
            rec[f"{g}_{k}"] = v
        rec[f"{g}_meanret"] = float(np.mean(r)) if len(r) else np.nan
    recs.append(rec)

R = pd.DataFrame(recs)
print("FUNNEL_TOTAL stock_weeks " + " ".join(f"{k}={funnel_tot[k]}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))
print("FUNNEL_MEDIAN_PER_WEEK " + " ".join(f"{k}={R[k].median():.1f}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))
for g in GROUPS:
    print(f"EXEC {g} formed={int(R[g+'_formed'].sum())} sealed_excluded={int(R[g+'_sealed'].sum())} "
          f"dropped_missing={int(R[g+'_dropped'].sum())} used={int(R[g+'_used'].sum())} "
          f"amt_valid={int(R[g+'_amt_valid'].sum())} amt_missing={int(R[g+'_amt_missing'].sum())} "
          f"amt_entry_valid={int(R[g+'_amt_entry_valid'].sum())} amt_entry_missing={int(R[g+'_amt_entry_missing'].sum())}")

def tstat(s):
    s = pd.Series(s).dropna()
    if len(s) < 2 or s.std(ddof=1) == 0:
        return np.nan
    return float(s.mean() / (s.std(ddof=1) / math.sqrt(len(s))))

def cap_line(label, a):
    if len(a) == 0:
        print(f"CAP {label} n=0"); return
    qs = {q: float(np.quantile(a, q)) for q in (0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95)}
    parts = [f"CAP {label} n={len(a)}"]
    parts.append("amt_wan " + " ".join(f"p{int(q*100)}={v/1e4:.1f}" for q, v in qs.items()))
    for s in SIZES:
        ratio = s / a
        parts.append(f"size{s//10000}w ratio_med={np.median(ratio)*100:.3f}% "
                     f"ratio_p90={np.quantile(ratio,0.90)*100:.3f}% "
                     f"gt2pct={int((ratio>0.02).sum())}/{len(a)}={float((ratio>0.02).mean())*100:.3f}%")
    print(" | ".join(parts))

def segment(label, rows):
    idx = list(rows.index)
    print(f"\nSEG {label} weeks={len(rows)} {rows.date.min().date()}..{rows.date.max().date()}")
    for g in GROUPS:
        a = np.concatenate([amt_store[g][i] for i in idx]) if idx else np.array([])
        cap_line(f"{label} {g} formation", a)
    a = np.concatenate([amt_entry_store["cold"][i] for i in idx]) if idx else np.array([])
    cap_line(f"{label} cold entry_t+1", a)
    # weekly paired gt2 share diff cold-base
    for s in SIZES:
        cw = rows[f"cold_gt2_{s}"] / rows["cold_amt_valid"]
        bw = rows[f"base_all_gt2_{s}"] / rows["base_all_amt_valid"]
        nw = rows[f"noncold_gt2_{s}"] / rows["noncold_amt_valid"]
        print(f"WEEKLY_GT2 {label} size{s//10000}w cold_wkmean={cw.mean()*100:.3f}% base_wkmean={bw.mean()*100:.3f}% "
              f"noncold_wkmean={nw.mean()*100:.3f}% diff_cold-base_pp={(cw-bw).mean()*100:.3f} t={tstat(cw-bw):.2f} "
              f"diff_cold-noncold_pp={(cw-nw).mean()*100:.3f} t={tstat(cw-nw):.2f}")
    for c in COSTS:
        cm = (1 + rows.cold_meanret) * (1 - c) - 1
        bm = (1 + rows.base_all_meanret) * (1 - c) - 1
        print(f"WEEKLY_RET {label} cost={c:.4f} cold_mean={cm.mean():.4f} t={tstat(cm):.2f} "
              f"base_mean={bm.mean():.4f} t={tstat(bm):.2f} diff_mean={(cm-bm).mean():.4f} t={tstat(cm-bm):.2f}")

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
print("REF4803 daily_allpool amt_med=1.22yi lt0.5yi_share=21.91% (日频全池口径,仅量级对照)")
print("TRIALS this_item=1 frozen_definition no_scan cumulative_exact=未核实")
print("FORMAL_PASS=0")
