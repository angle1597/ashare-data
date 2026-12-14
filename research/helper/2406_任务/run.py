#!/usr/bin/env python3
"""2406 冷门确定性选股对照 (预注册一格, 不试其他排序, 不扫阈值)
唯一改动 vs 2394 冷门62 canonical 8槽: 候选先过滤可成交(t开盘)、剔已持仓后,
  按信号日 s=t-1 的 amt_raw[s] 升序确定性分配空槽 (空槽按槽号升序依次取排序后候选),
  并列按代码字符串 syms 升序; 替代 rng((seed,t)) shuffle 随机抽。
其余 canonical 口径原样: elig/分位(半宇宙内重算)/大盘门above[s](全主板)/8槽各1/8/
  持10日 t+10收盘卖跌停停牌顺延/截尾累乘价P/成本卖出 cap*=(1+r-cost)/T+1可执行。
宇宙: full(参照)+odd/even(代码末位奇偶, 每半单独判定)。
确定性版无种子分布, 事前定义五线适配 (0.5%主判, 明标口径差异不偷换):
  (1)终值线: 确定性单路径终值>1.44 (替代2394种子中位>1.44)
  (2)两段线: 2021-23/2024-26 段终值比均>1 (单路径)
  (3)p10线: 确定性单路径无种子p10, 以槽内bootstrap500次分布p10代 (rng20261211,
     同2394槽内重抽保各槽笔数, 终值=8槽终值均值, 期末未平仓盯市因子固定乘入)
  (4)随机增量线: 确定性终值 - 同半随机对照(elig随机抽)30种子中位 >0.2 (随机对照复跑)
  (5)boot线: 同(3) boot_p10>1  -- 注: (3)(5)同源重复计数, 实为4条独立线, 明标不偷换;
     boot不过则连失两线 (更严, 非放宽)。
验收: 随机抽版(strategy mask rng shuffle 30种子)与随机对照须复现2394数字:
  策略中位 full2.8759/odd1.8033/even2.2007, 随机对照中位 odd0.8757/even0.9612 (@0.5%)。
周t: 确定性单路径 vs0 / vs等权 单值; vs随机对照/vs随机抽版: 与30条种子周收益逐一配对t取中位(p10/p90)。
试验数=预注册1格 (amt_raw升序一排序); 复现跑不计搜索; 参数搜索=0, 其他排序=0, 阈值扫描=0。
数据 cache_full5_v2+bs_aligned_v2 sha assert同2394。纸面, 不动真钱。
"""
import hashlib, json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

HERE=os.path.dirname(os.path.abspath(__file__))
W=os.path.expanduser("~/workspace/18w-work")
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

