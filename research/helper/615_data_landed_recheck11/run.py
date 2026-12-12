"""615 数据落地复查十一(与549合并判定, 与610逐项diff): 复用610探针同口径复查 + data-3y三年日线核查.
全落地判定(549口径): 2026-12-10或12-11全市场日线进入面板/daily_bs(含amount/isST),
或12月公告原始分片/announce_date行存在. signal_date=2026-12-01不算12月公告.
data-3y(~/workspace/data-3y/, Sina填充12-09~11): 只查不预判——流式统计12-09/10/11行数
与amount/isST/turnover空白数; 冷门池定义=成交额最低20%(25项), amount空白则新信号日
无法构造冷门池, isST空白则点时ST过滤无法做, 故价格行存在 != 549口径全落地.
未全落地则不重跑冷门+R2, 不凑数、不外爬新源. 仓内只读PAT探针; 本脚本不推仓库(交付三文件由外部push-file推送).
"""
import os, sys, glob, json, subprocess, datetime, gzip, csv
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np
from zoneinfo import ZoneInfo
W = os.path.expanduser("~/workspace/18w-work")
print("CHECK_TIME_CST", datetime.datetime.now(ZoneInfo("Asia/Shanghai")).strftime("%Y-%m-%d %H:%M:%S"))
landed = False
panel_sizes = {}
for name in ["cache_full5_v2.npz", "cache_full5.npz", "cache_full5_9y.npz", "cache_full5_stfiltered.npz"]:
    p = f"{W}/data/{name}"; d = np.load(p, allow_pickle=False)
    days = [str(x)[:10] for x in d["days"]]
    hit = [x for x in ("2026-12-09", "2026-12-10", "2026-12-11") if x in days]
    panel_sizes[name] = os.path.getsize(p)
    print(f"PANEL {name} {days[0]}..{days[-1]} ndays={len(days)} size={os.path.getsize(p)} dec09_11_present={hit}")
    if "2026-12-10" in days or "2026-12-11" in days:
        landed = True
import pyarrow.parquet as pq
p = f"{W}/data/daily_bs.parquet"; pf = pq.ParquetFile(p)
col = [c for c in pf.schema_arrow.names if "date" in c.lower()][0]
s = pf.read(columns=[col]).column(col).to_pandas()
print(f"DAILY_BS col={col} min={s.min()} max={s.max()} rows={len(s)} size={os.path.getsize(p)}")
if str(s.max())[:10] >= "2026-12-10":
    landed = True
ann = sorted(glob.glob(os.path.expanduser("~/workspace/**/ann_raw_2026*.parquet"), recursive=True))
months = sorted({os.path.basename(x)[8:14] for x in ann})
dec = [os.path.basename(x) for x in ann if os.path.basename(x) == "ann_raw_202612.parquet"]
print("ANN_RAW_2026_MONTHS", months, "dec_file", dec)
if dec:
    landed = True
for p in sorted(glob.glob(os.path.expanduser("~/workspace/**/ann_classified_2026.parquet"), recursive=True)):
    pf = pq.ParquetFile(p); names = pf.schema_arrow.names
    out = {}
    for c in names:
        if "date" in c.lower() or "ts" in c.lower():
            s = pf.read(columns=[c]).column(c).to_pandas(); out[c] = f"{s.min()}..{s.max()}"
            if c == "announce_date" and str(s.max())[:7] == "2026-12":
                landed = True
    print("ANN_CLASSIFIED_2026", p, "rows", pf.metadata.num_rows, out)
clone = sorted(glob.glob(os.path.expanduser("~/workspace/ashare-data/research/data/*2026121*")))
print("LOCAL_CLONE_DEC_FILES_NOT_PANEL", [os.path.basename(x) for x in clone])
# data-3y 三年日线 (600同口径): 流式统计, 不全量载入
d3 = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
price_landed = False
if os.path.exists(d3):
    from collections import Counter
    rows_by_day, blank, src = Counter(), Counter(), Counter()
    total = 0; dmin = dmax = None
    with gzip.open(d3, "rt", newline="") as f:
        for r in csv.DictReader(f):
            total += 1; dt = r["date"]
            dmin = dt if dmin is None or dt < dmin else dmin
            dmax = dt if dmax is None or dt > dmax else dmax
            if dt >= "2026-12-09":
                rows_by_day[dt] += 1; src[(dt, r.get("source", ""))] += 1
                for c in ("amount", "isST", "turnover", "close", "volume"):
                    if r.get(c, "") in ("", None):
                        blank[(dt, c)] += 1
    print(f"DATA3Y file={os.path.basename(d3)} size={os.path.getsize(d3)} total_rows={total} range={dmin}..{dmax}")
    for dt in sorted(rows_by_day):
        print(f"DATA3Y {dt} rows={rows_by_day[dt]} blank_amount={blank[(dt,'amount')]} blank_isST={blank[(dt,'isST')]} "
              f"blank_turnover={blank[(dt,'turnover')]} blank_close={blank[(dt,'close')]} blank_volume={blank[(dt,'volume')]} "
              f"sources={ {k[1]: v for k, v in src.items() if k[0] == dt} }")
    price_landed = rows_by_day.get("2026-12-10", 0) > 0 and rows_by_day.get("2026-12-11", 0) > 0
    full_fields = all(blank[(dt, c)] == 0 for dt in ("2026-12-10", "2026-12-11") for c in ("amount", "isST", "turnover"))
    print(f"DATA3Y price_rows_1210_1211_present={price_landed} amount_isST_turnover_complete={full_fields}")
    print("DATA3Y_VERDICT", "FULL_FIELDS 可按549口径评估真复跑" if (price_landed and full_fields)
          else "PARTIAL_PRICE_ONLY 价格行在但amount/isST/turnover空白, 冷门(成交额最低20%)新信号与点时ST过滤不可构造, 不算549全落地")
else:
    print("DATA3Y missing 未核实")
# 仓内分片核查 (PAT helper, 只读)
helper = os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
repo_sizes = {}
for path in ["research/data", "research/data/v2"]:
    try:
        r = subprocess.run([sys.executable, helper, "get-file", "angle1597", "ashare-data", path],
                           capture_output=True, text=True, timeout=60)
        payload = json.loads(r.stdout)
        entries = payload.get("payload", [])
        names = [e["name"] for e in entries] if isinstance(entries, list) else []
        dec_names = [n for n in names if "202612" in n or n == "ann_raw_202612.parquet"]
        print(f"REPO {path} status={payload.get('status')} entries={len(names)} names={names}")
        print(f"REPO {path} dec_shard_present={bool(dec_names)} dec_names={dec_names}")
        if dec_names:
            landed = True
        if isinstance(entries, list):
            for e in entries:
                repo_sizes[e["name"]] = e.get("size", 0)
    except Exception as ex:
        print(f"REPO {path} probe_failed={type(ex).__name__}: {ex} 未核实")
for base in ["cache_full5_v2.npz", "cache_full5_9y.npz"]:
    total = sum(v for k, v in repo_sizes.items() if k.startswith(base + ".part"))
    local = panel_sizes.get(base)
    print(f"REPO {base} parts total={total} local={local} equal={total == local}")
    if total != local:
        print(f"REPO {base} size_differs_from_local=True 需人工核查是否新版面板 未核实")
print("VERDICT", "LANDED_FULL rerun required" if landed else
      f"NOT_LANDED_FULL 549口径未全落地(面板/daily_bs/公告/仓内无12-10/11全字段日线与12月公告); data3y_price_only={price_landed}, 不重跑冷门+R2不凑数")
print("DONE")
