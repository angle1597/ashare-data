#!/usr/bin/env python3
"""HELPER_TODO #258 业绩预告(预增/预亏)事件: 公告后1/5/20日, 主板非ST, 三档成本, 两段, 对照组.

数据审计先行: 本地公告原始分片字段只有
art_code/code/name/title/type_name/type_code/notice_date/display_time/ei_time/source,
无正文、无预告净利/增速/方向结构化字段; fin_bs 只有已披露财报字段
(roeAvg/npMargin/gpMargin/netProfit/epsTTM/MBRevenue...), 无预告字段.
故只能按标题明示分三组:
  up_title      标题含预增/扭亏为盈 (且不含预减/预亏/首亏/续亏)
  down_title    标题含预亏/首亏/续亏 (第三方评级关注类单独计数, 不混入)
  forecast_unknown 标题含业绩预告且无任何方向词 (方向/幅度未知, 仅作缺列影响对照)
口径: bucket=post(盘后/非交易日披露, ei_time优先, 同helper-04 classify.py)
 -> 首个可交易日开盘买, 入场后第1/5/20交易日收盘卖(跌停/停牌顺延<=60日),
 PIT isST剔除, 前收>=3元, 开盘涨幅>=9.5%记涨停买不进、<=-9.5%记跌停开盘, 分开报.
对照: 同日全部合格股(非ST/前收>=3/开盘非涨跌停)同持有期开盘->离场收益等权均值,
 事件减对照逐周t; 主板等权日再平衡终值; 单票非重叠篮子30种子 vs 同日随机篮子.
试次: 3组x3持有x3成本=27格 + 对照, 无阈值扫描.
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py
路径可用环境变量 ANN_DIR/CACHE/BS 覆盖.
"""
import bisect, glob, json, os, re
import numpy as np, pandas as pd

