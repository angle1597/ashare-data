"""4875 最大连续亏损周数与回撤持续期:候选(冷门池v2)与等权基准对照,附按周t,只记录.

机制先行:低换手=被忽视/流动性折价,价>=3+非ST+epsTTM>0剔困境尾部;
4864已测其10日+50%命中反富集(0.2221)。本项不测命中,只记录路径风险:
若冷门池真有防御性,其周净收益连续亏损周数与净值水下持续期应短于等权基准;
若只是低波动+无alpha,则亏损周更密/水下更久。只记录,formal_pass=0。

口径(与4864/4865对齐,周频非重叠再平衡以便净值/持续期可定义):
- 冷门池v2冻结近似(4807/4864,非62冻结规则复刻):每ISO周最后交易日t形成
  (t>=20且t+10存在,共149周,与4864同形成集);有成交->isST已知且=0
  (缺失fail-closed)->close>=3->pubDate<=t最近一期epsTTM>0(PIT)
  ->近20日平均换手(>=15个非空)在eps合格池内横截面分位<=20%。
- 等权基准=同形成日全池(有成交+isST=0+close>=3,4865宇宙的周频同构版),
  同入场/离场/封板口径;另附4865日频等权基准按ISO周复利的参照序列。
- 入场/离场:T+1,open[t+1]等权买入,下一形成周首个交易日open[t_next+1]
  等权卖出并换入新池(持有约5个交易日,周与周非重叠、首尾相接);
  入场日一字涨停近似剔除,入场/离场无行/无价/无量剔除计数(不顺延)。
- 周净收益两口径:全换手上界(1+毛)*(1-cost)-1与换手调整
  (1+毛)*(1-cost*当周替换比例)-1,cost=0.25%/0.5%/1%为往返总成本;
  池保留率冷门中位约92.5%/基准约99.7%,全换手为极端上界、换手调整
  为主口径(等权漂移再平衡的权重微调成本未计,未核实)。
- 最大连续亏损周=周净收益<0的最长连续段;回撤持续期=周净值(起点1)
  前高周->谷底周、->恢复周(首次>=前高)的周数,未恢复记删失;
  另报最长水下段(任一前高->恢复)与水下周占比。
- 两段=149周时间前后半;逐年按入场周年份;按周t=周序列均值t。
trial:本项1个冻结定义,无扫描;累计trial精确数未核实。
"""
import sys, os, math
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import numpy as np, pandas as pd
from collections import Counter

