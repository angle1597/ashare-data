"""1785: build index_00.md (proposed 00_index content) from HELPER_TODO_new.md.

Parses checked items only: numbered items `N. ... ✅ ...` plus P1-P5/K1-K2.
Single-label keyword theme classification (priority order below); a keyword
hit in title+conclusion decides the theme, so cross-theme items land in the
first matching theme -- classification is an index aid, not a re-judgement.
Falsified tag ⛔ = explicit 证伪/全灭/关闭/淘汰/放弃/不进纸 wording in the
item text; ⚠ = 未过线/降级/观察/失败/不升级 wording. Neither tag upgrades or
downgrades any strategy conclusion (292 gate untouched); wording is copied
from the TODO line itself. No backtest, no parameter search, no passing claim.
Output index_00.md sits next to this script; it does NOT overwrite any
00_index.md (only-add rule: main agent pushes it under research/helper/1785_任务/).
"""
import re, collections
from pathlib import Path

HERE = Path(__file__).resolve().parent
CANDIDATES = [HERE.parent / "HELPER_TODO_new.md", HERE.parent / "HELPER_TODO.md",
              HERE / "HELPER_TODO_new.md", HERE.parent.parent / "HELPER_TODO.md"]
SRC = next((p for p in CANDIDATES if p.exists()), None)
assert SRC, f"HELPER_TODO not found in {CANDIDATES}"
lines = SRC.read_text(encoding="utf-8").splitlines()

THEMES = [  # priority order, first keyword hit wins
    ("日报/汇总/流程审计", r"DAILY|汇总|索引|00_index|SUMMARY|WEEKLY|DEAD_ENDS|校验|核查|计数|台账|预注册|dry-run|流程核对|未来函数|审计|对账|巡检|冻结规则|逐日回放|十倍检验|考题|清单|合并成"),
    ("数据/爬虫/字段质量", r"爬虫|数据质量|字段|isST|ST |ST摘|ST戴|退市|停牌|复权|除权|公告分类表|公告表|采集|parquet|缓存|宇宙|回填|数据源|缺失|对齐"),
    ("恐慌腿", r"恐慌|panic|跌停≥|跌停家数"),
    ("W4/涨停首板", r"W4|首板|涨停|连板|打板|封死|一字板|低开反弹"),
    ("冷门池", r"冷门|62单票|62八槽|串\d|N2|ABC|恰2|第二紧|联动矩阵|共同点|非直接|直接格|mask|gate|候选构成|off60|amt组|r20"),
    ("公告/公司事件", r"公告|控股权|实控人|业绩预增|扭亏|回购|增持|重组|重大合同|减持|解禁|分红|送转"),
    ("资金/席位/股东", r"龙虎榜|北向|融资|股东|机构专用|游资|席位|主力资金|资金流"),
    ("竞价/日内/量价形态", r"竞价|开盘|尾盘|分钟|量比|放量|换手|突破|均线|MACD|RSI|K线|形态|新高|低位|超跌|缺口|高开|低开"),
    ("组合/成本/稳健性", r"组合|仓位|资金容量|容量|滑点|成本|压力测试|相关性|alpha|延迟|随机对照|随机|逐年|逐月|分布|回撤|样本外|滚动|邻域|敏感性|分半|奇偶|容量|连亏"),
    ("因子/打分/选股信号", r"打分|因子|评分|模型|机器学习|选股|top|Top|TOP|排名|信号|预测|特征"),
]
FALSIFIED = re.compile(r"证伪|全灭|已关闭|方向关闭|关闭该|淘汰|放弃|不进纸")
WEAK = re.compile(r"未过线|不过线|无过线|不报过线|降级|观察|失败|不升级|不成立|未成立|未通过|不过五线|五线.*不过|全灭")
UNVERIFIED = re.compile(r"未核实")

def clean(s):
    return re.sub(r"\s+", " ", s).strip(" 。；;，,")

def parse(line, ident):
    head, _, tail = line.partition("✅")
    title = re.split(r"交付\s*research/helper|交付research/helper", head)[0]
    title = re.sub(r"^\S+\s+", "", title.strip(), count=1) if ident[0] in "PK" else \
        re.sub(r"^\d+\.\s*", "", title.strip())
    concl = re.sub(r"^\s*\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}\s*", "", tail)
    return {"id": ident, "title": clean(title), "concl": clean(concl)}

items, unchecked, numbered_ids = [], [], []
for ln in lines:
    m = re.match(r"^(\d+)\.\s", ln)
    if m:
        numbered_ids.append(int(m.group(1)))
        if "✅" in ln:
            items.append(parse(ln, m.group(1)))
        else:
            unchecked.append(int(m.group(1)))
        continue
    m = re.match(r"^([PK]\d+)\s", ln)
    if m and "✅" in ln:
        items.append(parse(ln, m.group(1)))

for it in items:
    text = it["title"] + " " + it["concl"]
    it["theme"] = next((name for name, pat in THEMES if re.search(pat, it["title"])),
                       next((name for name, pat in THEMES if re.search(pat, it["concl"])), "其他"))
    meta = re.search(r"汇总|清单|总结|总览|索引|00_index|DEAD_ENDS|graveyard|SUMMARY", it["title"])
    it["falsified"] = bool(FALSIFIED.search(it["concl"])) and not meta
    it["weak"] = bool(WEAK.search(text))
    it["unverified"] = bool(UNVERIFIED.search(text))

