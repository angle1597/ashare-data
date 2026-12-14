#!/usr/bin/env python3
"""3065 DAILY_2026-12-15汇总: 计数据本地HELPER_TODO副本(推送前3061-3065未打勾), 本批5项打勾后今日数=计数+5. formal_pass=0."""
import re, pathlib
p = pathlib.Path(__file__).resolve().parent.parent / "HELPER_TODO.md"
lines = p.read_text().splitlines()
today = [l for l in lines if re.match(r'^\d+\.\s', l) and '✅ 2026-12-15' in l]
nums = sorted({int(re.match(r'^(\d+)\.', l).group(1)) for l in today})
unchecked = [int(re.match(r'^(\d+)\.', l).group(1)) for l in lines if re.match(r'^\d+\.\s', l) and '✅' not in l]
print(f"TODO副本今日已打勾={len(nums)} 编号范围={nums[0]}-{nums[-1]}")
print(f"本批3061-3065打勾后今日={len(nums)+5}")
print(f"未打勾(推送前)={unchecked}")
print("3051-3060已打勾核对:", [n for n in range(3051,3061) if n in nums])
print("正式过线=0 formal_pass=0 纸面=0/30(承DAILY二十六更,本批未变)")
print("3061 精确复权终值2.5232 奇半1.9919<2 周t=1.1840 formal_pass=0")
print("3062 W4左尾占比9.9%->27.3% 非左尾不变 formal_pass=0")
print("3063 槽占用0.8083 现金0.1900 满仓反事实1.2739<实际2.3811 formal_pass=0")
print("3064 出场10万>5%唯一2/3851 100万>5%占27.89% 顺延零叠加(代理未核实) formal_pass=0")
