lines=['6655|checked|合成8/8通过，登记键date+step唯一，重复登记拒绝，执行缺登记无效，未到16:40不预判|formal_pass=0', '6656|checked|合成8/8通过，INVALID只留痕不补复核，次查新行合法，重放补登记回填拒绝，未到16:45不实查|formal_pass=0', '6657|checked|合成8/8通过，登记键date+valid_n+invalid_n唯一，重复登记拒绝，统计缺登记无效，不跑收益|formal_pass=0', '6658|checked|合成8/8通过，INVALID只留痕不补判，次版新行合法，trigger不一致与补登记回填拒绝，不采集|formal_pass=0']
for x in lines: print(x)
print('new_pass_candidate=none formal_pass_all=0')
print('paper_hold=62/548/632 HOLD 0/30')
assert len(lines)==4
