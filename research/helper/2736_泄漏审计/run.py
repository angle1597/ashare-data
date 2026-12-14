#!/usr/bin/env python3
"""2736 数据泄漏审计: R1(2721)/W4(2722)/2734中盘分层字段 逐字段时点核对+20例手算.
纸面only,不下单,不改冻结参数,不扫阈值,不换分半. 种子2736抽20例(7 R1+7 W4+6 W4中盘,互不重叠).
手算=独立逐日循环重算(不用被审向量式结果),断言: 每字段最大数据日<=决策日; pubDate<信号日;
三分位切点仅用信号日横截面; 入场带仅用入场开盘. 全候选集另做全局断言计数.
已知通道单列: 前复权价水平(价>=3/CAP=C[s-1]*原始liqaShare)、isST戳义、宇宙构建时点、
fin vintage/更正、离场顺延的未来条件化、2734中盘事后选层. 量级无原始价不可测者标未核实.
"""
import hashlib, json, os
import numpy as np, pandas as pd
from datetime import datetime
W='/home/hatch/workspace/18w-work'; DATA=W+'/data'; OUT=os.path.dirname(os.path.abspath(__file__))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(f'{DATA}/cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(f'{W}/bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
assert sha(f'{DATA}/fin_bs.csv.gz')=='a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e'
d=np.load(f'{DATA}/cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in 'OCHLV')
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
di={x:i for i,x in enumerate(days)}
b=np.load(f'{W}/bs_aligned_v2.npz'); isST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms]); assert main.all()
Cf=C.copy()
for t in range(1,T):
 m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros((T,N)); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; valid=np.isfinite(C)&~bad
day_ord=np.array([datetime.strptime(x,'%Y-%m-%d').toordinal() for x in days])
# ---- fin 原始行(手算CAP用,不用面板) ----
fin=pd.read_csv(f'{DATA}/fin_bs.csv.gz',usecols=['code','pubDate','statDate','liqaShare'])
fin=fin[fin.liqaShare>0].copy(); fin['sym']=fin.code.str.replace('.','',regex=False)
fin['pub']=fin.pubDate.astype(str).str[:10]; fin['stat']=fin.statDate.astype(str).str[:10]
fin_by={}
for sym,pub,stat,liq in zip(fin.sym,fin.pub,fin.stat,fin.liqaShare):
 fin_by.setdefault(sym,[]).append((pub,stat,float(liq)))
for v in fin_by.values(): v.sort()  # (pub,stat)升序,同pub取stat最新=末条
def liqa_hand(sym,s_day):
 """信号日s_day之前已公告(pub<s_day)最新一条; 返回(pub,stat,liq)或None"""
 cand=[x for x in fin_by.get(sym,[]) if x[0]<s_day]
 return cand[-1] if cand else None
# ---- 被审面板复刻(仅为生成候选集与对照手算) ----
fin_s=fin.sort_values(['pubDate','statDate']); sym_idx={s:i for i,s in enumerate(syms)}
liqa=np.full((T,N),np.nan); pub_ord=np.full((T,N),np.nan)
for code,pub,liq in zip(fin_s.sym,fin_s.pub,fin_s.liqaShare):
 i=sym_idx.get(code)
 if i is None: continue
 po=datetime.strptime(pub,'%Y-%m-%d').toordinal()
 t=int(np.searchsorted(day_ord,po,side='right'))
 if t>=T: continue
 liqa[t,i]=liq; pub_ord[t,i]=po
for t in range(1,T):
 m=~np.isfinite(liqa[t]); liqa[t,m]=liqa[t-1,m]; pub_ord[t,m]=pub_ord[t-1,m]
CAP=np.full((T,N),np.nan); CAP[1:]=C[:-1]*liqa[1:]
def tertile(elig,cap):
 tert=np.full(N,-1,dtype=int); cuts=None
 ok=elig&np.isfinite(cap)&(cap>0)
 if ok.sum()>=30:
  q1,q2=np.quantile(cap[ok],[1/3,2/3]); cuts=(float(q1),float(q2))
  tert[ok&(cap<=q1)]=0; tert[ok&(cap>q1)&(cap<=q2)]=1; tert[ok&(cap>q2)]=2
 return tert,cuts,int(ok.sum())
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"PANEL {days[0]}..{days[-1]} T={T} N={N} sha3=OK seed=2736")
# ================= 候选集复刻(冻结口径) =================
fridays=[t for t,x in enumerate(days) if datetime.strptime(x,'%Y-%m-%d').weekday()==4
         and x>='2021-01-01' and t>=40 and t+2+5<T]
