import hashlib, json, os
from collections import Counter
import numpy as np

W='/home/hatch/workspace/18w-work'; DATA=W+'/data'
OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA 2 files OK (bs_aligned_v2.npz at 18w-work/, not data/)')

d=np.load(f'{DATA}/cache_full5_v2.npz'); b=np.load(f'{W}/bs_aligned_v2.npz')
O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=np.array([str(x)[:10] for x in d['days']]); syms=np.array([str(s) for s in d['syms']])
close_bs=b['close_bs'].astype(float); amt=b['amt'].astype(float); isST=b['isST'].astype(bool)
bdays=np.array([str(x)[:10] for x in b['days']]); bsyms=np.array([str(s) for s in b['syms']])
T,N=C.shape
print(f'panel T={T} N={N} {days[0]}..{days[-1]}')

# --- days / syms ---
dup_days=[x for x,c in Counter(days).items() if c>1]
dup_syms=[x for x,c in Counter(syms).items() if c>1]
mono_viol=int(np.sum(days[1:]<=days[:-1]))
# weekday gaps between consecutive panel days (calendar check only; holidays unknown)
dt=np.array(days,dtype='datetime64[D]'); gaps=(dt[1:]-dt[:-1]).astype(int)
gap_dist={int(k):int(v) for k,v in zip(*np.unique(gaps,return_counts=True))}
long_gaps=[(str(days[i]),str(days[i+1]),int(gaps[i])) for i in np.where(gaps>7)[0]]
align=dict(days_equal=bool(np.array_equal(days,bdays)),syms_equal=bool(np.array_equal(syms,bsyms)),
           shape_bs=list(close_bs.shape))
print('days dup',len(dup_days),'mono_viol',mono_viol,'gap_dist',gap_dist,'long_gaps>7d',long_gaps)
print('syms dup',len(dup_syms),'align',align)

valid=np.isfinite(C)&(C>0)
# --- per-stock missing within own first..last valid span ---
first=np.where(valid.any(0),np.argmax(valid,0),-1)
last=np.where(valid.any(0),T-1-np.argmax(valid[::-1],0),-1)
span=np.where(first>=0,last-first+1,0)
nvalid=valid.sum(0); miss_in_span=span-nvalid; miss_total=T-nvalid
def dist(a):
    q=[0,10,25,50,75,90,95,99,100]
    return {f'p{x}':float(np.percentile(a,x)) for x in q}|{'mean':float(a.mean()),'max':int(a.max())}
miss_dist=dist(miss_in_span); total_dist=dist(miss_total)
frac_miss=np.where(span>0,miss_in_span/np.maximum(span,1),0)
buckets={'0':int(np.sum(miss_in_span==0)),'1-5':int(np.sum((miss_in_span>=1)&(miss_in_span<=5))),
 '6-20':int(np.sum((miss_in_span>=6)&(miss_in_span<=20))),'21-60':int(np.sum((miss_in_span>=21)&(miss_in_span<=60))),
 '61-250':int(np.sum((miss_in_span>=61)&(miss_in_span<=250))),'>250':int(np.sum(miss_in_span>250))}
worst_idx=np.argsort(-miss_in_span)[:20]
worst=[dict(sym=str(syms[j]),miss_in_span=int(miss_in_span[j]),span=int(span[j]),
            frac=round(float(frac_miss[j]),4),first=str(days[first[j]]) if first[j]>=0 else None,
            last=str(days[last[j]]) if last[j]>=0 else None) for j in worst_idx]
never=int(np.sum(nvalid==0))
# missing cells by year (within-span only approx: total invalid by year)
years=np.array([x[:4] for x in days])
miss_by_year={y:dict(invalid_cells=int((~valid[years==y]).sum()),cells=int(valid[years==y].size),
                     frac=round(float((~valid[years==y]).mean()),4)) for y in sorted(set(years))}
print('never_valid',never,'miss_in_span dist',miss_dist,'buckets',buckets)
print('worst missing',worst[:5])