d=np.load(F1,allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in "OCHLV"]
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(F2,allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool); RAW=bs["close_bs"].astype(float)
AMTBS=bs["amt"].astype(float); T,N=C.shape
yrs=np.array([int(x[:4]) for x in days])
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity=np.array([int(s[-1])%2 for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
s0=days.index("2021-01-04"); e0=days.index("2026-11-30")
COSTS=(0.0025,0.005,0.01); UNIV=[("full",None),("odd",1),("even",0)]
EXP_STRAT={"full":2.8759,"odd":1.8033,"even":2.2007}   # 2394 @0.5% 策略中位
EXP_RAND={"odd":0.8757,"even":0.9612}                  # 2394 @0.5% 随机对照中位
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={e0-s0+1}")
log(f"PARITY main_odd={int((main&(parity==1)).sum())} main_even={int((main&(parity==0)).sum())}")
log("TRIALS preregistered_grid=1 (amt_raw_asc_only) other_sorts=0 threshold_scan=0 param_search=0; reproduction_runs_not_search")
log("DET_RULE sort by amt_raw[s=t-1] asc, tie syms asc, free slots slot-order asc, after tradable filter & held exclusion")
log("FIVE_LINES_DET cost=0.5% terminal>1.44 seg_both>1 p10:=boot_p10>1 (no seed dist, labelled) rand_inc=det-randctrl_med>0.2 boot_p10>1 (p10/boot same source, 4 independent lines)")

def pmask(par): return np.ones(N,bool) if par is None else (parity==par)
def eqw_curve(par):
    m=main&pmask(par)[None,:]&traded&~bad
    mr=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
    return mr,np.cumprod(1+mr[s0:e0+1])
m_gate=main&traded&~bad&(np.arange(T)[:,None]>0)
mret_g=np.array([Rc[t,m_gate[t]].mean() if m_gate[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret_g); ma=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma
EQW={}
for uname,par in UNIV:
    mr,ec=eqw_curve(par); ext=np.concatenate([[1.0],ec]); ey={}
    for y in range(2021,2027):
        idx=[i for i in range(s0,e0+1) if yrs[i]==y]; ey[y]=float(np.prod(1+mr[idx[0]:idx[-1]+1]))
    EQW[uname]=dict(curve=ec,terminal=float(ec[-1]),mdd=float((ext/np.maximum.accumulate(ext)-1).min()),years=ey)
    log(f"EQW {uname} terminal={ec[-1]:.4f} mdd={EQW[uname]['mdd']:.4f} years="+" ".join(f"{y}={ey[y]:.4f}" for y in ey))

Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
amt_raw=rsum(np.where(traded&np.isfinite(AMTBS)&(AMTBS>0),AMTBS/100.0,0.0),20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig_base=(traded&(nhist>=120)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)
           &main&(~ISST)&np.isfinite(RAW)&(RAW>=3)&(amt_raw>0))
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
def cands_by_entry(mask_):
    cands=[None]*T
    for t in range(s0,e0):
        s=t-1
        if not above[s]: continue
        idx=np.where(mask_[s]&tradable_entry[t])[0]
        if len(idx): cands[t]=idx
    return cands

def run_cold(cands_,mode="random",K=8,Hd=10,nsim=30):
    """mode=random: 2394原样 rng((k,t)) shuffle; mode=det: 单路径 amt_raw[s]升序, nsim强制1。"""
    if mode=="det": nsim=1
    nc=len(COSTS); curves=[]; stats_l=[]; ci05=COSTS.index(0.005)
    for k in range(nsim):
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent_adj=[0.0]*K; exd=[0]*K
        eq=np.zeros((e0-s0+1,nc)); ntr=0; slot_fac=[[] for _ in range(K)]
        for t in range(s0,e0+1):
            if t<e0 and cands_[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cands_[t] if int(i) not in held]
                    if mode=="det":
                        cl.sort(key=lambda i:(amt_raw[t-1,i],syms[i]))
                    else:
                        rng=np.random.default_rng((k,t)); rng.shuffle(cl)
                    for j,i in zip(free,cl):
                        hold[j]=i; exd[j]=t+Hd; ent_adj[j]=P[t-1,i]*O[t,i]/Cf[t-1,i]
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==e0):
                    r=P[t,i]/ent_adj[j]-1; cap[j]*=(1+r-np.array(COSTS)); ntr+=1; hold[j]=-1
                    slot_fac[j].append(1+r-COSTS[ci05])
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/ent_adj[j]
            eq[t-s0]=v.sum(0)
        open_mark=[float(P[e0,hold[j]]/ent_adj[j]) if hold[j]>=0 else 1.0 for j in range(K)]
        curves.append(eq)
        stats_l.append(dict(ntr=ntr,slot_fac=slot_fac,open_mark=open_mark,
                            n_open=int(sum(1 for j in range(K) if hold[j]>=0))))
    return np.array(curves),stats_l

def boot_slot(run_stat):
    rng=np.random.default_rng(20261211); slot_terms=[]
    for j,fac in enumerate(run_stat["slot_fac"]):
        fac=np.array(fac)
        if len(fac)==0: slot_terms.append(np.full(500,run_stat["open_mark"][j])); continue
        idx=rng.integers(0,len(fac),size=(500,len(fac)))
        slot_terms.append(np.prod(fac[idx],axis=1)*run_stat["open_mark"][j])
    boot=np.mean(np.array(slot_terms),axis=0)
    return float(np.percentile(boot,10)),float(np.percentile(boot,50)),float(np.percentile(boot,90))

dts=days[s0:e0+1]
wk=pd.Series(dts).str[:4]+"-"+pd.Series(pd.to_datetime(dts)).dt.isocalendar().week.astype(str).str.zfill(2)
GROUPS=list(wk.groupby(wk).indices.values())
def weekly(curves):
    curves=np.atleast_2d(curves); ext=np.hstack([np.ones((len(curves),1)),curves])
    return np.array([[ext[k][idx[-1]+1]/ext[k][idx[0]]-1 for idx in GROUPS] for k in range(len(curves))])
def seg_year_single(cur):
    segs=[]; yrs_out=[]
    for y0,y1 in [(2021,2023),(2024,2026)]:
        idx=[i for i,x in enumerate(dts) if y0<=int(x[:4])<=y1]
        base=cur[idx[0]-1] if idx[0]>0 else 1.0; segs.append(float(cur[idx[-1]]/base))
    for y in range(2021,2027):
        idx=[i for i,x in enumerate(dts) if int(x[:4])==y]
        base=cur[idx[0]-1] if idx[0]>0 else 1.0; yrs_out.append(float(cur[idx[-1]]/base))
    return segs,yrs_out

results=dict(task="2406 冷门确定性选股对照 amt_raw升序预注册一格",nweeks=len(GROUPS),
             trials="preregistered_grid=1 other_sorts=0 threshold_scan=0",
             eqw={u:dict(terminal=EQW[u]["terminal"],mdd=EQW[u]["mdd"]) for u,_ in UNIV},
             rolling_oos="未核实（本项未做滚动样本外）",universes={})
sig_days=list(range(s0-1,e0-1)); gate_open=int(sum(1 for s in sig_days if above[s]))

for uname,par in UNIV:
    pm=pmask(par); elig=elig_base&pm[None,:]
    mask=elig&(pct_within(r20,elig)>0.6)&(pct_within(amt_raw,elig)<=0.2)&(pct_within(off60,elig)<=0.2)
    log(f"FUNNEL {uname} univ_main={int((main&pm).sum())} signal_days={len(sig_days)} "
        f"elig_stockdays={int(sum(elig[s].sum() for s in sig_days))} cand_stockdays={int(sum(mask[s].sum() for s in sig_days))} "
        f"gate_open_days={gate_open}/{len(sig_days)} "
        f"tradable_cand_stockdays={int(sum((mask[s]&tradable_entry[s+1]).sum() for s in sig_days if above[s]))} "
        f"rand_tradable_stockdays={int(sum((elig[s]&tradable_entry[s+1]).sum() for s in sig_days if above[s]))}")
    strat_cands=cands_by_entry(mask); rand_cands=cands_by_entry(elig)
    det_curves,det_st=run_cold(strat_cands,mode="det")
    rnd_curves,rnd_st=run_cold(strat_cands,mode="random")      # 随机抽版复现
    ctrl_curves,ctrl_st=run_cold(rand_cands,mode="random")     # 随机对照
    bp10,bp50,bp90=boot_slot(det_st[0])
    log(f"SELECTED {uname} det_trades={det_st[0]['ntr']} det_open_slots={det_st[0]['n_open']} "
        f"slot_trades={[len(x) for x in det_st[0]['slot_fac']]} "
        f"randpick_trades_med={np.median([x['ntr'] for x in rnd_st]):.0f} ctrl_trades_med={np.median([x['ntr'] for x in ctrl_st]):.0f} "
        f"boot500_p10={bp10:.4f} boot_med={bp50:.4f} boot_p90={bp90:.4f}")
    w_eqw=weekly(EQW[uname]["curve"])[0]
    out=dict(det_trades=det_st[0]["ntr"],det_open_slots=det_st[0]["n_open"],
             boot_p10=bp10,boot_med=bp50,boot_p90=bp90,costs={})
    for ci,cost in enumerate(COSTS):
        det=det_curves[0,:,ci]; term=float(det[-1])
        ext=np.concatenate([[1.0],det]); mdd=float((ext/np.maximum.accumulate(ext)-1).min())
        segs,yrs_out=seg_year_single(det); w=weekly(det)[0]
        t0=float(stats.ttest_1samp(w,0).statistic); te=float(stats.ttest_rel(w,w_eqw).statistic)
        rnd_fin=rnd_curves[:,-1,ci]; ctrl_fin=ctrl_curves[:,-1,ci]
        wr=weekly(ctrl_curves[:,:,ci]); wp=weekly(rnd_curves[:,:,ci])
        tr=[float(stats.ttest_rel(w,wr[k]).statistic) for k in range(len(wr))]
        tp=[float(stats.ttest_rel(w,wp[k]).statistic) for k in range(len(wp))]
        rec=dict(det_terminal=term,mdd=mdd,segs=segs,yrs=yrs_out,
                 wk_t_vs0=t0,wk_t_vsEQW=te,eqw_terminal=EQW[uname]["terminal"],
                 diff_vs_eqw=term-EQW[uname]["terminal"],ratio_vs_eqw=term/EQW[uname]["terminal"],
                 randpick_med=float(np.median(rnd_fin)),randpick_p10=float(np.percentile(rnd_fin,10)),
                 randpick_p90=float(np.percentile(rnd_fin,90)),
                 det_minus_randpick_med=term-float(np.median(rnd_fin)),
                 det_pctile_in_randpick=float((rnd_fin<term).mean()),
                 randctrl_med=float(np.median(ctrl_fin)),randctrl_p10=float(np.percentile(ctrl_fin,10)),
                 randctrl_p90=float(np.percentile(ctrl_fin,90)),
                 rand_inc=term-float(np.median(ctrl_fin)),
                 wk_t_vsRANDCTRL_med=float(np.median(tr)),wk_t_vsRANDCTRL_p10=float(np.percentile(tr,10)),
                 wk_t_vsRANDCTRL_p90=float(np.percentile(tr,90)),
                 wk_t_vsRANDPICK_med=float(np.median(tp)))
        out["costs"][str(cost)]=rec
        log(f"DET {uname} cost={cost} terminal={term:.4f} mdd={mdd:.4f} seg21-23={segs[0]:.4f} seg24-26={segs[1]:.4f} "
            f"yrs="+",".join(f"{2021+i}:{y:.4f}" for i,y in enumerate(yrs_out))+
            f" wk_t_vs0={t0:.3f} wk_t_vsEQW={te:.3f} eqw={rec['eqw_terminal']:.4f} diff_vs_eqw={rec['diff_vs_eqw']:+.4f} ratio_vs_eqw={rec['ratio_vs_eqw']:.4f} "
            f"randpick_med={rec['randpick_med']:.4f} randpick_p10={rec['randpick_p10']:.4f} randpick_p90={rec['randpick_p90']:.4f} "
            f"det_minus_randpick_med={rec['det_minus_randpick_med']:+.4f} det_pctile_in_randpick={rec['det_pctile_in_randpick']:.3f} "
            f"randctrl_med={rec['randctrl_med']:.4f} randctrl_p10={rec['randctrl_p10']:.4f} randctrl_p90={rec['randctrl_p90']:.4f} "
            f"rand_inc={rec['rand_inc']:+.4f} wk_t_vsRANDCTRL_med={rec['wk_t_vsRANDCTRL_med']:.3f} "
            f"wk_t_vsRANDCTRL_p10={rec['wk_t_vsRANDCTRL_p10']:.3f} wk_t_vsRANDCTRL_p90={rec['wk_t_vsRANDCTRL_p90']:.3f} "
            f"wk_t_vsRANDPICK_med={rec['wk_t_vsRANDPICK_med']:.3f}")
    # 验收复现
    rp05=out["costs"]["0.005"]["randpick_med"]; rc05=out["costs"]["0.005"]["randctrl_med"]
    ok_s=abs(rp05-EXP_STRAT[uname])<0.00015
    log(f"REPRO {uname} randpick_med05={rp05:.4f} exp2394={EXP_STRAT[uname]:.4f} match={ok_s} "+
        (f"randctrl_med05={rc05:.4f} exp2394={EXP_RAND[uname]:.4f} match={abs(rc05-EXP_RAND[uname])<0.00015}" if uname in EXP_RAND else f"randctrl_med05={rc05:.4f}"))
    assert ok_s, f"2394 reproduction FAIL {uname}"
    if uname in EXP_RAND: assert abs(rc05-EXP_RAND[uname])<0.00015
    r05=out["costs"]["0.005"]
    lines=dict(terminal=r05["det_terminal"]>1.44,
               seg=r05["segs"][0]>1 and r05["segs"][1]>1,
               p10_boot_sub=bp10>1,
               rand=r05["rand_inc"]>0.2,
               boot=bp10>1)
    out["five_lines_det"]=lines; out["five_pass"]=int(sum(lines.values()))
    log(f"FIVE_DET {uname} lines={lines} pass={out['five_pass']}/5 (p10/boot same-source labelled)")
    results["universes"][uname]=out

o,e=results["universes"]["odd"]["five_pass"],results["universes"]["even"]["five_pass"]
verdict=("确定性两半仍过五线: 随机抽不是隐藏支柱" if o==5 and e==5
         else "确定性任一半不过: 候选依赖随机抽/排序敏感, 降级标注只写文件")
log(f"VERDICT odd={o}/5 even={e}/5 full_ref={results['universes']['full']['five_pass']}/5 {verdict}")
results["verdict"]=verdict
log("ROLLING_OOS 未核实（本项未做滚动样本外）"); log("DONE")
with open(f"{HERE}/results.json","w") as fh: json.dump(results,fh,ensure_ascii=False,indent=2)
with open(f"{HERE}/output.txt","w") as fh: fh.write("\n".join(LINES)+"\n")
print(f"WROTE {HERE}/output.txt {HERE}/results.json")
