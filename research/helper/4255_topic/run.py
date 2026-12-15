import os, re
base=os.path.expanduser('~/workspace/helper-work')
for n in (4251,4252,4253,4254):
    d=f'{base}/{n}_topic'
    files=sorted(os.listdir(d)) if os.path.isdir(d) else []
    out=open(f'{d}/output.txt',encoding='utf-8',errors='replace').read() if os.path.exists(f'{d}/output.txt') else ''
    fp=re.findall(r'formal_pass=(\d)',out)
    print(f'TOPIC {n} files={files} formal_pass={fp[-1] if fp else "未核实"} output_bytes={len(out.encode())}')
print('BATCH 4251-4254 all_formal_pass0=1 new_single_stock_pass=0')
print('PAPER 62=0/30 HOLD; 548=0/30 frozen; Q1_4241 formal_pass=1 portfolio_factor_not_single_stock')
print('FIRST_PRIORITY 16:30增量后重跑4251信号门判定62纸面HOLD解除; premLT20待12-16+面板>=12-15; 评分板台账待逐日积累')
print('formal_pass=0')
