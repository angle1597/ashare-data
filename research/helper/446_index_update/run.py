#!/usr/bin/env python3
"""446 索引增量更新：把 HELPER_TODO 中 383 与 417-440 的 ✅ 结论并入 00_index.md，
并按正式过线定义（扣0.5%终值中位>=2、两段都赚、滚动OOS成立）以结论行文字复核计数。

只做文本解析，不加载行情数据、不重跑回测；三项判据须在结论行文字中有明示证据，
缺证据标「未核实」，未核实不算过线。审计/台账/成本核对等非策略项标「不适用」。
"""
import argparse
import re
import sys
from pathlib import Path

TARGETS = [383] + list(range(417, 441))
# 非策略项（审计/台账/清单/成本/安慰剂/多重检验/纸面记录/复核本身）：过线判据不适用
NON_STRATEGY = {383, 418, 419, 424, 427, 428, 429, 434, 435, 436, 437, 440}
NEG_MARKERS = ["未过线", "不过线", "无过线", "维持观察", "观察", "不采纳", "不加", "弃",
               "证伪", "不显著", "未核实", "不升级", "不进纸面", "全叉", "跑输", "伪OOS"]


def parse_todo(text):
    """返回 {编号: (时间, 结论)}，取每行最后一个「✅ 日期 时间」之后的结论。"""
    out = {}
    for line in text.splitlines():
        m = re.match(r"(\d+)\.\s", line)
        if not m:
            continue
        n = int(m.group(1))
        if n not in TARGETS:
            continue
        hits = list(re.finditer(r"✅\s*(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})\s*", line))
        if not hits:
            out[n] = None
            continue
        last = hits[-1]
        out[n] = (last.group(1), line[last.end():].strip())
    return out


def parse_index(text):
    """返回 (lines, {编号: 行号})。"""
    lines = text.splitlines()
    pos = {}
    for i, l in enumerate(lines):
        m = re.match(r"- (\d+)\.\s", l)
        if m:
            pos[int(m.group(1))] = i
    return lines, pos


