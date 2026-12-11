#!/usr/bin/env python3
"""HELPER_TODO #51 北向持股 + 冷门池交叉.

状态(2026-12-11): 北向个股持股历史 0 行(第5/17项已查), 本脚本默认:
 1) 单次探活东财 RPT_MUTUAL_STOCK_NORTHSTA 日频末日(2024-08-16)与季度
    (INTERVAL_TYPE=2)各1次, 无重试、不绕限流, 403/429/繁忙即停记;
 2) 本地 north 文件清点;
 3) 冷门池D(同62定稿: r20前40% & amt20最低20% & off60最深20%, v2主板
    含退市 PIT剔ST 价>=3 上市>=120日)漏斗: 日频披露时代(<=2024-08-16)
    vs 季度时代候选-日/代码数, 及各季末冷门候选数(季度快照交叉的
    分母, 快照到位即可算覆盖率)。
不编造交叉收益。数据到位后 --north <parquet/csv> 做事件层交叉:
 北向持股股数20交易日增减(信号T只用<=T-1披露, 即H[T-1] vs H[T-21])
 分组冷门候选的T+1收盘买持10日净收益(扣0.5%)与按周t; 字段别名同17项,
 列名不匹配打印实际列名退出。季度快照版须另带披露日字段才可PIT,
 只有季末日期时可用日未核实, 不得冒充日频/不得假设季末即知。
机制假设(未验证): 冷门深跌股若北向逆势增持, 或为外资分批建仓吸收卖压,
修复弹性更大; 反面: 北向多被动/指数流, 且冷门小票北向持仓占比极低、
增减多为噪声, 覆盖率本身可能先证伪可交易性。
复跑: python3 research/helper/51_north_cold/run.py
数据到位: python3 research/helper/51_north_cold/run.py --north north.parquet
"""
import argparse, glob, json, os, sys
import numpy as np

W = os.path.expanduser("~/workspace/18w-work")

def probe():
    import requests
    url = "https://datacenter-web.eastmoney.com/api/data/v1/get"
    h = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
    out = []
    for label, flt in [("daily_2024-08-16", '(INTERVAL_TYPE="1")(TRADE_DATE=\'2024-08-16\')'),
                       ("quarter_INTERVAL_TYPE=2", '(INTERVAL_TYPE="2")')]:
        try:
            r = requests.get(url, headers=h, timeout=30, params=dict(
                reportName="RPT_MUTUAL_STOCK_NORTHSTA", columns="ALL", filter=flt,
                pageNumber=1, pageSize=5, sortColumns="TRADE_DATE,SECURITY_CODE",
                sortTypes="-1,-1", source="WEB", client="WEB"))
            if r.status_code in (403, 429):
                out.append(dict(probe=label, http=r.status_code, stop="403/429停, 不重试不绕"))
                print("PROBE", json.dumps(out, ensure_ascii=False)); return out
            j = r.json(); res = j.get("result") or {}
            out.append(dict(probe=label, http=r.status_code, success=j.get("success"),
                            code=j.get("code"), message=j.get("message"),
                            rows_page=len(res.get("data") or []), count=res.get("count")))
        except Exception as e:  # noqa
            out.append(dict(probe=label, error=f"{type(e).__name__}: {str(e)[:200]}"))
    print("PROBE", json.dumps(out, ensure_ascii=False))
    return out

