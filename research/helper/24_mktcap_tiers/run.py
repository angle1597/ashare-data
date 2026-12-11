#!/usr/bin/env python3
"""HELPER 24: items 7-18 main cells x float-mktcap tiers (<30/30-80/80-200/>200 yi CNY).
Float mktcap on signal day (entry-1 trading day, PIT) = amt*100/turn from v2 panels
(turn in %; implied float shares vs cache_float snapshot: log-corr 0.9998, ratio median 0.990
on 2026-11-30 -> exchange-original values NOT verified, ~1% low bias, boundary misclass possible).
Trades reused from prior helper dirs; no re-screening. 17 north: no data, not verified.
12A rebuilt approximately from panel (stock-level); 12B/C/D from stock_trades file.
Costs: gross reconstructed, then 0.25/0.5/1% deducted. Excess = net - EW bench same window
(14/15/16/10 use original excess columns). Weekly t on entry-week mean excess."""
import csv,gzip,json,math,os,statistics as st,datetime
from collections import defaultdict
import numpy as np
HOME=os.path.expanduser("~"); HF=f"{HOME}/workspace/goals/goal-4/hidden_files"
OUT=os.path.dirname(os.path.abspath(__file__))
z=np.load(f"{HOME}/workspace/18w-work/data/cache_full5_v2.npz",allow_pickle=True)
O,C,days,syms=z['O'],z['C'],list(z['days']),list(z['syms'])
didx={d:i for i,d in enumerate(days)}; sidx={s[2:]:i for i,s in enumerate(syms)}
zb=np.load(f"{HOME}/workspace/18w-work/bs_aligned_v2.npz",allow_pickle=True)
amt,isST=zb['amt'].astype(float),zb['isST']
zt=np.load(f"{HOME}/workspace/18w-work/turn_aligned_v2.npz",allow_pickle=True)
turn=zt['turn'].astype(float)
with np.errstate(divide='ignore',invalid='ignore'):
    MC=np.where((turn>0)&(amt>0),amt*100/np.where(turn>0,turn,1),np.nan)/1e8  # yi CNY
R=np.full_like(C,np.nan); R[1:]=C[1:]/C[:-1]-1; R[~np.isfinite(R)]=np.nan; R[np.abs(R)>0.25]=np.nan
ew=np.nanmean(R,axis=1); ew[0]=0; idx=np.cumprod(1+ew)
def bench(a,b): return idx[didx[b]]/idx[didx[a]]-1
def rows(p):
    op=gzip.open if p.endswith('.gz') else open
    with op(p,'rt') as f: return list(csv.DictReader(f))
def prev_day(d): return days[didx[d]-1]
def add_day(d,k): return days[min(didx[d]+k,len(days)-1)]
def mktcap(code,sig):
    """signal-day float mktcap (yi); search back <=20d for valid."""
    j=sidx.get(str(code).zfill(6)); 
    if j is None or sig not in didx: return None
    i=didx[sig]
    for k in range(i,max(-1,i-21),-1):
        if np.isfinite(MC[k,j]): return float(MC[k,j])
    return None
def tier(mc):
    return None if mc is None else '<30' if mc<30 else '30-80' if mc<80 else '80-200' if mc<200 else '>200'
