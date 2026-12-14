#!/usr/bin/env python3
"""2874: 2867 BLOCKED 十一项处置顺序方案自检。只方案不启用、不替换正式版。
事项名称/确认方/不确认后果照抄 2867 report.md 原文(本地核对子串);默认建议与依赖为本项方案。
校验: 11项要素齐全、依赖引用有效、启用顺序无环且尊重依赖、enabled=0、formal_pass=0。
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SRC2867 = os.path.expanduser("~/workspace/helper2866_2870/2867_单位守卫确认/report.md")

# (编号, 事项[2867原文], 确认方[2867原文], 默认建议[本项方案], 不确认后果[2867原文], 前置依赖)
ITEMS = [
 ("C03","2827 规范同步第七键（6→7 键，版本变更留痕）","规范维护方",
  "默认同步:2827升版加第七键turnover_unit,旧6键版留档不删,变更处注明版本与日期;与C09/C10/C12并行先行",
  "不同步则补数方照旧模板落盘必被ITEM6拦",[]),
 ("C09","占比层上限二选一留痕：10%（漏报≤约6%混合）vs 5%（冷市余量 1.23 倍）","定版决策方",
  "默认选10%(沿2857草案,不新增冷市误报面),≤约6%混合漏报写入C13接受单;选5%须另附冷市余量复核证据",
  "不留痕漏报边界无人认领",[]),
 ("C10","广度闸参数 distinct symbols≥500 确认","定版决策方",
  "默认确认≥500(沿2857草案);窄批次不降闸,改走C12救济;真实批次分布由C15事后复核、改参另立项",
  "未认则窄批次口径悬空",[]),
 ("C12","窄批次救济路径：并批或附源证据人工核","定版决策方+补数方",
  "默认双路径并行:能并批先并批至≥500,确不能并批才附源单位证据人工核并留痕;人工核不设自动放行",
  "无路径低换手子集永久卡死",[]),
 ("C04","provenance 模板与补数方交付约定更新（加键/批次构成）","补数方+规范方",
  "默认按C03升版后7键更新模板,交付约定写明批次构成(股数/单位声明/是否窄批次走C12),首批交付前补数方回签模板版本",
  "未约定首批真实补数大概率整批 FAIL",["C03"]),
 ("C08","以 2856 原码为底打补丁，不得以 2861 复刻骨架替换","验收器定版方",
  "默认以2856原码为底打补丁(参数取C09/C10确认值),2861九例+2857十五例作回归对照;补丁diff单独留档可回滚",
  "用复刻替换丢 PIT 等细节",["C09","C10"]),
 ("C13","误报/漏报边界接受：低换手窄批次、极热中位>16.773、空带放行、≤约6%混合漏报","定版决策方",
  "默认整单接受四边界并逐条签字(漏报上限随C09选择、窄批次处置随C12路径);任一条不接受则退回改参、不半接受启用",
  "未接受首例误报无处置依据",["C09","C10","C12"]),
 ("C14","exit 语义改回 2824（exit0=真实 6/6）并复跑全集","验收器定版方",
  "默认在C08补丁内一并改回2824语义,改后复跑全集(2861九例+2857十五例+2856负例),期望值变更逐例留痕",
  "草案语义启用会误作真实通过",["C08"]),
 ("C11","2856 负例全集夹具放大 ≥500 股重跑 12/12","验收器定版方",
  "默认沿用2866已实测600股夹具(distinct=600,12/12全拦截)为放大基线,在C08+C14定版码上重跑确认仍12/12,不再另造夹具",
  "不重跑对照集过不了 ITEM2",["C10","C14"]),
 ("C15","真实补数验证（单位/分布/批次广度）","补数到位后验收方",
  "默认首批真实补数按C04约定交付后,用定版码整批验证(单位声明/中位分布/批次广度三项出数);未到位前本项保持BLOCKED、不以合成夹具顶替",
  "无真实批次参数始终草案值",["C04","C11"]),
 ("C17","启用/替换正式版决策","用户/定版决策方",
  "默认前十项全清(C03/C04/C08-C15逐项签字留痕)后才提交启用决策;任一项未清维持BLOCKED_NOT_ENABLED,不半启用",
  "未决策前启用越界",["C03","C04","C08","C09","C10","C11","C12","C13","C14","C15"]),
]
ORDER = [i[0] for i in ITEMS]  # 建议启用顺序(拓扑序)
ENABLED = 0
FORMAL_PASS = 0

lines = []
# 1) 要素齐全 + 编号集合
ids = [i[0] for i in ITEMS]
assert len(ITEMS) == 11 and len(set(ids)) == 11, ids
assert set(ids) == {"C03","C04","C08","C09","C10","C11","C12","C13","C14","C15","C17"}
for cid, name, owner, default, consequence, deps in ITEMS:
    assert all(isinstance(x, str) and x.strip() for x in (cid, name, owner, default, consequence)), cid
    assert all(d in ids and d != cid for d in deps), (cid, deps)  # 依赖引用有效、无自环
    lines.append(f"{cid} 事项:{name} | 确认方:{owner} | 默认建议:{default} | 不确认后果:{consequence} | 前置:{','.join(deps) or '无'}")
lines.append("elements_check items=11 fields_per_item=5(编号/事项/确认方/默认建议/不确认后果) all_nonempty=1 OK")

# 2) 事项名称照抄 2867 原文(本地文件在则逐字核子串,缺失记未核实)
if os.path.exists(SRC2867):
    src = open(SRC2867, encoding="utf-8").read()
    missing = [i[0] for i in ITEMS if i[1] not in src]
    assert not missing, f"事项名称非2867原文: {missing}"
    lines.append("name_source_check src=2867_report verbatim=11/11 OK")
else:
    lines.append("name_source_check 未核实:2867本地report缺失")

# 3) 顺序无环(Kahn) + ORDER 尊重全部依赖
deps_of = {i[0]: list(i[5]) for i in ITEMS}
indeg = {c: len(deps_of[c]) for c in ids}
queue = [c for c in ids if indeg[c] == 0]
seen = []
while queue:
    c = queue.pop(0); seen.append(c)
    for other in ids:
        if c in deps_of[other]:
            indeg[other] -= 1
            if indeg[other] == 0:
                queue.append(other)
assert len(seen) == 11, f"依赖图有环: {seen}"
pos = {c: k for k, c in enumerate(ORDER)}
assert sorted(ORDER) == sorted(ids)
for cid, deps in deps_of.items():
    for d in deps:
        assert pos[d] < pos[cid], f"顺序违反依赖 {d}->{cid}"
waves = {}
for c in ORDER:
    waves[c] = 0 if not deps_of[c] else max(waves[d] for d in deps_of[c]) + 1
wave_str = "; ".join(f"W{w}:" + "+".join(c for c in ORDER if waves[c] == w)
                      for w in sorted(set(waves.values())))
lines.append(f"order_check acyclic=1 order={'->'.join(ORDER)} waves[{wave_str}] OK")

# 4) 只方案不启用
assert ENABLED == 0 and FORMAL_PASS == 0
lines.append(f"OVERALL item=2874 blocked_items=11 order_len={len(ORDER)} waves={len(set(waves.values()))} "
             f"verdict=PLAN_ONLY_NOT_ENABLED enabled={ENABLED} formal_pass={FORMAL_PASS} trials=0_new")
out = "\n".join(lines) + "\n"
print(out, end="")
with open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8") as f:
    f.write(out)
sys.exit(0)
