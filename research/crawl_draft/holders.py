"""每周：股东户数（RPT_HOLDERNUM_DET）、业绩预告（RPT_PUBLIC_OP_NEWPREDICT）、业绩快报（RPT_FCI_PERFORMANCEE），东方财富数据中心。
主板。默认取最近 SINCE_DAYS(默认 120) 天更新的记录并累积；FULL=1 抓全部历史。Release `holders`：holdernum.parquet、forecast.parquet、express.parquet。"""
import os, datetime as dt
import pandas as pd
from common import *
from emdc import dc_all

TAG = "holders"
SPEC = [("holdernum.parquet", "RPT_HOLDERNUM_DET", "HOLD_NOTICE_DATE", ["SECURITY_CODE", "END_DATE"]),
        ("forecast.parquet", "RPT_PUBLIC_OP_NEWPREDICT", "NOTICE_DATE", ["SECURITY_CODE", "NOTICE_DATE", "REPORT_DATE", "PREDICT_FINANCE_CODE"]),
        ("express.parquet", "RPT_FCI_PERFORMANCEE", "UPDATE_DATE", ["SECURITY_CODE", "REPORT_DATE", "UPDATE_DATE"])]

if __name__ == "__main__":
    full = os.environ.get("FULL") == "1"
    since = target_date() - dt.timedelta(days=int(os.environ.get("SINCE_DAYS", "120")))
    out = []
    for name, rep, dcol, keys in SPEC:
        f = "" if full else f"({dcol}>='{since}')"
        df = dc_all(rep, f, dcol)
        print(name, "raw rows", len(df), flush=True)
        if df.empty: continue
        df = df[df.SECURITY_CODE.map(is_main)].copy()
        for c in df.columns:
            if c.endswith("_DATE") and df[c].dtype == object: df[c] = df[c].astype(str).str[:10]
        df = df.astype({c: "string" for c in df.columns if df[c].dtype == object})
        out.append(upsert(TAG, name, df, [k for k in keys if k in df.columns]))
    publish(TAG, out, "主板股东户数/业绩预告/业绩快报")