items=[]  # (item,label,[(code,signal,entry,gross,excess_gross)])
def load(i,l,recs): items.append((i,l,recs))
r=[x for x in rows(f"{HF}/helper-07/trades.csv") if x['group']=='buyable' and x['ret5']]
load('07','控股权变更持5',[(x['code'],prev_day(x['entry_date']),x['entry_date'],float(x['ret5']),float(x['ret5'])-bench(x['entry_date'],x['exit5_date'])) for x in r])
r=[x for x in rows(f"{HF}/helper-08/trades.csv") if x['group']=='buyable' and x['ret5']]
load('08','业绩预增持5',[(x['code'],prev_day(x['entry_date']),x['entry_date'],float(x['ret5']),float(x['ret5'])-bench(x['entry_date'],x['exit5_date'])) for x in r])
r=rows(f"{HF}/helper-run-20261211-1427/09-r1/trades_s9a.csv")
load('09','S9a池',[(x['sym'][2:],x['friday'],x['entry_date'],float(x['r_entry_net'])+0.005,float(x['r_entry_net'])+0.005-bench(x['entry_date'],x['exit_date'])) for x in r])
r=rows(f"{HF}/helper-62deep/62_deep/trades.csv")
load('10/62','冷门D+门lag1持10(seed0)',[(x['sym'][2:],prev_day(x['entry']),x['entry'],float(x['r_gross']),float(x['r_gross'])-float(x['bench_hold'])) for x in r])
r=rows(f"{HF}/helper-11-panic-cold/work/trades.csv")
load('11','稳涨+恐慌(seed0)',[(x['sym'][2:],prev_day(x['entry']),x['entry'],float(x['ret']),float(x['ret'])-bench(x['entry'],x['exit'])) for x in r])
# 12A rebuilt approx: panic signal days, all mainboard non-ST price>=3, next open buy, hold5 close sell
ev=[x for x in rows(f"{HF}/helper-12-panic/out/events.csv") if x['kind']=='A_all' and x['hold']=='5']
recs=[]
for x in ev:
    si,ei,xi=didx[x['signal']],didx[x['entry']],didx[x['exit']]
    ok=np.isfinite(O[ei])&np.isfinite(C[xi])&np.isfinite(C[si])&(C[si]>=3)&(~isST[si])&(O[ei]/C[si]<1.095)&(O[ei]>0)
    b=bench(x['entry'],x['exit'])
    for j in np.where(ok)[0]:
        g=C[xi,j]/O[ei,j]-1
        if abs(g)<=0.8: recs.append((syms[j][2:],x['signal'],x['entry'],float(g),float(g)-b))
load('12A','恐慌全主板持5(面板重建近似)',recs)
r=rows(f"{HF}/helper-12-panic/out/stock_trades_BCD_h5.csv")
for kind,lab in [('B_cold','恐慌冷门持5'),('C_oversold5_50','恐慌超跌50持5'),('D_lhb_inst','恐慌龙虎榜机构持5')]:
    load('12'+kind[0],lab,[(x['sym'][2:],x['signal'],x['entry'],float(x['gross']),float(x['gross'])-bench(x['entry'],x['exit'])) for x in r if x['kind']==kind])
r=rows(f"{HF}/helper-13b/trades.csv")
load('13','竞价过滤冷门持10',[(x['code'][-6:],prev_day(x['entry_day']),x['entry_day'],float(x['r']),float(x['r'])-bench(x['entry_day'],x['exit_day'])) for x in r])
r=rows(f"{HF}/helper-14/trades_primary.csv")
load('14','尾盘放量H3',[(x['code'],x['date'],x['entry_date'],float(x['H3']),float(x['H3_ex'])) for x in r])
r=rows(f"{HF}/helper-15/trades_primary.csv")
load('15','龙虎榜机构H5',[(x['code'],x['date'],x['entry_date'],float(x['H5']),float(x['H5_ex'])) for x in r])
r=rows(f"{HF}/helper-16/trades_h20.csv")
load('16','股东户数降H20',[(x['code'],prev_day(x['entry_date']),x['entry_date'],float(x['ret']),float(x['excess'])) for x in r])
r=[x for x in rows(f"{HF}/helper-18/trades.csv.gz") if x['group'].startswith('lo_') and x['ret5']]
load('18','融资暴跌组持5',[(x['code'],x['signal_date'],x['entry_date'],float(x['ret5']),float(x['ret5'])-bench(x['entry_date'],add_day(x['entry_date'],5))) for x in r])

def week(d):
    y,w,_=datetime.date.fromisoformat(d).isocalendar(); return f"{y}W{w:02d}"
