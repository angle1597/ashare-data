#!/usr/bin/env python3
"""154 计数对账至150：解析 HELPER_TODO.md 编号1-150打勾/未打勾，
与150条目自报138/12核对；可选解析 PAT get-file 拉取的 DAILY json 核计数行。
口径：92–100表头行不计；K1/K2不计入1–150；行内含✅即打勾（83/85既有卡点又有✅按打勾）。
不跑回测、不改TODO。"""
import argparse, json, re, sys
from collections import Counter
from pathlib import Path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--todo", required=True, help="HELPER_TODO.md 本地路径")
    ap.add_argument("--daily-json", default=None, help="PAT get-file 输出的 DAILY json（可选）")
    args = ap.parse_args()
    lines = Path(args.todo).read_text(encoding="utf-8").splitlines()

    items = {}          # n -> (lineno, checked, line)
    dups = []
    headers = []        # 92–100 表头行
    k_items = []        # K1/K2
    for i, line in enumerate(lines, 1):
        if re.match(r"^\d+–\d+\.", line):
            headers.append((i, line.strip()[:60])); continue
        m = re.match(r"^(K[12])\s", line)
        if m:
            k_items.append((m.group(1), i, "✅" in line)); continue
        m = re.match(r"^(\d+)\.\s", line)
        if m:
            n = int(m.group(1))
            if 1 <= n <= 150:
                if n in items: dups.append(n)
                items[n] = (i, "✅" in line, line)

    missing = [n for n in range(1, 151) if n not in items]
    checked = sorted(n for n, (_, c, _) in items.items() if c)
    unchecked = sorted(n for n, (_, c, _) in items.items() if not c)
    both = sorted(n for n, (_, c, line) in items.items()
                  if c and re.search(r"【卡点[^】]*未打勾[^】]*】\s*✅", line))

    print(f"todo_file={args.todo}")
    print(f"range_header_excluded={headers}")
    print(f"k_items_excluded_from_1_150={k_items}")
    print(f"total_1_150={len(items)}")
    print(f"checked={len(checked)}")
    print(f"unchecked={len(unchecked)}")
    print(f"unchecked_list={unchecked}")
    print(f"missing={missing} duplicates={dups}")
    print(f"checked_with_stale_blocker_note={both}  # 83/85行内既有卡点又有✅，按打勾")

    # 150条目自报
    line150 = items.get(150, (None, None, ""))[2]
    m = re.search(r"1–150打勾(\d+)/未打勾(\d+)", line150)
    if m:
        self_checked, self_unchecked = int(m.group(1)), int(m.group(2))
        print(f"item150_self_report_checked={self_checked} unchecked={self_unchecked}")
        print(f"match_item150_self_report={self_checked==len(checked) and self_unchecked==len(unchecked)}")
    else:
        print("item150_self_report=未核实（150行未匹配到自报计数）")

    # 分段计数（便于勾稽历史快照）
    for lo, hi in [(1,120),(121,135),(136,140),(141,145),(146,150),(1,150)]:
        seg = [n for n in items if lo <= n <= hi]
        c = sum(1 for n in seg if items[n][1])
        print(f"segment_{lo}_{hi}: total={len(seg)} checked={c} unchecked={len(seg)-c}")

    # DAILY 核对
    if args.daily_json:
        d = json.loads(Path(args.daily_json).read_text(encoding="utf-8"))
        content = d.get("content", "")
        dlines = content.splitlines()
        print(f"daily_status={d.get('status')} daily_sha={d.get('sha')} daily_lines={len(dlines)}")
        hits150 = [(i, l.strip()) for i, l in enumerate(dlines, 1)
                   if "1–150" in l and "138" in l and "12" in l]
        print(f"daily_count_to_150_hits={len(hits150)}")
        for i, l in hits150:
            print(f"daily_line_{i}={l}")
        stale = [(i, l.strip()[:120]) for i, l in enumerate(dlines, 1)
                 if i <= 5 and ("135" in l or "136项" in l)]
        print(f"daily_header_stale_lines={stale}")
        print(f"daily_count_reached_150={bool(hits150)}")
    else:
        print("daily_check=未核实（未提供 --daily-json）")

    ok = (len(items) == 150 and not missing and not dups
          and len(checked) + len(unchecked) == 150)
    print(f"parse_ok={ok}")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
