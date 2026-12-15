#!/usr/bin/env python3
"""4576 62纸面信号isST五门正式复核(续4571):isST补齐2026-12-09至12-15并npz延至信号日后重跑五门,满足才入账否则HOLD不造数.
实测: data-3y面板最大日/today_rows/isST完整性/缺失来源, 增量表(gap_*)有无isST列,
npz引擎面板最大日/isST编码, 影子3只存在性. 影子身份沿用4216至4566(未核实,不重导62信号).
只记账,不启用不进槽不下单不动真钱;已fail-closed日不回填. trial_count=1 无参数搜索.
"""
import csv, gzip, hashlib, os
from collections import Counter, defaultdict
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
DATA = f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
DATA_DIR = f"{HOME}/workspace/data-3y"
NPZ = f"{HOME}/workspace/18w-work/data/cache_full5_v2.npz"
BS = f"{HOME}/workspace/18w-work/bs_aligned_v2.npz"
SHADOW = ["sh603380", "sz001234", "sz001368"]  # 4216影子,未核实
SHADOW_ELIG = 2836  # 4216 ref,未核实
from zoneinfo import ZoneInfo as _ZI_TODAY
TODAY = datetime.now(_ZI_TODAY("Asia/Shanghai")).strftime("%Y-%m-%d")  # 当前时间自动(Asia/Shanghai);已过16:30与否以TIMING实测为准,未完整HOLD 0行
# 4566基准(复制自其output.txt,用于delta核对)
REF = {"max_date": "2026-12-15", "rows": 2319620, "days": 729,
       "isST_max": "0/3191", "n_missing": 5, "missing_isST_rows": 15957,
       "npz_max": "2026-12-08", "sha16": "64e1b1694c28490b",
       "shadow_cand": 3, "burst_margin": 17, "today_rows": 3191}

def sha16(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]

