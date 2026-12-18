lines=['6640|checked|合成8/8通过，登记键date+step唯一，重复登记拒绝，执行缺登记无效，未到16:40不预判|formal_pass=0', '6641|checked|合成8/8通过，INVALID只留痕不补复核，次查新行合法，重放补登记回填拒绝，未到16:45不实查|formal_pass=0', '6642|checked|合成8/8通过，登记键date+valid_n+invalid_n与统计键集合一致，任一单边多出INVALID，不跑收益|formal_pass=0', '6643|checked|合成8/8通过，INVALID日复核trigger与顺延时点须与次版在册/缺版一致，缺复核行拒绝，不采集|formal_pass=0']
for l in lines: print(l)
print('new_pass_candidate=none formal_pass_all=0')
print('paper_hold=62/548/632 HOLD 0/30')
