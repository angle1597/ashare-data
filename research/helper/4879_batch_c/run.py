txt=open('DAILY_snapshot.md').read(); sec=txt.split('## 4879 本批汇总')[-1]
items=[l for l in sec.splitlines() if l.startswith('- 48') and '✅' in l]
print('ticked_in_4879_section=',len(items))
for l in items: print(l)
print('formal_pass=0 new_passing_candidate=none pending_decisions=scoreboard_0900,62_canonical,isST_gap')
