#!/usr/bin/env python3
"""5234 classify修复验收数模拟核对(续5229): 四处修复后coverage/classified/幂等预期数
逐项模拟与验收清单. 只记录不改源不分类, formal_pass=0, 新增试验0.
输入全部为5229记录数字(5224仅notice缺口背景), 本项纯算术模拟+锚断言,
不读源数据/源码, 不运行classify/finalize, 不落盘分类, 不推仓库, 不改TODO.
推荐口径沿5229方案A: ①NaN守卫 -> ②只留em分类(raw全量留coverage)
-> ③改名ann_raw_202612.parquet入data_raw全量重跑 -> ④finalize glob只取月分片.
验收前提: 12月raw冻结在5229快照(16643行); 若爬虫再upsert改行数, 预期数须按新快照重算,
不得拿本表硬套. 历史逐月classified单月数5229未逐月记录, 只知71月合计与逐年和 -> 单月验收
只能与修复前备份coverage逐月diff=0, 本脚本不编单月数(未核实)."""
# ---- 5229记录输入 ----
RAW, EM, CN = 16643, 8340, 8303                 # 12月raw行数/双源
CRASH, OK_EXACT, FIRST_CRASH_IDX = 8303, 8340, 59
TQ_EI, TQ_DISP, TQ_MISS = 8340, 8303, 0          # 守卫后time_quality
CL_ALL, CL_EM, CL_CN = 436, 220, 216             # 双源分类模拟
CAT_ALL = dict(restructure=156, buyback=102, increase=70, contract=68, ctrl_change=40)
CONTRACT_EM, CONTRACT_CN = 34, 34
INCREASE_EM, INCREASE_CN = 35, 35
SHARED_KEYS, CN_ONLY_KEYS, EM_ONLY_KEYS = 7065, 1229, 1267   # 归一化键code+normtitle+notice
CN_ONLY_CL_KEYS = 30                             # cninfo独有分类归一化键
B_KEEP, B_REMOVED, B_EM, B_CN = 9561, 7082, 8332, 1229       # 方案B跨源去重
B_CL, B_CONTRACT, B_INCREASE = 250, 38, 35
EM_DUP_ROWS, CN_DUP_ROWS = 16, 18                # 源内同归一化键重复行(keep=False口径)
RAW_MONTHS, COV_ROWS = 71, 71                    # data_raw月文件/coverage行, 止202611
DEC_SPILL_1217, DEC_GAP_1201_06 = 250, 0
MONTHLY_FILES, YEARLY_FILES = 71, 6
MONTHLY_ROWS, YEARLY_ROWS = 45598, 45598
YEAR_ROWS = {2021: 8591, 2022: 8355, 2023: 7652, 2024: 7437, 2025: 7436, 2026: 6127}
CKPT_DAYS, CKPT_DEC = 2160, 0                    # checkpoint done天数/其中12月

# ---- 锚断言: 5229记录内部一致性(整数精确) ----
assert EM + CN == RAW and CRASH + OK_EXACT == RAW and CRASH == CN
assert TQ_EI + TQ_DISP + TQ_MISS == RAW and TQ_EI == EM and TQ_DISP == CN
assert CL_EM + CL_CN == CL_ALL and sum(CAT_ALL.values()) == CL_ALL
assert CONTRACT_EM + CONTRACT_CN == CAT_ALL['contract']
assert INCREASE_EM + INCREASE_CN == CAT_ALL['increase']
assert B_KEEP + B_REMOVED == RAW and B_EM + B_CN == B_KEEP
assert SHARED_KEYS + EM_ONLY_KEYS == B_EM        # em归一化键 distinct
assert SHARED_KEYS + CN_ONLY_KEYS == 8294        # cninfo distinct
assert SHARED_KEYS + EM_ONLY_KEYS + CN_ONLY_KEYS == B_KEEP   # 并集=方案B保留
assert B_CL - CL_EM == CN_ONLY_CL_KEYS           # B比A多=cninfo独有分类键
assert MONTHLY_FILES + YEARLY_FILES == 77
assert sum(YEAR_ROWS.values()) == MONTHLY_ROWS == YEARLY_ROWS
assert MONTHLY_ROWS + YEARLY_ROWS == 91196
# 源内重复结构: excess=行数-distinct; 与dup行数联立 => 全为二行组(算术推论)
assert EM - B_EM == 8 and EM_DUP_ROWS - (EM - B_EM) == 8     # em 8组x2行
assert CN - 8294 == 9 and CN_DUP_ROWS - (CN - 8294) == 9     # cninfo 9组x2行

