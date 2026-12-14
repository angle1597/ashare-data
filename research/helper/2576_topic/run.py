#!/usr/bin/env python3
"""2576 申万活跃口径行业集中度重测: 2571活跃覆盖90.85%(129/142)口径下重测2547两袖
行业分布与剔最大行业终值, 含退市口径并列标注.
申万映射仅2565试点200只(成功159/有申万行129, 逐股行内嵌于本文件, 源=2565
fetch_cache本地实拉), 不是全量3446映射: 能测=试点子集内两袖持仓映射覆盖/HHI/
部分剔除敏感性; 不能测=全量两袖申万HHI/最大行业身份/全量剔除终值(缺口与所需
全量拉取见report). 不拿200只冒充全量. 奇偶分半(代码末位), 不扫阈值, 只诊断,
正式过线=0. 基线assert复现2547: 合并中位@0.5%奇2.1381/偶2.0583, det冷门
奇1.8854/偶2.2684, 等权奇1.3569/偶1.3691, 冷门HHI(新浪已映射金额)奇0.0460/偶0.0446
与剔最大行业合并比值@0.5%奇0.7839/偶0.9355为2547记录值对照(assert记录值本身).
申万赋值两口径: PIT(VARYDATE<=信号日en-1取最新行F004V, 无行=UNMAPPED_PIT;
VARYDATE语义未核实, 2565推断为生效日) 与快照(最新行回填, 非PIT对照).
部分剔除=信号层仅剔试点已知最大行业成员(其余同行业股未知保留), 比值被衰减向1,
不是2547式全量剔除, 不可比大小只报方向与衰减说明. 纸面不动真钱.
"""
import hashlib, json, os, warnings
from collections import Counter, defaultdict
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as swv

HERE=os.path.dirname(os.path.abspath(__file__)); W=os.path.expanduser("~/workspace/18w-work")
F1=f"{W}/data/cache_full5_v2.npz"; F2=f"{W}/bs_aligned_v2.npz"
LINES=[]
def log(*a):
    s=" ".join(str(x) for x in a); LINES.append(s); print(s,flush=True)
