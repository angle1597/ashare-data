#!/usr/bin/env python3
"""HELPER_TODO #43 高送转/分红除权前后.

假设/机制(先于结果): (1)预案公告: 高送转(每10送转>=5/>=10)被散户当利好炒作,
公告后短期漂移, 现金分红预案信息含量弱; 钱来自追高买盘, 失效于监管收紧期/熊市.
(2)除权前买入持有过除权: 若填权预期被高估, 总收益(股价+现金+送转股)无超额.
(3)除权日开盘买入(填权): 低价幻觉吸引买盘, 短期或有漂移, 失效于大盘下跌/高送转后业绩不兑现.

结构化源: 东方财富 datacenter RPT_SHAREBONUS_DET (2026-12-11 实测200),
字段 BONUS_IT_RATIO(每10送转合计)/BONUS_RATIO/IT_RATIO/PRETAX_BONUS_RMB(每10派,税前)/
PLAN_NOTICE_DATE/NOTICE_DATE(实施公告)/EQUITY_RECORD_DATE/EX_DIVIDEND_DATE/ASSIGN_PROGRESS.
按 PLAN_NOTICE_DATE 2020-01-01..2026-11-30 拉全量(预案口径, 含未实施, 避免只看实施的
幸存者偏差); 除权样本取其中已实施且除权日在样本期者. baostock query_dividend_data
本机网络重置(10002007)已停, 未重试. 本地公告表无送转比例/股息字段(同41审计口径).

复权口径(关键, 不混): v2面板是粗复权(开盘跳空<-10.5%才把此前价格乘跳空比),
小额现金分红不复权、高送转用开盘跳空近似复权(含当日涨跌污染) -> 本项收益一律用
daily_bs 未复权原始价 + 结构化条款算总收益: 持有过除权日则股数*=(1+送转/10),
现金+=股数*每股派息(税前; 另报扣20%股息税敏感度, 持股<=1月税率20%),
现金闲置不复投. 除权日涨跌停判断用 daily_bs preclose(除权参考价).
基准主板等权用粗复权面板日收益(小额分红未复权使基准略低估, 方向使超额略高估, 未核实量级).

入场(T+1可执行): PLAN=预案公告日次一交易日开盘(公告时点只有日期, 保守);
EXPRE=除权日前一交易日收盘买(须实施公告日<入场日, 即除权日当时已知), 卖除权+4/+9收盘;
EXPOST=除权日开盘买, 卖除权+4/+9/+19收盘. 开盘/收盘涨>=9.5%买不进;
卖日跌<=-9.5%顺延至多5日. 前收>=3元, 入场前一日PIT非ST, 主板, 含退市.
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 research/helper/43_dividend/run.py
  (dividend_cache.csv 在同目录则离线复用; CACHE/BS/DAILY_BS 环境变量可覆盖本地面板路径)
"""
import json, os, time, urllib.parse, urllib.request
import numpy as np, pandas as pd

OUT = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("CACHE", "/home/hatch/workspace/18w-work/data/cache_full5_v2.npz")
BS = os.environ.get("BS", "/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
DAILY = os.environ.get("DAILY_BS", "/home/hatch/workspace/18w-work/data/daily_bs.parquet")
COSTS = [0.0025, 0.005, 0.01]
MAIN = ("600", "601", "603", "605", "000", "001", "002", "003")

# ---------- structured dividend data (eastmoney datacenter, cached) ----------
cache_csv = f"{OUT}/dividend_cache.csv"
if os.path.exists(cache_csv):
    div = pd.read_csv(cache_csv, dtype={"SECURITY_CODE": str})
    print(f"DIV_CACHE rows={len(div)} file=dividend_cache.csv")
else:
    cols = ("SECURITY_CODE,SECURITY_NAME_ABBR,BONUS_IT_RATIO,BONUS_RATIO,IT_RATIO,"
            "PRETAX_BONUS_RMB,PLAN_NOTICE_DATE,NOTICE_DATE,EQUITY_RECORD_DATE,"
            "EX_DIVIDEND_DATE,REPORT_DATE,ASSIGN_PROGRESS,IMPL_PLAN_PROFILE,DIVIDENT_RATIO")
    rows, page = [], 1
    while True:
        params = {"reportName": "RPT_SHAREBONUS_DET", "columns": cols,
                  "filter": "(PLAN_NOTICE_DATE>='2020-01-01')(PLAN_NOTICE_DATE<='2026-11-30')",
                  "pageNumber": str(page), "pageSize": "500",
                  "sortColumns": "PLAN_NOTICE_DATE,SECURITY_CODE", "sortTypes": "1,1",
                  "source": "WEB", "client": "WEB"}
        url = "https://datacenter-web.eastmoney.com/api/data/v1/get?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0",
                                                   "Referer": "https://data.eastmoney.com/"})
        with urllib.request.urlopen(req, timeout=30) as r:  # 403/429 -> raise, stop, no retry
            d = json.loads(r.read())
        rows += d["result"]["data"]
        if page == 1:
            print(f"DIV_FETCH total={d['result']['count']} pages={d['result']['pages']}")
        if page >= d["result"]["pages"]:
            break
        page += 1; time.sleep(0.35)
    div = pd.DataFrame(rows)
    div.to_csv(cache_csv, index=False)
    print(f"DIV_FETCHED rows={len(div)} saved=dividend_cache.csv")

