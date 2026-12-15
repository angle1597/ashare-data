#!/usr/bin/env python3
"""4150 龙虎榜回填进度核查:覆盖区间与缺口清单(只读本地)。"""
import glob, os, sys
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import pandas as pd

WS = os.path.expanduser("~/workspace")
BASE = f"{WS}/helper05_work/data"

def audit(pattern, datecol):
    files = sorted(glob.glob(f"{BASE}/{pattern}"))
    tot = 0; dates = set(); codes = set(); per = {}
    for p in files:
        df = pd.read_parquet(p)
        d = df[datecol].astype(str).str[:10]
        per[os.path.basename(p)] = (len(df), d.min(), d.max(), d.nunique())
        tot += len(df); dates |= set(d)
        if "SECURITY_CODE" in df.columns: codes |= set(df["SECURITY_CODE"].astype(str))
    print(f"{pattern} files={len(files)} rows={tot} dates={min(dates) if dates else '未核实'}..{max(dates) if dates else '未核实'} distinct_dates={len(dates)} distinct_codes={len(codes)}")
    for k, v in per.items(): print(f"  {k} rows={v[0]} {v[1]}..{v[2]} distinct_dates={v[3]}")
    return dates

lhb = audit("lhb_20*.parquet", "TRADE_DATE")
seat = audit("lhbseat_20*.parquet", "TRADE_DATE")
margin = audit("margin_20*.parquet", "DATE")
print(f"GAP seat_minus_detail_dates={sorted(seat-lhb)} detail_minus_seat_dates={sorted(lhb-seat)}")
print(f"GAP margin_minus_lhb_dates={sorted(margin-lhb)} lhb_minus_margin_dates={sorted(lhb-margin)}")
# 月分片完整性
chunks = sorted(os.path.basename(p) for p in glob.glob(f"{BASE}/chunks/lhb_*.parquet"))
seat_chunks = sorted(os.path.basename(p) for p in glob.glob(f"{BASE}/chunks/lhbseat_*.parquet"))
print(f"CHUNKS lhb_month_files={len(chunks)} range={chunks[0] if chunks else '未核实'}..{chunks[-1] if chunks else '未核实'}")
print(f"CHUNKS lhbseat_month_files={len(seat_chunks)} range={seat_chunks[0] if seat_chunks else '未核实'}..{seat_chunks[-1] if seat_chunks else '未核实'}")
# 增量爬虫落盘
for d in [f"{WS}/.crawl-tmp/run/lhb/data", f"{WS}/.crawl-tmp/fixes/run/lhb/data"]:
    fs = sorted(glob.glob(d + "/*.parquet"))
    print(f"CRAWL_DIR {d.replace(WS,'~/workspace')} parquet_files={len(fs)}")
    for p in fs:
        df = pd.read_parquet(p); dc = "TRADE_DATE" if "TRADE_DATE" in df.columns else df.columns[0]
        s = df[dc].astype(str).str[:10]
        print(f"  {os.path.basename(p)} rows={len(df)} {s.min()}..{s.max()}")
print("TAIL note=max_date_vs_2026-12-15_gap_trading_days=未核实(本地无交易日历核对)")
print("formal_pass=0")
