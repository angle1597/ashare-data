"""通达信行情服务器（TCP 7709，mootdx/tdxpy）历史分笔 → 提取 9:25 开盘集合竞价成交。
用法: python3 tdx_auction.py 600000 20210104 20241205 ...
输出每个日期：竞价价(=开盘价)、竞价量(手)、竞价额(元，估算=价*量*100)、当日分笔条数、耗时。
"""
import sys, time
from mootdx.quotes import Quotes

def day_trans(c, code, date):
    """分页拉全日分笔（服务器每页最多 2000 条，start 从最新往前数）。"""
    pages, start = [], 0
    while True:
        df = c.transactions(symbol=code, date=date, start=start, offset=2000)
        if df is None or len(df) == 0: break
        pages.append(df)
        if len(df) < 2000: break
        start += 2000
    if not pages: return None
    import pandas as pd
    return pd.concat(pages[::-1], ignore_index=True)

def auction(df):
    first = df.iloc[0]
    rows925 = df[df["time"] <= "09:25"]
    vol = int(rows925["vol"].sum()) if len(rows925) else None
    px = float(rows925["price"].iloc[-1]) if len(rows925) else None
    return dict(first_time=first["time"], auc_price=px, auc_vol_lots=vol,
                auc_amt_est=round(px * vol * 100) if px and vol else None, n_ticks=len(df))

if __name__ == "__main__":
    code, dates = sys.argv[1], sys.argv[2:]
    c = Quotes.factory(market="std", timeout=15)
    for d in dates:
        t = time.time()
        try:
            df = day_trans(c, code, d)
            if df is None: print(d, "EMPTY", f"{time.time()-t:.1f}s"); continue
            print(d, auction(df), f"{time.time()-t:.1f}s")
            if d == dates[0]:
                print(df.head(4).to_string())
        except Exception as e:
            print(d, "ERR", type(e).__name__, e)
