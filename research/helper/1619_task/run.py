#!/usr/bin/env python3
"""1619 总结报告：HELPER_TODO 全部✅行过线/证伪/未定-观察三分类。

数据源：HELPER_TODO 全文（argv[1] 指定；缺省依次找同目录上级 HELPER_TODO_new3.md、
仓库布局 ../../HELPER_TODO.md）。只抽✅行，结论逐字摘自✅之后文本，禁止手写数字：
本脚本同时生成同目录 report.md 并把 output 打到 stdout（重定向为 output.txt），
两处数字同源同算。

分类规则（按序命中，规则名随每项打印，可复跑；这是结论语义分诊，不是重新判定）：
  R0 正式过线：结论含正向过线表述（正式过线/过线候选/达标/已通过/全过）且无任一
     否定式（无过线/未过线/不过线/无正式过线/正式过线=0·仍0·为零/无新过线/非过线/
     不构成过线/接近达标/不得当已通过/无策略达标/不达标/随机显著≠达标 等）。
     单格过线但同句无过线（841）、验收过线但无过线新候选（1560）按否定式排除。
  R1 考题/冻结/回放类（K/P号）与行政/审计/汇总类（标题或结论含索引/DAILY/汇总/
     总表/台账/记录器/盘点/审计/排查/数据落地/复查/核查/缺口/补格/验收过线等）
     → 未定-观察（本项本身不判定策略生死）。
  R2 结论明示观察/纸面/预注册/维持/定级不变/不升级/只审计/只诊断/只描述/待重跑等，
     或诊断类标题（最大回撤/容量/滑点/邻域/归因/拆账/分层/集中度/相关性/重叠/
     敏感性/分布/占比）且无强证伪词 → 未定-观察（变体被否但主线未关，或待样本外）。
  R3 结论以证伪/全灭/判死开头或含维持证伪/判定证伪/明确证伪/直接关闭（优先于R2），
     或强证伪词（证伪/全灭/判死/关闭/不成立/无效/明确避开/不进选股/两段皆亏/
     死在/全叉）→ 证伪。
  R4 结论含无过线/不过线/未过线/无正式过线/非过线/不构成过线 → 证伪
     （该项所测主张/变体未过线即按证伪记；主线诊断类多已在 R1/R2 分流）。
  R5 结论含其他负向判定（不显著/失败/不采纳/不采用/救不回/皆亏/全负/不进/避开）
     → 证伪。
  R6 其余（数据/基础设施/无判定词）→ 未定-观察。
边界抽查：同时命中 R2 与 R3/R4 的项、以及 R0 近失项，脚本单列 BOUNDARY 行。
1615 前视发现单列（逐字摘其✅结论）。
"""
import collections
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

NEG_PASS = ["无过线", "未过线", "不过线", "无正式过线", "正式过线=0", "正式过线仍0",
            "正式过线为零", "正式过线仍为零", "正式过线无", "无新过线", "非过线",
            "不构成过线", "不构成新过线", "接近达标", "不得当已通过", "无策略达标",
            "不达标", "≠达标", "非单策略过线", "无候选过线", "无候选升级过线",
            "过线候选无", "无新增过线", "维持不等于过线", "不作过线", "无过线新候选",
            "无一过", "未通过", "不通过", "正式过线复核仍为0", "正式过线复核仍0", "正式过线0", "正式过线仍为0",
            "过线0", "非新过线", "达标线全叉", "无干净真样本外过线"]
POS_PASS = ["正式过线", "过线候选", "达标线全过", "三线全过", "正式通过",
            "判定过线", "列入过线", "过线定级", "已通过"]
# R0 近失（人工抽查）：看似过线但被否定式/口径限定排除的表述
NEAR_PASS = ["单格过线", "验收过线", "接近达标", "过冻结判据",
             "过线候选", "非单策略过线", "随机显著≠达标", "达标线全叉"]
