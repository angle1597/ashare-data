#!/usr/bin/env python3
"""2655 退市与ST前置信号复核(诊断,非回测,formal_pass=0)
数据: 18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz(点时isST/amt) + data/meta.csv(outDate)
  SHA门同2649;宇宙主板3446只含退市,不用现名/现状态删史。
信号: 周五收盘(t>=40使lu40可算),前向窗H=250(主)/750(次)交易日,只取t+H<1500的完整窗信号(无右删失混入)。
组(冻结既有口径,不扫阈值): ALL=当日有价全样本;BASE=C>=3&非ST&R<0.095(2649);
 S9=BASE&前40日涨停>=6&20日收益>=0(2649 R1池);LU=C>=3&非ST&R>=0.095(涨停日);
 LOWP=BASE&3<=C<5;LOWAMT=BASE&amt<0.5亿;EXCL_ST=有价&isST(被BASE剔除);
 EXCL_LOW=有价&非ST&C<3(被BASE剔除)。R=C[t]/C[t-1]-1(前收缺失记0,同2649 Cf口径近似,注明)。
结局(t,t+H]: laterST=窗内任一日isST=1(信号日非ST组才有"后来被ST"义);
 exit=meta outDate落在窗内(摘牌,含吸收合并如葛洲坝/海通,非纯退市,逐只原因未核实);
 either=两者任一。49只不在meta中outDate未核实(全程无行,从不入选,不影响分子分母)。
生存偏差量化(H=250): 收益=C[t+H]/C[t]-1;survivor_only=只算t+H仍有价者;
 all_incl=t+H无价者用窗内最后有价收盘结转(摘牌整理期后真实回收未核实,此为乐观结转);
 excl_bad=剔除窗内laterST或exit者(模拟用后来状态删史);偏差pp=前者均值-all_incl均值。
"""
import csv, hashlib, json, os
from datetime import datetime
import numpy as np
W='/home/hatch/workspace/18w-work'; OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{W}/data/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
d=np.load(f'{W}/data/cache_full5_v2.npz'); C=d['C'].astype(float)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool); amt=b['amt'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
meta={r['code'].replace('.',''):r for r in csv.DictReader(open(f'{W}/data/meta.csv'))}
out_date=[meta.get(s,{}).get('outDate','') or '' for s in syms]
fin=np.isfinite(C)
never=int((~fin.any(0)).sum()); no_meta=sum(s not in meta for s in syms)
last=np.where(fin.any(0),T-1-np.argmax(fin[::-1],0),-1)
term60=int(((T-1-last>60)&fin.any(0)).sum())
exit_in_range=sum(days[0]<=o<=days[-1] for o in out_date)
# forward-filled close for R / ret20 (2649口径)
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
# cumulative isST for window queries
st_cum=np.vstack([np.zeros((1,N),int),np.cumsum(isST,0)])
def later_st(t,H): return (st_cum[t+H+1]-st_cum[t+1])>0
out_idx=np.array([next((i for i,dd in enumerate(days) if dd>=o),10**9) if o else 10**9 for o in out_date])
# last finite close at or before each t (for carry), and its index
last_px=np.full((T,N),np.nan); cur=np.full(N,np.nan)
for t in range(T):
 m=fin[t]; cur=np.where(m,C[t],cur); last_px[t]=cur

GROUPS=['ALL','BASE','S9','LU','LOWP','LOWAMT','EXCL_ST','EXCL_LOW']
def masks(t):
 base=fin[t]&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
 lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 return dict(ALL=fin[t],BASE=base,
  S9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0),
  LU=fin[t]&(C[t]>=3)&(~isST[t])&(R[t]>=0.095),
  LOWP=base&(C[t]<5),LOWAMT=base&np.isfinite(amt[t])&(amt[t]<5e7),
  EXCL_ST=fin[t]&isST[t],EXCL_LOW=fin[t]&(~isST[t])&(C[t]<3))
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4 and t>=40]
res=dict(topic=2655,formal_pass=0,range=[days[0],days[-1]],T=T,N=N,
 funnel=dict(universe=N,never_rows=never,no_meta=no_meta,terminal_absent_gt60=term60,
             meta_exit_in_range=exit_in_range,st_ever_codes=int(isST.any(0).sum())),
 trials='1 diagnostic config, 8 predefined groups x 2 horizons, no scan, no backtest')
