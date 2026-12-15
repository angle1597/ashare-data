# 4115 DAILY汇总: 4111-4114打勾核对 + 今日打勾计数(读本地TODO副本)
import re,sys
p=sys.argv[1] if len(sys.argv)>1 else '/home/hatch/workspace/goals/goal-4/hidden_files/helper-0947-1215/HELPER_TODO_updated.md'
lines=open(p,encoding='utf-8').read().splitlines()
done=[l for l in lines if re.match(r'^411[1-4]\.',l) and '✅' in l]
print(f'batch_4111_4114_checked={len(done)}/4')
for l in done: print(l[:200])
today=set()
for l in lines:
    m=re.match(r'^(\d+)\.',l)
    if m and '✅ 2026-12-15' in l: today.add(int(m.group(1)))
print(f'today_checked_unique={len(today)}')
print('formal_pass=0 passing_candidate=1(3071带保留) formal_mainline=0 paper=0/30')
print('first_priority=isST_PIT补数与纸面滑点腿积累;回购余301篇待解析;评分板真实积累0日')
