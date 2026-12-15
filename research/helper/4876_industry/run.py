"""4876 行业集中度:候选按行业占比逐年,剔除最大行业后终值是否仍成立(只记录).

机制先行:若冷门池收益/命中由单一行业beta驱动,剔除最大行业后终值连乘与
命中率应塌陷;若剔除后与原池/对照关系不变,则行业集中不是其弱势的解释.
候选=4864冷门池v2冻结近似(非62冻结规则复刻):每ISO周最后交易日t形成
 (t>=20且t+10存在);有成交->isST已知且=0(缺失fail-closed)->close>=3
 ->pubDate<=t最近一期epsTTM>0(PIT)->近20日平均换手(>=15非空)横截面
 分位<=20%.入场open[t+1],离场close[t+10],T+1;一字涨停近似剔除计数;
 入场/出场无行无价无量剔除(停牌/退市不顺延).对照=同形成日全池
 (有成交+isST=0+close>=3)同口径.
行业=4807本地申万一级F004V静态映射(2672 canonical配方,每股取VARYDATE
 最大行).VARYDATE语义未核实、非点时:本项审计标签日期与形成日关系,
 正式点时结论HOLD,静态口径只作可复刻描述,不得冒充点时.未映射单列
 UNMAPPED,剔最大行业时保留(另报剔未映射敏感性).
剔除口径(事后描述):主口径=剔全期聚合最大行业;辅=逐年最大(年内事后)、
 逐周最大(形成日可知但映射非点时).终值=周等权净收益按周序连乘
 (10日持有重叠,描述性,非单一组合净值);成本三档0.25%/0.5%/1%往返,
 周净=(1+周均毛收益)*(1-cost)-1.两段=形成周时间前后半;按周t.
trial:本项1个冻结定义+3个预声明剔除口径,无扫描;累计trial精确数未核实.
formal_pass=0.
"""
import sys, os, glob, csv, json, math
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import numpy as np, pandas as pd
from collections import defaultdict, Counter

