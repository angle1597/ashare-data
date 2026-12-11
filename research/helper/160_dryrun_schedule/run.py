#!/usr/bin/env python3
"""第160项:核查12-13 dry-run日程表所引来源在仓库存在(只读PAT get-file)。
不dispatch、不重跑工作流、不改工作流、不改规则;403/429停并记录。
用法: python3 research/helper/160_dryrun_schedule/run.py
"""
import json, os, subprocess, sys

HELPER = os.path.expanduser(
    "~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
SOURCES = [
    ("TODO", "research/HELPER_TODO.md"),
    ("129", "research/helper/129_dryrun_prereg/report.md"),
    ("129清单", "research/helper/129_dryrun_prereg/checklist.csv"),
    ("135", "research/helper/135_dryrun_inputs/report.md"),
    ("139", "research/helper/139_paper_day1_manual/report.md"),
    ("144", "research/helper/144_workflow_check/report.md"),
    ("146", "research/helper/146_auction_failure/report.md"),
    ("153", "research/helper/153_auction_day1_checklist/report.md"),
]
# 日程表时段(Asia/Shanghai,2026-12-13周日)与129 checklist编号映射
SCHEDULE = [
    ("09:00-09:30", "P01,P02", "冻结备份+独立dry-run目录"),
    ("09:30-10:00", "-", "输入复核(135缺口/144主源/146-153只读确认,不dispatch)"),
    ("10:00-11:00", "A01,A02", "候选生成回放63(12-09)/120(12-08)"),
    ("11:00-11:30", "A03,A04", "字段完整性+正式记录哈希未覆盖核对"),
    ("13:00-14:00", "B01,B02,B04", "竞价快照回放演练(B03真实层固定未核实)"),
    ("14:00-15:00", "C01,C02,C03,C04", "到期回填演练+在持只读+幂等"),
    ("15:00-16:00", "D01", "三链路串联冒烟"),
    ("16:00-17:00", "D02,D03", "汇总三选一+12-14待办(139/153衔接)"),
    ("17:00-17:30", "-", "失败记录归档+回退核对+checklist结果列据实填写"),
]

def main():
    if not os.path.exists(HELPER):
        print(f"PAT helper不存在: {HELPER} -> 来源存在性未核实")
        return 2
    ok = miss = 0
    for tag, path in SOURCES:
        r = subprocess.run(
            [sys.executable, HELPER, "get-file", "angle1597", "ashare-data", path],
            capture_output=True, text=True, timeout=120)
        # 只认失败响应里的403/429,正文提到403/429不算限流
        out = r.stderr or ""
        if r.returncode != 0 and ("403" in out or "429" in out
                                  or '"status": 403' in r.stdout
                                  or '"status": 429' in r.stdout):
            print(f"STOP 403/429 at {tag} {path}: 停并记录,不绕过")
            return 3
        try:
            content = json.loads(r.stdout).get("content", "")
        except Exception:
            content = ""
        if r.returncode == 0 and content:
            ok += 1
            print(f"OK   {tag:8s} {path} chars={len(content)}")
        else:
            miss += 1
            print(f"MISS {tag:8s} {path} rc={r.returncode} 未核实")
    print(f"sources ok={ok}/{len(SOURCES)} miss={miss}")
    print("schedule 2026-12-13 (Sunday, Asia/Shanghai):")
    for slot, ids, what in SCHEDULE:
        print(f"  {slot} [{ids}] {what}")
    print("B03真实9:25竞价: 12-13不可判定,固定未核实,待12-14")
    print("boundaries: 不dispatch/不重跑工作流/不改工作流/不改规则/不下单")
    return 0 if miss == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
