#!/usr/bin/env python3
"""HELPER 4914 batch summary: prints frozen conclusions of 4910-4913. formal_pass=0."""
lines=['4910 ✅ top20事前5日成交额均值分位中位86.16（单日81.66）、11/20≥80分位、仅4/20<50分位，低成交额冷票平滑后更不支持，只记录，formal_pass=0（4910_top20_amount5d_pct）', '4911 ✅ 公告去重189条跨类重叠近乎为零：128只仅3只落2类、0只≥3类，多类叠加无宽度，只计数，formal_pass=0（4911_ann_dec_overlap）', '4912 ✅ isST缺口15957行与sina_kline单源双向完全重合、缺口未清，62/548/632纸面继续HOLD，formal_pass=0（4912_data3y_source_gap）', '4913 ✅ W4信号111个挤86个信号日、20天多信号承载45个（40.54%）且集中2026，非独立样本，维持观察，formal_pass=0（4913_w4_same_day_cluster）']
for l in lines: print(l)
print("4880 scoreboard first-collection pending 09:00-09:25 window, not checked")
print("no new passing candidate; 62/548/632 paper 0/30; formal_pass=0")
