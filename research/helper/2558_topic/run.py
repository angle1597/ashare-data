#!/usr/bin/env python3
"""2558 诚实总结: 对 HELPER_TODO 全部 ✅ 结论做关键词初分 + 人工复核代表项.
总结非回测: 不跑任何策略, 不产生新终值. 分类口径写死如下, 不确定标未核实.
用法: python3 run.py [HELPER_TODO.md 路径]  (缺省依次找 ../../HELPER_TODO.md 与本地副本)
"""
import collections, hashlib, json, os, re, sys
from pathlib import Path

# ---- 分类口径(写死, 优先级从上到下) ----
# 只描述: 结论明示只描述/诊断/归因/标注/压力/对比/复盘, 或工程/审计/索引/台账类交付.
#   诊断项不是策略, 哪怕数字好看也不得包装为有效策略.
# 无效: 被测规则/过滤/候选被证伪、不显著、跌破/低于等权、降级、不升级、正式过线0 等.
#   "无效"指被测规则无效; 证伪本身是有效知识, 另以次级标签计数, 不与策略有效混同.
# 有效: 两半5/5或五线全过且结论无降级/注记/不升级/观察等保留语. 这仍只是
#   "带历史选择偏差的候选", 不等于正式过线(正式过线另需分半+多重检验+样本外, 见2551).
# 未核实: 关键词无命中, 分类不确定, 如实保留不强分.
DESC_STRONG = ["只描述", "只诊断", "只归因", "只标注", "只压力", "只对比", "只复盘",
               "只清单", "只给读数", "只情景", "只画像", "增量索引", "只观察"]
DESC_TITLE = ["索引", "审计", "台账", "清单", "汇总", "盘点", "核查", "对账", "分布",
              "尾部", "水下", "归因", "画像", "参与率", "集中度", "重叠", "日历",
              "复现包", "检查", "监控", "容量", "相关", "持续期", "最差", "最好"]
FAIL_STRONG = ["证伪", "全灭", "不显著", "无增量", "不复制", "方向不一致", "跌破",
               "低于等权", "降级", "不升级", "无过线",  # 正式过线0是313项套话, 单独不判无效
               "过线候选无", "不报新过线", "不采纳", "不进纸", "不进选股", "皆亏",
               "不达标", "未通过", "负选择", "不构成过线", "年代依赖", "选择偏差",
               "不立", "不选新", "观察", "衰减", "跑输", "不占优", "未触发",
               "有害", "不成立", "无效", "失败", "不过", "未过", "注记"]
EFFECTIVE = ["5/5", "五线全过", "非孤峰", "仍高于等权", "两半全格高于等权"]
DOWN = ["降级", "不升级", "注记", "正式过线0", "观察", "年代依赖", "选择偏差", "不显著"]
TAGS = ["证伪", "不显著", "降级", "未核实", "正式过线0", "5/5", "只描述", "只诊断",
        "年代依赖", "选择偏差", "不升级", "观察"]

# 人工复核代表项(2539-2556 批次 + 关键旧项): id -> (人工类, 一句理由)
MANUAL = {
    "2539": ("只描述", "邻域非孤峰但基线在上沿, 只观察不挑格, 非策略有效"),
    "2540": ("只描述", "滑点压力测试, 平衡滑点0.59/0.64%, 诊断非策略"),
    "2542": ("无效", "滚动重选跨半反向, 偶增益不复制"),
    "2546": ("无效", "amt选票无增量, det仅随机48.5/66.7分位, 收益来自池"),
    "2549": ("无效", "市值五档无单调梯度, 不立过滤"),
    "2550": ("只描述", "成本压力, 1%距平衡仅0.09/0.11pp, 诊断非策略"),
    "2551": ("无效", "多重检验正向存活0, 存活6条全负t证伪+1复现"),
    "2552": ("只描述", "数据泄露自查, 复权口径13/13无标注未核实"),
    "2555": ("只描述", "基准对比, 对小市值代理周t≈0, 中证1000本体未核实"),
    "2556": ("无效", "止损两半方向不一致, 维持无止损不挑档"),
    "2543": ("只描述", "纸面跟真实入场n=1, 小样本不外推"),
    "2544": ("只描述", "退市暴露样本内0损失, 不可外推"),
    "2553": ("只描述", "最差十周复盘, 只归因"),
    "2554": ("只描述", "缩池一致性诊断, 池薄空池约19%"),
    "2504": ("无效", "两选票方式同一候选池同一赌注, 不可互作独立确认"),
    "2492": ("无效", "两半5/5但看过2487后挑出, 选择偏差注记, 正式过线0"),
}