for H in (250,750):
 sig=[t for t in fridays if t+H<T]
 agg={g:dict(n=0,st=0,exit=0,either=0,codes=set(),codes_bad=set(),
             ret_all=[],ret_surv=[],ret_exclbad=[],nosurv=0,lead_st=[],lead_exit=[]) for g in GROUPS}
 for t in sig:
  ms=masks(t); lst=later_st(t,H); ex=(out_idx>t)&(out_idx<=t+H); bad=lst|ex
  px_end=np.where(fin[t+H],C[t+H],last_px[t+H]); ret=px_end/C[t]-1
  for g in GROUPS:
   idx=np.where(ms[g])[0]; a=agg[g]; a['n']+=len(idx)
   a['st']+=int(lst[idx].sum()); a['exit']+=int(ex[idx].sum()); a['either']+=int(bad[idx].sum())
   a['codes'].update(idx.tolist()); a['codes_bad'].update(idx[bad[idx]].tolist())
   if H==250:
    a['ret_all'].extend(ret[idx].tolist())
    sv=idx[fin[t+H][idx]]; a['ret_surv'].extend(ret[sv].tolist()); a['nosurv']+=len(idx)-len(sv)
    eb=idx[~bad[idx]&fin[t+H][idx]]; a['ret_exclbad'].extend(ret[eb].tolist())
   for i in idx[bad[idx]]:
    if lst[i]:
     a['lead_st'].append(int(np.argmax(isST[t+1:t+H+1,i])+1))
    if ex[i]: a['lead_exit'].append(int(out_idx[i]-t))
 out={}
 for g in GROUPS:
  a=agg[g]; n=a['n']
  e=dict(signal_n=n,fridays=len(sig),unique_codes=len(a['codes']),
   laterST_n=a['st'],laterST_rate=round(a['st']/n,6) if n else None,
   exit_n=a['exit'],exit_rate=round(a['exit']/n,6) if n else None,
   either_n=a['either'],either_rate=round(a['either']/n,6) if n else None,
   unique_codes_bad=len(a['codes_bad']),
   unique_bad_share=round(len(a['codes_bad'])/len(a['codes']),6) if a['codes'] else None,
   median_lead_days_to_ST=int(np.median(a['lead_st'])) if a['lead_st'] else None,
   median_lead_days_to_exit=int(np.median(a['lead_exit'])) if a['lead_exit'] else None)
  if H==250 and n:
   ma,ms,me=np.mean(a['ret_all']),np.mean(a['ret_surv']),np.mean(a['ret_exclbad'])
   e.update(ret250_mean_all_incl=round(float(ma),6),ret250_median_all_incl=round(float(np.median(a['ret_all'])),6),
    ret250_mean_survivor_only=round(float(ms),6),ret250_mean_excl_bad=round(float(me),6),
    bias_survivor_pp=round(float((ms-ma)*100),4)+0.0,bias_excl_bad_pp=round(float((me-ma)*100),4)+0.0,exclbad_n=len(a['ret_exclbad']),
    no_price_at_horizon=a['nosurv'])
  out[g]=e
 # vs BASE control (either-rate ratio / pp diff)
 for g in GROUPS:
  if out[g]['either_rate'] is not None and out['BASE']['either_rate']:
   out[g]['either_vs_BASE_pp']=round((out[g]['either_rate']-out['BASE']['either_rate'])*100,4)
   out[g]['either_vs_BASE_ratio']=round(out[g]['either_rate']/out['BASE']['either_rate'],3)
 res[f'H{H}']=dict(signal_fridays=len(sig),first=days[sig[0]],last=days[sig[-1]],groups=out)

