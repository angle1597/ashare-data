#!/usr/bin/env python3
"""4942 batch summary. formal_pass=0."""
lines=['4647 ✅ 2026-12-16 09:09 首采完成：12-16盘前版42行全读、<60排除台账28行（主板26行），评分只作排除，formal_pass=0（4647_topic）', '4689 ✅ 2026-12-16 09:09 首采完成：12-16盘前版42行全读、<60排除台账28行（主板26行），评分只作排除，formal_pass=0（4689_item）', '4915 ✅ 2026-12-16 09:15 首采台账主板拆分：42行中主板39行、非主板3行，<60排除主板26行，非主板不进主板台账，formal_pass=0（4915_scoreboard_mainboard）', '4916 ✅ 2026-12-16 09:15 标签与<60阈值不一致5行（≥60回避1行、<60观察4行），排除并集29行，台账须双字段并存，formal_pass=0（4916_scoreboard_label）', '4917 ✅ 2026-12-16 09:15 评分板42码本地主板39/42在册（缺3只创业板）、12-08 isST=1共1只、12-09..15在册39只isST全缺交叉HOLD，formal_pass=0（4917_scoreboard_coverage）', '4918 ✅ 2026-12-16 09:15 尾部缺口未清：max=2026-12-15、12-09..15共15957行isST/amount/turnover全缺，62/548/632纸面HOLD 0/30，formal_pass=0（4918_isst_tail_recheck）']
for l in lines: print(l)
print('4703/4828/4833/4848/4853/4858/4862/4880 post-09:25 review pending next loop, not checked')
print('no new passing candidate; 62/548/632 paper 0/30; formal_pass=0')
