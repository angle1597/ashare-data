# Evidence: crawl/auction.py sha bae85087ccc7dccc6057d9e3e1595472f4720fd1 (PAT get-file 2026-12-18)
src_lines = [
 "auc_YYYYMM.parquet：每只主板股当日 09:25 正式撮合（price 元, vol 手, order_count 笔）",
 "aucseries_YYYYMM.parquet：集合竞价过程快照（约 3 秒一条，含虚拟匹配价、匹配量、未匹配量及方向；2025-07-22 起服务器才有）",
 "auc_vol_lots=t.volume, auc_amt_est=round(t.price * t.volume * 100, 2)",
 "pts.append((day.isoformat(), code, p.time_label, round(p.price, 3), p.matched_volume, p.unmatched_volume, p.unmatched_direction_raw))",
 "columns=[date, code, time, price, matched_vol, unmatched_vol, unmatched_dir]",
 "if want_series and day >= dt.date(2025, 7, 22):",
]
for l in src_lines: print(l)
print("auc_vol_unit=lots(手) confirmed_by_field_name_and_amt_x100")
print("matched_vol_unit=UNVERIFIED raw p.matched_volume passthrough, no conversion, no unit comment")
print("unmatched_vol_unit=UNVERIFIED same passthrough")
print("rhythm=server-side series history, docstring approx 3s/point, not local sampling")
print("time=p.time_label verbatim, no <=09:25 filter in source; rows >09:25 if server returns them pass through, origin UNVERIFIED from source")
print("series_start=2025-07-22; series exceptions swallowed (except: pass)")
print("price_rounded_3dp=yes")
print("formal_pass=0")
