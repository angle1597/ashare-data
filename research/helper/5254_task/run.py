#!/usr/bin/env python3
"""5254 classify字段缺失降级判定规格审计(续5249): source/tq拆分字段缺失时
未核实判定与可替代锚清单, 只记录不改源不分类, formal_pass=0, 新增试验0.
锚数从5229/5234/5244/5249本地文件正则读出并交叉断言; 纯算术+规格分支枚举
(合成向量只验判别逻辑, 非新数据/非策略试验). 不读源数据/源码, 不运行classify/finalize.
前提沿5249: 12月raw冻结16643行快照(em8340/cninfo8303); 快照变则全表作废须重算."""
import re
from pathlib import Path

root = Path(__file__).resolve().parent.parent
def read(d, f): return (root / d / f).read_text(encoding="utf-8")
o5229 = read("5229_task", "output.txt")
o5234, o5244, o5249 = read("5234_task", "output.txt"), read("5244_task", "output.txt"), read("5249_task", "output.txt")
r5249 = read("5249_task", "report.md")

def grab(pat, text, name):
    m = re.search(pat, text)
    assert m, f"前置文件中未找到{name}: {pat}"
    return int(m.group(1).replace(",", ""))

# ---- 锚: 5229实测 + 5234/5244向量 + 5249字段分级 ----
RAW = grab(r"DEC rows=(\d+) source=", o5229, "raw总数")
EM = grab(r"source=\{'em': (\d+),", o5229, "em源行数")
CN = grab(r"'cninfo': (\d+)\}", o5229, "cninfo源行数")
CL_ALL = grab(r"all_rows_classified=(\d+)", o5229, "classified总数")
CL_EM = grab(r"by_source=\{'em': (\d+), 'cninfo': \d+\} by_category", o5229, "classified em拆分")
CL_CN = grab(r"by_source=\{'em': \d+, 'cninfo': (\d+)\} by_category", o5229, "classified cn拆分")
TQ_EI = grab(r"time_quality=\{'ei_time': (\d+),", o5229, "tq ei_time")
TQ_DISP = grab(r"'display_time': (\d+)\} missing=", o5229, "tq display_time")
TQ_MISS = grab(r"\} missing=(\d+)", o5229, "tq missing")
assert (RAW, EM, CN) == (16643, 8340, 8303) and EM + CN == RAW
assert (CL_ALL, CL_EM, CL_CN) == (436, 220, 216) and CL_EM + CL_CN == CL_ALL
assert (TQ_EI, TQ_DISP, TQ_MISS) == (8340, 8303, 0) and TQ_EI + TQ_DISP + TQ_MISS == RAW
# 5244四情景: 参与/classified/contract/increase/other; 5234 coverage/月合计
assert "VEC A只留em(正确): 参与=8340(em8340/cn0) classified=220(em220/cn0) contract=34 increase=35 other=151" in o5244
assert "VEC 只留cninfo(216脆弱点): 参与=8303(em0/cn8303) classified=216(em0/cn216) contract=34 increase=35 other=147" in o5244
assert "VEC B跨源去重(误用): 参与=9561(em8332/cn1229) classified=250" in o5244
assert "VEC C双源全留(未过滤): 参与=16643(em8340/cn8303) classified=436(em220/cn216) contract=68 increase=70 other=298" in o5244
assert "行数71->72" in o5234 and "raw_rows=16643 classified_rows=220" in o5234
assert "文件71->72 行合计45598->45818" in o5234
assert "MISSING_FIELD未核实" in o5249 and "formal_pass=0" in o5249 and "缺字段≠0" in r5249
PART = {"A": EM, "CN": CN, "B": 9561, "C": RAW}          # 参与总数四情景(5244)
CL = {"A": CL_EM, "CN": CL_CN, "B": 250, "C": CL_ALL}     # classified总数四情景(5244)
OTHER = {"A": 151, "CN": 147, "B": 177, "C": 298}         # other类(5244)
print(f"INPUT raw={RAW} source em={EM}/cninfo={CN}; classified={CL_ALL} em={CL_EM}/cninfo={CL_CN}; "
      f"tq ei_time={TQ_EI}/display_time={TQ_DISP}/missing={TQ_MISS}")
print("ANCHOR 5229/5234/5244/5249交叉断言通过(8340+8303=16643; 220+216=436; tq和=16643; "
      "四情景参与8340/8303/9561/16643、classified220/216/250/436、other151/147/177/298)")

