#!/usr/bin/env python3
"""941: parse local HELPER_TODO.md check-off annotations -> 00_index.md.

Scope/caliber: local copy only (may lag repo); a row counts as done iff its
line contains the check mark. No repo access, no TODO modification.
Classification is mechanical keyword rules on the annotation text only
(see rules below); it does not re-adjudicate any backtest.
"""
import collections
import hashlib
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
TODO = HERE.parent.parent / "HELPER_TODO.md"
OUT = HERE / "00_index.md"

NUM_RE = re.compile(r"^(\d+)[.．、]\s*(.*)$")
SPECIAL_RE = re.compile(r"^([PK]\d)\s+(.*)$")
TS_RE = re.compile(r"^\s*20\d\d-\d\d-\d\d\s+\d\d:\d\d\s*")
RENUMBER_RE = re.compile(r"改号(\d+)完成")

# Classification rules (priority order, annotation text only):
# 1. unchecked -> pending
# 2. pass: annotation positively claims formal pass of the bar
#    (0.5% cost median terminal >=2x, both segments profitable, rolling OOS).
#    Negated mentions never count.
PASS_RE = re.compile(
    r"正式过线\s*[=＝:：]?\s*[1-9]|已正式过线|过线候选[:：]\s*[^无]"
)
# 3. falsified: annotation itself falsifies the direction; meta/summary
#    mentions (counts, dead-ends lists) are excluded.
FALSIFY_RE = re.compile(r"证伪|全灭|不成立|结论不兼容|达标线全叉")
META_RE = re.compile(r"证伪\d|证伪/观察|已证伪方向|证伪数字|证伪/关闭\d|证伪清单")
# 4. other checked -> pending (observe / not passed / unverified / descriptive)


def classify(checked, ann):
    if not checked:
        return "待定", "未打勾"
    if PASS_RE.search(ann):
        return "通过", "注记宣称正式过线"
    if FALSIFY_RE.search(ann) and not META_RE.search(ann):
        return "证伪", "注记明示证伪/全灭/不成立"
    if "观察" in ann:
        return "待定", "观察未升级"
    if re.search(r"无过线|未过线|不过线|未达标|不达标", ann):
        return "待定", "未过线"
    if "未核实" in ann:
        return "待定", "含未核实"
    return "待定", "描述/汇总/数据类,无过线判定"


def title_of(body):
    t = body.split("✅")[0]
    t = re.split(r"交付\s*research|（交付|【卡点|【试点|【半判定|【定义", t)[0]
    t = t.strip(" 。；;：:")
    return (t[:70] + "…") if len(t) > 70 else t


def conclusion_of(body, checked):
    if checked:
        return TS_RE.sub("", body.split("✅", 1)[1]).strip()
    m = re.search(r"【([^】]*)】", body)
    if m:
        return "未打勾注记: " + m.group(1).strip()
    return "未打勾,尚无结论注记(以本地TODO为准)"


def esc(s):
    return s.replace("|", "\\|").replace("\n", " ").strip()


