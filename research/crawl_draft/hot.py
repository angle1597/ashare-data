"""人气榜每日快照（只抓公开榜单，不登录）：东方财富人气榜前 100、同花顺热榜（日/小时）、雪球热股榜（游客 cookie）。
Release `hot`：hot_YYYY.parquet（source, list, rank, code, ...）。BACKFILL=1 另抓东财每只主板股近 1 年每日人气排名 → hothis_em.parquet。"""
import os, time, requests, threading, queue
import pandas as pd
from common import *

TAG = "hot"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
EM = {"appId": "appId01", "globalId": "786e4c21-70dc-435a-93bb-38", "marketType": ""}


def em_rank():
    rows = []
    for page in (1, 2):
        j = retry(lambda: requests.post("https://emappdata.eastmoney.com/stockrank/getAllCurrentList", json={**EM, "pageNo": page, "pageSize": 100}, timeout=20).json())
        for x in j.get("data") or []:
            rows.append(dict(source="em", list="popularity", rank=x.get("rk"), code=x["sc"][2:], rank_chg=x.get("rc"), extra=str(x.get("hisRc"))))
    return rows


def ths(period):
    j = retry(lambda: requests.get("https://dq.10jqka.com.cn/fuyao/hot_list_data/out/hot_list/v1/stock", headers=UA, timeout=20,
                                   params={"stock_type": "a", "type": period, "list_type": "normal"}).json())
    rows = []
    for x in (j.get("data") or {}).get("stock_list") or []:
        tag = x.get("tag") or {}
        rows.append(dict(source="ths", list=period, rank=x.get("order"), code=x.get("code"), name=x.get("name"), heat=x.get("rate"),
                         pct_chg=x.get("rise_and_fall"), rank_chg=x.get("hot_rank_chg"),
                         extra="|".join(tag.get("concept_tag") or []) + ";" + (tag.get("popularity_tag") or "")))
    return rows


def xueqiu():
    s = requests.Session(); s.headers.update(UA)
    s.get("https://xueqiu.com/", timeout=20)
    rows = []
    for typ, name in ((10, "hot_1h"), (20, "hot_24h")):
        j = s.get("https://stock.xueqiu.com/v5/stock/hot_stock/list.json", params={"size": 100, "_type": typ, "type": typ}, timeout=20).json()
        for i, x in enumerate((j.get("data") or {}).get("items") or []):
            sym = x.get("symbol") or ""
            rows.append(dict(source="xq", list=name, rank=i + 1, code=sym[2:], name=x.get("name"), heat=x.get("value"),
                             pct_chg=x.get("percent"), extra=sym))
    return rows


def em_hist(codes):
    q = queue.Queue(); [q.put(c) for c in codes]; out, lock = [], threading.Lock()
    def w():
        while True:
            try: c = q.get_nowait()
            except queue.Empty: return
            sc = ("SH" if c.startswith("6") else "SZ") + c
            try:
                j = retry(lambda: requests.post("https://emappdata.eastmoney.com/stockrank/getHisList", json={**EM, "srcSecurityCode": sc, "yearType": "5"}, timeout=20).json(), n=3)
                with lock: out.extend((x["calcTime"], c, x["rank"]) for x in j.get("data") or [])
            except Exception as e: print("hist fail", c, e, flush=True)
    ths_ = [threading.Thread(target=w) for _ in range(8)]; [t.start() for t in ths_]; [t.join() for t in ths_]
    return pd.DataFrame(out, columns=["date", "code", "rank"])


if __name__ == "__main__":
    d = target_date(); exit_if_not_trading(d)
    rows = []
    for name, fn in (("em", em_rank), ("ths_day", lambda: ths("day")), ("ths_hour", lambda: ths("hour")), ("xq", xueqiu)):
        try:
            r = fn(); rows += r; print(name, len(r), flush=True)
        except Exception as e:
            print(name, "FAIL", type(e).__name__, e, flush=True)
    df = pd.DataFrame(rows); df.insert(0, "date", d.isoformat())
    df["time"] = pd.Timestamp.now(tz="Asia/Shanghai").strftime("%H:%M")
    df["main_board"] = df.code.astype(str).map(is_main)
    out = [upsert(TAG, f"hot_{d.year}.parquet", df, ["date", "source", "list", "rank"])]
    if os.environ.get("BACKFILL") == "1":
        meta = fetch_asset("data-latest", "meta.csv")
        m = pd.read_csv(meta, dtype=str); codes = [c.split(".")[1] for c in m[m.status == "1"].code]
        h = em_hist(codes); print("em hist rows", len(h), flush=True)
        out.append(upsert(TAG, "hothis_em.parquet", h, ["date", "code"]))
    publish(TAG, out, "人气榜每日快照（东财/同花顺/雪球）")