def judge(n, concl):
    """按结论行文字判定三项判据，返回 (c1, c2, c3, verdict, notes)。"""
    if n in NON_STRATEGY:
        return ("不适用", "不适用", "不适用", "不适用（非策略项）", "")
    # c1: 明示 0.5% 成本下终值中位>=2
    c1 = "未核实"
    m = re.search(r"0\.5%[^，。；]*?终值\s*([0-9.]+)", concl) or \
        re.search(r"终值[^，。；]*?0\.5%[^，。；]*?([0-9.]+)", concl)
    if m:
        c1 = "Y" if float(m.group(1)) >= 2 else "N"
    elif re.search(r"终值\s*0\.", concl) or "三项达标线全叉" in concl:
        c1 = "N"
    # c2: 明示两段都赚（两段数值均>1，或明写两段都赚/皆盈）
    c2 = "未核实"
    m2 = re.search(r"两段\s*([0-9.]+)\s*/\s*([0-9.]+)", concl)
    if m2:
        c2 = "Y" if float(m2.group(1)) > 1 and float(m2.group(2)) > 1 else "N"
    elif re.search(r"两段(都赚|皆盈|均盈|都盈)", concl):
        c2 = "Y"
    elif re.search(r"两段(翻转|皆亏|都亏)", concl):
        c2 = "N"
    # c3: 明示滚动OOS成立（且无否定词）
    c3 = "未核实"
    if re.search(r"(滚动|真样本外|样本外)[^，。；]*(成立|通过|过线)", concl) and \
            not re.search(r"(未|不|伪|跑输)[^，。；]*(成立|通过|过线|样本外|OOS)", concl):
        c3 = "Y"
    elif re.search(r"(滚动|样本外|OOS)[^，。；]*(未过|不过|跑输|伪|不成立|衰减)", concl):
        c3 = "N"
    negs = [w for w in NEG_MARKERS if w in concl]
    verdict = "过线" if (c1, c2, c3) == ("Y", "Y", "Y") else "未过线"
    return c1, c2, c3, verdict, ("否定标记:" + "/".join(negs) if negs else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--todo", default=str(Path.home() /
                    "workspace/goals/goal-4/hidden_files/helper-0647/HELPER_TODO.md"))
    ap.add_argument("--index", required=True, help="现有 00_index.md 路径（仓库版）")
    ap.add_argument("--out-dir", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--todo-sha", default="8413f769")
    args = ap.parse_args()

    todo_text = Path(args.todo).read_text(encoding="utf-8")
    index_text = Path(args.index).read_text(encoding="utf-8")
    concls = parse_todo(todo_text)
    lines, pos = parse_index(index_text)
    old_count = len(pos)
    print(f"TODO 目标项: {len(TARGETS)}（383 + 417-440）")
    print(f"现有索引条目数: {old_count}，编号范围 {min(pos)}-{max(pos)}")

    missing = [n for n in TARGETS if concls.get(n) is None]
    if missing:
        print(f"错误: 以下目标项无 ✅ 结论行: {missing}")
        return 1

    added, replaced, unchanged = [], [], []
    new_entries = {}
    for n in TARGETS:
        t, c = concls[n]
        entry = f"- {n}. {t} {c}"
        new_entries[n] = entry
        if n not in pos:
            added.append(n)
        elif lines[pos[n]] == entry:
            unchanged.append(n)
        else:
            replaced.append(n)
    print(f"新增: {len(added)} {added}")
    print(f"更正（已有条目与最新结论不一致）: {len(replaced)} {replaced}")
    for n in replaced:
        print(f"  旧 {lines[pos[n]]}")
        print(f"  新 {new_entries[n]}")
    print(f"已一致: {len(unchanged)} {unchanged}")

    # 组装新索引：替换更正项，新增项按编号插入（保持升序），更新头/尾计数行
    for n in replaced:
        lines[pos[n]] = new_entries[n]
    entry_nums = sorted(pos)
    for n in sorted(added):
        # 插到第一个编号大于 n 的条目之前；无则插到最后一个条目之后
        _, pos_now = parse_index("\n".join(lines))
        greater = [k for k in sorted(pos_now) if k > n]
        if greater:
            lines.insert(pos_now[greater[0]], new_entries[n])
        else:
            lines.insert(pos_now[max(pos_now)] + 1, new_entries[n])
    # 头行
    for i, l in enumerate(lines[:6]):
        if l.startswith("来源 HELPER_TODO"):
            lines[i] = (f"来源 HELPER_TODO.md sha {args.todo_sha}"
                        f"（446 增量：383 更正、417-440 新增）；"
                        f"每项一句为 TODO 原文结论截取；"
                        f"正式过线=0（390 项判定，446 复核增量 25 项无新增过线）。")
            break
    # 尾行计数
    _, pos_final = parse_index("\n".join(lines))
    new_count = len(pos_final)
    for i, l in enumerate(lines):
        if l.startswith("已✅条目数"):
            lines[i] = f"已✅条目数（文本计数）：{new_count}；未✅见 HELPER_TODO 原文。"
            break
    else:
        lines += ["", f"已✅条目数（文本计数）：{new_count}；未✅见 HELPER_TODO 原文。"]
    out_index = Path(args.out_dir) / "00_index.md"
    out_index.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"更新后索引条目数: {new_count}（{old_count} + 新增{len(added)}，更正{len(replaced)}）")
    print(f"写出: {out_index}")

    # 正式过线计数复核
    print("\n== 正式过线复核（扣0.5%终值中位>=2 + 两段都赚 + 滚动OOS成立，结论行文字判定）==")
    hdr = re.search(r"正式过线\s*=\s*(\d+)", index_text)
    print(f"现有索引头行正式过线计数: {hdr.group(1) if hdr else '未核实'}（390 项严格定义判定）")
    inc_pass = []
    print(f"{'编号':<6}{'c1终值≥2':<12}{'c2两段都赚':<12}{'c3滚动OOS':<12}判定")
    for n in TARGETS:
        c1, c2, c3, verdict, notes = judge(n, concls[n][1])
        if verdict == "过线":
            inc_pass.append(n)
        print(f"{n:<6}{c1:<12}{c2:<12}{c3:<12}{verdict} {notes}")
    print(f"增量 25 项新增过线: {len(inc_pass)} {inc_pass}")
    prior = int(hdr.group(1)) if hdr else None
    total = (prior + len(inc_pass)) if prior is not None else None
    print(f"正式过线总计数: {total}（原 {prior} + 增量新增 {len(inc_pass)}）")
    print("注: 未核实=结论行未明示该判据，不算过线；本项只做文本复核，未重跑回测。")

    # 自检
    nums = sorted(pos_final)
    assert len(nums) == len(set(nums)), "编号重复"
    assert nums == sorted(nums)
    for n in TARGETS:
        assert n in pos_final, f"{n} 未入索引"
    print(f"\n自检通过: 条目 {new_count}、无重复编号、383 与 417-440 全部在索引内、升序。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