div["code6"] = div.SECURITY_CODE.astype(str).str.zfill(6)
for c in ["PLAN_NOTICE_DATE", "NOTICE_DATE", "EQUITY_RECORD_DATE", "EX_DIVIDEND_DATE", "REPORT_DATE"]:
    div[c] = div[c].astype(str).str[:10].replace({"nan": None, "None": None, "NaT": None})
print(f"FUNNEL div_rows={len(div)} progress={div.ASSIGN_PROGRESS.value_counts().head(8).to_dict()}")
print(f"FUNNEL bonus_it_nonnull={int(div.BONUS_IT_RATIO.notna().sum())} cash_nonnull={int(div.PRETAX_BONUS_RMB.notna().sum())} ex_nonnull={int(div.EX_DIVIDEND_DATE.notna().sum())}")
div = div[div.code6.str.startswith(MAIN)].copy()
print(f"FUNNEL main_board_rows={len(div)}")
# dedup same code+report_date: keep implemented/ex row preferentially, earliest plan date
div["has_ex"] = div.EX_DIVIDEND_DATE.notna().astype(int)
div = div.sort_values(["code6", "REPORT_DATE", "has_ex", "PLAN_NOTICE_DATE"],
                      ascending=[True, True, False, True])
dup = int(div.duplicated(["code6", "REPORT_DATE"]).sum())
div = div.drop_duplicates(["code6", "REPORT_DATE"], keep="first").copy()
print(f"FUNNEL dedup_code_report dropped={dup} kept={len(div)} progress={div.ASSIGN_PROGRESS.value_counts().head(8).to_dict()}")
div["bonus_it"] = div.BONUS_IT_RATIO.fillna(0.0)
div["cash_ps"] = div.PRETAX_BONUS_RMB.fillna(0.0) / 10.0
div["implemented"] = div.EX_DIVIDEND_DATE.notna() & div.ASSIGN_PROGRESS.fillna("").str.contains("实施")

# ---------- panels: crude-adjusted (bench/ST/amt) + raw daily_bs (returns) ----------
d = np.load(CACHE); C = d["C"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
b = np.load(BS); isST = b["isST"].astype(bool); amt = b["amt"].astype(float)
assert list(b["days"]) == days and list(b["syms"]) == syms
T, N = C.shape; di = {x: i for i, x in enumerate(days)}; ci = {s[-6:]: i for i, s in enumerate(syms)}
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
elig = np.isfinite(C) & np.vstack([np.zeros((1, N), bool), C[:-1] >= 3]) & ~isST
mkt = np.where(elig.sum(1) > 0, (R * elig).sum(1) / np.maximum(elig.sum(1), 1), 0.0)
bench_cum = float(np.prod(1 + mkt[di["2021-01-04"]:di["2026-11-30"] + 1]))
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} bench_ew_gross_20210104_20261130={bench_cum:.4f}")

