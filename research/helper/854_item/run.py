#!/usr/bin/env python3
"""854 全部已完成项 report.md P2 表头合规自查（只读，不改他人文件）。

全集：同目录上级 HELPER_TODO.md 快照中打勾项。
  编号项：打勾行去重编号 + 「改号NNN完成」的顺延编号（761-765 重号处置）；
  特殊项：K1/K2、P1-P5（本地显式路径映射，找不到标未核实）。
本地 report 来源：~/workspace/goals/goal-4/hidden_files/helper-*/**/report.md
  （+ P1-P5 的 report_P*.md）。编号映射优先级：父目录名 ^0*NNN[_-] >
  祖先目录 helper-NNN > 标题首行编号。同号多份取 mtime 最新一份并打印 MULTI。
找不到本地 report 的打勾项标「未核实」，不判不合规（仓库版未拉取）。
合规判定（写死）：只看表头区（开头至「可复跑命令」行，缺该行取前60行）
  内 markdown 表格（竖表首列为标签、横表表头行各列为标签），13 格关键词：
  标签须含：1样本数 2区间 3宇宙 8两段 9逐年 11对照组 12样本外 13结论，
  10标签含周+t（或行文含按周/周等权）；行文（标签+值）须含：
  4入场+离场/入离场 6终值+(中位|p10) 7回撤；5成本三列=表头区表格文本
  中「成本」与 0.25/0.5/1% 三档齐现（可分行分列）。对应值格须非空。
  同义变体（如「宇宙口径」「入离场」、成本分三行、终值/回撤写在成本行值里）
  按关键词放行——本查是关键词齐全性，不验数值正确性、不验值格内容质量。
零参数搜索。输出逐项清单供 report.md 复制。
"""
import collections
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent  # hidden_files
TODO = HERE.parent / "HELPER_TODO.md"

CELLS = ["样本数", "区间", "宇宙与ST/退市口径", "入场与离场时点",
         "成本0.25%/0.5%/1%三列", "终值中位p10p90", "最大回撤",
         "两段2021-23/2024-26", "逐年", "按周等权t值",
         "对照组及差值t", "滚动样本外", "结论一句"]
SUPPLEMENT = {
    "样本数": "补笔数/独立周数（从该项 output.txt 复制，无则写不适用+原因）",
    "区间": "补入场/收益区间起止日与面板区间",
    "宇宙与ST/退市口径": "补宇宙范围、point-in-time isST 剔除、退市股保留口径",
    "入场与离场时点": "补信号/入场/离场时点与 T+1 可执行性（非回测写不适用+原因）",
    "成本0.25%/0.5%/1%三列": "补 0.25%/0.5%/1% 三档成本对应结果（从 output.txt 复制）",
    "终值中位p10p90": "补 0.5% 成本终值中位/p10/p90（确定性单路径写退化分布）",
    "最大回撤": "补最大回撤（注明成本档与中位/单路径口径）",
    "两段2021-23/2024-26": "补 2021-23 与 2024-26 两段结果",
    "逐年": "补 2021-2026 逐年结果（2026 注明截止日）",
    "按周等权t值": "补按周等权 t 值（注明周数与周划分口径）",
    "对照组及差值t": "补主板等权+同期随机对照及差值 t（不适用写原因）",
    "滚动样本外": "补滚动样本外结果（无参数/未做写不适用或未核实+原因）",
    "结论一句": "补一句话结论（过线/观察/证伪，含关键数字）",
}


def checked_ids():
    ids, lines_checked, renumbered = set(), 0, []
    for line in TODO.read_text(errors="ignore").splitlines():
        m = re.match(r"\s*(\d+)\.\s", line)
        if m and "✅" in line:
            lines_checked += 1
            ids.add(int(m.group(1)))
            r = re.search(r"改号(\d+)完成", line)
            if r:
                ids.add(int(r.group(1)))
                renumbered.append(int(r.group(1)))
    return ids, lines_checked, renumbered


