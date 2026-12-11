#!/usr/bin/env python3
"""136项计数核对：拉TODO+原DAILY，核对编号计数与更新稿一致性。
用法: python3 check.py            # PAT拉最新原文核对
      python3 check.py todo.md daily.md  # 用本地原文文件核对（离线复跑）
"""
import json, re, subprocess, sys
from pathlib import Path

HELPER = Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
HERE = Path(__file__).resolve().parent
UNCHECKED_CLASS = {
    "数据卡点": [3, 5, 17, 39, 41, 51],
    "纸面/未来判别": [92, 94, 96, 99],
    "定期": [100],
    "定时": [124],
}

def fetch(path):
    r = subprocess.run(["python3", str(HELPER), "get-file", "angle1597", "ashare-data", path],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise SystemExit(f"拉取失败 {path}: {r.stdout} {r.stderr}")
    d = json.loads(r.stdout)
    print(f"{path} sha={d['sha']} status={d['status']}")
    return d["content"]

def main():
    if len(sys.argv) == 3:
        todo = Path(sys.argv[1]).read_text(encoding="utf-8")
        daily = Path(sys.argv[2]).read_text(encoding="utf-8")
        print("模式: 本地文件")
    else:
        todo = fetch("research/HELPER_TODO.md")
        daily = fetch("research/helper/DAILY_20261211.md")
        print("模式: PAT拉取")
    items = []
    for line in todo.splitlines():
        m = re.match(r"^(\d+)\.\s", line)
        if m:
            items.append((int(m.group(1)), "✅" in line))
    nums = [n for n, _ in items]
    checked = [n for n, c in items if c]
    unchecked = [n for n, c in items if not c]
    k_checked = [l[:2] for l in todo.splitlines() if re.match(r"^K[12]\s", l) and "✅" in l]
    print(f"编号项总数={len(items)} 范围={min(nums)}-{max(nums)} 缺号={[n for n in range(1, max(nums)+1) if n not in nums]} 重号={len(nums)-len(set(nums))}")
    print(f"已打勾={len(checked)} 未打勾={len(unchecked)} 未打勾编号={unchecked}")
    print(f"K1/K2已打勾(不计入编号)={k_checked}")
    for cls, lst in UNCHECKED_CLASS.items():
        print(f"未打勾分类 {cls}={lst} ({len(lst)}项)")
    assert sorted(sum(UNCHECKED_CLASS.values(), [])) == unchecked, "未打勾分类与实数不符"
    assert len(checked) + len(unchecked) == len(items)
    # 与过期计数120/107/13对账
    print(f"对账: 120+15={120+15} 107+14+2(83/85关闭)={107+14+2} 13-2+1(124)={13-2+1}")
    assert (len(items), len(checked), len(unchecked)) == (135, 123, 12), "计数与136稿不一致，TODO可能已更新，须重核"
    assert "120项中已打勾107项，未打勾13项" in daily, "原DAILY过期计数行未找到"
    upd = (HERE / "DAILY_20261211_updated.md").read_text(encoding="utf-8")
    assert daily.rstrip() in upd, "更新稿未逐字保留原DAILY全文"
    for token in ["共135项、已打勾123项、未打勾12项", "131 平衡成本提取", "132 appendix合并预览",
                  "133 00_index链接核查", "134 计数对账", "135 dry-run输入盘点", "过线候选：无"]:
        assert token in upd, f"更新稿缺: {token}"
    print("更新稿: 原文逐字保留OK, 最新计数与131-135补充齐全OK")
    print("结论: 135项打勾123未打勾12(卡点6/纸面4/定期1/定时1), 无过线候选")

if __name__ == "__main__":
    main()