raw = pd.read_parquet(DAILY, columns=["date", "code", "open", "close", "preclose", "amount", "tradestatus"])
raw["code6"] = raw.code.str[-6:]
raw = raw[raw.date >= "2020-09-01"]
RO = np.full((T, N), np.nan); RC = np.full((T, N), np.nan); RP = np.full((T, N), np.nan)
ti = raw.date.map(di); si = raw.code6.map(ci)
ok = ti.notna() & si.notna() & (raw.tradestatus == 1)
ti, si = ti[ok].astype(int).to_numpy(), si[ok].astype(int).to_numpy()
RO[ti, si] = raw.open.to_numpy()[ok.to_numpy()]
RC[ti, si] = raw.close.to_numpy()[ok.to_numpy()]
RP[ti, si] = raw.preclose.to_numpy()[ok.to_numpy()]
print(f"RAW daily_bs rows_used={int(ok.sum())} finite_close={int(np.isfinite(RC).sum())} (unadjusted; preclose=ex-ref on ex day)")

# implemented ex events per code for total-return adjustment
ex_by_code = {}
impl = div[div.implemented].sort_values("EX_DIVIDEND_DATE")
for r in impl.itertuples():
    if r.code6 in ci and r.EX_DIVIDEND_DATE in di:
        ex_by_code.setdefault(r.code6, []).append(
            (di[r.EX_DIVIDEND_DATE], float(r.bonus_it), float(r.cash_ps)))
print(f"FUNNEL implemented_ex_events_in_panel={sum(len(v) for v in ex_by_code.values())} codes={len(ex_by_code)}")

def total_ret(code6, i, entry_idx, entry_px, sell_idx, tax=0.0):
    shares, cash = 1.0, 0.0
    for ex_idx, bonus_it, cash_ps in ex_by_code.get(code6, []):
        if entry_idx < ex_idx <= sell_idx:  # bought before ex day, held over record date
            cash += shares * cash_ps * (1 - tax)
            shares *= (1 + bonus_it / 10.0)
    return (shares * RC[sell_idx, i] + cash) / entry_px - 1

def sell_idx_defer(i, target):
    s = target
    while s < min(target + 5, T - 1):
        if np.isfinite(RC[s, i]) and np.isfinite(RP[s, i]) and RP[s, i] > 0 and RC[s, i] / RP[s, i] - 1 > -0.095:
            break
        s += 1
    return s

