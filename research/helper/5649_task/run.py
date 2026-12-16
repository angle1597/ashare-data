#!/usr/bin/env python3
"""5649 深市简称变更表缺口覆盖实证: 5644深交所表对12-09后深市主板isST缺口行覆盖率与戴摘帽事件清单。
只读: 拉一次 stock_info_sz_change_name 整表 + 读本地 data-3y 日线; 不回填不解冻不入账。
403/429/限流/连接失败立停不重试。formal_pass=0。
可复跑: cd ~/workspace/goals/goal-4/hidden_files/helper-20261217-0627/5649_task && python3 run.py > output.txt
"""
import os, sys, csv, gzip, bisect
from collections import Counter, defaultdict

try:
    import akshare  # noqa
except ImportError:
    venv_py = os.path.expanduser("~/workspace/.venv-realtime/bin/python")
    if os.path.exists(venv_py) and ".venv-realtime" not in sys.executable:
        os.execv(venv_py, [venv_py, os.path.abspath(__file__)] + sys.argv[1:])
    print("IMPORT_FAIL akshare未装且无.venv-realtime 未核实 formal_pass=0"); sys.exit(0)

import akshare as ak

DAILY = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
SZ_MAIN = ("000", "001", "002", "003")
SH_MAIN = ("600", "601", "603", "605")
GAP_START, LAST_KNOWN = "2026-12-09", "2026-12-08"
STOP = ("403", "429", "RateLimit", "限流", "ConnectionError", "ConnectTimeout",
        "ReadTimeout", "RemoteDisconnected", "ProxyError", "JSONDecodeError")

def is_st_name(name):
    return "ST" in str(name).upper().replace(" ", "")

print(f"akshare_version={ak.__version__} daily={DAILY}")
# ---- 1) 深交所简称变更整表(一次) ----
try:
    df = ak.stock_info_sz_change_name(symbol="简称变更")
except Exception as e:
    msg = f"{type(e).__name__}: {e}"[:300]
    print(f"FAIL stock_info_sz_change_name {msg}")
    print(f"stopped={'立停' if any(m in msg for m in STOP) else '其它失败'} coverage=未核实 formal_pass=0")
    sys.exit(0)
print(f"OK stock_info_sz_change_name shape={df.shape} cols={list(df.columns)}")
recs = []  # (date, code, before, after, current)
for _, r in df.iterrows():
    recs.append((str(r["变更日期"])[:10], str(r["证券代码"]).zfill(6),
                 str(r["变更前简称"]), str(r["变更后简称"]), str(r["证券简称"])))
recs.sort()
dates = [r[0] for r in recs]
print(f"sz_table rows={len(recs)} date_min={dates[0]} date_max={dates[-1]} "
      f"codes={len(set(r[1] for r in recs))} "
      f"mainboard_rows={sum(1 for r in recs if r[1][:3] in SZ_MAIN)} "
      f"mainboard_codes={len(set(r[1] for r in recs if r[1][:3] in SZ_MAIN))}")
by_code = defaultdict(list)
for d, c, b, a, cur in recs:
    by_code[c].append((d, b, a))

def latest_le(code, date):
    lst = by_code.get(code)
    if not lst: return None
    i = bisect.bisect_right([x[0] for x in lst], date) - 1
    return lst[i] if i >= 0 else None

# ---- 2) 本地日线: 12-08已知isST + 12-09后缺口行 ----
known_1208, gap_rows = {}, []
empty_cnt = Counter(); per_day = Counter(); per_day_sz = Counter(); per_day_sh = Counter()
with gzip.open(DAILY, "rt", newline="") as f:
    for row in csv.DictReader(f):
        d, code = row["date"], row["code"].zfill(6)
        if d == LAST_KNOWN and row["isST"] not in ("", None):
            known_1208[code] = int(float(row["isST"]))
        if d >= GAP_START:
            gap_rows.append((d, code))
            per_day[d] += 1
            if code[:3] in SZ_MAIN: per_day_sz[d] += 1
            elif code[:3] in SH_MAIN: per_day_sh[d] += 1
            for fld in ("isST", "amount", "turnover"):
                if row[fld] in ("", None): empty_cnt[fld] += 1
