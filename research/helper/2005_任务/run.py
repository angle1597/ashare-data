#!/usr/bin/env python3
"""2005 退市股处理审计: cache_full5_v2 + bs_aligned_v2
识别: 末段长期无价(最后有价日距样本末 >60 交易日) / 价格归零 / 消失; 抽20只核对。
可复跑: python3 ~/workspace/goals/goal-4/hidden_files/helper-loop/stage2005/run.py
"""
import numpy as np, os
P1=os.path.expanduser("~/workspace/18w-work/data/cache_full5_v2.npz")
P2=os.path.expanduser("~/workspace/18w-work/bs_aligned_v2.npz")
z=np.load(P1,allow_pickle=True); b=np.load(P2,allow_pickle=True)
C,O,V=z['C'],z['O'],z['V']; days=[str(d) for d in z['days']]; syms=[str(s) for s in z['syms']]
isST=b['isST']; amt=b['amt']
T,N=C.shape
print(f"shape T={T} N={N} days {days[0]}..{days[-1]} syms {syms[0]}..{syms[-1]}")
print(f"bs days match={list(b['days'].astype(str))==days} syms match={list(b['syms'].astype(str))==syms}")
valid=np.isfinite(C)&(C>0)
zero=np.isfinite(C)&(C==0)
print(f"valid cells={valid.sum()}/{T*N} ({valid.mean():.4f}) zero-price cells={zero.sum()} nan cells={np.isnan(C).sum()}")
print(f"negative cells={(C<0).sum()}  close_bs vs C max abs diff (both finite)={np.nanmax(np.abs(b['close_bs'].astype(float)-C)):.6g}")

last_idx=np.full(N,-1); first_idx=np.full(N,-1)
for j in range(N):
    idx=np.where(valid[:,j])[0]
    if len(idx): first_idx[j],last_idx[j]=idx[0],idx[-1]
never=(last_idx<0)
print(f"never-valid stocks={never.sum()} {[syms[j] for j in np.where(never)[0][:20]]}")
tail_gap=T-1-last_idx  # 交易日数, 最后有价后无价长度
for thr in [1,5,20,60,120,250]:
    print(f"tail_gap>{thr}: {((tail_gap>thr)&~never).sum()}")
cand=np.where((tail_gap>60)&~never)[0]
print(f"\n退市候选(tail_gap>60)={len(cand)} 占宇宙 {len(cand)/N:.4%}")
# 候选最后价/ isST / 末段形态
if len(cand):
    lp=np.array([C[last_idx[j],j] for j in cand])
    print(f"候选最后价: min={lp.min():.3f} p25={np.percentile(lp,25):.3f} med={np.median(lp):.3f} p75={np.percentile(lp,75):.3f} max={lp.max():.3f} <1元={(lp<1).sum()} <3元={(lp<3).sum()}")
    print(f"候选最后有价日 isST=True: {sum(bool(isST[last_idx[j],j]) for j in cand)}/{len(cand)}")
    yrs={}
    for j in cand: yrs[days[last_idx[j]][:4]]=yrs.get(days[last_idx[j]][:4],0)+1
    print("候选最后有价年份分布:",dict(sorted(yrs.items())))

# 抽20只: 按最后有价日排序后等距抽样(确定性, 覆盖全时段)
order=cand[np.argsort(last_idx[cand])]
if len(order)>=20:
    pick=order[np.linspace(0,len(order)-1,20).round().astype(int)]
else:
    pick=order
print(f"\n=== 抽样 {len(pick)} 只(按最后有价日等距) ===")
print("code | first | last_valid | last_close | tail_gap_td | after: nan/zero/ffill/other | isST_last | amt_last | vol_last")
rows=[]
for j in pick:
    li=last_idx[j]; after=C[li+1:,j]
    n_nan=int(np.isnan(after).sum()); n_zero=int((after==0).sum())
    n_ffill=int((after==C[li,j]).sum()); n_other=len(after)-n_nan-n_zero-n_ffill
    rows.append((syms[j],days[first_idx[j]],days[li],float(C[li,j]),int(tail_gap[j]),n_nan,n_zero,n_ffill,n_other,bool(isST[li,j])))
    print(f"{syms[j]} | {days[first_idx[j]]} | {days[li]} | {C[li,j]:.3f} | {tail_gap[j]} | {n_nan}/{n_zero}/{n_ffill}/{n_other} | {bool(isST[li,j])} | {amt[li,j]:.4g} | {V[li,j]:.4g}")

