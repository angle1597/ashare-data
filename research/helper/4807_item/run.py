"""4807 冷门池v2(冻结近似)逐年成分数与行业集中度:单行业>30%检查.
机制先行:低换手=被忽视/流动性折价修复候选;价>=3+非ST+最近财报epsTTM>0
剔除困境/亏损尾部;若池被单一行业主导,则所谓冷门效应可能只是行业beta,
故本项只查成分数与集中度,不作选股过线结论. formal_pass=0.
冻结近似口径(声明,非既有62冻结规则复刻):
 周频:每ISO周最后一个交易日t为形成日(需t+6存在且t>=20);
 漏斗:当日有成交主板 -> isST已知且=0(缺失fail-closed) -> close>=3
       -> pubDate<=t最近一期epsTTM>0(PIT) -> 近20交易日平均换手率
          (含t,至少15个非空观测)在上一阶段池内横截面分位<=20%.
 行业:本地申万一级F004V静态映射(2672 canonical配方:2565 cache+2582 csv
       +helper*/sw_rows_*.csv+1560/1565 F004V_menlei;每股取VARYDATE最大行;
       VARYDATE语义未核实,非严格PIT;未映射单列UNMAPPED).
 周收益描述:T+1可执行=信号日t收盘后,t+1收盘等权买入,t+6收盘卖出;
   入场日封板近似(涨幅>=9.5%且close>=high*0.999)剔除并计数;
   出场日无成交/无价剔除并计数;成本三档0.25%/0.5%/1%(往返,收益直接扣);
   对照=冷门切分前池(价/ST/eps合格池)同法等权. 两段=周序列时间前后半.
 trial计数:本项1个冻结近似定义,无阈值/分位扫描;累计trial精确数未核实.
"""
import sys, os, glob, csv, json, math
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import numpy as np, pandas as pd
from collections import defaultdict, Counter

WS = os.path.expanduser("~/workspace")
DAILY = f"{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
FIN = f"{WS}/ashare-data/research/data/cache_fin_bs.parquet"
COSTS = (0.0025, 0.005, 0.01)

