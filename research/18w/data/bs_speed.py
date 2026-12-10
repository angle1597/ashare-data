"""baostock 5 分钟线吞吐测试：N 个进程并行，各取 1 只股票 2026-08-07~2026-12-10。"""
import sys, time
from multiprocessing import Pool

def one(code):
    import baostock as bs
    bs.login()
    t = time.time()
    rs = bs.query_history_k_data_plus(code, "date,time,open,high,low,close,volume,amount",
                                      start_date="2026-08-07", end_date="2026-12-10", frequency="5", adjustflag="3")
    n = 0
    while rs.error_code == "0" and rs.next(): rs.get_row_data(); n += 1
    bs.logout()
    return code, n, round(time.time() - t, 1)

if __name__ == "__main__":
    codes = ["sh.600036", "sh.600519", "sz.000002", "sz.000333", "sh.601166", "sz.002142", "sh.603288", "sz.000568"][: int(sys.argv[1])]
    t = time.time()
    with Pool(len(codes)) as p: r = p.map(one, codes)
    print(r, f"wall {time.time()-t:.1f}s for {len(codes)} stocks")
