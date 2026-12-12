#!/usr/bin/env python3
"""887: cross-check 883 C1-C5 vs 866 five gaps G1-G5. Check only; no rule change, no ratification.
Source excerpts below are verbatim short phrases pulled 2026-12-12 via PAT from
research/helper/883_item/report.md (sha 129932b6) and 866_item/report.md (sha 7bcb4948),
plus 866 run.py RULE99 descriptor. Mapping classification is the checker's, labelled as such."""
C = {
 "C1": ("门时点：信号日门 vs 入场日门", "入场门与双开AND逐日影子记录"),
 "C2": ("epsTTM<0过滤：含 vs 不含", "被排除者逐日影子记录、不补位填槽（空槽留现金）"),
 "C3": ("eps数据源/更新节奏/陈旧缺失处置", "本草案未核实，记录器落地前须定"),
 "C4": ("随机抽种子方案与记录器代码标识", "866 G4冻结清单所需"),
 "C5": ("单一权威参数件确认", "定版时更新 status/版本号/冻结日并重算哈希"),
}
G = {
 "G1": ("中间区[0.005,0.01)处置（92-9）", "唯一延长一次至100笔已完成"),
 "G2": ("候选枯竭日（99-5）", "门前正式候选数 formal_candidates_n==0"),
 "G3": ("12-14前存量仓计入（99-12）", "不计入"),
 "G4": ("禁调参版本留痕（92-10，兼99冻结留痕）", "62规则参数哈希未核实"),
 "G5": ("同日多只计数（92-12）", "99同日多买仍按冻结62篮子规则，不变"),
}
# D=direct same object/explicit cross-ref, I=indirect dependency, -=no mapping (checker classification)
MATRIX = {
 "C1": {"G1":"-","G2":"I","G3":"I","G4":"I","G5":"-"},
 "C2": {"G1":"-","G2":"I","G3":"-","G4":"I","G5":"I"},
 "C3": {"G1":"-","G2":"I","G3":"-","G4":"I","G5":"-"},
 "C4": {"G1":"-","G2":"-","G3":"-","G4":"D","G5":"I"},
 "C5": {"G1":"-","G2":"I","G3":"-","G4":"D","G5":"I"},
}
NOTES = {
 ("C1","G2"):"G2按门前候选数计枯竭，门时点不改枯竭分子（原文可推）；但候选生成日对齐未在866写明",
 ("C1","G3"):"G3以entry_date>=2026-12-14划界，信号日门下首记信号日可能为12-11，未核实两文均未写",
 ("C1","G4"):"门时点属62参数，首记后改=新版本重计（883明示、866 G4参数变更条款涵盖）",
 ("C2","G2"):"歧义：formal_candidates_n在eps过滤前还是后计数，两文均未写；影响枯竭判定",
 ("C2","G4"):"866 G4明列过滤变更=新版本；C2定版即冻结输入",
 ("C2","G5"):"空槽留现金与99篮子规则衔接，866仅说篮子不变，未写eps空槽",
 ("C3","G2"):"C3选停记=866缺数据日（分子分母不计）；选不入候选则改候选数，两种处置对G2后果不同",
 ("C3","G4"):"陈旧处置临场裁量按866有疑义按变更处理（883推论）",
 ("C4","G4"):"直接：记录器代码标识即G4冻结清单一项；但种子方案未在G4清单逐项枚举（仅完整参数组涵盖与否未写）",
 ("C4","G5"):"对照非重叠：G5是92同日全记禁挑选，C4是99候选多于空槽随机抽，不同宇宙勿混",
 ("C5","G2"):"权威件定义何为正式候选，G2计数以此为前提（883引875：G4可执行前提是单一权威件）",
 ("C5","G4"):"直接：版本号/哈希/逐行前缀同一对象；三哈希并存见冲突K1",
 ("C5","G5"):"权威件同时定62篮子口径，G5的99句以冻结62为前提",
}
CONFLICTS = [
 "K1三哈希：877草案babc3847(883引) vs 866的99描述符4eb78da8(其RULE99含62参数哈希未核实占位文本) vs 62参数哈希未核实；C5定版重算后866描述符哈希必过期，须同步更新否则逐行前缀对不上",
 "K2计数顺序未定义：eps过滤与formal_candidates_n先后未写（C2xG2），枯竭比可被口径选择改变",
 "K3 C3处置改变G2：停记走缺数据日、不入候选走候选数减少、无记录保留不变，三选项G2后果不同，定版须连带声明G2口径",
 "K4 866 G4两件不在C清单：846 START=2026-12-15与99起始冲突、W4信号版本763冻结；883 C1-C5未含，定版勾完C仍剩此二件",
 "K5影子记录866未写：C1双门/C2被排除者影子记录在866无条款，影子转正式须按G4新版本（883明示，866仅参数变更条款可推）",
 "K6 C1选项B执行时点866无定义：入场日收盘确知门与收盘买同时刻如何执行，G5笔定义是92口径不覆盖99",
]
OMISSIONS = [
 "G1(92中间区)/G3(存量仓)/G5的92部分在C1-C5无对应项：属92或存量范围，883范围是877的99定版项，记为范围差非错误；但勾完C不等于92/存量已定",
 "C3数据源/节奏在866五gap无对应定义，仅G2缺数据日与G4变更条款间接兜底",
 "种子方案未在G4冻结清单逐项枚举，仅完整参数组一语，是否涵盖未核实",
]
AGREE = ["起始2026-12-14与99窗口[2026-12-14,2027-03-14)两文一致",
 "首记后改=aborted+时钟重计+两段不合并+禁事后补版本/哈希两文一致",
 "逐行带版本号+哈希前缀两文一致","正式纸面行0、纸面未开始两文一致"]

def main():
    print("item=887_crosscheck_883_C1C5_vs_866_G1G5 date=2026-12-12 check_only=1 rule_change=none ratification=none")
    print("src883=research/helper/883_item/report.md sha=129932b6 src866=research/helper/866_item/report.md sha=7bcb4948")
    for k,(t,ph) in C.items(): print(f"{k}={t} | key_phrase={ph}")
    for k,(t,ph) in G.items(): print(f"{k}={t} | key_phrase={ph}")
    counts={"D":0,"I":0,"-":0}
    print("matrix rows=C1..C5 cols=G1..G5 D=direct I=indirect -=none")
    for c in C:
        row=[MATRIX[c][g] for g in G]
        for v in row: counts[v]+=1
        print(f"{c}: {' '.join(row)}")
    assert sum(counts.values())==25
    print(f"cells=25 direct={counts['D']} indirect={counts['I']} none={counts['-']}")
    for (c,g),n in NOTES.items(): print(f"map {c}x{g} [{MATRIX[c][g]}] {n}")
    print(f"mapped_notes={len(NOTES)} direct_pairs=C4xG4,C5xG4")
    for x in CONFLICTS: print("conflict_or_ambiguity:",x)
    for x in OMISSIONS: print("omission_or_scope_diff:",x)
    for x in AGREE: print("agree:",x)
    print(f"conflicts={len(CONFLICTS)} omissions={len(OMISSIONS)} agreements={len(AGREE)}")
    print("verdict=CHECK_ONLY_直接映射仅2格(C4/C5对G4),其余为间接依赖或范围差;定版前须连带处理K1三哈希与K2计数顺序,本项不改规则不代定版,无过线候选")
if __name__=="__main__": main()