print("INPUT 5229记录 raw=16643(em8340+cninfo8303) classified_all=436(em220+cn216) "
      "monthly71行合计45598 yearly6行合计45598 coverage71行止202611 checkpoint2160天止2026-11-30")
print("ANCHOR 全部整数锚断言通过(双源和/分类和/类别和/键并集/年分片和/源内重复组结构)")

# ---- 修复① NaN守卫预期 ----
print("\n== FIX1 NaN守卫后预期 ==")
print(f"FIX1 未修: ok={OK_EXACT} crash={CRASH} 首崩文件序index={FIRST_CRASH_IDX} 整月无产物")
print(f"FIX1 守卫后全raw解析: ok={RAW} crash=0 time_quality ei_time={TQ_EI} "
      f"display_time={TQ_DISP} missing={TQ_MISS}")
print(f"FIX1 方案A分类子集(只留em): classified={CL_EM} 行time_quality预期 ei_time={CL_EM} "
      f"display_time=0 missing=0 (em ei_time空值0, 5229记录)")
print("FIX1 验收: 崩溃行=0且missing=0且em行全ei_time; 若missing>0或em出现display_time => "
      "守卫改动了em路径, 停用新产物; cninfo display_time与em ei_time同义性未核实(方案A下不进分类)")

# ---- 修复② 三方案classified预期 ----
other_em = CL_EM - CONTRACT_EM - INCREASE_EM
other_cn = CL_CN - CONTRACT_CN - INCREASE_CN
other_b = B_CL - B_CONTRACT - B_INCREASE
other_all = CL_ALL - CAT_ALL['contract'] - CAT_ALL['increase']
assert (other_em, other_cn, other_b, other_all) == (151, 147, 177, 298)
assert other_em + other_cn == other_all and other_b - other_em == 26
print("\n== FIX2 双源口径三方案预期(12月, 未做signal_date/isST/序列判定) ==")
print(f"FIX2 A只留em(推荐,保历史口径): raw保留={RAW} 参与分类={EM} classified={CL_EM} "
      f"contract={CONTRACT_EM} increase={INCREASE_EM} 其他类合计={other_em}(分项未核实) "
      f"classified/raw={CL_EM/RAW*100:.4f}% classified/em={CL_EM/EM*100:.4f}%")
print(f"FIX2 B跨源去重(改口径,632禁用): 保留={B_KEEP}(em{B_EM}+cn{B_CN}) 删={B_REMOVED} "
      f"classified={B_CL} contract={B_CONTRACT} increase={B_INCREASE} 其他={other_b} "
      f"比A多{B_CL-CL_EM}(contract+{B_CONTRACT-CONTRACT_EM}/increase+{B_INCREASE-INCREASE_EM}/其他+{other_b-other_em}) "
      f"classified/raw={B_CL/RAW*100:.4f}%")
print(f"FIX2 C双源全留(禁用): classified={CL_ALL} contract={CAT_ALL['contract']} "
      f"increase={CAT_ALL['increase']} 其他={other_all}"
      f"(restructure{CAT_ALL['restructure']}/buyback{CAT_ALL['buyback']}/ctrl{CAT_ALL['ctrl_change']}) "
      f"膨胀vsA={CL_ALL/CL_EM:.4f}x contract膨胀={CAT_ALL['contract']/CONTRACT_EM:.4f}x "
      f"classified/raw={CL_ALL/RAW*100:.4f}%")