ANN = os.environ.get("ANN_DIR", "/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
CACHE = os.environ.get("CACHE", "/home/hatch/workspace/18w-work/data/cache_full5_v2.npz")
BS = os.environ.get("BS", "/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
OUT = os.path.dirname(os.path.abspath(__file__))
HOLDS = [1, 5, 20]; COSTS = [0.0025, 0.005, 0.01]
DIR_WORDS = ["预增", "扭亏", "预减", "预亏", "首亏", "续亏", "略增", "略减", "续盈", "增长", "下降"]

d = np.load(CACHE); O, C, H, L = d["O"].astype(float), d["C"].astype(float), d["H"].astype(float), d["L"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
b = np.load(BS); isST = b["isST"].astype(bool); amt = b["amt"].astype(float)
assert list(b["days"]) == days and list(b["syms"]) == syms
T, N = C.shape; di = {x: i for i, x in enumerate(days)}; ci = {s[-6:]: i for i, s in enumerate(syms)}
prefixes = pd.Series([s[-6:][:3] for s in syms]).value_counts().to_dict()
print("PANEL", json.dumps(dict(T=T, N=N, first=days[0], last=days[-1], prefixes=prefixes), ensure_ascii=False))

Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
Rday = np.zeros((T, N)); Rday[1:] = Cf[1:]/Cf[:-1] - 1; Rday[~np.isfinite(Rday)] = 0
bad_exit = (~np.isfinite(C)) | (Rday <= -0.095)  # 停牌/封跌停不可卖

# 预计算离场日矩阵 EXIT[h][t,i] (顺延<=60日, 超界=-1) 与收益矩阵
EXIT, RET = {}, {}
for h in HOLDS:
    ex = np.tile(np.arange(T)[:, None] + h, (1, N))
    for _ in range(60):
        over = ex >= T
        ex_c = np.minimum(ex, T-1)
        bad = bad_exit[ex_c, np.arange(N)[None, :]] & ~over
        if not bad.any(): break
        ex = ex + bad
    ex[ex >= T] = -1
    EXIT[h] = ex
    exc = np.maximum(ex, 0)
    r = C[exc, np.arange(N)[None, :]] / O - 1
    r[(ex < 0) | ~np.isfinite(O) | (O <= 0)] = np.nan
    RET[h] = r

# 合格掩码(入场日): 非ST, 前收>=3, 开盘有限且非涨跌停开盘
prevC = np.vstack([np.full((1, N), np.nan), C[:-1]])
gap_all = O / prevC - 1
ELIG = (~isST) & np.isfinite(prevC) & (prevC >= 3) & np.isfinite(O) & (O > 0) \
       & (gap_all > -0.095) & (gap_all < 0.095)
CTRL_MEAN = {}  # 同日合格股等权收益均值
for h in HOLDS:
    r = np.where(ELIG, RET[h], np.nan)
    with np.errstate(all="ignore"):
        CTRL_MEAN[h] = np.nanmean(r, axis=1)

# 主板等权日再平衡(非ST, 前收>=3, 毛收益)
ewr = np.zeros(T)
for t in range(1, T):
    ok = (~isST[t]) & np.isfinite(C[t-1]) & (C[t-1] >= 3) & np.isfinite(C[t])
    ewr[t] = float(np.mean(C[t, ok]/C[t-1, ok] - 1)) if ok.any() else 0.0
ew_mask = np.array(["2021-01-04" <= x <= "2026-11-30" for x in days])
ew_terminal = float(np.prod(1 + ewr[ew_mask]))
print("EW_TERMINAL", round(ew_terminal, 4), "days", int(ew_mask.sum()))

# ---- 数据字段审计(原始分片全量) ----
raw_parts = []
for f in sorted(glob.glob(f"{ANN}/data_raw/ann_raw_*.parquet")):
    raw_parts.append(pd.read_parquet(f, columns=["code", "name", "title", "type_name",
                                                "notice_date", "display_time", "ei_time"]))
raw = pd.concat(raw_parts, ignore_index=True)
raw["title"] = raw.title.fillna("")
yg = raw[raw.title.str.contains("业绩预告", na=False)]
audit = dict(raw_rows=int(len(raw)), raw_fields="art_code,code,name,title,type_name,type_code,notice_date,display_time,ei_time,source",
             title_业绩预告=int(len(yg)),
             yg_title_with_pct=int(yg.title.str.contains("%|％", na=False).sum()),
             yg_type_name_top=yg.type_name.value_counts().head(5).to_dict())
for w in DIR_WORDS + ["业绩预增", "业绩预亏"]:
    audit[f"all_title_with_{w}"] = int(raw.title.str.contains(w, na=False).sum())
    audit[f"yg_title_with_{w}"] = int(yg.title.str.contains(w, na=False).sum())
audit["fin_bs_fields"] = "code,pubDate,statDate,roeAvg,npMargin,gpMargin,netProfit,epsTTM,MBRevenue,totalShare,liqaShare"
audit["missing_columns"] = ("预告方向(预增/预减/扭亏/首亏/续亏/略增/略减/续盈)、预告净利区间/同比增速、"
                            "预告报告期、公告正文 —— 本地公告表与fin_bs均无, 须爬业绩预告结构化接口(东财/巨潮yjyg)或正文")
print("FIELD_AUDIT", json.dumps(audit, ensure_ascii=False))

# ---- 事件构建(标题明示三组) ----
t = raw.title
is_up = (t.str.contains("预增|扭亏为盈", na=False)
         & ~t.str.contains("预减|预亏|首亏|续亏", na=False))
is_down_raw = t.str.contains("预亏|首亏|续亏", na=False)
third_party = t.str.contains("评级|中诚信|中证鹏元|信用评估|关注公告|关注公司|关注.*事项", na=False)
is_down = is_down_raw & ~third_party
has_dir = t.str.contains("|".join(DIR_WORDS), na=False)
is_unknown = t.str.contains("业绩预告", na=False) & ~has_dir
raw["grp"] = np.where(is_up, "up_title", np.where(is_down, "down_title",
              np.where(is_unknown, "forecast_unknown", "")))
print("TITLE_GROUPS", json.dumps(dict(
    up_title=int(is_up.sum()), down_title=int(is_down.sum()),
    down_raw=int(is_down_raw.sum()), down_third_party_excluded=int((is_down_raw & third_party).sum()),
    forecast_unknown=int(is_unknown.sum()),
    down_titles_sample=raw.loc[is_down, "title"].head(10).tolist()), ensure_ascii=False))
ev = raw[raw.grp != ""].copy()

def parse_ts(ei, disp, nd):
    for v in (ei, disp):
        v = (v or "").strip().replace("T", " ") if isinstance(v, str) else ""
        m = re.match(r"(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})", v)
        if m: return f"{m.group(1)} {m.group(2)}"
        m = re.match(r"(\d{4}-\d{2}-\d{2})", v)
        if m: return f"{m.group(1)} 15:00:00"
    nd = (nd or "")[:10] if isinstance(nd, str) else ""
    return f"{nd} 15:00:00" if nd else ""

tset = set(days)
def bucket_sig(ts):
    if not ts: return "unknown", None
    dd, tm = ts[:10], ts[11:19]
    bk = "pre" if tm < "09:15:00" else ("intra" if "09:30:00" <= tm < "15:00:00" else "post")
    if dd not in tset: bk = "post"
    if bk == "pre" and dd in tset: return bk, dd
    j = bisect.bisect_right(days, dd)
    return bk, (days[j] if j < T else None)

ev["disclose_ts"] = [parse_ts(a, b_, c) for a, b_, c in zip(ev.ei_time, ev.display_time, ev.notice_date)]
bs = [bucket_sig(x) for x in ev.disclose_ts]
ev["bucket"] = [x[0] for x in bs]; ev["signal_date"] = [x[1] for x in bs]
ev["code6"] = ev.code.astype(str).str.zfill(6)

res = {"field_audit": audit, "ew_terminal_gross": round(ew_terminal, 4), "groups": {}}

def stats(s):
    s = pd.Series(s).dropna()
    if len(s) == 0: return dict(n=0)
    return dict(n=int(len(s)), mean=round(float(s.mean()), 4), median=round(float(s.median()), 4),
                win=round(float((s > 0).mean()), 4), p10=round(float(s.quantile(.1)), 4),
                p90=round(float(s.quantile(.9)), 4))

def weekly_t(df, col):
    w = df.groupby("week")[col].mean()
    tt = float(w.mean()/(w.std(ddof=1)/np.sqrt(len(w)))) if len(w) > 2 and w.std(ddof=1) > 0 else np.nan
    return dict(weeks=int(len(w)), weekly_mean=round(float(w.mean()), 4),
                t=round(tt, 3) if np.isfinite(tt) else None)

def basket(by_day, cost, seed):
    rng = np.random.default_rng(seed); cap, free, eq, taken = 1.0, -1, [1.0], []
    for en in sorted(by_day):
        if en <= free: continue
        ex, r = by_day[en][int(rng.integers(0, len(by_day[en])))]
        cap *= 1 + r - cost; eq.append(cap); free = ex; taken.append((en, r))
    eq = np.array(eq); dd = float((eq/np.maximum.accumulate(eq) - 1).min())
    seg = {}
    for nm, m in (("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)):
        seg[nm] = float(np.prod([1+r-cost for en, r in taken if m(int(days[en][:4]))])) if taken else np.nan
    return cap, dd, len(taken), seg

all_trades = []
for grp in ["up_title", "down_title", "forecast_unknown"]:
    e0 = ev[ev.grp == grp]
    funnel = dict(title_rows=int(len(e0)), bucket=e0.bucket.value_counts().to_dict())
    e = e0[e0.bucket == "post"].drop_duplicates(["code6", "signal_date"], keep="first")
    funnel["post_dedup"] = int(len(e))
    trades, skips = [], {}
    for r in e.itertuples():
        sd = r.signal_date
        if sd not in di or r.code6 not in ci:
            skips["not_in_calendar_or_universe"] = skips.get("not_in_calendar_or_universe", 0) + 1; continue
        tt_, i = di[sd], ci[r.code6]; prev, o = C[tt_-1, i], O[tt_, i]
        if not np.isfinite(prev) or prev < 3:
            skips["prev_lt3_or_missing"] = skips.get("prev_lt3_or_missing", 0) + 1; continue
        if isST[tt_, i]:
            skips["st_pit"] = skips.get("st_pit", 0) + 1; continue
        if not np.isfinite(o) or o <= 0:
            skips["no_open"] = skips.get("no_open", 0) + 1; continue
        gap = o/prev - 1
        g = "unbuyable_limup_open" if gap >= 0.095 else ("limdown_open" if gap <= -0.095 else "buyable")
        rec = dict(grp=grp, code=r.code6, name=r.name, disclose_ts=r.disclose_ts, entry_date=sd,
                   entry_idx=tt_, stock_idx=i, gap=float(gap), group=g, title=r.title,
                   entry_amt=float(amt[tt_, i]) if np.isfinite(amt[tt_, i]) else np.nan)
        for h in HOLDS:
            ex = int(EXIT[h][tt_, i])
            rec[f"exit{h}_idx"] = ex if ex >= 0 else None
            rec[f"ret{h}"] = float(RET[h][tt_, i]) if ex >= 0 else np.nan
            rec[f"ctrl{h}"] = float(CTRL_MEAN[h][tt_])
        trades.append(rec)
    tr = pd.DataFrame(trades)
    funnel["skips"] = skips
    funnel["groups"] = tr.group.value_counts().to_dict() if len(tr) else {}
    print(f"FUNNEL_{grp}", json.dumps(funnel, ensure_ascii=False))
    gres = {"funnel": funnel, "holds": {}}
    if len(tr) == 0:
        res["groups"][grp] = gres; continue
    all_trades.append(tr)
    buy = tr[tr.group == "buyable"].copy()
    buy["year"] = buy.entry_date.str[:4].astype(int)
    buy["week"] = pd.to_datetime(buy.entry_date).dt.strftime("%G-W%V")
    gres["buyable_n"] = int(len(buy))
    gres["entry_range"] = [buy.entry_date.min(), buy.entry_date.max()] if len(buy) else None
    gres["signal_days"] = int(buy.entry_date.nunique())
    gres["entry_months"] = buy.entry_date.str[5:7].value_counts().sort_index().to_dict()
    for h in HOLDS:
        col = f"ret{h}"
        hd = {f"cost{c}": stats(buy[col] - c) for c in COSTS}
        hd["gross"] = stats(buy[col]); hd["breakeven_cost"] = round(float(buy[col].mean()), 4) if len(buy) else None
        hd["weekly_net05"] = weekly_t(buy.assign(x=buy[col]-0.005), "x") if len(buy) else dict(weeks=0)
        hd["ctrl_mean_gross"] = round(float(buy[f"ctrl{h}"].mean()), 4) if len(buy) else None
        hd["excess_mean"] = round(float((buy[col]-buy[f"ctrl{h}"]).mean()), 4) if len(buy) else None
        hd["ctrl_weekly_diff"] = weekly_t(buy.assign(x=buy[col]-buy[f"ctrl{h}"]), "x") if len(buy) else dict(weeks=0)
        hd["segments_net05"] = {"2021-23": stats(buy[buy.year <= 2023][col]-0.005),
                                "2024-26": stats(buy[buy.year >= 2024][col]-0.005)}
        hd["yearly_net05"] = {str(y): stats(g[col]-0.005) for y, g in buy.groupby("year")}
        for gname in ["unbuyable_limup_open", "limdown_open"]:
            sub = tr[tr.group == gname]
            hd[f"{gname}_hypothetical_net05"] = stats(sub[col]-0.005) if len(sub) else dict(n=0)
        # 单票非重叠篮子 + 同日随机篮子(合格股池)
        if len(buy) >= 30:
            by_day = {}
            for r in buy.dropna(subset=[col]).itertuples():
                by_day.setdefault(int(r.entry_idx), []).append((int(getattr(r, f"exit{h}_idx")), float(getattr(r, col))))
            port = {}
            for c in COSTS:
                runs = [basket(by_day, c, s) for s in range(30)]
                terms = np.array([x[0] for x in runs])
                port[f"cost{c}"] = dict(terminal_median=round(float(np.median(terms)), 4),
                    p10=round(float(np.percentile(terms, 10)), 4), p90=round(float(np.percentile(terms, 90)), 4),
                    maxdd_median=round(float(np.median([x[1] for x in runs])), 4),
                    n_trades_median=int(np.median([x[2] for x in runs])),
                    seg_median={k: round(float(np.median([x[3][k] for x in runs])), 4) for k in ("2021-23", "2024-26")})
            ctrl_day = {}
            for en in by_day:
                idx = np.where(ELIG[en] & np.isfinite(RET[h][en]))[0]
                if len(idx): ctrl_day[en] = [(int(EXIT[h][en, i]), float(RET[h][en, i])) for i in idx]
            cruns = [basket(ctrl_day, 0.005, 1000+s) for s in range(30)]
            cterms = np.array([x[0] for x in cruns])
            port["random_control_cost0.005"] = dict(terminal_median=round(float(np.median(cterms)), 4),
                p10=round(float(np.percentile(cterms, 10)), 4), p90=round(float(np.percentile(cterms, 90)), 4))
            hd["portfolio"] = port
        gres["holds"][f"hold{h}"] = hd
        print(f"{grp}_HOLD{h}", json.dumps({k: hd[k] for k in
              ["gross", "cost0.0025", "cost0.005", "cost0.01", "weekly_net05",
               "ctrl_mean_gross", "excess_mean", "ctrl_weekly_diff",
               "unbuyable_limup_open_hypothetical_net05", "limdown_open_hypothetical_net05"]},
              ensure_ascii=False))
        print(f"{grp}_SEG{h}", json.dumps(hd["segments_net05"], ensure_ascii=False))
        print(f"{grp}_YEARLY{h}", json.dumps(hd["yearly_net05"], ensure_ascii=False))
        if "portfolio" in hd:
            print(f"{grp}_PORT{h}", json.dumps(hd["portfolio"], ensure_ascii=False))
    # 最好/最差(持5)
    if len(buy):
        srt = buy.sort_values("ret5")
        cols = ["code", "name", "entry_date", "gap", "ret1", "ret5", "ret20", "title"]
        gres["worst5_hold5"] = srt.head(5)[cols].round(4).to_dict("records")
        gres["best5_hold5"] = srt.tail(5)[cols].round(4).to_dict("records")
        print(f"{grp}_WORST5", json.dumps(gres["worst5_hold5"], ensure_ascii=False))
        print(f"{grp}_BEST5", json.dumps(gres["best5_hold5"], ensure_ascii=False))
        gres["capacity"] = dict(entry_amt_median=float(buy.entry_amt.median()))
        print(f"{grp}_CAPACITY", json.dumps(gres["capacity"], ensure_ascii=False))
    res["groups"][grp] = gres

if all_trades:
    pd.concat(all_trades, ignore_index=True).to_csv(os.path.join(OUT, "trades.csv"), index=False)
with open(os.path.join(OUT, "results.json"), "w") as f:
    json.dump(res, f, ensure_ascii=False, indent=1, default=str)
print("DONE trials=3groups_x_3holds_x_3costs=27 + controls, no threshold scan")
