#!/usr/bin/env python3
"""390 汇总页: parse HELPER_TODO local copy, classify checked items, emit summary_passed.md.
No new backtest, no invented numbers: curated observation rows cite TODO check lines by item no.
Classification (mutually exclusive, priority order, on conclusion text after first ✅):
  过线  : contains 五线全过/正式过线/达标线全过 AND no negation (无/未/不/没) adjacent pattern below
  证伪  : contains 证伪
  观察  : contains 观察
  审计/其他: rest (审计/台账/汇总/核查/系统/数据/纸面记录等)
Overlap counts (证伪∩观察) printed separately so priority choice is auditable.
"""
import re, pathlib, collections, hashlib

BASE = pathlib.Path(__file__).resolve().parent
TODO = BASE.parent / "HELPER_TODO_new2.md"
OUT = BASE / "summary_passed.md"

NEG = ["无正式过线", "正式过线无", "无策略达标线全过", "未过线", "不过线", "无过线",
       "未正式", "不升级", "无一过线", "无新增过线", "没有过线"]

def classify(concl: str) -> str:
    if any(k in concl for k in ("五线全过", "正式过线", "达标线全过")) and not any(n in concl for n in NEG):
        return "过线"
    concl2 = concl.replace("不证伪", "").replace("未证伪", "")
    if "证伪" in concl2:
        return "证伪"
    if "观察" in concl:
        return "观察"
    return "审计/其他"

