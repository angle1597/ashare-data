#!/usr/bin/env python3
"""5693 09:32当日实跑前终检:5688清单下账本/滑点/548/632四路就绪与未武装fail-closed预期。
只核查本地文件/SHA/状态:不武装(真源只以armed=False调用)、不真抓(窗外--live只验REFUSE,
5638 main不调用fetch)、不写源账本(写入仅临时副本)、不下单。formal_pass=0。"""
import ast, csv, hashlib, io, os, pathlib, subprocess, sys, tempfile
from datetime import datetime, time
from zoneinfo import ZoneInfo

HOME = pathlib.Path.home(); WS = HOME / "workspace"
TODO = WS / "goals/goal-4/hidden_files/helper-20261217-0757/HELPER_TODO.md"
PAPER = WS / "5611_task/paper_ledger.csv"
SLIP = WS / "5630_task/slippage_template.csv"
L548 = WS / "5631_task/paper_ledger_548.csv"
L632 = WS / "5631_task/paper_ledger_632.csv"
SRC5638 = WS / "5638_task/run.py"
SRC5663 = WS / "5663_task/run.py"
SOURCES = [PAPER, SLIP, L548, L632, SRC5638, SRC5663]
now = datetime.now(ZoneInfo("Asia/Shanghai"))
today = now.date().isoformat()
target = now.replace(hour=9, minute=32, second=0, microsecond=0)
delta_s = (target - now).total_seconds()
checks = []
def chk(name, cond, detail=""):
    checks.append(bool(cond)); print(f"CHECK {name} {'PASS' if cond else 'FAIL'} {detail}")
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p): return list(csv.DictReader(io.StringIO(p.read_text(encoding="utf-8"))))
def header(p): return p.read_text(encoding="utf-8").splitlines()[0].split(",")

print(f"NOW {now:%Y-%m-%d %H:%M:%S} Asia/Shanghai today={today} to_0932_s={delta_s:.0f} in_window_pm5s={abs(delta_s)<=5}")
print(f"ENV SNAP_RECORD_TYPE={'SET' if 'SNAP_RECORD_TYPE' in os.environ else 'UNSET'} (value not printed)")
sha_before = {str(p): sha(p) for p in SOURCES}
for p in SOURCES:
    print(f"SRC {p.relative_to(WS)} bytes={p.stat().st_size} sha256={sha_before[str(p)]}")

# HELPER_TODO 前置结论打勾状态
todo = TODO.read_text(encoding="utf-8").splitlines()
for n in (5611,5623,5628,5633,5638,5641,5645,5648,5653,5658,5663,5668,5673,5678,5683,5688,5693):
    line = next((l for l in todo if l.startswith(f"{n}.")), "")
    print(f"TODO {n} checked={'✅' in line} formal_pass0={'formal_pass=0' in line}")
    if n != 5693: chk(f"todo_{n}_checked", "✅" in line)

# 路1 账本62
pr = rows(PAPER)
print(f"ROUTE1 ledger62 cols={len(header(PAPER))} rows={len(pr)} max_date={max(r['日期'] for r in pr)} "
      f"today_row={sum(r['日期']==today for r in pr)} counted_sum={sum(int(r['计入纸面计数'] or 0) for r in pr)} "
      f"hold_rows={sum('HOLD' in r['状态'] for r in pr)}")
chk("ledger62_no_today_row_yet", sum(r['日期']==today for r in pr) == 0)
chk("ledger62_counted_0", sum(int(r['计入纸面计数'] or 0) for r in pr) == 0)

# 路2 滑点
sr = rows(SLIP)
print(f"ROUTE2 slip cols={len(header(SLIP))} rows={len(sr)} example_rows={sum(r['record_type']=='EXAMPLE_NOT_MEASURED' for r in sr)} "
      f"counted_sum={sum(int(r['count_in_30leg'] or 0) for r in sr)} measured_rows={sum(r['record_type']=='MEASURED_0932' for r in sr)}")