rng0 = np.random.default_rng(0)
def build(strategy, holds):
    """holds: list of sell offsets relative to anchor idx (plan entry / ex day)."""
    recs, skips = [], {}
    if strategy == "PLAN":
        src = div[div.PLAN_NOTICE_DATE.between("2021-01-01", "2026-11-30")]
    else:
        src = div[div.implemented & div.EX_DIVIDEND_DATE.between("2021-01-04", "2026-11-30")]
    for r in src.itertuples():
        code6 = r.code6
        if code6 not in ci:
            skips["not_in_universe"] = skips.get("not_in_universe", 0) + 1; continue
        i = ci[code6]
        if strategy == "PLAN":
            nxt = [x for x in days if x > r.PLAN_NOTICE_DATE]
            if not nxt: skips["no_next_day"] = skips.get("no_next_day", 0) + 1; continue
            en = di[nxt[0]]; anchor = en
            if en - 1 < 5 or not np.isfinite(RO[en, i]) or not np.isfinite(RC[en - 1, i]):
                skips["missing_entry"] = skips.get("missing_entry", 0) + 1; continue
            entry_px, prev_close = RO[en, i], RC[en - 1, i]
            gap = entry_px / prev_close - 1
            notice_ok = True
        else:
            ex = di[r.EX_DIVIDEND_DATE] if r.EX_DIVIDEND_DATE in di else None
            if ex is None or ex - 1 < 5:
                skips["ex_not_trading_day"] = skips.get("ex_not_trading_day", 0) + 1; continue
            anchor = ex
            if strategy == "EXPRE":
                en = ex - 1
                notice_ok = bool(r.NOTICE_DATE and r.NOTICE_DATE < days[en])
                if not notice_ok:
                    skips["notice_not_before_entry"] = skips.get("notice_not_before_entry", 0) + 1; continue
                if not np.isfinite(RC[en, i]) or not np.isfinite(RC[en - 1, i]):
                    skips["missing_entry"] = skips.get("missing_entry", 0) + 1; continue
                entry_px, prev_close = RC[en, i], RC[en - 1, i]
                gap = entry_px / RP[en, i] - 1 if np.isfinite(RP[en, i]) and RP[en, i] > 0 else np.nan
            else:  # EXPOST
                en = ex
                if not np.isfinite(RO[en, i]) or not np.isfinite(RC[en - 1, i]):
                    skips["missing_entry"] = skips.get("missing_entry", 0) + 1; continue
                entry_px, prev_close = RO[en, i], RC[en - 1, i]
                gap = entry_px / RP[en, i] - 1 if np.isfinite(RP[en, i]) and RP[en, i] > 0 else np.nan
                notice_ok = True
        if prev_close < 3:
            skips["prev_lt3"] = skips.get("prev_lt3", 0) + 1; continue
        if isST[en - 1, i]:
            skips["st_pit"] = skips.get("st_pit", 0) + 1; continue
        buyable = bool(np.isfinite(gap) and -0.095 < gap < 0.095)
        yld = float(r.cash_ps) / prev_close if prev_close > 0 else np.nan
        rec = dict(strategy=strategy, code=code6, name=r.SECURITY_NAME_ABBR,
                   plan_date=r.PLAN_NOTICE_DATE, ex_date=r.EX_DIVIDEND_DATE,
                   entry_date=days[en], year=int(days[en][:4]), en=en, anchor=anchor,
                   bonus_it=float(r.bonus_it), cash_ps=float(r.cash_ps), yld=yld,
                   gap=gap, buyable=buyable, prev_close=prev_close,
                   implemented=int(bool(r.implemented)),
                   amt5=float(np.nanmean(amt[max(0, en - 5):en, i])) if np.isfinite(amt[max(0, en - 5):en, i]).any() else np.nan)
        for h in holds:
            tgt = anchor + h
            if not buyable or tgt >= T or days[tgt] > "2026-11-30":
                rec[f"ret{h}"] = rec[f"ret{h}_tax"] = rec[f"bench{h}"] = rec[f"plac{h}"] = np.nan
                rec[f"sell{h}"] = -1; continue
            s = sell_idx_defer(i, tgt)
            if not np.isfinite(RC[s, i]) or days[s] > "2026-11-30":
                rec[f"ret{h}"] = rec[f"ret{h}_tax"] = rec[f"bench{h}"] = rec[f"plac{h}"] = np.nan
                rec[f"sell{h}"] = -1; continue
            rec[f"ret{h}"] = total_ret(code6, i, en, entry_px, s)
            rec[f"ret{h}_tax"] = total_ret(code6, i, en, entry_px, s, tax=0.20)
            lo = en if strategy != "EXPRE" else en + 1
            rec[f"bench{h}"] = float(np.prod(1 + mkt[lo:s + 1]) - 1)
            pool = np.where(elig[en - 1] & np.isfinite(RO[en]) & np.isfinite(RC[s]))[0]
            j = pool[rng0.integers(len(pool))] if len(pool) else -1
            rec[f"plac{h}"] = RC[s, j] / RO[en, j] - 1 if j >= 0 else np.nan
            rec[f"sell{h}"] = s
        recs.append(rec)
    ev = pd.DataFrame(recs)
    print(f"FUNNEL {strategy} src={len(src)} skips={json.dumps(skips)} events={len(ev)} buyable={int(ev.buyable.sum()) if len(ev) else 0}")
    if len(ev):
        print(f"{strategy} bonus_it>=10:{int((ev.bonus_it>=10).sum())} 5-10:{int(((ev.bonus_it>=5)&(ev.bonus_it<10)).sum())} 0-5:{int(((ev.bonus_it>0)&(ev.bonus_it<5)).sum())} cashonly:{int(((ev.bonus_it==0)&(ev.cash_ps>0)).sum())} neither:{int(((ev.bonus_it==0)&(ev.cash_ps==0)).sum())} yld>=4pct:{int((ev.yld>=0.04).sum())} years={ev.year.value_counts().sort_index().to_dict()}")
    return ev

def wk_t(vals, weeks):
    s = pd.DataFrame({"v": vals, "w": weeks}).dropna().groupby("w").v.mean()
    if len(s) < 3 or s.std(ddof=1) == 0: return len(s), float("nan")
    return len(s), float(s.mean() / (s.std(ddof=1) / np.sqrt(len(s))))

