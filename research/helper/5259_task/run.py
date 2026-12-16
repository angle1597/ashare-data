#!/usr/bin/env python3
"""5259 classify降级L1间接一致组合审计(续5254): D1(source拆分缺/tq在)与
D2(tq缺/source在)下强旁证两两/三三组合的升级边界与同源禁叠加.
只记录不改源不分类, formal_pass=0, 新增试验0, 不推仓库.
锚数从5229/5234/5244/5249/5254本地文件正则读出并交叉断言; 纯算术+组合
分支枚举(合成向量只验判定逻辑, 非新数据/非策略试验).
不读源数据/源码, 不运行classify/finalize.
前提沿5254: 12月raw冻结16643行快照(em8340/cninfo8303); 快照变则全表作废须重算."""
import re
from itertools import combinations
from pathlib import Path

root = Path(__file__).resolve().parent.parent
def read(d, f): return (root / d / f).read_text(encoding="utf-8")
o5229 = read("5229_task", "output.txt")
o5234, o5244 = read("5234_task", "output.txt"), read("5244_task", "output.txt")
o5249, o5254 = read("5249_task", "output.txt"), read("5254_task", "output.txt")
r5254 = read("5254_task", "report.md")

def grab(pat, text, name):
    m = re.search(pat, text)
    assert m, f"前置文件中未找到{name}: {pat}"
    return int(m.group(1).replace(",", ""))

# ---- 锚: 5229实测 + 5234/5244向量 + 5249/5254分级 ----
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
assert "VEC A只留em(正确): 参与=8340(em8340/cn0) classified=220(em220/cn0) contract=34 increase=35 other=151" in o5244
assert "VEC 只留cninfo(216脆弱点): 参与=8303(em0/cn8303) classified=216(em0/cn216) contract=34 increase=35 other=147" in o5244
assert "raw_rows=16643 classified_rows=220" in o5234
assert "文件71->72 行合计45598->45818" in o5234
assert "MISSING_FIELD未核实" in o5249 and "formal_pass=0" in o5249
assert "D1 classified source拆分缺、tq拆分在" in o5254
assert "D2 classified tq拆分缺、source拆分在" in o5254
assert "强旁证(参与拆分/tq/ei_time空值型)最高L1" in o5254 and "formal_pass=0" in r5254
print(f"INPUT raw={RAW} source em={EM}/cninfo={CN}; classified={CL_ALL} em={CL_EM}/cninfo={CL_CN}; "
      f"tq ei_time={TQ_EI}/display_time={TQ_DISP}/missing={TQ_MISS}")
print("ANCHOR 5229/5234/5244/5249/5254交叉断言通过(8340+8303=16643; 220+216=436; tq和=16643; "
      "5254 D1封顶L1/D2为L1'/强旁证最高L1)")

# ---- 强旁证三项与同源族 ----
# S1参与源拆分(过滤层直测) S2 classified tq拆分(守卫parse派生) S3 ei_time空值型(tq原料列)
S1 = {"A": (EM, 0), "CN": (0, CN)}
S2 = {"A": (CL_EM, 0), "CN": (0, CL_CN)}
S3 = {"A": (CL_EM, 0), "CN": (0, CL_CN)}          # (ei非空, ei空)
TOTAL = {"A": CL_EM, "CN": CL_CN}
OTHER = {"A": 151, "CN": 147}
MONTH = {"A": 45598 + CL_EM, "CN": 45598 + CL_CN}
assert OTHER["A"] == TOTAL["A"] - 34 - 35 and OTHER["CN"] == TOTAL["CN"] - 34 - 35
assert MONTH == {"A": 45818, "CN": 45814}
assert TOTAL["A"] - TOTAL["CN"] == OTHER["A"] - OTHER["CN"] == MONTH["A"] - MONTH["CN"] == 4
assert S1["A"][0] + S1["A"][1] == EM and S1["CN"][0] + S1["CN"][1] == CN  # 参与总数=拆分和
subsets = [c for r in (1, 2, 3) for c in combinations(("S1", "S2", "S3"), r)]
assert len(subsets) == 7  # 单3+两两3+三三1
d1_subsets = [c for c in subsets if "S2" in c]       # D1定义: tq在
d2_subsets = [c for c in subsets if "S2" not in c]   # D2定义: tq缺(+空集基线)
assert len(d1_subsets) == 4 and len(d2_subsets) == 3
print("\n== COMBO 强旁证组合空间与同源族(合成向量只验逻辑, 非新数据) ==")
print("COMBO 强旁证: S1参与源拆分em8340/cn0 vs em0/cn8303; S2 tq ei220/display0 vs ei0/display216; "
      "S3 ei_time空值型非空220/空0 vs 非空0/空216")
