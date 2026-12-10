"""融资融券个股明细（东方财富数据中心 RPTA_WEB_RZRQ_GGMX，交易所 T+1 早上发布）。主板。
Release `margin`：margin_YYYY.parquet。日常：DATE(默认今天)往前 7 天全部重抓（补 T+1 与周一补周五）。回填：START/END。"""
import os, datetime as dt
import pandas as pd
from common import *
from emdc import dc_all

TAG = "margin"

if __name__ == "__main__":
    if os.environ.get("START"):
        s, e = dt.date.fromisoformat(os.environ["START"]), dt.date.fromisoformat(os.environ.get("END") or str(today_cn()))
    else:
        e = target_date(); s = e - dt.timedelta(days=7)
    parts, day = [], s
    while day <= e:
        if day.weekday() < 5:
            df = dc_all("RPTA_WEB_RZRQ_GGMX", f"(DATE='{day}')", "SCODE", "1")
            if not df.empty:
                df = df[df.SCODE.map(is_main)].copy(); df["DATE"] = df.DATE.str[:10]; parts.append(df)
            print(day, len(df), flush=True)
        day += dt.timedelta(days=1)
    if not parts: raise SystemExit("no margin rows")
    df = pd.concat(parts, ignore_index=True)
    out = [upsert(TAG, f"margin_{y}.parquet", g, ["DATE", "SCODE"]) for y, g in df.groupby(df.DATE.str[:4])]
    publish(TAG, out, "主板融资融券个股明细，按年")