dup = sorted(i for i, c in collections.Counter(numbered_ids).items() if c > 1)
missing = [i for i in range(1, max(numbered_ids) + 1) if i not in set(numbered_ids)]
by_theme = collections.OrderedDict((name, []) for name, _ in THEMES)
by_theme["其他"] = []
for it in items:
    by_theme[it["theme"]].append(it)

def tag(it):
    return " ⛔已证伪" if it["falsified"] else (" ⚠未过线/观察" if it["weak"] else "")

out = []
out.append("# 00_index（1785 生成稿 index_00.md）\n")
out.append(f"来源：本地 `HELPER_TODO_new.md`（{len(lines)} 行）已✅项解析生成，共 **{len(items)} 条**结论"
           f"（编号项 {sum(1 for i in items if i['id'].isdigit())} + P/K 项 {sum(1 for i in items if not i['id'].isdigit())}）。"
           "本文件为 1785 交付目录内的 `index_00.md`，**不直接覆盖** `research/helper/00_index.md`"
           "（只新增 helper 下编号目录的规则），由主 agent 决定是否并入。\n")
out.append("口径：主题为关键词单标签（先匹配标题、无命中再匹配结论句，优先级见 run.py THEMES），跨主题项只入首个命中主题，仅作索引、不重新判定；"
           "⛔已证伪=结论句含证伪/全灭/关闭/淘汰/放弃/不进纸字样（汇总/清单类元项除外，避免把「汇总证伪清单」误标为方向证伪），⚠=含未过线/降级/观察/失败/不升级字样，"
           "均抄原行措辞，⛔可能是子臂/子集证伪而非整项方向全灭（如12号仅龙虎榜机构净买子臂证伪），须读结论原文；不升级/不降级任何策略结论（292 门槛不变）；结论原文照录 TODO 一句结论，未改数字。\n")
out.append(f"编号完整性：编号项共 {len(numbered_ids)} 行（1–{max(numbered_ids)}），重复号 {dup}，缺号 {missing}，"
           f"未✅编号 {unchecked}（含本项 1785 及后续，未纳入索引）。\n")
out.append("## 主题计数\n")
out.append("| 主题 | 条数 | ⛔已证伪 | ⚠未过线/观察 | 含未核实 |")
out.append("|---|---|---|---|---|")
for name, lst in by_theme.items():
    out.append(f"| {name} | {len(lst)} | {sum(i['falsified'] for i in lst)} | "
               f"{sum(i['weak'] for i in lst)} | {sum(i['unverified'] for i in lst)} |")
out.append(f"| **合计** | **{len(items)}** | **{sum(i['falsified'] for i in items)}** | "
           f"**{sum(i['weak'] for i in items)}** | **{sum(i['unverified'] for i in items)}** |\n")

out.append("## 已证伪方向汇总（⛔，按主题）\n")
for name, lst in by_theme.items():
    fals = [i for i in lst if i["falsified"]]
    if not fals:
        continue
    out.append(f"### {name}（{len(fals)} 条）")
    for i in fals:
        out.append(f"- [{i['id']}] {i['title']}")
    out.append("")

out.append("## 按主题全量结论\n")
for name, lst in by_theme.items():
    if not lst:
        continue
    out.append(f"### {name}（{len(lst)} 条）\n")
    for i in lst:
        out.append(f"- [{i['id']}] **{i['title']}**{tag(i)} — {i['concl']}")
    out.append("")

idx = HERE / "index_00.md"
idx.write_text("\n".join(out) + "\n", encoding="utf-8")

# ---- checks / output ----
full = idx.read_text(encoding="utf-8").split("## 按主题全量结论", 1)[1]
entry_lines = [l for l in full.splitlines() if l.startswith("- [")]
print(f"SOURCE {SRC.name} lines={len(lines)} numbered_rows={len(numbered_ids)} "
      f"id_range=1..{max(numbered_ids)} dup_ids={dup} missing_ids={missing}")
print(f"CHECKED total={len(items)} numbered={sum(1 for i in items if i['id'].isdigit())} "
      f"PK={sum(1 for i in items if not i['id'].isdigit())} unchecked_numbered={unchecked}")
for name, lst in by_theme.items():
    print(f"THEME {name} n={len(lst)} falsified={sum(i['falsified'] for i in lst)} "
          f"weak={sum(i['weak'] for i in lst)} unverified={sum(i['unverified'] for i in lst)}")
print(f"TAGS falsified={sum(i['falsified'] for i in items)} weak={sum(i['weak'] for i in items)} "
      f"unverified={sum(i['unverified'] for i in items)} "
      f"passing_claim_wording={sum(1 for i in items if '过线候选' in i['title']+i['concl'])}")
print(f"INDEX file=index_00.md bytes={idx.stat().st_size} entry_lines={len(entry_lines)} "
      f"checks={'PASS' if len(entry_lines)==len(items) and sum(len(v) for v in by_theme.values())==len(items) and len(items)>=1700 else 'FAIL'}")
print("NOTE1785 keyword single-label themes (cross-theme items in first matching theme only); "
      "falsified/weak tags copy TODO wording, no re-judgement, no passing claim (292); "
      "index_00.md does not overwrite 00_index.md (add-only numbered dir rule).")
