"""4877 市值分层:候选按流通市值五分位拆分终值与命中率,对照组同分层,只记录.

机制先行:小流通市值更易被资金推动、也更易困境/低流动;冷门池v2已用
价>=3+非ST+epsTTM>0剔困境尾部,市值分层只记录异质性(哪一层终值/
10日+50%命中更高),不选优、不作买信号,formal_pass=0.

候选=冷门池v2(4864口径,4807/4808冻结近似,非62冻结规则复刻):
 每ISO周最后交易日t形成(t>=20且t+10存在);有成交->isST已知且=0
 (缺失fail-closed)->close>=3->pubDate<=t最近一期epsTTM>0(PIT)
 ->近20日平均换手(>=15非空)在eps合格且换手可用池内分位<=20%.
对照组=eps合格非冷门(同eps门、换手分位>20%);另附全池
 (有成交+isST=0+close>=3)同分层作参照.
流通市值:本地日线无流通市值字段,用代理 float_mktcap_proxy=
 amount[t]*100/turnover[t](turnover以%计的假设;常数因子不影响
 五分位排序),代理未核实(换手字段口径/单位/复权未核实);amount或
 turnover缺失/<=0则代理缺失,该股周不入分层并计数,不顺延不用旧值.
五分位事前口径:每形成周以eps合格且换手可用池(候选+对照母池)内
 代理市值横截面20/40/60/80分位为切点,Q1最小..Q5最大;候选/对照/
 全池共用同一切点分层(同层市值区间可比),切点只用t日已知数据.
入场/离场:T+1 open[t+1]买、close[t+10]卖;终值=1+r,r=close[t+10]/
 open[t+1]-1;命中r>=50%;净口径(1+r)*(1-cost)-1,cost三档
 0.25%/0.5%/1%.封板剔除:入场日一字涨停近似(open/prev_close-1
 >=9.5%且open>=high*0.999且low>=open*0.999);入场/出场无行/无价/
 无量剔除计数(停牌/退市不顺延).
两段=形成周序列时间前后半;按周t=周均值/周命中率差序列t(周频10日
 持有重叠,t偏乐观).trial:本项1个冻结分层定义,无扫描/不选优;
 累计trial精确数未核实.
"""
import sys, os, math
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import numpy as np, pandas as pd
from collections import Counter

