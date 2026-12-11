#!/usr/bin/env python3
"""HELPER_TODO #5: 龙虎榜/北向/融资融券/股东户数 2021-01-01 至今全量回填（主板）。

源: 东方财富 datacenter-web (与 research/crawl_draft/{lhb,north,margin,holders}.py 同报表,
含 lane-A 已修 sort_type bug 的修法)。改进: 主板 TRADE_MARKET_CODE 服务端 IN 过滤
(margin/lhb明细/holders; 席位表无该列, 客户端按代码前缀过滤), 10 并发分页,
按月分片 checkpoint (已存在跳过, 可断点续跑), 每片核对服务端 count vs 实抓行数。
403/429 立即停并记录, 不绕过。北向只探 1 次: 服务端"服务器繁忙"则记录缺口不重试风暴。

用法: python3 backfill.py [--sources holders,lhb,seat,margin,north] [--end 2026-12-11]
产物: data/chunks/*.parquet (分片), data/*.parquet (按年合并), stats.json, 打印漏斗。
"""
import argparse, concurrent.futures as cf, datetime as dt, json, os, sys, time
import pandas as pd
import requests

H = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
URL = "https://datacenter-web.eastmoney.com/api/data/v1/get"
MAIN = ("600", "601", "603", "605", "000", "001", "002", "003")
# 上交所主板/深交所主板/上交所风险警示板/深交所风险警示板 (2026-12-09/10 实测枚举;
# 风险警示板含主板 ST, 保留以便 point-in-time isST 过滤, 不在此删历史)
MKTS = '("069001001001","069001002001","069001001003","069001002005")'
START = "2021-01-01"
ROOT = os.path.dirname(os.path.abspath(__file__))
CHUNK = os.path.join(ROOT, "data", "chunks")
os.makedirs(CHUNK, exist_ok=True)
STATS = {"started": dt.datetime.now().isoformat(timespec="seconds"), "chunks": [], "gaps": []}


class Blocked(Exception):
    pass


def fetch_page(report, flt, sort, stype, cols, page):
    for attempt in range(3):
        try:
            r = requests.get(URL, headers=H, timeout=30, params=dict(
                reportName=report, columns=cols, filter=flt, pageNumber=page,
                pageSize=500, sortColumns=sort, sortTypes=stype,
                source="WEB", client="WEB"))
            if r.status_code in (403, 429):
                raise Blocked(f"HTTP {r.status_code} {report} p{page}")
            j = r.json()
            if j.get("success"):
                return j
            msg = j.get("message") or ""
            if "没有数据" in msg or j.get("code") == 9201:
                return {"result": {"data": [], "pages": 0, "count": 0}}
            raise RuntimeError(f"{report} p{page}: {msg}")
        except Blocked:
            raise
        except Exception as e:
            if attempt == 2:
                raise
            print(f"  retry {report} p{page}: {type(e).__name__} {e}", flush=True)
            time.sleep(5 * (attempt + 1))


def fetch_all(report, flt, sort, stype, cols="ALL", workers=10):
    """分页全抓; 返回 (df, server_count)。"""
    j1 = fetch_page(report, flt, sort, stype, cols, 1)
    res = j1.get("result") or {}
    pages, count = res.get("pages") or 0, res.get("count") or 0
    rows = list(res.get("data") or [])
    if pages > 1:
        with cf.ThreadPoolExecutor(workers) as ex:
            for j in ex.map(lambda p: fetch_page(report, flt, sort, stype, cols, p),
                            range(2, pages + 1)):
                rows += (j.get("result") or {}).get("data") or []
    return pd.DataFrame(rows), count