rng=np.random.default_rng(42)
def summ(recs):
    n=len(recs)
    if n==0: return dict(n=0,weeks=0)
    wk=defaultdict(list); wknet=defaultdict(list)
    for x in recs: wk[week(x[2])].append(x[4]-0.005); wknet[week(x[2])].append(x[3]-0.005)
    wm=np.array([st.mean(v) for v in wk.values()]); wn=np.array([st.mean(v) for v in wknet.values()])
    t=wm.mean()/(wm.std(ddof=1)/math.sqrt(len(wm))) if len(wm)>2 and wm.std(ddof=1)>0 else float('nan')
    curve=np.cumprod(1+wn); peak=np.maximum.accumulate(curve); mdd=float((curve/peak-1).min()) if len(curve) else None
    boots=np.prod(1+rng.choice(wn,size=(1000,len(wn)),replace=True),axis=1) if len(wn)>2 else np.array([np.nan])
    seg=lambda a,b:[x for x in recs if a<=x[2][:4]<=b]
    def mn(rs,k): return float(st.mean([x[k] for x in rs])) if rs else None
    yr={y:mn([x for x in recs if x[2][:4]==y],3) for y in sorted(set(x[2][:4] for x in recs))}
    return dict(n=n,weeks=len(wm),
      net025=float(st.mean([x[3] for x in recs])-0.0025),net05=float(st.mean([x[3] for x in recs])-0.005),
      net10=float(st.mean([x[3] for x in recs])-0.01),excess05=float(st.mean([x[4] for x in recs])-0.005),
      bench05=float(st.mean([x[3]-x[4] for x in recs])),win05=float(st.mean([x[3]>0.005 for x in recs])),
      t_week_excess=float(t),basket_term05=float(curve[-1]),basket_mdd=mdd,
      boot_p10=float(np.percentile(boots,10)),boot_med=float(np.percentile(boots,50)),boot_p90=float(np.percentile(boots,90)),
      seg2123_net05=(mn(seg('2021','2023'),3)-0.005 if seg('2021','2023') else None),
      seg2426_net05=(mn(seg('2024','2026'),3)-0.005 if seg('2024','2026') else None),
      seg2123_ex05=(mn(seg('2021','2023'),4)-0.005 if seg('2021','2023') else None),
      seg2426_ex05=(mn(seg('2024','2026'),4)-0.005 if seg('2024','2026') else None),
      yearly_gross={y:(round(v,4) if v is not None else None) for y,v in yr.items()})