print("\n== DEGRADE 缺失形态分级(D0-D8, 缺失!=0, 全空/域外等同缺失) ==")
degrade = [
    "D0 双拆分俱在(classified source+tq均有且过5249 F0-F2): 唯一可直判220/0=A或0/216=cn-only的形态",
    "D1 classified source拆分缺、tq拆分在: tq ei220/display0只证时间字段链, 不直证source; 降L1间接一致/未核实(直证缺), 不判A过",
    "D2 classified tq拆分缺、source拆分在: source 220/0可直判口径, 但时间链未核实; 降L1'(口径直证/时间链缺), 不写全链过",
    "D3 classified双拆分皆缺(只有总数220/216): L2未核实; 总数差4(5244脆弱点)且220可为219+1、216可为4+212混合(5249), 禁止以总数定性",
    "D4 raw source列缺/全空: 快照锚(8340/8303)无从核, F3停; 下游一切拆分即使在也只记数值、结论未核实(输入身份未核实)",
    "D5 参与拆分缺、只有参与总数8340/8303: 差37半间隙18.5(5244), 漂移>=19行即撞值; 只作弱旁证、单独不构成L1判定, 不代替参与拆分, 更不代替classified拆分",
    "D6 单格缺失(如只知cninfo=0、em格缺, 总数220): 未核实; 仅当域穷尽{em,cninfo}+空值/域外=0已直证时才可算术补格(em=220-0), 否则缺格可为null/域外, 禁止补0凑220/0",
    "D7 字段在但全空/全域外/只有日志标签无计数: 等同D1/D3缺失处理; 列存在!=拆分存在, 禁止把空列读成0/0或把time_quality标签当产物列(5249)",
    "D8 拆分只在运行日志、无产物列且无同run/同快照绑定记录: 数值可记、绑定未核实, 降L1; 日志与产物是否同run未核实前不升级直判(5249 F0)",
]
for s in degrade:
    print(f"DEGRADE {s}")

print("\n== ALT 可替代锚清单(判别差/独立性/可否升级, 零容差) ==")
# 判别差由锚算术复算; independent=是否与缺失拆分同源派生
alts = [
    ("参与源拆分 em8340/cn0 vs em0/cn8303", EM, "半独立(过滤层直测, 与classified拆分不同层)", "L1强旁证: 同run绑定已证时classified为其子集可逻辑推出, 绑定未核实则不升级直判"),
    ("classified tq拆分 ei220/display0 vs ei0/display216", CL_EM, "派生(ei_time/display_time守卫parse, 非source直测)", "L1强旁证: em行ei_time缺失会回退display(5249非对角), 不等同source"),
    ("ei_time空值型 classified子集非空220/空0 vs 非空0/空216", CL_EM, "派生(tq的原料列, 与tq同源)", "L1旁证: 空值型与source在快照对角自洽, 语义不是source, 字段被填即失效"),
    ("参与总数 8340 vs 8303", EM - CN, "同层总数(拆分的和)", "弱旁证: 差37, 漂移>=19撞值, 只记总数规格不合格(5244)"),
    ("classified总数 220 vs 216", CL_EM - CL_CN, "同层总数(拆分的和)", "L2不可定性: 差4且混合拆分可凑同总数(219+1/4+212), 只能排436/250"),
    ("other类 151 vs 147", OTHER["A"] - OTHER["CN"], "派生(classified总数-contract-increase)", "L2不可定性: 差4与classified总数同源, 非独立证据, 禁止叠加凑判别"),
    ("月分片合计 45818 vs 45814(=45598+216)", (45598 + CL_EM) - (45598 + CL_CN), "派生(coverage classified_rows的累加)", "L2不可定性: 与classified总数同一信息, 差4, 不算第二证据"),
    ("contract 34 vs 34 / increase 35 vs 35", 0, "类别哨兵", "零判别(5244/5239): 只查match回归, 禁止救216/220"),
    ("coverage raw_rows 16643 vs 16643(A/C同值, cn-only取值未核实)", 0, "raw层总数", "零判别: 不代替参与拆分(5244 AMBIG), cn-only时16643或8303未核实"),
    ("分类率 2.6379% vs 2.6015%", None, "派生(220/8340 vs 216/8303)", "禁用: 差0.0364pp几乎重合(5244), 禁止用率代替计数"),
]
for name, diff, indep, verdict in alts:
    d = f"判别差={diff}" if diff is not None else "判别差=0.0364pp"
    print(f"ALT {name}: {d}; 独立性={indep}; 降级效力={verdict}")
assert EM - CN == 37 and CL_EM - CL_CN == 4 and OTHER["A"] - OTHER["CN"] == 4
print("ALT 关键: 无一替代锚可单独升级为直判; 强旁证(参与拆分/tq/ei_time空值型)最高L1间接一致, "
      "弱/派生锚(other/月合计/总数)与classified总数同源不得叠加计数, 零判别锚(contract/increase/raw_rows/分类率)禁止凑数")

