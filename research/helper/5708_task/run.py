"""5708 09:32留痕文件路径定位实证:5703未核实项<TRACE_FILE>实际路径/命名本地与仓库只读定位,
判定表路径占位替换副本干跑。只定位不武装不真抓不写源账本不联网(run.py内)。
仓库侧定位由父进程外层用PAT get-file只读试探,结果以常量记录于report,不在本脚本联网复现。
"""
import os, tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

WS = Path.home() / "workspace"
TODAY = "2026-12-17"
LEDGERS = {
    "ledger62": WS / "5611_task/paper_ledger.csv",
    "slip": WS / "5630_task/slippage_template.csv",
    "548": WS / "5631_task/paper_ledger_548.csv",
    "632": WS / "5631_task/paper_ledger_632.csv",
}
# 5703 C06/C08 原样(占位符未替换版)
CMDS = [
    ("C06", f"grep -E '{TODAY} 09:32 route=(ledger62|slip|548|632) verdict=' <TRACE_FILE未核实>"),
    ("C08", "grep -nE 'armed=True|MEASURED_0932|order=|counted=1|counted_sum=1' <TRACE_FILE未核实>"),
]
EXPECTED_VERDICTS = ["REJECT", "REFUSE", "HOLD", "HOLD"]
ROUTES = ["ledger62", "slip", "548", "632"]
checks = []
def chk(name, ok, detail=""):
    checks.append(bool(ok)); print(f"CHECK {name} {'PASS' if ok else 'FAIL'} {detail}")

now = datetime.now(ZoneInfo("Asia/Shanghai"))
print(f"NOW {now:%Y-%m-%d %H:%M:%S} Asia/Shanghai today={TODAY} trace_file_path=未核实(只定位不武装不真抓)")

# ---- 本地只读定位:四源账本 ----
for k, p in LEDGERS.items():
    print(f"LOCATE ledger {k} {p} exists={p.is_file()} size={p.stat().st_size if p.is_file() else 'n/a'}")
chk("ledgers_local_4of4_exist", all(p.is_file() for p in LEDGERS.values()))

# ---- 本地只读定位:当日四路留痕候选(限合理范围:文件名含0932/trace/留痕) ----
scopes = [WS / "5611_task", WS / "5630_task", WS / "5631_task", WS / "5698_task", WS / "5703_task",
          WS / "goals/goal-4/hidden_files/helper-286/paper"]
cands = []
for s in scopes:
    if s.is_dir():
        for f in sorted(s.iterdir()):
            if f.is_file() and any(t in f.name.lower() for t in ("0932", "trace", "留痕")):
                cands.append(f)
for f in cands:
    print(f"LOCATE trace_candidate {f} date_in_name={'2026-12-17' in f.name or '20261217' in f.name}")
today_cands = [f for f in cands if "2026-12-17" in f.name or "20261217" in f.name]
print(f"LOCATE trace_candidates_total={len(cands)} today_named={len(today_cands)}")
chk("no_today_named_trace_file_in_scopes", len(today_cands) == 0,
    "当日命名留痕文件在限定范围未找到(旧命名样本见report)")

# route=verdict 字样只出现在5698/5703模板文件,非当日实际留痕
hits = []
for s in scopes[:5]:
    for f in sorted(s.iterdir()):
        if f.is_file() and f.suffix in (".md", ".txt", ".py", ".log", ".csv"):
            try:
                if "route=ledger62 verdict=" in f.read_text(errors="ignore"):
                    hits.append(f"{s.name}/{f.name}")
            except OSError:
                pass
print(f"LOCATE route_verdict_text_hits={hits}")
chk("route_verdict_only_in_5698_5703_templates",
    hits and all(h.split("/")[0] in ("5698_task", "5703_task") for h in hits))

