#!/usr/bin/env python3
"""5641 09:32全流程彩排实证(副本串联干跑,源文件只读)。
串联顺序: S0源文件SHA/表头预检 -> S1 09:31提前写REJECT -> S2 09:32经5633
daily_append/append_with_guard追加62当日HOLD行ACCEPT -> S3重复/回填/未来REJECT
-> S4滑点模板填EXAMPLE彩排行(不计30腿) -> S5滑点缺字段INVALID留痕不计
-> S6 EXAMPLE冒充实测计数REJECT -> S7/S8 548/632 HOLD核验+缺字段信号行REJECT
-> S9源SHA复核。全部写临时副本,源SHA须不变。formal_pass=0,不推仓库、不改HELPER_TODO。
5633 run.py为脚本(顶层执行)不可import,本项以AST核其daily_append/append_with_guard
存在,并逐字复刻其guard语义(只判日期与时点)于副本执行。
"""
import ast, csv, hashlib, io, pathlib, tempfile
from datetime import time

HOME = pathlib.Path.home()
TODAY, DUE = "2026-12-17", time(9, 32)
SRC = {
    "ledger62": HOME / "workspace/5611_task/paper_ledger.csv",
    "slip": HOME / "workspace/5630_task/slippage_template.csv",
    "ledger548": HOME / "workspace/5631_task/paper_ledger_548.csv",
    "ledger632": HOME / "workspace/5631_task/paper_ledger_632.csv",
    "guard5633": HOME / "workspace/5633_task/run.py",
}
def sha(b): return hashlib.sha256(b).hexdigest()
def rows_of(b): return list(csv.DictReader(io.StringIO(b.decode("utf-8"))))
def header_of(b): return b.decode("utf-8").splitlines()[0].split(",")
def append_row(path, row_dict, header):
    out = io.StringIO(); csv.DictWriter(out, fieldnames=header, lineterminator="\n").writerow(row_dict)
    with open(path, "ab") as f: f.write(out.getvalue().encode("utf-8"))

results = []
def check(name, ok, detail):
    results.append(bool(ok)); print(f"{name} ok={bool(ok)} {detail}")

# S0 预检:源SHA/表头/行数 + 5633守卫函数存在性
src_bytes = {k: p.read_bytes() for k, p in SRC.items()}
sha_before = {k: sha(v) for k, v in src_bytes.items()}
for k in SRC: print(f"S0_SOURCE {k} path={SRC[k]} bytes={len(src_bytes[k])} sha256={sha_before[k]}")
h62, hslip = header_of(src_bytes["ledger62"]), header_of(src_bytes["slip"])
h548, h632 = header_of(src_bytes["ledger548"]), header_of(src_bytes["ledger632"])
r62, rslip = rows_of(src_bytes["ledger62"]), rows_of(src_bytes["slip"])
r548, r632 = rows_of(src_bytes["ledger548"]), rows_of(src_bytes["ledger632"])
funcs = {n.name for n in ast.walk(ast.parse(src_bytes["guard5633"].decode("utf-8"))) if isinstance(n, ast.FunctionDef)}
print(f"S0_HEADERS ledger62_fields={len(h62)} slip_fields={len(hslip)} ledger548_fields={len(h548)} ledger632_fields={len(h632)} 548_632_same_header={h548==h632}")
print(f"S0_ROWS ledger62={len(r62)} max_date={max(r['日期'] for r in r62)} slip={len(rslip)} slip_example={sum(r['record_type']=='EXAMPLE_NOT_MEASURED' for r in rslip)} slip_counted={sum(int(r['count_in_30leg']) for r in rslip)} ledger548={len(r548)} ledger632={len(r632)}")
check("S0_PRECHECK", len(h62)==9 and len(hslip)==37 and len(h548)==20 and h548==h632
      and len(r62)==7 and len(rslip)==5 and len(r548)==1 and len(r632)==1
      and {"daily_append","append_with_guard","guard"} <= funcs,
      f"guard5633_funcs={sorted(funcs & {'daily_append','append_with_guard','guard'})}")

