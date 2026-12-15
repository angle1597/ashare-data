"""4868 退市前最后20日样本处理核对:含退市样本在冷门池占比与终值影响(含/不含对比).

机制/目的:4675 显示剔88尾部代理码使全市场等权终值 1.1240->1.1316(+0.68%相对),
但冷门池(4864 v2)是小池且低换手/低价尾部更可能混入将退市码,幸存者偏差在
冷门池可能被放大;本项量化尾部代理码在冷门池的占比,以及含/不含对命中率、
单笔收益分布与周等权诊断终值的影响。诊断项,非策略,formal_pass=0。

尾部代理(同4675):原始日线中最后日期 < 2026-12-01 的代码(真退市名单未核实,
混入长期停牌/数据截断)。敏感性代理:最后日期 <= 数据末端前第21个交易日
(即缺席最后20个交易日)。**按尾部代理剔除使用未来信息,不可交易**;可交易
口径只能点时纳入(含后来退市者),剔除版仅量偏差大小。

最后20日处理:尾部码自身最后20个交易行内的形成观测单独标记(last20);
主口径同4864:入场 open[t+1]/出场 close[t+10] 日历口径,无行/无价/无量
剔除计数、不顺延。敏感性:对"入场可成交但出场缺失"的冷门观测,分别以
(甲)末个可用收盘价结转、(乙)-100%(归零) 两界 imput 终值/命中,量处理
方式本身的影响(真实退市回收价值未核实)。

冷门池 v2 冻结近似同4864(非62冻结规则复刻):每ISO周最后交易日t形成
(t>=20且t+10存在);有成交->点时isST已知且=0(缺失fail-closed)->close>=3
->pubDate<=t最近一期epsTTM>0(PIT)->近20日平均换手(>=15非空)在eps合格
且换手可用池内横截面分位<=20%。入场 T+1 open[t+1],出场 close[t+10],
命中=close[t+10]/open[t+1]-1>=50%;成本三档 0.25%/0.5%/1% 净命中
(1+r)(1-cost)-1>=50%。入场一字涨停近似剔除计数(同4864)。
对照组:全池(base_all,有成交+isST=0+close>=3)含/剔尾部;eps合格非冷门。
终值=周等权收益连乘诊断指数(周频形成、10日持有相互重叠,非单一组合净值,
不可直接交易);同时报单笔收益中位/p10/p90。两段=形成周时间前后半,逐年,
按周配对差 t。trial:本项1个冻结定义+1个代理敏感性,无扫描。
"""
import sys, os, math
sys.path.insert(0, os.path.expanduser("~/workspace/.pylibs"))
import numpy as np, pandas as pd
from collections import Counter