def map_number(p):
    parts = p.relative_to(ROOT).parts[:-1]
    for comp in reversed(parts):
        m = re.match(r"0*(\d{1,3})(?:[_-].*)?$", comp)
        if m and int(m.group(1)) <= 860:
            return int(m.group(1))
        m = re.match(r"helper-0*(\d{1,3})[a-z]?(?:[_-].*)?$", comp)
        if m and int(m.group(1)) <= 860:
            return int(m.group(1))
    head = p.read_text(errors="ignore")[:500]
    m = re.search(r"^#\s*(?:第)?0*(\d{1,3})\b", head, re.M)
    return int(m.group(1)) if m else None


def head_labels(text):
    lines = text.splitlines()
    head, has_cmd = [], False
    for ln in lines:
        head.append(ln)
        # 只认行首的命令标记，避免表值里顺带提及「可复跑」截断表头区
        if re.match(r"\s*#{0,3}\s*\*{0,2}可复跑", ln):
            has_cmd = True
            break
    if not has_cmd:
        head = lines[:60]
    rows = []
    for ln in head:
        s = ln.strip()
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if cells and set(cells[0]) <= set("-: "):
                rows.append(("SEP", cells))
            elif cells:
                rows.append(("ROW", cells))
    labels = []  # (label, value)
    for i, (kind, cells) in enumerate(rows):
        if kind == "SEP":
            continue
        # 横表表头：下一行是分隔行且列数>=5
        if (i + 1 < len(rows) and rows[i + 1][0] == "SEP"
                and len(cells) >= 5):
            data = next((c for k, c in rows[i + 2:] if k == "ROW"), [])
            for j, lab in enumerate(cells):
                labels.append((lab, data[j] if j < len(data) else ""))
        elif len(cells) >= 2:
            labels.append((cells[0], cells[1]))
        elif cells:
            labels.append((cells[0], ""))
    return labels, has_cmd


def check_cells(labels):
    labs = [(re.sub(r"\s+", "", l), re.sub(r"\s+", "", l + " " + v), v.strip())
            for l, v in labels]

    def lab(pred):
        return any(pred(l) and v for l, _t, v in labs)

    def row(pred):
        return any(pred(t) and v for _l, t, v in labs)

    blob = " ".join(t for _l, t, v in labs if v)
    ok = {}
    ok["样本数"] = lab(lambda l: "样本数" in l)
    ok["区间"] = lab(lambda l: "区间" in l)
    ok["宇宙与ST/退市口径"] = lab(lambda l: "宇宙" in l)
    ok["入场与离场时点"] = row(
        lambda t: ("入场" in t and "离场" in t) or "入离场" in t)
    ok["成本0.25%/0.5%/1%三列"] = (
        "成本" in blob and "0.25" in blob and "0.5" in blob and "1%" in blob)
    ok["终值中位p10p90"] = row(
        lambda t: "终值" in t and ("中位" in t or "p10" in t))
    ok["最大回撤"] = row(lambda t: "回撤" in t)
    ok["两段2021-23/2024-26"] = lab(lambda l: "两段" in l)
    ok["逐年"] = lab(lambda l: "逐年" in l)
    ok["按周等权t值"] = (lab(lambda l: "周" in l and "t" in l.lower())
                          or row(lambda t: "按周" in t or "周等权" in t))
    ok["对照组及差值t"] = lab(lambda l: "对照组" in l)
    ok["滚动样本外"] = lab(lambda l: "样本外" in l)
    ok["结论一句"] = lab(lambda l: "结论" in l)
    return [c for c in CELLS if not ok[c]]


