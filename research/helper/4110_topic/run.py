# 4110 DAILY汇总: 4091-4109打勾核对(读本地TODO副本路径见下) 
import re,sys
p=sys.argv[1] if len(sys.argv)>1 else '/home/hatch/workspace/goals/goal-4/hidden_files/helper-20261215-0907/HELPER_TODO5.md'
lines=open(p,encoding='utf-8').read().splitlines()
done=[l for l in lines if re.match(r'^(409[1-9]|410\d)\.',l) and '✅' in l]
print(f'batch_4091_4109_checked={len(done)}/19')
for l in done: print(l[:160])
print('today_checked_estimate=305+19+1=325 (4090报305,含4110)')
print('formal_pass=0 passing_candidate=1(3071带保留) formal_mainline=0 paper=0/30')
print('note: 4110标题DAILY_2026-12-16日期未到,本更记入DAILY_2026-12-15四十九更')