# --- jumps |ret|>25% consecutive panel rows, both valid ---
ret=np.full((T-1,N),np.nan); m=valid[1:]&valid[:-1]
ret[m]=C[1:][m]/C[:-1][m]-1
jump=np.abs(ret)>0.25
n_jump=int(jump.sum()); stocks_jump=int(np.sum(jump.any(0)))
per_stock=jump.sum(0)
top_count_idx=np.argsort(-per_stock)[:20]
top_count=[dict(sym=str(syms[j]),n_jumps=int(per_stock[j]),
                max_abs_ret=round(float(np.nanmax(np.abs(ret[:,j]))),4) if np.isfinite(ret[:,j]).any() else None)
           for j in top_count_idx if per_stock[j]>0]
ti,si=np.where(jump)
order=np.argsort(-np.abs(ret[ti,si]))[:30]
top_events=[dict(sym=str(syms[si[k]]),date=str(days[ti[k]+1]),prev_date=str(days[ti[k]]),
                 ret=round(float(ret[ti[k],si[k]]),4),prev_close=float(C[ti[k],si[k]]),close=float(C[ti[k]+1,si[k]]),
                 vol=float(V[ti[k]+1,si[k]]),isST=bool(isST[ti[k]+1,si[k]])) for k in order]
# context thresholds + sign split + by year
thr={f'>{x:.0%}':dict(events=int((np.abs(ret)>x).sum()),stocks=int(np.sum((np.abs(ret)>x).any(0))))
     for x in (0.105,0.15,0.20,0.25,0.50,1.0)}
sign=dict(up=int((ret>0.25).sum()),down=int((ret<-0.25).sum()))
jump_by_year={y:int(jump[years[1:]==y].sum()) for y in sorted(set(years[1:]))}
# jump-day volume zero? (suspicious stale/复权) and close_bs agreement on jump days
jump_vol0=int(np.sum(jump&(V[1:]<=0))) if np.isfinite(V[1:]).any() else None
print(f'jumps>25% events={n_jump} stocks={stocks_jump} sign={sign} thr={thr}')
print('top_count',top_count[:5]); print('top_events',top_events[:5])

# --- close_bs missing & mismatch ---
bs_valid=np.isfinite(close_bs)&(close_bs>0)
bs_miss=int((~bs_valid).sum()); bs_frac=float((~bs_valid).mean())
both=valid&bs_valid; c_only=valid&~bs_valid; bs_only=~valid&bs_valid
rel=np.abs(close_bs[both]/C[both]-1)
bs_per_stock_miss=(~bs_valid).sum(0)
bs_worst_idx=np.argsort(-bs_per_stock_miss)[:10]
bs_worst=[dict(sym=str(syms[j]),bs_missing=int(bs_per_stock_miss[j]),
               c_valid=int(nvalid[j])) for j in bs_worst_idx]
bs_by_year={y:round(float((~bs_valid[years==y]).mean()),4) for y in sorted(set(years))}
print(f'close_bs missing {bs_miss} ({bs_frac:.2%}) c_only={int(c_only.sum())} bs_only={int(bs_only.sum())}')
print('bs vs C rel diff pct', {f'p{x}':float(np.percentile(rel,x)) for x in (50,90,99,99.9,100)})

# --- OHLC sanity ---
ohlc_valid=np.isfinite(O)&np.isfinite(H)&np.isfinite(L)&(O>0)&(H>0)&(L>0)&valid
hl_bad=int(np.sum(ohlc_valid&(H<L-1e-9)))
c_out=int(np.sum(ohlc_valid&((C>H*1.0001)|(C<L*0.9999))))
o_out=int(np.sum(ohlc_valid&((O>H*1.0001)|(O<L*0.9999))))
vol_neg=int(np.sum(np.isfinite(V)&(V<0))); vol0_valid=int(np.sum(valid&(V==0)))
amt_miss=int(np.sum(~np.isfinite(amt)))
print(f'OHLC H<L {hl_bad} C_out {c_out} O_out {o_out} vol<0 {vol_neg} vol0&Cvalid {vol0_valid} amt_nan {amt_miss}')

