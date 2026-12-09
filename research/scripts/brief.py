#!/usr/bin/env python3
"""Collect A-share market data for the brief. Prints JSON to stdout.
Sources: Sina quotes (hq.sinajs.cn), CLS telegraph news (akshare), limit-up pool (akshare/eastmoney, may be rate-limited)."""
import json, subprocess, sys, datetime
out = {"generated_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat()}

def sina(codes):
    import urllib.request
    req = urllib.request.Request("https://hq.sinajs.cn/list=" + ",".join(codes), headers={"Referer": "https://finance.sina.com.cn"})
    txt = urllib.request.urlopen(req, timeout=15).read().decode("gbk", "ignore")
    res = {}
    for line in txt.strip().splitlines():
        k = line.split("=")[0].replace("var hq_str_", "")
        f = line.split('"')[1].split(",")
        if len(f) > 5 and f[2] not in ("", "0"):
            prev, now = float(f[2]), float(f[3])
            res[k] = {"name": f[0], "price": now, "prev_close": prev, "pct": round((now / prev - 1) * 100, 2) if prev else None, "date": f[30] if len(f) > 31 else "", "time": f[31] if len(f) > 31 else ""}
    return res

def tencent(codes):
    import urllib.request
    txt = urllib.request.urlopen("https://qt.gtimg.cn/q=" + ",".join(codes), timeout=15).read().decode("gbk", "ignore")
    res = {}
    for line in txt.strip().split(";"):
        f = line.split("~")
        if len(f) > 32 and f[3] not in ("", "0"):
            k = line.split("=")[0].strip().replace("v_", "")
            res[k] = {"name": f[1], "price": float(f[3]), "prev_close": float(f[4]), "pct": float(f[32]), "date": f[30][:8], "time": f[30][8:]}
    return res

IDX = ["sh000001", "sz399001", "sz399006", "sh000688", "sh000300"]
try:
    out["indices"] = sina(IDX)
    if not out["indices"]: raise ValueError("sina empty")
except Exception as e:
    try:
        out["indices"] = tencent(IDX); out["indices_source"] = "tencent (sina failed: %s)" % str(e)[:80]
    except Exception as e2:
        out["indices_error"] = str(e2)[:200]

try:
    import akshare as ak
    df = ak.stock_news_global_cls()
    out["cls_news"] = df.head(30).astype(str).to_dict("records")
except Exception as e:
    out["cls_news_error"] = str(e)[:200]

try:
    import akshare as ak
    d = datetime.date.today()
    for i in range(7):
        day = (d - datetime.timedelta(days=i)).strftime("%Y%m%d")
        try:
            df = ak.stock_zt_pool_em(date=day)
            if len(df):
                cols = [c for c in ["代码", "名称", "涨跌幅", "最新价", "成交额", "换手率", "封板资金", "连板数", "所属行业"] if c in df.columns]
                out["limit_up_date"] = day
                out["limit_up_count"] = len(df)
                out["limit_up_top"] = df.sort_values("连板数", ascending=False).head(25)[cols].astype(str).to_dict("records")
                out["hot_industries"] = df["所属行业"].value_counts().head(10).to_dict()
                break
        except Exception:
            continue
except Exception as e:
    out["limit_up_error"] = str(e)[:200]

print(json.dumps(out, ensure_ascii=False, indent=1))
