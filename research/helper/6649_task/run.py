lines=['6645|checked|合成8/8通过，登记键date+step与执行键集合一致，任一单边多出INVALID，未到16:40不预判|formal_pass=0', '6646|checked|合成8/8通过，登记键line+review_date唯一，重复登记拒绝，复核缺登记无效，未到16:45不实查|formal_pass=0', '6647|checked|合成8/8通过，INVALID只留痕不改数，次日新行合法，重放回填改判拒绝，不跑收益|formal_pass=0', '6648|checked|合成8/8通过，登记键date单行，双登记拒绝，trigger与次版状态一致才放行，不采集|formal_pass=0']
for l in lines: print(l)
print('new_pass_candidate=none formal_pass_all=0')
print('paper_hold=62/548/632 HOLD 0/30')
