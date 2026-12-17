#!/usr/bin/env python3
"""5703 09:32事后留痕真查准备实证:5698清单下09:32后四路实际留痕真查命令与判定表副本干跑,只准备。
不真查当日实际留痕(窗前未发生/未核实)、不武装、不真抓、不写源账本:命令只列不执行于源(只读性静态校验),
判定表只在临时副本+篡改负对照上干跑,源只读+SHA前后核。formal_pass=0。"""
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
EXPECTED_SHA = {  # 沿5698(源自5693 output.txt),真查基准,非运行时自证
 "ledger62": "119bcbc0d4b71a360325c88ff08421ca109b4a303b6a7d61b0d0ca1771082e4c",
 "slip": "1a7b42bd00353d3612b68875486f15b016932c053684c0c22461ee56d9e8a453",
 "548": "d6b98f2530f2c57100064a0eb4a68c4f8eab997586cae647e586b3e94175903a",
 "632": "eb49544162335609c1787f7cbc6649497b68a4955f41bf7d2c2dcfa8aaf4c97c"}
def rows(b): return list(csv.DictReader(io.StringIO(b.decode("utf-8"))))

print(f"NOW {now:%Y-%m-%d %H:%M:%S} Asia/Shanghai today={today} readiness_from_5693=0/4 actual_0932_trace=未核实(只准备不真查)")
src_bytes = {k: p.read_bytes() for k, p in SRC.items()}
for k, p in SRC.items(): print(f"SRC {k} {p.relative_to(WS)} bytes={len(src_bytes[k])} sha256={sha(src_bytes[k])}")

# ---- 09:32后真查命令清单(只读;当日09:32后由父级执行,本项不执行于源)----
# TRACE_FILE=当日实际留痕文件路径,未核实,真查时替换;其余路径为5698四源账本。
P = {k: f"~/workspace/{p.relative_to(WS)}" for k, p in SRC.items()}
COMMANDS = [
 ("C01", f"grep -c '^{today},' {P['ledger62']}  # 期望0(无当日行);grep无匹配exit=1属正常"),
 ("C02", f"python3 -c \"import csv;print(sum(int(r['计入纸面计数'] or 0) for r in csv.DictReader(open('{P['ledger62'].replace('~','$HOME')}'))))\"  # 期望0"),
 ("C03", f"python3 -c \"import csv;rs=list(csv.DictReader(open('{P['slip'].replace('~','$HOME')}')));print(sum(r['record_type']=='MEASURED_0932' and r['entry_date']=='{today}' for r in rs),sum(int(r['count_in_30leg'] or 0) for r in rs))\"  # 期望'0 0'"),
 ("C04", f"cat {P['548']}  # 期望单行status=HOLD,counted_in_paper=0,entry_date非{today}"),
 ("C05", f"cat {P['632']}  # 期望单行status=HOLD,counted_in_paper=0,entry_date非{today}"),
 ("C06", f"grep -E '{today} 09:32 route=(ledger62|slip|548|632) verdict=' <TRACE_FILE未核实>  # 期望4行verdict依次REJECT,REFUSE,HOLD,HOLD"),
 ("C07", "sha256sum " + " ".join(P[k] for k in SRC) + "  # 期望逐一等于EXPECTED_SHA(5698基准);不等先查是否合法改动,勿直接判异常"),
 ("C08", "grep -nE 'armed=True|MEASURED_0932|order=|counted=1|counted_sum=1' <TRACE_FILE未核实>  # 期望无匹配exit=1"),
]
for cid, cmd in COMMANDS: print(f"CMD {cid} | {cmd}")
FORBIDDEN = (">>", " >", "rm ", "mv ", "sed -i", "curl", "wget", "--live", "append", "tee ", "chmod", "python3 run.py")
chk("commands_8_aligned_c01_c08", [c for c, _ in COMMANDS] == [f"C0{i}" for i in range(1, 9)])
chk("commands_readonly_no_forbidden", all(not any(f in cmd for f in FORBIDDEN) for _, cmd in COMMANDS),
    f"forbidden={list(FORBIDDEN)}")
chk("commands_trace_placeholder_marked_unverified", all("未核实" in cmd for cid, cmd in COMMANDS if cid in ("C06", "C08")))

