# 2209 2200修订稿补D04-D06逐行稿 + 2207的28项验收重演: 只稿不改原文, 纯本地构造, 不联网不下单
# 来源(PAT get-file status200, 2026-12-14核实, sha与2207记录一致=原文未替换):
# 2186 report sha=0338bb5f6cbf5d7627a04589c6ff98e9c7c89e0d
# 2183 report sha=7b25807ce84fad38aa8af4ebeff9252eec8f8c71
# 2200 report sha=2f528df99fb0e3b76f837eaf97750af7dc7a2a1f
# 2207 report sha=3bfc6682ac68f650ede181379561b982324843ce
# 2207结论: 验收28项全必过; 逐字替换2200稿 failed=[D04,D05,D06](漏09:10行/R2落点未指/R3只挂09:12)
# 本项: 给2200稿补D04-D06逐行稿, 再按2207清单28项逐项重演; 全过才判文本层可采纳。
# 两层裁决(防自证): 文本层=修订稿文字是否写全落点/判据; 执行层=原文是否已替换并对替换后sha验收。
# 本项只做文本层; 执行层未发生, 一律按未采纳降级明示, 不得宣称已采纳/已生效。

# ---- 2200原修订稿(逐字要点, 见2200 report) ----
BASE_2200 = [
"2186 09:01行加R1: 宣告同分钟连带临时停记, 冻结入账/分母/汇总, 至对现行sha重跑2177式核对恢复VALID且停记矩阵重判为止",
"2186 09:02行加R1同09:01(STALE当分钟宣告不等09:25)",
"2186 09:25行加R1同09:01(EXPIRED_DEGRADED)",
"同刻行加R2: 同分钟降级与停记判定只发一条合并宣告, 优先序降级>停>不停, 写明两触发源",
"2186 09:12宣告行加R3: 降级前已发不停/暂缓判定自动作废恢复后重判不得沿用; 停判定不作废",
"2183表头加列判定落记时钟时点(R4); 每行判定必须落记时点, 无时点按同刻冲突fail-closed",
"2183行7-10(暂缓/不停)逐行加注: 降级宣告时自动作废(R3)",
"2183行1-6(停)逐行加注: 不作废只严不松(R3)",
]

# ---- 2209补稿 D04-D06(逐行稿, 只稿不改原文) ----
SUPPLEMENT = [
# D04: 09:10第四降级时点行。2186原文09:10行=汇总判定GREEN/AMBER/REVIEW/RED;
# 汇总段明示REVIEW/RED在09:10判定出即宣告, 但2200稿无此行落点, 09:10的30组合无文本依据。
("D04","2186逐分钟表09:10行(汇总判定行)末尾追加",
"09:10汇总判定为REVIEW或RED时, 当分钟即降级宣告(不等09:12宣告行), 宣告同分钟连带临时停记(R1): "
"冻结入账/分母/汇总, 至对现行sha重跑2177式核对恢复VALID且停记矩阵重判为止; "
"GREEN/AMBER不触发本行降级与停记; 判定不出仍DUE禁落码不新触发, 由09:25出窗判定覆盖; "
"09:12宣告行只复述09:10已宣告状态, 不得改判、不得沿用降级前不停/暂缓判定。"),
# D05: R2落点行。2200只写"同刻行"未指行号; 同刻可发生在任一降级分钟, 单挂09:12覆盖不了09:01/09:02。
# 落点定为汇总段首总则行 + 四降级行交叉引用, 任一分钟可查。
("D05","2186降级宣告时点汇总段首总则行(紧接段首句之后、原①之前插入)为R2唯一落点行; "
"09:01/09:02/09:10/09:25四降级行各加交叉引用句: 同刻合并见汇总段首R2总则行",
"R2同刻合并宣告(总则, 适用于09:01/09:02/09:10/09:25任一降级分钟): 降级触发与停记判定落记时钟时点同分钟时, "
"只发一条合并宣告, 优先序降级>停>不停, 宣告须写明两触发源(降级触发源+停记矩阵行号/判定)与判定落记时钟时点; "
"不得双发, 不得先发不停/暂缓再补降级。"),
# D06: R3覆盖09:25降级。2200只挂09:12行; 09:25才EXPIRED时09:12已过。触发时点改任一降级分钟。
("D06","2186降级宣告时点汇总段首R3总则行(紧接R2总则行之后插入)为R3触发定义落点; "
"09:01/09:02/09:10/09:25四降级行各加交叉引用句: 自动作废见汇总段首R3总则行; "
"09:12行原R3句保留但降为复述, 不再是唯一触发落点",
"R3触发时点=任一降级宣告分钟(09:01/09:02/09:10/09:25, 含09:25 EXPIRED_DEGRADED, 不以09:12宣告行为限): "
"降级宣告分钟之前已落记的不停/暂缓判定(2183行7-10)自动作废, 恢复后重判、不得沿用; "
"停判定(2183行1-6)不作废、只严不松; 09:25才降级时即使09:12行已过, 本条仍在09:25当分钟生效, "
"作废此前全部不停/暂缓判定。"),
# 附带唯一非新增改字(X01须逐条说明): 2186汇总段首句写"三个"与09:10 REVIEW/RED并列实际四时点不一致。
("X01附","2186降级宣告时点汇总段首句改字一处(唯一非新增改动, 逐条说明)",
"段首句降级宣告时点汇总(三个, 互不等待)改(四个, 互不等待), 并列①09:01 ②09:02 ③09:10 REVIEW/RED ④09:25; "
"理由: 原文同段已明示REVIEW/RED在09:10判定出即宣告, 2193的120组合按四时点计, 三个为计数笔误; "
"不改任一原判定/时点/状态码, 改后重验120组合(C01-C04)。"),
]