ADMIN = ["索引", "DAILY", "00_index", "00_summary", "SUMMARY", "总表", "台账",
         "记录器", "盘点", "审计", "排查", "数据落地", "复查", "并入", "预写",
         "汇总", "总结", "一致性", "触发日历", "dry-run", "增量节", "清单总复核",
         "诚实总结", "索引更新", "index", "DEAD_ENDS", "核查", "缺口",
         "补格", "验收过线", "校准"]
OBSERVE = ["观察", "纸面", "预注册", "定级不变", "维持", "不升级", "只审计",
           "只诊断", "只描述", "只记录", "待重跑", "待落地", "待填", "未开始",
           "不改规则", "不挑", "事后", "诊断", "归因", "拆账", "冻结"]
STRONG_FALSIFY = ["证伪", "全灭", "判死", "关闭", "不成立", "无效", "明确避开",
                  "不进选股", "两段皆亏", "死在", "全叉", "判负", "永久不进"]
NOPASS = ["无过线", "不过线", "未过线", "无正式过线", "非过线", "不构成过线",
          "不构成新过线", "无新过线"]
DIAG_TITLE = ["最大回撤", "连亏", "容量", "滑点", "邻域", "归因", "拆账",
              "分层", "集中度", "相关性", "重叠", "敏感性", "分布", "占比"]
NEG_OTHER = ["不显著", "失败", "不采纳", "不采用", "救不回", "皆亏", "全负",
             "不进", "避开", "无边际", "救不", "全输", "跑输随机"]


def find_source():
    if len(sys.argv) > 1:
        return sys.argv[1]
    for cand in [os.path.join(HERE, "..", "HELPER_TODO_new3.md"),
                 os.path.join(HERE, "..", "..", "HELPER_TODO.md"),
                 os.path.join(HERE, "HELPER_TODO.md")]:
        if os.path.exists(cand):
            return cand
    raise SystemExit("HELPER_TODO source not found; pass path as argv[1]")


def classify(item_id, title, concl):
    """Return (class, rule, boundary_flags)."""
    flags = []
    pos = [k for k in POS_PASS if k in concl]
    neg = [k for k in NEG_PASS if k in concl]
    if pos and not neg:
        return "过线", "R0_正式过线:" + "/".join(pos), flags
    near = [k for k in NEAR_PASS if k in concl]
    if near and neg:
        flags.append("R0近失 near=" + "/".join(near) + " neg=" + "/".join(neg))
    admin = [k for k in ADMIN if k in title or k in concl]
    obs = [k for k in OBSERVE if k in concl]
    strong = [k for k in STRONG_FALSIFY if k in concl]
    nopass = [k for k in NOPASS if k in concl]
    if obs and strong:
        flags.append("R2与R3同现 obs=" + "/".join(obs[:3]) +
                     " falsify=" + "/".join(strong[:3]))
    if item_id[:1] in ("K", "P"):
        return "未定-观察", "R1_考题冻结回放类", flags
    if admin:
        return "未定-观察", "R1_行政审计汇总:" + "/".join(admin[:3]), flags
    head = re.sub(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2} ", "", concl)
    if head.startswith(("证伪", "全灭", "判死")) or any(
            k in concl for k in ["维持证伪", "判定证伪", "明确证伪", "直接关闭"]):
        return "证伪", "R3_强证伪判定", flags
    if obs:
        return "未定-观察", "R2_明示观察:" + "/".join(obs[:3]), flags
    diag = [k for k in DIAG_TITLE if k in title]
    if diag and not strong:
        return "未定-观察", "R2_诊断类标题:" + "/".join(diag[:3]), flags
    if strong:
        return "证伪", "R3_强证伪:" + "/".join(strong[:3]), flags
    if nopass:
        return "证伪", "R4_未过线:" + "/".join(nopass[:3]), flags
    neg_other = [k for k in NEG_OTHER if k in concl]
    if neg_other:
        return "证伪", "R5_负向判定:" + "/".join(neg_other[:3]), flags
    return "未定-观察", "R6_无判定词", flags


