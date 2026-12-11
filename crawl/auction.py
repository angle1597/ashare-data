"""竞价快照（通达信 7709 行情服务器，eltdx 库，免费无账号）。收盘后跑：
- auc_YYYYMM.parquet：每只主板股当日 09:25 正式撮合（price 元, vol 手, order_count 笔）；
- aucseries_YYYYMM.parquet：集合竞价过程快照（约 3 秒一条，含虚拟匹配价、匹配量、未匹配量及方向；2025-07-22 起服务器才有）。
Release `auction`。回填：START/END（YYYY-MM-DD），SERIES=0 只取正式撮合。CODES_SHARD=i/n 分片。"""
import os, datetime as dt, threading, queue, time
import pandas as pd
import eltdx
from common import *

TAG = "auction"
NCLI = int(os.environ.get("NCLI", "12"))


def main_codes(c):
    out = []
    mks = {"sh": ("sh",), "sz": ("sz",)}.get(os.environ.get("MARKET", ""), ("sh", "sz"))
    for mk in mks:
        for s in retry(lambda: c.codes.stocks(mk)):
            if getattr(s, "category", "") == "a_share" and is_main(s.code):
                out.append(s.code)
    return sorted(set(out))


def one(c, code, day, want_series):
    rec, pts = None, []
    try:
        t = c.trades.opening_match_history(code, day.strftime("%Y%m%d"))
        if t is not None:
            rec = dict(date=day.isoformat(), code=code, auc_price=t.price, auc_vol_lots=t.volume, auc_orders=t.order_count,
                       auc_amt_est=round(t.price * t.volume * 100, 2))
    except Exception as e:
        rec = dict(date=day.isoformat(), code=code, err=str(e)[:80])
    if want_series and day >= dt.date(2025, 7, 22):
        try:
            s = c.auctions.series(code, day.strftime("%Y%m%d"))
            for p in s.points:
                pts.append((day.isoformat(), code, p.time_label, round(p.price, 3), p.matched_volume, p.unmatched_volume,
                            p.unmatched_direction_raw))
        except Exception as e:
            pass
    return rec, pts


def run(days, codes, want_series):
    q = queue.Queue(); [q.put((code, d)) for d in days for code in codes]
    recs, pts, lock = [], [], threading.Lock(); n0 = q.qsize(); t0 = time.time()

    def w():
        c = eltdx.Client()
        while True:
            try: code, d = q.get_nowait()
            except queue.Empty: return
            r, p = one(c, code, d, want_series)
            with lock:
                if r: recs.append(r)
                pts.extend(p)
                k = len(recs)
                if k % 2000 == 0: print(f"{k}/{n0} {time.time()-t0:.0f}s", flush=True)
    ths = [threading.Thread(target=w) for _ in range(NCLI)]
    [x.start() for x in ths]; [x.join() for x in ths]
    print(f"done {n0} stock-days in {time.time()-t0:.0f}s, recs={len(recs)} pts={len(pts)}", flush=True)
    a = pd.DataFrame(recs)
    s = pd.DataFrame(pts, columns=["date", "code", "time", "price", "matched_vol", "unmatched_vol", "unmatched_dir"])
    return a, s


if __name__ == "__main__":
    want_series = os.environ.get("SERIES", "1") == "1"
    c = eltdx.Client()
    codes = main_codes(c)
    sh = os.environ.get("CODES_SHARD")
    if sh:
        i, n = map(int, sh.split("/")); codes = codes[i::n]
    if os.environ.get("LIMIT"): codes = codes[:int(os.environ["LIMIT"])]
    if os.environ.get("START"):
        s0 = dt.date.fromisoformat(os.environ["START"]); e0 = dt.date.fromisoformat(os.environ.get("END") or str(today_cn()))
        days = [d.date() for d in pd.bdate_range(s0, e0) if c.workdays.is_workday(d.date())]
    else:
        d = target_date(); exit_if_not_trading(d); days = [d]
    print(f"{len(codes)} codes x {len(days)} days", flush=True)
    a, s = run(days, codes, want_series)
    if a.empty and s.empty: raise SystemExit("no auction rows")
    if "err" in a: print("errors:", a.err.notna().sum(), a[a.err.notna()].head().to_dict("records"), flush=True)
    out = []
    pref = os.environ.get("OUT_PREFIX", "")
    if a.empty:
        # 9:30 主跑时 TDX opening_match_history 的当日正式撮合可能尚未入库
        # （2026-12-11 午间实测 recs=0）；先存竞价过程快照，正式撮合由 16:30 补跑补齐
        print("WARN no auction rows, series only", flush=True)
    else:
        for ym, g in a.groupby(a.date.str[:7].str.replace("-", "")):
            out.append(upsert(TAG, f"{pref}auc_{ym}.parquet", g, ["date", "code"]))
    if not s.empty:
        for ym, g in s.groupby(s.date.str[:7].str.replace("-", "")):
            out.append(upsert(TAG, f"{pref}aucseries_{ym}.parquet", g, ["date", "code", "time"]))
    publish(TAG, out, "主板 09:25 正式撮合 + 竞价过程快照（含未匹配量）")