gap_days = sorted(per_day)
print(f"gap_start={GAP_START} gap_days={gap_days} gap_rows_total={len(gap_rows)}")
for d in gap_days:
    print(f"  day {d} rows={per_day[d]} sz_main={per_day_sz[d]} sh_main={per_day_sh[d]} other={per_day[d]-per_day_sz[d]-per_day_sh[d]}")
print(f"gap_empty isST={empty_cnt['isST']} amount={empty_cnt['amount']} turnover={empty_cnt['turnover']} /{len(gap_rows)}")
print(f"known_{LAST_KNOWN} codes={len(known_1208)} isST1={sum(known_1208.values())} "
      f"sz_codes={sum(1 for c in known_1208 if c[:3] in SZ_MAIN)} "
      f"sz_isST1={sum(v for c, v in known_1208.items() if c[:3] in SZ_MAIN)} "
      f"sh_codes={sum(1 for c in known_1208 if c[:3] in SH_MAIN)} "
      f"sh_isST1={sum(v for c, v in known_1208.items() if c[:3] in SH_MAIN)}")

sz_gap = [(d, c) for d, c in gap_rows if c[:3] in SZ_MAIN]
sh_gap = [(d, c) for d, c in gap_rows if c[:3] in SH_MAIN]
sz_codes = sorted(set(c for _, c in sz_gap))
print(f"sz_gap rows={len(sz_gap)} codes={len(sz_codes)} sh_gap rows={len(sh_gap)} codes={len(set(c for _,c in sh_gap))} "
      f"sz_share_of_gap={len(sz_gap)/len(gap_rows):.4f}")

# ---- 3) 覆盖率(行级+代码级) ----
def cover(rows):
    n = len(rows); ever = le_date = le_known = event_to_date = never = future_only = 0
    implied_st = 0
    for d, c in rows:
        lst = by_code.get(c)
        if not lst:
            never += 1; continue
        ever += 1
        lat = latest_le(c, d)
        if lat:
            le_date += 1
            if is_st_name(lat[2]): implied_st += 1
        else:
            future_only += 1
        if latest_le(c, LAST_KNOWN): le_known += 1
        if any(LAST_KNOWN < x[0] <= d for x in lst): event_to_date += 1
    return dict(n=n, ever=ever, le_date=le_date, le_known=le_known,
                event_to_date=event_to_date, never=never, future_only=future_only,
                implied_st=implied_st)
rc = cover(sz_gap)
print(f"COVER_rows sz_gap n={rc['n']} ever_in_table={rc['ever']}({rc['ever']/rc['n']:.4f}) "
      f"latest_le_gapdate={rc['le_date']}({rc['le_date']/rc['n']:.4f}) "
      f"latest_le_{LAST_KNOWN}={rc['le_known']}({rc['le_known']/rc['n']:.4f}) "
      f"event_in_gap_to_date={rc['event_to_date']} never_in_table={rc['never']}({rc['never']/rc['n']:.4f}) "
      f"future_only={rc['future_only']} implied_isST1_rows={rc['implied_st']}")
cc = cover([(gap_days[-1], c) for c in sz_codes])
print(f"COVER_codes(at {gap_days[-1]}) n={cc['n']} ever={cc['ever']}({cc['ever']/cc['n']:.4f}) "
      f"latest_le_date={cc['le_date']}({cc['le_date']/cc['n']:.4f}) never={cc['never']}({cc['never']/cc['n']:.4f}) "
      f"implied_isST1_codes={cc['implied_st']}")
for d in gap_days:
    rows = [(dd, c) for dd, c in sz_gap if dd == d]; x = cover(rows)
    print(f"  cover {d} n={x['n']} latest_le_date={x['le_date']}({x['le_date']/x['n']:.4f}) never={x['never']} event_to_date={x['event_to_date']} impliedST={x['implied_st']}")

