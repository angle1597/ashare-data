#!/usr/bin/env python3
"""790 数据落地复查三十九:只查落地与前提,不空跑回测。
判定:12-10/11 完整 = daily_bs 含该日,或 data-3y 该日行 amount/isST/turnover 非空且覆盖主板。
前提数字为 2026-12-12 PAT get-file 拉取 766/768/769/771 report.md 后转录核对值(见 report.md)。
"""
import collections, csv, gzip, os, re, struct, sys

HOME = os.path.expanduser("~")
PARQUET = os.environ.get("DAILY_BS", f"{HOME}/workspace/18w-work/data/daily_bs.parquet")
CSV3Y = os.environ.get("DATA3Y", f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")

def parquet_date_stats(path):
    with open(path, "rb") as f:
        f.seek(-8, 2); tail = f.read(8)
        assert tail[4:] == b"PAR1", tail
        mlen = struct.unpack("<I", tail[:4])[0]
        f.seek(-8 - mlen, 2); meta = f.read(mlen)
    dates = [d.decode() for d in re.findall(rb"20\d\d-\d\d-\d\d", meta)]
    return min(dates), max(dates), collections.Counter(dates)

def main():
    print("FUNNEL790 stage0 premise_reports=766,768,769,771 parallel_786_789_report=404_not_pushed_at_check")
    if os.path.exists(PARQUET):
        lo, hi, cnt = parquet_date_stats(PARQUET)
        print(f"DAILY_BS790 path={PARQUET} footer_date_min={lo} footer_date_max={hi} date_stat_strings={dict(sorted(cnt.items()))}")
    else:
        hi = None; print(f"DAILY_BS790 missing={PARQUET}")
    stats = {}
    if os.path.exists(CSV3Y):
        with gzip.open(CSV3Y, "rt", newline="") as f:
            for row in csv.DictReader(f):
                d = row["date"]
                if d >= "2026-12-08":
                    c = stats.setdefault(d, collections.Counter()); c["rows"] += 1
                    for k in ["open", "close", "volume", "amount", "isST", "turnover", "prev_close"]:
                        if row.get(k) not in ("", None): c[k + "_nn"] += 1
        for d in sorted(stats):
            c = stats[d]
            print(f"DATA3Y790 date={d} rows={c['rows']} open_nn={c['open_nn']} close_nn={c['close_nn']} "
                  f"volume_nn={c['volume_nn']} amount_nn={c['amount_nn']} isST_nn={c['isST_nn']} "
                  f"turnover_nn={c['turnover_nn']} prev_close_nn={c['prev_close_nn']}")
    else:
        print(f"DATA3Y790 missing={CSV3Y}")
    complete = {}
    for d in ["2026-12-10", "2026-12-11"]:
        c = stats.get(d, collections.Counter())
        complete[d] = bool(hi and hi >= d) or (c["rows"] >= 3000 and c["amount_nn"] >= 3000
                                               and c["isST_nn"] >= 3000 and c["turnover_nn"] >= 3000)
        print(f"LANDING790 date={d} complete={complete[d]} daily_bs_max={hi} rows={c['rows']} "
              f"amount_nn={c['amount_nn']} isST_nn={c['isST_nn']} turnover_nn={c['turnover_nn']}")
    print(f"VERDICT790 rerun={all(complete.values())} reason={'complete' if all(complete.values()) else 'not_complete_no_empty_rerun'}")
    # 前提转录值(PAT 核对,见 report.md 对照表)
    print("PREMISE790 786_from_766 yearly05=1.5208,1.2967,1.3429,1.1454,1.3436,0.9424 ev2026_mean=+0.09% dd2026_med=-32.47%")
    print("PREMISE790 787_from_769 gate_signal=1.9272 gate_entry=2.5349 cand20=20 buyable=1.0000 hit_next=0.3125")
    print("PREMISE790 788_from_771 anchors K2=1.5202 PIT=1.3380 EW761=1.3050 EW769=1.5252")
    print("PREMISE790 789_from_768 grid=110 pct_gt1=90.0% center_pctile=96.4 neighbors=1.5964-2.5011 center=3.7996")

if __name__ == "__main__":
    main()