print(f"FIX2 键账: 共享{SHARED_KEYS}+em独有{EM_ONLY_KEYS}+cninfo独有{CN_ONLY_KEYS}={B_KEEP}; "
      f"em distinct{B_EM}(源内重复8组x2行) cninfo distinct8294(9组x2行); "
      f"A弃cninfo独有键{CN_ONLY_KEYS}组含分类键{CN_ONLY_CL_KEYS}组(归一化键近似,逐条真伪未核实)")
print("FIX2 诊断: classified=436=>C未过滤; =250=>误用B; =216=>只留cninfo; =220但contract!=34或"
      "increase!=35=>match/过滤回归; 三者皆非=>raw快照已变或修复引入回归, 先核raw行数再判")

# ---- 修复③ coverage/文件预期(方案A) ----
cov_after = COV_ROWS + 1
monthly_after = MONTHLY_ROWS + CL_EM
assert cov_after == 72 and monthly_after == 45818
print("\n== FIX3 改名入data_raw+全量classify后预期(方案A) ==")
print(f"FIX3 文件: data_raw月文件{RAW_MONTHS}->{RAW_MONTHS+1} 新增ann_raw_202612.parquet "
      f"切片[8:14]='202612' 产物ann_classified_202612.parquet; 若见'12.par'字样=>未改名直喂, 验收失败")
print(f"FIX3 coverage: 行数{COV_ROWS}->{cov_after} 新增202612行 raw_rows={RAW} "
      f"classified_rows={CL_EM} contract={CONTRACT_EM} increase={INCREASE_EM}; "
      f"历史71行逐行diff预期=0(单月历史数未核实, 只能与修复前备份比)")
print(f"FIX3 classified月分片: 文件{MONTHLY_FILES}->{MONTHLY_FILES+1} 行合计"
      f"{MONTHLY_ROWS}->{monthly_after}(+{CL_EM}, +{CL_EM/MONTHLY_ROWS*100:.4f}%); "
      f"coverage classified合计预期={monthly_after}; coverage raw合计未核实(5229未记历史raw总和,不编)")
print(f"FIX3 缺口不被掩盖验收: notice 12-01..06行={DEC_GAP_1201_06} 12-17行={DEC_SPILL_1217} "
      f"raw={RAW}只证12-07..17在档; coverage无缺口列=>验收须另查notice min/max, "
      f"classified={CL_EM}禁止读作632候选/触发数")
print(f"FIX3 classify幂等(同raw快照连跑2次): 第2次coverage仍{cov_after}行/202612行"
      f"raw{RAW}/classified{CL_EM}/月合计{monthly_after}, 与第1次diff=0; "
      f"若raw被爬虫upsert改动则非幂等失败而是输入变更, 须冻结快照重算预期")

# ---- 修复④ finalize预期与幂等 ----
y2026_after = YEAR_ROWS[2026] + CL_EM
assert y2026_after == 6347 and sum(YEAR_ROWS.values()) - YEAR_ROWS[2026] + y2026_after == monthly_after
glob_after = MONTHLY_FILES + 1 + YEARLY_FILES     # 12月月分片加入后glob总文件
unfixed_concat1 = monthly_after + YEARLY_ROWS     # 未修glob第一次concat(年分片仍旧45598)
assert glob_after == 78 and unfixed_concat1 == 91416
print("\n== FIX4 finalize glob修复后预期(方案A, 12月已分类) ==")
print(f"FIX4 修前现状(无12月): glob77文件(月71+年6) concat={MONTHLY_ROWS+YEARLY_ROWS} "
      f"vs月合计{MONTHLY_ROWS} 膨胀{(MONTHLY_ROWS+YEARLY_ROWS)/MONTHLY_ROWS:.4f}x; "
      f"连跑第2次concat={MONTHLY_ROWS+91196}(每跑叠一层月合计)")