def main():
    raw = TODO.read_bytes()
    lines = raw.decode("utf-8").splitlines()
    rows = []
    for lineno, line in enumerate(lines, 1):
        m = NUM_RE.match(line)
        if m:
            sid, body = m.group(1), m.group(2)
            sort_key = (1, int(sid), lineno)
        else:
            m2 = SPECIAL_RE.match(line)
            if m2 and "✅" in line:
                sid, body = m2.group(1), m2.group(2)
                sort_key = (0, int(sid[1:]) + (0 if sid[0] == "P" else 10), lineno)
            else:
                continue
        checked = "✅" in body
        ann = body.split("✅", 1)[1] if checked else ""
        cls, basis = classify(checked, ann)
        disp = sid
        rn = RENUMBER_RE.search(ann)
        if rn:
            disp = f"{sid}(改号{rn.group(1)})"
        rows.append((sort_key, disp, title_of(body), checked,
                     conclusion_of(body, checked), cls, basis, lineno))
    rows.sort(key=lambda r: r[0])

    numbered = [r for r in rows if r[1][0].isdigit()]
    special = [r for r in rows if not r[1][0].isdigit()]
    checked = [r for r in rows if r[3]]
    unchecked = [r for r in rows if not r[3]]
    cls_count = collections.Counter(r[5] for r in rows)
    basis_count = collections.Counter(r[6] for r in rows)
    formal_pass = [r[1] for r in rows if r[5] == "通过"]
    dup_nums = [n for n, c in collections.Counter(
        r[1].split("(")[0] for r in numbered).items() if c > 1]
    present = {int(r[1].split("(")[0]) for r in numbered}
    missing = [n for n in range(1, max(present) + 1) if n not in present]
    unchecked_ids = [r[1] for r in unchecked]
    lineage = {}
    for n in (441, 446, 451, 456, 463, 468, 556, 561, 566):
        hit = [r[4] for r in numbered if r[1] == str(n)]
        lineage[n] = hit[0] if hit else "未找到"

    out = []
    out.append("# 00_index — HELPER_TODO 全部条目一句结论索引(941项汇总)")
    out.append("")
    out.append("口径: 数据源为本地 `HELPER_TODO.md`(可能略旧于仓库,以本地打勾注记为准,"
               "不回填、不改TODO、不推仓库);一行编号项=一项,打勾=行内含✅;"
               "一句结论摘自打勾注记原文(去时间戳),关键数字随注记保留,不另行核实复算。"
               "931-941在本本地副本中尚未打勾(含本941项本身),stage目录已有交付不回填。")
    out.append("")
    out.append(f"计数: 总项{len(rows)}(编号项{len(numbered)}行+特殊项P1-P5/K1-K2共{len(special)}项),"
               f"打勾{len(checked)},未打勾{len(unchecked)},"
               f"通过(正式过线){cls_count.get('通过', 0)},证伪{cls_count.get('证伪', 0)},"
               f"待定{cls_count.get('待定', 0)}。")
    out.append("")
    out.append("分类规则(机械关键词,只看注记原文,不重判回测,优先级自上而下): "
               "①未打勾→待定;②通过=注记正面宣称正式过达标线(扣0.5%终值中位≥2倍、两段都赚、滚动样本外成立),"
               "无过线/未过线/不过线/正式过线无/仍为0等否定表述不算;"
               "③证伪=注记明示证伪/全灭/不成立/结论不兼容/达标线全叉(汇总类证伪计数、已证伪清单类提及除外);"
               "④其余已打勾→待定(观察未升级/未过线/含未核实/描述·汇总·数据类无过线判定),"
               "待定不等于策略成立。")
    out.append("")
    out.append(f"编号异常: 重号{dup_nums}(第二组注记自述改号781-785),"
               f"缺号{missing},即781-785即761-765改号行,索引保留原行编号并标注改号,不丢行不合并。")
    out.append("")
    out.append("正式过线历次复核线索(摘自对应项注记): " +
               "; ".join(f"{n}项「{lineage[n]}」" for n in (441, 446, 451, 456)) +
               "。其后463/468/556/561/566注记同为正式过线仍0(见下表对应行)。")
    out.append("")
    out.append("| 编号 | 标题 | 判定 | 依据 | 一句结论(摘自打勾注记,含关键数字) |")
    out.append("|---|---|---|---|---|")
    for _, disp, title, _chk, concl, cls, basis, _ln in rows:
        out.append(f"| {esc(disp)} | {esc(title)} | {cls} | {esc(basis)} | {esc(concl)} |")
    out.append("")
    OUT.write_text("\n".join(out), encoding="utf-8")

    print(f"todo_file {TODO}")
    print(f"todo_sha256 {hashlib.sha256(raw).hexdigest()}")
    print(f"todo_lines {len(lines)}")
    print(f"total_rows {len(rows)} numbered_rows {len(numbered)} special_rows {len(special)}")
    print(f"checked {len(checked)} unchecked {len(unchecked)}")
    print(f"numbered_checked {sum(1 for r in numbered if r[3])} "
          f"numbered_unchecked {sum(1 for r in numbered if not r[3])}")
    print(f"class_pass_formal {cls_count.get('通过', 0)} "
          f"class_falsified {cls_count.get('证伪', 0)} class_pending {cls_count.get('待定', 0)}")
    print(f"formal_pass_ids {formal_pass}")
    print("basis_counts " + " ".join(f"{k}={v}" for k, v in sorted(basis_count.items())))
    print(f"dup_numbers {dup_nums} missing_numbers {missing}")
    print(f"unchecked_ids {unchecked_ids}")
    for n in (441, 446, 451, 456, 463, 468, 556, 561, 566):
        print(f"lineage_{n} {lineage[n]}")
    idx = OUT.read_bytes()
    print(f"index_file {OUT} bytes {len(idx)} sha256 {hashlib.sha256(idx).hexdigest()}")
    print("index_table_rows " + str(
        sum(1 for l in idx.decode("utf-8").splitlines() if l.startswith("| ")) - 1))
    assert len(checked) + len(unchecked) == len(rows)
    assert sum(cls_count.values()) == len(rows)
    print("assertions OK")


if __name__ == "__main__":
    main()