WS = os.path.expanduser("~/workspace")
DAILY = os.environ.get("ASHARE_DAILY", f"{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
FIN = os.environ.get("ASHARE_FIN", f"{WS}/ashare-data/research/data/cache_fin_bs.parquet")
COSTS = (0.0025, 0.005, 0.01)
GROUPS = ("cold_all", "cold_ex_tail", "cold_ex_last20", "cold_tail", "cold_tail_last20",
          "base_all", "base_ex_tail", "noncold_all", "noncold_ex_tail")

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

# --- 尾部代理(未来信息,仅诊断) ---
last_idx = np.full(N, -1)
for j in range(N):
    nz = np.where(np.isfinite(C[:, j]))[0]
    if len(nz):
        last_idx[j] = nz[-1]
cut = pd.Timestamp("2026-12-01")
tail = np.array([last_idx[j] >= 0 and dates[last_idx[j]] < cut for j in range(N)])
tail70 = np.array([last_idx[j] >= 0 and dates[last_idx[j]] < pd.Timestamp("2026-01-01") for j in range(N)])
sens_cut_idx = T - 21  # 缺席最后20个交易日
tail_sens = np.array([0 <= last_idx[j] <= sens_cut_idx for j in range(N)])
_tl = [dates[i] for i in last_idx[tail]]
print(f"TAIL_PROXY last_date<{cut.date()} codes={int(tail.sum())} "
      f"last_range={min(_tl).date()}..{max(_tl).date()} "
      f"lt2026-01-01={int(tail70.sum())} true_delist_list=未核实")
print(f"TAIL_SENS last_date<={dates[sens_cut_idx].date()}(缺席最后20交易日) codes={int(tail_sens.sum())}")
# last20: 尾部码自身最后20个交易行(有收盘价的行)的日期下标集合
last20_mask = np.zeros((T, N), dtype=bool)
for j in np.where(tail)[0]:
    rows = np.where(np.isfinite(C[:, j]))[0][-20:]
    last20_mask[rows, j] = True
print(f"LAST20 cells={int(last20_mask.sum())} codes={int(tail.sum())} per_code_max=20")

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
    """同4864:封板/缺失剔除计数;另返回入场可成交但出场缺失者的结转/归零收益。"""
    e, x = t + 1, t + 10
    empty = (dict(formed=0, sealed=0, dropped=0, used=0, hits=0, exit_missing=0),
             np.array([]), np.array([]), np.array([], dtype=int), np.array([], dtype=int))
    if len(idx) == 0:
        return empty
    with np.errstate(invalid="ignore", divide="ignore"):
        sealed = (O[e, idx] / PC[e, idx] - 1 >= 0.095) & (O[e, idx] >= H[e, idx] * 0.999) \
                 & (L[e, idx] >= O[e, idx] * 0.999)
    sealed = np.where(np.isfinite(sealed), sealed, False)
    entry_ok = (~sealed) & np.isfinite(O[e, idx]) & (O[e, idx] > 0) & (V[e, idx] > 0)
    exit_ok = np.isfinite(C[x, idx]) & (C[x, idx] > 0) & (V[x, idx] > 0)
    ok = entry_ok & exit_ok
    used = idx[ok]
    r = C[x, used] / O[e, used] - 1 if len(used) else np.array([])
    em = idx[entry_ok & ~exit_ok]  # 入场可成交、出场缺失(停牌/退市/无量)
    r_carry = np.array([])
    if len(em):
        carry = np.full(len(em), np.nan)
        for k, j in enumerate(em):
            col = C[:x + 1, j]
            nz = np.where(np.isfinite(col) & (col > 0))[0]
            if len(nz):
                carry[k] = col[nz[-1]]
        r_carry = carry / O[e, em] - 1
    cnt = dict(formed=int(len(idx)), sealed=int(sealed.sum()),
               dropped=int((~ok & ~sealed).sum()), used=int(len(used)),
               hits=int((r >= 0.50).sum()), exit_missing=int(len(em)))
    return cnt, r, r_carry, used, em

recs = []
funnel_tot = Counter(); tail_funnel = Counter(); last20_funnel = Counter()
ret_store = {g: [] for g in GROUPS}
cold_unique, cold_tail_unique = set(), set()
sens_cold_formed = sens_cold_used = sens_cold_hits = 0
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
    for name, m in [("traded", traded), ("nonST", st_ok), ("price3", price_ok),
                    ("eps_pos", eps_ok)]:
        tail_funnel[name] += int((m & tail).sum())
        last20_funnel[name] += int((m & last20_mask[t]).sum())
    tail_funnel["to20_avail"] += int(sum(1 for j in cand if tail[j]))
    tail_funnel["pool"] += int(sum(1 for j in cold if tail[j]))
    last20_funnel["to20_avail"] += int(sum(1 for j in cand if last20_mask[t, j]))
    last20_funnel["pool"] += int(sum(1 for j in cold if last20_mask[t, j]))
    is_tail_cold = tail[cold]; is_l20_cold = last20_mask[t, cold]
    base = np.where(price_ok)[0]
    idx_map = dict(
        cold_all=cold,
        cold_ex_tail=cold[~is_tail_cold],
        cold_ex_last20=cold[~is_l20_cold],
        cold_tail=cold[is_tail_cold],
        cold_tail_last20=cold[is_l20_cold],
        base_all=base,
        base_ex_tail=base[~tail[base]],
        noncold_all=noncold,
        noncold_ex_tail=noncold[~tail[noncold]],
    )
    cold_unique.update(codes[j] for j in cold)
    cold_tail_unique.update(codes[j] for j in cold[is_tail_cold])
    sc = cold[tail_sens[cold]]
    cnt_s, r_s, _, _, _ = evaluate(t, sc)
    sens_cold_formed += cnt_s["formed"]; sens_cold_used += cnt_s["used"]; sens_cold_hits += cnt_s["hits"]
    rec = dict(t=t, date=dates[t], year=dates[t].year, **stages)
    for g in GROUPS:
        cnt, r, r_carry, used, em = evaluate(t, idx_map[g])
        ret_store[g].append(r)
        for k, v in cnt.items():
            rec[f"{g}_{k}"] = v
        rec[f"{g}_hitrate"] = cnt["hits"] / cnt["used"] if cnt["used"] else np.nan
        rec[f"{g}_meanret"] = float(np.mean(r)) if len(r) else np.nan
        for c in COSTS:
            rec[f"{g}_hits_c{c}"] = int((((1 + r) * (1 - c) - 1) >= 0.50).sum()) if len(r) else 0
        if g == "cold_all":
            # 出场缺失两界:结转末价 / 归零(-100%),与 used 合并的周均值与命中
            for tag, extra in [("carry", r_carry), ("zero", np.full(len(r_carry), -1.0))]:
                allr = np.concatenate([r, extra[np.isfinite(extra)]]) if len(extra) else r
                rec[f"cold_{tag}_n"] = int(len(allr))
                rec[f"cold_{tag}_meanret"] = float(np.mean(allr)) if len(allr) else np.nan
                rec[f"cold_{tag}_hits"] = int((allr >= 0.50).sum()) if len(allr) else 0
            # 仅尾部码出场缺失两界(其余出场缺失仍按主口径剔除)
            tem = tail[em] if len(em) else np.array([], dtype=bool)
            for tag, extra in [("tailcarry", r_carry[tem] if len(em) else np.array([])),
                               ("tailzero", np.full(int(tem.sum()), -1.0))]:
                allr = np.concatenate([r, extra[np.isfinite(extra)]]) if len(extra) else r
                rec[f"cold_{tag}_n"] = int(len(allr))
                rec[f"cold_{tag}_meanret"] = float(np.mean(allr)) if len(allr) else np.nan
                rec[f"cold_{tag}_hits"] = int((allr >= 0.50).sum()) if len(allr) else 0
    # 冷门出场缺失中尾部码精确计数
    e, x = t + 1, t + 10
    with np.errstate(invalid="ignore", divide="ignore"):
        sealed_c = (O[e, cold] / PC[e, cold] - 1 >= 0.095) & (O[e, cold] >= H[e, cold] * 0.999) \
                   & (L[e, cold] >= O[e, cold] * 0.999)
    sealed_c = np.where(np.isfinite(sealed_c), sealed_c, False)
    entry_ok_c = (~sealed_c) & np.isfinite(O[e, cold]) & (O[e, cold] > 0) & (V[e, cold] > 0)
    exit_ok_c = np.isfinite(C[x, cold]) & (C[x, cold] > 0) & (V[x, cold] > 0)
    em_idx = cold[entry_ok_c & ~exit_ok_c]
    rec["cold_exit_missing_tail"] = int(tail[em_idx].sum()) if len(em_idx) else 0
    rec["cold_exit_missing_last20"] = int(last20_mask[t, em_idx].sum()) if len(em_idx) else 0
    recs.append(rec)

R = pd.DataFrame(recs)
print("FUNNEL_TOTAL stock_weeks " + " ".join(f"{k}={funnel_tot[k]}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))
print("TAIL_FUNNEL stock_weeks " + " ".join(f"{k}={tail_funnel[k]}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]) +
      " share_of_stage=" + " ".join(
          f"{k}={tail_funnel[k]/funnel_tot[k]:.6f}" if funnel_tot[k] else f"{k}=NA"
          for k in ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))
print("LAST20_FUNNEL stock_weeks " + " ".join(f"{k}={last20_funnel[k]}" for k in
      ["traded", "nonST", "price3", "eps_pos", "to20_avail", "pool"]))
for g in GROUPS:
    print(f"EXEC {g} formed={int(R[g+'_formed'].sum())} sealed_excluded={int(R[g+'_sealed'].sum())} "
          f"dropped_missing={int(R[g+'_dropped'].sum())} exit_missing_entry_ok={int(R[g+'_exit_missing'].sum())} "
          f"used={int(R[g+'_used'].sum())} used_med_per_week={R[g+'_used'].median():.1f} "
          f"weeks_used_gt0={int((R[g+'_used']>0).sum())}/{len(R)}")
print(f"SHARE cold_tail_formed={int(R.cold_tail_formed.sum())}/{int(R.cold_all_formed.sum())}"
      f"={R.cold_tail_formed.sum()/R.cold_all_formed.sum():.6f} "
      f"cold_tail_used={int(R.cold_tail_used.sum())}/{int(R.cold_all_used.sum())}"
      f"={R.cold_tail_used.sum()/R.cold_all_used.sum():.6f} "
      f"cold_tail_last20_formed={int(R.cold_tail_last20_formed.sum())} "
      f"used={int(R.cold_tail_last20_used.sum())} "
      f"unique_cold_codes={len(cold_unique)} unique_tail_in_cold={len(cold_tail_unique)}"
      f"/{int(tail.sum())} tail_codes_never_in_cold={int(tail.sum())-len(cold_tail_unique)}")
print(f"TAIL_IN_COLD_CODES {','.join(sorted(cold_tail_unique))}")
print(f"SENS_PROXY cold_formed={sens_cold_formed} used={sens_cold_used} hits={sens_cold_hits} "
      f"share_formed={sens_cold_formed/int(R.cold_all_formed.sum()):.6f}")
print(f"EXIT_MISSING cold_total={int(R.cold_all_exit_missing.sum())} "
      f"of_tail={int(R.cold_exit_missing_tail.sum())} of_last20={int(R.cold_exit_missing_last20.sum())} "
      f"cold_dropped_total={int(R.cold_all_dropped.sum())} "
      f"tail_dropped={int(R.cold_tail_dropped.sum())}/{int(R.cold_tail_formed.sum())} "
      f"last20_dropped={int(R.cold_tail_last20_dropped.sum())}/{int(R.cold_tail_last20_formed.sum())}")

def tstat(s):
    s = pd.Series(s).dropna()
    if len(s) < 2 or s.std(ddof=1) == 0:
        return np.nan
    return float(s.mean() / (s.std(ddof=1) / math.sqrt(len(s))))

def terminal(weekly_mean, cost=0.0):
    s = pd.Series(weekly_mean).dropna()
    if len(s) == 0:
        return np.nan, np.nan
    curve = np.cumprod((1 + s.values) * (1 - cost))
    peak = np.maximum.accumulate(np.concatenate([[1.0], curve]))
    dd = float(np.min(np.concatenate([[1.0], curve]) / peak - 1))
    return float(curve[-1]), dd

def segment(label, g):
    print(f"\nSEG {label} weeks={len(g)} {g.date.min().date()}..{g.date.max().date()}")
    for grp in GROUPS:
        used = int(g[grp + "_used"].sum()); hits = int(g[grp + "_hits"].sum())
        r = np.concatenate([ret_store[grp][i] for i in g.index]) if used else np.array([])
        term, dd = terminal(g[grp + "_meanret"], 0.0)
        term5, _ = terminal(g[grp + "_meanret"], 0.005)
        print(f"{grp}:formed={int(g[grp+'_formed'].sum())} dropped={int(g[grp+'_dropped'].sum())} hits={hits}/{used} rate={hits/used if used else float('nan'):.6f} "
              f"mean={np.mean(r) if len(r) else float('nan'):.6f} "
              f"med={np.quantile(r,0.5) if len(r) else float('nan'):.6f} "
              f"weekly_term_gross={term:.4f} weekly_term_cost0.005={term5:.4f} maxdd_diag={dd:.4f} "
              f"weekly_mean_t={tstat(g[grp+'_meanret']):.2f}")
    for a, b in [("cold_ex_tail", "cold_all"), ("cold_ex_last20", "cold_all"),
                 ("base_ex_tail", "base_all")]:
        dm = g[a + "_meanret"] - g[b + "_meanret"]
        dh = g[a + "_hitrate"] - g[b + "_hitrate"]
        print(f"DIFF {a}-{b} weekly_mean_diff={float(dm.mean()):.6f} t={tstat(dm):.2f} "
              f"weekly_hitrate_diff={float(dh.mean()):.6f} t={tstat(dh):.2f}")
    for c in COSTS:
        line = f"cost{c:.4f}:"
        for grp in ("cold_all", "cold_ex_tail", "cold_ex_last20", "cold_tail", "base_all", "base_ex_tail"):
            h = int(g[f"{grp}_hits_c{c}"].sum()); u = int(g[grp + "_used"].sum())
            line += f" {grp}={h}/{u}={h/u if u else float('nan'):.6f}"
        print(line)
    # 出场缺失两界(仅冷门)
    for tag in ("carry", "zero", "tailcarry", "tailzero"):
        n = int(g[f"cold_{tag}_n"].sum()); h = int(g[f"cold_{tag}_hits"].sum())
        term, dd = terminal(g[f"cold_{tag}_meanret"], 0.0)
        term5, _ = terminal(g[f"cold_{tag}_meanret"], 0.005)
        print(f"EXITMISS_{tag} cold n={n} hits={h} rate={h/n if n else float('nan'):.6f} "
              f"weekly_term_gross={term:.4f} weekly_term_cost0.005={term5:.4f} maxdd_diag={dd:.4f}")

segment("OVERALL", R)
half = len(R) // 2
segment("SEG1_first_half", R.iloc[:half])
segment("SEG2_second_half", R.iloc[half:])
for y, g in R.groupby("year"):
    segment(f"YEAR{y}", g)

print()
for gname in GROUPS:
    r = np.concatenate(ret_store[gname]) if any(len(x) for x in ret_store[gname]) else np.array([])
    for c in (0.0,) + COSTS:
        net = (1 + r) * (1 - c) - 1
        print(f"TERM {gname} cost={c:.4f} n={len(net)} mean={net.mean():.4f} "
              f"p10={np.quantile(net,0.10):.4f} med={np.quantile(net,0.50):.4f} "
              f"p90={np.quantile(net,0.90):.4f} hit50={float((net>=0.50).mean()):.6f}")
print("REF4675 tail88 ew_terminal incl=1.1240 ex=1.1316 tail_own=0.3620 (引用对照)")
print("REF4864 cold hits=42/67862 rate=0.000619 base=1193/428046 rate=0.002787 (复刻核对)")
print("NOTE ex_tail/ex_last20使用未来信息不可交易;weekly_term为重叠持有诊断指数非组合净值")
print("TRIALS this_item=1 frozen_definition+1 proxy_sensitivity no_scan cumulative_exact=未核实")
print("FORMAL_PASS=0")
