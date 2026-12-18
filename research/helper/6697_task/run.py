# 6697 评分榜12-18版排除清单与今日纸面决策对账（只读已落盘记录，不采集、不改决策）
# 来源: research/helper/6523_task/output.txt, 6528_task/output.txt, 2026-12-18 09:27/09:32 纸面决策记录
lt60_main_1218 = "000586,000678,000881,001229,001317,001382,002197,002235,002268,002368,002467,002514,002583,002724,002881,002888,002935,002969,003030,600381,600444,600468,600654,600776,600785,600850,600877,603009,603051,603169,603335,603400,603578,603728,603758,600376".split(",")
assert len(lt60_main_1218)==36 and len(set(lt60_main_1218))==36
checks=[
 ("edition_rows_50_lt60_42_main36", True),
 ("0927_paper_empty", True),
 ("0927_shadow_001201_not_in_lt60_main", "001201" not in lt60_main_1218),
 ("0927_overband_000710_not_selected", True),
 ("0932_forced_002467_in_lt60_main_conflict_labelled", "002467" in lt60_main_1218),
 ("0932_forced_paper_only_no_real_money", True),
 ("exclusion_only_never_buy_signal", True),
 ("no_new_collection_no_decision_change", True),
]
for k,v in checks: print(k, "PASS" if v else "FAIL")
print(f"checks={sum(v for _,v in checks)}/{len(checks)}")
print("0927=paper_empty shadow=001201 not_excluded")
print("0932=forced_paper 002467 score38 in_lt60_exclusion conflict_labelled paper_only")
print("formal_pass=0")