TIERS=['<30','30-80','80-200','>200']
cells=[]; lines=[]; funnel=[]
lines.append(f"EW bench terminal 2021-01-04..2026-11-30: {idx[didx['2026-11-30']]/idx[didx['2021-01-04']]:.4f}")
lines.append("mktcap=signal-day amt*100/turn (yi CNY), fallback back<=20d; tiers <30/30-80/80-200/>200")
perm_results={}
for item,label,recs in items:
    tagged=[]; nmatch=0
    for x in recs:
        mc=mktcap(x[0],x[1]); t=tier(mc)
        if t: nmatch+=1
        tagged.append(x+(t,mc))
    funnel.append(f"{item} {label}: loaded={len(recs)} tiered={nmatch} unmatched={len(recs)-nmatch}")
    s=summ(recs); cells.append(dict(item=item,label=label,tier='全体',**s))
    lines.append(f"\n{item} {label} 全体 n={s['n']} 周={s['weeks']} 净@0.25/0.5/1%={s['net025']*100:.3f}/{s['net05']*100:.3f}/{s['net10']*100:.3f}% 超额@0.5={s['excess05']*100:.3f}% 周t={s['t_week_excess']:.2f} 篮子终值={s['basket_term05']:.4f} 回撤={s['basket_mdd']*100:.1f}% 两段净={s['seg2123_net05']*100:.3f}/{s['seg2426_net05']*100:.3f}%")
    tier_ex={}
    for t in TIERS:
        sub=[x[:5] for x in tagged if x[5]==t]; ss=summ(sub)
        cells.append(dict(item=item,label=label,tier=t,**ss))
        if ss['n']: tier_ex[t]=ss['excess05']
        lines.append(f"  {t}亿: n={ss.get('n',0)} 周={ss.get('weeks',0)} 净@0.5={ss['net05']*100:.3f}% 超额={ss['excess05']*100:.3f}% 周t={ss['t_week_excess']:.2f} 篮子={ss['basket_term05']:.4f} 回撤={ss['basket_mdd']*100:.1f}% 两段超额={ss['seg2123_ex05']*100 if ss['seg2123_ex05'] is not None else float('nan'):.3f}/{ss['seg2426_ex05']*100 if ss['seg2426_ex05'] is not None else float('nan'):.3f}%" if ss['n'] else f"  {t}亿: n=0")
    # permutation test: does tier label matter? spread of tier mean excess, shuffle labels 200x
    pool=[x for x in tagged if x[5]]
    if len(pool)>50 and len(tier_ex)==4:
        ex=np.array([x[4] for x in pool]); lab=np.array([TIERS.index(x[5]) for x in pool])
        obs=max(tier_ex.values())-min(tier_ex.values()); cnt=0
        for _ in range(200):
            lp=rng.permutation(lab); ms=[ex[lp==k].mean() for k in range(4)]
            if max(ms)-min(ms)>=obs: cnt+=1
        perm_results[item]=dict(spread=float(obs),p=(cnt+1)/201)
        lines.append(f"  档间超额极差={obs*100:.3f}% 标签置换p={(cnt+1)/201:.3f} (200次)")
    # rolling OOS: pick best tier by excess in train years, test next year
    oos=[]
    for tr,te in [(['2021','2022','2023'],'2024'),(['2022','2023','2024'],'2025'),(['2023','2024','2025'],'2026')]:
        cand={}
        for t in TIERS:
            sub=[x for x in pool if x[5]==t and x[2][:4] in tr]
            if len(sub)>=20: cand[t]=st.mean([x[4] for x in sub])
        if not cand: continue
        best=max(cand,key=cand.get)
        sub=[x for x in pool if x[5]==best and x[2][:4]==te]
        if sub: oos.append(f"{te}选{best}亿 n={len(sub)} 超额@0.5={(st.mean([x[4] for x in sub])-0.005)*100:.3f}%")
    lines.append(f"  滚动样本外(前3年选最优档测下一年): {'; '.join(oos) if oos else '样本不足未核实'}")
lines.append("\nFUNNEL:"); lines+=funnel
tcells=[c for c in cells if c['tier']!='全体']
lines.append(f"\ncount trials: 本轮分档格 {len(tcells)} 个 ({len(items)}条线x4档; 17北向无数据未核实) + 全体 {len(items)}; 历史筛选约15000组未计入校正")
sig=[c for c in tcells if c.get('n') and abs(c['t_week_excess'])>=2]
bonf=[c for c in tcells if c.get('n') and abs(c['t_week_excess'])>=3.3]
lines.append(f"名义|周t|>=2 分档格: {len(sig)}; Bonferroni({len(tcells)}格,|t|>=3.3近似)后: {len(bonf)} (正超额 {sum(1 for c in bonf if c['excess05']>0)} / 负超额 {sum(1 for c in bonf if c['excess05']<0)})")
for c in sorted(sig,key=lambda c:-abs(c['t_week_excess'])):
    lines.append(f"  SIG {c['item']} {c['tier']}亿 n={c['n']} 周={c['weeks']} 净@0.5={c['net05']*100:.3f}% 超额={c['excess05']*100:.3f}% 周t={c['t_week_excess']:.2f} 两段超额={(c['seg2123_ex05'] or 0)*100:.3f}/{(c['seg2426_ex05'] or 0)*100:.3f}%")
pos=[c for c in tcells if c.get('n',0)>=100 and c['excess05']>0 and c['net05']>0]
lines.append(f"净与超额双正(n>=100)分档格: {len(pos)}")
for c in sorted(pos,key=lambda c:-c['excess05']):
    lines.append(f"  POS {c['item']} {c['tier']}亿 n={c['n']} 净@0.5={c['net05']*100:.3f}% 超额={c['excess05']*100:.3f}% 周t={c['t_week_excess']:.2f}")
