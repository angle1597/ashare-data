"""沪深股通（北向）个股持股（东方财富数据中心 RPT_MUTUAL_STOCK_NORTHSTA，INTERVAL_TYPE=1 当日）。
2024-08-19 起港交所不再每日披露北向持股，之后只有季度数据；本脚本每周取最新并可回填。Release `north`：north_YYYY.parquet。"""
import os, datetime as dt
import pandas as pd
from common import *
from emdc import dc_all

TAG = "north"

if __name__ == "__main__":
    if os.environ.get("START"):
        f = f"(INTERVAL_TYPE=\"1\")(TRADE_DATE>='{os.environ['START']}')(TRADE_DATE<='{os.environ.get('END') or today_cn()}')"
    else:
        f = f"(INTERVAL_TYPE=\"1\")(TRADE_DATE>='{target_date() - dt.timedelta(days=120)}')"
    df = dc_all("RPT_MUTUAL_STOCK_NORTHSTA", f, "TRADE_DATE,SECURITY_CODE", sort_type="-1,-1")
    print("rows", len(df), flush=True)
    if df.empty: raise SystemExit("no north rows")
    df = df[df.SECURITY_CODE.map(is_main)].copy(); df["TRADE_DATE"] = df.TRADE_DATE.str[:10]
    print("dates:", sorted(df.TRADE_DATE.unique())[-10:], flush=True)
    out = [upsert(TAG, f"north_{y}.parquet", g, ["TRADE_DATE", "SECURITY_CODE"]) for y, g in df.groupby(df.TRADE_DATE.str[:4])]
    publish(TAG, out, "主板沪深股通持股，按年")
