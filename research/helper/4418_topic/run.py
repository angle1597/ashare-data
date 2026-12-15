#!/usr/bin/env python3
"""4418 全库已打勾项汇总表: parse HELPER_TODO.md checked lines -> SUMMARY.md.

Only the conclusion text after '✅ <timestamp>' is mined for numbers, so task
descriptions (which contain thresholds like 终值中位≥1.8, 已✅ mentions, etc.)
cannot contaminate extraction. Fields absent from the one-line conclusion are
reported as 未标注/—, never inferred. No backtest is re-run; numbers are copied
as written in the conclusion and not re-verified against each item's output.txt.
"""
import re
import collections
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "HELPER_TODO.md"

DONE_RE = re.compile(r"✅\s*(20\d\d-\d\d-\d\d\s+\d\d:\d\d)\s*")
ID_RE = re.compile(r"^\s*(\d+|[PK]\d+)[.、\s]\s*")
NUM = r"([+-]?\d+\.\d+)"

MEDIAN_PATTERNS = [
    re.compile(r"终值中位\s*[=＝]?\s*" + NUM),
    re.compile(r"中位终值\s*[=＝]?\s*" + NUM),
    re.compile(r"篮子中位\s*[=＝]?\s*" + NUM),
    re.compile(r"中位\s*[=＝]\s*" + NUM + r"\s*[x倍]"),
]
TERMINAL_RE = re.compile(r"终值\s*[=＝]?\s*" + NUM)
ODD_EVEN_RE = re.compile(r"奇\s*" + NUM + r"\s*/?\s*偶\s*" + NUM)
SEGMENT_RE = re.compile(r"(两段[^，。；、]{0,28})")
T_PATTERNS = [
    re.compile(r"(?:周|逐周)t\s*[=＝]?\s*" + NUM),
    re.compile(r"t值\s*[=＝]?\s*" + NUM),
    re.compile(r"(?<![A-Za-z])t\s*[=＝]\s*" + NUM),
]
FORMAL_RE = re.compile(r"formal_pass\s*=\s*([01])")


def first(patterns, text):
    for pat in patterns:
        m = pat.search(text)
        if m:
            return m.group(1)
    return None


def esc(s):
    return s.replace("|", "｜").strip()