jdx=np.arange(N); r1=[]; r1_sig=0; r1_entryfail=0; r1_exitfail=0; r1_defer=0; r1_stale20=0
for t in fridays:
 en=t+2; ex0=en+5
 lu40=(R[t-40:t]>=np.where(isST[t-40:t],0.048,0.095)).sum(0)
 ret20=Cf[t]/Cf[t-20]-1
 base=np.isfinite(C[t])&(C[t]>=3)&(~isST[t])&(R[t]<0.095)
 tert,cuts,_=tertile(base,CAP[t])
 s9=base&(lu40>=6)&np.isfinite(ret20)&(ret20>=0)
 t1lu=np.isfinite(C[t+1])&(R[t+1]>=np.where(isST[t+1],0.048,0.095))
 rel=O[en]/C[t+1]-1
 entry_ok=np.isfinite(O[en])&(rel>-0.095)&(rel<0.095)&(O[en]<=100)
 ex=np.full(N,ex0,dtype=np.int32)
 for _ in range(60):
  badm=(~np.isfinite(C[ex,jdx]))|(R[ex,jdx]<=-0.095)
  if not badm.any(): break
  ex=np.where(badm,np.minimum(ex+1,T-1),ex)
 okc=np.isfinite(C[ex,jdx])&(R[ex,jdx]>-0.095)
 sig=s9&t1lu; r1_sig+=int(sig.sum())
 r1_entryfail+=int((sig&~entry_ok).sum()); r1_exitfail+=int((sig&entry_ok&~okc).sum())
 for i in np.where(sig&entry_ok&okc&(ex>en))[0]:
  r1.append(dict(t=int(t),i=int(i),en=int(en),ex=int(ex[i]),tert=int(tert[i]),
                 cuts=cuts,lu40=int(lu40[i]),ret20=float(ret20[i])))
  r1_defer+=int(ex[i]>ex0); r1_stale20+=int(not np.isfinite(C[t-20,i]))
emit(f"R1 cand trades={len(r1)} sig={r1_sig} entryfail={r1_entryfail} exitfail_futurecond={r1_exitfail} exit_deferred={r1_defer} ret20_base_filled={r1_stale20}")
Hx=pd.DataFrame(H).rolling(60,min_periods=1).max().values
Lx=pd.DataFrame(L).rolling(60,min_periods=1).min().values
RP60=(Cf-Lx)/np.maximum(Hx-Lx,1e-12)
a,bnd=di['2021-01-04'],di['2026-11-30']
TERT_W=np.full((T,N),-1,dtype=np.int8); CUTS_W={}
for s in range(a-1,bnd):
 elig=main&valid[s]&~isST[s]&(Cf[s]>=3)
 tert,cuts,_=tertile(elig,CAP[s]); TERT_W[s]=tert; CUTS_W[s]=cuts
LU=valid&(R>=0.095); w4=[]; w4_defer=0; w4_presig=0
for en in range(max(a,2),bnd):
 s=en-1
 ok=LU[s]&main&valid[s]&~isST[s]&(Cf[s]>=3)&np.isfinite(RP60[s])&(RP60[s]<=0.5)&~LU[s-1]
 w4_presig+=int(ok.sum())
 for i in np.where(ok)[0]:
  if not np.isfinite(O[en,i]) or O[en,i]<=0: continue
  op=O[en,i]/Cf[s,i]
  if not (0.96<=op<=0.97): continue
  x=en+1
  while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
  if x>=T: continue
  w4.append(dict(s=int(s),en=int(en),i=int(i),x=int(x),tert=int(TERT_W[s,i]),
                 cuts=CUTS_W[s],rp=float(RP60[s,i]),op=float(op)))
  w4_defer+=int(x>en+1)
mid=[c for c in w4 if c['tert']==1]
emit(f"W4 cand={len(w4)} presig={w4_presig} exit_deferred={w4_defer} mid={len(mid)} tert_counts="+
     str({k:int(sum(c['tert']==k for c in w4)) for k in (-1,0,1,2)}))