WS = os.path.expanduser("~/workspace")
DAILY = os.environ.get("ASHARE_DAILY", f"{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
FIN = os.environ.get("ASHARE_FIN", f"{WS}/ashare-data/research/data/cache_fin_bs.parquet")
COSTS = (0.0, 0.0025, 0.005, 0.01)
GROUPS = ("cold", "base_all")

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
_ref = panels["close"]
panels = {c: p.reindex(index=_ref.index, columns=_ref.columns) for c, p in panels.items()}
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
all_form = [int(g.index.max()) for _, g in iso.groupby("key", sort=True)]
form_idx = [t for t in all_form if t >= 20 and t + 10 < T]
# exit index = next ISO formation +1 (first trading day of week after next formation week start)
next_form = {t: all_form[all_form.index(t) + 1] for t in form_idx}
print(f"FORMATIONS weeks={len(form_idx)} first={dates[form_idx[0]].date()} last={dates[form_idx[-1]].date()} "
      f"entry_first={dates[form_idx[0]+1].date()} exit_last={dates[next_form[form_idx[-1]]+1].date()}")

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

def weekly_ret(t, idx):
    """Equal-weight open[t+1] -> open[t_next+1] gross return; counts."""
    e, x = t + 1, next_form[t] + 1
    if len(idx) == 0:
        return dict(formed=0, sealed=0, dropped=0, used=0), np.nan
    with np.errstate(invalid="ignore", divide="ignore"):
        sealed = (O[e, idx] / PC[e, idx] - 1 >= 0.095) & (O[e, idx] >= H[e, idx] * 0.999) \
                 & (L[e, idx] >= O[e, idx] * 0.999)
    sealed = np.where(np.isfinite(sealed), sealed, False)
    ok = (~sealed) & np.isfinite(O[e, idx]) & (O[e, idx] > 0) & np.isfinite(O[x, idx]) \
         & (O[x, idx] > 0) & (V[e, idx] > 0) & (V[x, idx] > 0)
    used = idx[ok]
    r = float(np.mean(O[x, used] / O[e, used] - 1)) if len(used) else np.nan
    return (dict(formed=int(len(idx)), sealed=int(sealed.sum()),
                 dropped=int((~ok & ~sealed).sum()), used=int(len(used))), r)

recs = []
funnel_tot = Counter()
prev_pool = {}
retention = {g: [] for g in GROUPS}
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
    idx_map = dict(cold=cold, base_all=np.where(price_ok)[0])
    rec = dict(t=t, form_date=dates[t], entry_date=dates[t + 1],
               exit_date=dates[next_form[t] + 1], year=dates[t + 1].year, **stages)
    for g in GROUPS:
        cnt, r = weekly_ret(t, idx_map[g])
        rec[f"{g}_gross"] = r
        for k, v in cnt.items():
            rec[f"{g}_{k}"] = v
        cur = set(idx_map[g].tolist())
        if g in prev_pool and prev_pool[g]:
            ret = len(cur & prev_pool[g]) / len(prev_pool[g])
            retention[g].append(ret)
            rec[f"{g}_turnover_frac"] = 1.0 - ret
        else:
            rec[f"{g}_turnover_frac"] = 1.0
        prev_pool[g] = cur
    recs.append(rec)

R = pd.DataFrame(recs)
print("FUNNEL_TOTAL stock_weeks " + " ".join(f"{k}={funnel_tot[k]}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))
print("FUNNEL_MEDIAN_PER_WEEK " + " ".join(f"{k}={R[k].median():.1f}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))
for g in GROUPS:
    print(f"EXEC {g} formed={int(R[g+'_formed'].sum())} sealed_excluded={int(R[g+'_sealed'].sum())} "
          f"dropped_missing={int(R[g+'_dropped'].sum())} used={int(R[g+'_used'].sum())} "
          f"used_median_per_week={R[g+'_used'].median():.1f} "
          f"pool_retention_median={np.median(retention[g]):.4f} mean={np.mean(retention[g]):.4f}")

def tstat(s):
    s = pd.Series(s).dropna().astype(float)
    if len(s) < 2 or s.std(ddof=1) == 0:
        return np.nan
    return float(s.mean() / (s.std(ddof=1) / math.sqrt(len(s))))

def max_streak(mask):
    """Longest run of True; return (len, start_idx, end_idx) 0-based inclusive."""
    best = (0, -1, -1); cur = 0; start = 0
    for i, m in enumerate(mask):
        if m:
            if cur == 0:
                start = i
            cur += 1
            if cur > best[0]:
                best = (cur, start, i)
        else:
            cur = 0
    return best

def dd_stats(rets):
    """NAV from 1.0; deepest DD episode + longest underwater episode."""
    nav = np.concatenate([[1.0], np.cumprod(1 + np.asarray(rets, dtype=float))])
    peak = np.maximum.accumulate(nav)
    dd = nav / peak - 1
    trough = int(np.argmin(dd))
    # peak index for deepest: last index <= trough attaining peak[trough]
    pk = int(np.max(np.where(nav[:trough + 1] >= peak[trough] - 1e-12)[0])) if trough > 0 else 0
    rec = next((i for i in range(trough + 1, len(nav)) if nav[i] >= nav[pk] - 1e-12), None)
    # underwater episodes: segments where nav < running peak
    episodes = []
    i = 1
    while i < len(nav):
        if nav[i] < peak[i] - 1e-12:
            p = int(np.max(np.where(nav[:i] >= peak[i] - 1e-12)[0]))
            j = i
            while j < len(nav) and nav[j] < nav[p] - 1e-12:
                j += 1
            recovered = j < len(nav)
            episodes.append(dict(peak=p, trough=int(p + np.argmin(nav[p:(j if recovered else len(nav))])),
                                 end=(j if recovered else len(nav) - 1), recovered=recovered,
                                 depth=float(np.min(nav[p:(j if recovered else len(nav))]) / nav[p] - 1)))
            i = j + 1 if recovered else len(nav)
        else:
            i += 1
    longest = max(episodes, key=lambda e: e["end"] - e["peak"]) if episodes else None
    uw_weeks = int(np.sum(nav[1:] < peak[1:] - 1e-12))
    return dict(nav_end=float(nav[-1]), maxdd=float(dd[trough]), dd_peak=pk, dd_trough=trough,
                dd_recovery=rec, dd_peak_to_trough=trough - pk,
                dd_peak_to_recovery=(rec - pk if rec is not None else None),
                dd_censored_weeks=(len(nav) - 1 - pk if rec is None else None),
                longest=longest, uw_weeks=uw_weeks, n=len(rets),
                cur_dd=float(dd[-1]))

def fmt_date(idx, frame):
    """NAV index i (0=start) -> entry_date of week i (i>=1) label."""
    if idx == 0:
        return f"start({frame.entry_date.iloc[0].date()}前)"
    return str(frame.entry_date.iloc[idx - 1].date())

def series_block(label, frame, g, cost, turnover_adj=False):
    gross = frame[f"{g}_gross"].values.astype(float)
    if turnover_adj:
        net = (1 + gross) * (1 - cost * frame[f"{g}_turnover_frac"].values.astype(float)) - 1
    else:
        net = (1 + gross) * (1 - cost) - 1
    ls = max_streak(net < 0); ws = max_streak(net > 0)
    dd = dd_stats(net)
    def rng(s):
        if s[0] == 0:
            return "none"
        return f"{frame.entry_date.iloc[s[1]].date()}..{frame.entry_date.iloc[s[2]].date()}"
    lg = dd["longest"]
    lg_str = ("none" if lg is None else
              f"peak={fmt_date(lg['peak'], frame)} trough={fmt_date(lg['trough'], frame)} "
              f"end={fmt_date(lg['end'], frame)} recovered={lg['recovered']} "
              f"peak_to_end_weeks={lg['end']-lg['peak']} depth={lg['depth']:.4f}")
    print(f"SERIES {label} {g} cost={cost:.4f}{' turnover_adj' if turnover_adj else ' full_turnover'} weeks={len(net)} "
          f"mean={net.mean():.6f} sd={net.std(ddof=1):.6f} t={tstat(net):.2f} "
          f"median={np.median(net):.6f} p10={np.quantile(net,0.10):.6f} p90={np.quantile(net,0.90):.6f} "
          f"win_weeks={int((net>0).sum())} loss_weeks={int((net<0).sum())} "
          f"terminal={dd['nav_end']:.4f} maxdd={dd['maxdd']:.4f} cur_dd={dd['cur_dd']:.4f}")
    print(f"  LOSS_STREAK max={ls[0]} weeks range_entry={rng(ls)} "
          f"WIN_STREAK max={ws[0]} range_entry={rng(ws)}")
    print(f"  DRAWDOWN deepest peak={fmt_date(dd['dd_peak'], frame)} trough={fmt_date(dd['dd_trough'], frame)} "
          f"recovery={fmt_date(dd['dd_recovery'], frame) if dd['dd_recovery'] is not None else '未恢复(删失)'} "
          f"peak_to_trough_weeks={dd['dd_peak_to_trough']} "
          f"peak_to_recovery_weeks={dd['dd_peak_to_recovery'] if dd['dd_peak_to_recovery'] is not None else 'NA'} "
          f"censored_weeks_to_end={dd['dd_censored_weeks'] if dd['dd_censored_weeks'] is not None else 'NA'} "
          f"underwater_weeks={dd['uw_weeks']}/{dd['n']} share={dd['uw_weeks']/dd['n']:.4f}")
    print(f"  LONGEST_UNDERWATER {lg_str}")
    return net

print()
nets = {}
for cost in COSTS:
    for g in GROUPS:
        nets[(g, cost)] = series_block("OVERALL", R, g, cost)
    diff = nets[("cold", cost)] - nets[("base_all", cost)]
    print(f"DIFF cold-base cost={cost:.4f} mean={diff.mean():.6f} sd={diff.std(ddof=1):.6f} "
          f"t={tstat(diff):.2f} weeks_cold_better={int((diff>0).sum())}/{len(diff)}")

print("\nTURNOVER_ADJ cost drag = cost * replaced_fraction (first week frac=1)")
tnets = {}
for cost in COSTS[1:]:
    for g in GROUPS:
        tnets[(g, cost)] = series_block("OVERALL", R, g, cost, turnover_adj=True)
    diff = tnets[("cold", cost)] - tnets[("base_all", cost)]
    print(f"DIFF_TURNOVER_ADJ cold-base cost={cost:.4f} mean={diff.mean():.6f} sd={diff.std(ddof=1):.6f} "
          f"t={tstat(diff):.2f} weeks_cold_better={int((diff>0).sum())}/{len(diff)}")

half = len(R) // 2
for label, frame in [("SEG1_first_half", R.iloc[:half].reset_index(drop=True)),
                     ("SEG2_second_half", R.iloc[half:].reset_index(drop=True))]:
    print(f"\n{label} weeks={len(frame)} entry {frame.entry_date.iloc[0].date()}..{frame.entry_date.iloc[-1].date()}")
    for cost in (0.0, 0.005):
        for g in GROUPS:
            series_block(label, frame, g, cost)
        c = (1 + frame.cold_gross.values) * (1 - cost) - 1
        b = (1 + frame.base_all_gross.values) * (1 - cost) - 1
        print(f"DIFF {label} cost={cost:.4f} mean={(c-b).mean():.6f} t={tstat(c-b):.2f}")
    tc = series_block(label, frame, "cold", 0.005, turnover_adj=True)
    tb = series_block(label, frame, "base_all", 0.005, turnover_adj=True)
    print(f"DIFF_TURNOVER_ADJ {label} cost=0.0050 mean={(tc-tb).mean():.6f} t={tstat(tc-tb):.2f}")

print("\nYEARLY by entry year (cost=0.005; streak within year only, cross-year streak in OVERALL)")
for y, frame0 in R.groupby("year"):
    frame = frame0.reset_index(drop=True)
    for g in GROUPS:
        series_block(f"YEAR{y}", frame, g, 0.005)
    c = (1 + frame.cold_gross.values) * 0.995 - 1
    b = (1 + frame.base_all_gross.values) * 0.995 - 1
    print(f"DIFF YEAR{y} cost=0.0050 mean={(c-b).mean():.6f} t={tstat(c-b):.2f}")
    tc = series_block(f"YEAR{y}", frame, "cold", 0.005, turnover_adj=True)
    tb = series_block(f"YEAR{y}", frame, "base_all", 0.005, turnover_adj=True)
    print(f"DIFF_TURNOVER_ADJ YEAR{y} cost=0.0050 mean={(tc-tb).mean():.6f} t={tstat(tc-tb):.2f}")

# 4865 reference: daily EW (isST==0, close>=3) compounded within ISO week,
# aligned to candidate entry weeks; B-model cost amortised daily.
print("\nREF4865 daily EW benchmark weekly-compounded, aligned to entry weeks")
with np.errstate(invalid="ignore", divide="ignore"):
    daily_ret_panel = C / PC - 1
sel = np.isfinite(ST) & (ST == 0) & np.isfinite(C) & (C >= 3) & np.isfinite(daily_ret_panel) & (PC > 0)
cnt = sel.sum(axis=1)
daily_ew = np.where(cnt > 0, np.nansum(np.where(sel, daily_ret_panel, 0.0), axis=1) / np.maximum(cnt, 1), np.nan)
week_key = {}
for i, dt in enumerate(dates):
    week_key.setdefault(f"{dt.isocalendar()[0]}-W{dt.isocalendar()[1]:02d}", []).append(i)
ref_gross, ref_b05 = [], []
for _, row in R.iterrows():
    ed = row.entry_date
    idxs = week_key[f"{ed.isocalendar()[0]}-W{ed.isocalendar()[1]:02d}"]
    idxs = [i for i in idxs if np.isfinite(daily_ew[i])]
    ref_gross.append(float(np.prod(1 + daily_ew[idxs]) - 1))
    ref_b05.append(float(np.prod((1 + daily_ew[idxs]) * (1 - 0.005) ** (1 / 252)) - 1))
for name, arr in [("ref4865_gross", np.array(ref_gross)), ("ref4865_B0.5%", np.array(ref_b05))]:
    ls = max_streak(arr < 0); dd = dd_stats(arr)
    print(f"REF {name} weeks={len(arr)} mean={arr.mean():.6f} t={tstat(arr):.2f} "
          f"loss_weeks={int((arr<0).sum())} max_loss_streak={ls[0]} "
          f"range_entry={R.entry_date.iloc[ls[1]].date()}..{R.entry_date.iloc[ls[2]].date()} "
          f"terminal={dd['nav_end']:.4f} maxdd={dd['maxdd']:.4f} "
          f"peak_to_trough_weeks={dd['dd_peak_to_trough']} "
          f"peak_to_recovery_weeks={dd['dd_peak_to_recovery'] if dd['dd_peak_to_recovery'] is not None else 'NA未恢复'} "
          f"underwater={dd['uw_weeks']}/{dd['n']}")
print("NOTE ref4865为日频再平衡close/prev_close口径(4865终值毛1.1842/B0.5%1.1673,全区间2023-12-12..2026-12-08),"
      "本参照仅截取149个入场周复利,与候选open-to-open周收益时点差约一个周末跳空,只作量级对照")
print("NOTE 全换手为每周往返成本极端上界,换手调整=成本x替换比例为主口径(池保留率见EXEC行,等权漂移微调成本未计未核实);封板近似/真实滑点未核实")
print("TRIALS this_item=1 frozen_definition no_scan cumulative_exact=未核实")
print("FORMAL_PASS=0")