def basket(by_day, cost, seed):
    rng = np.random.default_rng(seed); cap, free, eq, taken = 1.0, -1, [1.0], 0
    for en in sorted(by_day):
        if en <= free: continue
        ex, ret = by_day[en][rng.integers(len(by_day[en]))]
        cap *= (1 + ret - cost); free = ex; eq.append(cap); taken += 1
    eq = np.array(eq)
    return cap, float((eq / np.maximum.accumulate(eq) - 1).min()), taken

rows = []
def summ(ev, name, sub, holds, do_basket=False):
    sub = sub.copy()
    sub["week"] = pd.to_datetime(sub.entry_date).dt.strftime("%G-W%V")
    for h in holds:
        v = sub[f"ret{h}"].dropna()
        exc = (sub[f"ret{h}"] - sub[f"bench{h}"]).dropna()
        nw, tt = wk_t(exc.to_numpy(), sub.loc[exc.index, "week"].to_numpy())
        diff = sub[f"ret{h}"] - sub[f"plac{h}"]
        _, tp = wk_t(diff.to_numpy(), sub.week.to_numpy())
        row = dict(group=name, hold=h, n=int(len(v)), weeks=int(nw),
                   mean=round(float(v.mean()), 6) if len(v) else None,
                   median=round(float(v.median()), 6) if len(v) else None,
                   win=round(float((v > 0).mean()), 4) if len(v) else None,
                   mean_tax20=round(float(sub[f"ret{h}_tax"].mean()), 6) if len(v) else None,
                   exc_mean=round(float(exc.mean()), 6) if len(exc) else None,
                   t_week_exc=round(tt, 3), t_week_vs_placebo=round(tp, 3),
                   placebo_mean=round(float(sub[f"plac{h}"].mean()), 6) if sub[f"plac{h}"].notna().any() else None,
                   breakeven=round(float(v.mean()), 6) if len(v) else None)
        for c in COSTS: row[f"net{int(c*10000)}bp"] = round(float(v.mean() - c), 6) if len(v) else None
        rows.append(row); print("SUMM", json.dumps(row, ensure_ascii=False))
        if do_basket and len(v):
            by_day = {}
            ss = sub[sub[f"ret{h}"].notna()]
            for r in ss.itertuples():
                by_day.setdefault(int(r.en), []).append((int(getattr(r, f"sell{h}")), float(getattr(r, f"ret{h}"))))
            for c in COSTS:
                caps, dds, tks = zip(*[basket(by_day, c, s) for s in range(30)])
                print(f"BASKET {name} hold{h} cost={c} term_p10={np.quantile(caps,.1):.4f} term_median={np.median(caps):.4f} term_p90={np.quantile(caps,.9):.4f} maxdd_median={np.median(dds):.4f} trades_median={np.median(tks):.0f}")

plan = build("PLAN", [5, 10, 20])
expre = build("EXPRE", [4, 9])
expost = build("EXPOST", [4, 9, 19])

summ(plan, "PLAN_ALL", plan, [5, 10, 20], do_basket=True)
summ(plan, "PLAN_HI10", plan[plan.bonus_it >= 10], [5, 10, 20], do_basket=True)
summ(plan, "PLAN_MID5_10", plan[(plan.bonus_it >= 5) & (plan.bonus_it < 10)], [5, 10, 20])
summ(plan, "PLAN_LOWB_0_5", plan[(plan.bonus_it > 0) & (plan.bonus_it < 5)], [5, 10, 20])
summ(plan, "PLAN_CASHONLY", plan[(plan.bonus_it == 0) & (plan.cash_ps > 0)], [5, 10, 20])
summ(plan, "PLAN_HIYIELD4", plan[plan.yld >= 0.04], [5, 10, 20])
summ(plan, "PLAN_NEITHER", plan[(plan.bonus_it == 0) & (plan.cash_ps == 0)], [5, 10, 20])
summ(expre, "EXPRE_ALL", expre, [4, 9], do_basket=True)
summ(expre, "EXPRE_HI5P", expre[expre.bonus_it >= 5], [4, 9])
summ(expre, "EXPRE_CASHONLY", expre[(expre.bonus_it == 0) & (expre.cash_ps > 0)], [4, 9])
summ(expre, "EXPRE_HIYIELD4", expre[expre.yld >= 0.04], [4, 9])
summ(expost, "EXPOST_ALL", expost, [4, 9, 19], do_basket=True)
summ(expost, "EXPOST_HI5P", expost[expost.bonus_it >= 5], [4, 9, 19], do_basket=True)
summ(expost, "EXPOST_CASHONLY", expost[(expost.bonus_it == 0) & (expost.cash_ps > 0)], [4, 9, 19])
summ(expost, "EXPOST_HIYIELD4", expost[expost.yld >= 0.04], [4, 9, 19])