def cold_panel():
    d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
    O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
    days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
    T, N = C.shape
    bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
    ISST = bs["isST"].astype(bool)
    assert list(bs["days"]) == days and list(bs["syms"]) == syms
    main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
    traded = np.isfinite(C) & (np.nan_to_num(V) > 0); Cf = C.copy()
    for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
    R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
    bad = np.abs(R) > 0.25
    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
    bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
    r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
    from numpy.lib.stride_tricks import sliding_window_view as sw
    Hf = np.where(np.isfinite(H), H, Cf)
    hi60 = np.full_like(C, np.nan)
    with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
    off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
    elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
        & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
    def pct(x, el):
        P_ = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(el[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
        return P_
    cold = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
    return days, syms, cold, elig, traded, Cf, R, H, L

def funnel(days, syms, cold):
    T = len(days)
    s = days.index(next(x for x in days if x >= "2021-01-04"))
    e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
    cut = max(i for i, x in enumerate(days) if x <= "2024-08-16")  # 日频披露末日
    print(f"DATA v2 T={T} N={len(syms)} {days[0]}..{days[-1]} window {days[s]}..{days[e]}")
    for label, a, b in [("all_2021-01-04..2026-11-30", s, e),
                        ("daily_era_2021-01-04..2024-08-16", s, cut),
                        ("quarter_era_2024-08-19..2026-11-30", cut+1, e)]:
        cc = cold[a:b+1]
        print(f"FUNNEL {label}: cold_cand_days={int(cc.sum())} distinct_codes={len(np.unique(np.where(cc)[1]))} "
              f"per_day_med={np.median(cc.sum(1)):.0f} per_day_mean={cc.sum(1).mean():.2f} days={b-a+1}")
    # 各季末(季内最后交易日)冷门候选数 = 季度快照交叉分母
    import pandas as pd
    q = {}
    for t in range(s, e+1):
        key = f"{days[t][:4]}Q{(int(days[t][5:7])-1)//3+1}"
        q[key] = t  # 后写覆盖 -> 季内最后交易日
    rows = [(k, days[t], int(cold[t].sum())) for k, t in sorted(q.items())]
    print("QUARTER_END_COLD " + json.dumps(rows, ensure_ascii=False))
    qs = [r[2] for r in rows if r[1] > "2024-08-16"]
    if qs: print(f"QUARTER_ERA_SNAPSHOTS n_quarters={len(qs)} cold_per_snapshot_med={np.median(qs):.0f} "
                 f"min={min(qs)} max={max(qs)} total_cand_snapshots={sum(qs)}")
    return s, e, cut

def north_event(path, days, syms, cold, traded, Cf):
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
    df["date"] = df.date.astype(str).str[:10]; df["code"] = df.code.astype(str).str.zfill(6)
    df = df.drop_duplicates(["date", "code"])
    T, N = cold.shape; di = {x: i for i, x in enumerate(days)}; ci = {s[-6:]: i for i, s in enumerate(syms)}
    Hm = np.full((T, N), np.nan)
    for r in df.itertuples():
        if r.date in di and r.code in ci: Hm[di[r.date], ci[r.code]] = float(r.hold)
    print("NORTH_COVERAGE", json.dumps(dict(rows=int(len(df)), date_min=str(df.date.min()),
          date_max=str(df.date.max()), codes=int(df.code.nunique()),
          filled_cells=int(np.isfinite(Hm).sum()))))
    # 信号T: H[T-1] vs H[T-21] (披露滞后保守1日); 入场T+1收盘, 持10日收盘
    inc = np.full((T, N), np.nan)
    inc[21:] = np.sign(Hm[20:-1] - Hm[:-21]) if T > 21 else np.nan
    recs = []
    for t in range(21, T-11):
        if days[t] < "2021-01-04" or days[t] > "2026-11-30": continue
        idx = np.where(cold[t] & np.isfinite(inc[t]) & traded[t+1])[0]
        for i in idx:
            ex = t+11
            if not np.isfinite(Cf[ex, i]) or Cf[t+1, i] <= 0: continue
            recs.append((days[t], int(inc[t, i]), float(Cf[ex, i]/Cf[t+1, i]-1-0.005)))
    tr = pd.DataFrame(recs, columns=["date", "inc", "net10"])
    print(f"EVENT cold_with_north20d n={len(tr)}")
    for k, g in tr.groupby("inc"):
        wk = g.assign(week=pd.to_datetime(g.date).dt.strftime("%G-W%V")).groupby("week").net10.mean()
        tstat = float(wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk)))) if len(wk) > 2 else float("nan")
        print(f"EVENT inc={k} n={len(g)} weeks={len(wk)} net10_mean={g.net10.mean():.4f} "
              f"median={g.net10.median():.4f} win={(g.net10>0).mean():.4f} weekly_t={tstat:.3f}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--north", default=None)
    ap.add_argument("--no-probe", action="store_true"); a = ap.parse_args()
    if not a.no_probe: probe()
    local = sorted(glob.glob(os.path.expanduser("~/workspace/**/north*.parquet"), recursive=True)
                   + glob.glob(os.path.expanduser("~/workspace/**/north*.csv"), recursive=True))
    print(f"LOCAL_NORTH_FILES n={len(local)} {local}")
    days, syms, cold, elig, traded, Cf, R, H, L = cold_panel()
    funnel(days, syms, cold)
    if a.north: north_event(a.north, days, syms, cold, traded, Cf)
    else: print("NO_NORTH_DATA: 北向0行, 交叉回测未运行, 全部交叉数字未核实(见report.md卡点证据)")
