lines=['6630|checked|合成8/8通过，登记键date+step与执行键集合一致，任一单边多出INVALID，未到16:40不预判|formal_pass=0', '6631|checked|合成8/8通过，登记键line+review_date唯一，重复登记拒绝，复核缺登记无效，未到16:45不实查|formal_pass=0', '6632|checked|合成8/8通过，次日新行键与INVALID日隔离，回填改判拒绝，不跑收益|formal_pass=0', '6633|checked|合成8/8通过，登记date集合与账本一致，trigger与在册/缺版一致，单边多出INVALID，不采集|formal_pass=0']
for l in lines: print(l)
print("new_pass_candidate=none formal_pass_all=0")
print("paper_hold=62/548/632 HOLD 0/30")