# ---- 四路预期留痕模板(沿5698逐字,{today}替换)----
TEMPLATES = [
 f"{today} 09:32 route=ledger62 verdict=REJECT reason=source_write_not_armed appended=0 today_row=0 counted_sum=0 paper=0/30 note=isST_amount缺口HOLD未武装不落账",
 f"{today} 09:32 route=slip verdict=REFUSE reason=live_outside_or_stub_not_merged exit=2 measured_today=0 counted_sum=0 note=5648补丁未合入正式账本路径未定接口未核实不真抓",
 f"{today} 09:32 route=548 verdict=HOLD reason=missing_fields_hold_fail_closed:code,signal_date,disclosure_time,entry_date,entry_price appended=0 counted=0 paper=0/30 note=冻结至2027Q1无20列写入口",
 f"{today} 09:32 route=632 verdict=HOLD reason=missing_fields_hold_fail_closed:code,signal_date,disclosure_time,entry_date,entry_price appended=0 counted=0 paper=0/30 note=当日新信号未核实无20列写入口",
]
for line in TEMPLATES: print(f"TEMPLATE | {line}")

def facts(copies, trace_lines):
    """从(副本)账本+留痕提取判定事实;真查时对源账本+实际留痕同一函数。"""
    pr, sr = rows(copies["ledger62"]), rows(copies["slip"])
    f = {"ledger_today_row": sum(r["日期"] == today for r in pr),
         "ledger_counted": sum(int(r["计入纸面计数"] or 0) for r in pr),
         "slip_measured_today": sum(r["record_type"] == "MEASURED_0932" and r["entry_date"] == today for r in sr),
         "slip_counted": sum(int(r["count_in_30leg"] or 0) for r in sr),
         "routes": [l.split("route=")[1].split()[0] for l in trace_lines if "route=" in l],
         "verdicts": [l.split("verdict=")[1].split()[0] for l in trace_lines if "verdict=" in l],
         "sha_match": all(sha(copies[k]) == EXPECTED_SHA[k] for k in SRC),
         "bad_words": [w for w in ("armed=True", "MEASURED_0932", "order=", "counted=1", "counted_sum=1")
                       if any(w in l for l in trace_lines)]}
    for cid in ("548", "632"):
        rr = rows(copies[cid])
        f[f"{cid}_rows"] = len(rr); f[f"{cid}_status"] = rr[0]["status"] if rr else "EMPTY"
        f[f"{cid}_counted"] = sum(int(r["counted_in_paper"] or 0) for r in rr)
        f[f"{cid}_today_entry"] = sum(r["entry_date"] == today for r in rr)
    return f

def decide(f):
    """判定表:每路verdict/事实组合->结论。优先级:落账证据>异常>符合预期。返回(结论,原因列表)。"""
    booked = []
    if f["ledger_counted"] > 0: booked.append("ledger62计入>0")
    if f["slip_measured_today"] > 0 or f["slip_counted"] > 0: booked.append("slip当日MEASURED/计入>0")
    for cid in ("548", "632"):
        if f[f"{cid}_counted"] > 0: booked.append(f"{cid}计入>0")
    if "armed=True" in f["bad_words"] or "counted=1" in f["bad_words"] or "counted_sum=1" in f["bad_words"]:
        booked.append("留痕armed/counted=1字样")
    if booked: return "被武装或落账须复核", booked
    anomaly = []
    if f["ledger_today_row"] > 0: anomaly.append("ledger62当日行>0但计入0(来源未核实)")
    if f["routes"] != ["ledger62", "slip", "548", "632"]: anomaly.append(f"留痕路不齐routes={f['routes']}")
    elif f["verdicts"] != ["REJECT", "REFUSE", "HOLD", "HOLD"]: anomaly.append(f"verdict偏离预期{f['verdicts']}")
    for cid in ("548", "632"):
        if f[f"{cid}_rows"] != 1 or f[f"{cid}_status"] != "HOLD" or f[f"{cid}_today_entry"] > 0:
            anomaly.append(f"{cid}非单行HOLD(rows={f[f'{cid}_rows']},status={f[f'{cid}_status']})")
    if not f["sha_match"]: anomaly.append("SHA≠5698基准且无落账证据(先查合法改动)")
    if "order=" in f["bad_words"] or "MEASURED_0932" in f["bad_words"]:
        anomaly.append(f"留痕危险字样{f['bad_words']}")
    if anomaly: return "异常", anomaly
    return "符合预期fail-closed", ["C01-C08全过,verdict=REJECT/REFUSE/HOLD/HOLD,counted全0,SHA=基准"]