def mtime_utc(p):
    return datetime.fromtimestamp(os.path.getmtime(p), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

from datetime import datetime as _dt0
from zoneinfo import ZoneInfo as _ZI0
_suffix="PRE_1630" if _dt0.now(_ZI0('Asia/Shanghai')).strftime('%H:%M')<'16:30' else "POST_1630"
print(f"RUN_DATE {TODAY} task=4576_62_paper_isST_fivegate_recheck_of_4571_{_suffix} trial_count=1 orders=0 real_money=0 enable=0")
from datetime import datetime as _dt
from zoneinfo import ZoneInfo as _ZI
_now=_dt.now(_ZI('Asia/Shanghai'))
print(f"TIMING now_local={_now.strftime('%Y-%m-%dT%H:%M:%S%z')} market_close_1500_reached={_now.strftime('%H:%M')>='15:00'} incremental_1630_reached={_now.strftime('%H:%M')>='16:30'} verdict={'PRE_1630_INCREMENTAL_NOT_DUE' if _now.strftime('%H:%M')<'16:30' else 'POST_1630_RECHECK'} note=未到16:30增量不得以盘中数据造收盘信号")
print(f"ref4216_4237 shadow_cand={REF['shadow_cand']}_UNVERIFIED shadow_elig={SHADOW_ELIG}_UNVERIFIED "
      f"burst_margin={REF['burst_margin']} max_date={REF['max_date']} isST_max={REF['isST_max']} npz_max={REF['npz_max']}")

# ---- 面板新鲜度 + isST完整性(data-3y全量扫描) ----
panel = defaultdict(lambda: [0, 0, 0, 0])  # date->[rows,isST_nonnull,amount_nonnull,turnover_nonnull]
stock = {s: {"n": 0, "d": {}, "last": None} for s in SHADOW}
rows = 0; dates = set(); missing_isST_by_source = Counter(); source_counts = Counter()
with gzip.open(DATA, "rt", newline="") as f:
    for r in csv.DictReader(f):
        rows += 1; d = r["date"]; dates.add(d); source_counts[r.get("source") or ""] += 1
        panel[d][0] += 1
        if (r.get("isST") or "").strip() != "":
            panel[d][1] += 1
        else:
            missing_isST_by_source[r.get("source") or ""] += 1
        if (r.get("amount") or "").strip() != "":
            panel[d][2] += 1
        if (r.get("turnover") or "").strip() != "":
            panel[d][3] += 1
        sym = r.get("symbol") or ""
        if sym in stock:
            stock[sym]["n"] += 1
            if d in ("2026-12-08", TODAY):
                stock[sym]["d"][d] = (r.get("close"), (r.get("isST") or "").strip())
            if stock[sym]["last"] is None or d > stock[sym]["last"][0]:
                stock[sym]["last"] = (d, r.get("close"), (r.get("isST") or "").strip())

max_date = max(dates); recent = sorted(dates)[-6:]
last_full = max((d for d in dates if panel[d][0] > 0 and panel[d][1] == panel[d][0]), default=None)
missing_days = [d for d in sorted(dates) if d > (last_full or "") and panel[d][1] < panel[d][0]]
missing_isST_rows = sum(panel[d][0] - panel[d][1] for d in missing_days)
today_rows = panel[TODAY][0] if TODAY in panel else 0
today_nn = panel[TODAY][1] if TODAY in panel else 0
max_rows, max_nn = panel[max_date][0], panel[max_date][1]
sha = sha16(DATA)
print(f"data3y max_date={max_date} rows={rows} days={len(dates)} bytes={os.path.getsize(DATA)} "
      f"mtime_utc={mtime_utc(DATA)} sha16={sha} sha16_eq_4566={sha == REF['sha16']} file={os.path.basename(DATA)}")
print(f"source_counts={dict(sorted(source_counts.items()))}")
for d in recent:
    print(f"panel {d} rows={panel[d][0]} isST_nonnull={panel[d][1]}/{panel[d][0]} "
          f"amount_nonnull={panel[d][2]}/{panel[d][0]} turnover_nonnull={panel[d][3]}/{panel[d][0]}")
print(f"isST last_full_day={last_full} missing_days={','.join(missing_days)} n_missing={len(missing_days)} "
      f"missing_isST_rows={missing_isST_rows} missing_by_source={dict(sorted(missing_isST_by_source.items()))}")
print(f"today={TODAY} today_rows={today_rows} today_isST_nonnull={today_nn}/{today_rows} "
      f"signal_day_measured={max_date} signal_isST_nonnull={max_nn}/{max_rows}")

# ---- isST PIT增量候选表状态:增量表有无isST列/今日表是否存在 ----
print(f"data3y_dir_files={','.join(sorted(os.listdir(DATA_DIR)))}")
incr = {}
for name in ["gap_20261215.csv", "gap_20261214.csv", "gap_sina.csv"]:
    p = os.path.join(DATA_DIR, name)
    if not os.path.exists(p):
        incr[name] = None
        print(f"INCR {name} exists=False verdict=MISSING_UNVERIFIED")
        continue
    with open(p, newline="") as f:
        rd = csv.DictReader(f); cols = rd.fieldnames or []
        n = 0; dmin = dmax = None; isst_nn = 0
        for r in rd:
            n += 1; d = r.get("date") or ""
            dmin = d if dmin is None or d < dmin else dmin
            dmax = d if dmax is None or d > dmax else dmax
            if "isST" in cols and (r.get("isST") or "").strip() != "":
                isst_nn += 1
    incr[name] = {"cols": cols, "n": n, "dmin": dmin, "dmax": dmax, "isst_nn": isst_nn}
    print(f"INCR {name} exists=True rows={n} date_range={dmin}..{dmax} cols={','.join(cols)} "
          f"has_isST_col={'isST' in cols} isST_nonnull={isst_nn}/{n} mtime_utc={mtime_utc(p)}")
cand_tables = [x for x in sorted(os.listdir(DATA_DIR))
               if "candidate" in x.lower() or "isST" in x or "20261215" in x]
print(f"INCR candidate_or_isST_or_20261215_files_in_data3y={cand_tables if cand_tables else 'NONE'}")
for _n in ["gap_20261215.csv","gap_20261215_done.txt","gap_20261215_failures.txt"]:
    _p=os.path.join(DATA_DIR,_n)
    if os.path.exists(_p):
        with open(_p,errors="ignore") as _f: _lc=sum(1 for _ in _f)
        print(f"GAP15_PROGRESS {_n} exists=True lines={_lc} bytes={os.path.getsize(_p)} mtime_utc={mtime_utc(_p)}")
    else:
        print(f"GAP15_PROGRESS {_n} exists=False")

# ---- 引擎(npz)面板新鲜度与isST编码 ----
import numpy as np
d = np.load(NPZ, allow_pickle=True); b = np.load(BS, allow_pickle=True)
npz_days = [str(x) for x in d["days"]]; npz_max = npz_days[-1]
isST = b["isST"]
print(f"npz days={npz_days[0]}..{npz_max} n_days={len(npz_days)} syms={len(d['syms'])} "
      f"bs_days_eq={npz_days == [str(x) for x in b['days']]} isST_dtype={isST.dtype} "
      f"isST_true_last={int(isST[-1].sum())} mtime_utc={mtime_utc(NPZ)}")
print(f"cache_full5_v2 keys={sorted(d.files)} days={npz_days[0]}..{npz_max} syms={len(d['syms'])} mtime_utc={mtime_utc(NPZ)}")
print(f"bs_aligned_v2 path={BS} keys={sorted(b.files)} days={[str(x) for x in b['days']][0]}..{[str(x) for x in b['days']][-1]} isST_shape={isST.shape} isST_dtype={isST.dtype} isST_true_last={int(isST[-1].sum())} mtime_utc={mtime_utc(BS)}")
import glob as _glob
for _pat in [f"{HOME}/workspace/18w-work/*.npz", f"{HOME}/workspace/18w-work/data/*.npz"]:
    for _p in sorted(_glob.glob(_pat)):
        print(f"NPZ_SCAN {_p} bytes={os.path.getsize(_p)} mtime_utc={mtime_utc(_p)}")
print("npz_isST_note=bool无缺失编码,False不能区分真非ST与缺失填False(4237 I2),增量段PIT剔ST不可由此补")

# ---- 影子候选表状态 ----
for s in SHADOW:
    c8, i8 = stock[s]["d"].get("2026-12-08", ("MISSING", "MISSING"))
    last = stock[s]["last"]
    c14 = last[1] if last and last[0] == max_date else "MISSING"
    i14 = last[2] if last and last[0] == max_date else "MISSING"
    print(f"STOCK {s} present={1 if stock[s]['n'] else 0} nhist={stock[s]['n']} "
          f"close_2026-12-08={c8} isST_2026-12-08={i8 if i8 else 'MISSING'} "
          f"close_{max_date}={c14} isST_{max_date}={i14 if i14 else 'MISSING'}")
shadow_cand = len(SHADOW); burst = shadow_cand > 20; margin = 20 - shadow_cand


# ---- gap落完与合并核实(4566实测,4571复核) ----
_gap_syms=set(); _gap_close={}
with open(os.path.join(DATA_DIR,"gap_20261215.csv"),newline="") as _f:
    for _r in csv.DictReader(_f):
        _gap_syms.add(_r["symbol"]); _gap_close[_r["symbol"]]=_r["close"]
print(f"GAP15_COMPLETE rows={len(_gap_syms)} unique_syms={len(_gap_syms)} today_rows_panel={today_rows} "
      f"gap_rows_eq_panel_today={len(_gap_syms)==today_rows} shadow_gap_close=" +
      ",".join(f"{s}:{_gap_close.get(s,'MISSING')}" for s in SHADOW))

# ---- HOLD解除门(全部满足才入账,任一不过fail-closed继续HOLD) ----
g1_fresh = (max_date >= TODAY and today_rows > 0)
g2_isst = (max_nn == max_rows and max_rows > 0 and len(missing_days) == 0)
g15 = incr.get("gap_20261215.csv")
g3_incr = bool(g15 and "isST" in g15["cols"] and g15["n"] > 0 and g15["isst_nn"] == g15["n"])
g4_engine = (npz_max >= max_date)
g5_shadow = False  # 影子与3079对齐复核未做,身份未核实(4216至4566),fail-closed
gates = [("G1_panel_fresh_today_close_in_panel", g1_fresh),
         ("G2_isST_PIT_complete_no_missing_days", g2_isst),
         ("G3_incremental_table_with_isST_PIT", g3_incr),
         ("G4_engine_npz_extended_to_signal_day", g4_engine),
         ("G5_shadow_aligned_with_3079_verified", g5_shadow)]
print(f"GATE G1_panel_fresh max_date={max_date} today={TODAY} today_rows={today_rows} pass={g1_fresh} "
      f"verdict={'PASS' if g1_fresh else 'HOLD_panel_expired_no_today_close'}")
print(f"GATE G2_isST_PIT signal_day={max_date} isST_nonnull={max_nn}/{max_rows} last_full_day={last_full} "
      f"n_missing={len(missing_days)} pass={g2_isst} verdict={'PASS' if g2_isst else 'FAIL_CLOSED_isST_missing'}")
print(f"GATE G3_incremental gap_20261215={'MISSING_UNVERIFIED' if g15 is None else 'EXISTS'} "
      f"gap_20261214_has_isST={bool(incr.get('gap_20261214.csv') and 'isST' in incr['gap_20261214.csv']['cols'])} "
      f"gap_sina_has_isST={bool(incr.get('gap_sina.csv') and 'isST' in incr['gap_sina.csv']['cols'])} "
      f"pass={g3_incr} verdict={'PASS' if g3_incr else 'FAIL_CLOSED_no_isST_incremental_table'}")
print(f"GATE G4_engine npz_max={npz_max} signal_day={max_date} pass={g4_engine} "
      f"verdict={'PASS' if g4_engine else 'FAIL_CLOSED_engine_not_extended'}")
print(f"GATE G5_shadow shadow_cand={shadow_cand}_UNVERIFIED shadow_elig={SHADOW_ELIG}_UNVERIFIED "
      f"burst_gt20={burst} burst_margin={margin} formal_cand=未核实 pass={g5_shadow} "
      f"verdict=FAIL_CLOSED_shadow_unverified_not_aligned_3079")
release = all(v for _, v in gates)
hold = not release
booked = 1 if release else 0
print(f"RELEASE_CHECK gates_pass={sum(v for _, v in gates)}/{len(gates)} "
      f"failed={','.join(k for k, v in gates if not v) if hold else 'NONE'} "
      f"release={release} HOLD={hold} booked_entries={booked} trigger_booked={booked}")
delta = (max_date == REF["max_date"] and rows == REF["rows"] and len(dates) == REF["days"]
         and f"{max_nn}/{max_rows}" == REF["isST_max"] and len(missing_days) == REF["n_missing"]
         and missing_isST_rows == REF["missing_isST_rows"] and npz_max == REF["npz_max"]
         and sha == REF["sha16"] and today_rows == REF["today_rows"] and margin == REF["burst_margin"])
print(f"DELTA_vs_4566 unchanged={delta} max_date={max_date} rows={rows} days={len(dates)} "
      f"isST_max={max_nn}/{max_rows} n_missing={len(missing_days)} missing_isST_rows={missing_isST_rows} "
      f"npz_max={npz_max} sha16={sha} today_rows={today_rows} burst_margin={margin} "
      f"(同值=无新数据解除HOLD)")
print(f"FUNNEL shadow_unverified={shadow_cand} -> burst_pass_shadow={not burst} -> "
      f"gates_pass={sum(v for _, v in gates)}/{len(gates)} -> HOLD={hold} -> "
      f"formal_candidates=0 -> formal_entries={booked} -> orders=0")
print(f"LEDGER status={'HOLD' if hold else 'BOOKED'} fail_closed_days={','.join(missing_days)} "
      f"booked_entries={booked} booked_exits=0 no_backfill=1 paper=0/30")
print("PAPER 0/30 nav=1.000000 cash_slots=8/8 orders=0 real_money=0 paper_net_ret_cost0.5pct=0.000000")
print("NOTE 继续HOLD不造数;解除须五门全过:今日收盘日线入面板+isST回填2026-12-09起PIT完整+带isST的增量表+"
      "引擎npz延伸至信号日+影子与3079对齐复核,满足后次一信号日起正式入账,已fail-closed日不回填;"
      "杀线滑点中位单边>0.15%降级(纸面0/30无成交,滑点未核实)")
print("formal_pass=0")