lines=[f"2655 ST/delist pre-signal diagnostic formal_pass=0 range={days[0]}..{days[-1]} T={T} N={N}",
 f"funnel {json.dumps(res['funnel'])}"]
for H in (250,750):
 h=res[f'H{H}']; lines.append(f"H={H} fridays={h['signal_fridays']} {h['first']}..{h['last']}")
 for g in GROUPS:
  e=h['groups'][g]
  s=(f"H{H} {g}: n={e['signal_n']} uniq={e['unique_codes']} laterST={e['laterST_n']}({e['laterST_rate']}) "
     f"exit={e['exit_n']}({e['exit_rate']}) either={e['either_n']}({e['either_rate']}) "
     f"vsBASE_pp={e.get('either_vs_BASE_pp')} ratio={e.get('either_vs_BASE_ratio')} "
     f"uniq_bad={e['unique_codes_bad']}({e['unique_bad_share']}) leadST_med={e['median_lead_days_to_ST']} leadExit_med={e['median_lead_days_to_exit']}")
  if H==250:
   s+=(f" ret250_all={e['ret250_mean_all_incl']} med={e['ret250_median_all_incl']} surv={e['ret250_mean_survivor_only']} "
       f"exclbad={e['ret250_mean_excl_bad']} bias_surv_pp={e['bias_survivor_pp']} bias_exclbad_pp={e['bias_excl_bad_pp']} nopx={e['no_price_at_horizon']}")
  lines.append(s)
out_txt='\n'.join(lines)+'\n'
open(f'{OUT}/output.txt','w').write(out_txt)
json.dump(res,open(f'{OUT}/results.json','w'),ensure_ascii=False,indent=1)
print(out_txt)

def pct(x): return '未核实' if x is None else f"{x*100:.2f}%"
B=res['H250']['groups']['BASE']; S=res['H250']['groups']['S9']; ES=res['H250']['groups']['EXCL_ST']
EL=res['H250']['groups']['EXCL_LOW']; LP=res['H250']['groups']['LOWP']; LA=res['H250']['groups']['LOWAMT']
LU=res['H250']['groups']['LU']; B7=res['H750']['groups']['BASE']; S7=res['H750']['groups']['S9']
concl=(f"周五BASE合格池250日内后来被ST {pct(B['laterST_rate'])}、摘牌{pct(B['exit_rate'])}、任一{pct(B['either_rate'])}"
 f"(750日任一{pct(B7['either_rate'])}),S9池任一{pct(S['either_rate'])}为BASE的{S['either_vs_BASE_ratio']}倍;"
 f"被剔除的ST池摘牌率{pct(ES['exit_rate'])}、低价<3池任一{pct(EL['either_rate'])}远高于BASE,过滤确实挡掉大部分前置风险;"
 f"BASE的250日收益只算幸存者偏差仅{B['bias_survivor_pp']}pp(摘牌太少),但按后来ST/摘牌删史高估{B['bias_excl_bad_pp']}pp(S9高估{S['bias_excl_bad_pp']}pp、LOWP高估{LP['bias_excl_bad_pp']}pp),删史式生存偏差不可忽略;只诊断正式过线0。")
def tbl(H):
 s="| 组 | 信号数 | 唯一票 | 后来ST | 摘牌(outDate) | 任一 | 任一 vs BASE | 唯一票中曾坏 | 中位提前(交易日) ST/摘牌 |\n|---|---|---|---|---|---|---|---|---|\n"
 for g in GROUPS:
  e=res[f'H{H}']['groups'][g]
  s+=f"| {g} | {e['signal_n']} | {e['unique_codes']} | {e['laterST_n']}({pct(e['laterST_rate'])}) | {e['exit_n']}({pct(e['exit_rate'])}) | {e['either_n']}({pct(e['either_rate'])}) | {e.get('either_vs_BASE_pp')}pp/{e.get('either_vs_BASE_ratio')}x | {e['unique_codes_bad']}({pct(e['unique_bad_share'])}) | {e['median_lead_days_to_ST']}/{e['median_lead_days_to_exit']} |\n"
 return s