def main():
    text = TODO.read_text(encoding="utf-8", errors="replace")
    sha = hashlib.sha256(TODO.read_bytes()).hexdigest()
    items = []
    for line in text.splitlines():
        m = re.match(r"^(\d+)\.\s", line)
        if m:
            items.append((int(m.group(1)), line))
    checked = [(i, l) for i, l in items if "✅" in l]
    unchecked = [i for i, l in items if "✅" not in l]
    cats = collections.Counter()
    members = collections.defaultdict(list)
    overlap = []
    for i, l in checked:
        concl = l.split("✅", 1)[1]
        c = classify(concl)
        cats[c] += 1
        members[c].append(i)
        if "证伪" in concl.replace("不证伪", "").replace("未证伪", "") and "观察" in concl:
            overlap.append(i)
    assert sum(cats.values()) == len(checked), (cats, len(checked))
    print(f"TODO={TODO} sha256={sha}")
    print(f"numbered={len(items)} range={items[0][0]}-{items[-1][0]} checked={len(checked)} unchecked={len(unchecked)}")
    print(f"unchecked_ids={unchecked}")
    for k in ("过线", "观察", "证伪", "审计/其他"):
        print(f"{k}={cats[k]} ids={members[k]}")
    print(f"overlap_证伪∩观察={len(overlap)} ids={overlap} (priority: 证伪>观察)")
    # sanity anchors cited in summary must exist verbatim-ish in TODO
    for anchor in ["2.535", "3.6649", "t=3.929", "4.1775", "3.1165", "1.5701", "2.5031", "2.2714", "无策略达标线全过"]:
        print(f"anchor {anchor}: {'OK' if anchor in text else 'MISSING'}")
        assert anchor in text, anchor

    md = f"""# 已通过项目汇总（summary_passed）— 一页纸

> 口径：源文件 HELPER_TODO 本地副本（编号 {items[0][0]}–{items[-1][0]}，共 {len(items)} 项，已✅ {len(checked)} 项，未✅ {len(unchecked)} 项；390 本项在源副本中尚未打勾）。数字全部引自 TODO 打勾行并标注工单号，未核实者明写，未新跑回测、未新编数字。

## 结论：正式过线 = 0

**「已通过」严格定义为五线全过／正式过线：无一正式过线。** 115 明言「无策略达标线全过；N≈15000 Bonferroni 门槛 |z|≥4.65，冷门 t=1.11／W4 t=3.0 校正后均不显著」；365 多重检验「按 281 分母 N≥1866 全灭」；362「三线无干净真样本外过线」。下表全部是**观察级**，不是通过，不得按已验证策略使用；纸面跟踪／记录 only，不动真钱。

已✅ {len(checked)} 项分类（互斥，优先级 过线>证伪>观察>审计/其他；证伪∩观察重叠 {len(overlap)} 项计入证伪）：**过线 {cats['过线']}／观察 {cats['观察']}／证伪 {cats['证伪']}／审计·其他 {cats['审计/其他']}**（合计 {sum(cats.values())}，与已✅数一致，run.py 可复跑核对）。

## 观察级清单（终值中位／p或t／滚动样本外／主要风险）

| 候选（工单） | 终值中位（0.5%成本，除注明） | p／t | 滚动样本外 | 主要风险 |
|---|---|---|---|---|
| 62 冷门池 D+门 lag1（62） | 2.535x、回撤-21.6%（62）；干净入场口径仅开盘1.965／收盘1.926（348） | 周t=1.11 不显著（105/115）；p未核实 | 否：重选1.648<固定2.153（33）、1.484<1.974（362）；2018-20真OOS 1.0315不过线（90） | 同日错位注水（348/384）；早段平衡成本0.89%、2026年0.41%（98）；最高3月占38.81%（62-deep）；小市值本质（351/373） |
| W4 涨停次日低开3–4%（116/359） | 3.6649（359；中心格3.7996见118）、随机B 99.48分位（359） | 周t=1.26（359；115记t=3.0校正后不显著）；低开带置换Holm p=0.0040、余门无边际（360） | 否：滚动选参0.9523<固定1.4020（379）；2018-20真OOS 2.147曾过该段判定（90）但2024-26衰减、2026年因子0.9183（376） | 窄峰非平台：邻带0.8809/1.1202/0.7085（377）；晚段平衡成本0.912%、2026年0.352%（116-deep）；延迟5分钟即击穿（36/119）；竞价成交率未核实（378） |
| 41 股权激励草案（41未打勾卡点／382复核） | 终值中位未核实（TODO未给）；持20超额+1.2623%、持60+2.9818%（382） | t=3.929／4.171（382）；p未核实、多重校正后未核实 | 否：无真滚动OOS（362） | 中位为负、前10笔占超额45%（382）；回撤-42.5%/-53.0%（41）；行权价/考核字段缺失、核心分档n=0（41） |
| 57 三袖组合 62+W4+41（57） | 等权4.1775、回撤-18.99%；风险平价4.3166、-16.82%（57） | p/t未核实；随机权重4.0110无增量（57） | 否：滚动跑输等权（57） | 事后挑袖；与单票决策互斥、仅研究（57） |
| 88 冷门+恐慌加仓三合一（88） | 3.1165、回撤-19.34%（88） | vs基线周t=1.032不显著（88）；恐慌腿判别t=0.906≤2已降级（93） | 未核实（独立滚动未给）；恐慌腿2018-20为1.0661不过线（90） | 增益几乎全来自恐慌腿、排雷腿证伪（88）；93后不留观察加仓腿 |
| 16 股东户数连降+低位（16） | 篮子中位1.5701<2（16） | H20周t=3.71（16）；小盘梯度置换p=0.104（24） | 否：滚动2026测-11.5732%崩塌（66） | 信号成簇、2026崩塌（16） |
| 42 定增解禁次日买（42） | 篮子2.5031、持20超额+1.3866%（42） | p/t未核实（42未给） | 未核实（42未给滚动结论） | 回撤-37.96%、校正/2026衰减不过（42）；解禁前回避信号另计、不等于买入过线 |
| 12 恐慌日买入（12） | 全主板持5日1.5616；冷门持10日2.3411、回撤-32.8%（12） | p/t未核实；首个阳线变体周t=0.49（47） | 未核实（12未给滚动结论） | 独立事件仅33个（12）；阈值50局部高点不平坦（11） |
| 113 深跌V反+冷门（113） | 复现2.2714、去集中5月剩1.5004（113） | p/t未核实；去集中后不显著（113） | 否：2018-20延长1.0109不过线（113） | 73%信号集中5个月、独立事件2–4次扩不出来（113） |

注：上表按候选归集；分类计数按工单结论关键词，含「观察+局部证伪」的工单（如12/88）计入证伪桶，不改变其候选观察级定级。

## 怎么读这页

- 过线栏为空是结果本身，不是漏填：任何把上表当「已通过」引用的说法都与 115/362/365 矛盾。
- 观察级共同病：周t多不显著或校正后不显著、滚动重选跑输固定参数、晚段/2026平衡成本<1%（98）、收益集中于少数月份/笔数。
- 升级条件（未满足前维持观察）：纸面期判别（92/94/96/99，未打勾）+ 平衡成本补齐（125/128）+ 真样本外；本页不预判结果。
"""
    OUT.write_text(md, encoding="utf-8")
    print(f"wrote {OUT} bytes={len(md.encode())} lines={md.count(chr(10))+1}")

if __name__ == "__main__":
    main()