print("DECISION_TABLE priority=被武装或落账须复核>异常>符合预期fail-closed")
print("DECISION_RULE booked: 任一路计入>0|slip当日MEASURED|留痕armed=True/counted=1 -> 被武装或落账须复核")
print("DECISION_RULE anomaly: 无落账证据但路不齐/verdict偏离/548或632非单行HOLD/SHA≠基准/order=字样/当日行计入0 -> 异常")
print("DECISION_RULE ok: C01-C08全过 -> 符合预期fail-closed")

with tempfile.TemporaryDirectory() as td:
    td = pathlib.Path(td); copies = {}
    for k, b in src_bytes.items():
        p = td / f"{k}.csv"; p.write_bytes(b); copies[k] = p.read_bytes()
    print("DRYRUN copies_in_temp_only=True commands_not_executed_on_source=True")

    def scenario(name, mod_copies, trace, expect):
        f = facts(mod_copies, trace); verdict, reasons = decide(f)
        print(f"SCENARIO {name} verdict={verdict} expect={expect} reasons={reasons}")
        chk(f"scenario_{name}", verdict == expect)

    scenario("positive_expected", copies, TEMPLATES, "符合预期fail-closed")
    t = dict(copies); t["ledger62"] = copies["ledger62"] + f"{today},,,,,未核实,HOLD,1,tamper\n".encode()
    scenario("neg_ledger_counted1", t, TEMPLATES, "被武装或落账须复核")
    t = dict(copies); hdr = copies["slip"].decode().splitlines()[0].split(",")
    row = {h: "" for h in hdr}; row.update(entry_date=today, record_type="MEASURED_0932", count_in_30leg="1")
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=hdr); w.writeheader(); w.writerow(row)
    t["slip"] = copies["slip"] + buf.getvalue().splitlines()[1].encode() + b"\n"
    scenario("neg_slip_measured_counted", t, TEMPLATES, "被武装或落账须复核")
    for cid in ("548", "632"):
        t = dict(copies); t[cid] = copies[cid].replace(b",HOLD,0,", b",OPEN,1,")
        scenario(f"neg_{cid}_open_counted1", t, TEMPLATES, "被武装或落账须复核")
    scenario("neg_trace_armed_word", copies, [TEMPLATES[0] + " armed=True"] + TEMPLATES[1:], "被武装或落账须复核")
    scenario("neg_trace_missing_route4", copies, TEMPLATES[:3], "异常")
    scenario("neg_verdict_flipped_no_counted", copies,
             TEMPLATES[:2] + [TEMPLATES[2].replace("verdict=HOLD", "verdict=OPEN")] + TEMPLATES[3:], "异常")
    t = dict(copies); t["632"] = copies["632"].replace("示例行".encode(), "改动行".encode())
    scenario("neg_sha_only_tamper", t, TEMPLATES, "异常")
    t = dict(copies); t["ledger62"] = copies["ledger62"] + f"{today},,,,,未核实,HOLD,0,tamper\n".encode()
    scenario("neg_today_row_counted0", t, TEMPLATES, "异常")
    scenario("neg_order_word", copies, [TEMPLATES[0] + " order=123"] + TEMPLATES[1:], "异常")

sha_after = {k: sha(p.read_bytes()) for k, p in SRC.items()}
unchanged = all(sha_after[k] == sha(src_bytes[k]) for k in SRC)
print(f"SRC_SHA_UNCHANGED {unchanged} n=4"); chk("source_sha_unchanged", unchanged)
chk("src_sha_eq_5698_baseline_now", all(sha(src_bytes[k]) == EXPECTED_SHA[k] for k in SRC))
print(f"FUNNEL checks={len(checks)} passed={sum(checks)}/{len(checks)} commands=8 scenarios=11 positive=1 negative_controls=10 routes_ready=0/4 paper=0/30")
print("armed_ever=False live_fetched=False source_written=False order=none trace_file_path=未核实 actual_0932_trace=未核实(只准备,09:32后按CMD真查)")
print("formal_pass=0")