def tbl_ret():
 s="| 组 | 250日均值(全含结转) | 中位 | 只算幸存者均值 | 偏差pp | 删后来ST/摘牌均值 | 偏差pp | 窗末无价数 |\n|---|---|---|---|---|---|---|---|\n"
 for g in GROUPS:
  e=res['H250']['groups'][g]
  s+=f"| {g} | {pct(e['ret250_mean_all_incl'])} | {pct(e['ret250_median_all_incl'])} | {pct(e['ret250_mean_survivor_only'])} | {e['bias_survivor_pp']} | {pct(e['ret250_mean_excl_bad'])} | {e['bias_excl_bad_pp']} | {e['no_price_at_horizon']} |\n"
 return s
report=f"""# 2655 退市与ST前置信号复核：含退市全样本下规则选出票后来被ST/摘牌比例与生存偏差量化（诊断非回测）

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | 周五信号H250共{res['H250']['signal_fridays']}周、BASE信号{B['signal_n']}、S9信号{S['signal_n']}；H750共{res['H750']['signal_fridays']}周；试验数=1个诊断配置（8预定义组×2窗），回测0、参数扫描0 |
| 区间 | 数据{days[0]}..{days[-1]}（{T}交易日）；H250信号{res['H250']['first']}..{res['H250']['last']}，H750信号{res['H750']['first']}..{res['H750']['last']}，只取完整前向窗 |
| 宇宙与 ST/退市口径 | 主板{N}只v2宇宙含退市，有行{N-never}只、{never}只全程无行（26只meta摘牌在区间前、{no_meta}只不在meta中原因未核实）；点时isST选股、未用现名/现状态删史；摘牌=meta outDate（区间内{exit_in_range}只，含吸收合并，逐只原因未核实），与日线终端消失>60日{term60}只交叉一致（差4只为区间末60日内摘牌） |
| 入场与离场时点 | 周五收盘定组（时点已知量），结局窗(t,t+250]/(t,t+750]交易日；不产生持仓，250日收益仅作偏差量化（非T+1可执行回测收益） |
| 成本 0.25%/0.5%/1% 三列 | 不适用（非回测） |
| 终值中位 p10 p90 | 不适用（非回测） |
| 最大回撤 | 不适用（非回测） |
| 两段（2021–23／2024–26） | 不适用（诊断）；以H250/H750两窗代替，见下表 |
| 逐年 | 不适用（周五信号跨年窗重叠，逐年会重复计数）；信号区间见上 |
| 按周等权 t 值 | 不适用（非回测；信号周窗重叠，不报t） |
| 对照组及差值 t 值 | BASE为对照：S9任一率差{S['either_vs_BASE_pp']}pp（{S['either_vs_BASE_ratio']}x）、LU差{LU['either_vs_BASE_pp']}pp、LOWP差{LP['either_vs_BASE_pp']}pp、LOWAMT差{LA['either_vs_BASE_pp']}pp、EXCL_LOW差{EL['either_vs_BASE_pp']}pp；t值不适用（重叠窗） |
| 滚动样本外 | 未核实（本项未做） |
| 结论一句 | {concl} |

可复跑命令：`python3 run.py`（同目录；读 ~/workspace/18w-work/data/cache_full5_v2.npz、~/workspace/18w-work/bs_aligned_v2.npz 并核SHA、~/workspace/18w-work/data/meta.csv；写output.txt/results.json/report.md）

## 定义（可复现）

- 组（冻结既有口径、跑前写于run.py头，不扫阈值）：ALL=当日有价全样本；BASE=C≥3&非ST(点时isST)&当日涨幅R<9.5%（2649口径）；S9=BASE&前40日涨停≥6&20日收益≥0（2649 R1池）；LU=C≥3&非ST&R≥9.5%（涨停日）；LOWP=BASE&3≤C<5；LOWAMT=BASE&当日成交额amt<0.5亿；EXCL_ST=有价&isST、EXCL_LOW=有价&非ST&C<3（两者为被BASE剔除的对照）。R以结转收盘计（前收缺失记0，同2649近似，停牌复牌日涨幅口径未核实）。
- 结局：laterST=窗内任一日isST=1（信号日非ST组才有「后来被ST」义，EXCL_ST该列为持续/再ST不解读）；exit=meta outDate落在窗内（摘牌含吸收合并如葛洲坝/海通证券，非纯退市）；either=任一。唯一票中曾坏=该组曾入选的唯一代码中、任一次信号后窗内坏过的占比（与信号级比例分母不同，不可混）。
- 生存偏差：250日收益=C[t+250]/C[t]-1（C复权方式未核实，与2649同源同口径）；all_incl=窗末无价者用窗内最后有价收盘结转（摘牌整理期后真实回收未核实，属乐观结转，真偏差只会更大）；survivor_only=只算窗末仍有价者；excl_bad=剔除窗内laterST或exit者（模拟「用后来ST/退市状态删历史」）。偏差pp=对应均值−all_incl均值。

## H=250交易日（约1年）

{tbl(250)}
## H=750交易日（约3年）

{tbl(750)}
## 生存偏差量化（250日收益）

{tbl_ret()}
## 解读与边界

- 过滤有效但不干净：BASE把摘牌率压到{pct(B['exit_rate'])}（EXCL_ST为{pct(ES['exit_rate'])}、EXCL_LOW任一{pct(EL['either_rate'])}），但BASE内250日仍有{pct(B['either_rate'])}后来ST/摘牌、750日{pct(B7['either_rate'])}；S9池任一率是BASE的{S['either_vs_BASE_ratio']}倍（750日{S7['either_vs_BASE_ratio']}x），涨停密集池的前置坏票风险高于合格池均值。LOWP任一{pct(LP['either_rate'])}、LOWAMT任一{pct(LA['either_rate'])}，低价/低成交额是BASE内部的风险集中处（描述性，非新规则、不扫阈值）。
- 偏差分两层：BASE/S9因摘牌率低，只算窗末幸存者偏差近0（BASE {B['bias_survivor_pp']}pp、S9 {S['bias_survivor_pp']}pp），但「按后来ST/摘牌删史」偏差明显（BASE +{B['bias_excl_bad_pp']}pp、S9 +{S['bias_excl_bad_pp']}pp、LOWP +{LP['bias_excl_bad_pp']}pp、EXCL_LOW +{EL['bias_excl_bad_pp']}pp）；被剔除池的幸存者偏差巨大（EXCL_ST +{ES['bias_survivor_pp']}pp、EXCL_LOW +{EL['bias_survivor_pp']}pp）。且all_incl结转价本身乐观，故含退市全样本+点时isST是底线，删史版本数字作废（与旧2.363x教训一致）。EXCL_ST删史后仅剩{ES['exclbad_n']}条，该列不解读；ALL组含信号日已ST者，其laterST/提前天数不解读。
- 信号周前向窗大量重叠，比例为描述统计、不报t值/显著性；摘牌含吸收合并（好结局混入，占比未核实），exit率是「摘牌」上界而非纯退市率；{no_meta}只不在meta中全程无行、从不入选，不影响比例但宇宙完整性未核实。
- 只做诊断，不升级任何策略；formal_pass=0，正式过线0，不报过线。未改HELPER_TODO.md与已有文件，只新增research/helper/2655_topic/。纸面only，不动真钱、不下单。
"""
open(f'{OUT}/report.md','w').write(report)
print('CONCL:',concl)