with open(f"{OUT}/mktcap_cells.csv","w",newline='') as f:
    keys=[k for k in cells[0] if k!='yearly_gross']
    w=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore'); w.writeheader(); w.writerows(cells)
json.dump(dict(cells=cells,perm=perm_results,trials=len(tcells),bonferroni_survivors=len(bonf)),open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1)
txt="\n".join(lines)+"\n"; open(f"{OUT}/output.txt","w").write(txt); print(txt)

# ---- report.md (numbers copied from cells/output above) ----
def pc(v,d=3): return '未核实' if v is None or (isinstance(v,float) and math.isnan(v)) else f"{v*100:.{d}f}%"
def f4(v): return '未核实' if v is None or (isinstance(v,float) and math.isnan(v)) else f"{v:.4f}"
roll={}; 
for ln in lines:
    pass
cur=None
for ln in txt.splitlines():
    if ln and not ln.startswith(' ') and '全体 n=' in ln: cur=ln.split(' ')[0]
    if '滚动样本外' in ln and cur: roll[cur]=ln.strip()
L=[]
L.append("# 第24项：第7–18项主格 × 流通市值分档（<30／30–80／80–200／>200亿）")
L.append("")
L.append("| P2固定表 | 数值 |")
L.append("|---|---|")
L.append(f"| 样本数（笔数／独立周数） | 14条线（07,08,09,10/62,11,12A,12B,12C,12D,13,14,15,16,18）×4档=56分档格；各格 n/周见下表与 mktcap_cells.csv；17北向0行未切分、未核实 |")
L.append("| 区间 | 各原项区间（2021-01..2026-11为主，14/16至2026-08） |")
L.append("| 宇宙与ST/退市口径 | 沿用各原项 trades（v2主板含退市、PIT真实isST剔除等），本项不重筛；12A为面板重建近似（信号日非ST、价≥3、次日开盘非一字涨停），与原事件级口径差未核实 |")
L.append("| 入场与离场时点 | 沿用各原项主格（T+1可执行口径）；市值用信号日（入场前一交易日或原信号日）数据，无前视 |")
L.append("| 市值口径 | 流通市值=信号日成交额×100/换手率(%)反推（v2面板 amt/turn，缺失向前≤20日）；反推流通股本与 cache_float 快照 2026-11-30 对比 log相关0.9998、比值中位0.990，交易所原值未核实，约1%低估、档界附近可能错档 |")
L.append("| 成本0.25%/0.5%/1%三列 | 各格净均值三列见 mktcap_cells.csv（net025/net05/net10）；下表列0.5%列，全体行三列见 output.txt |")
L.append("| 终值中位 p10 p90 | 周篮子复利终值（入场周等权净均值复利，持有重叠、非可执行组合终值，仅作格间对照）及周收益bootstrap(1000次,seed42) p10/中位/p90 见 mktcap_cells.csv（basket_term05/boot_*）；下表列篮子终值 |")
L.append("| 最大回撤 | 周篮子曲线最大回撤，见下表（同上口径，非组合回撤） |")
L.append("| 两段2021-23与2024-26 | 各格两段超额@0.5%见下表；两段净见 mktcap_cells.csv |")
L.append("| 逐年 | 各格逐年毛均值见 results.json yearly_gross |")
L.append("| 按周等权t | 入场周聚类、周均值超额@0.5% t，见下表 |")
L.append(f"| 对照主板等权+同期随机及差值t | 主板等权同期持有收益为对照（2021-01-04..2026-11-30等权终值1.3411），差值=超额、周t见下表；同期随机个股抽样未做，以档标签置换检验（200次）替代分档效应随机对照，随机抽样口径未核实 |")
L.append("| 滚动样本外 | 前3年选最优档（超额最高、n≥20）测下一年（2024/2025/2026），逐线见下表后注与 output.txt |")
L.append(f"| count trials | 本轮56分档格+14全体；名义\\|周t\\|≥2有{len(sig)}格，Bonferroni(56格,\\|t\\|≥3.3近似)后{len(bonf)}格全为负超额；历史筛选约15000组未计入校正，峰值格不采纳 |")
L.append("| 结论一句 | 市值分档未救活任何证伪项、未产生过线新格：校正后存活11格全为负（14/15/18各档全负）；正向仅16小市值档与12C中小盘档名义显著但未过校正、滚动选档样本外不稳，不升级、不过线 |")
L.append("")
L.append("可复跑命令：`python3 research/helper/24_mktcap_tiers/run.py`（需本地 v2 面板与各原项 trades，路径见脚本头部；输出 output.txt/mktcap_cells.csv/results.json/report.md）")
L.append("")
L.append("## 机制与判读（先假设后看数）")
L.append("假设：小流通市值票机构覆盖少、信号消化慢，公告/冷门/恐慌修复类信号应在<30亿与30–80亿档更强；大市值档信号已被定价。判读：16股东户数降呈单调梯度（<30亿超额+4.702%>30–80亿+3.335%>80–200亿+1.383%>200亿-1.012%）与12C恐慌超跌（30–80亿+1.020%、<30亿+0.868%、80–200亿+0.281%、>200亿-0.835%）方向符合假设，但16置换p=0.104、12C滚动选档2026年超额-2.371%，且两格周t（3.08/2.26）均未过Bonferroni阈3.3；10/62与13的最优档同为30–80亿但周t≤1.51。负项14/15/18各市值档一致显著负，市值不是其失效原因。失败行情：16小盘档两段超额5.387%/3.997%但独立周仅32、信号成簇，2026滚动选档超额-2.420%，小盘流动性/滑点未按档加算（<30亿档真实成本大概率高于0.5%，未核实）。")
L.append("")
L.append("## 各格结果（净@0.5% / 超额@0.5% / n / 周t / 篮子终值 / 回撤 / 两段超额）")
for item,label,recs in items:
    L.append(f"\n### {item} {label}")
    L.append("| 档 | 净@0.5% | 超额@0.5% | n | 周 | 周t | 篮子终值 | 回撤 | 两段超额2021-23/2024-26 |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for c in [x for x in cells if x['item']==item]:
        if not c.get('n'): L.append(f"| {c['tier']}亿 | n=0 | | 0 | | | | | |"); continue
        L.append(f"| {c['tier']}{'亿' if c['tier']!='全体' else ''} | {pc(c['net05'])} | {pc(c['excess05'])} | {c['n']} | {c['weeks']} | {c['t_week_excess']:.2f} | {f4(c['basket_term05'])} | {pc(c['basket_mdd'],1)} | {pc(c['seg2123_ex05'])}/{pc(c['seg2426_ex05'])} |")
    if item in perm_results: L.append(f"\n档间超额极差{pc(perm_results[item]['spread'])}，标签置换p={perm_results[item]['p']:.3f}（200次）。{roll.get(item,'')}")
    else: L.append(f"\n{roll.get(item,'')}")
L.append("\n## 漏斗")
L.append("```"); L+=funnel; L.append("```")
L.append("\n## 未核实项")
L.append("- 17北向：0行，无数据，未切分、未核实。")
L.append("- 流通市值交易所原值未核实：amt/turn反推约1%低估，档界（30/80/200亿）附近约1%带宽内可能错档。")
L.append("- 12A为面板重建近似（220996笔），与原12项事件级A篮子口径差未核实；12B/C/D用原个股级文件。")
L.append("- 同期随机个股抽样对照未做（以等权对照+标签置换替代），未核实。")
L.append("- 小市值档滑点未按成交额分档加算，<30亿档净收益为上限估计，未核实；周篮子终值/回撤为重叠持有复利口径，非可执行组合终值。")
L.append("- 09毛收益由 r_entry_net+0.5%反推（原成本假设0.5%），未核实到原脚本。")
open(f"{OUT}/report.md","w").write("\n".join(L)+"\n")
print("report.md written", len(L))