# 全候选 after 处理汇总
tot_nan=tot_zero=tot_ffill=tot_other=0
for j in cand:
    after=C[last_idx[j]+1:,j]
    tot_nan+=int(np.isnan(after).sum()); tot_zero+=int((after==0).sum())
    tot_ffill+=int((after==C[last_idx[j],j]).sum())
    tot_other+=len(after)-int(np.isnan(after).sum())-int((after==0).sum())-int((after==C[last_idx[j],j]).sum())
print(f"\n全候选尾段单元格: nan={tot_nan} zero={tot_zero} ffill={tot_ffill} other={tot_other}")

# 内部长停牌(非尾段): 有效区间内最长连续NaN
long_internal=0; examples=[]
for j in range(N):
    if never[j]: continue
    seg=~valid[first_idx[j]:last_idx[j]+1,j]
    if seg.any():
        # longest run
        d=np.diff(np.concatenate(([0],seg.view(np.int8),[0])))
        starts=np.where(d==1)[0]; ends=np.where(d==-1)[0]
        mx=int((ends-starts).max()) if len(starts) else 0
        if mx>60: long_internal+=1; examples.append((syms[j],mx))
print(f"内部(首末有价间)连续无价>60td 的股票={long_internal} 例:{examples[:10]}")

# 影响估算: 若退市归零未计(NaN被剔除/冻结), 乐观偏差量级
# (a) 期初等权买入持有(每只1单位, 冻结=按最后价计 vs 归零=0): 偏差份额上界≈候选占比(以成本计, 未核实真实退市回收)
print(f"\n=== 影响估算(量级, 非精确终值) ===")
print(f"(a) 等权买入持有: 候选{len(cand)}/{N}={len(cand)/N:.4%} 若全归零且按成本冻结计, 终值高估上界≈该占比量级(实际取决于入场价/最后价比, 未核实)")
# (b) 日再平衡等权: 每只退市当日 -100% 作用于 1/N_active 权重
active=valid.sum(axis=1)
factor=1.0
for j in cand:
    t=last_idx[j]+1
    if t<T and active[t]>0: factor*=(1-1.0/active[t])
print(f"(b) 日再平衡等权(活跃数~{int(np.median(active))}): {len(cand)}次归零事件累计因子={factor:.4f}, 即漏计归零使终值高估约 {(1/factor-1)*100:.2f}% (全样本期, 假设每只全损; 真实退市常有整理期下跌已含在最后价前, 增量损失<100%, 故为上界)")
# (c) 单票全仓策略: 命中退市=该笔-100%(vs冻结0%), 期望拖累=命中概率
print(f"(c) 单票全仓: 任一时点随机持仓命中候选概率≈{len(cand)/N:.4%}(全期累计口径); 若策略偏好低价/ST/冷门, 命中率显著更高(未核实, 需按策略持仓核对); 命中一次且未计归零=该笔收益高估100pp量级")
# 低价子集
low=np.where(valid[-1]&(C[-1]<3))[0]
print(f"样本末仍有价且<3元: {len(low)} 只 (潜在退市风险池, 仅提示)")
print("\n注: 候选=数据形态识别(末段无价), 非交易所退市名单核对; 含长期停牌后未复牌/吸收合并等, 真实退市身份未核实。")

# 附带核查
cb=b['close_bs'].astype(float); d=np.abs(cb-C); t,j=np.unravel_index(np.nanargmax(d),d.shape)
rel=d/np.maximum(C,1e-9)
print(f"\n附带: close_bs vs C 最大差 {days[t]} {syms[j]} C={C[t,j]:.3f} close_bs={cb[t,j]:.3f}; 相对差>1%单元格={int((rel>0.01).sum())} (疑 C为复权价/close_bs为原始价, 未核实口径说明)")
rets=np.array([C[last_idx[j],j]/C[np.where(valid[:,j])[0][-21],j]-1 for j in cand if valid[:,j].sum()>20])
print(f"候选最后20td收益: n={len(rets)} med={np.median(rets):.3f} p25={np.percentile(rets,25):.3f} p75={np.percentile(rets,75):.3f}")
print(f"候选最后有价日 amt=NaN: {sum(1 for j in cand if not np.isfinite(amt[last_idx[j],j]))}/{len(cand)} (bs侧字段缺失, isST同日仅{sum(bool(isST[last_idx[j],j]) for j in cand)}只为True, ST标记对退市股疑不完整, 未核实)")