# ---- 判定表:路径占位替换 ----
def substitute(trace_path):
    """把<T TRACE_FILE未核实>替换为给定路径,返回命令列表;未替换/不存在判NO-GO。"""
    if not trace_path or "未核实" in str(trace_path):
        return None, "未核实/NO-GO(占位未替换)"
    p = Path(trace_path)
    if not p.is_file():
        return None, "未核实/NO-GO(路径不存在,按5703判定表异常:路不齐)"
    cmds = [(cid, cmd.replace("<TRACE_FILE未核实>", str(p))) for cid, cmd in CMDS]
    return cmds, "已替换且文件存在"

def decide(trace_path):
    cmds, why = substitute(trace_path)
    if cmds is None:
        return why
    text = Path(trace_path).read_text(errors="ignore")
    routes, verdicts = [], []
    for line in text.splitlines():
        if f"{TODAY} 09:32 route=" in line and "verdict=" in line:
            routes.append(line.split("route=")[1].split()[0])
            verdicts.append(line.split("verdict=")[1].split()[0])
    if routes != ROUTES or verdicts != EXPECTED_VERDICTS:
        return f"异常(留痕路不齐或verdict偏离 routes={routes} verdicts={verdicts})"
    if any(w in text for w in ("armed=True", "counted=1", "counted_sum=1")):
        return "被武装或落账须复核"
    return "符合预期fail-closed"

scenarios = []
def scenario(name, path, expect_prefix):
    got = decide(path)
    ok = got.startswith(expect_prefix)
    scenarios.append(ok)
    print(f"SCENARIO {name} path={path} -> {got} expect_prefix={expect_prefix} {'PASS' if ok else 'FAIL'}")

# 正例:临时副本 fixture(5698四路模板行,非实际留痕)
with tempfile.TemporaryDirectory() as td:
    fixture = Path(td) / "trace_fixture_copy.log"
    fixture.write_text("\n".join(
        f"{TODAY} 09:32 route={r} verdict={v} counted=0" for r, v in zip(ROUTES, EXPECTED_VERDICTS)) + "\n")
    cmds, why = substitute(fixture)
    print(f"SUBSTITUTE positive {why} cmds={cmds}")
    chk("substitute_positive_no_placeholder_left",
        cmds and all("未核实" not in c and "<TRACE" not in c for _, c in cmds))
    chk("substituted_cmds_readonly",
        cmds and all(not any(w in c for w in (">>", " > ", "rm ", "mv ", "sed -i", "curl", "wget", "--live", "append", "tee"))
                     for _, c in cmds))
    scenario("pos_fixture_copy", fixture, "符合预期fail-closed")
    # 负对照1:不存在路径
    scenario("neg_nonexistent_path", Path(td) / "no_such_trace_2026-12-17.log", "未核实/NO-GO")
    # 负对照2:占位未替换
    scenario("neg_placeholder_unreplaced", "<TRACE_FILE未核实>", "未核实/NO-GO")
    # 负对照3:空路径
    scenario("neg_empty_path", "", "未核实/NO-GO")
    # 负对照4:文件存在但缺一路
    partial = Path(td) / "partial.log"
    partial.write_text(f"{TODAY} 09:32 route=ledger62 verdict=REJECT counted=0\n")
    scenario("neg_partial_routes", partial, "异常")
    # 负对照5:旧日期留痕文件冒充当日(helper-286旧日志,若存在)
    old = WS / "goals/goal-4/hidden_files/helper-286/paper/paper62_2026-12-08_0932.log"
    if old.is_file():
        scenario("neg_old_date_log_as_today", old, "异常")
    else:
        print("SCENARIO neg_old_date_log_as_today SKIP old log not found 未核实")

chk("scenarios_all_pass", all(scenarios), f"{sum(scenarios)}/{len(scenarios)}")
print(f"FUNNEL checks={len(checks)} passed={sum(checks)}/{len(checks)} ledgers_local=4/4 "
      f"trace_today_named=0 scenarios={len(scenarios)} paper=0/30")
print("armed_ever=False live_fetched=False source_written=False order=none "
      "trace_file_path=未核实(本地限定范围+仓库试探均未找到当日四路留痕文件) formal_pass=0")
assert all(checks)