for nm, ev, h in [("PLAN_ALL", plan, 10), ("PLAN_HI10", plan[plan.bonus_it >= 10], 10),
                  ("EXPRE_ALL", expre, 4), ("EXPOST_ALL", expost, 4),
                  ("EXPOST_HI5P", expost[expost.bonus_it >= 5], 4)]:
    ev = ev.copy(); ev["exc"] = ev[f"ret{h}"] - ev[f"bench{h}"]
    for seg, m in [("2021-23", ev.year <= 2023), ("2024-26", ev.year >= 2024)]:
        s = ev[m]
        print(f"SEG {nm} hold{h} {seg} n={int(s[f'ret{h}'].notna().sum())} exc_mean={s.exc.mean():.6f} mean={s[f'ret{h}'].mean():.6f}")
    for y in range(2021, 2027):
        s = ev[ev.year == y]
        if s[f"ret{h}"].notna().sum():
            print(f"YEAR {nm} hold{h} {y} n={int(s[f'ret{h}'].notna().sum())} exc_mean={s.exc.mean():.6f}")
    for y in [2024, 2025, 2026]:
        prior, cur = ev[ev.year.between(y - 3, y - 1)], ev[ev.year == y]
        if cur[f"ret{h}"].notna().sum() and prior[f"ret{h}"].notna().sum():
            print(f"ROLLING {nm} hold{h} test={y} prior3y_exc={prior.exc.mean():.6f} test_exc={cur.exc.mean():.6f} test_n={int(cur[f'ret{h}'].notna().sum())}")
    ev["month"] = ev.entry_date.str[:7]
    ms = ev.groupby("month").exc.sum().sort_values(ascending=False); pos = ms[ms > 0].sum()
    if pos > 0:
        print(f"CONC {nm} hold{h} exc_sum={ev.exc.sum():.4f} top3months={list(ms.index[:3])} top3_share_of_pos={ms.iloc[:3].sum()/pos:.4f} mean_ex_top3={ev[~ev.month.isin(ms.index[:3])].exc.mean():.6f} mean_all={ev.exc.mean():.6f}")
    for cap in [100000, 500000, 2000000]:
        print(f"CAPACITY {nm} cap_yuan={cap} share_amt5_le_1pct={float((cap <= 0.01 * ev.amt5).mean()):.4f} amt5_median={ev.amt5.median():.0f}")

# sanity: ex-day raw gap vs theoretical reference (validates preclose/total-return logic)
chk = expost[expost.buyable].copy()
chk["theo_ref"] = (chk.prev_close - chk.cash_ps) / (1 + chk.bonus_it / 10)
print(f"CHECK expost gap_vs_ref_mean={chk.gap.mean():.6f} median={chk.gap.median():.6f} raw_open_gap_mean={(chk.prev_close*0+chk.gap*0+ (chk.theo_ref*(1+chk.gap)/chk.prev_close-1)).mean():.6f} n={len(chk)}")
print("TRIALS groups: PLAN7x3 + EXPRE4x2 + EXPOST4x3 = 41 cells; costs3; basket primary5 groups x holds x seeds30; placebo1_per_event; thresholds bonus 5/10, yield4% fixed ex-ante")
for nm, ev in [("plan", plan), ("expre", expre), ("expost", expost)]:
    ev.drop(columns=["en", "anchor"]).to_csv(f"{OUT}/events_{nm}.csv", index=False)
pd.DataFrame(rows).to_csv(f"{OUT}/summary.csv", index=False)
print("DONE")
