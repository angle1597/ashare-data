"""龙虎榜（东方财富数据中心）：每日上榜明细(上榜原因/买卖额/净额) + 买入前五、卖出前五席位与金额。主板。
Release `lhb`：lhb_YYYY.parquet（个股-原因一行）、lhbseat_YYYY.parquet（席位一行，side=buy/sell）。
日常：DATE 当天（默认今天）。回填：START/END。"""
import os, datetime as dt
import pandas as pd
from common import *
from emdc import dc_all

TAG = "lhb"


def fetch(s, e):
    f = f"(TRADE_DATE>='{s}')(TRADE_DATE<='{e}')"
    a = dc_all("RPT_DAILYBILLBOARD_DETAILSNEW", f, "TRADE_DATE,SECURITY_CODE", sort_type="-1,-1")
    b = dc_all("RPT_BILLBOARD_DAILYDETAILSBUY", f, "TRADE_DATE,SECURITY_CODE", sort_type="-1,-1"); b["side"] = "buy"
    c = dc_all("RPT_BILLBOARD_DAILYDETAILSSELL", f, "TRADE_DATE,SECURITY_CODE", sort_type="-1,-1"); c["side"] = "sell"
    seat = pd.concat([b, c], ignore_index=True)
    out = []
    for df in (a, seat):
        if df.empty: out.append(df); continue
        df = df[df.SECURITY_CODE.map(is_main)].copy()
        df["TRADE_DATE"] = df.TRADE_DATE.str[:10]
        out.append(df)
    return out


if __name__ == "__main__":
    if os.environ.get("START"):
        s, e = dt.date.fromisoformat(os.environ["START"]), dt.date.fromisoformat(os.environ.get("END") or str(today_cn()))
    else:
        d = target_date(); exit_if_not_trading(d); s = e = d
    A, S = [], []
    cur = s
    while cur <= e:
        nxt = min(e, cur + dt.timedelta(days=30))
        a, sb = fetch(cur, nxt); A.append(a); S.append(sb)
        print(cur, nxt, len(a), len(sb), flush=True); cur = nxt + dt.timedelta(days=1)
    a = pd.concat(A, ignore_index=True); sb = pd.concat(S, ignore_index=True)
    if a.empty: raise SystemExit("龙虎榜无数据（可能尚未发布）")
    out = []
    for y, g in a.groupby(a.TRADE_DATE.str[:4]):
        out.append(upsert(TAG, f"lhb_{y}.parquet", g, ["TRADE_DATE", "SECURITY_CODE", "EXPLANATION"]))
    if not sb.empty:
        for y, g in sb.groupby(sb.TRADE_DATE.str[:4]):
            out.append(upsert(TAG, f"lhbseat_{y}.parquet", g, ["TRADE_DATE", "SECURITY_CODE", "EXPLANATION", "side", "OPERATEDEPT_CODE", "OPERATEDEPT_NAME"]))
    publish(TAG, out, "主板龙虎榜明细与买卖前五席位，按年")