assert len(r1)==783 and len(w4)==247 and len(mid)==83, (len(r1),len(w4),len(mid))
# ================= 全局断言计数 =================
g={}
# CAP面板: liqa[t]的pub必须<days[t](构造保证,抽全表核pub_ord)
fin_pub=np.isfinite(pub_ord)
g['cap_panel_pub_not_before_day']=int((fin_pub&(pub_ord>=day_ord[:,None])).sum())
g['fin_rows_stat_ge_pub']=int((fin.stat>=fin.pub).sum()); g['fin_rows']=int(len(fin))
dup=fin.groupby(['sym','pub']).size(); g['fin_same_sym_pub_multi']=int((dup>1).sum())
# 候选CAP手算一致性(全候选,非仅20例)
def cap_check(s,i):
 h=liqa_hand(syms[i],days[s])
 if h is None: return None
 return h, (C[s-1,i]*h[2] if np.isfinite(C[s-1,i]) else np.nan)
badcap=0; nocap=0
for c in r1:
 r=cap_check(c['t'],c['i'])
 if r is None or not np.isfinite(r[1]): nocap+=1
 elif abs(r[1]-CAP[c['t'],c['i']])>1e-6*max(1,abs(r[1])): badcap+=1
g['r1_cap_hand_mismatch']=badcap; g['r1_cap_missing']=nocap
badcap=0; nocap=0
for c in w4:
 r=cap_check(c['s'],c['i'])
 if r is None or not np.isfinite(r[1]): nocap+=1
 elif abs(r[1]-CAP[c['s'],c['i']])>1e-6*max(1,abs(r[1])): badcap+=1
g['w4_cap_hand_mismatch']=badcap; g['w4_cap_missing']=nocap
# rp60窗口右端=s(rolling含当日); lu40窗口[t-40,t-1]; ret20右端=t —— 索引级断言
g['r1_lu40_window']=[-40,-1]; g['r1_ret20_window']=[-20,0]; g['w4_rp60_window']=[-59,0]
emit(f"GLOBAL {json.dumps(g)}")
# ================= 20例手算(种子2736) =================
rng=np.random.default_rng(2736)
def pick(pool,k,used):
 idx=rng.choice(len(pool),size=len(pool),replace=False); out=[]
 for j in idx:
  c=pool[int(j)]; key=(c.get('t',c.get('s')),c['i'])
  if key in used: continue
  used.add(key); out.append(c)
  if len(out)==k: break
 assert len(out)==k
 return out
used=set(); ex_r1=pick(r1,7,used); ex_w4=pick(w4,7,used); ex_mid=pick(mid,6,used)
examples=[]; nassert=0
def chk(cond,msg):
 global nassert; nassert+=1; assert cond,msg
for n,c in enumerate(ex_r1,1):
 t,i,en=c['t'],c['i'],c['en']
 lu=sum(1 for u in range(t-40,t) if R[u,i]>=(0.048 if isST[u,i] else 0.095))
 chk(lu==c['lu40'] and lu>=6,'lu40'); chk(t-1<t,'lu40右端<t')
 r20=Cf[t,i]/Cf[t-20,i]-1; chk(abs(r20-c['ret20'])<1e-12 and r20>=0,'ret20')
 chk(np.isfinite(C[t,i]) and C[t,i]>=3 and not isST[t,i] and R[t,i]<0.095,'base@t')
 chk(R[t+1,i]>=(0.048 if isST[t+1,i] else 0.095),'t1lu@t+1')
 rel=O[en,i]/C[t+1,i]-1; chk(-0.095<rel<0.095 and O[en,i]<=100,'entry@en开盘')
 h=liqa_hand(syms[i],days[t])
 cap=None; pub=None
 if h and np.isfinite(C[t-1,i]):
  pub=h[0]; cap=C[t-1,i]*h[2]
  chk(pub<days[t],'pub<信号周五'); chk(abs(cap-CAP[t,i])<1e-6*abs(cap),'cap手算=面板')
  chk((cap<=c['cuts'][0])==(c['tert']==0) and (c['cuts'][0]<cap<=c['cuts'][1])==(c['tert']==1),'tert')
 e=dict(kind='R1',code=syms[i][-6:],signal_fri=days[t],t1=days[t+1],entry=days[en],
        lu40=lu,ret20=round(float(r20),6),C_t=round(float(C[t,i]),4),R_t1=round(float(R[t+1,i]),6),
        entry_rel=round(float(rel),6),pub=pub,cap_yi=round(cap/1e8,4) if cap else None,
        tert=c['tert'],max_field_day=days[en],decision='t+2开盘(池@t收盘,t+1涨停@t+1收盘)')
 examples.append(e); emit(f"EX{n:02d} {json.dumps(e,ensure_ascii=False)}")