# ---- 4) 校验: 表推断(<=12-08最新后简称含ST) vs 本地12-08已知isST(深市) ----
agree = disagree = no_rec = 0; dis_list = []; norec_st = Counter()
for c, v in sorted(known_1208.items()):
    if c[:3] not in SZ_MAIN: continue
    lat = latest_le(c, LAST_KNOWN)
    if not lat:
        no_rec += 1; norec_st[v] += 1; continue
    imp = 1 if is_st_name(lat[2]) else 0
    if imp == v: agree += 1
    else:
        disagree += 1; dis_list.append((c, v, imp, lat))
tot = agree + disagree
print(f"VALIDATE_{LAST_KNOWN}_sz agree={agree} disagree={disagree} rate={agree/tot:.4f} "
      f"no_record_le_date={no_rec} norec_known_isST={dict(norec_st)}")
for c, v, imp, lat in dis_list[:30]:
    print(f"  DISAGREE {c} known_isST={v} implied={imp} latest_change={lat[0]} {lat[1]}->{lat[2]}")
# 无记录代码在缺口中的行数/其12-08状态
never_codes = [c for c in sz_codes if c not in by_code]
print(f"never_codes={len(never_codes)} sample={never_codes[:20]} "
      f"never_known1208_isST={dict(Counter(known_1208.get(c, -1) for c in never_codes))}")

# ---- 5) 缺口期事件清单(>=12-09) ----
def classify(b, a):
    bs, as_ = is_st_name(b), is_st_name(a)
    if not bs and as_: return "戴帽"
    if bs and not as_: return "摘帽"
    if bs and as_: return "ST内变更"
    return "非ST更名"
ev_all = [r for r in recs if r[0] >= GAP_START]
ev_main = [r for r in ev_all if r[1][:3] in SZ_MAIN]
print(f"EVENTS>={GAP_START} table_all={len(ev_all)} sz_main={len(ev_main)} "
      f"class_all={dict(Counter(classify(r[2], r[3]) for r in ev_all))} "
      f"class_main={dict(Counter(classify(r[2], r[3]) for r in ev_main))}")
gap_code_set = set(c for _, c in gap_rows)
for d, c, b, a, cur in ev_all:
    print(f"  EVENT {d} {c} main={c[:3] in SZ_MAIN} {classify(b,a)} {b}->{a} "
          f"in_gap_rows={c in gap_code_set} known1208_isST={known_1208.get(c, '无行/未核实')}")
# 缺口前一周对照(事件密度)
ev_prev = [r for r in recs if "2026-12-01" <= r[0] < GAP_START]
print(f"EVENTS_2026-12-01..12-08 table_all={len(ev_prev)} sz_main={sum(1 for r in ev_prev if r[1][:3] in SZ_MAIN)} "
      f"class_main={dict(Counter(classify(r[2],r[3]) for r in ev_prev if r[1][:3] in SZ_MAIN))}")
for d, c, b, a, cur in ev_prev:
    if c[:3] in SZ_MAIN:
        print(f"  PREV_EVENT {d} {c} {classify(b,a)} {b}->{a} known1208_isST={known_1208.get(c,'无行/未核实')}")

# ---- 6) 对账: 12-08已知深市ST只数 vs 缺口推断只数 ----
sz_known_st = sorted(c for c, v in known_1208.items() if v == 1 and c[:3] in SZ_MAIN)
missing_from_gap = [c for c in sz_known_st if c not in set(sz_codes)]
known_not_gap = sorted(c for c in known_1208 if c[:3] in SZ_MAIN and c not in set(sz_codes))
gap_not_known = sorted(c for c in sz_codes if c not in known_1208)
print(f"RECON sz_known1208_ST={len(sz_known_st)} implied_gap_ST_codes={cc['implied_st']} "
      f"knownST_missing_from_gap={missing_from_gap} known_sz_not_in_gap={known_not_gap} "
      f"gap_sz_not_in_known1208={gap_not_known}")
print(f"freshness sz_table_max={dates[-1]} gap_last_day={gap_days[-1]} "
      f"events_after_table_max=未核实(表未覆盖{gap_days[-1]}当日变更)")
print("backfill=0 unfreeze=0 paper_HOLD=0/30 formal_pass=0")
print("conclusion=见report.md(只读覆盖实证 不回填不解冻 formal_pass=0)")