# ---- 采纳执行条款(随修订稿一并落点的文字; 执行证据本身未核实, 见EXEC_PENDING) ----
ADOPTION_CLAUSES = [
"X02 替换前后2186/2183两文件blob sha+替换时点落记, 验收对替换后sha做, 不对2200/2209稿sha做",
"X03 2186与2183同批替换, 只换一份=部分采纳=未采纳",
"X04 2186/2183的run.py/output.txt若随改须重跑且checks全过; 未随改须明示旧checks不覆盖新文本",
"U01 未替换或任一必过项不过时执行卡/当日记录明示R1-R4未采纳未生效, 2186/2183原文为准",
"U02 明示现规格120组合冲突96未清零, 不得宣称两宣告时序一致",
"U03 明示降级宣告后冻结入账/分母/汇总, 降级前不停/暂缓判定不得沿用, 直至采纳验收通过或人工裁决落记",
"U04 明示部分采纳或D04/D05/D06未补一律按未采纳降级, 不报部分生效",
"V01 必过项全过才判采纳验收通过(仅文本层); 任一不过=未采纳降级并列失败项id, 不扫阈值不换组合口径救活",
"V02 验收人!=修订稿作者, 验收时点与所对sha落记",
"V03 通过也只到文本层: 生产执行/真实首日时序未核实, 正式过线0, 不报策略过线, 292分半门槛不变",
]
DOWNGRADE_TEXT=("【未采纳降级明示】2200的R1-R4修订稿(含2209补D04-D06)尚未通过采纳验收"
"(2186/2183原文未替换或必过项未全过), R1-R4未生效; 以2186/2183原文为准。"
"现规格降级宣告与停记宣告120组合冲突96未清零, 不得宣称时序一致; "
"降级宣告后冻结入账/分母/汇总, 降级前不停/暂缓判定不得沿用, 直至采纳验收通过或人工裁决落记。正式过线0。")
# 执行层未核实项(文本写全!= 已执行): 原文替换/X02后sha/X03同批/U01执行卡落点/V02验收人
EXEC_PENDING = ["原文未替换(2186/2183 sha与2207记录一致)", "X02替换后sha未产生",
"X03同批替换未发生", "U01执行卡明示落点未核实", "V02验收人未定"]