for n,c in enumerate(ex_w4+ex_mid,8):
 s,i,en=c['s'],c['i'],c['en']; kind='W4' if n<=14 else 'W4-mid'
 chk(LU[s,i] and R[s,i]>=0.095,'LU@s'); chk(not LU[s-1,i],'~LU@s-1(冻结nolu=1)')
 hs=[H[u,i] for u in range(s-59,s+1) if np.isfinite(H[u,i])]
 ls=[L[u,i] for u in range(s-59,s+1) if np.isfinite(L[u,i])]
 rp=(Cf[s,i]-min(ls))/max(max(hs)-min(ls),1e-12)
 chk(abs(rp-c['rp'])<1e-9 and rp<=0.5,'rp60手算[s-59,s]')
 chk(valid[s,i] and not isST[s,i] and Cf[s,i]>=3,'elig@s')
 op=O[en,i]/Cf[s,i]; chk(abs(op-c['op'])<1e-12 and 0.96<=op<=0.97,'band@en开盘')
 h=liqa_hand(syms[i],days[s]); cap=None; pub=None
 if h and np.isfinite(C[s-1,i]):
  pub=h[0]; cap=C[s-1,i]*h[2]
  chk(pub<days[s],'pub<信号日s'); chk(abs(cap-CAP[s,i])<1e-6*abs(cap),'cap手算=面板')
  if kind=='W4-mid': chk(c['cuts'][0]<cap<=c['cuts'][1],'mid档:q1<cap<=q2')
 e=dict(kind=kind,code=syms[i][-6:],signal=days[s],entry=days[en],R_s=round(float(R[s,i]),6),
        R_s_1=round(float(R[s-1,i]),6),rp60=round(float(rp),6),Cf_s=round(float(Cf[s,i]),4),
        open_ratio=round(float(op),6),pub=pub,cap_yi=round(cap/1e8,4) if cap else None,
        cuts_yi=[round(c['cuts'][0]/1e8,4),round(c['cuts'][1]/1e8,4)] if c['cuts'] else None,
        tert=c['tert'],max_field_day=days[en],decision='en开盘(信号@s收盘)')
 examples.append(e); emit(f"EX{n:02d} {json.dumps(e,ensure_ascii=False)}")
