# 1816 gate两口径年份重合条件: 转录复算,无新回测/无参数搜索
# 出处: 1811 report (B)逐年被挡超额/两口径, (A)关门日推得/gate现金日/等权年log
#       1796 report (B)候选枯竭会计项, (C2)信号日开/关/篮子超额均值中位/等权前瞻/误关占比, 漏斗枯竭49日
#       1801 report (C)gate开占比/持仓占比/入场, 1806前5正月候选池中位(仅月层)
# 数字硬编码自上述报告并注明; 推不出的逐年量标N/A未核实
import math
# year, blocked_excess, open_excess, cash_vs_ew_fwd, cash_vs_basket_fwd, closed_sig, open_sig,
# gate_open_share, closed_days_inferred, gate_cash_days, ew_year_log,枯竭会计项, ew_fwd_closed,
# blocked_excess_median, misclose_share, misclose_excess_mean, hold_share_gate, entries_gate
Y=[
 (2021,0.0203,-0.0029,-0.0130,-0.0334,42,122,0.6914,75,61,0.2261,0.0060,0.0130,0.0222,0.5714,0.0613,0.5967,15),
 (2022,0.0151,0.0058,-0.0103,-0.0254,81,131,0.5785,102,56,-0.0572,0.0000,0.0103,0.0119,0.6543,0.0363,0.7645,18),
 (2023,0.0106,0.0089,0.0036,-0.0070,111,109,0.4669,129,81,0.0274,0.0121,-0.0036,0.0065,0.6216,0.0300,0.6612,16),
 (2024,0.0001,0.0022,0.0118,0.0117,103,105,0.4917,123,79,0.0165,-0.0110,-0.0118,0.0046,0.5631,0.0311,0.6446,16),
 (2025,0.0058,0.0128,-0.0145,-0.0203,58,175,0.7325,65,33,0.2669,0.0000,0.0145,-0.0023,0.4828,0.0440,0.8642,21),
 (2026,0.0008,0.0121,0.0175,0.0167,80,94,0.4521,120,91,-0.1699,0.0364,-0.0175,-0.0009,0.4875,0.0471,0.5662,12),
]
print("1816 gate两口径年份重合条件 (转录复算, 只描述不调gate不报过线)")
print("恒等式: 现金vs篮子 = 现金vs等权 - 被挡超额; 两口径差 = 被挡超额")
rows=[]
for r in Y:
    (y,exc,oexc,cve,cvb,cs,os_,gopen,cd,cash,ewy,ku,ewf,excmed,mis,mise,hold,ent)=r
    total=round(cd/(1-gopen))  # 由1811关门日推得与1801开占比反推, 六年和应=1431
    sig=cs+os_; nonsig=total-sig
    basket_gross=ewf+exc
    ident=cve-exc
    rows.append(dict(y=y,exc=exc,oexc=oexc,cve=cve,cvb=cvb,cs=cs,os=os_,gopen=gopen,cd=cd,cash=cash,ewy=ewy,ku=ku,ewf=ewf,excmed=excmed,mis=mis,mise=mise,hold=hold,ent=ent,total=total,sig=sig,nonsig=nonsig,basket=basket_gross,ident=ident))
    print(f"{y}: 被挡超额={exc:+.4f} 开日超额={oexc:+.4f} 关-开={exc-oexc:+.4f} 现金vs等权={cve:+.4f} 现金vs篮子={cvb:+.4f} "
          f"恒等式复算={ident:+.4f} 差(舍入)={cvb-ident:+.4f} |差|/|vs等权|={abs(exc)/abs(cve)*100:.2f}% 同号={ (cve>0)==(cvb>0)}")
print(f"CHECK total_days sum={sum(r['total'] for r in rows)} (1811:1431) closed_sig sum={sum(r['cs'] for r in rows)} (475) open_sig sum={sum(r['os'] for r in rows)} (736) gate_cash sum={sum(r['cash'] for r in rows)} (401)")
print("\n逐年构成: 总日数(反推) 信号日 信号覆盖 非信号日(候选枯竭日代理) 关门信号占比 gate开占比 关门日 gate现金日 现金/关门日 持仓占比 入场 枯竭会计项")
for r in rows:
    print(f"{r['y']}: total={r['total']} sig={r['sig']} sig_cover={r['sig']/r['total']:.4f} nonsig={r['nonsig']} nonsig_share={r['nonsig']/r['total']:.4f} "
          f"closed_sig_share={r['cs']/r['sig']:.4f} gate_open={r['gopen']:.4f} closed_days={r['cd']} gate_cash={r['cash']} cash/closed={r['cash']/r['cd']:.4f} "
          f"hold={r['hold']:.4f} entries={r['ent']} ku={r['ku']:+.4f}")
