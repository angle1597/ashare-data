# 1828 R1九字段全表拉取与1823草案对齐
# 转录源(PAT get-file 200): 1798_任务/report.md sha e46766d7 / 1803_任务/report.md sha 3ef3eca3
# 交叉核: 1728_task/report.md sha 5bc2964c / 1748_task/report.md sha 01355c0d / 1823_任务/report.md sha 28275f63
# 九项=冻结九项(直接5/传导3/公共承接1); 第9项为三名复合,  distinct字段名=11
ITEMS=[
 (1,"signal_price","直接","A填prev_close_raw(三界限定)","B空/缺失(只认official_preclose)"),
 (2,"price_source","直接","A标记替代源","B枚举单一,留空填法未定"),
 (3,"substitute_used","直接","A true","B恒false"),
 (4,"substitute_kind","直接","A填kind","B删字段/空(schema变更)"),
 (5,"dev_auction_signal_pct","直接传导","A可算+继承substitute标记","B缺失"),
 (6,"prev_close（W4分列）","待明示传导","A随A纳入prev_close_raw","B同禁则空(待明示)"),
 (7,"limit_price（W4分列）","待明示传导","A随prev_close派生(公式未核实)","B同禁则空(公式未核实)"),
 (8,"recorder_signal_price","待明示传导","A随signal同口径+一致性校验","B同禁则空"),
 (9,"status/missing_reason/upstream_ref","公共承接","A缺失码语义干净","B not_captured语义拉伸"),
]
# 1728原文九项名集(顺序不同,集合应同)
NAMES_1728=["signal_price","price_source","substitute_used","substitute_kind","prev_close（W4分列）","limit_price（W4分列）","recorder_signal_price","dev_auction_signal_pct","status/missing_reason/upstream_ref"]
DRAFT=["signal_field_name（逐行枚举）","signal_ab_fill_rule（逐字段）","signal_field_source（逐字段）"]  # 1823 R1三行
checks=[]
def ck(name,cond): checks.append((name,bool(cond))); print(("PASS " if cond else "FAIL ")+name)
ck("items_eq_9",len(ITEMS)==9)
ck("numbering_1_9",[i[0] for i in ITEMS]==list(range(1,10)))
ck("direct5_trans3_public1",sum("直接" in i[2] for i in ITEMS)==5 and sum("待明示" in i[2] for i in ITEMS)==3 and sum(i[2]=="公共承接" for i in ITEMS)==1)
names=[i[1] for i in ITEMS]
ck("names_match_1728_set",set(names)==set(NAMES_1728))
distinct=[]
for n in names: distinct+= [x for x in n.replace("（W4分列）","").split("/")]
ck("distinct_field_names_11",len(distinct)==11 and len(set(distinct))==11)
ck("item9_composite_3names",names[8].count("/")==2)
ck("each_has_AB_fill",all(i[3].startswith("A") and i[4].startswith("B") for i in ITEMS))
ck("draft_rows_3",len(DRAFT)==3)
ck("limit_price_cross_ref_S4","limit_price" in distinct)  # 1823 S4已核实名limit_price与R1#7同名
for i in ITEMS: print(i[0],i[1],i[2],"|",i[3],"|",i[4],"| ☐待裁定")
print("distinct_names=",",".join(distinct))
print(f"checks {sum(c for _,c in checks)}/{len(checks)}")
assert all(c for _,c in checks)
