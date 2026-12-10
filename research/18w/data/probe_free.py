"""免费源连通性/字段/年限探测（600000 浦发）。用法: python3 probe_free.py <name>"""
import sys, time, json, urllib.request, traceback
OUT = "/workspace/work/ashare/r18w3_data/"
H = {"User-Agent": "Mozilla/5.0", "Referer": "https://finance.sina.com.cn"}

def get(url, headers=H, timeout=20):
    req = urllib.request.Request(url, headers=headers)
    return urllib.request.urlopen(req, timeout=timeout).read()

def t_sina():
    # 新浪 K 线：scale=1/5/15/30/60，datalen 上限约 1970 根
    res = {}
    for scale in (1, 5):
        u = f"https://quotes.sina.cn/cn/api/jsonp_v2.php/var%20_x=/CN_MarketDataService.getKLineData?symbol=sh600000&scale={scale}&ma=no&datalen=1970"
        t = time.time(); raw = get(u).decode("utf-8", "ignore")
        js = raw[raw.find("(") + 1: raw.rfind(")")]
        d = json.loads(js)
        res[scale] = dict(n=len(d), first=d[0], last=d[-1], sec=round(time.time() - t, 2))
        if scale == 5:
            open(OUT + "sample_sina_5min_600000.json", "w").write(json.dumps(d[-100:], ensure_ascii=False))
    print(json.dumps(res, ensure_ascii=False, indent=1))

def t_baostock():
    import baostock as bs
    print(bs.login().error_msg)
    for start, end in [("2021-01-04", "2021-01-08"), ("2024-12-02", "2024-12-06"), ("2026-12-01", "2026-12-10")]:
        t = time.time()
        rs = bs.query_history_k_data_plus("sh.600000", "date,time,code,open,high,low,close,volume,amount,adjustflag",
                                          start_date=start, end_date=end, frequency="5", adjustflag="3")
        rows = []
        while rs.error_code == "0" and rs.next(): rows.append(rs.get_row_data())
        print(start, rs.error_code, rs.error_msg, len(rows), rows[:2], rows[-1:] if rows else None, f"{time.time()-t:.2f}s")
        if start.startswith("2021") and rows:
            open(OUT + "sample_baostock_5min_600000_202101.json", "w").write(json.dumps(rows, ensure_ascii=False))
    rs = bs.query_history_k_data_plus("sh.600000", "date,time,open,close,volume", start_date="2024-12-02", end_date="2024-12-02", frequency="1")
    print("1min:", rs.error_code, rs.error_msg)
    bs.logout()

def t_tdx():
    from mootdx.quotes import Quotes
    c = Quotes.factory(market="std", timeout=10)
    t = time.time()
    df = c.bars(symbol="600000", frequency=8, offset=800)  # 8=1min
    print("1min bars", len(df), df.index.min() if len(df) else None, df.index.max() if len(df) else None, f"{time.time()-t:.1f}s")
    print(df.head(3).to_string() if len(df) else "")
    df5 = c.bars(symbol="600000", frequency=0, start=0, offset=800)  # 0=5min
    print("5min bars", len(df5), df5.index.min() if len(df5) else None)
    # 历史分时（每日 240 点 price/vol），测试 2021 年
    for d in ("20210104", "20241205"):
        try:
            m = c.minutes(symbol="600000", date=d)
            print("hist minutes", d, len(m), m.head(2).to_string() if len(m) else "")
        except Exception as e: print("hist minutes", d, "ERR", e)
    # 历史逐笔成交（含 09:25 竞价成交那一笔）
    for d in ("20210104", "20241205"):
        try:
            tr = c.transactions(symbol="600000", date=d, start=0, offset=2000) if hasattr(c, "transactions") else None
            if tr is not None and len(tr):
                print("hist trans", d, len(tr), tr.head(3).to_string())
            else: print("hist trans", d, "empty")
        except Exception as e: print("hist trans", d, "ERR", e)

def t_ak():
    import akshare as ak
    for fn, kw in [("stock_zh_a_hist_pre_min_em", dict(symbol="600000", start_time="09:00:00", end_time="09:40:00")),
                   ("stock_zh_a_hist_min_em", dict(symbol="600000", start_date="2024-12-02 09:30:00", end_date="2024-12-06 15:00:00", period="5", adjust="")),
                   ("stock_zh_a_minute", dict(symbol="sh600000", period="1", adjust="")),
                   ("stock_intraday_em", dict(symbol="600000")),
                   ("stock_intraday_sina", dict(symbol="sh600000", date="20261210")),
                   ("stock_zh_a_tick_tx_js", dict(symbol="sh600000"))]:
        t = time.time()
        try:
            df = getattr(ak, fn)(**kw)
            print(fn, "OK", len(df), list(df.columns), "\n", df.head(3).to_string(), f"{time.time()-t:.1f}s")
        except Exception as e:
            print(fn, "FAIL", type(e).__name__, str(e)[:150], f"{time.time()-t:.1f}s")

if __name__ == "__main__":
    {"sina": t_sina, "baostock": t_baostock, "tdx": t_tdx, "ak": t_ak}[sys.argv[1]]()
