rows=['6650|checked|合成8/8通过，INVALID只留痕不补登记，次日新行合法，重放回填改判拒绝，未到16:40不预判|formal_pass=0', '6651|checked|合成8/8通过，登记键line+review_date与复核键集合一致，任一单边多出INVALID，未到16:45不实查|formal_pass=0', '6652|checked|合成8/8通过，次日新行键date+valid_n+invalid_n与INVALID日隔离，回填改判拒绝，不跑收益|formal_pass=0', '6653|checked|合成8/8通过，登记date集合与账本一致，trigger与在册/缺版一致，单边多出INVALID，不采集|formal_pass=0']
for r in rows: print(r)
print('new_pass_candidate=none formal_pass_all=0')
print('paper_hold=62/548/632 HOLD 0/30')