WS = os.path.expanduser("~/workspace")
DAILY = os.environ.get("ASHARE_DAILY", f"{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
FIN = os.environ.get("ASHARE_FIN", f"{WS}/ashare-data/research/data/cache_fin_bs.parquet")
COSTS = (0.0025, 0.005, 0.01)
GROUPS = ("cold", "noncold", "base_all")
BUCKETS = (1, 2, 3, 4, 5)

d = pd.read_csv(DAILY, usecols=["date", "code", "open", "high", "low", "close",
                                "volume", "amount", "prev_close", "isST", "turnover"],
                dtype={"code": str})
d["code"] = d["code"].str.zfill(6)
d["date"] = pd.to_datetime(d["date"])
print(f"DAILY rows={len(d)} dates={d.date.min().date()}..{d.date.max().date()} "
      f"ndates={d.date.nunique()} codes={d.code.nunique()} fields={list(d.columns)}")
print("MKTCAP_FIELD absent_in_daily=1 proxy=amount*100/turnover proxy_verified=0")
miss = d[d.isST.isna()]
print(f"ISST_MISSING rows={len(miss)} "
      f"range={(str(miss.date.min().date())+'..'+str(miss.date.max().date())) if len(miss) else 'none'} "
      f"policy=fail_closed_exclude")

def piv(col):
    return d.pivot_table(index="date", columns="code", values=col, aggfunc="last").sort_index()
cols = ["open", "high", "low", "close", "volume", "amount", "prev_close", "isST", "turnover"]
panels = {c: piv(c) for c in cols}
dates = list(panels["close"].index); codes = list(panels["close"].columns)
T, N = panels["close"].shape
O, H, L, C, V, AMT, PC, ST, TO = [panels[c].values.astype(float) for c in cols]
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

# records: (week_order, year, group, bucket, return)
rec_rows = []
weekly = []          # per week/group/bucket aggregates for weekly t
funnel_tot = Counter()
exec_tot = Counter()
proxy_missing = Counter()
cutoffs_all = []
for wi, t in enumerate(form_idx):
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
    # proxy float mktcap at t (formation-day known)
    with np.errstate(invalid="ignore", divide="ignore"):
        proxy = np.where(np.isfinite(AMT[t]) & (AMT[t] > 0) & np.isfinite(TO[t]) & (TO[t] > 0),
                         AMT[t] * 100.0 / TO[t], np.nan)
    cand_proxy_ok = cand[np.isfinite(proxy[cand])]
    if len(cand_proxy_ok) < 50:
        print(f"WARN week={dates[t].date()} cand_proxy_ok={len(cand_proxy_ok)} skip_week")
        continue
    cuts = np.quantile(proxy[cand_proxy_ok], [0.2, 0.4, 0.6, 0.8])
    cutoffs_all.append(cuts)
    def bucket_of(idx):
        p = proxy[idx]
        b = np.searchsorted(cuts, p, side="left") + 1  # 1..5, nan -> 5 handled by mask
        return np.where(np.isfinite(p), b, 0)
    idx_map = dict(cold=cold, noncold=noncold, base_all=np.where(price_ok)[0])
    for g in GROUPS:
        idx = idx_map[g]
        b = bucket_of(idx)
        proxy_missing[g] += int((b == 0).sum())
        exec_tot[f"{g}_formed_all"] += int(len(idx))
        for q in BUCKETS:
            sub = idx[b == q]
            cnt, r = evaluate(t, sub)
            for k in ("formed", "sealed", "dropped", "used", "hits"):
                exec_tot[f"{g}_Q{q}_{k}"] += cnt[k]
            weekly.append(dict(wi=wi, date=dates[t], year=dates[t].year, group=g, bucket=q,
                               used=cnt["used"], hits=cnt["hits"],
                               meanret=float(np.mean(r)) if len(r) else np.nan,
                               hitrate=cnt["hits"] / cnt["used"] if cnt["used"] else np.nan))
            if len(r):
                rec_rows.append(pd.DataFrame(dict(wi=wi, year=dates[t].year, group=g,
                                                  bucket=q, r=r)))

R = pd.concat(rec_rows, ignore_index=True)
W = pd.DataFrame(weekly)
half_wi = len(form_idx) // 2
R["seg"] = np.where(R.wi < half_wi, 1, 2)
W["seg"] = np.where(W.wi < half_wi, 1, 2)
cuts_arr = np.array(cutoffs_all) / 1e8  # 亿元
print("FUNNEL_TOTAL stock_weeks " + " ".join(f"{k}={funnel_tot[k]}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))
for g in GROUPS:
    print(f"PROXY {g} formed_all={exec_tot[g+'_formed_all']} proxy_missing_excluded={proxy_missing[g]} "
          f"layered_formed={sum(exec_tot[f'{g}_Q{q}_formed'] for q in BUCKETS)} "
          f"sealed={sum(exec_tot[f'{g}_Q{q}_sealed'] for q in BUCKETS)} "
          f"dropped={sum(exec_tot[f'{g}_Q{q}_dropped'] for q in BUCKETS)} "
          f"used={sum(exec_tot[f'{g}_Q{q}_used'] for q in BUCKETS)}")
print("CUTOFF_MEDIAN_YI " + " ".join(f"p{int(p*100)}={np.median(cuts_arr[:,i]):.2f}"
      for i, p in enumerate([0.2, 0.4, 0.6, 0.8])) +
      " (weekly cross-sectional cutoffs on eps+to20 pool, median across weeks)")
print(f"SEG_SPLIT seg1_weeks={half_wi} seg2_weeks={len(form_idx)-half_wi} "
      f"seg1={dates[form_idx[0]].date()}..{dates[form_idx[half_wi-1]].date()} "
      f"seg2={dates[form_idx[half_wi]].date()}..{dates[form_idx[-1]].date()}")

def tstat(s):
    s = pd.Series(s).dropna()
    if len(s) < 2 or s.std(ddof=1) == 0:
        return np.nan
    return float(s.mean() / (s.std(ddof=1) / math.sqrt(len(s))))

def bucket_table(label, sub):
    print(f"\nBUCKET_TABLE {label}")
    for g in GROUPS:
        for q in BUCKETS:
            r = sub[(sub.group == g) & (sub.bucket == q)].r.values
            if len(r) == 0:
                print(f"{g} Q{q} n=0"); continue
            term = 1 + r
            line = (f"{g} Q{q} n={len(r)} hits={int((r>=0.5).sum())} hitrate={float((r>=0.5).mean()):.6f} "
                    f"term_mean={term.mean():.4f} term_p10={np.quantile(term,0.10):.4f} "
                    f"term_med={np.quantile(term,0.50):.4f} term_p90={np.quantile(term,0.90):.4f} "
                    f"ret_mean={r.mean():.4f}")
            for c in COSTS:
                net = (1 + r) * (1 - c) - 1
                line += (f" | cost{c:.4f}:hit={float((net>=0.5).mean()):.6f} "
                         f"term_med={np.quantile(1+net,0.50):.4f} ret_mean={net.mean():.4f}")
            print(line)
        r = sub[sub.group == g].r.values
        if len(r):
            print(f"{g} ALL n={len(r)} hits={int((r>=0.5).sum())} hitrate={float((r>=0.5).mean()):.6f} "
                  f"term_med={np.quantile(1+r,0.50):.4f} term_p10={np.quantile(1+r,0.10):.4f} "
                  f"term_p90={np.quantile(1+r,0.90):.4f} ret_mean={r.mean():.4f}")

bucket_table("OVERALL", R)
bucket_table("SEG1_first_half", R[R.seg == 1])
bucket_table("SEG2_second_half", R[R.seg == 2])
for y in sorted(R.year.unique()):
    bucket_table(f"YEAR{int(y)}", R[R.year == y])

print("\nWEEKLY_T cold_vs_noncold per bucket (paired weeks, overlapping holds, t optimistic)")
for label, wsub in [("OVERALL", W), ("SEG1", W[W.seg == 1]), ("SEG2", W[W.seg == 2])]:
    for q in BUCKETS:
        a = wsub[(wsub.group == "cold") & (wsub.bucket == q)].set_index("wi")
        b = wsub[(wsub.group == "noncold") & (wsub.bucket == q)].set_index("wi")
        j = a.join(b, lsuffix="_cold", rsuffix="_noncold", how="inner")
        j = j[(j.used_cold > 0) & (j.used_noncold > 0)]
        for c in (0.0,) + COSTS:
            dm = ((1 + j.meanret_cold) * (1 - c) - 1) - ((1 + j.meanret_noncold) * (1 - c) - 1)
            print(f"{label} Q{q} cost={c:.4f} weeks={len(j)} weekly_ret_diff_mean={dm.mean():.4f} t={tstat(dm):.2f} "
                  f"hitrate_diff_mean={(j.hitrate_cold-j.hitrate_noncold).mean():.6f} "
                  f"t_hit={tstat(j.hitrate_cold-j.hitrate_noncold):.2f}")
    # all-bucket weekly diff for reference
    def agg_all(grp):
        rows = {}
        for wi_, x in wsub[wsub.group == grp].groupby("wi"):
            u = x.used.sum()
            rows[wi_] = dict(used=u, hits=x.hits.sum(),
                             meanret=np.average(x.meanret, weights=x.used) if u else np.nan)
        return pd.DataFrame.from_dict(rows, orient="index")
    a = agg_all("cold"); b = agg_all("noncold")
    j = a.join(b, lsuffix="_cold", rsuffix="_noncold", how="inner")
    j = j[(j.used_cold > 0) & (j.used_noncold > 0)]
    dm = j.meanret_cold - j.meanret_noncold
    print(f"{label} ALL cost=0.0000 weeks={len(j)} weekly_ret_diff_mean={dm.mean():.4f} t={tstat(dm):.2f}")

print("\nMAXDD overlapping_weekly_10d_holds=不适用/未核实(非单一组合净值)")
print("TRIALS this_item=1 frozen_layering no_scan_no_selection cumulative_exact=未核实")
print("FORMAL_PASS=0")