print(f"FIX4 12月入档后未修glob: glob{glob_after}文件(月72+年6) concat={unfixed_concat1} "
      f"vs月合计{monthly_after} 膨胀{unfixed_concat1/monthly_after:.4f}x; "
      f"年分片被写成{unfixed_concat1}(2026年{YEAR_ROWS[2026]}->{y2026_after+YEAR_ROWS[2026]}), "
      f"第2跑concat={monthly_after+unfixed_concat1}, 第n跑年合计={YEARLY_ROWS}+n*{monthly_after}")
print(f"FIX4 修后(只取6位月分片): 选中72文件 concat={monthly_after} 年分片合计={monthly_after} "
      f"逐年 " + "/".join(f"{y}:{YEAR_ROWS[y] if y<2026 else y2026_after}" for y in sorted(YEAR_ROWS)) +
      f" (仅2026年{YEAR_ROWS[2026]}->{y2026_after} +{CL_EM}, 其余5年diff=0)")
print(f"FIX4 finalize幂等: 连跑2/3次concat与年合计恒={monthly_after} 逐年恒定 diff=0; "
      f"若第2跑变{monthly_after*2}或{monthly_after+unfixed_concat1}=>glob仍抓年分片, 验收失败并回滚年分片备份")
print(f"FIX4 missing止日: checkpoint done={CKPT_DAYS}天(2021-01-01..2026-11-30) 12月={CKPT_DEC}天; "
      f"验收预期止日维持2026-11-30且12月标注未纳入; 若只延止日不建12月done来源, "
      f"延至12-16/12-31的误报天数条件算术=16/31个日历日(实际missing口径未核实,不作验收数)")

# ---- 总验收清单(模拟) ----
print("\n== 总验收清单(顺序: ①守卫->②em过滤->备份->③改名全量classify->diff历史->④finalize->幂等复跑) ==")
checks = [
    ("1 raw冻结", f"ann_raw_202612.parquet行数={RAW}(em{EM}+cn{CN}), 拷贝前后行数/字节一致(字节数未核实,现场比)"),
    ("2 防崩", f"parse崩溃=0 missing=0 全raw tq ei{TQ_EI}/display{TQ_DISP}; 分类子集tq ei{CL_EM}/display0"),
    ("3 口径", f"classified={CL_EM} contract={CONTRACT_EM} increase={INCREASE_EM} 其他={other_em}; 非436/250/216"),
    ("4 coverage", f"{cov_after}行, 202612行raw{RAW}/classified{CL_EM}, 历史71行diff=0, 无'12.par'行"),
    ("5 月分片", f"72文件合计{monthly_after}, 历史71月逐月diff=0(对备份), 新增202612={CL_EM}行"),
    ("6 finalize", f"选中72月文件 concat={monthly_after} 年合计={monthly_after} 2026年={y2026_after} 其余5年diff=0"),
    ("7 幂等", f"classify/finalize各连跑2次 diff=0, 数恒coverage{cov_after}行/月合计{monthly_after}/年合计{monthly_after}"),
    ("8 缺口标注", f"notice12-01..06={DEC_GAP_1201_06}行仍缺, missing止日2026-11-30不变, 632 HOLD不解除"),
]
for name, exp in checks:
    print(f"CHECK {name}: {exp}")
print("FAIL处置: 任一项不符即停用新产物+回滚备份+查raw快照是否变更; 不扫阈值/不换口径凑数; "
      "验收全过也只证分类链数对, 不证632触发(signal_date日历/PIT isST/12-01..06缺口仍未核实/未补)")
print(f"\nSUMMARY formal_pass=0 方案A预期 coverage{cov_after}行(202612 raw{RAW}/classified{CL_EM} "
      f"contract{CONTRACT_EM}/increase{INCREASE_EM}) 月分片72文件{monthly_after}行 "
      f"年分片合计{monthly_after}(2026年{y2026_after}) classify/finalize连跑幂等diff=0 "
      f"误诊锚436=C双源/250=B去重/91416=finalize未修glob 纸面632=0/30 HOLD 只记录不改源不分类")
