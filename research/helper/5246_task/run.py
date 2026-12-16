#!/usr/bin/env python3
"""5246 548/632终值比构成审计(续5241). 只审计, formal_pass=0.
沿5241/5236/5231输入(四舍五入4位记录值,不重跑引擎): 同窗2021-01-04~2026-11-30
1431交易日; 等权净0.25/0.5/1%档1.3227/1.2836/1.2087; 篮子中位548 2.0577/1.9259/1.6865,
632 1.6237/1.5274/1.3511; 持仓日145/130,闲置1286/1301(本项仅背景).
终值比 R=B/E, 对数两端分解(精确恒等式):
  lnR = lnB - lnE   (篮子端 lnB>0 推高; 等权端 -lnE<0 拖低, 因两端终值均>1)
  份额 lnB/lnR (>100%) 与 -lnE/lnR (<0) 和=100%; 份额>100/负不是错误,是两端同向涨的必然.
反事实: E=1 => R=B; B=1 => R=1/E<1; R=1临界: E须升至B(相对+R-1)或B须降至E(相对-(1-1/R)).
档间差: dlnR=dlnB-dlnE (费率升两端同降,篮子降更多故R压缩,等权降为正向抵消项).
跨池同档: E同值 => dlnR=dlnB, 100%篮子端,等权端0.
弹性: dlnR/dlnB=+1, dlnR/dlnE=-1 对称; 水平上 B+1%=>R+1.00%, E+1%=>R-0.9901% 略不对称.
非alpha声明保留: R含暴露/时点/换手基数/单股vs分散差,两端分解不改变此点;
尤其篮子端lnB含闲置现金(约九成天数不暴露)与单股顺序,等权端lnE为全窗分散暴露,两端不可比作alpha."""
import math
ND,YR=1431,252; YEARS=ND/YR
COSTS=(0.0025,0.005,0.01)
EW={0.0025:1.3227,0.005:1.2836,0.01:1.2087}
POOLS={"548":dict(basket={0.0025:2.0577,0.005:1.9259,0.01:1.6865},inv=145,nev=153,ntr=29),
       "632":dict(basket={0.0025:1.6237,0.005:1.5274,0.01:1.3511},inv=130,nev=35,ntr=26)}
ANCHOR_R={"548":(1.5557,1.5004,1.3953),"632":(1.2276,1.1899,1.1178)}  # 5241
ANCHOR_LNR={"548":(0.4419,0.4057,0.3331),"632":(0.2050,0.1739,0.1114)}
print(f"WINDOW 2021-01-04..2026-11-30 days={ND} years={YEARS:.4f} | R=B/E, lnR=lnB-lnE (两端终值均>1)")
res={}
for tag,p in POOLS.items():
    idle=ND-p["inv"]
    print(f"POOL {tag} events={p['nev']} trades_med={p['ntr']} inv_days={p['inv']} idle_days={idle}")
    for c,ar,al in zip(COSTS,ANCHOR_R[tag],ANCHOR_LNR[tag]):
        B,E=p["basket"][c],EW[c]; R=B/E; lnB,lnE,lnR=math.log(B),math.log(E),math.log(R)
        assert abs(round(R,4)-ar)<5e-5 and abs(round(lnR,4)-al)<5e-5,(tag,c,R,lnR)
        assert abs(lnB-lnE-lnR)<1e-15
        shB,shE=lnB/lnR,-lnE/lnR; assert abs(shB+shE-1)<1e-12
        assert B>1 and E>1 and lnB>0 and lnE>0 and shB>1 and shE<0
        # 反事实与临界
        assert abs(B/1.0-B)<1e-15 and abs(1.0/E-1/E)<1e-15
        assert abs(B/(E*R)-1)<1e-12 and abs((B*(E/B))/E-1)<1e-12  # E升至B / B降至E 均使R=1
        res[(tag,c)]=dict(B=B,E=E,R=R,lnB=lnB,lnE=lnE,lnR=lnR)
        print(f"POOL {tag} DECOMP c={c*100:g}% B={B:.4f} E={E:.4f} R={R:.4f} R-1={R-1:+.4f} B-E={B-E:+.4f} | "
              f"lnB={lnB:+.4f} -lnE={-lnE:+.4f} lnR={lnR:+.4f} 份额 篮子端={shB*100:.1f}% 等权端={shE*100:.1f}% | "
              f"年化log 篮子={lnB/YEARS:+.4f} 等权={lnE/YEARS:+.4f} 差={lnR/YEARS:+.4f} | "
              f"反事实 E=1:R={B:.4f} B=1:R={1/E:.4f} | R=1临界 E须相对+{(R-1)*100:.2f}%至{B:.4f} 或B须相对-{ (1-1/R)*100:.2f}%至{E:.4f}")
    a,b=res[(tag,0.0025)],res[(tag,0.01)]
    dlnR,dlnB,dlnE=b["lnR"]-a["lnR"],b["lnB"]-a["lnB"],b["lnE"]-a["lnE"]
    assert abs(dlnB-dlnE-dlnR)<1e-15
    print(f"POOL {tag} TIER_DIFF 1%档-0.25%档 dlnR={dlnR:+.4f} = dlnB{dlnB:+.4f}({dlnB/dlnR*100:.1f}%) "
          f"- dlnE({dlnE:+.4f})即等权端贡献{-dlnE:+.4f}({-dlnE/dlnR*100:.1f}%,正向抵消) | "
          f"B {a['B']:.4f}->{b['B']:.4f}({(b['B']/a['B']-1)*100:+.2f}%) E {a['E']:.4f}->{b['E']:.4f}({(b['E']/a['E']-1)*100:+.2f}%) R {a['R']:.4f}->{b['R']:.4f}")
for c in COSTS:
    a,b=res[("548",c)],res[("632",c)]
    dlnR,dlnB,dlnE=a["lnR"]-b["lnR"],a["lnB"]-b["lnB"],a["lnE"]-b["lnE"]
    assert dlnE==0.0 and abs(dlnB-dlnR)<1e-15  # 同档E同值
    print(f"CROSS 548-632 c={c*100:g}% dlnR={dlnR:+.4f} = dlnB{dlnB:+.4f}(100.0%) - dlnE+0.0000(0.0%,同档E={a['E']:.4f}同值) | "
          f"R {a['R']:.4f} vs {b['R']:.4f} 比={a['R']/b['R']:.4f}=B比{a['B']/b['B']:.4f}")
# 弹性水平不对称(与池/档无关的恒等式)
print(f"ELASTICITY dlnR/dlnB=+1 dlnR/dlnE=-1(对数对称) | 水平 B+1%=>R{(1.01-1)*100:+.4f}% E+1%=>R{(1/1.01-1)*100:+.4f}% "
      f"B-1%=>R-1.0000% E-1%=>R{(1/0.99-1)*100:+.4f}%")
print("CAVEAT lnR两端份额篮子>100%/等权为负是两端终值均>1的恒等式结果,不是篮子贡献超过全部的证据;"
      "份额随lnR变小(高费率档/632)而放大,分母效应.档间R压缩=篮子端降幅超过等权端降幅(换手基数差,5226),等权端降本身反而推高R;"
      "跨池同档差100%篮子端只是同分母的同义反复.比值含暴露/时点/换手基数/单股vs分散差,非alpha;"
      "输入四舍五入4位,末位±0.0001级;多重检验(试次548/632)、2022簇/样本薄、无真OOS、纸面0/30保留")
print("formal_pass=0 (只审计终值比两端构成,无新候选,不升级548/632,不报过线)")
