"""P1-P5 伪实盘回放 (Hark 2026-12-12 09:10 最高优先).
冻结三腿规则(全部继承既有定稿, 零新参数搜索):
 冷门A(62/522): elig=主板&traded&nhist>=120&Cf>=3&~isST&bad60==0; mask=pr(r20)>0.6
   &po(off60)<=0.2&pa(amt20=Cf*V20均)<=0.2; 门=主板等权lvl>MA20(信号日);
   信号t-1收盘->t收盘买(剔t封涨停luS/停牌), K=8槽随机抽(种子0..29), 持10日收盘卖,
   跌停/停牌顺延; 成本往返0.5%(另报0.25/1%).
 W4(514/523): 前日首板涨停(R>=9.5%)&前2日未涨停&主板&~isST&Cf>=3&rp60<=0.5;
   次日开盘落前收[0.96,0.97]买(单票1万整手占比f), 次日收盘卖, 跌停/停牌顺延;
   单槽非重叠, 同日多信号随机抽1(种子0..29).
 恐慌腿(11 panic-only): 恐慌日t=全市场valid&~isST跌停(R<=-9.5%)>=50家;
   t+1收盘买 r20分位+量比分位(vr=V5/V60)rank-sum最低者, K=3槽确定性top,
   剔入场日R>=9.5%/无价, 持10日收盘卖跌停顺延.
P2回放: 入场2025-07-01..面板末日(v2面板至2026-12-08+parquet补12-09;
 12-10/12-11全市场日线缺失未核实, 不爬新源, 回放截到2026-12-09并明示).
P3: 9y面板(cache_full5_9y+bs_aligned_9y) 2018-01-02..2020-12-31同规则直跑.
诚实标注: 规则系2021-2026全样本筛选后冻结, 2025-07后与2018-20均非真样本外
 (选择时已见全期结果), 只能称伪实盘/伪OOS. 纸面研究, 不下单.
需pyarrow(/tmp/pylibs)仅为补12-09; 无则截到12-08.
"""
import os, sys, json, hashlib, time, datetime as dt
sys.path.insert(0, "/tmp/pylibs")
import numpy as np, pandas as pd
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
MAIN3 = ("600","601","603","605","000","001","002","003")
COSTS = [0.0025, 0.005, 0.01]

def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