print(f"COMBO 非空子集7个(单3+两两3+三三1); D1适用(S2在)4个{d1_subsets}; "
      f"D2适用(S2缺)3个{d2_subsets}+空集基线; 含S2的D2组合即退出D2(转D0候选), 无S2的D1组合即退出D1(邻接边界)")
print("COMBO 同源族: G_time={S2 tq,S3 ei空值型}同一ei_time/display_time原料列, 计1组; "
      "G_part={S1参与拆分,参与总数8340/8303}拆分与和, 计1组; "
      "G_total={classified总数220/216,other151/147,月分片45818/45814,coverage classified_rows}"
      "互为仿射变换(差恒4, other=总数-34-35, 月=45598+总数), 强旁证计0组只作总数门; "
      "零判别={contract34,increase35,raw_rows16643,分类率}计0组")
print("COMBO 计数组上限: 强旁证可计组最多2组(G_part已绑定+G_time), 三三组合也只有2组, "
      "叠加同源/总数族/零判别锚不增加组数、不升级")

# ---- 组合判定器 ----
def direction(vec, table):
    for k, v in table.items():
        if vec == v:
            return k
    return "反型/其他"

def judge(mode, source=None, s1=None, s1_bound=False, s2=None, s3=None, total=None):
    """返回(判定级, 可计强旁证组数, 说明). 合成向量只验逻辑.
    可计组: G_time(s2或s3在场计1) + G_part(s1在场且同run绑定已证计1);
    s1未绑定计0; G_total只作门计0."""
    groups = (1 if (s2 is not None or s3 is not None) else 0) + \
             (1 if (s1 is not None and s1_bound) else 0)
    if mode == "D1":  # source拆分缺, tq在: 上限L1, 永不直判
        assert source is None and s2 is not None
        dirs = {"S2": direction(s2, S2)}
        if s3 is not None:
            dirs["S3"] = direction(s3, S3)
        if s1 is not None and s1_bound:
            dirs["S1已绑定"] = direction(s1, S1)
        gate = "A" if total == TOTAL["A"] else "CN" if total == TOTAL["CN"] else "其他"
        seen = set(dirs.values()) | {gate}
        if len(seen) != 1 or gate == "其他":
            return "L2未核实", groups, f"可计旁证/总数门互斥{dirs}+门{gate}, 不取多数、不挑边"
        note = "达L1上限" if groups == 2 else "L1(单组)"
        if s1 is not None and not s1_bound:
            note += "; S1未绑定计0组"
        if s2 is not None and s3 is not None:
            note += "; S2+S3同源计1组禁叠加"
        return f"L1间接一致{gate}向/未核实(直证缺)", groups, note
    if mode == "BOUNDARY":  # source缺且tq缺的邻接形态(非D1): 验S1/S3单项边界
        assert source is None and s2 is None
        dirs = {}
        if s3 is not None:
            dirs["S3"] = direction(s3, S3)
        if s1 is not None and s1_bound:
            dirs["S1已绑定"] = direction(s1, S1)
        gate = "A" if total == TOTAL["A"] else "CN" if total == TOTAL["CN"] else "其他"
        if not dirs:
            return "L2未核实", groups, "无可计强旁证(S1未绑定计0/只有总数门)"
        if set(dirs.values()) | {gate} != {gate} or gate == "其他":
            return "L2未核实", groups, f"旁证/总数门互斥{dirs}+门{gate}"
        return f"L1间接一致{gate}向/未核实(直证缺)", groups, "邻接边界(非D1), 上限仍L1"
    if mode == "D2":  # tq缺, source在: 口径直证L1', 旁证不补时间链、不升L0
        assert source is not None and s2 is None
        if sum(source) != total:
            return "L2未核实", groups, f"source拆分和{sum(source)}!=总数{total}, 算术矛盾停层"
        sdir = direction(source, {"A": (CL_EM, 0), "CN": (0, CL_CN)})
        if sdir not in ("A", "CN"):
            return "L2未核实", groups, "source拆分非对角向量, 未核实"
        if s1 is not None and s1_bound and direction(s1, S1) != sdir:
            return "L2未核实", groups, "已绑定参与池与classified子集逻辑矛盾(子集不在池内), 停层不保L1'"
        note = "口径直证, 时间链未核实"
        if s1 is not None and not s1_bound:
            note += "; S1未绑定计0组(异向亦不构成已证矛盾)"
        if s3 is not None:
            note += ("; S3同向只证空值型间接一致, 非空!=parse成功/守卫结果, 不恢复tq"
                     if direction(s3, S3) == sdir else
                     "; S3反型为非对角时间链备注, 空值型语义非source, 不推翻source直测")
        return f"L1'{sdir}口径直证/时间链未核实", groups, note
    raise ValueError(mode)

