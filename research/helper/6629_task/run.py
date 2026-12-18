# 6629 本批汇总(只汇总6625-6628结论行,不跑收益)
lines=['6625|checked|合成8/8通过，登记键date+step唯一，重复登记拒绝，缺登记执行无效，未到16:40不预判|formal_pass=0', '6626|checked|合成8/8通过，复核行trigger/顺延与次查变厚未变厚一致，缺复核行拒绝，未到16:45不实查|formal_pass=0', '6627|checked|合成8/8通过，INVALID只留痕不改数，次日新行合法，重放回填改判拒绝，不跑收益|formal_pass=0', '6628|checked|合成8/8全过，登记键date次版单行、双登记拒绝、trigger与次版状态一致才放行、副本只打印不采集，真账未碰|formal_pass=0']
for l in lines: print(l)
assert all(l.endswith("formal_pass=0") for l in lines) and len(lines)==4
print("new_pass_candidate=none formal_pass_all=0")
print("paper_hold=62/548/632 0/30")
print("formal_pass=0")
