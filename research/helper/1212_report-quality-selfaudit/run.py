#!/usr/bin/env python3
"""1212 report-quality-selfaudit: check last 50 helper reports (1162-1211)
for the P2 fixed table elements. Fetches each report.md from the repo via
gh_pat.py get-file; for reports with missing elements also fetches
output.txt and tries to locate the missing numbers there (补表素材).
Read-only: does not modify any old file.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

GH = str(Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
TODO = Path.home() / "workspace/goals/goal-4/hidden_files/helper-loop/HELPER_TODO_push.md"
OWNER, REPO = "angle1597", "ashare-data"
LO, HI = 1162, 1211  # last 50 completed items

# P2 elements: name -> list of regexes, ALL must match in the P2 section
ELEMENTS = [
    ("样本数", [r"样本数"]),
    ("区间", [r"区间"]),
    ("宇宙ST口径", [r"宇宙", r"ST|退市"]),
    ("入场离场", [r"入场", r"离场|卖出|出场"]),
    ("成本三列", [r"0\.25%", r"0\.5%", r"1%"]),
    ("终值中位p10p90", [r"终值", r"p10", r"p90"]),
    ("回撤", [r"回撤"]),
    ("两段", [r"两段|2021[–\-—]23"]),
    ("逐年", [r"逐年"]),
    ("周t", [r"周.{0,6}t|按周"]),
    ("对照组差值t", [r"对照", r"t"]),
    ("滚动样本外", [r"滚动", r"样本外"]),
    ("结论", [r"结论"]),
    ("可复跑命令", [r"可复跑命令"]),
]
# keywords to search in output.txt when an element is missing in report.md
OUTPUT_KEYS = {
    "样本数": ["样本", "笔数", "n="], "区间": ["区间", "2021", "range"],
    "宇宙ST口径": ["宇宙", "isST", "退市", "elig"], "入场离场": ["入场", "离场", "卖"],
    "成本三列": ["0.25", "0.5", "1.0", "cost"], "终值中位p10p90": ["终值", "p10", "p90", "median"],
    "回撤": ["回撤", "drawdown", "dd"], "两段": ["两段", "2021-23", "seg"],
    "逐年": ["逐年", "yearly", "2021", "2022"], "周t": ["周t", "weekly", "t="],
    "对照组差值t": ["对照", "等权", "随机", "ew"], "滚动样本外": ["滚动", "样本外", "oos"],
    "结论": ["结论"], "可复跑命令": ["run.py"],
}


def get_file(path):
    r = subprocess.run([GH, "get-file", OWNER, REPO, path],
                       capture_output=True, text=True, timeout=120)
    try:
        d = json.loads(r.stdout)
    except Exception:
        return None, f"unparseable rc={r.returncode} err={r.stderr.strip()[:120]}"
    if d.get("status") != 200:
        return None, f"status={d.get('status')}"
    return d.get("content", ""), "ok"


def dirs_from_todo():
    text = TODO.read_text(encoding="utf-8", errors="replace")
    out = {}
    for line in text.splitlines():
        m = re.match(r"\s*(\d+)\.", line)
        if not m:
            continue
        n = int(m.group(1))
        if LO <= n <= HI and "✅" in line:
            ds = re.findall(r"\((\d{4}_[^)]+)\)", line)
            ds = [d for d in ds if d.startswith(str(n) + "_")]
            if ds:
                out[n] = ds[-1]
    return [out[n] for n in sorted(out)]


def p2_section(md):
    """Text from the P2 marker to the next ## heading (or end).
    Two accepted forms in the wild: '## P2 固定表' heading, or a table whose
    header row is '| P2 固定表 | 值 |'. Returns (section, form, offset)."""
    m = re.search(r"^#{1,3}\s*P2.*$", md, re.M)
    form = "heading"
    if not m:
        m = re.search(r"^\|\s*P2.*$", md, re.M)
        form = "table-header"
    if not m:
        return None, None, -1
    rest = md[m.start():]
    nxt = re.search(r"\n##\s", rest[10:])
    return (rest[: nxt.start() + 10] if nxt else rest), form, m.start()


def main():
    dirs = dirs_from_todo()
    print(f"audit_range={LO}-{HI} dirs_from_todo={len(dirs)}")
    assert len(dirs) == 50, f"expected 50 dirs, got {len(dirs)}: {dirs}"
    rows = []
    for d in dirs:
        md, st = get_file(f"research/helper/{d}/report.md")
        if md is None:
            rows.append((d, st, None, [e for e, _ in ELEMENTS], 0))
            print(f"{d} FETCH_FAIL {st}")
            continue
        sec, form, off = p2_section(md)
        scope = sec if sec is not None else md
        missing = []
        for name, pats in ELEMENTS:
            hay = md if name == "可复跑命令" else scope
            if not all(re.search(p, hay) for p in pats):
                missing.append(name)
        # placeholder rows inside P2 section: 不适用/未核实 (audit-type items)
        ph = len(re.findall(r"不适用|未核实", scope))
        rows.append((d, st, form, missing, len(md)))
        print(f"{d} bytes={len(md)} p2_form={form} p2_offset={off} "
              f"placeholder_hits={ph} missing={len(missing)} "
              f"{','.join(missing) if missing else '-'}")
        sys.stdout.flush()

    ok = [r for r in rows if r[1] == "ok"]
    full = [r for r in ok if not r[3]]
    print(f"\nSUMMARY fetched_ok={len(ok)}/50 fetch_fail={50-len(ok)} "
          f"p2_heading={sum(1 for r in ok if r[2]=='heading')} "
          f"p2_table_header={sum(1 for r in ok if r[2]=='table-header')} "
          f"p2_none={sum(1 for r in ok if r[2] is None)} "
          f"full14={len(full)} with_missing={len(ok)-len(full)}")
    from collections import Counter
    c = Counter(m for r in ok for m in r[3])
    for name, _ in ELEMENTS:
        print(f"missing_count {name}={c.get(name, 0)}")

    # For incomplete reports, look for the missing numbers in output.txt
    print("\nSUPPLEMENT_FROM_OUTPUT_TXT (缺项补表素材, 原样摘行, 截断160字)")
    for d, st, _, missing, _ in rows:
        if st != "ok" or not missing:
            continue
        out, ost = get_file(f"research/helper/{d}/output.txt")
        if out is None:
            print(f"{d} output.txt FETCH_FAIL {ost}; 缺项={','.join(missing)} 补表=未核实(需重跑)")
            continue
        lines = out.splitlines()
        for name in missing:
            hit = next((ln.strip() for ln in lines
                        if any(k in ln for k in OUTPUT_KEYS[name]) and len(ln.strip()) > 3), None)
            print(f"{d} 缺[{name}] output.txt摘行: {hit[:160] if hit else '未找到(未核实,需重跑或手补)'}")
    print("\nDONE no_old_file_modified=True")


if __name__ == "__main__":
    main()