class Panel:
    def __init__(self, cache, bsfile, extend_parquet=False):
        d = np.load(cache, allow_pickle=False)
        self.O,self.C,self.H,self.L,self.V = (d[k].astype(float) for k in "OCHLV")
        self.days = [str(x)[:10] for x in d["days"]]; self.syms = [str(s) for s in d["syms"]]
        b = np.load(bsfile, allow_pickle=False)
        assert list(b["days"])==list(d["days"]) and list(b["syms"])==list(d["syms"])
        self.ISST = b["isST"].astype(bool); self.AMT = b["amt"].astype(float)
        self.files = [cache, bsfile]
        if extend_parquet:
            pq_path = f"{W}/data/daily_bs.parquet"
            try:
                import pyarrow.parquet as pq
                tab = pq.ParquetFile(pq_path).read(
                    columns=["date","code","open","high","low","close","volume","tradestatus","isST"]).to_pandas()
                ext = sorted(x for x in set(tab.date) if x > self.days[-1])
                sidx = {s:i for i,s in enumerate(self.syms)}; N = len(self.syms)
                for ed in ext:
                    sub = tab[tab.date==ed].copy(); sub["sym"] = sub.code.str.replace(".","",regex=False)
                    sub = sub[sub.sym.isin(sidx)]; jj = np.array([sidx[s] for s in sub.sym])
                    def row(col, div=1.0):
                        r = np.full(N, np.nan); r[jj] = sub[col].values.astype(float)/div; return r[None,:]
                    self.O=np.vstack([self.O,row("open")]); self.H=np.vstack([self.H,row("high")])
                    self.L=np.vstack([self.L,row("low")]); self.C=np.vstack([self.C,row("close")])
                    self.V=np.vstack([self.V,np.nan_to_num(row("volume",100.0))])
                    st=np.zeros((1,N),bool); st[0,jj]=sub.isST.values.astype(bool)
                    self.ISST=np.vstack([self.ISST,st])
                    amt=np.full((1,N),np.nan); amt[0,jj]=sub.close.values*sub.volume.values
                    self.AMT=np.vstack([self.AMT,amt]); self.days.append(ed)
                    print(f"EXTEND {ed} matched={len(sub)}/{N}")
                self.files.append(pq_path)
            except Exception as e:
                print(f"EXTEND_FAIL {e} (panel ends {self.days[-1]}, unverified beyond)")
        self.build()
    def build(self):
        C,O,H,L,V = self.C,self.O,self.H,self.L,self.V
        self.T,self.N = C.shape; self.di = {x:i for i,x in enumerate(self.days)}
        self.main = np.array([s[-6:][:3] in MAIN3 for s in self.syms])
        self.traded = np.isfinite(C) & (np.nan_to_num(V)>0)
        Cf = C.copy()
        for t in range(1,self.T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
        self.Cf = Cf
        R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
        self.R = R; self.bad = np.abs(R)>0.25
        Rc = np.where(self.bad,0.0,R); self.Rc = Rc
        self.valid = np.isfinite(C) & ~self.bad
        Hf = np.where(np.isfinite(H),H,Cf); Lf = np.where(np.isfinite(L),L,Cf)
        self.luS = self.traded & (R>=0.095) & (Cf>=Hf*0.999)
        self.dnS = self.traded & (R<=-0.095) & (Cf<=Lf*1.001)
        self.LU = self.valid & (R>=0.095); self.LD = self.valid & (R<=-0.095)
        def rsum(x,w):
            cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
        self.rsum = rsum
        bad60 = rsum(self.bad,61)
        AMTc = np.where(self.traded, Cf*np.nan_to_num(V), 0.0)
        amt20 = rsum(AMTc,20)/20
        r20 = np.full_like(C,np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1; self.r20=r20
        from numpy.lib.stride_tricks import sliding_window_view as sw
        hi60 = np.full_like(C,np.nan)
        if self.T>=60: hi60[59:] = np.nanmax(sw(Hf,60,axis=0),axis=2)
        off60 = Cf/hi60-1; nhist = np.cumsum(self.traded,0)
        elig = self.main & self.traded & (nhist>=120) & (Cf>=3) & (~self.ISST) & (bad60==0) \
               & np.isfinite(r20) & np.isfinite(off60) & (amt20>0)
        self.elig = elig
        def pct(x,el):
            P_=np.full_like(x,np.nan)
            for t in range(self.T):
                idx=np.where(el[t])[0]
                if len(idx)<300: continue
                o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
            return P_
        pr,pa,po = pct(r20,elig), pct(amt20,elig), pct(off60,elig)
        self.maskA = elig & (pr>0.6) & (po<=0.2) & (pa<=0.2)
        self.P = np.cumprod(1+Rc,axis=0)
        m_ = self.main & self.traded & ~self.bad & (np.arange(self.T)[:,None]>0)
        mret = np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(self.T)])
        lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values
        self.above = lvl>ma20; self.mret=mret
        # W4 rp60
        H60 = pd.DataFrame(H).rolling(60,min_periods=1).max().values
        L60 = pd.DataFrame(L).rolling(60,min_periods=1).min().values
        self.rp60 = (Cf-L60)/np.maximum(H60-L60,1e-12)
        # panic features (11口径: amt=bs amt, vr=V5/V60 valid均值)
        csA=np.cumsum(np.where(self.valid,self.AMT,0.),axis=0)
        cnA=np.cumsum(self.valid.astype(float),axis=0)
        csV=np.cumsum(np.where(self.valid,V,0.),axis=0)
        V5=np.full_like(C,np.nan); V60=np.full_like(C,np.nan)
        V5[5:]=(csV[5:]-csV[:-5])/np.maximum(cnA[5:]-cnA[:-5],1)
        V60[60:]=(csV[60:]-csV[:-60])/np.maximum(cnA[60:]-cnA[:-60],1)
        self.vr = V5/V60
        self.nDN = (self.LD & ~self.ISST & self.valid).sum(1)
        self.nDN_main = (self.LD & ~self.ISST & self.valid & self.main[None,:]).sum(1)
        print(f"PANEL {self.days[0]}..{self.days[-1]} T={self.T} N={self.N} main={int(self.main.sum())}")