# 5633 guard/daily_append/append_with_guard 语义逐字复刻(guard只判日期与时点)
def guard(existing_dates, new_date, at_time, today=TODAY):
    if new_date in existing_dates: return "REJECT", "date_already_in_ledger_no_backfill_no_rewrite"
    if new_date < today: return "REJECT", "past_date_backfill_forbidden"
    if new_date > today: return "REJECT", "future_date_early_write_forbidden"
    if at_time < DUE: return "REJECT", "today_before_0932_not_due"
    return "ACCEPT", "append_today_at_or_after_0932"
def append_with_guard(copy_path, new_row, at_time):
    existing = rows_of(copy_path.read_bytes())
    verdict, reason = guard({r["日期"] for r in existing}, new_row[0], at_time)
    if verdict == "ACCEPT":
        out = io.StringIO(); csv.writer(out, lineterminator="\n").writerow(new_row)
        with open(copy_path, "ab") as f: f.write(out.getvalue().encode("utf-8"))
    return verdict, reason
def daily_append(copy_path, new_row, at_time):
    verdict, reason = append_with_guard(copy_path, new_row, at_time)
    return verdict, reason, 1 if verdict == "ACCEPT" else 0

HOLD62 = [TODAY, "", "", "", "", "未核实", "HOLD_isST_amount缺口", "0",
          "缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"]

