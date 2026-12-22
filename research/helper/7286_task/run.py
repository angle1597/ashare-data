#!/usr/bin/env python3
"""7286: V6 八槽散文手算 -> 接入 7285 slot62_manifest 机器清单, 生成 WRITER_BODY_V7。"""
import hashlib, json, subprocess, sys
from pathlib import Path
V6 = Path("/home/hatch/workspace/goals/goal-4/hidden_files/helper-0517-1223/7284_task/WRITER_BODY_V6.md")
MANIFEST = "/home/hatch/workspace/goals/goal-4/hidden_files/helper-0557-1223/7285_task/slot62_manifest.py"
LEDGER = "/home/hatch/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
OUT = Path(__file__).parent
checks = []
def chk(name, ok, detail=""):
    checks.append((name, bool(ok), detail)); print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")

v6 = V6.read_text()
chk("V6无manifest命令", "slot62_manifest" not in v6)
chk("V6八槽仅散文2.5", "2.5 62 八槽口径" in v6 and "sha256" in v6)
chk("manifest脚本存在", Path(MANIFEST).exists())

sha_before = hashlib.sha256(Path(LEDGER).read_bytes()).hexdigest()
r = subprocess.run([sys.executable, MANIFEST, "--ledger", LEDGER,
                    "--out", str(OUT / "slot_manifest.csv")],
                   capture_output=True, text=True)
chk("manifest真实账只读运行退出0", r.returncode == 0, r.stdout.strip()[:200])
summary = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {}
chk("候选33入选16distinct13闭合0",
    summary.get("candidates") == 33 and summary.get("slots") == 16
    and summary.get("distinct_slot_codes") == 13 and summary.get("closed_slots") == 0,
    json.dumps(summary, ensure_ascii=False))
sha_after = hashlib.sha256(Path(LEDGER).read_bytes()).hexdigest()
chk("真实账sha未变", sha_before == sha_after, sha_before[:16])

step = """
2.6 62 八槽机器清单（7285，结算后无条件跑，禁止按 2.5 散文手算 sha256 排名）：
python3 /home/hatch/workspace/goals/goal-4/hidden_files/helper-0557-1223/7285_task/slot62_manifest.py --ledger /home/hatch/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv --out /home/hatch/workspace/goals/goal-4/hidden_files/paper-formal/slot_manifest.csv
验收：退出码 0 且打印 JSON；62 进度数字（入选槽累计 slots/闭合 closed_slots/30、distinct_slot_codes、signal_days）只抄该 JSON，禁止手算、禁止用候选总数 candidates 代替；退出码 2（FREEZE_MISMATCH，入选名单与冻结不一致）即停手记录并汇报，不改账、不手工修正名单。
"""
anchor = "\n3. 跑影子账脚本"
chk("V6锚点唯一", v6.count(anchor) == 1)
v7 = v6.replace(anchor, "\n" + step + anchor)
v7 = v7.replace("写者正文 V6 全文（7284 定版，可整段粘贴替换）",
                "写者正文 V7 全文（7286 定版，可整段粘贴替换）")
v7 = v7.replace("（2026-12-23 V6：并入", "（2026-12-23 V7：并入 7285 八槽机器清单 2.6 步 +")
v7 = v7.replace("7283 V5 作废勿粘", "7284 V6 作废勿粘（八槽仍散文手算、无清单命令）")
# 日志行补 manifest 数字来源
v7 = v7.replace("（62 按 2.5 入选槽口径）", "（62 按 2.6 清单 JSON 入选槽口径）")
(OUT / "WRITER_BODY_V7.md").write_text(v7)
chk("V7含manifest绝对路径命令", f"python3 {MANIFEST} --ledger {LEDGER}" in v7)
chk("V7含退出码2停手", "FREEZE_MISMATCH" in v7 and "停手记录并汇报" in v7)
chk("V7保留V6四命令与加锁路径",
    all(s in v7 for s in ["formal_append_v3.py", "funnel548_candidates.py",
                           "formal_append_548_632_v4.py", "settle_all_v4.py",
                           "daily_gap_fill.py --apply", "runner632_schedule_v4.py"]))
chk("V7无V6定版残留", "7284 定版" not in v7 and "V6 唯一命令清单" not in v7.replace("7284 V6 唯一命令清单", ""))
# 除标题/版本行/2.6/日志口径外与 V6 逐字一致: 去掉插入步后应能还原主体
chk("V7主体含V6规则段", "632 在 17:40 只记漏斗计数、禁止追加正式腿" in v7
    and "≥30 闭合入选槽才判生死" in v7)
passed = sum(1 for _, ok, _ in checks if ok)
print(f"TOTAL {passed}/{len(checks)}")
print("formal_pass=0")
sys.exit(0 if passed == len(checks) else 1)