A, CNd = "A", "CN"
cases = [
    # (名, kwargs, 期望级前缀, 期望组数)
    ("D1 {S2} A向+门220", dict(mode="D1", s2=S2[A], total=220), "L1间接一致A向", 1),
    ("D1 {S2,S3} A/A+门220同源", dict(mode="D1", s2=S2[A], s3=S3[A], total=220), "L1间接一致A向", 1),
    ("D1 {S1已绑定,S2} A/A+门220", dict(mode="D1", s1=S1[A], s1_bound=True, s2=S2[A], total=220), "L1间接一致A向", 2),
    ("D1 {S1未绑定,S2} A/A+门220", dict(mode="D1", s1=S1[A], s2=S2[A], total=220), "L1间接一致A向", 1),
    ("D1 {S1已绑定,S2,S3} A/A/A+门220三三", dict(mode="D1", s1=S1[A], s1_bound=True, s2=S2[A], s3=S3[A], total=220), "L1间接一致A向", 2),
    ("D1 {S1未绑定,S2,S3} A/A/A+门220三三", dict(mode="D1", s1=S1[A], s2=S2[A], s3=S3[A], total=220), "L1间接一致A向", 1),
    ("D1 {S2,S3} CN/CN+门216对称", dict(mode="D1", s2=S2[CNd], s3=S3[CNd], total=216), "L1间接一致CN向", 1),
    ("D1 {S1已绑定CN,S2 A}+门220互斥", dict(mode="D1", s1=S1[CNd], s1_bound=True, s2=S2[A], total=220), "L2未核实", 2),
    ("D1 {S2 A,S3反型(0,220)}+门220同源内互斥", dict(mode="D1", s2=S2[A], s3=(0, 220), total=220), "L2未核实", 1),
    ("D1 三三多数2比1 S1已绑定A/S2 A/S3反型+门220", dict(mode="D1", s1=S1[A], s1_bound=True, s2=S2[A], s3=(0, 220), total=220), "L2未核实", 2),
    ("D1 {S2 A}+门216(other147/月45814同族一并反向)", dict(mode="D1", s2=S2[A], total=216), "L2未核实", 1),
    ("D1 {S1未绑定CN,S2 A}+门220未绑定异向", dict(mode="D1", s1=S1[CNd], s2=S2[A], total=220), "L1间接一致A向", 1),
    ("边界 {S1已绑定A}+门220无tq(非D1)", dict(mode="BOUNDARY", s1=S1[A], s1_bound=True, total=220), "L1间接一致A向", 1),
    ("边界 {S1未绑定A}+门220无tq(非D1)", dict(mode="BOUNDARY", s1=S1[A], total=220), "L2未核实", 0),
    ("边界 {S3 A}+门220无tq(非D1)", dict(mode="BOUNDARY", s3=S3[A], total=220), "L1间接一致A向", 1),
    ("边界 {S1已绑定A,S3 A}+门220无tq(非D1)", dict(mode="BOUNDARY", s1=S1[A], s1_bound=True, s3=S3[A], total=220), "L1间接一致A向", 2),
    ("D2 {} source220/0+门220基线", dict(mode="D2", source=(220, 0), total=220), "L1'A口径直证", 0),
    ("D2 {S1已绑定A} source220/0", dict(mode="D2", source=(220, 0), s1=S1[A], s1_bound=True, total=220), "L1'A口径直证", 1),
    ("D2 {S1未绑定A} source220/0", dict(mode="D2", source=(220, 0), s1=S1[A], total=220), "L1'A口径直证", 0),
    ("D2 {S3 A} source220/0", dict(mode="D2", source=(220, 0), s3=S3[A], total=220), "L1'A口径直证", 1),
    ("D2 {S1已绑定A,S3 A} source220/0两两", dict(mode="D2", source=(220, 0), s1=S1[A], s1_bound=True, s3=S3[A], total=220), "L1'A口径直证", 2),
    ("D2 {S1已绑定CN} source220/0子集矛盾", dict(mode="D2", source=(220, 0), s1=S1[CNd], s1_bound=True, total=220), "L2未核实", 1),
    ("D2 {S3反型(0,220)} source220/0非对角", dict(mode="D2", source=(220, 0), s3=(0, 220), total=220), "L1'A口径直证", 1),
    ("D2 {S1未绑定CN} source220/0未绑定异向", dict(mode="D2", source=(220, 0), s1=S1[CNd], total=220), "L1'A口径直证", 0),
    ("D2 {} source220/0但门216算术矛盾", dict(mode="D2", source=(220, 0), total=216), "L2未核实", 0),
    ("D2 {S1已绑定CN,S3 CN} source0/216+门216对称", dict(mode="D2", source=(0, 216), s1=S1[CNd], s1_bound=True, s3=S3[CNd], total=216), "L1'CN口径直证", 2),
]
print("\n== JUDGE 组合判定表(合成向量只验逻辑, 非新数据; 组数=可计强旁证组) ==")
for name, kw, exp, exp_g in cases:
    level, groups, note = judge(**kw)
    assert level.startswith(exp) and groups == exp_g, (name, level, groups, exp, exp_g)
    assert not level.startswith("L0"), name  # 任何组合不升级直判
    print(f"JUDGE {name}: -> {level}; 可计组={groups}; {note}")