print("\n== JUDGE 降级判定器(合成向量验逻辑, 零容差) ==")
def judge(src, tq, part_split, cl_total, same_run):
    """src/tq/part_split: None=拆分缺失, 否则(em,cn)/(ei,display)向量; same_run: 日志-产物绑定已证."""
    if src is not None and tq is not None:
        if src == (CL_EM, 0) and tq == (CL_EM, 0) and cl_total == CL_EM:
            return "L0直判A(220/0)"
        if src == (0, CL_CN) and tq == (0, CL_CN) and cl_total == CL_CN:
            return "L0直判cn-only(0/216)"
        return "不一致停层(5249 BRANCH/COMBO)"
    if src is not None:  # D2
        if src == (CL_EM, 0) and cl_total == CL_EM:
            return "L1'口径直证/时间链未核实"
        if src == (0, CL_CN) and cl_total == CL_CN:
            return "L1'cn口径直证/时间链未核实"
        return "不一致停层"
    # source拆分缺: 最高L1, 永不直判
    strong = (tq == (CL_EM, 0) and cl_total == CL_EM) or \
             (part_split == (EM, 0) and cl_total == CL_EM and same_run)
    strong_cn = (tq == (0, CL_CN) and cl_total == CL_CN) or \
                (part_split == (0, CN) and cl_total == CL_CN and same_run)
    if strong and not strong_cn:
        return "L1间接一致A向/未核实(直证缺)"
    if strong_cn and not strong:
        return "L1间接一致cn向/未核实(直证缺)"
    if tq is not None or part_split is not None:
        return "L2未核实(旁证不足或互斥)"
    return "L2未核实(只有总数)"

cases = [
    ("D0双拆分220/0+ei220/0", (220, 0), (220, 0), (EM, 0), 220, True, "L0直判A(220/0)"),
    ("D0双拆分0/216+ei0/216", (0, 216), (0, 216), (0, CN), 216, True, "L0直判cn-only(0/216)"),
    ("D1 source缺+tq ei220/0+总数220", None, (220, 0), None, 220, False, "L1间接一致A向/未核实(直证缺)"),
    ("D1 source缺+tq ei0/216+总数216", None, (0, 216), None, 216, False, "L1间接一致cn向/未核实(直证缺)"),
    ("D2 tq缺+source220/0+总数220", (220, 0), None, None, 220, False, "L1'口径直证/时间链未核实"),
    ("D3双缺只有总数220", None, None, None, 220, False, "L2未核实(只有总数)"),
    ("D3双缺只有总数216", None, None, None, 216, False, "L2未核实(只有总数)"),
    ("D5/D8参与拆分em8340/cn0+总数220+同run已证", None, None, (EM, 0), 220, True, "L1间接一致A向/未核实(直证缺)"),
    ("D8参与拆分em8340/cn0+总数220+绑定未核实", None, None, (EM, 0), 220, False, "L2未核实(旁证不足或互斥)"),
    ("旁证互斥tq ei220/0但总数216", None, (220, 0), None, 216, False, "L2未核实(旁证不足或互斥)"),
    ("双拆分互斥source220/0+tq ei0/216", (220, 0), (0, 216), None, 220, True, "不一致停层(5249 BRANCH/COMBO)"),
    ("D6单格缺只知cn=0总数220(按缺失入参)", None, None, None, 220, False, "L2未核实(只有总数)"),
]
for name, src, tq, part, tot, sr, exp in cases:
    got = judge(src, tq, part, tot, sr)
    assert got == exp, (name, got, exp)
    print(f"JUDGE {name}: src={src} tq={tq} part={part} total={tot} same_run={sr} -> {got}")
print("JUDGE 关键: source拆分缺时判定上限L1, 旁证再强不升级L0; 只有总数(220/216差4)恒L2未核实; "
      "单格缺失在域穷尽+空值0未直证前按全缺处理, 禁止补格")

print("\n== RULE 降级记录规格(写什么/不写什么) ==")
rules = [
    "记录: 缺失形态码D0-D8+判定级L0/L1/L1'/L2+在场锚原值(总数/参与/tq/other/coverage)+缺失字段名与层(raw/参与/classified)",
    "措辞: L1写'间接一致(A向/cn向), source拆分直证缺, 未核实', 禁止写'A过/cn-only实锤/已验证'; L2只写'未核实', 禁止写倾向性定性",
    "禁止: 以总数220/216反推拆分、以other151/147或月合计45818/45814叠加当独立证据、以contract34/increase35/raw_rows16643/分类率凑判别、补0/归一化/容差>=1行",
    "恢复直判的唯一路径: 补齐classified source拆分直测(产物列或同run落盘前计数)并过5249 F0-F8; 本项只记录不改源不分类, 不执行恢复",
    "未核实保留: classified产物保留source/time_quality列与否、各dtype、日志-产物同run绑定、cn-only coverage raw_rows、B拆分(推论em220/cn30不作锚)",
]
for s in rules:
    print(f"RULE {s}")

print(f"\nSUMMARY formal_pass=0 source/tq拆分缺失降级: D0双在才L0直判(220/0=A、0/216=cn-only), "
      f"D1 source缺最高L1间接一致/未核实(直证缺), D2 tq缺为L1'口径直证/时间链未核实, D3双缺只有总数220/216(差4)恒L2未核实, "
      f"D4 raw source缺全链未核实, D5参与总数差37/D6单格缺/D7全空/D8日志无绑定均不升级; "
      f"可替代锚10项无一可单独升级直判(强旁证参与拆分8340/0、tq ei220/0、ei_time空值型最高L1, "
      f"other151/147与月合计45818/45814与总数同源禁叠加, contract34/increase35/raw_rows{RAW}/分类率零判别禁用), "
      "632纸面0/30 HOLD 只记录不改源不分类")
