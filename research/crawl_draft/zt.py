"""涨停池/炸板池/跌停池（东方财富 push2ex，保留约 1 个月历史）：主板，按年累积到 Release `ztpool` 的 zt_YYYY.parquet。
首跑（Release 上无文件）或 BACKFILL=1 时回抓最近 40 个自然日。"""
import os, datetime as dt, requests, time
import pandas as pd
from common import *

TAG = "ztpool"
H = {"User-Agent": "Mozilla/5.0", "Referer": "https://quote.eastmoney.com/"}
POOLS = {"zt": ("getTopicZTPool", "fbt:asc"), "zb": ("getTopicZBPool", "fbt:asc"), "dt": ("getTopicDTPool", "fund:asc")}


def pool(kind, day):
    ep, sort = POOLS[kind]
    def get():
        r = requests.get(f"https://push2ex.eastmoney.com/{ep}", headers=H, timeout=20,
                         params=dict(ut="7eea3edcaed734bea9cbfc24409ed989", dpt="wz.ztzt", Pageindex=0, pagesize=10000,
                                     sort=sort, date=day.strftime("%Y%m%d")))
        return r.json()
    j = retry(get)
    lst = ((j.get("data") or {}).get("pool")) or []
    df = pd.DataFrame(lst)
    if df.empty: return df
    df = df[df.c.map(is_main)].copy()
    if "zttj" in df:
        df["zttj_days"] = df.zttj.map(lambda x: (x or {}).get("days")); df["zttj_ct"] = df.zttj.map(lambda x: (x or {}).get("ct"))
        df = df.drop(columns="zttj")
    for c in ("p", "ztp"):
        if c in df: df[c] = df[c] / 1000
    df.insert(0, "pool", kind); df.insert(0, "date", day.isoformat())
    return df


RENAME = dict(c="code", n="name", m="market", p="price", zdp="pct_chg", amount="amount", ltsz="float_mv", tshare="total_mv",
              hs="turnover", lbc="limit_times", fbt="first_seal_time", lbt="last_seal_time", fund="seal_fund",
              zbc="open_times", hybk="industry", ztp="limit_price", zf="amplitude", zs="speed", days="dt_days",
              oc="dt_open_times", pe="pe")

if __name__ == "__main__":
    d = target_date(); exit_if_not_trading(d)
    have = fetch_asset(TAG, f"zt_{d.year}.parquet")
    days = [d]
    if os.environ.get("BACKFILL") == "1" or not have:
        days = [d - dt.timedelta(days=i) for i in range(40, -1, -1)]
    parts = []
    for day in days:
        if day.weekday() >= 5: continue
        got = [pool(k, day) for k in POOLS]
        n = {k: len(g) for k, g in zip(POOLS, got)}; print(day, n, flush=True)
        parts += [g for g in got if not g.empty]; time.sleep(0.3)
    if not parts: raise SystemExit("all pools empty")
    df = pd.concat(parts, ignore_index=True).rename(columns=RENAME)
    out = []
    for y, g in df.groupby(df.date.str[:4]):
        out.append(upsert(TAG, f"zt_{y}.parquet", g, ["date", "pool", "code"]))
    publish(TAG, out, "主板涨停池/炸板池/跌停池，按年")