print(f"JUDGE 共{len(cases)}向量(D1适用12+邻接边界4+D2适用10), 无一达L0直判; "
      "D1达L1上限条件=至少1可计组与总数门同向且无可计互斥, 第2组(G_part已绑定+G_time)只加固不升级; "
      "同源叠加(S2+S3/G_total族/零判别)组数不变; 可计互斥一律降L2不取多数")

print("\n== BOUND 升级边界与不对称 ==")
bounds = [
    "S1+同run绑定已证: classified为参与池子集, em8340/cn0+总数220可逻辑推出em220/cn0, "
    "但推出依赖绑定+子集前提、classified source拆分本身未直测, 只记L1上限(最强L1)不记L0直判(沿5254)",
    "S1+绑定未证: 参与拆分可能属异run/异快照/异过滤, 可计组=0; D1中靠S2仍L1但不得宣称两项独立强旁证, "
    "无tq时(边界)单独只有门220降L2; 未绑定异向不构成已证矛盾、不降级已在场直测/可计组, 只记异常未核实",
    "互斥分两类: 逻辑矛盾(已绑定子集不在池内、拆分和!=总数)与对角一致性破裂(代理异向如已绑定S1 CN而S2 A、"
    "S3反型而S2 A); D1两者都使间接一致失效降L2, D2逻辑矛盾降L2停层、代理反型只记时间链非对角不推翻source直测",
    "不对称: D1缺的是判定对象本身(source口径), 在场全是代理/异层旁证, 上限L1间接一致; "
    "D2缺的是辅助链(tq时间质量), 判定对象source已直测, 记L1'口径直证/时间链未核实; "
    "D1加旁证是补推断、D2加旁证是补旁侧一致, 两者都不补上所缺直测, 故都不达L0全链直判",
    "恢复路径(只记录不执行): D1须补classified source拆分直测, D2须补tq拆分直测(parse/守卫结果, "
    "ei空值型不算), 再过5249 F0-F8; 本项不改源不分类不恢复",
]
for s in bounds:
    print(f"BOUND {s}")

print(f"\nSUMMARY formal_pass=0 D1/D2强旁证组合: 子集7个(D1适用4/D2适用3+空集), "
      f"合成向量{len(cases)}个无一升级L0; D1上限L1间接一致(至少1可计组同向过总数门220/216, "
      "G_part已绑定+G_time两组达上限只加固), D2上限L1'口径直证/时间链未核实(source220/0或0/216直测, 旁证不补tq); "
      "同源禁叠加: S2 tq ei220/0与S3 ei空值型220/0同族计1组, 总数220/216/other151/147/月45818/45814同族强计0组只作门, "
      "S1参与em8340/cn0未绑定计0组/已绑定计1组但不直判; 可计互斥(含三三2比1)降L2不取多数, "
      "D2代理反型只记非对角、已绑定子集/算术矛盾降L2; 632纸面0/30 HOLD 只记录不改源不分类")
