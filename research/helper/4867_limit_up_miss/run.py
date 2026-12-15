"""4867 次日开盘涨停买不进比例统计(只记占比/成交折扣,不测收益).

机制/目的:冷门池信号若次日一字/开盘封板占比高,回测按次日开盘价记账会
系统性高估可成交性(4674:追买池封死代理组恰是最赚钱一撮).本项只量化
该折扣大小,逐年+全期,与全池对照,不测收益、不作买信号,formal_pass=0.

冷门池v2口径(4864,冻结近似,非62冻结规则复刻):每ISO周最后交易日t形成
(t>=20且t+1存在;本项只需次日,不要求t+10);有成交->点时isST已知且=0
(缺失fail-closed)->close>=3->pubDate<=t最近一期epsTTM>0(PIT)
->近20日平均换手(>=15个非空)在eps合格且换手可用池内分位<=20%.
对照:base_all=同形成日全池(有成交+isST=0+close>=3);eps_pool;
noncold=eps合格分位>20%.

次日(t+1)分类(互斥,分母=次日有有效OHLC/prev_close且volume>0):
 A 一字近似(4864):open/prev_close-1>=9.5% 且 open>=high*0.999 且 low>=open*0.999
 B 封死代理(4674):open>=prev_close*1.098 且 low>=prev_close*1.098
 C 开盘涨停盘中打开:open>=prev_close*1.098 且 low<prev_close*1.098
 开盘涨停合计=open>=prev_close*1.098 (=B+C,含A的大部分)
 买不进(保守)=B;买不进(宽)=A∪B;成交折扣=1-买不进占比(仅占比记录).
次日无行/无价/无量单列missing(停牌/退市不顺延),另报占formed比例.
成本三档/收益:本项不测收益,成本不影响占比,记不适用.
两段=形成周前后半;逐年按形成年;按周t=周占比差序列t.
trial:本项1个冻结定义,无扫描;累计trial精确数未核实.
"""
import sys, os, math, hashlib
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import numpy as np, pandas as pd
from collections import Counter

