"""4874 信号月份季节性:候选(冷门池v2)命中率与终值按信号月份拆分,只记录不选优.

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
    rec = dict(t=t, date=dates[t], year=dates[t].year, month=dates[t].month, **stages)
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
          f"dropped_missing={int(R[g+'_dropped'].sum())} used={int(R[g+'_used'].sum())}")

def tstat(s):
    s = pd.Series(s).dropna()
    if len(s) < 2 or s.std(ddof=1) == 0:
        return np.nan
    return float(s.mean() / (s.std(ddof=1) / math.sqrt(len(s))))

# attach pooled returns per formation row index
for g in GROUPS:
    R[g+"_rets"] = ret_store[g]

def seg_stats(label, g):
    out=[f"SEG {label} weeks={len(g)} {g.date.min().date()}..{g.date.max().date()}"]
    rates={}
    for grp in ("cold","base_all","noncold"):
        used=int(g[grp+"_used"].sum()); hits=int(g[grp+"_hits"].sum())
        rates[grp]=hits/used if used else np.nan
        r=np.concatenate(list(g[grp+"_rets"])) if len(g) else np.array([])
        out.append(f"{grp}:hits={hits}/{used} rate={rates[grp]:.6f} mean={r.mean():.4f} med={np.median(r):.4f} p10={np.quantile(r,0.10):.4f} p90={np.quantile(r,0.90):.4f}")
    out.append(f"enrich_cold_vs_base={rates['cold']/rates['base_all']:.4f}" if rates['base_all']>0 else "enrich=NA")
    out.append(f"weekly_hitrate_diff_mean={float((g.cold_hitrate-g.base_all_hitrate).mean()):.6f} t={tstat(g.cold_hitrate-g.base_all_hitrate):.2f}")
    for c in COSTS:
        ch=int(g[f"cold_hits_c{c}"].sum()); bh=int(g[f"base_all_hits_c{c}"].sum())
        cu=int(g.cold_used.sum()); bu=int(g.base_all_used.sum())
        cm=(1+g.cold_meanret)*(1-c)-1; bm=(1+g.base_all_meanret)*(1-c)-1
        out.append(f"cost{c:.4f}:cold_hits={ch} rate={ch/cu:.6f} base_hits={bh} rate={bh/bu:.6f} weekly_net_cold_mean={cm.mean():.4f} t={tstat(cm):.2f} base_mean={bm.mean():.4f} t={tstat(bm):.2f} diff_t={tstat(cm-bm):.2f}")
    print("\n".join(out))

print()
seg_stats("OVERALL", R)
half=len(R)//2
seg_stats("SEG1_first_half", R.iloc[:half]); seg_stats("SEG2_second_half", R.iloc[half:])

print("\nMONTH_TABLE signal_month=formation_date.month (only record, no selection)")
tot_ch=int(R.cold_hits.sum()); tot_cu=int(R.cold_used.sum()); tot_bh=int(R.base_all_hits.sum()); tot_bu=int(R.base_all_used.sum())
month_rows=[]
for m in range(1,13):
    g=R[R.month==m]
    if len(g)==0:
        print(f"MONTH {m:02d} weeks=0"); continue
    inst=g.groupby("year").size()
    cu=int(g.cold_used.sum()); ch=int(g.cold_hits.sum()); bu=int(g.base_all_used.sum()); bh=int(g.base_all_hits.sum())
    cr=np.concatenate(list(g.cold_rets)); br=np.concatenate(list(g.base_all_rets))
    crate=ch/cu if cu else np.nan; brate=bh/bu if bu else np.nan
    enrich=crate/brate if brate and brate>0 else np.nan
    # per year-instance cold hits/used
    yi=[]
    for y,gy in g.groupby("year"):
        yi.append(f"{y}:{int(gy.cold_hits.sum())}/{int(gy.cold_used.sum())}w{len(gy)}")
    net_hits="/".join(str(int(g[f"cold_hits_c{c}"].sum())) for c in COSTS)
    print(f"MONTH {m:02d} weeks={len(g)} year_instances={len(inst)} cold_hits={ch}/{cu} rate={crate:.6f} "
          f"base_hits={bh}/{bu} rate={brate:.6f} enrich={enrich:.4f} "
          f"cold_mean={cr.mean():.4f} med={np.median(cr):.4f} p10={np.quantile(cr,0.10):.4f} p90={np.quantile(cr,0.90):.4f} "
          f"base_mean={br.mean():.4f} med={np.median(br):.4f} "
          f"share_cold_hits={ch/tot_ch:.4f} share_cold_used={cu/tot_cu:.4f} share_base_hits={bh/tot_bh:.4f} "
          f"weekly_cold_ret_mean={g.cold_meanret.mean():.4f} t={tstat(g.cold_meanret):.2f} "
          f"weekly_base_ret_mean={g.base_all_meanret.mean():.4f} t={tstat(g.base_all_meanret):.2f} "
          f"weekly_diff_t={tstat(g.cold_meanret-g.base_all_meanret):.2f} "
          f"cold_net_hits_c025/05/1={net_hits} years={' '.join(yi)}")
    month_rows.append((m,ch,cu,crate,bh,brate))
# concentration
srt=sorted(month_rows,key=lambda x:-x[1])
for k in (1,2,3,4,6):
    print(f"CONC top{k}_months_by_cold_hits={[x[0] for x in srt[:k]]} hits={sum(x[1] for x in srt[:k])}/{tot_ch} share={sum(x[1] for x in srt[:k])/tot_ch:.4f} used_share={sum(x[2] for x in srt[:k])/tot_cu:.4f}")
srtb=sorted(month_rows,key=lambda x:-x[4])
for k in (3,6):
    print(f"CONC_BASE top{k}_months={[x[0] for x in srtb[:k]]} hits={sum(x[4] for x in srtb[:k])}/{tot_bh} share={sum(x[4] for x in srtb[:k])/tot_bh:.4f}")
print(f"MONTHS cold_zero_hit_months={[x[0] for x in month_rows if x[1]==0]} cold_hit_months={sum(1 for x in month_rows if x[1]>0)}/12")
# halves by month sign stability (descriptive)
for m in range(1,13):
    g1=R.iloc[:half]; g2=R.iloc[half:]
    a=g1[g1.month==m]; b=g2[g2.month==m]
    def hr(g): return f"{int(g.cold_hits.sum())}/{int(g.cold_used.sum())}={g.cold_hits.sum()/max(g.cold_used.sum(),1):.6f}" if len(g) else "NA"
    print(f"MONTH_HALVES {m:02d} seg1={hr(a)} seg2={hr(b)}")
print("REF4805 market_monthly_seasonality: Feb strong/Sep mean driven by 2024-09, n~3/month, no reliable seasonality (cited, not recomputed)")
print("NOTE overlapping weekly 10d holds; per-month year_instances~3, cold hits total small; 12 cells multiple comparison; record only, no month selection")
print("MAXDD overlapping_weekly_10d_holds=不适用/未核实")
print("TRIALS this_item=1 frozen_definition 12_month_cells no_scan cumulative_exact=未核实")
print("FORMAL_PASS=0")