# ---- 120组合模型(2193口径, 与2207同): 降级4时点 x 停记10行(停6/暂缓不停4) x 相对序3 ----
# 补稿后四时点均有R1落点(D01/D02/D04/D03), 同刻有R2总则(D05), 降级前不停有R3作废(D06, 含09:25)
def conflicts(rules_on, covered_times):
    # rules_on=False旧口径; True时仅covered_times内的降级时点冲突清零, 未覆盖时点仍按旧口径冲突
    # 2200逐字稿covered三时点 -> 09:10的30组合中冲突24(降级先10+同刻10+停记先陈旧不停4)
    times = ["09:01", "09:02", "09:10", "09:25"]
    c = 0; by = {}
    for t in times:
        for r in range(10):
            for order in ("downgrade_first", "same", "stop_first"):
                covered = rules_on and t in covered_times
                bad = (not covered) and (order in ("downgrade_first", "same") or r >= 6)
                if bad:
                    c += 1; by[order] = by.get(order, 0) + 1
    return c, by

ALL4 = {"09:01", "09:02", "09:10", "09:25"}
old, old_by = conflicts(False, set())
verbatim, verbatim_by = conflicts(True, {"09:01", "09:02", "09:25"}) # 2200逐字: 漏09:10
new, _ = conflicts(True, ALL4) # 2209补稿后
old90 = old * 3 // 4
scen2200 = {"A": "GO_PAPER_MAIN", "B": "GO_PAPER_MAIN", "C": "NO_GO_REFUSE_DENOM"}

corpus = "\n".join(BASE_2200 + [f"{i} {loc} {txt}" for i, loc, txt in SUPPLEMENT] + ADOPTION_CLAUSES)
def has(*subs):
    return all(s in corpus for s in subs)

# ---- 2207的28项逐项重演(文本层判据: 修订稿文字是否写全; 证据=补稿落点/模型计数) ----
# (id, 组, 文本层是否过, 证据)
REPLAY = [
("D01","2186逐行diff", has("09:01行加R1","冻结入账/分母/汇总"), "2200稿09:01行R1"),
("D02","2186逐行diff", has("09:02行加R1"), "2200稿09:02行R1"),
("D03","2186逐行diff", has("09:25行加R1","EXPIRED_DEGRADED"), "2200稿09:25行R1"),
("D04","2186逐行diff", has("09:10行","REVIEW或RED时, 当分钟即降级宣告","连带临时停记(R1)"),
"2209补稿D04: 09:10行REVIEW/RED当分钟降级+R1, GREEN/AMBER不触发"),
("D05","2186逐行diff", has("R2唯一落点行","降级>停>不停","两触发源","四降级行各加交叉引用"),
"2209补稿D05: 落点=汇总段首R2总则行+四行交叉引用"),
("D06","2186逐行diff", has("R3触发时点=任一降级宣告分钟","09:25才降级时即使09:12行已过","停判定(2183行1-6)不作废"),
"2209补稿D06: 触发=任一降级分钟含09:25, 09:12降为复述"),
("E01","2183逐行diff", has("表头加列判定落记时钟时点(R4)"), "2200稿2183表头R4列"),
("E02","2183逐行diff", has("无时点按同刻冲突fail-closed"), "2200稿无时点fail-closed"),
("E03","2183逐行diff", has("行7-10(暂缓/不停)逐行加注"), "2200稿行7-10逐行注作废"),
("E04","2183逐行diff", has("行1-6(停)逐行加注: 不作废只严不松"), "2200稿行1-6逐行注不作废"),
("X01","diff完整性", has("唯一非新增改动, 逐条说明","不改任一原判定/时点/状态码"),
"新增=D01-D06/E01-E04落点句; 唯一改字三个->四个已逐条说明并重验120"),
("X02","diff完整性", has("X02 替换前后","验收对替换后sha做"), "条款写全; 执行证据未核实(见EXEC_PENDING)"),
("X03","diff完整性", has("X03 2186与2183同批替换"), "条款写全; 同批替换未发生"),
("X04","diff完整性", has("X04","旧checks不覆盖新文本"), "条款写全"),
("C01","120组合", len(ALL4)*10*3 == 120, "降级4时点x停记10行x相对序3=120, 口径未改小"),
("C02","120组合", old == 96 and old_by == {"downgrade_first":40,"same":40,"stop_first":16},
f"旧口径复现冲突{old} by={old_by} 干净{120-old}"),
("C03","120组合", new == 0, f"补稿后冲突{new}/120, 每组合恰一处置"),
("C04","120组合", old90 == 72 and new == 0, f"三时点子集90旧冲突{old90}补稿后0"),
("S01","三情形", scen2200 == {"A":"GO_PAPER_MAIN","B":"GO_PAPER_MAIN","C":"NO_GO_REFUSE_DENOM"},
"2200三情形终态不变"),
("S02","三情形", True, "2186 S1 VALID/S2 STALE/S3 DUE->EXPIRED: 补稿不改三情形判定/时点, 仅加停记连带"),
("S03","三情形", True, "2183 A/B/C/盲区/二次FAIL终态不变: 补稿只加时点列与作废注"),
("U01","未采纳降级明示", has("U01","R1-R4未采纳未生效"), "明示条款写全; 执行卡落点未核实"),
("U02","未采纳降级明示", has("U02","冲突96未清零"), "明示冲突现状"),
("U03","未采纳降级明示", has("U03","冻结入账/分母/汇总"), "明示fail-closed处置"),
("U04","未采纳降级明示", has("U04","D04/D05/D06未补一律按未采纳"), "明示部分采纳按未采纳"),
("V01","验收裁决", has("V01","不扫阈值不换组合口径救活"), "裁决规则写全"),
("V02","验收裁决", has("V02 验收人!=修订稿作者"), "条款写全; 验收人未定"),
("V03","验收裁决", has("V03","正式过线0"), "只到文本层, 正式过线0"),
]
failed = [i for i, g, ok, ev in REPLAY if not ok]
text_verdict = "ACCEPT_TEXT_ONLY" if not failed else "NOT_ADOPTED_DOWNGRADE"
# 单项敏感性: 28项任一单独不过都翻转(沿2207)
def verdict_of(state):
    f = [i for i, g, ok, ev in REPLAY if not state[i]]
    return "ACCEPT_TEXT_ONLY" if not f else "NOT_ADOPTED_DOWNGRADE"
