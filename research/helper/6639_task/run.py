lines=['6635|checked|合成8/8通过，INVALID只留痕不补登记，次日新行合法，重放回填改判拒绝，未到16:40不预判|formal_pass=0', '6636|checked|合成8/8通过，登记键line+review_date与复核键集合一致，任一单边多出INVALID，未到16:45不实查|formal_pass=0', '6637|checked|合成8/8通过，登记键date+valid_n+invalid_n唯一，重复登记拒绝，统计缺登记无效，不跑收益|formal_pass=0', '6638|checked|合成8/8通过，INVALID只留痕不补判，次版新行合法，trigger不一致与补登记回填拒绝，不采集|formal_pass=0']
for l in lines: print(l)
print('new_pass_candidate=none formal_pass_all=0')
print('paper_hold=62/548/632 HOLD 0/30')