def main():
    ids, lines_checked, renumbered = checked_ids()
    print(f"TODO snapshot={TODO}")
    print(f"CHECKED numbered_lines={lines_checked} distinct_ids={len(ids)} "
          f"renumbered_added={sorted(renumbered)} id_range={min(ids)}..{max(ids)}")

    by_id = collections.defaultdict(list)
    unmapped = []
    for p in sorted(ROOT.glob("helper-*/**/report.md")):
        n = map_number(p)
        if n is None:
            unmapped.append(p)
        else:
            by_id[n].append(p)
    print(f"LOCAL report_files={sum(len(v) for v in by_id.values()) + len(unmapped)} "
          f"mapped_numbers={len(by_id)} unmapped_files={len(unmapped)}")
    for p in unmapped:
        print(f"UNMAPPED {p.relative_to(ROOT)}")

    special = {
        "K1": ROOT / "helper-run-20261211-1427/K1K2/stage/K1_10d50_hit_rate/report.md",
        "K2": ROOT / "helper-run-20261211-1427/K1K2/stage/K2_benchmark/report.md",
    }
    for i in range(1, 6):
        special[f"P{i}"] = ROOT / f"helper-20261212-0917/P_replay/report_P{i}.md"

    results = {}  # id -> (status, missing, path, has_cmd)
    multi = []
    for n in sorted(ids):
        cands = by_id.get(n, [])
        if not cands:
            results[n] = ("未核实", [], None, None)
            continue
        if len(cands) > 1:
            multi.append((n, len(cands)))
        p = max(cands, key=lambda x: x.stat().st_mtime)
        labels, has_cmd = head_labels(p.read_text(errors="ignore"))
        missing = check_cells(labels)
        results[n] = ("合规" if not missing else "不合规", missing, p, has_cmd)
    for name, p in special.items():
        if p.exists():
            labels, has_cmd = head_labels(p.read_text(errors="ignore"))
            missing = check_cells(labels)
            results[name] = ("合规" if not missing else "不合规", missing, p, has_cmd)
        else:
            results[name] = ("未核实", [], None, None)

    total = len(results)
    found = [k for k, v in results.items() if v[2] is not None]
    compliant = [k for k, v in results.items() if v[0] == "合规"]
    noncomp = [k for k, v in results.items() if v[0] == "不合规"]
    unverified = [k for k, v in results.items() if v[0] == "未核实"]
    no_cmd = [k for k in found if not results[k][3]]
    print(f"UNIVERSE total={total} (numbered={len(ids)} special={len(special)}) "
          f"local_found={len(found)} coverage={len(found) / total:.4f} "
          f"compliant={len(compliant)} noncompliant={len(noncomp)} "
          f"unverified_missing_local={len(unverified)}")
    print(f"RATES compliant_of_found={len(compliant)}/{len(found)}="
          f"{len(compliant) / max(len(found), 1):.4f} "
          f"noncompliant_of_found={len(noncomp)}/{len(found)}="
          f"{len(noncomp) / max(len(found), 1):.4f}")
    print(f"MULTI_COPY numbers={len(multi)} detail={multi}")
    print(f"NO_RERUN_CMD_IN_HEAD count={len(no_cmd)} ids={no_cmd}")

    miss_counter = collections.Counter()
    for k in noncomp:
        miss_counter.update(results[k][1])
    print("MISSING_CELL_COUNTS " + " ".join(
        f"{c}={miss_counter.get(c, 0)}" for c in CELLS))

    patterns = collections.defaultdict(list)
    for k in noncomp:
        patterns[tuple(results[k][1])].append(k)
    print(f"NONCOMPLIANT_PATTERNS={len(patterns)}")
    for pat, ks in sorted(patterns.items(), key=lambda x: (-len(x[1]), str(x[1][0]))):
        print(f"PATTERN count={len(ks)} missing={'/'.join(pat)} ids={ks}")
        for c in pat:
            print(f"  SUPPLEMENT {c}: {SUPPLEMENT[c]}")

    print("NONCOMPLIANT_DETAIL_BEGIN")
    for k in noncomp:
        st, missing, p, has_cmd = results[k]
        print(f"NONCOMPLIANT id={k} missing={'/'.join(missing)} "
              f"rerun_cmd={'yes' if has_cmd else 'no'} "
              f"path={p.relative_to(ROOT)}")
    print("NONCOMPLIANT_DETAIL_END")
    print(f"UNVERIFIED_IDS={unverified}")
    print("COMPLIANT_IDS=" + ",".join(str(k) for k in compliant))
    print("854 DONE")


if __name__ == "__main__":
    main()
