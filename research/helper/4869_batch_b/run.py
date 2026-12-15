# 4869 batch summary: counts ticked items in DAILY snapshot section
txt=open('DAILY_snapshot.md').read()
sec=txt.split('## 4869 本批汇总')[-1]
items=[l for l in sec.splitlines() if l.startswith('- 48') and '✅' in l]
print('ticked_in_4869_section=',len(items))
for l in items: print(l)
print('formal_pass=0 new_passing_candidate=none scoreboard_first_collect=pending_0900_window')
