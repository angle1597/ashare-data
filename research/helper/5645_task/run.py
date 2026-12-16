#!/usr/bin/env python3
"""5645 09:32实采就绪清单终检(盘前干跑校验)。
只读核5638脚本+5641彩排+5633账本守卫三件套:存在性/AST/子进程干跑(mock/副本)/
--live窗外拒绝/源文件SHA前后不变;输出当日2026-12-17 09:32命令/时序/失败分支一页清单。
不碰源账本、不真抓盘口、不下单。formal_pass=0。"""
import ast, hashlib, pathlib, re, subprocess, sys
from datetime import datetime
from zoneinfo import ZoneInfo

HOME = pathlib.Path.home(); WS = HOME / "workspace"; TODAY = "2026-12-17"
TASKS = ["5638", "5641", "5633"]
SOURCES = {
    "ledger62_5611": WS / "5611_task/paper_ledger.csv",
    "slip_template_5630": WS / "5630_task/slippage_template.csv",
    "ledger548_5631": WS / "5631_task/paper_ledger_548.csv",
    "ledger632_5631": WS / "5631_task/paper_ledger_632.csv",
}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
print(f"CHECK_DATE today={TODAY} now_cst={now:%Y-%m-%d %H:%M} before_0932={now.strftime('%H:%M') < '09:32'}")
checks = []
def check(name, ok, detail):
    checks.append(bool(ok)); print(f"{name} ok={bool(ok)} {detail}")

sha_before = {k: sha(p) for k, p in SOURCES.items() if p.exists()}
for t in TASKS:
    d = WS / f"{t}_task"
    files = {f: (d / f).exists() for f in ("report.md", "run.py", "output.txt")}
    check(f"EXIST_{t}", all(files.values()),
          f"dir={d} files={files} run_py_bytes={(d/'run.py').stat().st_size if files['run.py'] else 0}")
for k, p in SOURCES.items():
    check(f"EXIST_SRC_{k}", p.exists(), f"path={p} bytes={p.stat().st_size if p.exists() else 0} sha256={sha_before.get(k,'missing')}")

src5638 = (WS / "5638_task/run.py").read_text(encoding="utf-8")
tree = ast.parse(src5638)
funcs5638 = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
calls_main = set()
for n in ast.walk(tree):
    if isinstance(n, ast.FunctionDef) and n.name == "main":
        calls_main = {c.func.id for c in ast.walk(n) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)}
live_stub = "live path not exercised by 5638" in src5638
check("AST_5638", {"fetch_live_single", "build_row", "dry_run", "main"} <= funcs5638,
      f"funcs={sorted(funcs5638 & {'fetch_live_single','build_row','dry_run','main'})} main_calls={sorted(calls_main)} "
      f"fetch_called_in_main={'fetch_live_single' in calls_main} live_stub_text={live_stub}")
src5633 = (WS / "5633_task/run.py").read_text(encoding="utf-8")
funcs5633 = {n.name for n in ast.walk(ast.parse(src5633)) if isinstance(n, ast.FunctionDef)}
check("AST_5633_GUARD", {"guard", "append_with_guard", "daily_append"} <= funcs5633,
      f"funcs={sorted(funcs5633 & {'guard','append_with_guard','daily_append'})} writes_only_temp_copy={'tempfile' in src5633}")

MARKERS = {"5638": "SUMMARY cases=6 ok_mock=1 fail_closed=5 counted_in_30leg=0 paper=0/30",
           "5633": "SUMMARY steps=6 passed=6/6 accept=1 reject=5",
           "5641": "SUMMARY checks=13 passed=13/13"}
for t in TASKS:
    r = subprocess.run([sys.executable, str(WS / f"{t}_task/run.py")], capture_output=True, text=True, timeout=120)
    stored = (WS / f"{t}_task/output.txt").read_text(encoding="utf-8")
    norm = lambda s: re.sub(r"PARSE_VALIDATE_MS [0-9.]+", "PARSE_VALIDATE_MS X", s)
    check(f"DRYRUN_{t}", r.returncode == 0 and MARKERS[t] in r.stdout and "formal_pass=0" in r.stdout,
          f"cmd='python3 ~/workspace/{t}_task/run.py' exit={r.returncode} marker_ok={MARKERS[t] in r.stdout} "
          f"output_matches_stored={norm(r.stdout) == norm(stored)} stderr_bytes={len(r.stderr.encode())}")

r = subprocess.run([sys.executable, str(WS / "5638_task/run.py"), "--live"], capture_output=True, text=True, timeout=60)
check("LIVE_GATE_5638", r.returncode == 2 and ("REFUSE live outside" in r.stdout or "live path not exercised" in r.stdout),
      f"cmd='python3 ~/workspace/5638_task/run.py --live' exit={r.returncode} out={r.stdout.strip()!r} fetched=False")

sha_after = {k: sha(p) for k, p in SOURCES.items() if p.exists()}
check("SOURCES_UNTOUCHED", sha_before == sha_after and len(sha_after) == len(SOURCES),
      f"sources={len(SOURCES)} all_sha_equal={sha_before == sha_after}")

print("--- CHECKLIST_2026-12-17_0932 (一页清单:时序/命令/失败分支) ---")
for line in [
 "T-盘前 本终检: python3 ~/workspace/5645_task/run.py > ~/workspace/5645_task/output.txt | 失败:任一ok=False停,不进09:32实采,先修对应件",
 "T-盘前 干跑复核: python3 ~/workspace/5638_task/run.py ; python3 ~/workspace/5633_task/run.py ; python3 ~/workspace/5641_task/run.py | 期望exit=0,标记6用例/6步/13项全过,源SHA不变;失败停",
 "T-盘前 数据门: 核isST/amount缺口与548/632新信号(本项未核实) | 未解=>62当日HOLD行代码/价留空计入0,548/632维持HOLD 0/30,禁填码回填",
 "T=09:32:00+-5s 快照: 【缺口】5638 --live为stub(exit=2,fetch_live_single未接main),三件套内无可执行实采命令 | 不得冒充实测;无真实快照=>滑点行INVALID_MISSING_FIELDS留痕count_in_30leg=0,不用开/收盘价代理",
 "T>=09:32 账本追加: 【缺口】5633/5641仅副本干跑,无真写源账本入口 | 真写须父级另行接daily_append()->append_with_guard()到5611源账本;守卫REJECT(提前/重复/回填/未来)不写一字节不重试绕过",
 "T+事后 核验: 行数恰+1/旧字节精确前缀/新行日期=2026-12-17/状态与计入计数/源SHA变化仅因当日行/纸面仍0/30(缺口未解时) | 任一不符停并记录,不回填改写",
 "失败分支总表: 快照超时/缺bid-ask/零价/交叉盘/偏窗>5s=>fail-closed留空count=0(5638五类);EXAMPLE行禁计30腿;548/632缺字段信号行REJECT;403/429停并记录不绕过",
]: print("CHECKLIST " + line)
print(f"READINESS dry_run_ready={all(checks)} live_capture_ready=False ledger_live_write_ready=False "
      f"reason=5638_live_stub_and_no_live_append_entry_in_trio paper=0/30 slip_counted=0")
print(f"SUMMARY checks={len(checks)} passed={sum(checks)}/{len(checks)} formal_pass=0")
print("DONE 5645")
sys.exit(0 if all(checks) else 1)
