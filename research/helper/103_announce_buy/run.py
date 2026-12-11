#!/usr/bin/env python3
"""HELPER_TODO #103 控股权变更/业绩预增: 公告后第一个可买开盘买入(一字板剔除/顺延), 持5/10/20日.

与7/8差异(主格):
 7/8: 仅盘后(bucket=post), signal_date(首个可交易日)开盘; 开盘涨幅>=9.5%全部记买不进
      (一字与非一字不分), 跌停开盘记买不进, 次日无开盘直接剔除.
 103: 全时段(pre=当日开盘/intra,post=下一交易日开盘, 即signal_date开盘起);
      若该开盘为一字涨停(H==L且gap>=9.5%)或无开盘(停牌), 顺延至下一个可买开盘(上限10交易日);
      非一字涨停开盘(gap>=9.5%但H>L)与跌停开盘计可买(成交假设未核实, 分组单报).
 另设7/8复现臂(old_style)逐数对齐, 及严格版变体(首开一字直接剔除不顺延).
宇宙: 沪深主板含退市 v2面板1500x3446, 入场日PIT isST剔除, 前收>=3; 财报亏损过滤无字段未做(未核实).
业绩预增为标题明示子集(2734行), 真实全集/幅度未核实(继承第4/8项caveat).
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 research/helper/103_announce_buy/run.py
 (需本地公告分片与v2面板, 路径可用环境变量 ANN_DIR/CACHE/BS 覆盖)
"""
import glob, json, os, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore", category=RuntimeWarning)

