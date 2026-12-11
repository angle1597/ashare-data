#!/usr/bin/env python3
"""Item 370: rule-62 2026 loss attribution: by month / industry(proxy) / gate
on-off; noise vs failure with statistical criteria.
Frozen 62 engine (cf 349): main board incl delisted, PIT isST excluded,
listed>=120d, close>=3, no |R|>25% prior 60d; signal t-1 G1 r20 pct>0.6 /
G2 amt20 pct<=0.2 / G3 off60 pct<=0.2; G4 entry-day main-board EW level >
20d MA (gate); buy t close (traded, not sealed LU), hold 10d, sell close
(sealed LD/suspension defer), 8 slots, seeds 0..29, costs 0.25/0.5/1%.
Full window 2021-01-04..2026-11-30; 2026 fresh-start paper to 2026-12-08
(343 calibre). Industry: Shenwan L1 UNVERIFIED; proxy=Sina48 current
snapshot 2026-12-11 non-PIT (346), unmapped kept separate, NOT an industry.
Noise tests (pre-registered here, no param search): (A) event-layer
day-cluster permutation vs pre-2026 entry days; (B) historical rolling
windows of same length as 2026 fresh window, standalone median terminal;
(C) monthly sign count vs historical negative-month rate (binomial);
(D) 2026 weekly excess t vs EW. Gate counterfactuals are diagnostics,
not new rules. Paper only, no orders."""
import os, hashlib, datetime as dt, time, json
import numpy as np, pandas as pd
from scipy import stats
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}",flush=True)
IND=None
for cand in (os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv"),
             os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-291/sina_industry_members.csv")):
    if os.path.exists(cand): IND=cand; break
print(f"INPUT industry_proxy_csv={IND} sha256={hashlib.sha256(open(IND,'rb').read()).hexdigest()}")
print("INDUSTRY shenwan_L1=UNVERIFIED proxy=Sina48_current_snapshot_2026-12-11_nonPIT_survivorship_bias")
d=np.load(f"{W}/data/cache_full5_v2.npz",allow_pickle=True)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=True)
assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
print(f"DATA T={T} N={N} days {days[0]}..{days[-1]}")
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61)
AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan)
with np.errstate(all="ignore"):
    hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
P=np.cumprod(1+Rc,axis=0)
m=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
S=days.index(next(x for x in days if x>="2021-01-04"))
E=max(i for i,x in enumerate(days) if x<="2026-11-30")
S26=days.index(next(x for x in days if x>="2026-01-01")); E26=T-1
print(f"WINDOW full {days[S]}..{days[E]} ({E-S+1}d) 2026fresh {days[S26]}..{days[E26]} ({E26-S26+1}d) "
      f"gate_open_full={int(above[S:E+1].sum())}/{E-S+1} gate_open_2026={int(above[S26:E26+1].sum())}/{E26-S26+1}")
exec_t=traded&~luS&elig
cand=[None]*T
for t in range(S,T):
    idx=np.where(mask[t-1]&exec_t[t])[0]
    if len(idx): cand[t]=idx
print(f"FUNNEL elig_per_day={elig[S-1:E].sum()/(E-S):.1f} mask62_per_day={mask[S-1:E].sum()/(E-S):.2f} "
      f"cand_total_full={sum(len(cand[t]) for t in range(S,E+1) if cand[t] is not None)} "
      f"cand_2026_gateopen={sum(len(cand[t]) for t in range(S26,E26+1) if above[t] and cand[t] is not None)} "
      f"cand_2026_gateclosed={sum(len(cand[t]) for t in range(S26,E26+1) if not above[t] and cand[t] is not None)}")

# industry proxy map
mem=pd.read_csv(IND,dtype=str)
mem=mem[mem.sector_name!="次新股"]
code2sec=dict(zip(mem.code.str[-6:],mem.sector_name))
sec_of=np.array([code2sec.get(s[-6:],"UNMAPPED") for s in syms])
print(f"INDUSTRY proxy_rows_excl_xingu={len(mem)} sectors={mem.sector_name.nunique()} "
      f"panel_mapped={int((sec_of!='UNMAPPED').sum())}/{N} ({(sec_of!='UNMAPPED').mean():.3f})")

