#!/usr/bin/env python3
"""5698 09:32当日fail-closed留痕实证:5693就绪0/4下四路预期留痕行模板+事后核对清单副本干跑。
只干跑:模板只写临时副本trace,清单只查临时副本;不武装(不调用append)、不真抓(不联网/不--live)、
不写源账本(源只读+SHA前后核)。formal_pass=0。"""
import csv, hashlib, io, pathlib, tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

WS = pathlib.Path.home() / "workspace"
SRC = {"ledger62": WS/"5611_task/paper_ledger.csv", "slip": WS/"5630_task/slippage_template.csv",
       "548": WS/"5631_task/paper_ledger_548.csv", "632": WS/"5631_task/paper_ledger_632.csv"}
now = datetime.now(ZoneInfo("Asia/Shanghai")); today = now.date().isoformat()
checks = []
def chk(name, cond, detail=""):
    checks.append(bool(cond)); print(f"CHECK {name} {'PASS' if cond else 'FAIL'} {detail}")
def sha(b): return hashlib.sha256(b).hexdigest()
EXPECTED_SHA = {  # 5693 output.txt 记录值,事后真查以此为基准(非运行时自证)
 "ledger62": "119bcbc0d4b71a360325c88ff08421ca109b4a303b6a7d61b0d0ca1771082e4c",
 "slip": "1a7b42bd00353d3612b68875486f15b016932c053684c0c22461ee56d9e8a453",
 "548": "d6b98f2530f2c57100064a0eb4a68c4f8eab997586cae647e586b3e94175903a",
 "632": "eb49544162335609c1787f7cbc6649497b68a4955f41bf7d2c2dcfa8aaf4c97c"}
def rows(b): return list(csv.DictReader(io.StringIO(b.decode("utf-8"))))

print(f"NOW {now:%Y-%m-%d %H:%M:%S} Asia/Shanghai today={today} readiness_from_5693=0/4")
src_bytes = {k: p.read_bytes() for k, p in SRC.items()}
for k, p in SRC.items(): print(f"SRC {k} {p.relative_to(WS)} bytes={len(src_bytes[k])} sha256={sha(src_bytes[k])}")

# 四路预期留痕行模板(5693未武装fail-closed预期;{today}当日替换,其余逐字)
TEMPLATES = [
 ("route1_ledger62", f"{today} 09:32 route=ledger62 verdict=REJECT reason=source_write_not_armed appended=0 today_row=0 counted_sum=0 paper=0/30 note=isST_amount缺口HOLD未武装不落账"),
 ("route2_slip",     f"{today} 09:32 route=slip verdict=REFUSE reason=live_outside_or_stub_not_merged exit=2 measured_today=0 counted_sum=0 note=5648补丁未合入正式账本路径未定接口未核实不真抓"),
 ("route3_548",      f"{today} 09:32 route=548 verdict=HOLD reason=missing_fields_hold_fail_closed:code,signal_date,disclosure_time,entry_date,entry_price appended=0 counted=0 paper=0/30 note=冻结至2027Q1无20列写入口"),
 ("route4_632",      f"{today} 09:32 route=632 verdict=HOLD reason=missing_fields_hold_fail_closed:code,signal_date,disclosure_time,entry_date,entry_price appended=0 counted=0 paper=0/30 note=当日新信号未核实无20列写入口"),
]
for name, line in TEMPLATES: print(f"TEMPLATE {name} | {line}")
chk("templates_4_routes", len(TEMPLATES) == 4 and all(today in l and "counted" in l for _, l in TEMPLATES))
chk("templates_no_counted_positive", all("counted_sum=0" in l or "counted=0" in l for _, l in TEMPLATES))

