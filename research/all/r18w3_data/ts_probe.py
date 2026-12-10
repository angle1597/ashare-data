"""Tushare 接口权限探测。令牌由网络层注入（环境变量为代理哨兵值），本脚本不打印令牌。"""
import urllib.request, json, os, sys, time
TOK = os.environ.get("TUSHARE_TOKEN", "")
URL = os.environ.get("TS_URL", "https://api.tushare.pro")

def call(api, params, fields=""):
    body = json.dumps({"api_name": api, "token": TOK, "params": params, "fields": fields}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read())

TESTS = [
    ("trade_cal", {"exchange": "SSE", "start_date": "20241201", "end_date": "20241205"}),
    ("daily", {"ts_code": "600000.SH", "start_date": "20241201", "end_date": "20241205"}),
    ("stk_auction", {"ts_code": "600000.SH", "trade_date": "20241205"}),
    ("stk_auction_o", {"ts_code": "600000.SH", "trade_date": "20241205"}),
    ("stk_auction_c", {"ts_code": "600000.SH", "trade_date": "20241205"}),
    ("stk_mins", {"ts_code": "600000.SH", "freq": "1min", "start_date": "2024-12-05 09:00:00", "end_date": "2024-12-05 10:00:00"}),
    ("user", {}),
]
if __name__ == "__main__":
    for api, p in TESTS:
        t = time.time()
        try:
            r = call(api, p); d = r.get("data") or {}
            print(api, r.get("code"), r.get("msg"), d.get("fields"), (d.get("items") or [])[:2], f"{time.time()-t:.1f}s")
        except Exception as e:
            print(api, "ERR", e)