WS = os.path.expanduser("~/workspace")
DAILY = os.environ.get("ASHARE_DAILY", f"{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
FIN = os.environ.get("ASHARE_FIN", f"{WS}/ashare-data/research/data/cache_fin_bs.parquet")
GROUPS = ("cold", "base_all", "eps_pool", "noncold")
CATS = ("yizi_A", "sealed_B", "openlimit_opened_C", "openlimit_total", "miss_union_AB")

for p in (DAILY, FIN):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    print(f"INPUT {p} sha256={h.hexdigest()} bytes={os.path.getsize(p)}")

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
for c in panels:  # isST全NaN日期会被pivot丢行,统一对齐close面板
    panels[c] = panels[c].reindex(index=panels["close"].index, columns=panels["close"].columns)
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
form_idx = [t for t in form_idx if t >= 20 and t + 1 < T]
print(f"FORMATIONS weeks={len(form_idx)} first={dates[form_idx[0]].date()} last={dates[form_idx[-1]].date()} "
      f"nextday_last={dates[form_idx[-1]+1].date()}")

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

def classify(t, idx):
    e = t + 1
    if len(idx) == 0:
        return dict(formed=0, valid=0, missing=0, **{c: 0 for c in CATS})
    o, h, l, pc, v = O[e, idx], H[e, idx], L[e, idx], PC[e, idx], V[e, idx]
    valid = np.isfinite(o) & np.isfinite(h) & np.isfinite(l) & np.isfinite(pc) \
        & (o > 0) & (pc > 0) & np.isfinite(v) & (v > 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        A = valid & (o / pc - 1 >= 0.095) & (o >= h * 0.999) & (l >= o * 0.999)
        B = valid & (o >= pc * 1.098) & (l >= pc * 1.098)
        Ccat = valid & (o >= pc * 1.098) & (l < pc * 1.098)
        tot = valid & (o >= pc * 1.098)
    return dict(formed=int(len(idx)), valid=int(valid.sum()),
                missing=int((~valid).sum()),
                yizi_A=int(A.sum()), sealed_B=int(B.sum()),
                openlimit_opened_C=int(Ccat.sum()), openlimit_total=int(tot.sum()),
                miss_union_AB=int((A | B).sum()))

recs = []
funnel_tot = Counter()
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
        cnt = classify(t, idx_map[g])
        for k, val in cnt.items():
            rec[f"{g}_{k}"] = val
        rec[f"{g}_sealed_rate"] = cnt["sealed_B"] / cnt["valid"] if cnt["valid"] else np.nan
        rec[f"{g}_union_rate"] = cnt["miss_union_AB"] / cnt["valid"] if cnt["valid"] else np.nan
        rec[f"{g}_openlimit_rate"] = cnt["openlimit_total"] / cnt["valid"] if cnt["valid"] else np.nan
    recs.append(rec)

R = pd.DataFrame(recs)
print("FUNNEL_TOTAL stock_weeks " + " ".join(f"{k}={funnel_tot[k]}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))
print("FUNNEL_MEDIAN_PER_WEEK " + " ".join(f"{k}={R[k].median():.1f}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))

def tstat(s):
    s = pd.Series(s).dropna()
    if len(s) < 2 or s.std(ddof=1) == 0:
        return np.nan
    return float(s.mean() / (s.std(ddof=1) / math.sqrt(len(s))))

def segment(label, g):
    print(f"\nSEG {label} weeks={len(g)} {g.date.min().date()}..{g.date.max().date()}")
    for grp in GROUPS:
        formed = int(g[grp + "_formed"].sum()); valid = int(g[grp + "_valid"].sum())
        missing = int(g[grp + "_missing"].sum())
        parts = [f"{grp}:formed={formed} valid={valid} missing={missing} "
                 f"missing_rate_formed={missing/formed:.6f}" if formed else f"{grp}:formed=0"]
        for cat in CATS:
            n = int(g[f"{grp}_{cat}"].sum())
            parts.append(f"{cat}={n}/{valid}={n/valid:.6f}" if valid else f"{cat}=NA")
        sealed = int(g[grp + "_sealed_B"].sum()); union = int(g[grp + "_miss_union_AB"].sum())
        if valid:
            parts.append(f"fill_discount_sealedB={1-sealed/valid:.6f} fill_discount_unionAB={1-union/valid:.6f}")
            parts.append(f"exec_share_of_formed_sealedB={(valid-sealed)/formed:.6f} "
                         f"exec_share_of_formed_unionAB={(valid-union)/formed:.6f}")
        print(" ".join(parts))
    for rate in ("sealed_rate", "union_rate", "openlimit_rate"):
        diff = g[f"cold_{rate}"] - g[f"base_all_{rate}"]
        print(f"weekly_diff_cold-base {rate} mean={diff.mean():.6f} t={tstat(diff):.2f} "
              f"cold_weekmean={g[f'cold_{rate}'].mean():.6f} base_weekmean={g[f'base_all_{rate}'].mean():.6f} "
              f"weeks_cold_gt0={int((g[f'cold_{rate}']>0).sum())}/{len(g)} "
              f"weeks_base_gt0={int((g[f'base_all_{rate}']>0).sum())}/{len(g)}")

segment("OVERALL", R)
half = len(R) // 2
segment("SEG1_first_half", R.iloc[:half])
segment("SEG2_second_half", R.iloc[half:])
for y, g in R.groupby("year"):
    segment(f"YEAR{y}", g)

for grp in GROUPS:
    i = R[f"{grp}_openlimit_total"].idxmax(); j = R[f"{grp}_sealed_B"].idxmax()
    print(f"TOPWEEK {grp} openlimit_max={int(R.loc[i, grp+'_openlimit_total'])} "
          f"form={R.loc[i,'date'].date()} share_of_total={R.loc[i, grp+'_openlimit_total']/R[grp+'_openlimit_total'].sum():.4f} "
          f"sealed_max={int(R.loc[j, grp+'_sealed_B'])} form={R.loc[j,'date'].date()}")
i = R["base_all_openlimit_total"].idxmax()
print(f"EX_TOP_BASE_OPENLIMIT_WEEK drop_form={R.loc[i,'date'].date()}")
segment("OVERALL_EX_TOPWEEK", R.drop(index=i))

print("\nCOST 0.25%/0.5%/1%: 不适用(不测收益,占比与成本无关)")
print("RETURNS not_tested MAXDD not_applicable")
print("TRIALS this_item=1 frozen_definition no_scan cumulative_exact=未核实")
print("FORMAL_PASS=0")