def main():
    lines = SRC.read_text(encoding="utf-8", errors="replace").splitlines()
    rows, skipped_check_lines = [], 0
    for line in lines:
        m = DONE_RE.search(line)
        if not m:
            if "✅" in line:
                skipped_check_lines += 1  # e.g. the 规则 example line
            continue
        head, concl = line[: m.start()], line[m.end():].strip()
        idm = ID_RE.match(head)
        item_id = idm.group(1) if idm else "?"
        title = head[idm.end():] if idm else head
        title = re.split(r"[。：:]", title)[0].strip()[:42]
        formal_all = FORMAL_RE.findall(concl)
        formal = formal_all[-1] if formal_all else None
        odd_even = ODD_EVEN_RE.search(concl)
        seg = SEGMENT_RE.search(concl)
        if odd_even:
            segment = f"奇{odd_even.group(1)}/偶{odd_even.group(2)}"
        elif seg:
            segment = seg.group(1).strip()
        else:
            segment = None
        term = TERMINAL_RE.search(concl)
        rows.append({
            "id": item_id, "title": title, "time": m.group(1),
            "median": first(MEDIAN_PATTERNS, concl),
            "terminal": term.group(1) if term else None,
            "segment": segment,
            "t": first(T_PATTERNS, concl),
            "formal": formal, "formal_n": len(formal_all),
            "concl": concl,
        })

    n = len(rows)
    cov = {k: sum(r[k] is not None for r in rows)
           for k in ("median", "terminal", "segment", "t", "formal")}
    formal_counter = collections.Counter(r["formal"] for r in rows)
    id_counter = collections.Counter(r["id"] for r in rows if r["id"].isdigit())
    dups = {k: v for k, v in sorted(id_counter.items(), key=lambda x: int(x[0])) if v > 1}
    passes = [r for r in rows if r["formal"] == "1"]
    med_ge2 = [r for r in rows if r["median"] and float(r["median"]) >= 2.0]
    t_ge2 = [r for r in rows if r["t"] and float(r["t"]) >= 2.0]

    out = []
    out.append(f"source={SRC} total_lines={len(lines)}")
    out.append(f"done_rows(✅+timestamp)={n} check_lines_without_timestamp_skipped={skipped_check_lines}")
    out.append(f"numbered_rows={sum(r['id'].isdigit() for r in rows)} "
               f"pk_rows={sum(not r['id'].isdigit() for r in rows)} "
               f"unique_numbered_ids={len(id_counter)} duplicate_ids={dups}")
    for k in ("median", "terminal", "segment", "t", "formal"):
        out.append(f"coverage {k}: {cov[k]}/{n} = {cov[k]/n:.2%}")
    out.append(f"formal_pass distribution: 1={formal_counter.get('1',0)} "
               f"0={formal_counter.get('0',0)} unlabelled={formal_counter.get(None,0)} "
               f"multi_mention_rows={sum(r['formal_n']>1 for r in rows)} (value=last mention)")
    out.append(f"extracted median>=2.0 rows={len(med_ge2)} ids={[r['id'] for r in med_ge2]}")
    out.append(f"extracted t>=2.0 rows={len(t_ge2)}")
    out.append("formal_pass=1 rows:")
    for r in passes:
        out.append(f"  {r['id']} {r['time']} median={r['median']} terminal={r['terminal']} "
                   f"segment={r['segment']} t={r['t']} :: {r['concl'][:160]}")
    out.append("formal_pass=0")

    # ---- SUMMARY.md ----
    s = []
    s.append("# HELPER 全库已打勾项汇总表（4418）\n")
    s.append(f"数据源：`research/HELPER_TODO.md` 打勾行（✅+时间戳）共 **{n}** 项"
             f"（编号项 {sum(r['id'].isdigit() for r in rows)}，含重复编号 {dups} 各出现 2 次、按行保留；"
             f"P/K 项 {sum(not r['id'].isdigit() for r in rows)}）。"
             "只解析打勾后的一句结论，不重跑回测；数字为结论原文抄录，未逐项与各目录 output.txt 复核，未核实。"
             "结论里没写的字段记「—」，不推断、不回填。多数项是审计/台账/描述类而非策略回测，字段缺失不等于未达标。\n")
    s.append("## 字段覆盖率（如实）\n")
    s.append("| 字段 | 可提取 | 覆盖率 | 提取口径 |")
    s.append("|---|---|---|---|")
    s.append(f"| 终值中位 | {cov['median']}/{n} | {cov['median']/n:.2%} | 结论中「终值中位/中位终值/篮子中位」后首个数 |")
    s.append(f"| 终值（首个标注） | {cov['terminal']}/{n} | {cov['terminal']/n:.2%} | 结论中「终值」后首个数，可能是基线/子池/对照，非统一口径，不可横向排名 |")
    s.append(f"| 两段/奇偶 | {cov['segment']}/{n} | {cov['segment']/n:.2%} | 「奇x/偶y」优先，否则「两段…」片段 |")
    s.append(f"| t 值 | {cov['t']}/{n} | {cov['t']/n:.2%} | 「周t/逐周t」优先，其次 t值/t= |")
    s.append(f"| formal_pass（是否达标） | {cov['formal']}/{n} | {cov['formal']/n:.2%} | 结论中 formal_pass=0/1（多处出现取末处）；未标注≠未达标，早期项无此约定 |")
    s.append(f"\nformal_pass 分布：=1 共 {formal_counter.get('1',0)} 项，=0 共 {formal_counter.get('0',0)} 项，"
             f"未标注 {formal_counter.get(None,0)} 项。提取到的终值中位 ≥2.0 共 {len(med_ge2)} 项"
             f"（编号 {[r['id'] for r in med_ge2]}），t≥2.0 共 {len(t_ge2)} 项；"
             "均为结论原文口径，未做多重检验折扣，不构成过线判定。\n")
    s.append("## formal_pass=1 项（全部，含其自带保留条件）\n")
    s.append("| 编号 | 时间 | 终值中位 | 终值 | 两段/奇偶 | t | 结论原文（截断） |")
    s.append("|---|---|---|---|---|---|---|")
    for r in passes:
        s.append(f"| {r['id']} | {r['time']} | {r['median'] or '—'} | {r['terminal'] or '—'} | "
                 f"{esc(r['segment'] or '—')} | {r['t'] or '—'} | {esc(r['concl'][:180])} |")
    s.append("\n注：上表 6 项中 3071/3076/3081 为 62 爆发日不进槽的样本内变体（周 t 均 <2、无真 OOS），"
             "4241/4324/4329 为数百只组合因子（非单票）；均非可直接交易的单票过线主线，保留条件见结论原文。\n")
    s.append("## 全部已打勾项\n")
    s.append("| 编号 | 标题 | 完成时间 | 终值中位 | 终值(首个) | 两段/奇偶 | t | formal_pass | 达标 | 结论（截断120字） |")
    s.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        verdict = {"1": "达标", "0": "未达标/非候选", None: "未标注"}[r["formal"]]
        s.append(f"| {r['id']} | {esc(r['title'])} | {r['time']} | {r['median'] or '—'} | "
                 f"{r['terminal'] or '—'} | {esc(r['segment'] or '—')} | {r['t'] or '—'} | "
                 f"{r['formal'] or '—'} | {verdict} | {esc(r['concl'][:120])} |")
    s.append("\nformal_pass=0（4418 为汇总任务，非策略候选）\n")

    (HERE / "SUMMARY.md").write_text("\n".join(s) + "\n", encoding="utf-8")
    (HERE / "output.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    print(f"SUMMARY.md rows={n} bytes={(HERE/'SUMMARY.md').stat().st_size}")


if __name__ == "__main__":
    main()