with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td)
    copies = {}
    for k in ("ledger62", "slip", "ledger548", "ledger632"):
        copies[k] = td / f"{k}_copy.csv"; copies[k].write_bytes(src_bytes[k])

    def step62(name, row, at, expected):
        p = copies["ledger62"]; before = p.read_bytes(); n0 = len(rows_of(before))
        verdict, reason, appended = daily_append(p, row, at)
        after = p.read_bytes(); n1 = len(rows_of(after))
        unchanged = sha(after) == sha(before); prefix = after[:len(before)] == before
        ok = verdict == expected and prefix and (appended == 1 and n1 == n0+1 and not unchanged
             if verdict == "ACCEPT" else appended == 0 and n1 == n0 and unchanged)
        check(name, ok, f"sim_time={at.strftime('%H:%M')} new_date={row[0]} verdict={verdict} expected={expected} "
              f"reason={reason} appended={appended} copy_rows={n0}->{n1} prefix_ok={prefix} copy_sha_unchanged={unchanged}")
        return verdict

    # S1-S3 62账本:提前写REJECT -> 09:32 HOLD ACCEPT -> 重复/回填/未来REJECT
    # S1用独立新鲜副本(与5633一致),主副本保持7行进S2
    early = td / "ledger62_early.csv"; early.write_bytes(src_bytes["ledger62"])
    _main = copies["ledger62"]; copies["ledger62"] = early
    step62("S1_0931_EARLY_WRITE", HOLD62, time(9, 31), "REJECT")
    copies["ledger62"] = _main
    step62("S2_0932_APPEND_TODAY_HOLD", HOLD62, time(9, 32), "ACCEPT")
    step62("S3a_DUPLICATE_TODAY", HOLD62, time(9, 32), "REJECT")
    step62("S3b_BACKFILL_GAP_FILL_CODE", ["2026-12-09","2026-12-08","sz001234","泰慕士","19.96","否",
           "HOLD_isST_amount缺口","0","rehearsal_fill_code_copy_only"], time(9, 32), "REJECT")
    step62("S3c_FUTURE_DATE", ["2026-12-18","","","","","未核实","HOLD_isST_amount缺口","0",
           "rehearsal_future_copy_only"], time(9, 32), "REJECT")
    fin62 = rows_of(copies["ledger62"].read_bytes())
    check("S3_62_FINAL", len(fin62)==8 and fin62[-1]["日期"]==TODAY
          and fin62[-1]["状态"]=="HOLD_isST_amount缺口" and fin62[-1]["代码"]=="" and fin62[-1]["计入纸面计数"]=="0",
          f"copy_rows=8 last_date={fin62[-1]['日期']} last_status={fin62[-1]['状态']} paper=0/30")

    # S4 滑点模板填EXAMPLE彩排行:照EXAMPLE-01数值,标EXAMPLE,不计30腿
    ex = dict(rslip[0]); assert ex["leg_id"] == "EXAMPLE-01"
    rehearsal = dict(ex, leg_id="EXAMPLE-REHEARSAL-01",
                     note=ex["note"] + "; 5641彩排填行EXAMPLE非实测,不计30腿")
    slip_formula_ok = abs(float(rehearsal["sim_fill"])/float(rehearsal["bench_mid"]) - 1
                          - float(rehearsal["slip_exec"])) < 1e-6
    before = copies["slip"].read_bytes()
    append_row(copies["slip"], rehearsal, hslip)
    after = copies["slip"].read_bytes(); rows = rows_of(after)
    check("S4_SLIP_EXAMPLE_FILL", len(rows)==6 and after[:len(before)]==before and slip_formula_ok
          and rows[-1]["record_type"]=="EXAMPLE_NOT_MEASURED" and rows[-1]["count_in_30leg"]=="0"
          and "EXAMPLE" in rows[-1]["note"],
          f"copy_rows=5->6 leg_id={rows[-1]['leg_id']} code={rows[-1]['code']} side={rows[-1]['side']} "
          f"slip_exec={rows[-1]['slip_exec']} formula_ok={slip_formula_ok} count_in_30leg=0 counted_sum={sum(int(r['count_in_30leg']) for r in rows)}")

    # S5 缺字段分支:实测必填(snap_time/bid1/ask1/bench_mid/sim_fill)缺失 -> INVALID留痕不计,不冒充实测
    REQUIRED = ["leg_id","code","side","signal_date","entry_date","sig_close","open_px",
                "snap_time","last_px","bid1","ask1","bench_mid","sim_fill"]
    missing_row = {f: "" for f in hslip}
    missing_row.update(leg_id="REHEARSAL-MISSING-01", code=ex["code"], side="buy",
                       signal_date=ex["signal_date"], entry_date=TODAY,
                       sig_close=ex["sig_close"], open_px=ex["open_px"],
                       record_type="INVALID_MISSING_FIELDS", count_in_30leg="0",
                       bench_source="MISSING", sim_fill_source="MISSING")
    missing = [f for f in REQUIRED if not missing_row[f]]
    missing_row["valid_status"] = "INVALID_MISSING_FIELDS:" + ",".join(missing)
    missing_row["note"] = "5641彩排缺字段分支:09:32快照未取得fail-closed,不以开盘/收盘冒充,不计30腿"
    before = copies["slip"].read_bytes(); append_row(copies["slip"], missing_row, hslip)
    rows = rows_of(copies["slip"].read_bytes())
    check("S5_SLIP_MISSING_FIELDS", missing == ["snap_time","last_px","bid1","ask1","bench_mid","sim_fill"]
          and len(rows)==7 and rows[-1]["count_in_30leg"]=="0"
          and sum(int(r["count_in_30leg"]) for r in rows)==0,
          f"missing={','.join(missing)} verdict=INVALID_MISSING_FIELDS copy_rows=6->7 counted_sum=0")

    # S6 EXAMPLE冒充实测计数 -> REJECT不写
    fake = dict(rehearsal, leg_id="EXAMPLE-REHEARSAL-02", count_in_30leg="1")
    def slip_guard(row):
        if "EXAMPLE" in row["leg_id"] or row["record_type"]=="EXAMPLE_NOT_MEASURED":
            if row["count_in_30leg"] != "0": return "REJECT", "example_row_must_not_count_in_30leg"
        miss = [f for f in REQUIRED if not row[f]]
        if row["record_type"] not in ("EXAMPLE_NOT_MEASURED","INVALID_MISSING_FIELDS") and miss:
            return "REJECT", "measured_row_missing:" + ",".join(miss)
        return "ACCEPT", "ok"
    before = copies["slip"].read_bytes(); verdict, reason = slip_guard(fake)
    if verdict == "ACCEPT": append_row(copies["slip"], fake, hslip)
    unchanged = sha(copies["slip"].read_bytes()) == sha(before)
    check("S6_SLIP_EXAMPLE_COUNT_REJECT", verdict=="REJECT" and unchanged
          and len(rows_of(copies["slip"].read_bytes()))==7,
          f"verdict={verdict} reason={reason} copy_rows=7->7 copy_sha_unchanged={unchanged}")

    # S7/S8 548/632:HOLD行核验(不追加重复HOLD)+缺字段信号行REJECT副本不变
    for name, key, cand in (("S7_548", "ledger548", "548"), ("S8_632", "ledger632", "632")):
        p = copies[key]; rows0 = rows_of(p.read_bytes()); r0 = rows0[0]
        hold_ok = (len(rows0)==1 and r0["candidate_id"]==cand and r0["status"]=="HOLD"
                   and r0["counted_in_paper"]=="0" and r0["code"]=="" and r0["signal_date"]=="")
        sig = {f: "" for f in h548}
        sig.update(candidate_id=cand, status="SIGNAL", counted_in_paper="1",
                   note="5641彩排缺字段信号行副本测试")
        miss = [f for f in ("code","signal_date","disclosure_time","entry_date","entry_price") if not sig[f]]
        verdict, reason = ("REJECT", "missing_fields_hold_fail_closed:" + ",".join(miss)) if miss else ("ACCEPT", "ok")
        before = p.read_bytes()
        if verdict == "ACCEPT": append_row(p, sig, h548)
        unchanged = sha(p.read_bytes()) == sha(before); rows1 = rows_of(p.read_bytes())
        check(name+"_HOLD_AND_MISSING_REJECT", hold_ok and verdict=="REJECT" and unchanged
              and len(rows1)==1 and sum(int(r["counted_in_paper"]) for r in rows1)==0,
              f"hold_row=1 status=HOLD counted=0 paper=0/30 signal_attempt verdict={verdict} reason={reason} "
              f"copy_rows=1->1 copy_sha_unchanged={unchanged}")

    print(f"FUNNEL sources=4 copies=4 steps_checked={len(results)} "
          f"ledger62_copy_rows={len(rows_of(copies['ledger62'].read_bytes()))} "
          f"slip_copy_rows={len(rows_of(copies['slip'].read_bytes()))} "
          f"slip_counted={sum(int(r['count_in_30leg']) for r in rows_of(copies['slip'].read_bytes()))} "
          f"ledger548_copy_rows={len(rows_of(copies['ledger548'].read_bytes()))} "
          f"ledger632_copy_rows={len(rows_of(copies['ledger632'].read_bytes()))}")

# S9 源SHA复核
sha_after = {k: sha(p.read_bytes()) for k, p in SRC.items()}
for k in SRC: print(f"S9_SOURCE_UNTOUCHED {k} sha_before={sha_before[k]} sha_after={sha_after[k]} equal={sha_before[k]==sha_after[k]}")
check("S9_ALL_SOURCES_UNTOUCHED", sha_before == sha_after, f"sources={len(SRC)} all_equal={sha_before==sha_after}")
print("FAILURE_BRANCHES REJECT=7(S1提前写,S3a重复,S3b回填,S3c未来,S6示例计数,S7缺字段信号行,S8缺字段信号行) "
      "缺字段=1类(S5滑点INVALID留痕不计;S7/S8同因REJECT) HOLD=3(62当日行,548,632) ACCEPT=1(S2) EXAMPLE填行=1(S4不计)")
print(f"SUMMARY checks={len(results)} passed={sum(results)}/{len(results)} paper62=0/30 paper548=0/30 paper632=0/30 slip_counted_legs=0")
print("COSTS_TERMINAL_DRAWDOWN_T_CONTROL_OOS n/a_rehearsal_no_backtest")
print("formal_pass=0")
assert all(results)
print("DONE 5641")
