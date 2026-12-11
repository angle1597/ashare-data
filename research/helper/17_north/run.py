#!/usr/bin/env python3
"""HELPER_TODO #17 北向持股连续5日增加且股价未涨(5日涨幅<3%),持10/20日.

状态(2026-12-11): 北向个股持股历史数据不可得,本脚本默认只做探活并记录卡点,
不编造回测数字。数据到位后(--north <parquet/csv>)按统一口径真跑:
 主板含退市(v2宇宙) PIT剔ST 前收>=3, 信号T日(北向持股股数连续5个交易日
 严格递增 且 C[T]/C[T-5]-1<3%), T+1开盘买(开盘涨幅>=9.5%记买不进),
 持10/20日收盘卖(跌停/停牌顺延), 成本0.25/0.5/1%往返, 逐年/两段/按周t/
 单票非重叠篮子30种子+同期随机对照/主板等权对照。
 北向字段别名未核实(源站繁忙从未拿到一行): 日期 TRADE_DATE/date,
 代码 SECURITY_CODE/code, 持股股数 HOLD_SHARES/HOLD_NUM/SHARE_HOLD_NUM/
 HOLDSTOCK_NUM/hold_shares 之一; 若列名不匹配脚本打印实际列名并退出。
 注意口径: 2024-08-19起港交所停每日披露北向个股持股,之后仅季度,
 故"连续5日"信号在2024-08-19后原理上不可构造,回测区间须止于2024-08-16,
 2024-26段只能报2024-01..08-16子段并标注,不得用季度快照冒充日频。
复跑(探活): python3 research/helper/17_north/run.py --probe
复跑(回测): python3 research/helper/17_north/run.py --north north_2021_2024.parquet
"""
import argparse, glob, json, os, sys
import numpy as np

