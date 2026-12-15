# 4135 DAILY汇总: 4131-4134打勾核对 + 今日打勾计数(读本地TODO副本)
import re,sys
p=sys.argv[1] if len(sys.argv)>1 else 'HELPER_TODO.md'
lines=open(p,encoding='utf-8').read().splitlines()
done=[l for l in lines if re.match(r'^413[1-4]\.',l) and '✅' in l]
print(f'batch_4131_4134_checked={len(done)}/4')
for l in done: print(l[:220])
today={int(m.group(1)) for l in lines if (m:=re.match(r'^(\d+)\.',l)) and '✅ 2026-12-15' in l}
print(f'today_checked_unique={len(today)}')
print('formal_pass=0 passing_candidate=1(3071带保留) formal_mainline=0 paper=0/30')
print('first_priority=isST_PIT补数与纸面滑点腿积累;premLT20排雷去2024簇后仍负(4131)只作排除;评分板真实积累0日')
