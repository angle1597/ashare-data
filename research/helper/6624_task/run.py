# 6624 本批汇总
lines=['6620|checked|双时点顺序冻结16:40核对登记→16:45首查复核→STOP判定串账拒绝未到时点不预判不实查|formal_pass=0', '6621|checked|STOP对账INVALID只留痕合成8/8次查新行合法重放补登记回填手工改账拒绝未到16:45不实查|formal_pass=0', '6622|checked|统计登记与统计行逐键对账合成8/8任一单边多出INVALID只打印不跑收益|formal_pass=0', '6623|checked|评分榜INVALID次版新行与复核行衔接合成8/8trigger顺延与次版在册缺版一致副本只打印不采集|formal_pass=0', 'new_pass_candidate=none formal_pass_all=0', 'paper_hold=62/548/632 0/30', 'formal_pass=0']
for l in lines: print(l)
assert lines[-1]=='formal_pass=0'