CACHE = os.environ.get("CACHE", "/home/hatch/workspace/18w-work/data/cache_full5_v2.npz")
BS = os.environ.get("BS", "/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
HOLDS, COSTS = [10, 20], [0.0025, 0.005, 0.01]

def probe():
    """单次请求探活,无重试(403/429/繁忙即停记)。"""
    import requests
    url = "https://datacenter-web.eastmoney.com/api/data/v1/get"
    h = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
    out = []
    for label, flt in [("daily_2024-08-16", '(INTERVAL_TYPE="1")(TRADE_DATE=\'2024-08-16\')'),
                       ("daily_2023-06-01", '(INTERVAL_TYPE="1")(TRADE_DATE=\'2023-06-01\')'),
                       ("quarter_INTERVAL_TYPE=2", '(INTERVAL_TYPE="2")')]:
        try:
            r = requests.get(url, headers=h, timeout=30, params=dict(
                reportName="RPT_MUTUAL_STOCK_NORTHSTA", columns="ALL", filter=flt,
                pageNumber=1, pageSize=5, sortColumns="TRADE_DATE,SECURITY_CODE",
                sortTypes="-1,-1", source="WEB", client="WEB"))
            j = r.json(); res = j.get("result") or {}
            out.append(dict(probe=label, http=r.status_code, success=j.get("success"),
                            code=j.get("code"), message=j.get("message"),
                            rows_page=len(res.get("data") or []), count=res.get("count")))
        except Exception as e:  # noqa
            out.append(dict(probe=label, error=f"{type(e).__name__}: {str(e)[:200]}"))
    print("PROBE", json.dumps(out, ensure_ascii=False))
    return out

def load_north(path):
    import pandas as pd
    files = sorted(glob.glob(path)) or [path]
    df = pd.concat([pd.read_parquet(f) if f.endswith(".parquet") else pd.read_csv(f)
                    for f in files], ignore_index=True)
    cols = {c.lower(): c for c in df.columns}
    pick = lambda names: next((cols[n] for n in names if n in cols), None)
    dc = pick(["trade_date", "date"]); cc = pick(["security_code", "code"])
    hc = pick(["hold_shares", "hold_num", "share_hold_num", "holdstock_num", "holdstocknum"])
    if not all([dc, cc, hc]):
        print("NORTH_COLUMNS_UNMATCHED", list(df.columns)); sys.exit(2)
    df = df.rename(columns={dc: "date", cc: "code", hc: "hold"})
    df["date"] = df.date.astype(str).str[:10]
    df["code"] = df.code.astype(str).str.zfill(6)
    return df[["date", "code", "hold"]].drop_duplicates(["date", "code"])

def backtest(north_path):
    import pandas as pd
    d = np.load(CACHE); O, C = d["O"].astype(float), d["C"].astype(float)
    days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
    b = np.load(BS); isST = b["isST"].astype(bool)
    assert list(b["days"]) == days and list(b["syms"]) == syms
    T, N = C.shape; di = {x: i for i, x in enumerate(days)}; ci = {s[-6:]: i for i, s in enumerate(syms)}
    north = load_north(north_path)
    H = np.full((T, N), np.nan)
    for r in north.itertuples():
        if r.date in di and r.code in ci: H[di[r.date], ci[r.code]] = float(r.hold)
    print("NORTH_COVERAGE", json.dumps(dict(rows=int(len(north)),
          date_min=str(north.date.min()), date_max=str(north.date.max()),
          codes=int(north.code.nunique()),
          filled_cells=int(np.isfinite(H).sum()))))
    # 信号: T-4..T 共5日持股严格递增(需T-5作基期比较共6个观测? 口径:连续5日增加=
    # H[T]>H[T-1]>...>H[T-5]; 变体 streak=4 另报) 且 5日涨幅<3%
    trades = []
    for streak in [5, 4, 6]:
        inc = np.ones((T, N), bool)
        for k in range(streak):
            inc[streak:] &= H[streak-k:T-k] > H[streak-k-1:T-k-1]
        inc[:streak] = False
        ret5 = np.full((T, N), np.nan); ret5[5:] = C[5:]/C[:-5] - 1
        sig = inc & (ret5 < 0.03) & np.isfinite(ret5)
        for t, i in zip(*np.where(sig)):
            en = t + 1
            if en >= T or days[t] > "2024-08-16": continue  # 日频披露截止
            prev, o = C[en-1, i], O[en, i]
            if not np.isfinite(prev) or prev < 3 or isST[en, i] or not np.isfinite(o) or o <= 0: continue
            rec = dict(streak=streak, signal_date=days[t], entry_date=days[en], entry_idx=int(en),
                       stock_idx=int(i), code=syms[i][-6:], ret5=float(ret5[t, i]),
                       gap=float(o/prev-1), group="unbuyable" if o/prev-1 >= 0.095 else "buyable")
            for h in HOLDS:
                ex = en + h
                while ex < T and not (np.isfinite(C[ex, i]) and C[ex, i]/C[ex-1, i]-1 > -0.095): ex += 1
                rec[f"ret{h}"] = float(C[ex, i]/o-1) if ex < T else np.nan
            trades.append(rec)
    tr = pd.DataFrame(trades)
    tr.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "trades.csv"), index=False)
    buy = tr[(tr.streak == 5) & (tr.group == "buyable")].copy()
    buy["year"] = buy.entry_date.str[:4].astype(int)
    buy["week"] = pd.to_datetime(buy.entry_date).dt.strftime("%G-W%V")
    def stats(s):
        s = pd.Series(s).dropna()
        return dict(n=int(len(s)), mean=round(float(s.mean()), 4), median=round(float(s.median()), 4),
                    win=round(float((s > 0).mean()), 4)) if len(s) else dict(n=0)
    res = {"funnel": dict(signals_streak5=int((tr.streak == 5).sum()), buyable=int(len(buy))),
           "event": {}, "yearly": {}, "segments": {}}
    for h in HOLDS:
        col = f"ret{h}"
        res["event"][f"hold{h}"] = {f"cost{c}": stats(buy[col]-c) for c in COSTS}
        w = buy.assign(x=buy[col]-0.005).groupby("week").x.mean()
        res["event"][f"hold{h}"]["weekly_t_net05"] = round(float(w.mean()/(w.std(ddof=1)/np.sqrt(len(w)))), 3) if len(w) > 2 else None
        res["yearly"][f"hold{h}"] = {str(y): stats(g[col]-0.005) for y, g in buy.groupby("year")}
        res["segments"][f"hold{h}"] = {"2021-23": stats(buy[buy.year <= 2023][col]-0.005),
                                       "2024-08-16止": stats(buy[buy.year >= 2024][col]-0.005)}
        print(f"HOLD{h}", json.dumps(res["event"][f"hold{h}"], ensure_ascii=False))
    # 单票非重叠篮子30种子 + 同期随机对照(同入场日随机1只合格主板)
    def basket(pairs, cost, seed):
        rng = np.random.default_rng(seed); cap, free, eq = 1.0, -1, [1.0]
        by = {}
        for en, ex, r in pairs: by.setdefault(en, []).append((ex, r))
        for en in sorted(by):
            if en <= free: continue
            ex, r = by[en][rng.integers(len(by[en]))]
            cap *= (1 + r - cost); free = ex; eq.append(cap)
        eq = np.array(eq); dd = float((eq/np.maximum.accumulate(eq)-1).min())
        return cap, dd
    for h in HOLDS:
        pairs = [(int(r.entry_idx), int(r.entry_idx)+h, float(getattr(r, f"ret{h}")))
                 for r in buy.itertuples() if np.isfinite(getattr(r, f"ret{h}"))]
        for c in COSTS:
            finals = [basket(pairs, c, s) for s in range(30)]
            f = np.array([x[0] for x in finals])
            print(f"BASKET hold{h} cost{c} median={np.median(f):.4f} p10={np.quantile(f,.1):.4f} "
                  f"p90={np.quantile(f,.9):.4f} maxdd_median={np.median([x[1] for x in finals]):.4f}")
    print("RESULTS", json.dumps(res, ensure_ascii=False))
    return res

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--probe", action="store_true")
    ap.add_argument("--north", default=None); a = ap.parse_args()
    if a.north: backtest(a.north)
    else:
        probe()
        print("NO_NORTH_DATA: 无北向历史文件,回测未运行,全部数字未核实(见report.md卡点证据)")