def months(s, e):
    cur = dt.date.fromisoformat(s)
    while cur <= e:
        nxt = (cur.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
        yield cur, min(nxt, e)
        cur = nxt + dt.timedelta(days=1)


def run_chunk(name, report, flt, sort, stype, cols, code_col, server_main=True):
    """抓一片并存 parquet; 已存在则读回。打印漏斗: 服务端count/实抓/主板/去重后由合并步报。"""
    path = os.path.join(CHUNK, name + ".parquet")
    if os.path.exists(path):
        df = pd.read_parquet(path)
        print(f"{name}: checkpoint {len(df)} rows", flush=True)
        STATS["chunks"].append({"chunk": name, "rows": len(df), "checkpoint": True})
        return df
    t = time.time()
    df, count = fetch_all(report, flt, sort, stype, cols)
    raw = len(df)
    if not df.empty and not server_main:
        df = df[df[code_col].map(lambda c: str(c).zfill(6)[:3] in MAIN)].copy()
    # object 列统一转 string 防 parquet 混杂类型 (同 crawl/common 回退口径)
    for c in df.columns:
        if df[c].dtype == object:
            df[c] = df[c].map(lambda v: None if v is None else str(v))
    df.to_parquet(path, index=False, compression="zstd")
    print(f"{name}: server_count={count} fetched={raw} main_kept={len(df)} "
          f"{time.time()-t:.0f}s", flush=True)
    STATS["chunks"].append({"chunk": name, "server_count": count, "fetched": raw,
                             "main_kept": len(df), "sec": round(time.time() - t)})
    if raw != count:
        STATS["gaps"].append(f"{name}: fetched {raw} != server_count {count}")
    return df


def merge_yearly(tag, parts, date_col, dedup_keys, sort_cols):
    df = pd.concat([p for p in parts if not p.empty], ignore_index=True)
    before = len(df)
    # dedup_keys=None: 只删整行完全重复。席位表必须如此: "机构专用"(代码0) 同日同股
    # 可有多家机构多行、金额不同, 按席位键去重会误删真实行 (实测误删 42102 行)。
    df = df.drop_duplicates(dedup_keys, keep="last").sort_values(sort_cols).reset_index(drop=True)
    print(f"{tag}: merged {before} -> dedup {len(df)} (dup {before-len(df)})", flush=True)
    info = {"rows": len(df), "dup_removed": before - len(df),
            "date_min": str(df[date_col].min())[:10], "date_max": str(df[date_col].max())[:10],
            "distinct_dates": int(df[date_col].astype(str).str[:10].nunique()),
            "files": {}}
    for y, g in df.groupby(df[date_col].astype(str).str[:4]):
        p = os.path.join(ROOT, "data", f"{tag}_{y}.parquet")
        g.to_parquet(p, index=False, compression="zstd")
        info["files"][os.path.basename(p)] = {"rows": len(g), "bytes": os.path.getsize(p)}
        print(f"  {tag}_{y}.parquet {len(g)} rows {os.path.getsize(p)/1e6:.1f}MB", flush=True)
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", default="holders,lhb,seat,margin,north")
    ap.add_argument("--end", default="2026-12-11")
    a = ap.parse_args()
    src = a.sources.split(",")
    end = dt.date.fromisoformat(a.end)
    out = {}

    if "holders" in src:  # 股东户数: 披露日>=2021-01-01 (point-in-time 可用口径)
        parts = []
        for y in range(2021, end.year + 1):
            s, e = f"{y}-01-01", min(f"{y}-12-31", a.end)
            parts.append(run_chunk(
                f"holders_{y}", "RPT_HOLDERNUM_DET",
                f"(HOLD_NOTICE_DATE>='{s}')(HOLD_NOTICE_DATE<='{e}')"
                f"(TRADE_MARKET_CODE in {MKTS})",
                "HOLD_NOTICE_DATE,SECURITY_CODE,END_DATE", "1,1,1", "ALL", "SECURITY_CODE"))
        out["holders"] = merge_yearly("holdernum", parts, "HOLD_NOTICE_DATE",
                                      ["SECURITY_CODE", "END_DATE"],
                                      ["HOLD_NOTICE_DATE", "SECURITY_CODE"])
    if "lhb" in src:  # 龙虎榜明细; 剔 D1..D30 未来收益列(前视) 与席位汇总列保留
        cols = ("TRADE_DATE,SECURITY_CODE,SECUCODE,SECURITY_NAME_ABBR,EXPLANATION,EXPLAIN,"
                "CHANGE_TYPE,CLOSE_PRICE,CHANGE_RATE,TURNOVERRATE,BILLBOARD_BUY_AMT,"
                "BILLBOARD_SELL_AMT,BILLBOARD_NET_AMT,BILLBOARD_DEAL_AMT,DEAL_NET_RATIO,"
                "DEAL_AMOUNT_RATIO,ACCUM_AMOUNT,FREE_MARKET_CAP,BUY_RATIO,SELL_RATIO,"
                "SUM_BUY_AMT,SUM_SELL_AMT,NET_BS_AMT,TRADE_ID,TRADE_MARKET_CODE")
        parts = [run_chunk(f"lhb_{s:%Y%m}", "RPT_DAILYBILLBOARD_DETAILSNEW",
                           f"(TRADE_DATE>='{s}')(TRADE_DATE<='{e}')"
                           f"(TRADE_MARKET_CODE in {MKTS})",
                           "TRADE_DATE,SECURITY_CODE,TRADE_ID", "1,1,1", cols, "SECURITY_CODE")
                 for s, e in months(START, end)]
        out["lhb"] = merge_yearly("lhb", parts, "TRADE_DATE",
                                  ["TRADE_DATE", "SECURITY_CODE", "EXPLANATION"],
                                  ["TRADE_DATE", "SECURITY_CODE"])
    if "seat" in src:  # 席位 buy/sell; 无市场列, 全市场抓后按前缀滤主板
        cols = ("SECURITY_CODE,SECUCODE,TRADE_DATE,OPERATEDEPT_CODE,OPERATEDEPT_NAME,"
                "EXPLANATION,CHANGE_RATE,CLOSE_PRICE,ACCUM_AMOUNT,ACCUM_VOLUME,"
                "BUY,SELL,NET,TRADE_ID")
        parts = []
        for s, e in months(START, end):
            for side, rep in (("buy", "RPT_BILLBOARD_DAILYDETAILSBUY"),
                              ("sell", "RPT_BILLBOARD_DAILYDETAILSSELL")):
                df = run_chunk(f"lhbseat_{side}_{s:%Y%m}", rep,
                               f"(TRADE_DATE>='{s}')(TRADE_DATE<='{e}')",
                               "TRADE_DATE,SECURITY_CODE,TRADE_ID,OPERATEDEPT_CODE",
                               "1,1,1,1", cols, "SECURITY_CODE", server_main=False)
                if not df.empty:
                    df = df.copy(); df["side"] = side
                parts.append(df)
        out["lhbseat"] = merge_yearly(
            "lhbseat", parts, "TRADE_DATE", None,
            ["TRADE_DATE", "SECURITY_CODE", "side"])
    if "margin" in src:  # 融资融券; 剔 3/5/10 日滚动衍生列(可由日频重算)
        cols = ("DATE,SCODE,SECNAME,SECUCODE,RZYE,RQYL,RZRQYE,RQYE,RQMCL,RZRQYECZ,"
                "RZMRE,RZCHE,RZJME,RZYEZB,SPJ,ZDF,TRADE_MARKET_CODE")
        parts = [run_chunk(f"margin_{s:%Y%m}", "RPTA_WEB_RZRQ_GGMX",
                           f"(DATE>='{s}')(DATE<='{e}')(TRADE_MARKET_CODE in {MKTS})",
                           "DATE,SCODE", "1,1", cols, "SCODE")
                 for s, e in months(START, end)]
        out["margin"] = merge_yearly("margin", parts, "DATE", ["DATE", "SCODE"],
                                     ["DATE", "SCODE"])
    if "north" in src:  # 北向: 只探 1 次
        try:
            j = fetch_page("RPT_MUTUAL_STOCK_NORTHSTA",
                           '(INTERVAL_TYPE="1")(TRADE_DATE>=\'2026-01-01\')',
                           "TRADE_DATE,SECURITY_CODE", "-1,-1", "ALL", 1)
            res = j.get("result") or {}
            out["north"] = {"probe_count": res.get("count"), "probe_rows": len(res.get("data") or [])}
            print("north probe:", out["north"], flush=True)
        except Exception as ex:
            out["north"] = {"blocked": str(ex)}
            STATS["gaps"].append(f"north: {ex}")
            print("north blocked:", ex, flush=True)

    STATS["sources"] = out
    STATS["finished"] = dt.datetime.now().isoformat(timespec="seconds")
    with open(os.path.join(ROOT, "stats.json"), "w") as f:
        json.dump(STATS, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("gaps:", STATS["gaps"])


if __name__ == "__main__":
    try:
        main()
    except Blocked as e:
        print("BLOCKED stop:", e, flush=True)
        STATS["gaps"].append(str(e))
        with open(os.path.join(ROOT, "stats.json"), "w") as f:
            json.dump(STATS, f, ensure_ascii=False, indent=1)
        sys.exit(2)
