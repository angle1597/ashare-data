#!/usr/bin/env python3
"""1354 2015 pilot workflow 规格稿校验:真实解析 pilot_workflow_draft.yml 并逐项断言。
只读本地草案文件,不联网、不推GitHub、不dispatch。任一检查失败 exit 1。
校验面:触发仅 workflow_dispatch / 输入 codes(5只)+start+end 及默认值 /
产物仅 artifact / 绝不写 data-latest 不覆盖 / 门1-5检查步骤 / 403/429停 /
门4路径参数化(env DAILY_BS + 只读 download) / 只读权限 / 输入防全量校验。
"""
import os, re, sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
DRAFT = os.path.join(HERE, "pilot_workflow_draft.yml")
EXPECT_CODES = "sh.600000,sz.000001,sh.601021,sh.600432,sz.000511"

raw = open(DRAFT, encoding="utf-8").read()
doc = yaml.safe_load(raw)
# YAML 1.1: 裸键 on 被 pyyaml 解析为布尔 True
on = doc.get("on", doc.get(True)) or {}
jobs = doc.get("jobs") or {}
pilot = jobs.get("pilot") or {}
steps = pilot.get("steps") or []
step_names = [s.get("name", "") for s in steps]
runs = "\n".join(str(s.get("run", "")) for s in steps)
uses = [str(s.get("uses", "")) for s in steps]
inputs = ((on.get("workflow_dispatch") or {}).get("inputs")) or {}
env = pilot.get("env") or {}
perms = doc.get("permissions") or {}

checks = {}

# 触发:仅 workflow_dispatch,无 schedule/push/pull_request 等
checks["trigger_only_workflow_dispatch"] = list(on.keys()) == ["workflow_dispatch"]

# 输入:恰 codes/start/end 三项,默认值=1343五只与2015-01-01..2018-08-31
checks["inputs_exactly_codes_start_end"] = sorted(inputs) == ["codes", "end", "start"]
checks["codes_default_5_stocks_1343"] = (
    inputs.get("codes", {}).get("default") == EXPECT_CODES
    and len(EXPECT_CODES.split(",")) == 5)
checks["start_default_2015_01_01"] = inputs.get("start", {}).get("default") == "2015-01-01"
checks["end_default_2018_08_31"] = inputs.get("end", {}).get("default") == "2018-08-31"
checks["inputs_all_required_string"] = all(
    inputs[k].get("required") is True and inputs[k].get("type") == "string"
    for k in ("codes", "start", "end"))
# 输入透传 env 给脚本(参数化),而非写死在 run 命令里
checks["env_passes_codes_start_end"] = (
    env.get("PILOT_CODES") == "${{ inputs.codes }}"
    and env.get("PILOT_START") == "${{ inputs.start }}"
    and env.get("PILOT_END") == "${{ inputs.end }}")
# 输入校验步骤:恰好5只/主板前缀/跨度上限,防误跑全量
checks["input_guard_5_mainboard_span"] = all(
    s in runs for s in ("len(codes) == 5", r"sh\.60", "1461"))

# 产物:upload-artifact pilot-output.txt retention 3,always 上传留证
art = [s for s in steps if str(s.get("uses", "")).startswith("actions/upload-artifact")]
checks["artifact_upload_pilot_output_retention3"] = (
    len(art) == 1
    and art[0].get("with", {}).get("path") == "pilot-output.txt"
    and art[0].get("with", {}).get("retention-days") == 3
    and art[0].get("if") == "always()")

# 红线:绝不写 data-latest / 不覆盖;只读权限(查可执行内容 runs+uses,注释里的红线说明不算)
exec_text = runs + "\n" + "\n".join(uses)
checks["no_release_upload"] = "release upload" not in exec_text and "release create" not in exec_text
checks["no_clobber"] = "--clobber" not in exec_text
checks["permissions_contents_read_only"] = perms == {"contents": "read"}
checks["no_git_push_or_commit"] = "git push" not in exec_text and "git commit" not in exec_text

# 门4路径参数化:DAILY_BS env 指向 runner 工作区 + 只读 download data-latest 资产
checks["gate4_daily_bs_env_param"] = (
    env.get("DAILY_BS") == "${{ github.workspace }}/pilot_ref/daily_bs.parquet")
checks["gate4_release_download_readonly"] = (
    "gh release download data-latest -p daily_bs.parquet" in runs)

# 门1-5:跑1343 --live(脚本内五门)+ 独立完整性检查步骤逐门 grep
checks["runs_1343_live_tee"] = (
    "research/helper/1343_2015-backfill-pilot/run.py --live" in runs
    and "tee pilot-output.txt" in runs)
checks["gate_check_step_covers_gate1_to_gate5"] = all(
    g in runs for g in ("gate1", "gate2", "gate3", "gate4", "gate5"))
gate_step = [s for s in steps if "门1-5" in s.get("name", "")]
checks["gate_check_step_exists_always"] = (
    len(gate_step) == 1 and gate_step[0].get("if") == "always()")

# 403/429停:pipefail 不吞退出码 + STOP/403/429 检测 + 无重试/无 continue-on-error 掩盖
checks["stop_403_429_pipefail_and_grep"] = (
    "set -o pipefail" in runs and "STOP|403|429" in runs)
checks["no_retry_no_continue_on_error"] = (
    "retry" not in exec_text.lower()
    and "continue-on-error" not in pilot
    and all("continue-on-error" not in s for s in steps))

# 与全量路径对齐且隔离:python3.11 + baostock/pandas/pyarrow;无 matrix 分片/无 fetch_bs
checks["python311_baostock_pandas_pyarrow"] = (
    any("setup-python" in u for u in uses)
    and "3.11" in raw and "pip install -q baostock pandas pyarrow" in runs)
checks["no_matrix_no_fetch_bs_fullpath"] = (
    "matrix" not in pilot and "fetch_bs.py" not in runs)
checks["single_job_timeout30_concurrency"] = (
    list(jobs) == ["pilot"] and pilot.get("timeout-minutes") == 30
    and (doc.get("concurrency") or {}).get("group") == "pilot-2015")

print("== 1354 pilot workflow draft validation (local only, no dispatch) ==")
print(f"draft={DRAFT} bytes={len(raw.encode())}")
print(f"workflow_name={doc.get('name')} triggers={list(on)} inputs={sorted(inputs)}")
print(f"jobs={list(jobs)} steps={len(steps)}")
for n in step_names:
    print(f" step: {n}")
print(f"codes_default={inputs.get('codes', {}).get('default')}")
print(f"start_default={inputs.get('start', {}).get('default')} end_default={inputs.get('end', {}).get('default')}")
print(f"permissions={perms} DAILY_BS={env.get('DAILY_BS')}")
print("== checks ==")
for k, v in checks.items():
    print(f" {k}={v}")
n_pass = sum(checks.values())
print(f"checks_pass={n_pass}/{len(checks)}")
if n_pass == len(checks):
    print("VERDICT: 草案结构校验全过——仅workflow_dispatch、codes五只/start/end输入带1343默认值、"
          "产物仅artifact(retention3)、contents:read且无release upload/--clobber(绝不写data-latest)、"
          "门4走DAILY_BS env+只读download、门1-5有独立完整性检查步骤、403/429/STOP停机不重试;"
          "落地仍须先给1343脚本加env覆盖补丁并经批准推入.github/workflows后才可dispatch,本项未推未dispatch。")
else:
    print("VERDICT: FAIL 有检查未过,见上 False 项,草案不可落地。")
    sys.exit(1)