def run_port(start,end,seeds=range(30),K=8,Hd=10,costs=(0.0025,0.005,0.01),
             gate="on",source="62",record=False):
    costs=np.array(costs); nc=len(costs)
    fin=np.zeros((len(seeds),nc)); mdd=np.zeros((len(seeds),nc)); ntr=np.zeros(len(seeds))
    curves=[]; occ=np.zeros((len(seeds),end-start+1)); trades=[]
    for si,seed in enumerate(seeds):
        rng=np.random.default_rng(seed)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq=np.zeros((end-start+1,nc)); tl=0
        for t in range(start,end+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    g=P[t,i]/P[ent[j],i]-1
                    cap[j]*=(1+g-costs); tl+=1; hold[j]=-1
                    if record: trades.append((seed,t,i,g))
            gate_ok = above[t] if gate=="on" else (not above[t] if gate=="off" else True)
            if t<end and gate_ok:
                if source=="62":
                    cl0=list(cand[t]) if cand[t] is not None else []
                else:
                    cl0=list(np.where(exec_t[t])[0])
                if cl0:
                    free=[j for j in range(K) if hold[j]<0]
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cl0 if i not in held]
                    if free and cl:
                        pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else list(cl)
                        for j,i in zip(free,pick):
                            hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
                            if record: trades.append((seed,-t,i,np.nan))
            occ[si,t-start]=sum(1 for h in hold if h>=0)
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0)
        fin[si]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[si]=(eq/pk-1).min(0)
        curves.append(eq); ntr[si]=tl
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),occ=occ,trades=trades)

