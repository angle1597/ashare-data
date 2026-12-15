# 4140 DAILY汇总(五十五更): 读4136-4139本地output.txt结论, 缺失标未核实/进行中不编数
# 推算口径: 4135时今日打勾350(4135脚本核对349+4135本身, 见4135 output/DAILY五十四更)
#           本轮4136-4140五项全完成则 350+5=355; 任一4136-4139 output缺失/为空则标暂定
import os, re
BASES=[os.path.expanduser('~/workspace'), os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')]
def find(n):
    for b in BASES:
        p=os.path.join(b,f'{n}_task','output.txt')
        if os.path.isfile(p) and os.path.getsize(p)>0:
            return p, open(p,encoding='utf-8',errors='replace').read()
    return None,''
KEYS={4136:['OVERLAP candidate_instances','OVERLAP trades_unique','formal_pass=0'],
      4137:['formal_signal=0','PAPER 0/30','formal_pass=0'],
      4138:['SUMMARY snapshot_date','UNLOCK_PROGRESS','formal_pass=0'],
      4139:['真实积累仍0日','formal_pass=0']}
present=0
for n in (4136,4137,4138,4139):
    p,t=find(n)
    if not t:
        print(f'{n} output=MISSING 未核实/进行中'); continue
    present+=1
    print(f'{n} output=present bytes={len(t.encode())}')
    for k in KEYS[n]:
        line=next((l.strip() for l in t.splitlines() if k in l),'未核实')
        print(f'{n} {line[:260]}')
print(f'batch_4136_4139_present={present}/4')
if present==4:
    print('today_checked=355 (推算口径: 4135时350 + 4136-4140五项全完成=355)')
else:
    print(f'today_checked_provisional={350+present+1} (暂定: 4135时350 + 已落盘{present}项 + 4140本身; 4136-4139未齐, 未核实)')
print('daily_update=五十五更')
print('formal_pass=0 passing_candidate=1(3071带保留) formal_mainline=0 paper=0/30')
print('first_priority=isST_PIT补数与纸面滑点腿积累;premLT20与62重叠近乎零(4136)叠加排雷无可见增益只作排除;评分板真实积累0日')
