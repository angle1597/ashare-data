#!/usr/bin/env python3
# 3085 DAILY汇总计数: 读本地HELPER_TODO副本(/tmp)今日打勾数 + 本批5
import pathlib
p = pathlib.Path('/tmp/HELPER_TODO.md')
ticks = sum(1 for ln in p.read_text().splitlines() if '✅ 2026-12-15' in ln) if p.exists() else -1
print(f"today_ticks_before_batch={ticks} batch=3081,3082,3083,3084,3085 today_ticks_after_batch={ticks+5}")
print("passing_candidate=1 (3071 rule, in-sample, no true OOS) formal_mainline=0 paper=0/30")
print("3081 lex terminal=2.3442 pctile=26.7 odd=1.9616 even=2.4260 weekly_t=0.9289 ns formal_pass=1 in-sample")
print("3082 mask[T] depends only <=T, burst knowable after T close; isST timing unverified; T+1 close-buy paper assumption formal_pass=0")
print("3083 paired diff median=-0.0182 mean=+0.3505 win=15/30 buffer=58.8% realloc=23.8% formal_pass=0")
print("3084 W4 vs 3071 weekly pearson=+0.0676 spearman=+0.0787 same-day same-stock overlap=0 formal_pass=0")
