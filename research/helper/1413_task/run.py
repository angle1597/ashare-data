#!/usr/bin/env python3
"""1413 HF data断档 (HF 1min stops 2026-08-07)补数方案与可用性, paper only.
Read-only local inventory: helper942 panel npz, data-3y summary.json,
1385 HF first-batch output/retained, 1389 expansion costing output,
hf_backfill local sample parquet metadata. NO crawling, NO bypass;
403/429 rule = stop and record (not triggered: no network calls at all)."""
import glob, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np
H = os.path.expanduser("~")

# A. daily panel (helper942 ext)
for fn in ["cache_full5_v3_ext.npz", "bs_aligned_v3_ext.npz", "turn_aligned_v3_ext.npz"]:
    d = np.load(f"{H}/workspace/helper942/{fn}", allow_pickle=False)
    days = [str(x)[:10] for x in d["days"]]
    after = [x for x in days if x > "2026-08-07"]
    print(f"PANEL {fn} days={len(days)} {days[0]}..{days[-1]} syms={len(d['syms'])} "
          f"trading_days_after_2026-08-07={len(after)} first_after={after[0]}")
    if "C" in d.files:
        for day in ["2026-08-07", "2026-12-08", "2026-12-09", "2026-12-11"]:
            t = days.index(day)
            print(f"  {day} C_nonnan={int(np.isfinite(d['C'][t]).sum())} V_nonnan={int(np.isfinite(d['V'][t]).sum())}")
    if "isST" in d.files:
        for day in ["2026-12-08", "2026-12-09", "2026-12-11"]:
            t = days.index(day)
            print(f"  {day} isST_true={int(d['isST'][t].sum())} amt_nonnan={int(np.isfinite(d['amt'][t]).sum())}")

# B. data-3y daily merge (self-reported summary.json + manifest facts cited in report)
s = json.load(open(f"{H}/workspace/data-3y/summary.json"))
print(f"DATA3Y total_rows={s['total_rows']} size={s['size']} gap_rows={s['gap_rows']} "
      f"gap_by_day={s['gap_by_day']} yr2026={s['by_year']['2026']}")

# C. HF first batch 1385 (delivered output + retained files on disk)
d1385 = f"{H}/workspace/goals/goal-4/hidden_files/helper-0657-1213/1385_hf-stream-execute"
for line in open(f"{d1385}/output.txt"):
    if line.startswith(("TOTAL", "BARS_PER_DAY_DIST", "VERDICTS")):
        print(f"HF1385 {line.rstrip()}")
ret = sorted(glob.glob(f"{d1385}/retained/*.parquet"))
print(f"HF1385 retained_files={len(ret)} retained_bytes={sum(os.path.getsize(f) for f in ret)}")

# D. HF expansion costing 1389 (delivered output, cited)
d1389 = f"{H}/workspace/goals/goal-4/hidden_files/helper-0707-1213/1389_hf-expand-decision"
for line in open(f"{d1389}/output.txt"):
    if line.startswith(("INPUT remain", "EXTRAP remain919", "RETAIN_FULL", "CIRCUIT rules")):
        print(f"HF1389 {line.rstrip()[:220]}")

# E. local hf_backfill single-stock sample (metadata only via pyarrow if present)
try:
    import pyarrow.parquet as pq
    for fn in sorted(glob.glob(f"{H}/workspace/.crawl-tmp/run/hf_backfill/data/*.parquet")):
        md = pq.read_metadata(fn)
        print(f"HFBACKFILL {os.path.basename(fn)} rows={md.num_rows} cols={md.num_columns} bytes={os.path.getsize(fn)}")
except Exception as e:
    print(f"HFBACKFILL pyarrow_unavailable={type(e).__name__} (date range cited from 1337 output, unverified here)")

# F. gap arithmetic (trading days from panel calendar)
d = np.load(f"{H}/workspace/helper942/cache_full5_v3_ext.npz", allow_pickle=False)
days = [str(x)[:10] for x in d["days"]]
gap = [x for x in days if "2026-08-07" < x <= "2026-12-11"]
print(f"GAP1413 hf_minute_missing_trading_days={len(gap)} {gap[0]}..{gap[-1]} "
      f"daily_ohlcv_present_same_span=yes isST_amt_turn_missing_last3=2026-12-09..11")
print("CHANNELS1413 (plan only, none executed this item): "
      "1)HF扩批929只历史流式(1389核算,止2026-08-07,补不了断档后); "
      "2)日线新浪增量已通(12-09..11补9575行,data-3y manifest); "
      "3)isST/amt/turnover回补源未核实(B渠道时点计划见1391,未实抓); "
      "4)2026-08-08后分钟替代源(TDX/东财)未核实,沙箱受阻记录在案不绕; "
      "5)竞价快照自2026-12-14起前向积累(首日落盘未核实)")
print("RULE1413 no_crawl_this_item; 403/429=stop_and_record_no_bypass_no_retry_storm")
print("DONE1413")