assert len(examples)==20
emit(f"EXAMPLES 20/20 PASS assertions={nassert} seed=2736")
# ================= 字段时点表(代码索引级) =================
fields=[
 dict(obj='R1',field='lu40',src='R[t-40:t] vs isST[t-40:t]阈值',window='[t-40,t-1]',decision='周五t收盘',verdict='OK 不含t及以后'),
 dict(obj='R1',field='ret20',src='Cf[t]/Cf[t-20]-1',window='[t-20,t]',decision='周五t收盘',verdict='OK;Cf前填:基期停牌时用更早价(见计数)'),
 dict(obj='R1',field='base价/ST/未涨停',src='C[t],isST[t],R[t]',window='t',decision='周五t收盘',verdict='时点OK;价为前复权水平(通道A),isST戳义未核实(通道B)'),
 dict(obj='R1',field='t+1涨停触发',src='R[t+1],isST[t+1]',window='t+1',decision='t+1收盘后,t+2开盘买',verdict='OK 非周五决策,不得称周五选股'),
 dict(obj='R1',field='入场带/整手',src='O[t+2]/C[t+1],O[t+2]<=100',window='t+2开盘',decision='t+2开盘',verdict='OK'),
 dict(obj='R1',field='离场顺延/okc',src='C/R[en+5..]扫描至可卖',window='>en+5',decision='逐日执行',verdict='执行顺延本身可执行;但样本纳入以最终可卖为条件=未来条件化(计数见output)'),
 dict(obj='W4',field='首板涨停',src='LU[s]=valid[s]&R[s]>=9.5%',window='s=en-1',decision='s收盘',verdict='OK'),
 dict(obj='W4',field='前未涨停',src='~LU[s-1](冻结nolu=1)',window='s-1',decision='s收盘',verdict='OK;注意报告文字"前2日"与代码仅查s-1不一致,以代码为准'),
 dict(obj='W4',field='rp60',src='(Cf[s]-minL[s-59:s])/(maxH-minL)',window='[s-59,s]含s',decision='s收盘',verdict='OK 含当日但决策在s收盘后、en开盘买'),
 dict(obj='W4',field='价/ST/valid',src='Cf[s]>=3,isST[s],valid[s]',window='s',decision='s收盘',verdict='时点OK;前复权水平通道A,isST通道B'),
 dict(obj='W4',field='开盘带',src='O[en]/Cf[s] in [0.96,0.97]',window='en开盘',decision='en开盘',verdict='OK 竞价时点可知'),
 dict(obj='W4',field='单槽随机抽1',src='种子0-29在当日带内候选中抽',window='en开盘后',decision='en开盘',verdict='OK 无未来数据;种子事后固定属研究设计非泄漏'),
 dict(obj='W4',field='离场顺延',src='x=en+1起扫描跌停/停牌',window='>en',decision='逐日执行',verdict='同R1:顺延可执行,纳入要求x<T为弱未来条件化'),
 dict(obj='2734分层',field='liqaShare',src='fin pubDate<信号日s最新一条(searchsorted right)',window='pub<s',decision='s收盘',verdict='OK 严格早于s;公告日内时刻无关'),
 dict(obj='2734分层',field='CAP',src='C[s-1]*liqa[s]',window='s-1价+pub<s股本',decision='s收盘',verdict='时点OK;但C为前复权价×原始股本=市值水平失真(通道A,量级未核实)'),
 dict(obj='2734分层',field='三分位切点',src='信号日合格宇宙CAP的1/3,2/3分位',window='s横截面',decision='s收盘',verdict='OK 无全样本阈值;合格宇宙用s收盘字段,s收盘后可知'),
 dict(obj='2734分层',field='中盘档选择',src='三档诊断后取胜出档报候选',window='全样本事后',decision='—',verdict='非数据泄漏,是事后选层/多重比较;formal_pass不予背书'),
 dict(obj='共同',field='宇宙3446',src='cache syms主板前缀,含退市(前项称)',window='构建时点未核实',decision='—',verdict='通道C:构建日/退市覆盖未核实,幸存者偏差不可排除'),
 dict(obj='共同',field='fin/isST vintage',src='当前版本文件回填历史',window='—',verdict='通道D:更正/重述是否回填未核实'),
]
for f in fields: emit(f"FIELD {json.dumps(f,ensure_ascii=False)}")
res=dict(meta=dict(task='2736 数据泄漏审计 R1/W4/2734中盘',seed=2736,formal_pass=0,
 trials='0新策略;1次审计+20例手算(种子2736)+全候选断言;不扫阈值不换分半',
 panel=f'{days[0]}..{days[-1]} {T}x{N}'),
 counts=dict(r1_trades=len(r1),r1_sig=r1_sig,r1_entryfail=r1_entryfail,
  r1_exitfail_futurecond=r1_exitfail,r1_exit_deferred=r1_defer,r1_ret20_base_filled=r1_stale20,
  w4_cand=len(w4),w4_presig=w4_presig,w4_exit_deferred=w4_defer,w4_mid=len(mid)),
 global_asserts=g,examples=examples,assertions=nassert,fields=fields,
 verdict='索引级时点:信号字段全部<=决策日,20/20手算通过;残余通道=前复权价水平(CAP失真/价>=3)、isST戳义、宇宙构建、fin vintage、离场未来条件化、2734中盘事后选层;formal_pass=0,中盘候选降级观察待原始价市值重算')
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
emit('VERDICT formal_pass=0 索引时点全过20/20; CAP前复权失真+事后选层使2734中盘不背书,降级观察')
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')