ANN = os.environ.get("ANN_DIR", "/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
CACHE = os.environ.get("CACHE", "/home/hatch/workspace/18w-work/data/cache_full5_v2.npz")
BS = os.environ.get("BS", "/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
OUT = os.path.dirname(os.path.abspath(__file__))
HOLDS = [5, 10, 20]; COSTS = [0.0025, 0.005, 0.01]; MAXDEFER = 10

d = np.load(CACHE); O, C, H, L = [d[k].astype(float) for k in "OCHL"]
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

cl = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{ANN}/classified/ann_classified_20??.parquet"))], ignore_index=True)

# ---------- 7/8复现臂: post only, gap>=9.5%全买不进, 无开盘剔除 ----------
def old_style(cat):
    e = cl[(cl.category == cat) & (cl.bucket == "post")].copy()
    e["code6"] = e.code.astype(str).str.zfill(6)
    e = e.drop_duplicates(["code6", "signal_date"], keep="first")
    rows, skips = [], {}
    for _, r in e.iterrows():
        sd = str(r.signal_date)[:10]
        if sd not in di or r.code6 not in ci:
            skips["not_in_calendar_or_universe"] = skips.get("not_in_calendar_or_universe", 0)+1; continue
        t, i = di[sd], ci[r.code6]; prev, o = C[t-1, i], O[t, i]
        if not np.isfinite(prev) or prev < 3:
            skips["prev_lt3_or_missing"] = skips.get("prev_lt3_or_missing", 0)+1; continue
        if isST[t, i]:
            skips["st_pit"] = skips.get("st_pit", 0)+1; continue
        if not np.isfinite(o) or o <= 0:
            skips["no_open"] = skips.get("no_open", 0)+1; continue
        gap = o/prev - 1
        grp = "unbuyable_limup_open" if gap >= 0.095 else ("unbuyable_limdown_open" if gap <= -0.095 else "buyable")
        rec = dict(code=r.code6, entry_date=sd, entry_idx=t, stock_idx=i, gap=float(gap),
                   one_word=bool(np.isfinite(H[t, i]) and H[t, i] == L[t, i]), group=grp)
        for h in HOLDS:
            ex = exit_idx(t, i, h)
            rec[f"ret{h}"] = float(C[ex, i]/o - 1) if ex is not None else np.nan
            rec[f"exit{h}_idx"] = ex
        rows.append(rec)
    tr = pd.DataFrame(rows); buy = tr[tr.group == "buyable"].copy()
    buy["week"] = pd.to_datetime(buy.entry_date).dt.strftime("%G-W%V")
    out = dict(skips=skips, groups=tr.group.value_counts().to_dict(),
               unbuyable_one_word=int(((tr.group == "unbuyable_limup_open") & tr.one_word).sum()))
    for h in HOLDS:
        out[f"hold{h}_net05"] = stats(buy[f"ret{h}"] - 0.005)
        out[f"hold{h}_weekly"] = weekly_t(buy.assign(x=buy[f"ret{h}"]-0.005), "x")
    return out, buy

def eligible_old(t):
    prev, o = C[t-1], O[t]; gap = o/prev - 1
    return np.where(np.isfinite(prev) & (prev >= 3) & (~isST[t]) & np.isfinite(o) & (o > 0)
                    & (gap > -0.095) & (gap < 0.095))[0]

def eligible_103(t):
    prev, o = C[t-1], O[t]; gap = o/prev - 1
    oneword_limup = np.isfinite(H[t]) & (H[t] == L[t]) & (gap >= 0.095)
    return np.where(np.isfinite(prev) & (prev >= 3) & (~isST[t]) & np.isfinite(o) & (o > 0)
                    & (~oneword_limup))[0]

def basket(by_day, cost, seed):
    rng = np.random.default_rng(seed); cap, free, eq, taken = 1.0, -1, [1.0], []
    for en in sorted(by_day):
        if en <= free: continue
        ex, r = by_day[en][int(rng.integers(0, len(by_day[en])))]
        cap *= 1 + r - cost; eq.append(cap); free = ex; taken.append((en, ex, r))
    eq = np.array(eq); dd = float((eq/np.maximum.accumulate(eq) - 1).min())
    seg = {nm: float(np.prod([1+r-cost for en, ex, r in taken if m(int(days[en][:4]))])) if taken else np.nan
           for nm, m in (("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024))}
    return cap, dd, len(taken), seg

def basket_summary(buy, h, elig):
    by_day = {}
    for _, r in buy.dropna(subset=[f"ret{h}"]).iterrows():
        by_day.setdefault(int(r.entry_idx), []).append((int(r[f"exit{h}_idx"]), float(r[f"ret{h}"])))
    ctrl_day = {}
    for en in by_day:
        lst = []
        for i in elig(en):
            ex = exit_idx(en, int(i), h)
            if ex is not None: lst.append((ex, float(C[ex, i]/O[en, i] - 1)))
        if lst: ctrl_day[en] = lst
    out = {}
    for c in COSTS:
        runs = [basket(by_day, c, s) for s in range(30)]
        terms = np.array([r[0] for r in runs])
        out[f"cost{c}"] = dict(terminal_median=round(float(np.median(terms)), 4),
            p10=round(float(np.percentile(terms, 10)), 4), p90=round(float(np.percentile(terms, 90)), 4),
            maxdd_median=round(float(np.median([r[1] for r in runs])), 4),
            n_trades_median=int(np.median([r[2] for r in runs])),
            seg_median={k: round(float(np.median([r[3][k] for r in runs])), 4) for k in ("2021-23", "2024-26")})
    cruns = [basket(ctrl_day, 0.005, 1000+s) for s in range(30)]
    out["random_control_cost0.005"] = dict(
        terminal_median=round(float(np.median([r[0] for r in cruns])), 4),
        p10=round(float(np.percentile([r[0] for r in cruns], 10)), 4),
        p90=round(float(np.percentile([r[0] for r in cruns], 90)), 4))
    return out

def ctrl_weekly(buy, elig):
    rng = np.random.default_rng(20261211)
    ctrl_ret = {h: np.full((20, len(buy)), np.nan) for h in HOLDS}
    cache = {}
    for j, r in enumerate(buy.itertuples()):
        en = int(r.entry_idx)
        if en not in cache: cache[en] = elig(en)
        pool = cache[en]
        for rep in range(20):
            i = int(pool[rng.integers(0, len(pool))])
            for h in HOLDS:
                ex = exit_idx(en, i, h)
                if ex is not None: ctrl_ret[h][rep, j] = C[ex, i]/O[en, i] - 1
    out = {}
    for h in HOLDS:
        diff = buy[f"ret{h}"].values - np.nanmean(ctrl_ret[h], axis=0)
        out[f"hold{h}"] = dict(event_mean_diff=round(float(np.nanmean(diff)), 4),
                               **weekly_t(buy.assign(diff=diff), "diff"))
    return out

res = {}
align = {}
for cat, tag in (("ctrl_change", "item7_ctrl"), ("earn_up", "item8_earn")):
    a, buy_old = old_style(cat)
    a["basket_hold5"] = basket_summary(buy_old, 5, eligible_old)
    a["ctrl_weekly"] = ctrl_weekly(buy_old, eligible_old)
    align[tag] = a
    print("ALIGN", tag, json.dumps(a, ensure_ascii=False))
res["align_7_8_replication"] = align
print("ALIGN_EXPECTED item7 buyable2190 hold5net05mean-0.0072 weeklyt-2.8 basketmed0.0548 | "
      "item8 buyable2504 hold5net05mean-0.0091 weeklyt-2.159 basketmed0.4743")

# ---------- 103主格: 全时段, 一字涨停/停牌顺延至第一个可买开盘 ----------
def build_103(cat):
    e0 = cl[cl.category == cat].copy()
    funnel = {"rows": int(len(e0)), "bucket": e0.bucket.value_counts().to_dict()}
    e = e0.copy(); e["code6"] = e.code.astype(str).str.zfill(6)
    e = e.sort_values("disclose_ts").drop_duplicates(["code6", "signal_date"], keep="first")
    funnel["dedup_code_signaldate"] = int(len(e))
    rows, skips = [], {}
    for _, r in e.iterrows():
        sd = str(r.signal_date)[:10]
        if sd not in di or r.code6 not in ci:
            skips["not_in_calendar_or_universe"] = skips.get("not_in_calendar_or_universe", 0)+1; continue
        t0, i = di[sd], ci[r.code6]
        defer_reasons, entry = [], None
        for k in range(MAXDEFER+1):
            t = t0 + k
            if t >= T: defer_reasons.append("beyond_data"); break
            prev, o = Cf[t-1, i], O[t, i]  # 前收=最近已知收盘(停牌顺延后不丢)
            if not np.isfinite(o) or o <= 0:
                defer_reasons.append("no_open"); continue
            if not np.isfinite(prev) or prev < 3:
                skips["prev_lt3_or_missing_at_candidate"] = skips.get("prev_lt3_or_missing_at_candidate", 0)+1
                entry = "drop"; break
            if isST[t, i]:
                skips["st_pit_at_candidate"] = skips.get("st_pit_at_candidate", 0)+1
                entry = "drop"; break
            gap = o/prev - 1
            one_word = bool(np.isfinite(H[t, i]) and H[t, i] == L[t, i])
            if gap >= 0.095 and one_word:
                defer_reasons.append("one_word_limup"); continue
            entry = (t, o, prev, gap, one_word); break
        if entry is None:
            skips["no_buyable_open_within_10d"] = skips.get("no_buyable_open_within_10d", 0)+1; continue
        if entry == "drop": continue
        t, o, prev, gap, one_word = entry
        if t == t0 and gap >= 0.095: grp = "incremental_nononeword_limup_open"
        elif t == t0 and gap <= -0.095: grp = "incremental_limdown_open"
        elif t == t0 and r.bucket != "post": grp = "incremental_pre_intra"
        elif t == t0 and (not np.isfinite(C[t-1, i]) or C[t-1, i] < 3): grp = "incremental_stale_prev"
        elif t == t0: grp = "same_as_7_8_buyable"
        else: grp = "incremental_deferred"
        rec = dict(category=cat, code=r.code6, name=r["name"], bucket=r.bucket,
                   disclose_ts=str(r.disclose_ts), announce_date=str(r.announce_date)[:10],
                   signal_date=sd, entry_date=days[t], entry_idx=t, stock_idx=i,
                   defer_days=t-t0, defer_reasons="|".join(defer_reasons),
                   entry_open=float(o), prev_close=float(prev), gap=float(gap),
                   one_word=one_word, group103=grp, title=r.title,
                   entry_amt=float(amt[t, i]) if np.isfinite(amt[t, i]) else np.nan,
                   kind=str(r.stage))
        for h in HOLDS:
            ex = exit_idx(t, i, h)
            rec[f"exit{h}_date"] = days[ex] if ex is not None else None
            rec[f"ret{h}"] = float(C[ex, i]/o - 1) if ex is not None else np.nan
            rec[f"exit{h}_idx"] = ex
        ex = exit_idx(t+1, i, 5)
        rec["ret_nextclose5"] = float(C[ex, i]/C[t+1, i] - 1) if ex is not None and np.isfinite(C[t+1, i]) else np.nan
        rows.append(rec)
    tr = pd.DataFrame(rows)
    before = len(tr)
    tr = tr.sort_values(["signal_date", "disclose_ts"]).drop_duplicates(["code", "entry_date"], keep="first").reset_index(drop=True)
    funnel["dedup_same_code_entrydate_dropped"] = int(before - len(tr))
    funnel["skips"] = skips
    funnel["entered"] = int(len(tr))
    funnel["group103"] = tr.group103.value_counts().to_dict()
    funnel["defer_days"] = {str(k): int(v) for k, v in tr.defer_days.value_counts().sort_index().items()}
    funnel["defer_reason_events"] = {
        "one_word_limup": int(tr.defer_reasons.str.contains("one_word_limup").sum()),
        "no_open": int(tr.defer_reasons.str.contains("no_open").sum())}
    funnel["bucket_entered"] = tr.bucket.value_counts().to_dict()
    return funnel, tr

frames = {}
for cat, tag in (("ctrl_change", "ctrl"), ("earn_up", "earn")):
    funnel, tr = build_103(cat)
    frames[tag] = tr
    res[f"funnel_{tag}"] = funnel
    print("FUNNEL103", tag, json.dumps(funnel, ensure_ascii=False))
both = pd.concat([frames["ctrl"], frames["earn"]], ignore_index=True)
overlap = int(both.duplicated(["code", "entry_date"]).sum())
print("COMBINED entered", len(both), "same_code_entrydate_overlap_rows", overlap)
res["combined_overlap_same_code_entrydate"] = overlap
frames["both"] = both

# 主板等权基准 + mkt20
ew_day = np.full(T, np.nan)
for t in range(1, T):
    ok = (~isST[t]) & np.isfinite(C[t-1]) & (C[t-1] >= 3) & np.isfinite(C[t])
    ew_day[t] = float(np.mean(C[t, ok]/C[t-1, ok] - 1))
ew = [ew_day[t] for t in range(1, T) if "2021-01-04" <= days[t] <= "2026-11-30"]
res["mainboard_ew_terminal_gross"] = round(float(np.prod(1+np.array(ew))), 4)
print("EW_TERMINAL", res["mainboard_ew_terminal_gross"], "days", len(ew))
ew20 = np.full(T, np.nan)
for t in range(21, T): ew20[t] = float(np.prod(1+ew_day[t-19:t+1]) - 1)

for tag in ("ctrl", "earn", "both"):
    buy = frames[tag].copy()
    buy["year"] = buy.entry_date.str[:4].astype(int)
    buy["week"] = pd.to_datetime(buy.entry_date).dt.strftime("%G-W%V")
    buy["month"] = buy.entry_date.str[:7]
    buy["mkt20"] = [ew20[int(x)] for x in buy.entry_idx]
    frames[tag] = buy
    sec = {"entry_range": [str(buy.entry_date.min()), str(buy.entry_date.max())],
           "weeks": int(buy.week.nunique()), "event": {}, "yearly": {}, "segments": {}}
    for h in HOLDS:
        col = f"ret{h}"
        sec["event"][f"hold{h}"] = {f"cost{c}": stats(buy[col]-c) for c in COSTS}
        sec["event"][f"hold{h}"]["gross"] = stats(buy[col])
        sec["event"][f"hold{h}"]["breakeven_cost"] = round(float(buy[col].mean()), 4)
        sec["event"][f"hold{h}"]["weekly_net05"] = weekly_t(buy.assign(x=buy[col]-0.005), "x")
        sec["yearly"][f"hold{h}"] = {str(y): stats(g[col]-0.005) for y, g in buy.groupby("year")}
        sec["segments"][f"hold{h}"] = {"2021-23": stats(buy[buy.year <= 2023][col]-0.005),
                                       "2024-26": stats(buy[buy.year >= 2024][col]-0.005)}
        print(f"EVENT103 {tag} HOLD{h}", json.dumps(sec["event"][f"hold{h}"], ensure_ascii=False))
        print(f"YEARLY103 {tag} HOLD{h}", json.dumps(sec["yearly"][f"hold{h}"], ensure_ascii=False))
        print(f"SEG103 {tag} HOLD{h}", json.dumps(sec["segments"][f"hold{h}"], ensure_ascii=False))
    sec["portfolio_single_stock"] = {f"hold{h}": basket_summary(buy, h, eligible_103) for h in HOLDS}
    for h in HOLDS: print(f"PORT103 {tag} HOLD{h}", json.dumps(sec["portfolio_single_stock"][f"hold{h}"], ensure_ascii=False))
    sec["control_weekly"] = ctrl_weekly(buy, eligible_103)
    for h in HOLDS: print(f"CTRL103 {tag} HOLD{h}", json.dumps(sec["control_weekly"][f"hold{h}"], ensure_ascii=False))
    # 增量分组(相对7/8新增样本)与严格版变体
    grp = {}
    for g, sub in buy.groupby("group103"):
        grp[g] = {f"hold{h}_net05": stats(sub[f"ret{h}"]-0.005) for h in HOLDS}
    sec["group103_stats"] = grp
    print(f"GROUP103 {tag}", json.dumps(grp, ensure_ascii=False))
    strict = buy[buy.defer_days == 0]  # 首开一字/停牌直接剔除(不顺延), 其余同主格
    oldbuy = buy[buy.group103 == "same_as_7_8_buyable"]
    variants = {
        "strict_drop_first_oneword_no_defer_hold5_net05": stats(strict.ret5-0.005),
        "strict_drop_first_oneword_no_defer_hold10_net05": stats(strict.ret10-0.005),
        "strict_drop_first_oneword_no_defer_hold20_net05": stats(strict.ret20-0.005),
        "same_as_7_8_subset_hold5_net05": stats(oldbuy.ret5-0.005),
        "post_only_main_hold5_net05": stats(buy[buy.bucket == "post"].ret5-0.005),
        "nextclose_buy_hold5_net05": stats(buy.ret_nextclose5-0.005),
        "gap_lt0_hold5_net05": stats(buy[buy.gap < 0].ret5-0.005),
        "gap_0_3pct_hold5_net05": stats(buy[(buy.gap >= 0) & (buy.gap < 0.03)].ret5-0.005),
        "gap_ge3pct_hold5_net05": stats(buy[buy.gap >= 0.03].ret5-0.005),
        "deferred_only_hold5_net05": stats(buy[buy.defer_days > 0].ret5-0.005),
        "incremental_all_hold5_net05": stats(buy[buy.group103 != "same_as_7_8_buyable"].ret5-0.005),
    }
    # 60日冷却
    bs_ = buy.sort_values("entry_date"); keep, last = [], {}
    for idx_, r in bs_.iterrows():
        key = (r.category, r.code); dd_ = pd.Timestamp(r.entry_date)
        if key not in last or (dd_-last[key]).days >= 60:
            keep.append(idx_); last[key] = dd_
    cool = bs_.loc[keep]
    variants["cooldown60_hold5_net05"] = stats(cool.ret5-0.005)
    variants["cooldown60_hold10_net05"] = stats(cool.ret10-0.005)
    sec["variants"] = variants
    print(f"VARIANTS103 {tag}", json.dumps(variants, ensure_ascii=False))
    conc = {}
    for h in HOLDS:
        net = buy[f"ret{h}"] - 0.005
        bym = net.groupby(buy.month).sum().sort_values(ascending=False)
        pos = bym[bym > 0].sum()
        conc[f"hold{h}"] = dict(total_net_sum=round(float(net.sum()), 4),
            top3_months={k: round(float(v), 4) for k, v in bym.head(3).items()},
            top3_share_of_positive_months=round(float(bym.head(3).sum()/pos), 4) if pos > 0 else None,
            mean_ex_top3_months=round(float(net[~buy.month.isin(bym.head(3).index)].mean()), 4),
            mean_ex_best5pct=round(float(net[net <= net.quantile(.95)].mean()), 4))
    sec["concentration"] = conc
    print(f"CONC103 {tag}", json.dumps(conc, ensure_ascii=False))
    regime = {"mkt20_pos_hold5_net05": stats(buy[buy.mkt20 > 0].ret5-0.005),
              "mkt20_neg_hold5_net05": stats(buy[buy.mkt20 <= 0].ret5-0.005),
              "mkt20_pos_hold10_net05": stats(buy[buy.mkt20 > 0].ret10-0.005),
              "mkt20_neg_hold10_net05": stats(buy[buy.mkt20 <= 0].ret10-0.005),
              "amt_below_median_hold5_net05": stats(buy[buy.entry_amt < buy.entry_amt.median()].ret5-0.005),
              "amt_above_median_hold5_net05": stats(buy[buy.entry_amt >= buy.entry_amt.median()].ret5-0.005)}
    sec["regime"] = regime
    print(f"REGIME103 {tag}", json.dumps(regime, ensure_ascii=False))
    oos = {}
    for y in (2024, 2025, 2026):
        train = buy[(buy.year >= y-3) & (buy.year < y)]; test = buy[buy.year == y]
        means = {h: float((train[f"ret{h}"]-0.005).mean()) for h in HOLDS}
        best = max(means, key=means.get)
        oos[str(y)] = dict(train_means={str(k): round(v, 4) for k, v in means.items()},
                           chosen_hold=best, test=stats(test[f"ret{best}"]-0.005),
                           test_all_holds={str(h): stats(test[f"ret{h}"]-0.005) for h in HOLDS})
    sec["rolling_oos"] = oos
    print(f"ROLLING_OOS103 {tag}", json.dumps(oos, ensure_ascii=False))
    sec["capacity"] = dict(entry_amt_median=float(buy.entry_amt.median()),
                           entry_amt_p10=float(buy.entry_amt.quantile(.1)),
                           share_events_buy_gt_1pct_entry_amt={
                               str(a): round(float((a > 0.01*buy.entry_amt).mean()), 4)
                               for a in (100000, 500000, 2000000)})
    print(f"CAPACITY103 {tag}", json.dumps(sec["capacity"], ensure_ascii=False))
    srt = buy.dropna(subset=["ret5"]).sort_values("ret5")
    cols = ["category", "code", "name", "entry_date", "defer_days", "gap", "ret5", "title"]
    sec["worst10_hold5"] = srt.head(10)[cols].round(4).to_dict("records")
    sec["best10_hold5"] = srt.tail(10)[cols].round(4).to_dict("records")
    print(f"WORST10_103 {tag}", json.dumps(sec["worst10_hold5"], ensure_ascii=False))
    print(f"BEST10_103 {tag}", json.dumps(sec["best10_hold5"], ensure_ascii=False))
    res[tag] = sec

res["trials_count"] = ("2 categories+combined x 3 holds x 3 costs =27 main cells + 11 variants x3 + "
                       "6 regime x3 + 3 random-control x3 + 2 alignment arms; no threshold scan")
print("TRIALS", res["trials_count"])
out_tr = frames["both"].drop(columns=["stock_idx", "entry_idx", "exit5_idx", "exit10_idx", "exit20_idx"], errors="ignore")
out_tr.to_csv(f"{OUT}/trades.csv", index=False)
json.dump(res, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1)
print("DONE trades", len(out_tr), "ctrl", len(frames["ctrl"]), "earn", len(frames["earn"]))