# ---------- engines: window [a,b] entry days inclusive, forced mark-close at b ----------
def run_cold(p,a,b,cost,seed):
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
    eq=np.zeros(b-a+1); trades=[]; orders=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.traded[t,i] and not p.dnS[t,i]) or t==b):
                r=p.P[t,i]/p.P[ent[j],i]-1; cap[j]*=(1+r-cost)
                trades.append(dict(leg="cold",sym=p.syms[i],signal=p.days[ent[j]-1],entry=p.days[ent[j]],
                    exit=p.days[t],entry_px=round(float(p.Cf[ent[j],i]),4),exit_px=round(float(p.Cf[t,i]),4),
                    gross=round(float(r),6),net=round(float(r-cost),6),forced=int(t==b and t<exd[j])))
                hold[j]=-1
        if t<b and p.above[t-1]:
            cand=np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            free=[j for j in range(K) if hold[j]<0]; held={h for h in hold if h>=0}
            cl=[int(i) for i in cand if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                for j,i in zip(free,pick):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+10
                    orders.append(dict(date=p.days[t],leg="cold",sym=p.syms[i],action="buy_close",
                                       signal=p.days[t-1],cand_n=len(cl)))
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*p.P[t,hold[j]]/p.P[ent[j],hold[j]]
        eq[t-a]=v.sum()
    return eq,trades,orders

def w4_events(p,a,b):
    by={}
    for en in range(max(a,2),b):
        cnd=np.where(p.LU[en-1]&~p.LU[en-2]&p.main&p.valid[en-1]&~p.ISST[en-1]
                     &(p.Cf[en-1]>=3)&np.isfinite(p.rp60[en-1])&(p.rp60[en-1]<=0.5))[0]
        lst=[]
        for i in cnd:
            if not np.isfinite(p.O[en,i]) or p.O[en,i]<=0: continue
            op=p.O[en,i]/p.Cf[en-1,i]
            if not (0.96<=op<=0.97): continue
            x=en+1
            while x<p.T and (not np.isfinite(p.C[x,i]) or (p.valid[x,i] and p.R[x,i]<=-0.095)): x+=1
            if x>=p.T or x>b and False: pass
            if x>=p.T: continue
            lst.append((int(i),float(op),x))
        if lst: by[en]=lst
    return by

def run_w4(p,a,b,cost,seed,by):
    rng=np.random.default_rng(seed); cap=1.0; eq=np.ones(b-a+1); trades=[]; orders=[]
    cur=None; free_after=-1  # 入场日须>上一笔卖出日(卖出在收盘,次日开盘才可再买,同514篮子)
    for t in range(a,b+1):
        if cur and t>=cur[2]:
            i,en,x,px,f=cur; r=p.Cf[x,i]/px-1; cap*=(1+f*(r-cost))
            trades.append(dict(leg="w4",sym=p.syms[i],signal=p.days[en-1],entry=p.days[en],exit=p.days[x],
                entry_px=round(float(px),4),exit_px=round(float(p.Cf[x,i]),4),gross=round(float(r),6),
                net=round(float(r-cost),6),forced=0))
            free_after=x; cur=None
        if cur is None and t>free_after and t in by and t<b:
            lst=by[t]; i,op,x=lst[int(rng.choice(len(lst)))]
            px=p.O[t,i]; sh=int(10000//(px*100))*100; f=sh*px/10000 if sh>0 else 0.0
            if x>b: x=b  # 回放末日强制估值平仓(标forced)
            cur=(i,t,x,px,f)
            orders.append(dict(date=p.days[t],leg="w4",sym=p.syms[i],action="buy_open_band",
                               signal=p.days[t-1],cand_n=len(lst)))
        eq[t-a]=cap*(1+cur[4]*(p.Cf[t,cur[0]]/cur[3]-1)) if cur else cap
    if cur:
        i,en,x,px,f=cur; r=p.Cf[b,i]/px-1
        trades.append(dict(leg="w4",sym=p.syms[i],signal=p.days[en-1],entry=p.days[en],exit=p.days[b],
            entry_px=round(float(px),4),exit_px=round(float(p.Cf[b,i]),4),gross=round(float(r),6),
            net=round(float(r-cost),6),forced=1))
        eq[-1]=cap*(1+f*(r-cost))
    return eq,trades,orders

def panic_picks(p,t):
    U=p.main&p.valid[t]&~p.ISST[t]&(p.Cf[t]>=3)&np.isfinite(p.r20[t])&np.isfinite(p.vr[t])
    def qr(X):
        out=np.full(p.N,np.nan); idx=np.where(U&np.isfinite(X))[0]
        if len(idx): out[idx]=(np.argsort(np.argsort(X[idx]))+0.5)/len(idx)
        return out
    score=np.where(U,qr(p.r20[t])+qr(p.vr[t]),np.inf)
    return [int(i) for i in np.argsort(score) if np.isfinite(score[i])]

def run_panic(p,a,b,cost,seed=0):
    K=3; cap=np.full(K,1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
    eq=np.zeros(b-a+1); trades=[]; orders=[]; panic_days=[]
    for t in range(a,b+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j] and ((p.valid[t,i] and p.R[t,i]>-0.095) or t==b):
                r=p.Cf[t,i]/p.Cf[ent[j],i]-1; cap[j]*=(1+r-cost)
                trades.append(dict(leg="panic",sym=p.syms[i],signal=p.days[ent[j]-1],entry=p.days[ent[j]],
                    exit=p.days[t],entry_px=round(float(p.Cf[ent[j],i]),4),exit_px=round(float(p.Cf[t,i]),4),
                    gross=round(float(r),6),net=round(float(r-cost),6),forced=int(t==b and t<exd[j])))
                hold[j]=-1
        if t<b and t-1>=0 and p.nDN[t-1]>=50:
            panic_days.append(p.days[t-1])
            free=[j for j in range(K) if hold[j]<0]
            if free:
                pool=[i for i in panic_picks(p,t-1) if np.isfinite(p.C[t,i]) and p.R[t,i]<0.095
                      and i not in {h for h in hold if h>=0}]
                for j,i in zip(free,pool[:len(free)]):
                    hold[j]=int(i); ent[j]=t; exd[j]=t+10
                    orders.append(dict(date=p.days[t],leg="panic",sym=p.syms[i],action="buy_close",
                                       signal=p.days[t-1],cand_n=len(pool)))
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*p.Cf[t,hold[j]]/p.Cf[ent[j],hold[j]]
        eq[t-a]=v.sum()
    return eq,trades,orders,panic_days

def summ(eq):
    pk=np.maximum.accumulate(eq)
    return dict(term=float(eq[-1]),mdd=float((eq/pk-1).min()))

def run_window(p,a,b,label):
    print(f"== {label} {p.days[a]}..{p.days[b]} ndays={b-a+1}")
    by=w4_events(p,a,b)
    out={}
    for leg in ("cold","w4","panic"):
        for cost in COSTS:
            eqs=[]; tr0=None; od0=None; pdays=None
            seeds=range(30) if leg in ("cold","w4") else [0]
            for sd in seeds:
                if leg=="cold": eq,tr,od=run_cold(p,a,b,cost,sd)
                elif leg=="w4": eq,tr,od=run_w4(p,a,b,cost,sd,by)
                else: eq,tr,od,pdays=run_panic(p,a,b,cost,sd)
                eqs.append(eq)
                if sd==0: tr0,od0=tr,od
            eqs=np.array(eqs); fins=eqs[:,-1]
            mdds=np.array([summ(e)["mdd"] for e in eqs])
            out[f"{leg}@{cost}"]=dict(term_med=float(np.median(fins)),term_p10=float(np.percentile(fins,10)),
                term_p90=float(np.percentile(fins,90)),mdd_med=float(np.median(mdds)),
                ntrades_seed0=len(tr0),win_seed0=float(np.mean([t["net"]>0 for t in tr0])) if tr0 else None,
                net_mean_seed0=float(np.mean([t["net"] for t in tr0])) if tr0 else None)
            print(f"{label} {leg} cost={cost}: term_med={np.median(fins):.4f} p10={np.percentile(fins,10):.4f} "
                  f"p90={np.percentile(fins,90):.4f} mdd_med={np.median(mdds):.4f} ntr0={len(tr0)}")
            if cost==0.005:
                out[leg+"_eq_med"]=np.median(eqs,axis=0); out[leg+"_eq_seed0"]=eqs[0]
                out[leg+"_trades"]=tr0; out[leg+"_orders"]=od0
                if pdays is not None: out["panic_days"]=pdays
    # combo = 三腿等权日再平衡近似: 日收益均值
    rets=np.array([np.diff(np.log(np.maximum(out[l+"_eq_med"],1e-12))) for l in ("cold","w4","panic")])
    combo=np.concatenate([[1.0],np.exp(np.cumsum(rets.mean(0)))])
    out["combo_eq"]=combo
    print(f"{label} combo3leg_equal_daily: term={combo[-1]:.4f} mdd={summ(combo)['mdd']:.4f}")
    # 等权对照(主板日均收益, 无成本)
    ew=np.concatenate([[1.0],np.cumprod(1+p.mret[a+1:b+1])])
    out["ew_eq"]=ew
    print(f"{label} EW_main_gross: term={ew[-1]:.4f} mdd={summ(ew)['mdd']:.4f}")
    return out

def main():
    frozen={
      "frozen_at":"2026-12-12","train_window_claimed":"2021-01..2025-06",
      "honesty":"rules were selected with full 2021-2026 sample knowledge; freeze is prospective only, replay/pre2021 are pseudo-OOS not true OOS",
      "cost_roundtrip":0.005,"cost_sensitivity":[0.0025,0.01],
      "universe":"main board 600/601/603/605/000/001/002/003, point-in-time isST, price>=3, delisted kept in panel (coverage unverified for 2018-20)",
      "cold_A":{"source":"62/522","elig":"traded,nhist>=120,Cf>=3,~isST,bad60==0","mask":"pct(r20)>0.6 & pct(off60)<=0.2 & pct(amt20)<=0.2",
        "gate":"main EW level>MA20 on signal day","entry":"signal t-1 close -> buy t close, skip sealed limit-up/suspended",
        "slots":8,"pick":"random among candidates, seeds 0-29, seed0 trades reported","hold_days":10,"exit":"close, limit-down/suspended defer"},
      "w4_firstboard_lowopen":{"source":"514/523","signal":"prev day limit-up(R>=9.5%), no limit-up 2 days ago, ~isST, Cf>=3, rp60<=0.5",
        "entry":"next open in [0.96,0.97]x prev close","size":"single slot, 10000 CNY whole-lot fraction f",
        "exit":"next close, limit-down/suspended defer","pick":"random 1 among same-day, seeds 0-29"},
      "panic_leg":{"source":"11 panic-only","trigger":"limit-down count (valid,~isST, all boards) >=50 on day t",
        "pick":"lowest pct(r20)+pct(vr=V5/V60) rank-sum, main,~isST,Cf>=3","entry":"t+1 close, skip R>=9.5%/no price",
        "slots":3,"hold_days":10,"exit":"close, limit-down/suspended defer"},
      "no_change_rule":"any parameter change = new frozen version, replay restarts"}
    with open(f"{OUT}/frozen_rules.json","w") as f: json.dump(frozen,f,ensure_ascii=False,indent=2)
    print("FROZEN_RULES written", json.dumps(frozen,ensure_ascii=False)[:200])

    p=Panel(f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", extend_parquet=True)
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a=p.di["2025-07-01"]; b=len(p.days)-1
    print(f"REPLAY_TARGET 2025-07-01..2026-12-11 ACTUAL {p.days[a]}..{p.days[b]} missing 2026-12-10,2026-12-11 unverified")
    rep=run_window(p,a,b,"P2_REPLAY")
    dates=p.days[a:b+1]
    nav=pd.DataFrame({"date":dates,"cold_med":rep["cold_eq_med"],"w4_med":rep["w4_eq_med"],
        "panic":rep["panic_eq_med"],"combo3":rep["combo_eq"],"ew_main_gross":rep["ew_eq"]})
    nav.to_csv(f"{OUT}/daily_nav.csv",index=False)
    trades=rep["cold_trades"]+rep["w4_trades"]+rep["panic_trades"]
    pd.DataFrame(trades).to_csv(f"{OUT}/trades_seed0.csv",index=False)
    orders=rep["cold_orders"]+rep["w4_orders"]+rep["panic_orders"]
    pd.DataFrame(orders).to_csv(f"{OUT}/orders_seed0.csv",index=False)
    print(f"P2 panic_days_in_window={rep.get('panic_days')}")
    print(f"P2 trades_seed0 cold={len(rep['cold_trades'])} w4={len(rep['w4_trades'])} panic={len(rep['panic_trades'])} orders={len(orders)} nav_rows={len(nav)}")
    # 逐月
    nav["ym"]=nav.date.str[:7]
    for ym,g in nav.groupby("ym"):
        print(f"P2_MONTH {ym} cold={g.cold_med.iloc[-1]:.4f} w4={g.w4_med.iloc[-1]:.4f} panic={g.panic.iloc[-1]:.4f} combo={g.combo3.iloc[-1]:.4f} ew={g.ew_main_gross.iloc[-1]:.4f}")

    p9=Panel(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
    for f in p9.files: print(f"MANIFEST9Y {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a3=p9.di.get("2018-01-02",0); b3=max(i for i,d in enumerate(p9.days) if d<="2020-12-31")
    pre=run_window(p9,a3,b3,"P3_PRE2021")
    nav3=pd.DataFrame({"date":p9.days[a3:b3+1],"cold_med":pre["cold_eq_med"],"w4_med":pre["w4_eq_med"],
        "panic":pre["panic_eq_med"],"combo3":pre["combo_eq"],"ew_main_gross":pre["ew_eq"]})
    nav3.to_csv(f"{OUT}/daily_nav_pre2021.csv",index=False)
    pd.DataFrame(pre["cold_trades"]+pre["w4_trades"]+pre["panic_trades"]).to_csv(f"{OUT}/trades_pre2021_seed0.csv",index=False)
    print(f"P3 panic_days={pre.get('panic_days')}")
    # 全期滚动12月最大值(2021-2026, 三腿中位曲线, seed med) 供P5
    af=p.di["2021-01-04"]; bf=max(i for i,d in enumerate(p.days) if d<="2026-11-30")
    full=run_window(p,af,bf,"FULL21-26")
    for leg in ("cold","w4","panic"):
        eq=full[leg+"_eq_med"]; roll=eq[242:]/eq[:-242]
        k=int(np.argmax(roll))
        print(f"P5_ROLL12M {leg} max={roll[k]:.4f} window_end={p.days[af+242+k]} min={roll.min():.4f}")
    print(f"P5_ROLL12M combo max={np.max(full['combo_eq'][242:]/full['combo_eq'][:-242]):.4f} ew max={np.max(full['ew_eq'][242:]/full['ew_eq'][:-242]):.4f}")
    # P5 解析: n笔/年, 每笔净边际e, 全仓单票连乘到10x所需e; 胜率w盈亏比b: (1+b*w... ) 用几何: w*ln(1+g)+(1-w)*ln(1-l)
    for n in (12,25,50,100,200,242):
        print(f"P5_MATH trades_per_year={n} required_net_edge_per_trade_fullsize={10**(1/n)-1:.4f} "
              f"halfsize={2*(10**(1/n)-1):.4f} quartersize={4*(10**(1/n)-1):.4f}")
    for w_,g,l in [(0.55,0.10,0.05),(0.6,0.10,0.05),(0.5,0.20,0.05),(0.55,0.05,0.03),(0.65,0.05,0.03)]:
        geo=np.exp(w_*np.log(1+g)+(1-w_)*np.log(1-l))-1
        nreq=np.log(10)/np.log(1+geo) if geo>0 else float('inf')
        print(f"P5_MATH win={w_} avg_win={g} avg_loss={l} geo_edge={geo:.4f} trades_needed_for_10x={nreq:.1f}")
    summary={k:v for k,v in rep.items() if isinstance(v,dict)}
    summary_pre={k:v for k,v in pre.items() if isinstance(v,dict)}
    json.dump({"replay":summary,"pre2021":summary_pre,
               "replay_window":[dates[0],dates[-1]],"missing":["2026-12-10","2026-12-11"]},
              open(f"{OUT}/summary.json","w"),ensure_ascii=False,indent=2,default=str)
    print("TRIALS 0 new parameter sets (3 frozen legs x3 costs x2 windows + full-period roll12m diagnostic); rule family historically ~15000 sets (unverified count)")
    print("NOTE pseudo-OOS only: rules selected knowing 2021-2026 outcomes; 12-10/11 missing unverified; "
          "dividend adjustment unverified; slippage beyond 0.5% unverified; 2018-20 universe survivorship unverified. Paper only, no orders.")
    print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")

if __name__=="__main__": main()
