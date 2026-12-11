#!/usr/bin/env python3
"""HELPER_TODO #7 控股权变更公告回测.
口径: category=ctrl_change, bucket=post(盘后披露), signal_date(首个可交易日)开盘买,
入场后第5/10/20交易日收盘卖(跌停/停牌顺延), PIT isST剔除, 前收>=3,
开盘涨幅>=9.5%记买不进组分开报(其中一字板单独计数), 成本0.25/0.5/1%往返.
同股同信号日去重; 变体含 stage 分档/60日冷却首发/gap分档/次日收盘买/剔最好5%/大盘状态.
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py
"""
import glob, json, os
import numpy as np, pandas as pd

ANN = os.environ.get("ANN_DIR", "/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
CACHE = os.environ.get("CACHE", "/home/hatch/workspace/18w-work/data/cache_full5_v2.npz")
BS = os.environ.get("BS", "/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
OUT = os.path.dirname(os.path.abspath(__file__))
HOLDS = [5, 10, 20]; COSTS = [0.0025, 0.005, 0.01]

d = np.load(CACHE); O, C, H, L = d["O"].astype(float), d["C"].astype(float), d["H"].astype(float), d["L"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
b = np.load(BS); isST = b["isST"].astype(bool); amt = b["amt"].astype(float)
assert list(b["days"]) == days and list(b["syms"]) == syms
T, N = C.shape; di = {x: i for i, x in enumerate(days)}; ci = {s[-6:]: i for i, s in enumerate(syms)}
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
Rday = np.zeros((T, N)); Rday[1:] = Cf[1:]/Cf[:-1] - 1; Rday[~np.isfinite(Rday)] = 0

def exit_idx(en, i, h):
    ex = en + h
    for _ in range(60):
        if ex >= T: return None
        if np.isfinite(C[ex, i]) and Rday[ex, i] > -0.095: return ex
        ex += 1
    return None


# ---- 事件构建 ----
cl = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{ANN}/classified/ann_classified_20??.parquet"))], ignore_index=True)
e0 = cl[cl.category == "ctrl_change"].copy()
funnel = {"ctrl_change_rows": int(len(e0)), "bucket": e0.bucket.value_counts().to_dict()}
e = e0[e0.bucket == "post"].copy(); e["code6"] = e.code.astype(str).str.zfill(6)
e = e.drop_duplicates(["code6", "signal_date"], keep="first")
funnel["post_dedup"] = int(len(e))
trades, skips = [], {}
for _, r in e.iterrows():
    sd = str(r.signal_date)[:10]
    if sd not in di or r.code6 not in ci:
        skips["not_in_calendar_or_universe"] = skips.get("not_in_calendar_or_universe", 0) + 1; continue
    t, i = di[sd], ci[r.code6]; prev, o = C[t-1, i], O[t, i]
    if not np.isfinite(prev) or prev < 3:
        skips["prev_lt3_or_missing"] = skips.get("prev_lt3_or_missing", 0) + 1; continue
    if isST[t, i]:
        skips["st_pit"] = skips.get("st_pit", 0) + 1; continue
    if not np.isfinite(o) or o <= 0:
        skips["no_open"] = skips.get("no_open", 0) + 1; continue
    gap = o/prev - 1
    grp = "unbuyable_limup_open" if gap >= 0.095 else ("unbuyable_limdown_open" if gap <= -0.095 else "buyable")
    rec = dict(code=r.code6, name=r["name"], disclose_ts=str(r.disclose_ts), entry_date=sd,
               entry_idx=t, stock_idx=i, entry_open=float(o), prev_close=float(prev), gap=float(gap),
               one_word=bool(np.isfinite(H[t, i]) and H[t, i] == L[t, i]), group=grp,
               title=r.title, entry_amt=float(amt[t, i]) if np.isfinite(amt[t, i]) else np.nan,
               kind=str(r.stage), announce_date=str(r.announce_date)[:10])
    for h in HOLDS:
        ex = exit_idx(t, i, h)
        rec[f"exit{h}_date"] = days[ex] if ex is not None else None
        rec[f"ret{h}"] = float(C[ex, i]/o - 1) if ex is not None else np.nan
        rec[f"exit{h}_idx"] = ex
    # 变体: 次日收盘买持5日(en+1收盘 -> en+6收盘)
    ex = exit_idx(t+1, i, 5)
    rec["ret_nextclose5"] = float(C[ex, i]/C[t+1, i] - 1) if ex is not None and np.isfinite(C[t+1, i]) else np.nan
    trades.append(rec)
tr = pd.DataFrame(trades)
funnel["skips"] = skips; funnel["groups"] = tr.group.value_counts().to_dict()
funnel["unbuyable_one_word"] = int(((tr.group == "unbuyable_limup_open") & tr.one_word).sum())
funnel["signal_days_buyable"] = int(tr[tr.group == "buyable"].entry_date.nunique())
funnel["entry_months"] = tr[tr.group == "buyable"].entry_date.str[5:7].value_counts().sort_index().to_dict()
print("FUNNEL", json.dumps(funnel, ensure_ascii=False))
buy = tr[tr.group == "buyable"].copy()
buy["year"] = buy.entry_date.str[:4].astype(int)
buy["week"] = pd.to_datetime(buy.entry_date).dt.strftime("%G-W%V")
buy["month"] = buy.entry_date.str[:7]

def stats(s):
    s = pd.Series(s).dropna()
    if len(s) == 0: return dict(n=0)
    return dict(n=int(len(s)), mean=round(float(s.mean()), 4), median=round(float(s.median()), 4),
                win=round(float((s > 0).mean()), 4), p10=round(float(s.quantile(.1)), 4),
                p90=round(float(s.quantile(.9)), 4))

def weekly_t(df, col):
    w = df.groupby("week")[col].mean()
    t = float(w.mean()/(w.std(ddof=1)/np.sqrt(len(w)))) if len(w) > 2 and w.std(ddof=1) > 0 else np.nan
    return dict(weeks=int(len(w)), weekly_mean=round(float(w.mean()), 4), t=round(t, 3))

res = {"funnel": funnel, "event": {}, "yearly": {}, "segments": {}}
for h in HOLDS:
    col = f"ret{h}"
    res["event"][f"hold{h}"] = {f"cost{c}": stats(buy[col] - c) for c in COSTS}
    res["event"][f"hold{h}"]["gross"] = stats(buy[col])
    res["event"][f"hold{h}"]["breakeven_cost"] = round(float(buy[col].mean()), 4)
    res["event"][f"hold{h}"]["weekly_net05"] = weekly_t(buy.assign(x=buy[col]-0.005), "x")
    res["yearly"][f"hold{h}"] = {str(y): stats(g[col]-0.005) for y, g in buy.groupby("year")}
    res["segments"][f"hold{h}"] = {"2021-23": stats(buy[buy.year <= 2023][col]-0.005),
                                   "2024-26": stats(buy[buy.year >= 2024][col]-0.005)}
    unb = tr[tr.group == "unbuyable_limup_open"]
    res["event"][f"hold{h}"]["unbuyable_limup_hypothetical_net05"] = stats(unb[col]-0.005)
    print(f"HOLD{h}", json.dumps(res["event"][f"hold{h}"], ensure_ascii=False))
    print(f"YEARLY{h}", json.dumps(res["yearly"][f"hold{h}"], ensure_ascii=False))
    print(f"SEG{h}", json.dumps(res["segments"][f"hold{h}"], ensure_ascii=False))

# ---- 组合层: 单票非重叠篮子(同日多信号随机取1, 30种子) + 同日随机对照 ----
def eligible(t):
    prev, o = C[t-1], O[t]; gap = o/prev - 1
    return np.where(np.isfinite(prev) & (prev >= 3) & (~isST[t]) & np.isfinite(o) & (o > 0)
                    & (gap > -0.095) & (gap < 0.095))[0]

def basket(by_day_ret, cost, seed):
    """by_day_ret: {entry_idx: [(exit_idx, gross_ret),...]}"""
    rng = np.random.default_rng(seed); cap, free, eq, taken = 1.0, -1, [1.0], []
    for en in sorted(by_day_ret):
        if en <= free: continue
        ex, r = by_day_ret[en][int(rng.integers(0, len(by_day_ret[en])))]
        cap *= 1 + r - cost; eq.append(cap); free = ex; taken.append((en, ex, r))
    eq = np.array(eq); dd = float((eq/np.maximum.accumulate(eq) - 1).min())
    seg = {}
    for nm, m in (("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)):
        seg[nm] = float(np.prod([1+r-cost for en, ex, r in taken if m(int(days[en][:4]))])) if taken else np.nan
    return cap, dd, len(taken), seg

port = {}
for h in HOLDS:
    by_day = {}
    for _, r in buy.dropna(subset=[f"ret{h}"]).iterrows():
        by_day.setdefault(int(r.entry_idx), []).append((int(r[f"exit{h}_idx"]), float(r[f"ret{h}"])))
    ctrl_day = {}
    for en in by_day:
        lst = []
        for i in eligible(en):
            ex = exit_idx(en, int(i), h)
            if ex is not None: lst.append((ex, float(C[ex, i]/O[en, i] - 1)))
        if lst: ctrl_day[en] = lst
    port[f"hold{h}"] = {}
    for c in COSTS:
        runs = [basket(by_day, c, s) for s in range(30)]
        terms = np.array([r[0] for r in runs])
        port[f"hold{h}"][f"cost{c}"] = dict(
            terminal_median=round(float(np.median(terms)), 4), p10=round(float(np.percentile(terms, 10)), 4),
            p90=round(float(np.percentile(terms, 90)), 4),
            maxdd_median=round(float(np.median([r[1] for r in runs])), 4),
            n_trades_median=int(np.median([r[2] for r in runs])),
            seg_median={k: round(float(np.median([r[3][k] for r in runs])), 4) for k in ("2021-23", "2024-26")})
    cruns = [basket(ctrl_day, 0.005, 1000+s) for s in range(30)]
    port[f"hold{h}"]["random_control_cost0.005"] = dict(
        terminal_median=round(float(np.median([r[0] for r in cruns])), 4),
        p10=round(float(np.percentile([r[0] for r in cruns], 10)), 4),
        p90=round(float(np.percentile([r[0] for r in cruns], 90)), 4))
    print(f"PORT{h}", json.dumps(port[f"hold{h}"], ensure_ascii=False))
res["portfolio_single_stock"] = port

# 主板等权基准(日等权, 非ST, 前收>=3, 不扣成本, 2021-01-04..2026-11-30)
ew = []
for t in range(1, T):
    if not ("2021-01-04" <= days[t] <= "2026-11-30"): continue
    ok = (~isST[t]) & np.isfinite(C[t-1]) & (C[t-1] >= 3) & np.isfinite(C[t])
    ew.append(float(np.mean(C[t, ok]/C[t-1, ok] - 1)))
res["mainboard_ew_terminal_gross"] = round(float(np.prod(1+np.array(ew))), 4)
print("EW_TERMINAL", res["mainboard_ew_terminal_gross"], "days", len(ew))

# ---- 对照逐周t: 每事件同日随机抽1只合格股(20次重复取周均值差) ----
rng = np.random.default_rng(20261211)
ctrl_ret = {h: np.full((20, len(buy)), np.nan) for h in HOLDS}
elig_cache = {}
buy_list = list(buy.itertuples())
for j, r in enumerate(buy_list):
    en = int(r.entry_idx)
    if en not in elig_cache: elig_cache[en] = eligible(en)
    pool = elig_cache[en]
    for rep in range(20):
        i = int(pool[rng.integers(0, len(pool))])
        for h in HOLDS:
            ex = exit_idx(en, i, h)
            if ex is not None: ctrl_ret[h][rep, j] = C[ex, i]/O[en, i] - 1
res["control_weekly"] = {}
for h in HOLDS:
    import warnings; warnings.filterwarnings("ignore", category=RuntimeWarning)
    diff = (buy[f"ret{h}"].values - 0.005) - (np.nanmean(ctrl_ret[h], axis=0) - 0.005)
    tmp = buy.assign(diff=diff)
    res["control_weekly"][f"hold{h}"] = dict(
        event_mean_diff=round(float(np.nanmean(diff)), 4), **weekly_t(tmp, "diff"))
    print(f"CTRL_WEEKLY{h}", json.dumps(res["control_weekly"][f"hold{h}"], ensure_ascii=False))

# ---- 集中度 / 变体 / 滚动样本外 / 容量 ----
conc = {}
for h in HOLDS:
    net = buy[f"ret{h}"] - 0.005
    bym = net.groupby(buy.month).sum().sort_values(ascending=False)
    pos = bym[bym > 0].sum()
    conc[f"hold{h}"] = dict(total_net_sum=round(float(net.sum()), 4),
        top3_months={k: round(float(v), 4) for k, v in bym.head(3).items()},
        top3_share_of_positive_months=round(float(bym.head(3).sum()/pos), 4) if pos > 0 else None,
        mean_ex_top3_months=round(float(net[~buy.month.isin(bym.head(3).index)].mean()), 4),
        mean_ex_best5pct=round(float(net[net <= net.quantile(.95)].mean()), 4),
        jan_jul_share=round(float(buy.entry_date.str[5:7].isin(["01", "07"]).mean()), 4))
print("CONC", json.dumps(conc, ensure_ascii=False)); res["concentration"] = conc

# 60日冷却: 同股距上一可买事件>=60自然日才保留(首发近似)
buy_s = buy.sort_values("entry_date").copy(); keep=[]; last={}
for idx_, r in buy_s.iterrows():
    d = pd.Timestamp(r.entry_date)
    if r.code not in last or (d-last[r.code]).days >= 60:
        keep.append(idx_); last[r.code]=d
cool = buy_s.loc[keep]
res["cooldown60_n"] = int(len(cool))
variants = {
    "nextclose_buy_hold5_net05": stats(buy.ret_nextclose5 - 0.005),
    "stage_plan_hold5_net05": stats(buy[buy.kind == "plan"].ret5 - 0.005),
    "stage_plan_hold10_net05": stats(buy[buy.kind == "plan"].ret10 - 0.005),
    "stage_plan_hold20_net05": stats(buy[buy.kind == "plan"].ret20 - 0.005),
    "stage_progress_hold10_net05": stats(buy[buy.kind == "progress"].ret10 - 0.005),
    "stage_done_hold10_net05": stats(buy[buy.kind == "done"].ret10 - 0.005),
    "stage_other_hold10_net05": stats(buy[buy.kind == "other"].ret10 - 0.005),
    "cooldown60_hold5_net05": stats(cool.ret5 - 0.005),
    "cooldown60_hold10_net05": stats(cool.ret10 - 0.005),
    "cooldown60_hold20_net05": stats(cool.ret20 - 0.005),
    "gap_lt0_hold5_net05": stats(buy[buy.gap < 0].ret5 - 0.005),
    "gap_0_3pct_hold5_net05": stats(buy[(buy.gap >= 0) & (buy.gap < 0.03)].ret5 - 0.005),
    "gap_ge3pct_hold5_net05": stats(buy[buy.gap >= 0.03].ret5 - 0.005),
}
print("VARIANTS", json.dumps(variants, ensure_ascii=False)); res["variants"] = variants

oos = {}
for y in (2024, 2025, 2026):
    train = buy[(buy.year >= y-3) & (buy.year < y)]; test = buy[buy.year == y]
    means = {h: float((train[f"ret{h}"]-0.005).mean()) for h in HOLDS}
    best = max(means, key=means.get)
    oos[str(y)] = dict(train_means={str(k): round(v, 4) for k, v in means.items()}, chosen_hold=best,
                       test=stats(test[f"ret{best}"]-0.005))
print("ROLLING_OOS", json.dumps(oos, ensure_ascii=False)); res["rolling_oos"] = oos

res["capacity"] = dict(entry_amt_median=float(buy.entry_amt.median()),
                       entry_amt_p10=float(buy.entry_amt.quantile(.1)),
                       max_buy_1pct_of_median_amt=float(buy.entry_amt.median()*0.01))
print("CAPACITY", json.dumps(res["capacity"], ensure_ascii=False))


# 容量三档: 买入额占入场日成交额>1% 的事件占比
cap_tiers={}
for amt_buy in (100000,500000,2000000):
    cap_tiers[str(amt_buy)]=round(float((amt_buy>0.01*buy.entry_amt).mean()),4)
res["capacity"]["share_events_buy_gt_1pct_entry_amt"]=cap_tiers
print("CAP_TIERS", json.dumps(cap_tiers))
# 大盘状态: 入场日前20交易日主板等权累计收益正/负 x 持10
ew_day=np.full(T,np.nan)
for t in range(1,T):
    ok=(~isST[t])&np.isfinite(C[t-1])&(C[t-1]>=3)&np.isfinite(C[t])
    ew_day[t]=float(np.mean(C[t,ok]/C[t-1,ok]-1))
ew20=np.full(T,np.nan)
for t in range(21,T): ew20[t]=float(np.prod(1+ew_day[t-19:t+1])-1)
buy["mkt20"]=[ew20[int(x)] for x in buy.entry_idx]
regime={"mkt20_pos_hold10_net05":stats(buy[buy.mkt20>0].ret10-0.005),
        "mkt20_neg_hold10_net05":stats(buy[buy.mkt20<=0].ret10-0.005),
        "mkt20_pos_hold5_net05":stats(buy[buy.mkt20>0].ret5-0.005),
        "mkt20_neg_hold5_net05":stats(buy[buy.mkt20<=0].ret5-0.005)}
print("REGIME", json.dumps(regime,ensure_ascii=False)); res["regime"]=regime
res["trials_count"]="3 holds x 3 costs =9 main + 13 variants + 4 regime + 3 random-control = 29 configs; no threshold scan"
print("TRIALS", res["trials_count"])
print("ENTRY_RANGE", buy.entry_date.min(), buy.entry_date.max(), "weeks", buy.week.nunique())
res["entry_range"]=[str(buy.entry_date.min()),str(buy.entry_date.max())]

for h in (5,10):
    srt = buy.dropna(subset=[f"ret{h}"]).sort_values(f"ret{h}")
    cols = ["code", "name", "entry_date", "gap", f"ret{h}", "title"]
    res[f"worst10_hold{h}"] = srt.head(10)[cols].round(4).to_dict("records")
    res[f"best10_hold{h}"] = srt.tail(10)[cols].round(4).to_dict("records")
    print(f"WORST10_H{h}", json.dumps(res[f"worst10_hold{h}"], ensure_ascii=False))
    print(f"BEST10_H{h}", json.dumps(res[f"best10_hold{h}"], ensure_ascii=False))

tr_out = tr.drop(columns=["stock_idx", "entry_idx", "exit5_idx", "exit10_idx", "exit20_idx"], errors="ignore")
tr_out.to_csv(f"{OUT}/trades.csv", index=False)
json.dump(res, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1)
print("DONE trades", len(tr_out), "buyable", len(buy))