for f,exp in ((F1,"d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
              (F2,"9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
    h=hashlib.sha256()
    with open(f,"rb") as fh:
        for chunk in iter(lambda:fh.read(1<<20),b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
    assert h.hexdigest()==exp,"SHA mismatch STOP"

# ---- 2565 pilot embedded (200 sample / 41 fail / 30 nosw / 129 with SW rows) ----
PILOT=json.loads("""{"sample": ["000001", "000016", "000032", "000049", "000070", "000166", "000411", "000430", "000514", "000529", "000544", "000560", "000581", "000597", "000617", "000638", "000669", "000688", "000713", "000732", "000757", "000782", "000800", "000819", "000838", "000875", "000897", "000916", "000935", "000960", "000976", "000999", "001227", "001280", "001318", "001378", "001896", "002011", "002028", "002042", "002057", "002074", "002091", "002107", "002123", "002138", "002153", "002167", "002182", "002200", "002216", "002231", "002246", "002263", "002277", "002294", "002309", "002325", "002340", "002359", "002374", "002389", "002407", "002421", "002436", "002451", "002467", "002483", "002498", "002512", "002531", "002546", "002562", "002581", "002596", "002610", "002625", "002645", "002662", "002677", "002699", "002717", "002735", "002755", "002776", "002796", "002820", "002839", "002860", "002880", "002899", "002920", "002941", "002965", "002990", "003013", "600000", "600017", "600032", "600057", "600073", "600089", "600105", "600121", "600139", "600161", "600178", "600195", "600211", "600228", "600247", "600263", "600279", "600296", "600312", "600330", "600350", "600365", "600381", "600398", "600420", "600446", "600472", "600490", "600507", "600523", "600545", "600562", "600580", "600595", "600610", "600629", "600643", "600663", "600681", "600699", "600718", "600736", "600751", "600768", "600786", "600803", "600819", "600836", "600859", "600874", "600891", "600909", "600955", "600976", "600991", "601007", "601028", "601098", "601123", "601166", "601216", "601311", "601377", "601567", "601611", "601688", "601788", "601858", "601890", "601949", "601992", "603011", "603039", "603066", "603088", "603110", "603128", "603162", "603191", "603211", "603233", "603271", "603300", "603324", "603351", "603379", "603399", "603468", "603529", "603568", "603602", "603636", "603676", "603706", "603738", "603800", "603860", "603883", "603909", "603939", "603993", "605088", "605199", "605338"], "fail": ["000032", "000049", "000544", "000638", "000688", "000897", "000999", "002028", "002042", "002138", "002182", "002263", "002340", "002467", "002498", "002820", "002860", "600032", "600073", "600089", "600139", "600263", "600381", "600507", "600610", "600736", "600786", "601123", "601567", "601611", "601858", "601890", "603039", "603066", "603300", "603324", "603379", "603738", "603800", "603860", "605338"], "nosw": ["000016", "000514", "000713", "000732", "000838", "000916", "000976", "001896", "002091", "002107", "002231", "002325", "002359", "002610", "002699", "002717", "002776", "600247", "600296", "600472", "600580", "600595", "600768", "600819", "600836", "600891", "600976", "600991", "601028", "601788"], "empty": ["000016", "000732", "000916", "000976", "002231", "002325", "002359", "002610", "002699", "002717", "002776", "600247", "600296", "600472", "600836", "600891", "600991", "601028"]}""")
SW={k:[tuple(x) for x in v] for k,v in json.loads("""{"000001": [["2021-07-30", "银行"]], "000070": [["2021-07-30", "通信"]], "000166": [["2015-01-18", "非银金融"]], "000411": [["2021-07-30", "医药生物"]], "000430": [["2021-07-30", "社会服务"]], "000529": [["2021-07-30", "传媒"], ["2023-05-12", "食品饮料"]], "000560": [["2021-07-30", "房地产"]], "000581": [["2021-07-30", "汽车"]], "000597": [["2019-07-08", "医药生物"]], "000617": [["2021-07-30", "非银金融"]], "000669": [["2013-01-01", "公用事业"]], "000757": [["2021-07-30", "汽车"]], "000782": [["2021-07-30", "基础化工"]], "000800": [["2021-07-30", "汽车"]], "000819": [["2021-07-30", "石油石化"]], "000875": [["2021-07-30", "公用事业"]], "000935": [["2023-07-04", "非银金融"]], "000960": [["2014-01-01", "有色金属"]], "001227": [["2021-12-07", "银行"]], "001280": [["2025-11-13", "有色金属"], ["2025-11-14", "有色金属"]], "001318": [["2022-04-26", "食品饮料"]], "001378": [["2023-10-11", "基础化工"], ["2023-10-13", "基础化工"]], "002011": [["2021-07-30", "家用电器"]], "002057": [["2023-07-04", "社会服务"]], "002074": [["2021-07-30", "电力设备"]], "002123": [["2021-07-30", "通信"]], "002153": [["2021-07-30", "计算机"]], "002167": [["2014-01-01", "有色金属"]], "002200": [["2021-07-30", "建筑装饰"]], "002216": [["2021-07-30", "食品饮料"]], "002246": [["2017-06-29", "基础化工"]], "002277": [["2014-01-01", "商贸零售"]], "002294": [["2011-01-10", "医药生物"]], "002309": [["2021-07-30", "电力设备"], ["2022-07-29", "电力设备"]], "002374": [["2021-07-30", "轻工制造"]], "002389": [["2019-07-08", "国防军工"]], "002407": [["2011-01-10", "基础化工"]], "002421": [["2021-07-30", "计算机"]], "002436": [["2011-01-10", "电子"]], "002451": [["2021-07-30", "电力设备"]], "002483": [["2021-07-30", "机械设备"]], "002512": [["2021-07-30", "计算机"]], "002531": [["2021-07-30", "电力设备"]], "002546": [["2021-07-30", "电力设备"]], "002562": [["2021-07-30", "基础化工"]], "002581": [["2021-07-30", "医药生物"]], "002596": [["2021-07-30", "建筑材料"]], "002625": [["2021-07-30", "国防军工"]], "002645": [["2021-07-30", "环保"]], "002662": [["2021-07-30", "汽车"]], "002677": [["2021-07-30", "家用电器"]], "002735": [["2021-07-30", "轻工制造"]], "002755": [["2019-07-08", "医药生物"]], "002796": [["2019-07-08", "机械设备"], ["2022-07-29", "通信"]], "002839": [["2021-07-30", "银行"]], "002880": [["2021-07-30", "医药生物"]], "002899": [["2021-07-30", "轻工制造"]], "002920": [["2021-07-30", "计算机"]], "002941": [["2021-07-30", "建筑装饰"]], "002965": [["2021-07-30", "机械设备"], ["2022-07-29", "汽车"]], "002990": [["2021-07-30", "计算机"]], "003013": [["2021-07-30", "建筑装饰"]], "600000": [["2021-07-30", "银行"]], "600017": [["2021-07-30", "交通运输"]], "600057": [["2021-07-30", "交通运输"]], "600105": [["2021-07-30", "通信"]], "600121": [["2021-07-30", "煤炭"]], "600161": [["2021-07-30", "医药生物"]], "600178": [["2021-07-30", "汽车"]], "600195": [["2011-01-10", "农林牧渔"]], "600211": [["2023-07-04", "医药生物"]], "600228": [["2021-08-20", "传媒"]], "600279": [["2021-07-30", "交通运输"]], "600312": [["2021-07-30", "电力设备"]], "600330": [["2021-07-30", "机械设备"], ["2024-07-30", "电子"]], "600350": [["2021-07-30", "交通运输"]], "600365": [["2021-07-30", "食品饮料"], ["2022-07-29", "商贸零售"]], "600398": [["2021-07-30", "纺织服饰"]], "600420": [["2011-01-10", "医药生物"]], "600446": [["2021-07-30", "计算机"]], "600490": [["2014-01-01", "有色金属"]], "600523": [["2021-07-30", "汽车"]], "600545": [["2017-12-22", "机械设备"]], "600562": [["2021-07-30", "国防军工"]], "600629": [["2021-07-30", "建筑装饰"]], "600643": [["2021-07-30", "非银金融"]], "600663": [["2021-07-30", "房地产"]], "600681": [["2016-07-01", "公用事业"]], "600699": [["2021-07-30", "汽车"]], "600718": [["2021-07-30", "计算机"]], "600751": [["2018-07-13", "电子"], ["2024-07-30", "交通运输"]], "600803": [["2020-08-31", "公用事业"]], "600859": [["2014-01-01", "商贸零售"]], "600874": [["2021-07-30", "环保"]], "600909": [["2016-11-15", "非银金融"]], "600955": [["2021-08-25", "基础化工"]], "601007": [["2021-07-30", "社会服务"]], "601098": [["2021-07-30", "传媒"]], "601166": [["2021-07-30", "银行"]], "601216": [["2011-01-10", "基础化工"]], "601311": [["2021-07-30", "电力设备"]], "601377": [["2010-09-20", "非银金融"]], "601688": [["2010-02-03", "非银金融"]], "601949": [["2021-07-30", "传媒"]], "601992": [["2019-07-08", "建筑材料"]], "603011": [["2017-06-29", "机械设备"]], "603088": [["2014-01-24", "机械设备"]], "603110": [["2017-09-25", "基础化工"]], "603128": [["2021-07-30", "交通运输"]], "603162": [["2023-02-17", "交通运输"], ["2023-02-24", "交通运输"]], "603191": [["2022-03-18", "电力设备"]], "603211": [["2022-07-06", "汽车"]], "603233": [["2021-07-30", "医药生物"]], "603271": [["2025-02-20", "有色金属"]], "603351": [["2019-01-14", "医药生物"]], "603399": [["2021-07-30", "有色金属"], ["2023-07-04", "有色金属"]], "603468": [["2026-07-16", "汽车"]], "603529": [["2021-05-26", "汽车"]], "603568": [["2021-07-30", "环保"]], "603602": [["2021-07-30", "通信"], ["2026-03-05", "传媒"]], "603636": [["2021-07-30", "计算机"]], "603676": [["2017-07-03", "医药生物"]], "603706": [["2018-06-19", "公用事业"]], "603883": [["2021-07-30", "医药生物"]], "603909": [["2021-07-30", "建筑装饰"]], "603939": [["2021-07-30", "医药生物"]], "603993": [["2021-07-30", "有色金属"], ["2024-11-15", "有色金属"]], "605088": [["2021-07-30", "汽车"]], "605199": [["2020-06-17", "医药生物"]]}""").items()}
SAMPLE,FAIL,NOSW,EMPTY=PILOT["sample"],set(PILOT["fail"]),set(PILOT["nosw"]),set(PILOT["empty"])
WITHSW=set(SW); OK=[c for c in SAMPLE if c not in FAIL]
assert (len(SAMPLE),len(FAIL),len(NOSW),len(EMPTY),len(WITHSW),len(OK))==(200,41,30,18,129,159)
assert sum(len(v) for v in SW.values())==142
log("FUNNEL pilot200 fail41 ok159 nosw30(empty18+other12) withSW129 sw_rows142")
log("TRIALS 2halves x (baseline + partial-exclusion rerun) x 3costs, W4 30seeds; "
    "split=code_last_digit_only threshold_scan=0 formal_pass=0")

d=np.load(F1,allow_pickle=True); O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(F2,allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); RAW=bs["close_bs"].astype(float); AMTBS=bs["amt"].astype(float)
T,N=C.shape; yrs=np.array([int(x[:4]) for x in days]); codes=[s[-6:] for s in syms]
code2i={c:i for i,c in enumerate(codes)}
main=np.array([c[:3] in ("600","601","603","605","000","001","002","003") for c in codes])
parity=np.array([int(s[-1])%2 for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R); valid=np.isfinite(C)&~bad; LU=valid&(R>=0.095)
s0=days.index("2021-01-04"); e0=days.index("2026-11-30")
COSTS=(0.0025,0.005,0.01); CI=1; UNIV=[("odd",1),("even",0)]; ND=e0-s0+1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]}")

def pmask(par): return np.ones(N,bool) if par is None else (parity==par)
def eqw_mret(par):
    m=main&pmask(par)[None,:]&traded&~bad
    return np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
mret_g=main&traded&~bad&(np.arange(T)[:,None]>0)
mr_g=np.array([Rc[t,mret_g[t]].mean() if mret_g[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mr_g); above=lvl>pd.Series(lvl).rolling(20).mean().values
EQW={}
for uname,par in UNIV:
    ec=np.cumprod(1+eqw_mret(par)[s0:e0+1]); ext=np.concatenate([[1.0],ec])
    EQW[uname]=dict(terminal=float(ec[-1]),mdd=float((ext/np.maximum.accumulate(ext)-1).min()))
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
amt_raw=rsum(np.where(traded&np.isfinite(AMTBS)&(AMTBS>0),AMTBS/100.0,0.0),20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(swv(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
def make_elig(par):
    return (traded&(nhist>=120)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)
            &main&(~ISST)&np.isfinite(RAW)&(RAW>=3.0)&(amt_raw>0)&pmask(par)[None,:])
def pct_within(x,elig_):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig_[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); Pp[t,idx]=(o+0.5)/len(idx)
    return Pp
P=np.cumprod(1+Rc,axis=0)
with np.errstate(invalid="ignore",divide="ignore"):
    open_gap=np.full_like(C,np.nan); open_gap[1:]=O[1:]/Cf[:-1]-1
tradable_entry=traded&np.isfinite(O)&(O>0)&np.isfinite(open_gap)&(open_gap<0.095)
def cands_by_entry(mask_,ban=None):
    cands=[None]*T
    for t in range(1,T):
        s=t-1
        if not above[s]: continue
        idx=np.where(mask_[s]&tradable_entry[t])[0]
        if ban is not None and len(idx): idx=np.array([i for i in idx if not ban(t,int(i))])
        if len(idx): cands[t]=idx
    return cands
def run_cold_det(cands_,a,b,K=8,Hd=10):
    nc=len(COSTS); cap=np.full((K,nc),1.0/K); hold=[-1]*K
    ent_adj=[0.0]*K; exd=[0]*K; ent_rec=[None]*K
    eq=np.zeros((b-a+1,nc)); entries=[]
    for t in range(a,b+1):
        if t<b and cands_[t] is not None:
            free=[j for j in range(K) if hold[j]<0]
            if free:
                held=set(h for h in hold if h>=0)
                cl=[int(i) for i in cands_[t] if int(i) not in held]
                if cl:
                    cl.sort(key=lambda i:(amt_raw[t-1,i],syms[i]))
                    for j,i in zip(free,cl):
                        hold[j]=i; exd[j]=t+Hd; ent_adj[j]=P[t-1,i]*O[t,i]/Cf[t-1,i]
                        ent_rec[j]=dict(en=t,i=i,cap05=float(cap[j,CI]))
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==b):
                r=P[t,i]/ent_adj[j]-1; rec=ent_rec[j]; rec.update(ex=t,gross_r=float(r))
                entries.append(rec); cap[j]*=(1+r-np.array(COSTS)); hold[j]=-1
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/ent_adj[j]
        eq[t-a]=v.sum(0)
    return eq,entries
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
def exit_defer(en,i,x):
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
def lot_f(p):
    if not np.isfinite(p) or p<=0: return 0.0
    sh=int(10000//(p*100))*100; return sh*p/10000 if sh>0 else 0.0
def w4_signals(par,ban=None):
    sig={}; pm=pmask(par)
    for en in range(s0,e0):
        t=en-1
        cand=np.where(LU[t]&~LU[t-1]&main&valid[t]&~ISST[t]&(Cf[t]>=3)
                      &np.isfinite(rp60[t])&(rp60[t]<=0.5)&pm)[0]
        if len(cand)==0: continue
        op=O[en,cand]/Cf[t,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
        if ban is not None and len(keep): keep=np.array([i for i in keep if not ban(en,int(i))])
        if len(keep): sig[en]=keep
    return sig
def run_w4(sig,a,b,cost=0.005,seeds=range(30)):
    ens=sorted(en for en in sig if a<=en<b); runs=[]
    for sd in seeds:
        rng=np.random.default_rng(sd); tl,free=[],a
        for en in ens:
            if en<free: continue
            idx=sig[en][np.isfinite(O[en,sig[en]])]
            if len(idx)==0: continue
            i=int(idx[rng.integers(len(idx))]); x=exit_defer(en,i,en+1)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        taken,free2=[],a
        for en,x,i in tl:
            if en<free2: continue
            f=lot_f(O[en,i])
            if f<=0: continue
            taken.append(dict(en=en,ex=x,i=i,f=f,
                              r=(C[x,i]/O[en,i]-1) if x<=b else (Cf[b,i]/O[en,i]-1),
                              realized=bool(x<=b),cost=cost)); free2=x+1
        eq=np.ones(b-a+1); cap=1.0; ti=0
        tr=sorted(taken,key=lambda z:z["en"]); cur=None
        for tt in range(a,b+1):
            while ti<len(tr) and tr[ti]["en"]==tt: cur=(tr[ti],cap); ti+=1
            if cur is not None:
                z,base=cur
                if tt<min(z["ex"],b+1) and tt<b or (tt==b and not z["realized"]):
                    eq[tt-a]=base*(1-z["f"]+z["f"]*Cf[tt,z["i"]]/O[z["en"],z["i"]])
                elif tt==z["ex"] and z["realized"]:
                    cap=base*(1+z["f"]*(z["r"]-z["cost"])); eq[tt-a]=cap; cur=None
                else: eq[tt-a]=cap
            else: eq[tt-a]=cap
        cap2=1.0
        for z in tr:
            z["cap_entry"]=cap2; z["amt_w"]=cap2*z["f"]
            if z["realized"]: cap2=cap2*(1+z["f"]*(z["r"]-z["cost"]))
        runs.append(dict(seed=sd,terminal=float(eq[-1]),trades=taken,curve=eq))
    return runs
def daily_ret(curves):
    curves=np.atleast_2d(curves); ext=np.hstack([np.ones((len(curves),1)),curves])
    return ext[:,1:]/ext[:,:-1]-1
def mdd_of(cur):
    ext=np.concatenate([[1.0],np.asarray(cur,float)])
    return float((ext/np.maximum.accumulate(ext)-1).min())

# ---- SW assignment ----
def sw_pit(code,sig_day):  # VARYDATE<=signal day latest row; None if none yet
    rows=SW.get(code)
    if not rows: return None
    cand=[r for r in rows if r[0]<=sig_day]
    return cand[-1][1] if cand else None
def sw_snap(code):
    rows=SW.get(code); return rows[-1][1] if rows else None

# ---- active / delisted-proxy status (2571 definitions) ----
def status(code):
    i=code2i[code]; raw=RAW[:,i]; obs=np.where(np.isfinite(raw)&(raw>0))[0]
    if len(obs)==0: return dict(obs_n=0,last=None,stale_td=T,active=False,zero=True)
    l=int(obs[-1])
    return dict(obs_n=len(obs),last=days[l],stale_td=T-1-l,active=bool(l>=T-10),zero=False)
ST={c:status(c) for c in SAMPLE}
def cov_block(codes_):
    n=len(codes_); ok=[c for c in codes_ if c not in FAIL]
    act=[c for c in codes_ if ST[c]["active"]]; act_ok=[c for c in act if c not in FAIL]
    stale60=[c for c in codes_ if ST[c]["stale_td"]>60]; stale60_ok=[c for c in stale60 if c not in FAIL]
    return dict(n=n,ok=len(ok),with_sw=sum(c in WITHSW for c in codes_),
        cov_ok=(sum(c in WITHSW for c in ok)/len(ok) if ok else None),
        active=len(act),active_ok=len(act_ok),
        active_with_sw=sum(c in WITHSW for c in act),
        cov_active_ok=(sum(c in WITHSW for c in act_ok)/len(act_ok) if act_ok else None),
        cov_active_all=(sum(c in WITHSW for c in act)/len(act) if act else None),
        stale60=len(stale60),stale60_ok=len(stale60_ok),
        stale60_with_sw=sum(c in WITHSW for c in stale60),
        cov_stale60_ok=(sum(c in WITHSW for c in stale60_ok)/len(stale60_ok) if stale60_ok else None),
        zero_obs=sum(ST[c]["zero"] for c in codes_))
cov_all=cov_block(SAMPLE)
cov_half={u:cov_block([c for c in SAMPLE if int(c[-1])%2==p]) for u,p in UNIV}
log(f"COVERAGE all n=200 ok={cov_all['ok']} withSW={cov_all['with_sw']} cov_ok={cov_all['cov_ok']:.4f} "
    f"active={cov_all['active']} active_ok={cov_all['active_ok']} cov_active_ok={cov_all['cov_active_ok']:.4f} "
    f"cov_active_all={cov_all['cov_active_all']:.4f} stale60={cov_all['stale60']} stale60_ok={cov_all['stale60_ok']} "
    f"stale60_withSW={cov_all['stale60_with_sw']} zero={cov_all['zero_obs']}")
assert cov_all["active_ok"]==142 and cov_all["with_sw"]==129
assert abs(cov_all["cov_active_ok"]-129/142)<1e-12  # 2571 90.85%
for u in ("odd","even"):
    cb=cov_half[u]
    log(f"COVERAGE {u} n={cb['n']} ok={cb['ok']} withSW={cb['with_sw']} cov_ok={cb['cov_ok']:.4f} "
        f"active={cb['active']} active_ok={cb['active_ok']} cov_active_ok={cb['cov_active_ok']:.4f} "
        f"stale60={cb['stale60']} stale60_withSW={cb['stale60_with_sw']}")

UNMAP="UNMAPPED"
def dist(pairs):
    cnt=Counter(); amt=defaultdict(float)
    for name,cw,aw in pairs: cnt[name]+=cw; amt[name]+=aw
    tot_c=sum(cnt.values()); tot_a=sum(amt.values())
    names=sorted(set(cnt)|set(amt))
    sc={n:(cnt[n]/tot_c if tot_c else 0) for n in names}
    sa={n:(amt[n]/tot_a if tot_a else 0) for n in names}
    mn=[n for n in names if n!=UNMAP]; mc=sum(sc[n] for n in mn); ma=sum(sa[n] for n in mn)
    def hhi(sh,den): return float(sum((sh[n]/den)**2 for n in mn)) if den>0 else float("nan")
    out=dict(n_industries=len(mn),coverage_count=float(mc),coverage_amt=float(ma),
        unmapped_count=float(sc.get(UNMAP,0)),unmapped_amt=float(sa.get(UNMAP,0)),
        hhi_mapped_count=hhi(sc,mc),hhi_mapped_amt=hhi(sa,ma),
        hhi_full_lo_amt=float(sum(sa[n]**2 for n in mn)),
        hhi_full_hi_amt=float(sum(sa[n]**2 for n in mn)+sa.get(UNMAP,0)**2),
        hhi_full_lo_count=float(sum(sc[n]**2 for n in mn)),
        hhi_full_hi_count=float(sum(sc[n]**2 for n in mn)+sc.get(UNMAP,0)**2),
        share_count={n:float(sc[n]) for n in names},share_amt={n:float(sa[n]) for n in names},
        count={n:float(cnt[n]) for n in names})
    out["eff_n_amt"]=float(1/out["hhi_mapped_amt"]) if out["hhi_mapped_amt"]>0 else float("nan")
    if mn:
        ta=max(mn,key=lambda n:sa[n]); tc=max(mn,key=lambda n:sc[n])
        out["max_by_amt"]=dict(industry=ta,share_amt=float(sa[ta]),share_count=float(sc[ta]),
            share_amt_mapped=float(sa[ta]/ma) if ma else float("nan"))
        out["max_by_count"]=dict(industry=tc,share_count=float(sc[tc]),share_amt=float(sa[tc]))
        ranked=sorted(mn,key=lambda n:-sa[n])
        out["top5_amt"]=[dict(industry=n,share_amt=float(sa[n]),share_count=float(sc[n])) for n in ranked[:5]]
        out["top3_share_amt"]=float(sum(sa[n] for n in ranked[:3]))
        out["top5_share_amt"]=float(sum(sa[n] for n in ranked[:5]))
    return out
def log_dist(tag,dd,n):
    if "max_by_amt" not in dd:
        log(f"DIST {tag} n={n} mapped=0 coverage=0 HHI=nan"); return
    log(f"DIST {tag} n={n} industries={dd['n_industries']} cov_cnt={dd['coverage_count']:.4f} "
        f"cov_amt={dd['coverage_amt']:.4f} unmap_amt={dd['unmapped_amt']:.4f} "
        f"HHI_mapped_cnt={dd['hhi_mapped_count']:.4f} HHI_mapped_amt={dd['hhi_mapped_amt']:.4f} "
        f"effN={dd['eff_n_amt']:.2f} HHI_full_amt=[{dd['hhi_full_lo_amt']:.4f},{dd['hhi_full_hi_amt']:.4f}] "
        f"max={dd['max_by_amt']['industry']} share_amt={dd['max_by_amt']['share_amt']:.4f} "
        f"share_amt_mapped={dd['max_by_amt']['share_amt_mapped']:.4f} "
        f"max_cnt={dd['max_by_count']['industry']}/{dd['max_by_count']['share_count']:.4f} "
        f"top3_amt={dd['top3_share_amt']:.4f} top5_amt={dd['top5_share_amt']:.4f}")
    log(f"DIST_TOP5 {tag} "+" ".join(f"{x['industry']}:amt{x['share_amt']:.4f}/cnt{x['share_count']:.4f}" for x in dd["top5_amt"]))

# pilot universe SW distribution (snapshot + PIT at nav start)
pilot_dist={}
for u,p in UNIV:
    sub=[c for c in SAMPLE if int(c[-1])%2==p]
    for mode,fn in (("snap",lambda c:sw_snap(c)),("pit2021",lambda c:sw_pit(c,days[s0-1]))):
        dd=dist([(fn(c) or UNMAP,1.0,1.0) for c in sub]); pilot_dist[f"{u}_{mode}"]=dd
        log_dist(f"pilot_universe_{mode} {u}",dd,len(sub))

EXP_MERGE={"odd":2.1381,"even":2.0583}; EXP_DET={"odd":1.8854,"even":2.2684}
EXP_EQW={"odd":1.3569,"even":1.3691}
REC2547=dict(cold_hhi_amt={"odd":0.0460,"even":0.0446},w4_hhi_amt={"odd":0.0610,"even":0.0693},
             excl_merge_ratio05={"odd":0.7839,"even":0.9355},
             cold_unmapped_amt={"odd":0.6402,"even":0.6311})
results=dict(task="2576 SW active-caliber industry concentration retest (pilot200 only), formal_pass=0",
  panel=dict(T=T,N=N,first=days[0],last=days[-1],nav_start=days[s0],nav_end=days[e0]),
  pilot=dict(n=200,fail=41,ok=159,nosw=30,empty=18,with_sw=129,sw_rows=142,
             coverage_all=cov_all,coverage_half=cov_half,
             note="SW mapping only 2565 pilot200; NOT full 3446; active=last RAW obs>=T-10 (2571); "
                  "stale60=delisted proxy, true delisted status 未核实"),
  rec2547=REC2547,costs=list(COSTS),formal_pass=0,universes={})

for uname,par in UNIV:
    elig=make_elig(par)
    mask=elig&(pct_within(r20,elig)>0.6)&(pct_within(amt_raw,elig)<=0.20)&(pct_within(off60,elig)<=0.2)
    cands=cands_by_entry(mask)
    sig_all=w4_signals(par); sig={en:v for en,v in sig_all.items() if en>s0}
    det_eq,entries=run_cold_det(cands,s0,e0,Hd=10)
    base={}; w4_runs05=None; w4_r={}
    for cost in COSTS:
        runs=run_w4(sig,s0,e0,cost=cost)
        cur=np.array([r["curve"] for r in runs]); w4_r[cost]=daily_ret(cur)
        if cost==0.005: w4_runs05=runs
    for c,cost in enumerate(COSTS):
        r_cold=daily_ret(det_eq[:,c][None,:])[0]
        merged=np.cumprod(1+0.5*r_cold[None,:]+0.5*w4_r[cost],axis=1); fin=merged[:,-1]
        base[str(cost)]=dict(merge_med=float(np.median(fin)),merge_p10=float(np.percentile(fin,10)),
            merge_p90=float(np.percentile(fin,90)),det_cold=float(det_eq[-1,c]),
            det_cold_mdd=mdd_of(det_eq[:,c]),
            w4_med=float(np.median([r["terminal"] for r in run_w4(sig,s0,e0,cost=cost)])) if False else None)
    # w4 medians per cost (reuse runs to avoid recompute divergence: recompute deterministic seeds)
    for cost in COSTS:
        runs=run_w4(sig,s0,e0,cost=cost)
        base[str(cost)]["w4_med"]=float(np.median([r["terminal"] for r in runs]))
        base[str(cost)]["w4_trades_med"]=float(np.median([len(r["trades"]) for r in runs]))
    assert round(EQW[uname]["terminal"],4)==EXP_EQW[uname]
    assert round(base["0.005"]["merge_med"],4)==EXP_MERGE[uname],(uname,base["0.005"])
    assert round(base["0.005"]["det_cold"],4)==EXP_DET[uname]
    log(f"BASELINE {uname} merge_med05={base['0.005']['merge_med']:.4f} det05={base['0.005']['det_cold']:.4f} "
        f"eqw={EQW[uname]['terminal']:.4f} cold_trades={len(entries)} w4_signals={sum(len(v) for v in sig.values())} "
        f"w4_trades_med={base['0.005']['w4_trades_med']:.0f} ASSERT_OK vs2547")
    U=dict(baseline=base,eqw=EQW[uname],cold_trades=len(entries),
           w4_signals=int(sum(len(v) for v in sig.values())))
    # ---- sleeve distributions: full trades with SW-known subset, and pilot-intersect only ----
    def cold_pairs(mode,pilot_only):
        pairs=[]; n_pilot=0
        for e in entries:
            code=codes[e["i"]]; inp=code in SAMPLE
            if inp: n_pilot+=1
            if pilot_only and not inp: continue
            ind=(sw_pit(code,days[e["en"]-1]) if mode=="pit" else sw_snap(code)) or UNMAP
            pairs.append((ind,1.0,e["cap05"]))
        return pairs,n_pilot
    def w4_pairs(mode,pilot_only):
        # per-seed normalised shares then mean across seeds (2547 rule), via weight scaling
        pairs=[]; n_pilot=[]; n_tot=[]
        for r in w4_runs05:
            tr=r["trades"]; n_tot.append(len(tr))
            sub=[z for z in tr if codes[z["i"]] in SAMPLE]; n_pilot.append(len(sub))
            use=sub if pilot_only else tr
            if not use: continue
            tc=sum(1.0 for _ in use); ta=sum(z["amt_w"] for z in use)
            for z in use:
                code=codes[z["i"]]
                ind=(sw_pit(code,days[z["en"]-1]) if mode=="pit" else sw_snap(code)) or UNMAP
                pairs.append((ind,(1.0/tc)/30.0,(z["amt_w"]/ta)/30.0 if ta>0 else 0.0))
        return pairs,float(np.median(n_pilot)),float(np.median(n_tot))
    for sleeve in ("cold","w4"):
        for mode in ("pit","snap"):
            for scope,pilot_only in (("full",False),("pilot",True)):
                if sleeve=="cold":
                    pairs,npil=cold_pairs(mode,pilot_only); n=len(pairs)
                else:
                    pairs,npil,ntot=w4_pairs(mode,pilot_only); n=int(ntot)
                dd=dist(pairs); key=f"dist_{sleeve}_{mode}_{scope}"
                dd["n_pilot_trades_med_or_count"]=float(npil); U[key]=dd
                log_dist(f"{key} {uname}",dd,n)
    # cold contribution by SW industry (pilot-known part)
    contrib=defaultdict(float); contrib_unmap=0.0; contrib_tot=0.0
    for e in entries:
        code=codes[e["i"]]; v=e["cap05"]*e["gross_r"]; contrib_tot+=v
        ind=sw_pit(code,days[e["en"]-1])
        if ind: contrib[ind]+=v
        else: contrib_unmap+=v
    U["cold_contrib_pit"]=dict(total=float(contrib_tot),unmapped=float(contrib_unmap),
        top5=[dict(industry=k,contrib=float(v)) for k,v in sorted(contrib.items(),key=lambda kv:-kv[1])[:5]])
    log(f"CONTRIB cold_pit {uname} total={contrib_tot:.4f} unmapped={contrib_unmap:.4f} "
        f"share_unmapped={contrib_unmap/contrib_tot if contrib_tot else float('nan'):.4f} top="+
        " ".join(f"{k}:{v:.4f}" for k,v in sorted(contrib.items(),key=lambda kv:-kv[1])[:3]))
    # ---- partial exclusion: ban pilot-known members of pilot-subset max industry (PIT) ----
    excl={}
    max_ind={}
    for sleeve in ("cold","w4"):
        dd=U[f"dist_{sleeve}_pit_pilot"]
        max_ind[sleeve]=dd["max_by_amt"]["industry"] if "max_by_amt" in dd else None
    def make_ban(ind):
        if ind is None: return None
        known={c for c in WITHSW if sw_snap(c)==ind}
        return (lambda en,i: codes[i] in known and sw_pit(codes[i],days[en-1])==ind),known
    bans={}; knowns={}
    for sleeve in ("cold","w4"):
        b=make_ban(max_ind[sleeve]); bans[sleeve]=b[0] if b else None
        knowns[sleeve]=sorted(b[1]) if b else []
    log(f"PARTIAL_EXCL {uname} cold_max={max_ind['cold']} known_members={len(knowns['cold'])} "
        f"w4_max={max_ind['w4']} known_members={len(knowns['w4'])} "
        f"(only pilot-known members banned; unknown same-industry stocks remain => attenuated)")
    cands_x=cands_by_entry(mask,ban=bans["cold"])
    det_eq_x,entries_x=run_cold_det(cands_x,s0,e0,Hd=10)
    sig_x_all=w4_signals(par,ban=bans["w4"]); sig_x={en:v for en,v in sig_x_all.items() if en>s0}
    for c,cost in enumerate(COSTS):
        runs_x=run_w4(sig_x,s0,e0,cost=cost)
        cur_x=np.array([r["curve"] for r in runs_x])
        r_cold_x=daily_ret(det_eq_x[:,c][None,:])[0]
        merged_x=np.cumprod(1+0.5*r_cold_x[None,:]+0.5*daily_ret(cur_x),axis=1)
        # single-sleeve-only merged variants
        r_cold=daily_ret(det_eq[:,c][None,:])[0]
        only_cold=np.cumprod(1+0.5*r_cold_x[None,:]+0.5*w4_r[cost],axis=1)
        only_w4=np.cumprod(1+0.5*r_cold[None,:]+0.5*daily_ret(cur_x),axis=1)
        excl[str(cost)]=dict(
            cold_terminal=float(det_eq_x[-1,c]),cold_ratio=float(det_eq_x[-1,c]/det_eq[-1,c]),
            cold_mdd=mdd_of(det_eq_x[:,c]),cold_trades=len(entries_x),
            w4_med=float(np.median([r["terminal"] for r in runs_x])),
            w4_ratio=float(np.median([r["terminal"] for r in runs_x])/base[str(cost)]["w4_med"]),
            w4_trades_med=float(np.median([len(r["trades"]) for r in runs_x])),
            merge_med=float(np.median(merged_x[:,-1])),
            merge_ratio=float(np.median(merged_x[:,-1])/base[str(cost)]["merge_med"]),
            merge_only_cold_excl=float(np.median(only_cold[:,-1])),
            merge_only_w4_excl=float(np.median(only_w4[:,-1])))
        log(f"PARTIAL_EXCL {uname} cost={cost} cold {det_eq[-1,c]:.4f}->{det_eq_x[-1,c]:.4f} "
            f"ratio={excl[str(cost)]['cold_ratio']:.4f} trades {len(entries)}->{len(entries_x)} "
            f"w4med {base[str(cost)]['w4_med']:.4f}->{excl[str(cost)]['w4_med']:.4f} ratio={excl[str(cost)]['w4_ratio']:.4f} "
            f"merge {base[str(cost)]['merge_med']:.4f}->{excl[str(cost)]['merge_med']:.4f} "
            f"ratio={excl[str(cost)]['merge_ratio']:.4f} (2547 sina full-excl ratio05={REC2547['excl_merge_ratio05'][uname]})")
    U["partial_exclusion"]=dict(max_industry=max_ind,known_members=knowns,by_cost=excl,
        note="partial: only pilot-known members banned; ratio attenuated toward 1; "
             "true full SW exclusion terminal 未核实")
    results["universes"][uname]=U
results["pilot_dist"]=pilot_dist
log("GAP full SW mapping missing: remaining 2846 stocks not pulled in this task; "
    "2565 estimate ~100.6min one pass / ~126.5min retry-to-success; fail41 retryable, "
    "nosw30 structural (empty18 mostly stale/delisted-proxy), stale60 SW coverage in pilot = "
    f"{cov_all['stale60_with_sw']}/{cov_all['stale60_ok']} of ok; full two-sleeve SW HHI/max-industry/"
    "full-exclusion terminal = 未核实 until full pull + delisted补源")
log("NOTE diagnostic only, no industry filter, formal_pass=0, no real money")
with open(f"{HERE}/results.json","w") as fh: json.dump(results,fh,ensure_ascii=False,indent=1)
with open(f"{HERE}/output.txt","w") as fh: fh.write("\n".join(LINES)+"\n")
print("DONE")