print(f"枯竭会计项六年和={sum(r['ku'] for r in rows):+.4f} (1796全段+0.0435) 枯竭现金日全段49日(1796漏斗) 逐年枯竭现金日=N/A未核实 逐年候选池只数中位=N/A未核实(仅1806前5月0-3只,全段篮子规模中位开5/关3,1796)")
print("\n被挡超额排序(小->大): "+" < ".join(f"{r['y']}({r['exc']:+.4f})" for r in sorted(rows,key=lambda x:x['exc'])))
print("gate开占比排序(小->大): "+" < ".join(f"{r['y']}({r['gopen']:.4f})" for r in sorted(rows,key=lambda x:x['gopen'])))
print("信号覆盖排序(小->大): "+" < ".join(f"{r['y']}({r['sig']/r['total']:.4f})" for r in sorted(rows,key=lambda x:x['sig']/x['total'])))
print("\n关门日等权前瞻/篮子毛收益(=等权前瞻+被挡超额)/被挡超额中位/误关占比/误关超额均值:")
for r in rows:
    print(f"{r['y']}: ew_fwd_closed={r['ewf']:+.4f} basket_gross={r['basket']:+.4f} exc_mean={r['exc']:+.4f} exc_median={r['excmed']:+.4f} mean-median={r['exc']-r['excmed']:+.4f} misclose_share={r['mis']:.4f} misclose_exc={r['mise']:+.4f} ew_year_log={r['ewy']:+.4f}")
def pearson(xs,ys):
    mx=sum(xs)/len(xs); my=sum(ys)/len(ys)
    return sum((x-mx)*(y-my) for x,y in zip(xs,ys))/math.sqrt(sum((x-mx)**2 for x in xs)*sum((y-my)**2 for y in ys))
def ranks(xs):
    s=sorted(range(len(xs)),key=lambda i:xs[i]); rk=[0]*len(xs)
    for pos,i in enumerate(s): rk[i]=pos+1
    return rk
def spearman(xs,ys): return pearson(ranks(xs),ranks(ys))
exc=[r['exc'] for r in rows]
for name,key in [("gate开占比",lambda r:r['gopen']),("信号覆盖",lambda r:r['sig']/r['total']),("关门信号占比",lambda r:r['cs']/r['sig']),
                 ("关门日等权前瞻",lambda r:r['ewf']),("篮子毛收益",lambda r:r['basket']),("枯竭会计项",lambda r:r['ku']),
                 ("gate现金/关门日",lambda r:r['cash']/r['cd']),("等权年log",lambda r:r['ewy'])]:
    xs=[key(r) for r in rows]
    print(f"corr 被挡超额 vs {name}: pearson={pearson(exc,xs):+.4f} spearman={spearman(exc,xs):+.4f} (n=6年,只描述无显著性宣称)")
coin=[r for r in rows if r['y'] in (2024,2026)]; other=[r for r in rows if r['y'] not in (2024,2026)]
for nm,grp in [("重合年2024+2026",coin),("其余4年",other)]:
    print(f"{nm}: 被挡超额均值={sum(r['exc'] for r in grp)/len(grp):+.4f} gate开占比均值={sum(r['gopen'] for r in grp)/len(grp):.4f} "
          f"信号覆盖均值={sum(r['sig']/r['total'] for r in grp)/len(grp):.4f} 非信号占比均值={sum(r['nonsig']/r['total'] for r in grp)/len(grp):.4f} "
          f"关门等权前瞻均值={sum(r['ewf'] for r in grp)/len(grp):+.4f} 篮子毛均值={sum(r['basket'] for r in grp)/len(grp):+.4f} "
          f"枯竭会计项均值={sum(r['ku'] for r in grp)/len(grp):+.4f} 现金/关门均值={sum(r['cash']/r['cd'] for r in grp)/len(grp):.4f} 关门信号加权={sum(r['cs'] for r in grp)}")
print("重合判定(描述性,非阈值规则): 两口径差=被挡超额, 2024 +0.0001 / 2026 +0.0008 为六年最小两值, 次小2025 +0.0058 为其7.25-58倍")
print(f"次小/重合年倍数: 2025/2026={0.0058/0.0008:.2f} 2025/2024={0.0058/0.0001:.2f}")
print("反例核对: 2023 gate开占比0.4669低于2024的0.4917但被挡超额+0.0106不重合; 2021信号覆盖0.6749最低(最枯竭)但被挡超额+0.0203最大; 2025关-开=-0.0070为负但被挡超额+0.0058不重合")
print("结论: 重合的代数条件恒为被挡超额≈0; 经验构成=关门日等权前瞻深负(-0.0118/-0.0175,六年最深两值)+篮子毛收益同负(-0.0117/-0.0167,六年仅有两负值), gate开占比低与候选枯竭既非充分(2023/2021反例)亦无共同符号(枯竭会计项2024 -0.0110 vs 2026 +0.0364), 只描述不调gate不报过线")
