#!/usr/bin/env python3
"""566 index update7: 549/556-565 into 00_index.md, formal-pass recheck.

Text merge and counting only, no backtest. 556-565 conclusions are the
verbatim text after the last checkmark-date on each HELPER_TODO.md line;
549 is unchecked (conditional, data not landed), its bracket note is
taken verbatim, marked unchecked, and excluded from the checked count.
Old entries are preserved verbatim; only new entries are inserted in
ascending order and header/footer count lines updated. Idempotent.
"""
import argparse
import pathlib
import re
import sys

TARGETS = [549] + list(range(556, 566))
UNCHECKED = {549}
HEADER = (
    "来源 HELPER_TODO.md；566 增量更新七：549/556–565 新增 11 条"
    "（549 未打勾、条件项数据未落地，明示入索引但不计入已✅数；"
    "556–565 为已✅结论）；每项一句为 TODO 原文结论截取；"
    "正式过线=0（556/560/561 判定与 566 复核本批 11 项无新增过线）。"
)
ANCHORS = {
    556: "正式过线仍0",
    560: "正式过线=0",
    561: "正式过线复核仍为0",
}
NEG = ("不过线", "无过线", "过线0", "正式过线=0", "正式过线仍0",
       "正式过线复核仍为0", "不构成新过线", "无一过线", "判定否",
       "不升级", "不推荐")


def parse_todo(text):
    out = {}
    for line in text.splitlines():
        m = re.match(r"^(\d+)\.\s", line)
        if not m:
            continue
        n = int(m.group(1))
        if n not in TARGETS:
            continue
        if n in out:
            raise SystemExit(f"TODO 编号重复: {n}")
        if n in UNCHECKED:
            m2 = re.search(r"【(.*)】\s*$", line)
            if not m2:
                raise SystemExit(f"TODO {n} 无注记")
            out[n] = "未打勾（条件项）：" + m2.group(1).strip()
        else:
            parts = re.split(r"✅\s(?=\d{4}-\d{2}-\d{2})", line)
            if len(parts) < 2:
                raise SystemExit(f"TODO {n} 无日期结论")
            out[n] = parts[-1].strip()
    return out


def parse_index(text):
    entries = {}
    for line in text.splitlines():
        m = re.match(r"^- (\d+)\.\s(.*)$", line)
        if m:
            n = int(m.group(1))
            if n in entries:
                raise SystemExit(f"索引编号重复: {n}")
            entries[n] = m.group(2).strip()
    return entries


def main():
    here = pathlib.Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--todo", default=str(here / ".." / ".." / "HELPER_TODO.md"))
    ap.add_argument("--index", default=str(here / ".." / "00_index.md"))
    ap.add_argument("--out-index", default=None)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    todo = parse_todo(pathlib.Path(args.todo).read_text(encoding="utf-8"))
    entries = parse_index(pathlib.Path(args.index).read_text(encoding="utf-8"))

    missing = [n for n in TARGETS if n not in todo]
    already = [n for n in TARGETS if n in entries]
    conflict = [n for n in already if entries[n] != todo.get(n)]
    to_add = [n for n in TARGETS if n not in entries and n in todo]

    anchor_ok = {n: (frag in todo.get(n, "")) for n, frag in ANCHORS.items()}
    flagged = [n for n in TARGETS
               if ("过线" in todo.get(n, "") or "升级" in todo.get(n, ""))]
    suspicious = [n for n in flagged if not any(k in todo[n] for k in NEG)]

    merged = dict(entries)
    for n in to_add:
        merged[n] = todo[n]
    total_after = len(merged)
    unchecked_in_index = sorted(n for n in UNCHECKED if n in merged)
    checked_after = total_after - len(unchecked_in_index)
    old_preserved = all(merged[n] == entries[n] for n in entries)
    still_missing = [n for n in range(549, 566) if n not in merged]

    print(f"targets={len(TARGETS)} range=549,556-565 unchecked={sorted(UNCHECKED)}")
    print(f"todo_found={len(todo)} todo_missing={missing}")
    print(f"index_before={len(entries)} already_present={len(already)} conflict={conflict}")
    print(f"to_add={len(to_add)} index_after={total_after} checked_after={checked_after} unchecked_in_index={unchecked_in_index}")
    print(f"old_entries_preserved={old_preserved} still_missing_549_565={still_missing}")
    print(f"anchors={anchor_ok}")
    print(f"flagged_pass_words={len(flagged)} suspicious_positive={suspicious}")
    formal_pass = 0 if (all(anchor_ok.values()) and not suspicious
                        and not missing and old_preserved) else "未核实"
    print(f"formal_pass={formal_pass}")
    for n in TARGETS:
        print(f"- {n}. {todo.get(n, '未核实')}")

    if args.write:
        if conflict or missing or not old_preserved:
            print("REFUSE_WRITE: conflict/missing/old_changed", file=sys.stderr)
            return 1
        lines = ["# HELPER 完成项索引（00_index）", "", HEADER, ""]
        lines += [f"- {n}. {merged[n]}" for n in sorted(merged)]
        lines += ["",
                  f"已✅条目数（文本计数）：{checked_after}；"
                  f"另含未打勾条目 {len(unchecked_in_index)} 条"
                  f"（{unchecked_in_index}，条件项明示）；"
                  "其余未✅见 HELPER_TODO 原文。",
                  ""]
        out_path = pathlib.Path(args.out_index or args.index)
        out_path.write_text("\n".join(lines), encoding="utf-8")
        print(f"wrote_entries={total_after} wrote_checked={checked_after}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