res=dict(task='2807 数据完整性审计',formal_pass=0,
 panel=dict(T=T,N=N,start=str(days[0]),end=str(days[-1]),
   sha_cache='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605',
   sha_bs='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf',
   bs_path='18w-work/bs_aligned_v2.npz'),
 days=dict(dup=dup_days,mono_violations=mono_viol,gap_days_dist=gap_dist,long_gaps_gt7=long_gaps),
 syms=dict(dup=dup_syms),align=align,
 missing=dict(never_valid=never,in_span_dist=miss_dist,total_dist=total_dist,buckets=buckets,
   worst20=worst,by_year=miss_by_year,
   stocks_any_miss_in_span=int(np.sum(miss_in_span>0)),
   cells_miss_in_span=int(miss_in_span.sum())),
 jumps=dict(threshold=0.25,events=n_jump,stocks=stocks_jump,sign=sign,by_year=jump_by_year,
   thresholds=thr,top_by_count=top_count,top_events=top_events,jump_day_vol_le0=jump_vol0),
 close_bs=dict(missing=bs_miss,missing_frac=round(bs_frac,6),c_valid_bs_missing=int(c_only.sum()),
   bs_valid_c_missing=int(bs_only.sum()),rel_diff_vs_C={f'p{x}':float(np.percentile(rel,x)) for x in (50,90,99,99.9,100)},
   missing_frac_by_year=bs_by_year,worst10=bs_worst,
   stocks_any_bs_missing=int(np.sum(bs_per_stock_miss>0))),
 ohlc=dict(H_lt_L=hl_bad,C_outside_HL=c_out,O_outside_HL=o_out,vol_negative=vol_neg,
   vol0_but_C_valid=vol0_valid,amt_nan=amt_miss))
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,ensure_ascii=False,indent=1)

concl=(f"days无重复且严格递增({T}日/{N}股,{days[0]}~{days[-1]})" if not dup_days and mono_viol==0 else "days存在重复/乱序")+\
 f"；|日收益|>25%跳变{n_jump}次/{stocks_jump}股(上{sign['up']}/下{sign['down']})；"\
 f"股内跨度缺失中位{miss_dist['p50']:.0f}日、{buckets['0']}股零缺失、最差{worst[0]['sym']}缺{worst[0]['miss_in_span']}日；"\
 f"close_bs缺失{bs_frac:.2%}、C有效而bs缺{int(c_only.sum())}格；formal_pass=0(审计项,非策略)。"
lines=[concl,'']
lines.append(f"跳变Top(按次数): "+', '.join(f"{x['sym']}×{x['n_jumps']}" for x in top_count[:10]))
lines.append(f"缺失Top: "+', '.join(f"{x['sym']}缺{x['miss_in_span']}/{x['span']}" for x in worst[:10]))
lines.append(f"close_bs缺失Top: "+', '.join(f"{x['sym']}缺{x['bs_missing']}" for x in bs_worst[:5]))
lines.append(f"OHLC异常 H<L={hl_bad} C越界={c_out} O越界={o_out} 量=0但C有效={vol0_valid}")
open(f'{OUT}/output.txt','w').write('\n'.join(lines)+'\n')