WS = os.path.expanduser("~/workspace")
DAILY = os.environ.get("ASHARE_DAILY", f"{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
FIN = os.environ.get("ASHARE_FIN", f"{WS}/ashare-data/research/data/cache_fin_bs.parquet")
COSTS = (0.0025, 0.005, 0.01)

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

# ---- industry static mapping (4807 recipe) + PIT audit data ----
def load_sw(path, f004="F004V"):
    return [{"code": r["code"], "VARYDATE": r["VARYDATE"], "F004V": r[f004]}
            for r in csv.DictReader(open(path, encoding="utf-8"))]
sw_sources = []
_cache = json.load(open(f"{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json"))
sw_sources.append(("pilot2565_cache", [{"code": c, "VARYDATE": r.get("VARYDATE", ""),
    "F004V": r.get("F004V", "")} for c, v in sorted(_cache.items()) for r in v.get("sw_rows") or []]))
sw_sources.append(("batch2_2582", load_sw(
    f"{WS}/goals/goal-4/hidden_files/helper-1337/2582_topic/sw_rows_2582.csv")))
_local = sorted(glob.glob(f"{WS}/helper*/sw_rows_*.csv") + glob.glob(f"{WS}/helper*/out/sw_rows_*.csv"))
for _f in _local:
    sw_sources.append((os.path.basename(_f), load_sw(_f)))
for _n, _rel in [(1560, "goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv"),
                 (1565, "goals/goal-4/hidden_files/helper-1217-1213/1565_task/sw_rows_1565.csv")]:
    sw_sources.append((f"done600_{_n}", load_sw(f"{WS}/{_rel}", "F004V_menlei")))
rows_by_code = defaultdict(list); seen = set()
for label, rows in sw_sources:
    cs = set(r["code"] for r in rows)
    print(f"SW_SOURCE {label} rows={len(rows)} uniq={len(cs)} new={len(cs-seen)}")
    seen |= cs
    for r in rows:
        if r["F004V"]:
            rows_by_code[r["code"]].append(r)
ind_of, vary_of = {}, {}
for c, rs in rows_by_code.items():
    last = sorted(rs, key=lambda r: r["VARYDATE"])[-1]
    ind_of[c] = last["F004V"]; vary_of[c] = last["VARYDATE"]
ind_arr = np.array([ind_of.get(c, "UNMAPPED") for c in codes])
vary_arr = np.array([vary_of.get(c, "") for c in codes])
multi = sum(1 for rs in rows_by_code.values() if len(set(r["F004V"] for r in rs)) > 1)
vd = sorted(v for v in vary_of.values() if v)
print(f"SW_SOURCES n={len(sw_sources)} local_csv={len(_local)} union_codes={len(seen)} "
      f"industries={len(set(ind_of.values()))} panel_mapped={int((ind_arr!='UNMAPPED').sum())}/{N} "
      f"rate={(ind_arr!='UNMAPPED').mean():.4f}")
print(f"SW_PIT_AUDIT codes_with_multiple_distinct_F004V={multi}/{len(rows_by_code)} "
      f"static_label_VARYDATE_range={vd[0]}..{vd[-1]} semantics=未核实 nonPIT_static")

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

# pass 1: pools per week (need yearly/overall top before evaluating ex-groups)
weeks = []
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
        cold = cand[ranks <= 0.20]
    else:
        cold = cand
    stages = dict(traded=int(traded.sum()), nonST=int(st_ok.sum()), price3=int(price_ok.sum()),
                  eps_pos=int(eps_ok.sum()), to20_avail=int(len(cand)), pool=int(len(cold)))
    funnel_tot.update(stages)
    weeks.append(dict(t=t, date=dates[t], year=dates[t].year, cold=cold,
                      base=np.where(price_ok)[0], **stages))

def top_industry(idx_list):
    all_idx = np.concatenate(idx_list) if idx_list else np.array([], dtype=int)
    cnt = Counter(ind_arr[all_idx].tolist())
    mapped = {k: v for k, v in cnt.items() if k != "UNMAPPED"}
    top, top_n = max(mapped.items(), key=lambda kv: kv[1])
    return top, top_n, cnt, len(all_idx), sum(mapped.values())

TOP_ALL, top_n_all, cnt_all, n_all_sw, n_map_all = top_industry([w["cold"] for w in weeks])
print(f"\nTOP_OVERALL industry={TOP_ALL} stock_weeks={top_n_all} share_mapped={top_n_all/n_map_all:.4f} "
      f"share_all={top_n_all/n_all_sw:.4f} mapped={n_map_all}/{n_all_sw} unmapped={cnt_all.get('UNMAPPED',0)}")
for k, v in sorted({k: v for k, v in cnt_all.items() if k != 'UNMAPPED'}.items(),
                   key=lambda kv: -kv[1])[:10]:
    print(f"IND_TOP10 {k} stock_weeks={v} share_mapped={v/n_map_all:.4f} share_all={v/n_all_sw:.4f}")
shares_all = np.array([v for k, v in cnt_all.items() if k != "UNMAPPED"]) / n_map_all
print(f"HHI_AGG_mapped={float((shares_all**2).sum()):.4f} eff_industries={1/float((shares_all**2).sum()):.2f}")

year_top = {}
for y in sorted(set(w["year"] for w in weeks)):
    yw = [w for w in weeks if w["year"] == y]
    top, tn, cnt, nsw, nmap = top_industry([w["cold"] for w in yw])
    year_top[y] = top
    wk_shares, wk_hhi = [], []
    for w in yw:
        c = Counter(ind_arr[w["cold"]].tolist())
        m = {k: v for k, v in c.items() if k != "UNMAPPED"}
        nm = sum(m.values())
        wk_shares.append(max(m.values()) / nm)
        wk_hhi.append(sum((v / nm) ** 2 for v in m.values()))
    top5 = sorted(((k, v) for k, v in cnt.items() if k != "UNMAPPED"),
                  key=lambda kv: -kv[1])[:5]
    print(f"YEAR {y} weeks={len(yw)} pool_med={np.median([len(w['cold']) for w in yw]):.1f} "
          f"stock_weeks={nsw} mapped_share={nmap/nsw:.4f} top={top} top_share_mapped={tn/nmap:.4f} "
          f"top_share_all={tn/nsw:.4f} week_top_share_med={np.median(wk_shares):.4f} "
          f"week_top_share_max={max(wk_shares):.4f} weeks_gt30={sum(s > 0.30 for s in wk_shares)}/{len(yw)} "
          f"hhi_week_med={np.median(wk_hhi):.4f} unmapped_share={cnt.get('UNMAPPED',0)/nsw:.4f}")
    print(f"YEAR{y}_TOP5 " + " ".join(f"{k}:{v/nmap:.4f}" for k, v in top5))

# PIT audit on pool stock-weeks: static label VARYDATE vs formation date
future_label = no_label = mapped_sw = 0
for w in weeks:
    ds = str(w["date"].date())
    for j in w["cold"]:
        if ind_arr[j] == "UNMAPPED":
            no_label += 1
        else:
            mapped_sw += 1
            if vary_arr[j] > ds:
                future_label += 1
print(f"PIT_AUDIT_POOL stock_weeks={n_all_sw} mapped={mapped_sw} unmapped={no_label} "
      f"static_label_VARYDATE_after_formation={future_label} "
      f"share_of_mapped={future_label/max(mapped_sw,1):.4f} verdict=非点时/HOLD正式结论")

# pass 2: groups
GROUPS = ("cold", "cold_ex_top", "cold_ex_yeartop", "cold_ex_weektop",
          "cold_ex_top_unmapped", "top_only", "base", "base_ex_top")
recs = []
ret_store = {g: [] for g in GROUPS}
for w in weeks:
    t, cold, base = w["t"], w["cold"], w["base"]
    cind = ind_arr[cold]
    wk_cnt = Counter(x for x in cind.tolist() if x != "UNMAPPED")
    wk_top = max(wk_cnt.items(), key=lambda kv: kv[1])[0] if wk_cnt else "NA"
    idx_map = dict(
        cold=cold,
        cold_ex_top=cold[cind != TOP_ALL],
        cold_ex_yeartop=cold[cind != year_top[w["year"]]],
        cold_ex_weektop=cold[cind != wk_top],
        cold_ex_top_unmapped=cold[(cind != TOP_ALL) & (cind != "UNMAPPED")],
        top_only=cold[cind == TOP_ALL],
        base=base,
        base_ex_top=base[ind_arr[base] != TOP_ALL],
    )
    rec = dict(date=w["date"], year=w["year"], week_top=wk_top,
               **{k: w[k] for k in ("traded", "nonST", "price3", "eps_pos", "to20_avail", "pool")})
    for g in GROUPS:
        cnt, r = evaluate(t, idx_map[g])
        ret_store[g].append(r)
        for k, v in cnt.items():
            rec[f"{g}_{k}"] = v
        rec[f"{g}_meanret"] = float(np.mean(r)) if len(r) else np.nan
        rec[f"{g}_hitrate"] = cnt["hits"] / cnt["used"] if cnt["used"] else np.nan
    recs.append(rec)
R = pd.DataFrame(recs)
print("\nFUNNEL_TOTAL stock_weeks " + " ".join(f"{k}={funnel_tot[k]}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))
print("FUNNEL_MEDIAN_PER_WEEK " + " ".join(f"{k}={R[k].median():.1f}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))
for g in GROUPS:
    print(f"EXEC {g} formed={int(R[g+'_formed'].sum())} sealed={int(R[g+'_sealed'].sum())} "
          f"dropped={int(R[g+'_dropped'].sum())} used={int(R[g+'_used'].sum())} "
          f"used_med_per_week={R[g+'_used'].median():.1f} hits={int(R[g+'_hits'].sum())} "
          f"hitrate={R[g+'_hits'].sum()/max(R[g+'_used'].sum(),1):.6f}")
print(f"WEEK_TOP_DIST {Counter(R.week_top.tolist()).most_common()}")

def tstat(s):
    s = pd.Series(s).dropna()
    if len(s) < 2 or s.std(ddof=1) == 0:
        return np.nan
    return float(s.mean() / (s.std(ddof=1) / math.sqrt(len(s))))

def terminal(s):
    s = pd.Series(s).dropna()
    return float((1 + s).prod()) if len(s) else np.nan

def maxdd(s):
    s = pd.Series(s).dropna()
    if not len(s):
        return np.nan
    nav = (1 + s).cumprod()
    return float((nav / nav.cummax() - 1).min())

def segment(label, g):
    print(f"\nSEG {label} weeks={len(g)} {g.date.min().date()}..{g.date.max().date()}")
    for grp in GROUPS:
        used = int(g[grp + "_used"].sum()); hits = int(g[grp + "_hits"].sum())
        wk = g[grp + "_meanret"]
        line = (f"{grp}:hits={hits}/{used} rate={hits/max(used,1):.6f} "
                f"wk_mean_gross={wk.mean():.4f} wk_t_gross={tstat(wk):.2f} "
                f"term_gross={terminal(wk):.4f}")
        for c in COSTS:
            net = (1 + wk) * (1 - c) - 1
            line += f" term_c{c:.4f}={terminal(net):.4f} wk_mean_c{c:.4f}={net.mean():.4f} t_c{c:.4f}={tstat(net):.2f}"
        line += f" maxdd_c0.0050={maxdd((1 + wk) * 0.995 - 1):.4f}"
        print(line)
    for a, b in [("cold_ex_top", "cold"), ("cold_ex_top", "base_ex_top"),
                 ("cold", "base"), ("cold_ex_weektop", "cold")]:
        diff = g[a + "_meanret"] - g[b + "_meanret"]
        print(f"DIFF {a}-{b} wk_mean={diff.mean():.4f} t={tstat(diff):.2f} "
              f"hitrate_diff={g[a+'_hits'].sum()/max(g[a+'_used'].sum(),1)-g[b+'_hits'].sum()/max(g[b+'_used'].sum(),1):.6f}")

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
print("MAXDD_NOTE overlapping_weekly_10d_holds_描述性连乘曲线回撤,非单一组合净值")
print("TRIALS this_item=1 frozen_definition+3预声明剔除口径 no_scan cumulative_exact=未核实")
print("INDUSTRY_PIT=HOLD(静态映射非点时,VARYDATE语义未核实;上表为可复刻描述)")
print("FORMAL_PASS=0")
