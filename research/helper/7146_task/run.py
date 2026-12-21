import json,re,sys,pathlib
# args: daily-pick-2026-12-21.json daily-pick-0927-log.md daily-pick-log.md score-board-20261221.md HELPER_TODO.md
j=json.loads(pathlib.Path(sys.argv[1]).read_text())
log27=pathlib.Path(sys.argv[2]).read_text(); log32=pathlib.Path(sys.argv[3]).read_text()
score=pathlib.Path(sys.argv[4]).read_text(); todo=pathlib.Path(sys.argv[5]).read_text()
s27=log27.split("## 2026-12-21")[-1]; s32=log32.split("## 2026-12-21")[-1]
print(f"json_latest={j['latest']} funnel={j['funnel']} limitdown={len(j['limitdown'])} limitup={j['limitup_count']} top1={j['top30'][0]} top2_gain={j['top30'][1]['gain_pct']} g10_ge50={len(j['g10_ge50'])} g40_ge100={len(j['g40_ge100'])} w4_pre={len(j['w4_pre'])}")
print(f"pick0927_empty={'结论：纸面空仓' in s27} max_open_2.99={'603080 +2.99%' in s27} cand25={'候选25只' in s27} sina403={'09:28返回403' in s27}")
print(f"pick0932_empty={'今日纸面空仓' in s32} guard80={'≥80% 护栏触发' in s32} no_roll={'不顺延第 2 名' in s32} r3_none={'R3 触发**：无' in s32}")
m=re.search(r'西安饮食 000721 ([\d.]+)',score); print(f"score_000721={m.group(1) if m else '未核实'} in_lt60={bool(m and float(m.group(1))<60)}")
unc=[re.match(r'(\d+)',l).group(1) for l in todo.splitlines() if re.match(r'^\d+\.\s',l) and '✅' not in l]
print(f"todo_unchecked={len(unc)} ids={unc}")
print("formal_pass=0")