def summ(o,ci):
    f=o["fin"][:,ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")

# --- P2 backbone: full / segments / yearly / bench / weekly ---
full=run_port(S,E)
for ci,c in enumerate(["0.25%","0.5%","1%"]):
    print(f"FULL62 cost={c}: {summ(full,ci)} occ_mean={full['occ'].mean():.2f}")
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    o=run_port(s0,e0); print(f"SEGMENT {seg} standalone 0.5%: {summ(o,1)}")
dd=np.array(days[S:E+1])
for y in range(2021,2027):
    idx=[i for i,x in enumerate(dd) if x[:4]==str(y)]
    i0=max(idx[0]-1,0)
    ret=full["curves"][:,idx[-1],1]/full["curves"][:,i0,1]-1 if y>2021 else full["curves"][:,idx[-1],1]-1
    print(f"YEAR {y} continuous_slice 0.5% ret_med={np.median(ret):.4f} p10={np.percentile(ret,10):.4f} p90={np.percentile(ret,90):.4f}")
lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH main-board EW full fin={lv[-1]:.4f} mdd={(lv/pk-1).min():.4f}")
wk={}
for i,x in enumerate(dd[1:]):
    k=dt.date.fromisoformat(x).isocalendar()[:2]; wk[k]=wk.get(k,0)+mret[S+1+i]
br=np.array([wk[k] for k in sorted(wk)])
def weekly(curves,ddx):
    out={}; lr=np.diff(np.log(np.maximum(curves,1e-12)),axis=1)
    for i,x in enumerate(ddx[1:]):
        k=dt.date.fromisoformat(x).isocalendar()[:2]; out[k]=out.get(k,0)+lr[:,i]
    return np.array([out[k] for k in sorted(out)]),sorted(out)
wa,_=weekly(full["curves"][:,:,1],dd)
tt,pp=stats.ttest_1samp(wa.mean(1)-br,0)
print(f"WEEKLY full 0.5% vs EW n_weeks={len(br)} mean_diff_log={np.mean(wa.mean(1)-br):.5f} t={tt:.3f} p={pp:.4f}")
rnd_full=run_port(S,E,source="random")
print(f"CONTROL random_same_shape_full 0.5%: {summ(rnd_full,1)} med_diff_vs62={np.median(full['fin'][:,1])-np.median(rnd_full['fin'][:,1]):.4f}")

# --- 2026 fresh-start (343 calibre) + decomposition ---
o26=run_port(S26,E26,costs=(0.0,0.0025,0.005,0.01),record=True)
for ci,c in enumerate(["0%","0.25%","0.5%","1%"]):
    print(f"PAPER2026 cost={c}: {summ(o26,ci)} occ_mean={o26['occ'].mean():.2f}")
ew26=np.prod(1+mret[S26:E26+1]); ew26b=np.prod(1+mret[S26+1:E26+1])
print(f"BENCH2026 mainEW ratio_from_day0={ew26:.4f} ratio_excl_day0={ew26b:.4f} ret={ew26b-1:.4f}")
rnd26=run_port(S26,E26,source="random")
print(f"CONTROL2026 random_same_shape 0.5%: {summ(rnd26,1)} occ_mean={rnd26['occ'].mean():.2f} "
      f"med_diff_62_minus_random={np.median(o26['fin'][:,2])-np.median(rnd26['fin'][:,1]):.4f}")
dd26=np.array(days[S26:E26+1])
wa26,_=weekly(o26["curves"][:,:,2],dd26)
wk26={}
for i,x in enumerate(dd26[1:]):
    k=dt.date.fromisoformat(x).isocalendar()[:2]; wk26[k]=wk26.get(k,0)+mret[S26+1+i]
br26=np.array([wk26[k] for k in sorted(wk26)])
tt,pp=stats.ttest_1samp(wa26.mean(1)-br26,0)
print(f"WEEKLY2026 0.5% vs EW n_weeks={len(br26)} mean_diff_log={np.mean(wa26.mean(1)-br26):.5f} t={tt:.3f} p={pp:.4f}")
# continuous-curve 2026 slice (carry-in holdings) vs fresh start: boundary effect
i_dec=max(i for i,x in enumerate(dd) if x<="2025-12-31"); i_nov=len(dd)-1
cont26=full["curves"][:,i_nov,1]/full["curves"][:,i_dec,1]
print(f"CARRYIN continuous 2026-01..11 slice ratio_med={np.median(cont26):.4f} p10={np.percentile(cont26,10):.4f} "
      f"(vs fresh-start to 11-30 below) -- difference=positions entered Dec-2025 carried in, NOT 2026 signal quality")
o26_nov=run_port(S26,E)
print(f"PAPER2026_to_2026-11-30 0.5%: {summ(o26_nov,1)}")

# --- monthly attribution 2026 (fresh) ---
print("MONTHLY2026 fresh-start slice, 0.5%: month ret_med p10 p90 | gate_open/days cand_gateopen occ_mean EW_ret")
months=sorted(set(x[:7] for x in dd26))
mret26=[]
for mo in months:
    idx=[i for i,x in enumerate(dd26) if x[:7]==mo]
    i0=idx[0]-1
    base=o26["curves"][:,i0,2] if i0>=0 else np.ones(30)
    ret=o26["curves"][:,idx[-1],2]/base-1; mret26.append(np.median(ret))
    go=sum(1 for i in idx if above[S26+i])
    cg=sum(len(cand[S26+i]) for i in idx if above[S26+i] and cand[S26+i] is not None)
    ew=np.prod(1+mret[S26+idx[0]+(1 if i0>=0 else 0):S26+idx[-1]+1])-1
    print(f"MONTH {mo} ret_med={np.median(ret):.4f} p10={np.percentile(ret,10):.4f} p90={np.percentile(ret,90):.4f} "
          f"gate_open={go}/{len(idx)} cand_gateopen={cg} occ_mean={o26['occ'][:,idx].mean():.2f} EW_ret={ew:.4f}")
# historical monthly (continuous slice) for sign test
hist_m=[]
for mo in sorted(set(x[:7] for x in dd if x<"2026-01")):
    idx=[i for i,x in enumerate(dd) if x[:7]==mo]; i0=idx[0]-1
    base=full["curves"][:,i0,1] if i0>=0 else np.ones(30)
    hist_m.append(np.median(full["curves"][:,idx[-1],1]/base-1))
hist_m=np.array(hist_m); m26=np.array(mret26[:-1])  # excl Dec partial
neg_hist=(hist_m<0).mean(); neg26=int((m26<0).sum())
p_binom=stats.binomtest(neg26,len(m26),neg_hist,alternative="greater").pvalue
print(f"NOISE_C monthly_sign hist_months={len(hist_m)} hist_neg_share={neg_hist:.4f} hist_med={np.median(hist_m):.4f} "
      f"2026_months_exclDec={len(m26)} neg={neg26} zero={int((m26==0).sum())} binom_p_neg>={p_binom:.4f} "
      f"2026_month_ret_med={np.median(m26):.4f} pctile_vs_hist={(hist_m<np.median(m26)).mean():.4f}")

# --- event layer ---
def fwd10(t,i):
    e=t+10
    while e<T-1 and not (traded[e,i] and not dnS[e,i]): e+=1
    return P[e,i]/P[t,i]-1
ev=[]
for t in range(S,E26-9):  # t+10<=E26: complete 10d horizon only, Dec entries excluded
    if cand[t] is None: continue
    for i in cand[t]:
        ev.append((t,int(i),bool(above[t]),fwd10(t,int(i))))
ev=pd.DataFrame(ev,columns=["t","sym","gate","gross"])
ev["net"]=ev.gross-0.005; ev["yr"]=[int(days[t][:4]) for t in ev.t]
ev["mo"]=[days[t][:7] for t in ev.t]; ev["sec"]=sec_of[ev.sym.values]
go=ev[ev.gate]
print(f"EVENT gateopen_all n={len(go)} days={go.t.nunique()} net_mean={go.net.mean():.4f} net_med={go.net.median():.4f} win={(go.net>0).mean():.4f}")
for y in range(2021,2027):
    g=go[go.yr==y]
    if len(g): print(f"EVENT_YEAR {y} n={len(g)} days={g.t.nunique()} net_mean={g.net.mean():.4f} net_med={g.net.median():.4f} win={(g.net>0).mean():.4f}")
g26=go[go.yr==2026]; gpre=go[go.yr<2026]
print(f"EVENT_2026 n={len(g26)} days={g26.t.nunique()} net_mean={g26.net.mean():.4f} gross_mean={g26.gross.mean():.4f} "
      f"net_med={g26.net.median():.4f} win={(g26.net>0).mean():.4f} | pre2026 n={len(gpre)} net_mean={gpre.net.mean():.4f} net_med={gpre.net.median():.4f}")
for mo,g in g26.groupby("mo"):
    print(f"EVENT_MONTH {mo} n={len(g)} days={g.t.nunique()} net_mean={g.net.mean():.4f} net_med={g.net.median():.4f} win={(g.net>0).mean():.4f} contrib_pp={g.net.sum()/len(g26)*100:.3f}")
# noise A: day-cluster permutation
day_stats=gpre.groupby("t").net.agg(["sum","count"])
k=int(g26.t.nunique()); rng=np.random.default_rng(370)
sums=day_stats["sum"].values; cnts=day_stats["count"].values
draws=np.array([ (lambda idx: sums[idx].sum()/cnts[idx].sum())(rng.choice(len(sums),k,replace=False)) for _ in range(2000)])
obs=g26.net.mean()
print(f"NOISE_A event_daycluster_permutation k_days={k} obs_net_mean={obs:.4f} perm_mean={draws.mean():.4f} "
      f"perm_sd={draws.std():.4f} perm_p10={np.percentile(draws,10):.4f} perm_p90={np.percentile(draws,90):.4f} "
      f"p_low={(draws<=obs).mean():.4f} p_two_sided={min(1,2*min((draws<=obs).mean(),(draws>=obs).mean())):.4f} reps=2000 seed=370")
# also naive iid t for contrast (overstates precision, overlapping)
tt,pp=stats.ttest_ind(g26.net,gpre.net,equal_var=False)
print(f"NOISE_A2 naive_iid_welch t={tt:.3f} p={pp:.4f} (INVALID precision: overlapping 10d holds, same-day clustering; shown only to reject it)")

# --- industry attribution 2026 events (proxy) ---
mapped26=(g26.sec!="UNMAPPED").mean()
print(f"INDUSTRY2026 event_mapped_share={mapped26:.4f} n_mapped={int((g26.sec!='UNMAPPED').sum())}/{len(g26)} (346 full-period entry mapped 0.351)")
gi=g26.groupby("sec").agg(n=("net","size"),net_mean=("net","mean"),net_sum=("net","sum"),win=("net",lambda x:(x>0).mean()))
gi["share"]=gi.n/len(g26); gi["contrib_pp"]=gi.net_sum/len(g26)*100
gi=gi.sort_values("contrib_pp")
print("INDUSTRY2026 by contrib_pp ascending (proxy, UNMAPPED is not an industry): sec n share net_mean win contrib_pp")
for sec,row in gi.iterrows():
    print(f"IND26 {sec} n={int(row.n)} share={row.share:.4f} net_mean={row.net_mean:.4f} win={row.win:.3f} contrib_pp={row.contrib_pp:.3f}")
gip=gpre.groupby("sec").net.agg(["size","mean"])
gm=g26[g26.sec!="UNMAPPED"]
print(f"INDUSTRY2026 mapped_agg n={len(gm)} net_mean={gm.net.mean():.4f} contrib_pp={gm.net.sum()/len(g26)*100:.3f} "
      f"unmapped_agg n={len(g26)-len(gm)} net_mean={g26[g26.sec=='UNMAPPED'].net.mean():.4f} "
      f"contrib_pp={g26[g26.sec=='UNMAPPED'].net.sum()/len(g26)*100:.3f} total_net_mean={g26.net.mean():.4f}")
print(f"INDUSTRY pre2026 UNMAPPED n={int(gip.loc['UNMAPPED','size'])} net_mean={gip.loc['UNMAPPED','mean']:.4f} | "
      f"2026 UNMAPPED net_mean={gi.loc['UNMAPPED','net_mean']:.4f} contrib_pp={gi.loc['UNMAPPED','contrib_pp']:.3f}")

# --- gate attribution ---
for lab,g in (("2026_open",g26),("2026_closed_wouldbe",ev[(ev.yr==2026)&(~ev.gate)]),
              ("pre2026_open",gpre),("pre2026_closed_wouldbe",ev[(ev.yr<2026)&(~ev.gate)])):
    if len(g): print(f"GATE_EVENT {lab} n={len(g)} days={g.t.nunique()} net_mean={g.net.mean():.4f} net_med={g.net.median():.4f} win={(g.net>0).mean():.4f}")
for gate in ("always","off"):
    o=run_port(S26,E26,gate=gate)
    print(f"GATE_COUNTERFACTUAL2026 gate={gate} 0.5%: {summ(o,1)} occ_mean={o['occ'].mean():.2f} (diagnostic, not a rule)")
o_alw=run_port(S,E,gate="always")
print(f"GATE_COUNTERFACTUAL_FULL gate=always 0.5%: {summ(o_alw,1)} occ_mean={o_alw['occ'].mean():.2f} vs baseline_gate_on above")
for y in range(2021,2027):
    idx=[t for t in range(S,E26+1) if days[t][:4]==str(y)]
    print(f"GATE_YEAR {y} open={int(above[idx].sum())}/{len(idx)} share={above[idx].mean():.4f}")

# --- noise B: rolling same-length windows (pre-2026 starts, 10 seeds) ---
L=E26-S26+1
o26_10=run_port(S26,E26,seeds=range(10))
med26_10=np.median(o26_10["fin"][:,1])
roll=[]
for s0 in range(S,S26-L+1,21):
    o=run_port(s0,s0+L-1,seeds=range(10))
    roll.append((days[s0],days[s0+L-1],np.median(o["fin"][:,1]),np.median(o["mdd"][:,1])))
rm=np.array([r[2] for r in roll])
print(f"NOISE_B rolling_same_length L={L}d step=21 seeds=10 n_windows={len(roll)} (all end<2026) "
      f"med_terminal_dist mean={rm.mean():.4f} sd={rm.std():.4f} p10={np.percentile(rm,10):.4f} p25={np.percentile(rm,25):.4f} "
      f"median={np.median(rm):.4f} p90={np.percentile(rm,90):.4f} min={rm.min():.4f} share_below_1={(rm<1).mean():.4f} "
      f"2026_med10seed={med26_10:.4f} pctile={(rm<med26_10).mean():.4f}")
worst=sorted(roll,key=lambda r:r[2])[:5]
print("NOISE_B worst5_windows "+" | ".join(f"{a}..{b} med={c:.4f} mdd={e:.4f}" for a,b,c,e in worst))
print(f"TRIALS no parameter search; 1 frozen rule x 3 costs + diagnostics (gate always/off, random control, "
      f"3 noise tests A/B/C + weekly t). Yearly/segment/rolling=pseudo-OOS (params full-sample chosen), "
      f"no true rolling OOS. close-price slippage UNVERIFIED; industry proxy UNVERIFIED. Elapsed {time.time()-t0:.0f}s. Paper only.")
