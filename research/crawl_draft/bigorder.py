"""历史大单重建：通达信历史分笔（eltdx，每笔=约 3 秒内同价同方向成交的聚合，含 价/量(手)/成交笔数/买卖方向）。
按“该笔金额”阈值统计每日主动买/卖额；另给“该笔平均每单金额(金额/笔数)”口径（笔数只在部分年份有）。
注意：这不是逐笔委托级别的大单，只是 3 秒聚合成交的近似，和东财/同花顺的超大单口径不同。
输出每只股每天一行：amt_total, buy_amt, sell_amt, ticks, 以及 buy/sell_ge{20,50,100,200}w（按笔金额）、
abuy/asell_ge{50,100}w（按每单均额）。Release `bigorder`：bo_{YYYY}_s{i}.parquet（回填）、bo_daily_{YYYYMM}.parquet（日常）。
回填：START/END + CODES_SHARD=i/n。日常：DATE。"""
import os, time, threading, queue, datetime as dt
import pandas as pd, numpy as np
import eltdx
from common import *
from auction import main_codes

TAG = "bigorder"
TH = [20, 50, 100, 200]; THA = [50, 100]
NCLI = int(os.environ.get("NCLI", "12"))


def day_stat(c, code, day):
    r = c.trades.all_history(code, day.strftime("%Y%m%d"))
    ticks = list(getattr(r, "ticks", r))
    if not ticks: return None
    p = np.array([t.price for t in ticks]); v = np.array([t.volume for t in ticks], dtype=float)
    n = np.array([t.order_count or 0 for t in ticks], dtype=float)
    side = np.array([1 if t.side == "buy" else (-1 if t.side == "sell" else 0) for t in ticks])
    amt = p * v * 100; avg = np.where(n > 0, amt / np.maximum(n, 1), np.nan)
    rec = dict(date=day.isoformat(), code=code, ticks=len(ticks), amt_total=amt.sum(), buy_amt=amt[side == 1].sum(),
               sell_amt=amt[side == -1].sum(), has_order_count=bool((n > 0).any()))
    for th in TH:
        m = amt >= th * 1e4
        rec[f"buy_ge{th}w"] = amt[m & (side == 1)].sum(); rec[f"sell_ge{th}w"] = amt[m & (side == -1)].sum()
    for th in THA:
        m = avg >= th * 1e4
        rec[f"abuy_ge{th}w"] = amt[m & (side == 1)].sum(); rec[f"asell_ge{th}w"] = amt[m & (side == -1)].sum()
    return rec


def run(codes, days):
    q = queue.Queue(); [q.put((c, d)) for d in days for c in codes]; n0 = q.qsize()
    recs, errs, lock, t0 = [], [], threading.Lock(), time.time()
    def w():
        c = eltdx.Client()
        while True:
            try: code, d = q.get_nowait()
            except queue.Empty: return
            try:
                r = day_stat(c, code, d)
                with lock:
                    if r: recs.append(r)
            except Exception as e:
                with lock: errs.append((code, str(d), str(e)[:60]))
            with lock:
                k = len(recs) + len(errs)
                if k % 5000 == 0: print(f"{k}/{n0} {time.time()-t0:.0f}s", flush=True)
    ts = [threading.Thread(target=w) for _ in range(NCLI)]; [t.start() for t in ts]; [t.join() for t in ts]
    print(f"done {n0} in {time.time()-t0:.0f}s recs={len(recs)} errs={len(errs)} {errs[:5]}", flush=True)
    return pd.DataFrame(recs)


if __name__ == "__main__":
    c = eltdx.Client(); codes = main_codes(c)
    sh = os.environ.get("CODES_SHARD")
    if sh: i, n = map(int, sh.split("/")); codes = codes[i::n]
    else: i = 0
    if os.environ.get("LIMIT"): codes = codes[:int(os.environ["LIMIT"])]
    if os.environ.get("START"):
        s0 = dt.date.fromisoformat(os.environ["START"]); e0 = dt.date.fromisoformat(os.environ.get("END") or str(today_cn()))
        days = [d.date() for d in pd.bdate_range(s0, min(e0, today_cn())) if c.workdays.is_workday(d.date())]
        df = run(codes, days)
        if df.empty: raise SystemExit("no rows")
        out = [upsert(TAG, f"bo_{y}_s{i:02d}.parquet", g, ["date", "code"]) for y, g in df.groupby(df.date.str[:4])]
    else:
        d = target_date(); exit_if_not_trading(d)
        df = run(codes, [d])
        out = [upsert(TAG, f"bo_daily_{d:%Y%m}.parquet", df, ["date", "code"])]
    publish(TAG, out, "通达信分笔重建大单（3 秒聚合口径）")
