#!/usr/bin/env python3
"""4932 审计: 已打勾候选按牛/熊/震荡三段重算的可行性。
只解析 HELPER_TODO.md 文本计数与 grep 证据, 不重算任何候选收益。
逐候选三段重算需要每候选信号台账(入场日/代码/逐笔收益), TODO 结论为一行摘要不含台账。
"""
import re, os, collections

TODO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "HELPER_TODO.md")
lines = open(TODO, encoding="utf-8").read().splitlines()
print(f"TODO lines={len(lines)} path=../HELPER_TODO.md")

items = []  # (num, lineno, title+body, conclusion or None)
for i, l in enumerate(lines, 1):
    m = re.match(r"^(\d+)\.\s", l)
    if not m:
        continue
    concl = None
    if "✅" in l:
        concl = re.sub(r"^\s*\d{4}-\d\d-\d\d \d\d:\d\d\s*", "", l.split("✅", 1)[1]).strip()
    items.append((int(m.group(1)), i, l, concl))

checked = [x for x in items if x[3] is not None]
print(f"numbered_items={len(items)} range={items[0][0]}..{items[-1][0]}")
print(f"checked={len(checked)} unchecked={len(items)-len(checked)}")
print("unchecked_nums=" + ",".join(str(x[0]) for x in items if x[3] is None))
print(f"checked_formal_pass0={sum('formal_pass=0' in x[3] for x in checked)}")
print(f"checked_formal_pass1={sum('formal_pass=1' in x[3] for x in checked)}")

# 候选类: 结论含终值/中位; 再分含数字者
cand_word = [x for x in checked if re.search(r"终值|中位", x[3])]
print(f"checked_concl_has_终值_or_中位={len(cand_word)}")

TV = re.compile(r"终值(?:中位)?\s*(?:@[\d.]+%)?\s*[:=]?\s*(\d+\.\d+)")
def tv_nums(c):
    return [float(v) for v in TV.findall(c)]

cand_tv = [x for x in checked if tv_nums(x[3])]
print(f"checked_concl_has_终值_number={len(cand_tv)}")
tiers = collections.Counter()
for x in cand_tv:
    mx = max(tv_nums(x[3]))
    tiers[">=2" if mx >= 2 else ("1..2" if mx >= 1 else "<1")] += 1
print(f"by_max_终值_in_concl: >=2:{tiers['>=2']} 1..2:{tiers['1..2']} <1:{tiers['<1']}"
      "  (注: 同一结论可含基线/对照/变体多个终值, max 仅作规模计数, 不是该项自身终值)")

# 台账存在性: TODO 文本内是否有逐笔台账字段
for kw in ["台账", "逐笔明细", "入场日", "信号日", "entry_list"]:
    hits = [x for x in checked if kw in x[3]]
    print(f"concl_contains[{kw}]={len(hits)} nums_sample={[x[0] for x in hits[:12]]}")
lens = [len(x[3]) for x in checked]
print(f"concl_len_chars median={sorted(lens)[len(lens)//2]} max={max(lens)} (一行摘要, 无逐笔行)")

# 单状态/单时段依赖证据 grep(结论层)
groups = {
    "2026衰减/转负/崩塌": r"2026[^，。；]{0,6}(衰减|转负|崩塌)|衰减[^，。；]{0,6}2026",
    "靠2025/逐年靠": r"靠2025|逐年靠|靠单年|单年簇|单年驱动",
    "簇(信号/收益成簇)": r"成簇|簇化|簇幻影|集中.{0,8}簇|簇.{0,8}集中",
    "最高3月/月份集中": r"最高3月占|最高三月占|月份集中|月占\d",
    "牛熊/三态/regime/状态分段": r"牛熊|三态|regime|状态分段|市场状态|震荡月|熊市|牛市",
    "衰减(任意)": r"衰减",
    "集中(任意)": r"集中",
}
for name, pat in groups.items():
    hits = [x for x in checked if re.search(pat, x[3])]
    print(f"grep[{name}]={len(hits)} nums_sample={[x[0] for x in hits[:15]]}")

print("\n-- 关键证据行(原文结论, 供报告引用行号) --")
for num in [16, 42, 62, 98, 116, 403, 1043, 2726, 4802, 4873, 4917]:
    for x in items:
        if x[0] == num:
            print(f"item{num} L{x[1]}: {x[3][:300] if x[3] else '(未打勾)'}")

print("""
-- HOLD 判定 --
逐候选牛/熊/震荡三段重算需要每候选的信号台账: 入场日(定状态归属)/代码/入场价/离场日/离场价/逐笔净收益/槽位权重。
TODO 结论是一行摘要(见 concl_len), 不含台账; 本地无统一台账(各候选台账散在各自目录且口径不一, 未核实逐一存在)。
仅凭结论里的全期终值无法拆三段(终值是复利乘积, 无逐笔时序不可分解), 故本项 HOLD 不可重算, 不编三段数字。

-- 预注册三段划分规则(待台账齐备后执行, 本轮不跑) --
基准: 4930 主板周等权基准净值序列(4930 未打勾前用 4865 本地段等权, 标注未核实段)。
状态量: 入场日前一交易日基准 60 交易日累计收益 r60(只用入场前数据, 无前视)。
分档(预注册, 不扫阈值): r60>+10% 牛; r60<-10% 熊; 其余震荡。
归属: 按入场日状态归笔; 持有期跨状态不拆笔, 另报跨状态笔占比。
每候选每段报: 笔数/独立周数/净均值/周等权t/段内终值(段内逐笔顺序复利, 槽位口径同原候选)/对照组同段等权。
单状态有效判定(预注册): 仅一段净均值>0 且其余两段<=0, 或一段贡献占全期净收益和>80%。
所需台账字段: candidate_id, code, signal_date, entry_date, entry_price, exit_date, exit_price,
  gross_ret, cost_rate, net_ret, slot_weight, isST_entry(点时), sealed_entry(封板买不进标记)。
formal_pass=0""")
