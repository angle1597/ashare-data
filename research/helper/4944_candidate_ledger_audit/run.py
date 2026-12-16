#!/usr/bin/env python3
"""4944 候选逐笔台账模式与可得性审计(续4932): 只读文件系统审计, 不跑回测, 不造数。
定台账字段, 核62/548/632/W4本地脚本能否导出逐笔台账, 能导的数样例计数, 不能的写缺口。
formal_pass=0 审计项, 非策略。"""
import csv, hashlib, json, os, re
H=os.path.expanduser('~')
SCHEMA=['candidate_id','code','signal_date','entry_date','entry_price','exit_date','exit_price','net_ret','status_label']
EXTRA=['gross_ret','cost_rate','slot_weight','isST_entry','sealed_entry']
print('台账字段(定版):', ','.join(SCHEMA))
print('三段重算附加字段(4932预注册):', ','.join(EXTRA))
print('状态标签枚举建议: closed/sealed_unfilled/deferred_exit/suspended/paper_open (未核实: 各脚本现有标签见下)')
CANDS={
 '62':[f'{H}/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/10-62/62_cold_final/run.py',
       f'{H}/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/10-62/62_cold_final/candidates.csv',
       f'{H}/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/10-62/62_cold_final/report.md'],
 '548':[f'{H}/workspace/18w-work/548_qturn_lowcold.py',f'{H}/workspace/18w-work/548_qturn_lowcold.json',
        f'{H}/workspace/18w-work/548b_qturn_events.csv',f'{H}/workspace/topic-qturn-lowcold.md'],
 '632':[f'{H}/workspace/18w-work/632_bidincseq_lowcold.py',f'{H}/workspace/18w-work/632_bidincseq_lowcold.json',
        f'{H}/workspace/topic-bidincseq-lowcold.md'],
 'W4':[f'{H}/workspace/18w-work/29_waylon_dig.py',
       f'{H}/workspace/goals/goal-4/hidden_files/helper-1757/881/research_helper_116_w4_exec_run.py.txt',
       f'{H}/workspace/goals/goal-4/hidden_files/helper-252/reports/116_w4_exec.md'],
 '4927纸面跟踪':[f'{H}/workspace/goals/goal-4/hidden_files/helper-0927-1216/4927_paper_62_548_632_track/run.py',
       f'{H}/workspace/goals/goal-4/hidden_files/helper-0927-1216/4927_paper_62_548_632_track/report.md'],
}
EXPORT_KW=['to_csv','csv.writer','DictWriter','ledger','台账','逐笔','trades.append','events.append','json.dump']
FIELD_KW={f:[f] for f in SCHEMA+EXTRA}
FIELD_KW.update({'code':['code','sym','symbol'],'signal_date':['signal_date','signal','信号日'],
 'entry_date':['entry_date','entry','入场'],'entry_price':['entry_price','open','买入价'],
 'exit_date':['exit_date','exit','离场','卖出'],'exit_price':['exit_price','close','卖出价'],
 'net_ret':['net_ret','net','净收益'],'status_label':['status','label','状态']})
for cid,paths in CANDS.items():
    print(f'\n[{cid}]')
    for path in paths:
        if not os.path.exists(path):
            print(f'  缺失 {path}'); continue
        data=open(path,'rb').read(); sha=hashlib.sha256(data).hexdigest()[:12]
        print(f'  存在 {path.replace(H,"~")} bytes={len(data)} sha256[:12]={sha}')
        if path.endswith('.csv'):
            rows=list(csv.reader(open(path,encoding='utf-8',errors='replace')))
            print(f'    CSV 行数(含表头)={len(rows)} 数据行={max(len(rows)-1,0)} 表头={rows[0] if rows else []}')
            if len(rows)>1: print(f'    样例首行={rows[1]}')
        elif path.endswith('.json'):
            try:
                obj=json.load(open(path,encoding='utf-8'))
                print(f'    JSON type={type(obj).__name__} keys={list(obj)[:20] if isinstance(obj,dict) else f"len={len(obj)}"}')
            except Exception as e: print(f'    JSON 解析失败 {e}')
        elif path.endswith(('.py','.txt','.md')):
            text=data.decode('utf-8',errors='replace')
            hits={k:text.count(k) for k in EXPORT_KW if text.count(k)}
            print(f'    行数={text.count(chr(10))+1} 导出关键词命中={hits}')
            fh={f:sum(text.count(a) for a in alts) for f,alts in FIELD_KW.items()}
            print(f'    字段关键词计数={fh}')
print('\n判定口径: 脚本含逐笔容器+导出调用且字段可映射到定版schema=可导(需改导出层); 只有汇总JSON/报告=不可直接导, 缺逐笔容器。')
print('统一标准备料注: 主板/含退市/点时isST缺失fail-closed/T+1/涨跌停成交/0.25/0.5/1%成本/周等权t/两段/对照组——本项只审计台账可得性, 不重算, 上述均未核实(待台账齐备后按4932预注册跑)。')
print('结论: 见report.md; formal_pass=0')