md=[f"# 2807 数据完整性审计\n",
 f"面板 cache_full5_v2.npz + bs_aligned_v2.npz（位于 18w-work/，SHA 已核对 2786 run.py 两值）。T={T}，N={N}，{days[0]}~{days[-1]}。formal_pass=0（审计项，非策略过线）。\n",
 f"## 结论\n{concl}\n",
 "## days / syms / 对齐",
 f"- days 重复：{len(dup_days)}；单调违规（后≤前）：{mono_viol}；syms 重复：{len(dup_syms)}。",
 f"- 相邻 panel 日间隔分布（自然日）：{gap_dist}；>7 天长间隔：{long_gaps}（春节等长假，未核实逐个假期）。",
 f"- bs 与 cache 的 days/syms 完全一致：{align}。\n",
 "## 缺失交易日（C 非有限或≤0）",
 f"- 从未有效股：{never}；股内首末有效跨度内有缺失的股：{int(np.sum(miss_in_span>0))}/{N}，缺失格合计 {int(miss_in_span.sum())}。",
 f"- 跨度内缺失分布：{miss_dist}；分桶 {buckets}。",
 f"- 全期缺失分布（含上市前/退市后）：{total_dist}。",
 "- 按年无效格占比：" + ', '.join(f"{y}:{v['frac']:.2%}" for y,v in miss_by_year.items()) + "（含未上市股，非纯停牌）。",
 "\n| 股 | 跨度内缺失 | 跨度 | 占比 | 首 | 末 |\n|---|---|---|---|---|",
 *[f"| {x['sym']} | {x['miss_in_span']} | {x['span']} | {x['frac']:.1%} | {x['first']} | {x['last']} |" for x in worst],
 "\n注：跨度内缺失多为停牌；面板无停牌标记字段，未核实逐股原因。回测若按 panel 行推进且对 NaN 前向填充，停牌期会被当作可交易/零收益，需以有效性掩码拦截。\n",
 "## 价格跳变 |日收益|>25%（相邻 panel 日、C 均有效）",
 f"- 事件 {n_jump} 次，涉及 {stocks_jump} 股；上跳 {sign['up']} / 下跳 {sign['down']}；跳变日 V≤0：{jump_vol0} 次。",
 f"- 阈值谱（事件/股）：{thr}。",
 f"- 按年：{jump_by_year}。",
 "\n| 股 | 跳变次数 | 最大|收益| |\n|---|---|---|",
 *[f"| {x['sym']} | {x['n_jumps']} | {x['max_abs_ret']:.1%} |" for x in top_count],
 "\n| 股 | 日期 | 收益 | 前收 | 收 | 量 | ST |\n|---|---|---|---|---|---|---|",
 *[f"| {x['sym']} | {x['date']} | {x['ret']:+.1%} | {x['prev_close']:.3f} | {x['close']:.3f} | {x['vol']:.0f} | {x['isST']} |" for x in top_events],
 "\n注：主板涨跌停 ±10%（ST ±5%），相邻日 >25% 不可能是正常连续交易，候选原因：新股上市初期无涨跌停（如 sh603273 连续两日 +81%/+51% 形态）、复权因子跳变未平滑、停牌复牌首日（但相邻行 C 均有效）、数据拼接错误。逐事件原因未核实；这些格若进入收益计算会制造单日 ±25%~数倍的虚假收益，必须在回测层对 |ret|>25%（乃至 >11%）做截断/剔除并计数打印。\n",
 "## close_bs 缺失",
 f"- 缺失 {bs_miss} 格（{bs_frac:.2%}）；C 有效而 close_bs 缺：{int(c_only.sum())} 格；close_bs 有效而 C 缺：{int(bs_only.sum())} 格；有任一缺失的股 {int(np.sum(bs_per_stock_miss>0))}/{N}。",
 f"- 按年缺失占比：{bs_by_year}。",
 f"- 两者均有效时 |close_bs/C−1| 分位：{res['close_bs']['rel_diff_vs_C']}（口径差异：close_bs 为未复权收盘、C 为复权价时该比值即复权因子偏离，未核实口径定义）。",
 "\n| 股 | close_bs缺失 | C有效日 |\n|---|---|---|",
 *[f"| {x['sym']} | {x['bs_missing']} | {x['c_valid']} |" for x in bs_worst],
 "\n影响：用 close_bs 定价/算市值（如 CAP_new）的策略在 C 有效而 bs 缺的格上会静默丢股或 NaN 传播，需显式计数。\n",
 "## OHLC / 量 sanity",
 f"- H<L：{hl_bad}；C 越出 [L,H]（0.01%容差）：{c_out}；O 越出：{o_out}；V<0：{vol_neg}；V=0 但 C 有效：{vol0_valid}；amt NaN：{amt_miss}。\n",
 "## 影响汇总",
 f"1. 日历层干净（无重复/乱序、两文件对齐），可直接按行推进。",
 f"2. 跳变 {n_jump} 次/{stocks_jump} 股是主要污染源：不拦截会虚增尾部收益与命中率，凡用日收益的回测须加 |ret| 上限过滤并报告剔除数。",
 f"3. 跨度内缺失 {int(miss_in_span.sum())} 格（{int(np.sum(miss_in_span>0))} 股）：停牌期不可交易，T+1 执行须查有效性掩码。",
 f"4. close_bs 缺失 {bs_frac:.2%} 与 C 不完全重合（差 {int(c_only.sum())+int(bs_only.sum())} 格）：混用两价源时须对齐掩码。"]
open(f'{OUT}/report.md','w').write('\n'.join(md)+'\n')
print(concl); print('written report.md output.txt results.json')