d = pd.read_csv(DAILY, usecols=["date","code","close","high","volume","isST","turnover"],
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
C = piv("close"); H = piv("high"); V = piv("volume"); ST = piv("isST"); TO = piv("turnover")
dates = list(C.index); codes = list(C.columns); T, N = C.shape
Cv, Hv, Vv, STv, TOv = [x.values.astype(float) for x in (C, H, V, ST, TO)]
print(f"PANEL T={T} N={N} {dates[0].date()}..{dates[-1].date()}")

# ---- epsTTM PIT: per code latest pubDate<=t ----
fin = pd.read_parquet(FIN)
fin["code6"] = fin["code"].astype(str).str[-6:]
fin["pubDate"] = pd.to_datetime(fin["pubDate"], errors="coerce")
fin["epsTTM"] = pd.to_numeric(fin["epsTTM"], errors="coerce")
fin = fin.dropna(subset=["pubDate"]).sort_values(["code6","pubDate"])
print(f"FIN rows={len(fin)} codes={fin.code6.nunique()} pubDate={fin.pubDate.min().date()}..{fin.pubDate.max().date()}")
fin_by = {c: (g.pubDate.values.astype("datetime64[ns]").astype(np.int64), g.epsTTM.values.astype(float))
          for c, g in fin.groupby("code6")}

# ---- industry: SW L1 F004V static (2672 canonical recipe) ----
def load_sw(path, f004="F004V"):
    return [{"code": r["code"], "VARYDATE": r["VARYDATE"], "F004V": r[f004]}
            for r in csv.DictReader(open(path, encoding="utf-8"))]
sw_sources = []
_cache = json.load(open(f"{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json"))
sw_sources.append(("pilot2565_cache", [{"code": c, "VARYDATE": r.get("VARYDATE",""),
    "F004V": r.get("F004V","")} for c, v in sorted(_cache.items()) for r in v.get("sw_rows") or []]))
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
ind_of = {c: sorted(rs, key=lambda r: r["VARYDATE"])[-1]["F004V"] for c, rs in rows_by_code.items()}
ind_arr = np.array([ind_of.get(c, "UNMAPPED") for c in codes])
print(f"SW_SOURCES n={len(sw_sources)} local_csv={len(_local)} union_codes={len(seen)} "
      f"industries={len(set(ind_of.values()))} panel_mapped={int((ind_arr!='UNMAPPED').sum())}/{N} "
      f"rate={(ind_arr!='UNMAPPED').mean():.4f}")

# ---- weekly formation ----
iso = pd.DataFrame({"date": dates})
iso["key"] = [f"{x.isocalendar()[0]}-W{x.isocalendar()[1]:02d}" for x in dates]
form_idx = [int(g.index.max()) for _, g in iso.groupby("key", sort=True)]
form_idx = [t for t in form_idx if t >= 20 and t + 6 < T]
print(f"FORMATIONS weeks={len(form_idx)} first={dates[form_idx[0]].date()} last={dates[form_idx[-1]].date()}")

# 20d mean turnover (min 15 obs), cumulative-sum based
to_f = np.where(np.isfinite(TOv), TOv, 0.0); to_n = np.isfinite(TOv).astype(float)
cs = np.vstack([np.zeros((1, N)), np.cumsum(to_f, 0)]); cn = np.vstack([np.zeros((1, N)), np.cumsum(to_n, 0)])
def to20(t):
    s = cs[t+1] - cs[t-19]; n = cn[t+1] - cn[t-19]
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

def basket_ret(t, idx):
    """buy t+1 close, sell t+6 close; drop sealed-entry / untraded-exit."""
    if len(idx) == 0:
        return np.nan, 0, 0, 0
    e, x = t + 1, t + 6
    sealed = (Cv[e, idx] / Cv[t, idx] - 1 >= 0.095) & (Cv[e, idx] >= Hv[e, idx] * 0.999)
    ok = (~sealed) & np.isfinite(Cv[e, idx]) & np.isfinite(Cv[x, idx]) & (Vv[e, idx] > 0) & (Vv[x, idx] > 0)
    used = idx[ok]
    if len(used) == 0:
        return np.nan, 0, int(sealed.sum()), int((~ok & ~sealed).sum())
    r = float(np.mean(Cv[x, used] / Cv[e, used] - 1))
    return r, len(used), int(sealed.sum()), int((~ok & ~sealed).sum())

recs = []
funnel_tot = Counter()
for t in form_idx:
    traded = np.isfinite(Cv[t]) & (Vv[t] > 0)
    st_ok = traded & np.isfinite(STv[t]) & (STv[t] == 0)
    price_ok = st_ok & (Cv[t] >= 3)
    eps = eps_at(t)
    eps_ok = price_ok & np.isfinite(eps) & (eps > 0)
    tv = to20(t)
    cand = np.where(eps_ok & np.isfinite(tv))[0]
    if len(cand):
        ranks = pd.Series(tv[cand]).rank(pct=True).values
        pool = cand[ranks <= 0.20]
    else:
        pool = cand
    stages = dict(traded=int(traded.sum()), nonST=int(st_ok.sum()), price3=int(price_ok.sum()),
                  eps_pos=int(eps_ok.sum()), to20_avail=int(len(cand)), pool=int(len(pool)))
    funnel_tot.update(stages)
    inds = ind_arr[pool]
    cnt = Counter(inds.tolist())
    mapped = {k: v for k, v in cnt.items() if k != "UNMAPPED"}
    n_pool = len(pool); n_map = sum(mapped.values())
    if n_map:
        top_ind, top_n = max(mapped.items(), key=lambda kv: kv[1])
        shares_map = np.array(list(mapped.values())) / n_map
        hhi_map = float((shares_map ** 2).sum())
        top_share_map = top_n / n_map
    else:
        top_ind, top_n, hhi_map, top_share_map = "NA", 0, np.nan, np.nan
    top_share_all = (top_n / n_pool) if n_pool else np.nan
    r_pool, used_p, sealed_p, drop_p = basket_ret(t, pool)
    r_ctrl, used_c, sealed_c, drop_c = basket_ret(t, np.where(eps_ok)[0])
    recs.append(dict(t=t, date=dates[t], year=dates[t].year, pool_idx=pool,
                     top_ind=top_ind, top_n=top_n, top_share_all=top_share_all,
                     top_share_map=top_share_map, hhi_map=hhi_map,
                     unmapped=int(cnt.get("UNMAPPED", 0)),
                     r_pool=r_pool, r_ctrl=r_ctrl, used_p=used_p, used_c=used_c,
                     sealed_p=sealed_p, drop_p=drop_p, **stages))

R = pd.DataFrame(recs)
print("FUNNEL_TOTAL stock_weeks " + " ".join(f"{k}={funnel_tot[k]}" for k in
      ["traded","nonST","price3","eps_pos","to20_avail","pool"]))
print("FUNNEL_MEDIAN_PER_WEEK " + " ".join(f"{k}={R[k].median():.1f}" for k in
      ["traded","nonST","price3","eps_pos","to20_avail","pool"]))

print("\nYEAR_TABLE year weeks pool_med pool_min pool_max pool_mean uniq_codes stock_weeks "
      "mapped_share top_industry_agg top_share_agg top_share_week_med top_share_week_max "
      "weeks_top_gt30pct hhi_med unmapped_share")
for y, g in R.groupby("year"):
    all_idx = np.concatenate(g.pool_idx.values) if len(g) else np.array([], dtype=int)
    uniq = len(set(all_idx.tolist()))
    cnt = Counter(ind_arr[all_idx].tolist())
    mapped = {k: v for k, v in cnt.items() if k != "UNMAPPED"}
    n_map = sum(mapped.values())
    top_ind, top_n = max(mapped.items(), key=lambda kv: kv[1]) if mapped else ("NA", 0)
    print(f"YEAR {y} weeks={len(g)} pool_med={g.pool.median():.1f} pool_min={g.pool.min()} "
          f"pool_max={g.pool.max()} pool_mean={g.pool.mean():.1f} uniq_codes={uniq} "
          f"stock_weeks={len(all_idx)} mapped_share={n_map/max(len(all_idx),1):.4f} "
          f"top_industry_agg={top_ind} top_share_agg_mapped={top_n/max(n_map,1):.4f} "
          f"top_share_agg_all={top_n/max(len(all_idx),1):.4f} "
          f"top_share_week_med={g.top_share_map.median():.4f} top_share_week_max={g.top_share_map.max():.4f} "
          f"weeks_top_gt30={int((g.top_share_map>0.30).sum())}/{len(g)} "
          f"hhi_med={g.hhi_map.median():.4f} unmapped_share={g.unmapped.sum()/max(len(all_idx),1):.4f}")

all_idx = np.concatenate(R.pool_idx.values)
cnt_all = Counter(ind_arr[all_idx].tolist())
mapped_all = {k: v for k, v in cnt_all.items() if k != "UNMAPPED"}
n_map_all = sum(mapped_all.values())
print(f"\nOVERALL weeks={len(R)} stock_weeks={len(all_idx)} uniq_codes={len(set(all_idx.tolist()))} "
      f"mapped_share={n_map_all/len(all_idx):.4f} unmapped={cnt_all.get('UNMAPPED',0)}")
for k, v in sorted(mapped_all.items(), key=lambda kv: -kv[1])[:10]:
    print(f"IND_TOP {k} stock_weeks={v} share_mapped={v/n_map_all:.4f} share_all={v/len(all_idx):.4f}")
shares = np.array(list(mapped_all.values())) / n_map_all
print(f"HHI_AGG_mapped={float((shares**2).sum()):.4f} eff_industries={1/float((shares**2).sum()):.2f} "
      f"max_single_share_mapped={shares.max():.4f} gt30pct={bool(shares.max()>0.30)} "
      f"weeks_top_gt30={int((R.top_share_map>0.30).sum())}/{len(R)} "
      f"week_top_share_max={R.top_share_map.max():.4f} week_top_share_med={R.top_share_map.median():.4f}")
# worst week detail
w = R.loc[R.top_share_map.idxmax()]
print(f"UNMAPPED_BOUND unmapped_share_all={cnt_all.get('UNMAPPED',0)/len(all_idx):.4f} "
      f"top_share_all_if_all_unmapped_top={(max(mapped_all.values())+cnt_all.get('UNMAPPED',0))/len(all_idx):.4f}")
print(f"WORST_WEEK date={w.date.date()} pool={w.pool} top_industry={w.top_ind} top_n={w.top_n} "
      f"top_share_mapped={w.top_share_map:.4f} top_share_all={w.top_share_all:.4f} unmapped={w.unmapped}")

def desc(name, s):
    s = pd.Series(s).dropna()
    if len(s) < 2:
        print(f"RET {name} n={len(s)} insufficient"); return
    tstat = s.mean() / (s.std(ddof=1) / math.sqrt(len(s)))
    print(f"RET {name} n={len(s)} mean={s.mean():.4f} med={s.median():.4f} sd={s.std(ddof=1):.4f} "
          f"t={tstat:.2f} win={float((s>0).mean()):.4f} cum={float((1+s).prod()-1):.4f}")

print(f"\nEXEC pool_used_med={R.used_p.median():.1f} sealed_entry_total={int(R.sealed_p.sum())} "
      f"exit_drop_total={int(R.drop_p.sum())} ctrl_used_med={R.used_c.median():.1f}")
for c in COSTS:
    desc(f"pool_net_cost{c:.4f}", R.r_pool - c)
desc("pool_gross", R.r_pool)
desc("ctrl_gross_epspool", R.r_ctrl)
desc("ctrl_net_cost0.0050", R.r_ctrl - 0.005)
desc("excess_pool_minus_ctrl_gross", R.r_pool - R.r_ctrl)
half = len(R) // 2
for label, g in [("seg1_first_half", R.iloc[:half]), ("seg2_second_half", R.iloc[half:])]:
    print(f"SEG {label} {g.date.min().date()}..{g.date.max().date()} weeks={len(g)} pool_med={g.pool.median():.1f}")
    desc(f"{label}_pool_net0.005", g.r_pool - 0.005)
    desc(f"{label}_ctrl_net0.005", g.r_ctrl - 0.005)
    desc(f"{label}_excess_gross", g.r_pool - g.r_ctrl)
for y, g in R.groupby("year"):
    desc(f"year{y}_pool_net0.005", g.r_pool - 0.005)
    desc(f"year{y}_excess_gross", g.r_pool - g.r_ctrl)

print("\nTRIALS this_item=1 frozen_approx_definition no_scan cumulative_exact=未核实")
print("FORMAL_PASS=0")
print("VERDICT industry_data=YES_SW_L1_static_nonPIT_unmapped_listed")