def main():
    src = find_source()
    raw = open(src, "rb").read()
    text = raw.decode("utf-8")
    sha = hashlib.sha256(raw).hexdigest()[:16]
    items, unchecked, skipped_rule = [], [], 0
    for ln, line in enumerate(text.splitlines(), 1):
        if line.startswith("规则：") and "✅" in line:
            skipped_rule += 1
            continue
        m = re.match(r"^([PK]\d+|\d+)(?:\.|\s)", line)
        if "✅" in line:
            title, concl = line.split("✅", 1)
            items.append({"id": m.group(1) if m else "?", "ln": ln,
                          "title": title.strip(), "concl": concl.strip()})
        elif m and m.group(1).isdigit():
            unchecked.append((m.group(1), ln))
    for it in items:
        it["cls"], it["rule"], it["flags"] = classify(it["id"], it["title"], it["concl"])
    counts = collections.Counter(it["cls"] for it in items)
    rule_counts = collections.Counter(it["rule"].split(":")[0] for it in items)
    ids = [it["id"] for it in items]
    dup_ids = sorted([k for k, v in collections.Counter(ids).items() if v > 1],
                     key=lambda x: (len(x), x))
    passed = [it for it in items if it["cls"] == "过线"]
    boundary = [it for it in items if it["flags"]]
    item1615 = [it for it in items if it["id"] == "1615"]

    out = []
    out.append(f"SOURCE path={src} bytes={len(raw)} sha256_16={sha} "
               f"lines={len(text.splitlines())}")
    out.append(f"FUNNEL checked_lines={len(items)} skipped_rule_example={skipped_rule} "
               f"unchecked_numbered={len(unchecked)} "
               f"unchecked_ids={','.join(i for i, _ in unchecked)}")
    out.append(f"COUNTS 过线={counts.get('过线', 0)} 证伪={counts.get('证伪', 0)} "
               f"未定-观察={counts.get('未定-观察', 0)} total={len(items)} "
               f"sum_check={sum(counts.values()) == len(items)}")
    out.append("RULE_COUNTS " + " ".join(f"{k}={v}" for k, v in
                                          sorted(rule_counts.items())))
    out.append(f"DUP_IDS checked_id_duplicates={','.join(dup_ids) if dup_ids else 'none'}"
               f" (同号多行按行计数)")
    out.append(f"FORMAL_PASS n={len(passed)} ids={','.join(it['id'] for it in passed) or 'none'}")
    for it in passed:
        out.append(f"PASS {it['id']} L{it['ln']} [{it['rule']}] {it['concl']}")
    out.append(f"BOUNDARY n={len(boundary)} (R0近失或R2观察与R3强证伪同现，人工抽查对象)")
    for it in boundary:
        out.append(f"BOUNDARY {it['id']} L{it['ln']} cls={it['cls']} "
                   f"flags={';'.join(it['flags'])} concl={it['concl']}")
    out.append("ITEM1615_LOOKAHEAD")
    for it in item1615:
        out.append(f"1615 L{it['ln']} cls={it['cls']} [{it['rule']}] {it['concl']}")
    for cls in ["过线", "证伪", "未定-观察"]:
        sub = [it for it in items if it["cls"] == cls]
        out.append(f"LIST {cls} n={len(sub)}")
        for it in sub:
            out.append(f"{cls} {it['id']} L{it['ln']} [{it['rule']}] {it['concl']}")
    out.append("DONE")
    output = "\n".join(out) + "\n"
    sys.stdout.write(output)

    # report.md 同源生成：数字全部取自上面同一批计算，结论逐字摘录。
    r = []
    r.append("# 1619 总结报告：帮手全部项目过线/证伪/未定清单（2026-12-13）\n")
    r.append("## P2固定表（本项不跑回测，只抽取 HELPER_TODO 全部✅行结论分类；"
             "数字全部来自 output.txt 脚本抽取，不适用格注明）\n")
    r.append("| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场离场时点 | "
             "成本0.25/0.5/1%三列（终值中位） | 终值中位p10p90（0.5%） | "
             "最大回撤（0.5%中位） | 两段2021-23/2024-26（0.5%） | 逐年（0.5%） | "
             "按周等权t | 对照组（主板等权+同期随机）及差值t | 滚动样本外 | 结论一句 |")
    r.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    r.append(f"| 不适用（文档汇总）：✅行{len(items)}条逐字抽取分类、"
             f"未打勾编号项{len(unchecked)}条不入分类 | 源 HELPER_TODO 全文 "
             f"{len(raw)}字节 sha256前16={sha} | 不适用 | 不适用 | "
             f"不适用（各结论内终值沿原文逐字，未重算） | 不适用 | 不适用 | "
             f"不适用 | 不适用 | 不适用 | 不适用 | 不适用 | "
             f"正式过线{counts.get('过线', 0)}、证伪{counts.get('证伪', 0)}、"
             f"未定-观察{counts.get('未定-观察', 0)}（共{len(items)}条✅行）；"
             f"1615前视发现单列于下 |")
    r.append("\n可复跑命令：`cd ~/workspace/goals/goal-4/hidden_files/helper-1327-1213/"
             "1619_task && python3 run.py > output.txt 2>&1`"
             "（仓库内复跑：`python3 run.py <HELPER_TODO.md路径>`；"
             "脚本同时重写同目录 report.md，数字与 output.txt 同源）\n")
    r.append("## 分类规则（写进 run.py，可复跑；结论语义分诊，非重新判定）\n")
    r.append("- R0 正式过线：正向过线表述且无否定式；单格过线但同句无过线（841）、"
             "验收过线但无过线新候选（1560）按否定式排除，列入边界抽查。")
    r.append("- R1 行政/审计/汇总类 → 未定-观察；R2 明示观察/纸面/维持/不升级/"
             "只诊断/待重跑 → 未定-观察；R3 强证伪词 → 证伪；"
             "R4 无过线/不过线/未过线 → 证伪；R5 其他负向判定 → 证伪；"
             "R6 无判定词 → 未定-观察。")
    r.append(f"- 规则命中计数（output.txt RULE_COUNTS）："
             + "、".join(f"{k}={v}" for k, v in sorted(rule_counts.items())) + "。")
    r.append(f"- 同号多行按行计数，重号：{','.join(dup_ids) if dup_ids else '无'}；"
             f"规则说明行含✅示例{skipped_rule}行已剔除；"
             f"未打勾编号项{len(unchecked)}条"
             f"（{','.join(i for i, _ in unchecked)}）不入三分类。")
    r.append(f"- 边界抽查{len(boundary)}条（R0近失或观察与证伪词同现）见 output.txt "
             f"BOUNDARY 行，逐条带命中词；分类按上序优先，边界项结论原文在清单内可复核。\n")
    r.append(f"## 正式过线名单（{len(passed)}项）\n")
    if passed:
        for it in passed:
            r.append(f"- {it['id']}（L{it['ln']}，{it['rule']}）：{it['concl']}")
    else:
        r.append("- 无。全部✅行无一满足 R0 正式过线定义；近失项见 output.txt BOUNDARY。")
    r.append("\n## 1615 前视发现（单列，逐字摘✅结论）\n")
    for it in item1615:
        r.append(f"- 1615（L{it['ln']}，分类={it['cls']}，{it['rule']}）：{it['concl']}")
    r.append("- 含义（不新增数字）：62 终值须标含同日 gate 信息、待 lag 重跑"
             "（1620 项），在此之前不得按可执行口径引用；W4/62 信号本体时点干净"
             "（原文语）。\n")
    for cls in ["过线", "证伪", "未定-观察"]:
        sub = [it for it in items if it["cls"] == cls]
        r.append(f"## {cls}清单（{len(sub)}项，每项一句数字结论逐字摘自✅行）\n")
        for it in sub:
            r.append(f"- {it['id']}（L{it['ln']}，{it['rule']}）：{it['concl']}")
        r.append("")
    with open(os.path.join(HERE, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(r) + "\n")


if __name__ == "__main__":
    main()
