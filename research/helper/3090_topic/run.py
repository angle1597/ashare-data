#!/usr/bin/env python3
# 3090 DAILY汇总计数: 读本地HELPER_TODO副本(/tmp)今日打勾数 + 本批5
import pathlib
p = pathlib.Path('/tmp/HELPER_TODO.md')
ticks = sum(1 for ln in p.read_text().splitlines() if '✅ 2026-12-15' in ln) if p.exists() else -1
print(f"today_ticks_before_batch={ticks} batch=3086,3087,3088,3089,3090 today_ticks_after_batch={ticks+5}")
print("passing_candidate=1 (3071 rule, in-sample, no true OOS) formal_mainline=0 paper=0/30")
print("3086 paired 15/15 sign_p=1.0000 median_diff=-0.0182 mean_diff=+0.3505 formal_pass=0")
print("3087 burst>20 n=42, thresholds>18..>23 skip=50/45/42/40/37/35 medians=2.5931/2.7307/2.7307/2.7206/2.9877/2.7649 no-selection formal_pass=0")
print("3088 lex sh_entry=0.7152 vs avail_cand=0.5773 composition_share=0.1692 formal_pass=0")
print("3089 W4-active lag1 diff=-0.644pp p=0.0967 segments ns, no filter formal_pass=0")