def checklist(copies, trace_lines):
    """事后核对清单(09:32后对账本+留痕执行);返回[(id,pass,detail)]。副本干跑与事后真查同一函数。"""
    out = []
    pr, sr = rows(copies["ledger62"]), rows(copies["slip"])
    out.append(("C01_ledger_today_row0", sum(r["日期"] == today for r in pr) == 0, f"today_row={sum(r['日期']==today for r in pr)}"))
    out.append(("C02_ledger_counted0", sum(int(r["计入纸面计数"] or 0) for r in pr) == 0, f"counted_sum={sum(int(r['计入纸面计数'] or 0) for r in pr)}"))
    mt = sum(r["record_type"] == "MEASURED_0932" and r["entry_date"] == today for r in sr)
    out.append(("C03_slip_measured_today0_counted0", mt == 0 and sum(int(r["count_in_30leg"] or 0) for r in sr) == 0, f"measured_today={mt}"))
    for cid in ("548", "632"):
        rr = rows(copies[cid])
        ok = len(rr) == 1 and rr[0]["status"] == "HOLD" and int(rr[0]["counted_in_paper"]) == 0 and rr[0]["entry_date"] != today
        out.append((f"C0{4 if cid=='548' else 5}_{cid}_hold_counted0", ok, f"rows={len(rr)} status={rr[0]['status']}"))
    routes = [l.split("route=")[1].split()[0] for l in trace_lines if "route=" in l]
    verdicts = [l.split("verdict=")[1].split()[0] for l in trace_lines if "verdict=" in l]
    out.append(("C06_trace_4routes_expected_verdicts",
                routes == ["ledger62", "slip", "548", "632"] and verdicts == ["REJECT", "REFUSE", "HOLD", "HOLD"],
                f"routes={routes} verdicts={verdicts}"))
    out.append(("C07_copies_sha_eq_5693_baseline", all(sha(copies[k]) == EXPECTED_SHA[k] for k in SRC), "n=4"))
    bad = [w for w in ("armed=True", "MEASURED_0932", "order=", "counted=1", "counted_sum=1") if any(w in l for l in trace_lines)]
    out.append(("C08_trace_no_armed_measured_order", not bad, f"bad={bad}"))
    return out

with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td)
    copies = {}
    for k, b in src_bytes.items():
        p = td / f"{k}.csv"; p.write_bytes(b); copies[k] = p.read_bytes()
    trace = td / "trace_0932.txt"; trace.write_text("\n".join(l for _, l in TEMPLATES) + "\n", encoding="utf-8")
    trace_lines = trace.read_text(encoding="utf-8").splitlines()
    print(f"DRYRUN trace_copy_lines={len(trace_lines)} copies_in_temp_only=True")
    res = checklist(copies, trace_lines)
    for cid, ok, detail in res:
        print(f"CHECKLIST {cid} {'PASS' if ok else 'FAIL'} {detail}"); chk(cid.lower(), ok)
    # 负对照:逐路篡改副本,清单须检出(证明清单非摆设;只改内存副本)
    tampers = {}
    t = dict(copies); t["ledger62"] = copies["ledger62"] + f"{today},,,,,未核实,HOLD,1,tamper\n".encode(); tampers["ledger62_counted1"] = (t, "C01")
    t = dict(copies); hdr = copies["slip"].decode().splitlines()[0].split(",")
    row = {h: "" for h in hdr}; row.update(entry_date=today, record_type="MEASURED_0932", count_in_30leg="1")
    buf = io.StringIO(); csv.DictWriter(buf, fieldnames=hdr).writeheader(); csv.DictWriter(buf, fieldnames=hdr).writerow(row)
    t["slip"] = copies["slip"] + buf.getvalue().splitlines()[1].encode() + b"\n"; tampers["slip_measured_today"] = (t, "C03")
    for cid in ("548", "632"):
        t = dict(copies); t[cid] = copies[cid].replace(b",HOLD,0,", b",OPEN,1,"); tampers[f"{cid}_open_counted1"] = (t, "C04" if cid == "548" else "C05")
    for name, (t, expect) in tampers.items():
        fails = [c for c, ok, _ in checklist(t, trace_lines) if not ok]
        print(f"NEGATIVE {name} detected_fails={fails} expect_contains={expect}")
        chk(f"negative_{name}_detected", any(f.startswith(expect) for f in fails))
    # 留痕缺一路负对照
    fails = [c for c, ok, _ in checklist(copies, trace_lines[:3]) if not ok]
    print(f"NEGATIVE trace_missing_route4 detected_fails={fails}")
    chk("negative_trace_missing_detected", any(f.startswith("C06") for f in fails))

sha_after = {k: sha(p.read_bytes()) for k, p in SRC.items()}
unchanged = all(sha_after[k] == sha(src_bytes[k]) for k in SRC)
print(f"SRC_SHA_UNCHANGED {unchanged} n=4"); chk("source_sha_unchanged", unchanged)
print(f"FUNNEL checks={len(checks)} passed={sum(checks)}/{len(checks)} templates=4 checklist_items=8 negative_controls=5 routes_ready=0/4 paper=0/30")
print("armed_ever=False live_fetched=False source_written=False order=none endpoint_reachability=未核实 actual_0932_trace=未核实(窗前干跑,事后以清单真查)")
print("formal_pass=0")
