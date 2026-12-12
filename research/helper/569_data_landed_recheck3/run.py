"""569 数据落地复查三(与549/554/564合并判定): 本地日线面板/daily_bs/公告最大日期与行数实测 + 仓内分片清单核查.
落地判定: 2026-12-10或12-11全市场日线进入面板/daily_bs, 或12月公告原始分片/announce_date行存在.
signal_date=2026-12-01 是11-30晚间公告的次日信号, 不算12月公告落地.
zt_pool_20261210 等涨停池单日文件不是全市场日线面板, 不算落地.
未落地则不重跑冷门+R2, 不凑数、不外爬新源、不重复给549打勾.
本地路径: ~/workspace/18w-work/data (面板/daily_bs), 公告在 ~/workspace 下递归找.
仓内 angle1597/ashare-data research/data 与 research/data/v2 用 PAT helper get-file 实测.
"""
import os, sys, glob, json, subprocess, datetime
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
print("VERDICT", "LANDED rerun required" if landed else "NOT_LANDED 12-10/11日线与12月公告均未落地, 不重跑冷门+R2不凑数")
print("DONE")