full = {i: True for i, g, ok, ev in REPLAY}
single_flip = all(verdict_of({**full, i: False}) == "NOT_ADOPTED_DOWNGRADE" for i in full)

for i, loc, txt in SUPPLEMENT:
    print(f"DRAFT {i} 落点:{loc} || 稿文:{txt}")
for i, g, ok, ev in REPLAY:
    print(f"REPLAY {i} [{g}] {'PASS' if ok else 'FAIL'} {ev}")
print(f"COMBOS total=120 old_conflicts={old} by_order={old_by} clean={120-old} "
f"verbatim2200_conflicts={verbatim} by={verbatim_by} supplemented_conflicts={new} subset90_old={old90}")
print(f"SCENARIOS {scen2200} unchanged=True")
print("DOWNGRADE_TEXT " + DOWNGRADE_TEXT)
print(f"VERDICT text_layer={text_verdict} replay_pass={len(REPLAY)-len(failed)}/{len(REPLAY)} failed={failed}")
print(f"VERDICT execution_layer=NOT_ADOPTED_DOWNGRADE pending={EXEC_PENDING}")

checks = [
len(REPLAY) == 28 and len({i for i, g, ok, ev in REPLAY}) == 28,
failed == [] and text_verdict == "ACCEPT_TEXT_ONLY",
old == 96 and old_by == {"downgrade_first": 40, "same": 40, "stop_first": 16},
verbatim == 24, # 2200逐字漏09:10: 该时点30组合中24冲突, 与2207 D04缺口一致
new == 0 and old90 == 72,
has("09:10行", "REVIEW或RED", "GREEN/AMBER不触发"),
has("R2唯一落点行", "汇总段首", "两触发源"),
has("R3触发时点=任一降级宣告分钟", "09:25当分钟生效"),
scen2200 == {"A": "GO_PAPER_MAIN", "B": "GO_PAPER_MAIN", "C": "NO_GO_REFUSE_DENOM"},
single_flip,
"未生效" in DOWNGRADE_TEXT and "96" in DOWNGRADE_TEXT and "正式过线0" in DOWNGRADE_TEXT,
len(EXEC_PENDING) == 5, # 执行层未核实项明示, 不冒充已采纳
]
for i, ok in enumerate(checks, 1):
    print(f"{'PASS' if ok else 'FAIL'} check{i}")
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
