"""通达信分笔并发吞吐测试 + 竞价虚拟匹配价(buyorsell=8)起始日期探测。"""
import sys, time, threading, queue
sys.path.insert(0, "/workspace/work/ashare/r18w3_data")
from tdx_auction import day_trans, auction
from mootdx.quotes import Quotes
import pandas as pd

def first_page(c, code, d):
    """竞价只需当日最早一页：先试 start=2000（多数日<4000笔），不够再调整。"""
    for start in (2000, 0):
        df = c.transactions(symbol=code, date=d, start=start, offset=2000)
        if df is not None and len(df) and len(df) < 2000: return df  # 已到最早一页
        if df is not None and len(df) == 2000 and start == 2000:
            s = 4000
            while True:
                nxt = c.transactions(symbol=code, date=d, start=s, offset=2000)
                if nxt is None or len(nxt) == 0: return df
                df = nxt
                if len(nxt) < 2000: return nxt
                s += 2000
    return None

def mode_probe():
    c = Quotes.factory(market="std", timeout=15)
    for d in ["20210601", "20220104", "20230103", "20230601", "20240102", "20240603", "20250102", "20250603", "20251201"]:
        df = first_page(c, "600000", d)
        pre = df[df.time < "09:30"] if df is not None else None
        print(d, None if pre is None else (len(pre), pre.buyorsell.value_counts().to_dict()))

def mode_speed(nthreads, ndays):
    codes = ["600000", "600519", "000001", "000858", "601318", "002415", "600036", "000333"]
    days = pd.bdate_range("2023-01-03", periods=ndays).strftime("%Y%m%d").tolist()
    jobs = queue.Queue()
    for cd in codes:
        for d in days: jobs.put((cd, d))
    total = jobs.qsize(); out = []; lock = threading.Lock()
    def worker():
        c = Quotes.factory(market="std", timeout=15)
        while True:
            try: cd, d = jobs.get_nowait()
            except queue.Empty: return
            try:
                df = first_page(c, cd, d)
                r = auction(df) if df is not None and len(df) else None
            except Exception as e: r = f"ERR {e}"
            with lock: out.append((cd, d, r))
    t = time.time()
    ths = [threading.Thread(target=worker) for _ in range(nthreads)]
    [x.start() for x in ths]; [x.join() for x in ths]
    dt = time.time() - t
    ok = sum(1 for o in out if isinstance(o[2], dict) and o[2].get("auc_vol_lots"))
    print(f"threads={nthreads} stock-days={total} ok_with_auction={ok} time={dt:.1f}s rate={total/dt:.1f} stock-days/s")

if __name__ == "__main__":
    if sys.argv[1] == "probe": mode_probe()
    else: mode_speed(int(sys.argv[2]), int(sys.argv[3]))