def classify(title, conc):
    if any(k in conc for k in DESC_STRONG):
        return "只描述"
    if any(k in conc for k in FAIL_STRONG):
        return "无效"
    if any(k in conc for k in EFFECTIVE) and not any(k in conc for k in DOWN):
        return "有效"
    if any(k in title for k in DESC_TITLE):
        return "只描述"
    return "未核实"

def find_todo():
    if len(sys.argv) > 1:
        return Path(sys.argv[1])
    here = Path(__file__).resolve().parent
    for cand in [here / "../../HELPER_TODO.md",
                 Path.home() / "workspace/goals/goal-4/hidden_files/helper-1307/HELPER_TODO_new5.md"]:
        if cand.exists():
            return cand
    raise SystemExit("HELPER_TODO not found; pass path as argv[1]")

def main():
    todo = find_todo()
    raw = todo.read_bytes()
    lines = raw.decode("utf-8", errors="replace").splitlines()
    items = []
    for line in lines:
        if "✅" not in line:
            continue
        m = re.match(r"\s*(\d+|[PK]\d+)[.、\s]", line)
        if not m:
            continue  # 规则说明行里的示例 ✅ 不算试验
        title, conc = line.split("✅", 1)
        items.append({"id": m.group(1), "title": title.strip(), "conc": conc.strip()})
    for it in items:
        it["cls"] = classify(it["title"], it["conc"])
    counts = collections.Counter(it["cls"] for it in items)
    total = len(items)
    ids = [it["id"] for it in items]
    dup = sorted([i for i, c in collections.Counter(ids).items() if c > 1])
    tags = {t: sum(t in it["conc"] for it in items) for t in TAGS}
    batch = [it for it in items if it["id"].isdigit() and 2539 <= int(it["id"]) <= 2556]
    batch_counts = collections.Counter(it["cls"] for it in batch)
    manual_rows, agree = [], 0
    by_id = {}
    for it in items:
        by_id.setdefault(it["id"], it)
    for mid, (mcls, why) in MANUAL.items():
        kw = by_id[mid]["cls"] if mid in by_id else "缺失"
        ok = kw == mcls
        agree += ok
        manual_rows.append({"id": mid, "keyword_cls": kw, "manual_cls": mcls,
                            "agree": ok, "why": why})
    samples = {c: [it["id"] for it in items if it["cls"] == c][:12]
               for c in ["有效", "无效", "只描述", "未核实"]}
    print(f"TODO {todo} sha256={hashlib.sha256(raw).hexdigest()} lines={len(lines)}")
    print(f"DONE_ITEMS {total} unique_ids={len(set(ids))} dup_ids={dup}")
    for c in ["有效", "无效", "只描述", "未核实"]:
        print(f"CLS {c} {counts[c]} {counts[c]/total:.1%}")
    print(f"BATCH2539_2556 n={len(batch)} " +
          " ".join(f"{c}={batch_counts[c]}" for c in ["有效", "无效", "只描述", "未核实"]))
    print("TAGS " + " ".join(f"{t}={tags[t]}" for t in TAGS))
    print(f"MANUAL_REVIEW n={len(manual_rows)} agree={agree}")
    for r in manual_rows:
        print(f"MANUAL {r['id']} kw={r['keyword_cls']} manual={r['manual_cls']} "
              f"{'OK' if r['agree'] else 'DIFF'} {r['why']}")
    for c, s in samples.items():
        print(f"SAMPLE {c} {','.join(s)}")
    print("FORMAL_PASS 0  (2551多重检验正向存活0; 有效类仅为无保留语的5/5候选, 非正式过线)")
    assert total == sum(counts.values()) and total > 2500
    assert len(batch) == 18
    out = {"task": "2558 honest summary classification; summary not backtest; formal_pass=0",
           "todo_sha256": hashlib.sha256(raw).hexdigest(), "todo_lines": len(lines),
           "done_items": total, "unique_ids": len(set(ids)), "dup_ids": dup,
           "counts": dict(counts), "batch_2539_2556": dict(batch_counts),
           "tags": tags, "manual_review": manual_rows, "manual_agree": agree,
           "samples": samples, "formal_pass": 0}
    (Path(__file__).resolve().parent / "results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("RESULTS_JSON written")

if __name__ == "__main__":
    main()