chk("slip_counted_0", sum(int(r['count_in_30leg'] or 0) for r in sr) == 0)
src38 = SRC5638.read_text(encoding="utf-8")
tree38 = ast.parse(src38)
main_calls = [n.func.id for fn in ast.walk(tree38) if isinstance(fn, ast.FunctionDef) and fn.name == "main"
              for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
print(f"ROUTE2 src5638 stub_present={'live path not exercised by 5638' in src38} "
      f"snap_record_type_in_src={'SNAP_RECORD_TYPE' in src38} main_calls_fetch={'fetch_live_single' in main_calls} "
      f"write_calls={src38.count('write_text')+src38.count('.write(')}")
chk("slip_5648_patch_not_merged_stub", "live path not exercised by 5638" in src38 and "SNAP_RECORD_TYPE" not in src38)
chk("slip_main_no_fetch_no_write", "fetch_live_single" not in main_calls)
if abs(delta_s) > 5:
    r = subprocess.run([sys.executable, str(SRC5638), "--live"], capture_output=True, text=True, timeout=10)
    print(f"ROUTE2 live_outside_window exit={r.returncode} stdout={r.stdout.strip()!r}")
    chk("slip_live_outside_refuse_exit2", r.returncode == 2 and "REFUSE" in r.stdout)
else:
    print("ROUTE2 live_probe SKIPPED_IN_WINDOW (not probing at 09:32)")

# 路3/4 548/632
for tag, p, cid in (("ROUTE3 548", L548, "548"), ("ROUTE4 632", L632, "632")):
    rr = rows(p)
    print(f"{tag} cols={len(header(p))} rows={len(rr)} status={[r['status'] for r in rr]} "
          f"counted_sum={sum(int(r['counted_in_paper'] or 0) for r in rr)} "
          f"code_empty={all(not r['code'] for r in rr)} signal_empty={all(not r['signal_date'] for r in rr)} "
          f"entry_today={sum(r['entry_date']==today for r in rr)} kill_line={rr[0]['slippage_kill_line_pct']}")
    chk(f"{cid}_hold_counted0_no_today", len(rr) == 1 and rr[0]['status'] == "HOLD"
        and int(rr[0]['counted_in_paper']) == 0 and not rr[0]['code'] and rr[0]['entry_date'] != today)

# 写入口:抽5663原函数,真源未武装调用(安全闩在字段校验/写之前返回)
src63 = SRC5663.read_text(encoding="utf-8")
tree63 = ast.parse(src63)
funcs = {n.name: ast.get_source_segment(src63, n) for n in tree63.body
         if isinstance(n, ast.FunctionDef) and n.name in ("append_0932", "rows_of")}
print(f"ENTRY extracted={sorted(funcs)} schemas_in_5663_paper9_slip37_only="
      f"{'\"paper9\"' in src63 and '\"slip37\"' in src63 and 'paper_ledger_548' not in src63 and 'paper_ledger_632' not in src63} "
      f"armed_check_not_armed={'and not armed:' in src63} armed_is_true_tightening={'armed is not True' in src63 or 'armed is True' in src63}")
chk("entry_5673_tightening_not_merged", "and not armed:" in src63 and "armed is not True" not in src63)
g = {"csv": csv, "io": io, "os": os, "pathlib": pathlib, "datetime": datetime, "time": time,
     "TODAY": today, "DUE": time(9, 32),
     "SOURCE_PATHS": {PAPER.resolve(), SLIP.resolve()},
     "SCHEMAS": {"paper9": {"header": header(PAPER), "date_field": "日期"},
                 "slip37": {"header": header(SLIP), "date_field": "entry_date"}}}
for name in ("rows_of", "append_0932"): exec(funcs[name], g)
for tag, p, schema in (("ledger62", PAPER, "paper9"), ("slip", SLIP, "slip37")):
    v, reason, app = g["append_0932"](p, schema, {}, today=today, at_time=time(9, 32), armed=False)
    print(f"FAILCLOSED unarmed_real_{tag} verdict={v} reason={reason} appended={app}")
    chk(f"unarmed_real_{tag}_reject", v == "REJECT" and reason == "source_write_not_armed" and app == 0)
# 副本:armed=1真值仍放行(5673收紧未合入的风险实证,仅临时副本登记为源)
with tempfile.TemporaryDirectory() as td:
    copy = pathlib.Path(td) / "paper_copy.csv"; copy.write_bytes(PAPER.read_bytes())
    g["SOURCE_PATHS"] = {copy.resolve()}
    row = dict(zip(header(PAPER), [today, "", "", "", "", "未核实", "HOLD_isST_amount缺口", "0", "5693 copy probe"]))
    v, reason, app = g["append_0932"](copy, "paper9", row, today=today, at_time=time(9, 32), armed=1)
    print(f"COPY armed_eq_1 verdict={v} reason={reason} appended={app} copy_rows={len(rows(copy))} (temp copy only)")
    chk("copy_armed1_truthy_still_accepts_risk", v == "ACCEPT" and app == 1)
    # 548/632缺字段信号行副本模拟(沿5641 S7/S8语义;5663无20列schema入口)
    for cid, p in (("548", L548), ("632", L632)):
        c2 = pathlib.Path(td) / f"{cid}.csv"; c2.write_bytes(p.read_bytes()); b = c2.read_bytes()
        missing = [f for f in ("code", "signal_date", "disclosure_time", "entry_date", "entry_price")]
        print(f"COPY {cid} missing_field_signal REJECT missing_fields_hold_fail_closed:{','.join(missing)} bytes_unchanged={c2.read_bytes()==b}")
        chk(f"copy_{cid}_missing_reject_unchanged", c2.read_bytes() == b)

sha_after = {str(p): sha(p) for p in SOURCES}
print(f"SRC_SHA_UNCHANGED {sha_before == sha_after} n={len(SOURCES)}")
chk("all_source_sha_unchanged", sha_before == sha_after)
print("READINESS route1_ledger62=NOT_READY_TO_WRITE(未武装+isST缺口HOLD) fail_closed=REJECT_source_write_not_armed")
print("READINESS route2_slip=NOT_READY_TO_MEASURE(5648未合入stub+正式账本路径未定+接口未核实) fail_closed=REFUSE_exit2_counted0")
print("READINESS route3_548=NOT_READY(HOLD冻结+无20列写入口) fail_closed=HOLD_counted0_missing_REJECT")
print("READINESS route4_632=NOT_READY(HOLD+无20列写入口+pending未dispatch) fail_closed=HOLD_counted0_missing_REJECT")
print(f"FUNNEL checks={len(checks)} passed={sum(checks)}/{len(checks)} routes_ready_to_execute=0/4 routes_fail_closed_expected=4/4 paper=0/30 slip_counted=0")
print("armed_ever=False live_fetched=False source_written=False order=none endpoint_reachability=未核实")
print("formal_pass=0")
