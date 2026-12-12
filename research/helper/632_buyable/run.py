"""632 buyability audit: frozen cold sealed-LU share by year + terminal impact; W4 open-band check; paper only."""
import os, hashlib, time, datetime as _dt
import numpy as np, pandas as pd
t0=time.time()
W=os.path.expanduser("~/workspace/18w-work")
FILES=(f"{W}/data/cache_full5_9y.npz", f"{W}/bs_aligned_9y.npz")
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}",flush=True)
d=np.load(FILES[0],allow_pickle=False)
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
T,N=C.shape
bs=np.load(FILES[1],allow_pickle=False); assert list(bs["days"])==days and list(bs["syms"])==syms
ISST=bs["isST"].astype(bool)
main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL9Y T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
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
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1; nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x,el):
    P_=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(el[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P_[t,idx]=(o+0.5)/len(idx)
    return P_
pr,pa,po=pct(r20,elig),pct(amt20,elig),pct(off60,elig)
mask=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2)
P=np.cumprod(1+Rc,axis=0)
m_=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20
di={x:i for i,x in enumerate(days)}
exit_idx=np.full((T,N),T-1,dtype=int); ok_exit=traded&~dnS
for t in range(T-11,-1,-1):
    e=t+10; ex=np.full(N,e); bad_e=~ok_exit[e]
    for k in range(e+1,min(e+61,T)):
        fix=bad_e&ok_exit[k]; ex=np.where(fix,k,ex); bad_e=bad_e&~ok_exit[k]
        if not bad_e.any(): break
    exit_idx[t]=ex
cand_cold=np.zeros_like(mask)
cand_cold[1:]=mask[:-1]&traded[1:]&~luS[1:]
ev_cold=[np.array([]) for _ in range(T)]
for t in range(1,T-1):
    idx=np.where(cand_cold[t])[0]
    if len(idx): ev_cold[t]=P[exit_idx[t,idx],idx]/P[t,idx]-1.0
gate_open_entry=np.zeros(T,bool); gate_open_entry[1:]=above[:-1]
import gc
for _n in ["H","L","V","Hf","Lf","AMT","amt20","r20","hi60","off60","elig","pr","pa","po","bad60","nhist","ev_cold","d","bs","m_"]:
 globals().pop(_n,None)
gc.collect()
import datetime as _dt, gc
COSTS=(0.0025,0.005,0.01)
def qs(x): return np.quantile(np.asarray(x,float),[.10,.50,.90])
def maxdd(nav):
 nav=np.asarray(nav,float); return float(np.min(nav/np.maximum.accumulate(nav)-1)) if len(nav) else float('nan')
def cohort_nav2(events,start,end,cost,alloc=0.10):
 from collections import defaultdict,Counter
 cnt=Counter(t for t,x,g in events if start<=t<=end)
 exits=defaultdict(list)
 for t,x,g in events:
  if start<=t<=end and x<=end: exits[x].append(alloc/cnt[t]*(g-cost))
 nav=np.ones(end-start+1); cur=1.0
 for k,t in enumerate(range(start,end+1)):
  if t in exits: cur*=max(0.0,1+sum(exits[t]))
  nav[k]=cur
 return nav
def weekly(nav,start):
 wk={}
 for k,t in enumerate(range(start,start+len(nav))):
  y,w,_=_dt.date.fromisoformat(days[t]).isocalendar(); wk[(y,w)]=nav[k]
 vals=np.array(list(wk.values())); return vals[1:]/vals[:-1]-1, len(wk)
def tstat(x):
 x=np.asarray(x,float); x=x[np.isfinite(x)]
 return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
def seg_range(a,b):
 idx=[t for t,d in enumerate(days) if a<=d<=b]; return idx[0],idx[-1]
def report_nav(label,events,start,end):
 out={}
 for c in COSTS:
  nav=cohort_nav2(events,start,end,c); wr,nw=weekly(nav,start); out[c]=(nav,wr)
  print(f"{label} cost={c*100:.2f}% terminal={nav[-1]:.4f} maxDD={maxdd(nav)*100:.2f}% weeks={nw} weekly_mean={wr.mean()*100:+.4f}% weekly_t={tstat(wr):+.3f}")
 return out
def controls(events,start,end,label):
 s,e=start,end
 ew=lvl[s:e+1]/lvl[s-1]; wr,nw=weekly(ew,s)
 print(f"CONTROL_{label} mainboard_EW terminal={ew[-1]:.4f} maxDD={maxdd(ew)*100:.2f}% weeks={nw} weekly_t={tstat(wr):+.3f}")
 from collections import Counter
 cnt=Counter(t for t,x,g in events if s<=t<=e and x<=e)
 terms={c:[] for c in COSTS}; diffs=[]; dds=[]
 strat=cohort_nav2(events,s,e,0.005); sw,_=weekly(strat,s)
 print(f"DIFF_{label} vs_EW weekly_diff_t={tstat(sw-wr):+.3f} strat_term_minus_EW={strat[-1]-ew[-1]:+.4f}")
 pools={t:np.where(rand_pool[t])[0] for t in cnt}
 for seed in range(200):
  rng=np.random.default_rng(seed); rev=[]
  for t,n in sorted(cnt.items()):
   pool=pools[t]
   if len(pool)==0: continue
   for i in rng.choice(pool,size=min(n,len(pool)),replace=False):
    x=int(exit_idx[t,i]); rev.append((t,x,float(P[x,i]/P[t,i]-1)))
  for c in COSTS: terms[c].append(cohort_nav2(rev,s,e,c)[-1])
  rnav=cohort_nav2(rev,s,e,0.005); rw,_=weekly(rnav,s); diffs.append(tstat(sw-rw)); dds.append(maxdd(rnav))
 for c in COSTS:
  q=qs(terms[c]); print(f"CONTROL_{label} random_same_cohort cost={c*100:.2f}% seeds=200 terminal_p10={q[0]:.4f} median={q[1]:.4f} p90={q[2]:.4f}")
 print(f"CONTROL_{label} random maxDD_median={np.median(dds)*100:.2f}% DIFF_vs_random weekly_diff_t_median={np.median(diffs):+.3f} p10={qs(diffs)[0]:+.3f} p90={qs(diffs)[2]:+.3f}")
def event_stats(label,ev):
 ev=np.asarray(ev,float)
 if len(ev)==0: print(f"{label} n=0"); return
 for c in COSTS:
  net=ev-c; q=qs(1+net)
  print(f"{label} cost={c*100:.2f}% n={len(ev)} mean_net={net.mean()*100:+.3f}% median_net={np.median(net)*100:+.3f}% win={(net>0).mean()*100:.1f}% oneplusnet_p10={q[0]:.4f} median={q[1]:.4f} p90={q[2]:.4f}")
rand_pool=main&traded&(~ISST)&(Cf>=3)&(~luS)
pre=np.zeros_like(mask); pre[1:]=mask[:-1]
def cold_events(a,b,mode='buyable'):
 ev=[]
 for t in range(1,T):
  if not(a<=days[t]<=b and gate_open_entry[t]): continue
  idx=np.where(cand_cold[t])[0] if mode=='buyable' else np.where(pre[t]&traded[t])[0] if mode=='incl_sealed' else np.where(pre[t]&luS[t])[0]
  for i in idx:
   x=int(exit_idx[t,i]); ev.append((t,x,float(P[x,i]/P[t,i]-1),int(i)))
 return ev
def free_cold():
 for _n in ["O","C","Cf","R","Rc","mask","P","luS","dnS","traded","cand_cold","pre","rand_pool","exit_idx","ISST","bad"]:
  globals().pop(_n,None)
 gc.collect()

def cohort_mean(label,events):
 from collections import defaultdict
 by=defaultdict(list)
 for t,x,g,*_ in events: by[t].append(g)
 cm=np.array([np.mean(v) for v in by.values()])
 print(f"COHORTMEAN {label} cohorts={len(cm)} day_equal_mean_net005={(cm.mean()-0.005)*100:+.3f}% median_cohort_net005={(np.median(cm)-0.005)*100:+.3f}% (vs event-weighted mean; NAV uses day-equal cohorts)")
print("\n== 632 BUYABILITY cold pre-exclusion (gate_open & mask[t-1]) ==")
for y in range(2018,2027):
 ts=[t for t in range(1,T) if gate_open_entry[t] and days[t].startswith(str(y))]
 n=sum(int(pre[t].sum()) for t in ts); sealed=sum(int((pre[t]&luS[t]).sum()) for t in ts)
 nt=sum(int((pre[t]&~traded[t]).sum()) for t in ts); buy=sum(int(cand_cold[t].sum()) for t in ts)
 evs=cold_events(f"{y}-01-01",f"{y}-12-31",'sealed'); evb=cold_events(f"{y}-01-01",f"{y}-12-31",'buyable')
 ms=(np.mean([g for t,x,g,i in evs])-0.005)*100 if evs else float('nan'); mb=(np.mean([g for t,x,g,i in evb])-0.005)*100 if evb else float('nan')
 print(f"YEAR632 {y} pre={n} sealed_lu={sealed} sealed_share={sealed/max(n,1)*100:.2f}% not_traded={nt} buyable={buy} sealed_mean_net005={ms:+.3f}% buyable_mean_net005={mb:+.3f}%")
ev_buy=[e for e in cold_events("2021-01-01","2026-12-31",'buyable') if e[0]+10<=T-1]
ev_inc=[e for e in cold_events("2021-01-01","2026-12-31",'incl_sealed') if e[0]+10<=T-1]
ev_sea=[e for e in cold_events("2021-01-01","2026-12-31",'sealed') if e[0]+10<=T-1]
print(f"TOTAL632 2021-26 buyable={len(ev_buy)} incl_sealed={len(ev_inc)} sealed={len(ev_sea)} sealed_share_of_traded_pre={len(ev_sea)/len(ev_inc)*100:.2f}% weeks_buyable={len(set(_dt.date.fromisoformat(days[t]).isocalendar()[:2] for t,x,g,i in ev_buy))} entry_days={len(set(t for t,x,g,i in ev_buy))}")
event_stats("EVENT632_buyable",[g for t,x,g,i in ev_buy]); event_stats("EVENT632_sealed_infeasible",[g for t,x,g,i in ev_sea]); event_stats("EVENT632_incl_sealed_infeasible",[g for t,x,g,i in ev_inc])
cohort_mean("632_buyable",ev_buy); cohort_mean("632_incl_sealed",ev_inc)
s,e=seg_range("2021-01-01","2026-12-31")
navb=report_nav("NAV632_feasible_buyable",[(t,x,g) for t,x,g,i in ev_buy],s,e)
navi=report_nav("NAV632_infeasible_incl_sealed",[(t,x,g) for t,x,g,i in ev_inc],s,e)
for c in COSTS: print(f"IMPACT632 cost={c*100:.2f}% terminal_feasible={navb[c][0][-1]:.4f} terminal_incl_sealed={navi[c][0][-1]:.4f} ratio_incl/feasible={navi[c][0][-1]/navb[c][0][-1]:.4f} diff={navi[c][0][-1]-navb[c][0][-1]:+.4f}")
controls([(t,x,g) for t,x,g,i in ev_buy],s,e,"632_feasible")
for lab,a,b in [("2021-23","2021-01-01","2023-12-31"),("2024-26","2024-01-01","2026-12-31")]:
 ss,ee=seg_range(a,b)
 for mode in ['buyable','incl_sealed']:
  ev=[x for x in cold_events(a,b,mode) if x[0]+10<=T-1]
  print(f"SEG632 {lab} {mode} n={len(ev)}"); report_nav(f"NAV632_{lab}_{mode}",[(t,x,g) for t,x,g,i in ev],ss,ee)
for y in range(2021,2027):
 ss,ee=seg_range(f"{y}-01-01",f"{y}-12-31"); terms={}
 for mode in ['buyable','incl_sealed']:
  ev=[x for x in cold_events(f"{y}-01-01",f"{y}-12-31",mode) if x[0]+10<=T-1]
  terms[mode]=cohort_nav2([(t,x,g) for t,x,g,i in ev],ss,ee,0.005)[-1]
 print(f"YEARNAV632 {y} feasible005={terms['buyable']:.4f} incl_sealed005={terms['incl_sealed']:.4f} ratio={terms['incl_sealed']/terms['buyable']:.4f}")
print("ROLLING632 yearly feasible/incl terminals above; true OOS=未核实 (audit, no fitting)")
free_cold()
print("TRIALS632 1 frozen cold feasible/infeasible accounting + W4 check, 0 new params; random 200 seeds")
def build_w4():
    import struct, ctypes, ctypes.util
    import numpy as np
    _lib=ctypes.CDLL(ctypes.util.find_library("zstd"))
    _lib.ZSTD_decompress.restype=ctypes.c_size_t
    _lib.ZSTD_isError.restype=ctypes.c_uint
    def zstd_decomp(src, usize):
        dst=ctypes.create_string_buffer(usize)
        srcb=ctypes.create_string_buffer(src,len(src))
        n=_lib.ZSTD_decompress(dst,usize,srcb,len(src))
        if _lib.ZSTD_isError(n): raise RuntimeError(f"zstd error {n}")
        assert n==usize,(n,usize)
        return dst.raw
    class R:
        def __init__(s,b,i=0): s.b=b; s.i=i
        def byte(s): v=s.b[s.i]; s.i+=1; return v
        def varint(s):
            r=0;sh=0
            while True:
                x=s.byte(); r|=(x&0x7f)<<sh
                if not x&0x80: return r
                sh+=7
        def zigzag(s): n=s.varint(); return (n>>1)^-(n&1)
    def read_val(r,ct):
        if ct==1: return True
        if ct==2: return False
        if ct==3:
            v=r.byte(); return v-256 if v>127 else v
        if ct in (4,5,6): return r.zigzag()
        if ct==7: v=struct.unpack("<d",r.b[r.i:r.i+8])[0]; r.i+=8; return v
        if ct==8:
            n=r.varint(); v=r.b[r.i:r.i+n]; r.i+=n
            try: return v.decode()
            except Exception: return v
        if ct in (9,10):
            h=r.byte(); size=h>>4; et=h&0xf
            if size==15: size=r.varint()
            return [read_val(r,et) for _ in range(size)]
        if ct==11:
            size=r.varint()
            if size==0: return {}
            h=r.byte(); kt,vt=h>>4,h&0xf
            return {str(read_val(r,kt)):read_val(r,vt) for _ in range(size)}
        if ct==12: return read_struct(r)
        raise ValueError(ct)
    def read_struct(r):
        out={}; last=0
        while True:
            h=r.byte()
            if h==0: break
            delta=h>>4; ct=h&0xf
            fid=r.zigzag() if delta==0 else last+delta
            last=fid
            out[fid]=(ct==1) if ct in (1,2) else read_val(r,ct)
        return out
    def rle_bitpacked(buf, bitwidth, count, has_len_prefix):
        """Decode RLE/bit-packed hybrid -> np.uint32 array length count."""
        if bitwidth==0: return np.zeros(count,dtype=np.uint32)
        r=R(buf); 
        if has_len_prefix:
            total=struct.unpack("<i",buf[:4])[0]; r.i=4; end=4+total
        else:
            end=len(buf)
        out=np.empty(count,dtype=np.uint32); pos=0
        nbytes=(bitwidth+7)//8
        while pos<count and r.i<end:
            header=r.varint()
            if header&1==0:
                run=header>>1
                val=int.from_bytes(buf[r.i:r.i+nbytes],"little"); r.i+=nbytes
                out[pos:pos+run]=val; pos+=run
            else:
                groups=header>>1; nvals=groups*8; nbits=groups*bitwidth
                raw=np.frombuffer(buf,dtype=np.uint8,count=nbits,offset=r.i); r.i+=nbits
                bits=np.unpackbits(raw,bitorder="little").reshape(-1,bitwidth)
                vals=(bits.astype(np.uint32)<<(np.arange(bitwidth,dtype=np.uint32))).sum(axis=1)
                out[pos:pos+nvals]=vals[:count-pos]; pos+=nvals
        assert pos>=count,(pos,count)
        return out[:count]
    def plain_values(buf, ptype, n):
        if ptype==5: return np.frombuffer(buf,dtype="<f8",count=n).copy()  # DOUBLE
        if ptype==1: return np.frombuffer(buf,dtype="<i4",count=n).copy()  # INT32
        if ptype==2: return np.frombuffer(buf,dtype="<i8",count=n).copy()  # INT64
        if ptype==6:  # BYTE_ARRAY
            out=[]; i=0
            for _ in range(n):
                ln=struct.unpack("<i",buf[i:i+4])[0]; i+=4
                out.append(buf[i:i+ln].decode()); i+=ln
            return np.array(out)
        raise ValueError(ptype)
    class Parquet:
        def __init__(s,path):
            s.data=open(path,'rb').read()
            assert s.data[:4]==b'PAR1' and s.data[-4:]==b'PAR1'
            mlen=struct.unpack("<I",s.data[-8:-4])[0]
            s.meta=read_struct(R(s.data[-8-mlen:-8]))
            s.schema=[se[4] for se in s.meta[2][1:]]
            s.ptype={se[4]:se[1] for se in s.meta[2][1:]}
            s.nrows=s.meta[3]
        def read_column(s,name):
            ci=s.schema.index(name); parts=[]
            for rg in s.meta[4]:
                md=rg[1][ci][3]
                assert md[4]==6, f"codec {md[4]} != ZSTD(6)"
                start=md.get(11,md[9]); total_comp=md[7]
                buf=s.data[start:start+total_comp]; off=0; dictionary=None; vals=[]
                n_target=md[5]; got=0
                while got<n_target:
                    r=R(buf,off); ph=read_struct(r); hdr_len=r.i-off; off=r.i
                    ptype_page,usize,csize=ph[1],ph[2],ph[3]
                    page=zstd_decomp(buf[off:off+csize],usize); off+=csize
                    if ptype_page==2:  # DICTIONARY_PAGE
                        dh=ph[7]; assert dh[2]==0, dh  # PLAIN
                        dictionary=plain_values(page,s.ptype[name],dh[1])
                    elif ptype_page==0:  # DATA_PAGE v1
                        dh=ph[5]; nvals,enc=dh[1],dh[2]
                        # definition levels: RLE with length prefix, bitwidth=1 (optional, max def=1)
                        deflen=struct.unpack("<i",page[:4])[0]
                        defs=rle_bitpacked(page[:4+deflen],1,nvals,True)
                        rest=page[4+deflen:]; npresent=int(defs.sum())
                        if enc==8:  # RLE_DICTIONARY
                            bw=rest[0]
                            idx=rle_bitpacked(rest[1:],bw,npresent,False)
                            present=dictionary[idx]
                        elif enc==0:
                            present=plain_values(rest,s.ptype[name],npresent)
                        else: raise ValueError(f"encoding {enc}")
                        if npresent==nvals:
                            vals.append(present)
                        else:
                            if present.dtype.kind=='f':
                                full=np.full(nvals,np.nan); full[defs.astype(bool)]=present
                            elif present.dtype.kind in 'iu':
                                full=np.full(nvals,-999999999,dtype=np.int64); full[defs.astype(bool)]=present
                            else:
                                full=np.array([None]*nvals,dtype=object); full[defs.astype(bool)]=present
                            vals.append(full)
                        got+=nvals
                    else: raise ValueError(f"page type {ptype_page}")
                parts.append(np.concatenate(vals) if len(vals)>1 else vals[0])
            return np.concatenate(parts)


    # ===== 599 W4 gate diff yearly tail/body decomposition: construction+gate+trim copied verbatim from 594 run.py (594 copied 586/581/576), zero new params, descriptive only =====
    # Reader above copied verbatim from 557 run.py (self-written parquet reader).
    import os, hashlib, datetime
    import pandas as pd
    W=os.path.expanduser("~/workspace/18w-work"); DATA=W+"/data"
    pq=Parquet(f"{DATA}/daily_bs.parquet")
    print(f"FILE daily_bs.parquet bytes={os.path.getsize(DATA+'/daily_bs.parquet')} sha256={hashlib.sha256(pq.data).hexdigest()} num_rows={pq.nrows}")
    # lean decode (OOM avoidance): dictionary indices for date/code, values for preclose
    def read_lean(name):
        ci=pq.schema.index(name); dicts=[]; idx_parts=[]; val_parts=[]
        for rg in pq.meta[4]:
            md=rg[1][ci][3]; start=md.get(11,md[9]); buf=pq.data[start:start+md[7]]; off=0
            dictionary=None; n_target=md[5]; got=0
            while got<n_target:
                r=R(buf,off); ph=read_struct(r); off=r.i
                ptype_page,usize,csize=ph[1],ph[2],ph[3]
                page=zstd_decomp(buf[off:off+csize],usize); off+=csize
                if ptype_page==2:
                    dictionary=plain_values(page,pq.ptype[name],ph[7][1]); dicts.append(dictionary)
                elif ptype_page==0:
                    dh=ph[5]; nvals,enc=dh[1],dh[2]
                    deflen=struct.unpack("<i",page[:4])[0]
                    defs=rle_bitpacked(page[:4+deflen],1,nvals,True)
                    rest=page[4+deflen:]; npresent=int(defs.sum())
                    if enc==8:
                        idx=rle_bitpacked(rest[1:],rest[0],npresent,False)
                        if pq.ptype[name]==6:
                            full=np.full(nvals,-1,dtype=np.int64); full[defs.astype(bool)]=idx
                            idx_parts.append((len(dicts)-1,full))
                        else:
                            present=dictionary[idx]
                            full=np.full(nvals,np.nan); full[defs.astype(bool)]=present
                            val_parts.append(full)
                    elif enc==0:
                        present=plain_values(rest,pq.ptype[name],npresent)
                        full=np.full(nvals,np.nan); full[defs.astype(bool)]=present
                        val_parts.append(full)
                    else: raise ValueError(enc)
                    got+=nvals
        return dicts,idx_parts,val_parts
    date_dicts,date_idx,_=read_lean("date")
    code_dicts,code_idx,_=read_lean("code")
    _,_,pre_parts=read_lean("preclose")
    pre=np.concatenate(pre_parts)
    print(f"LEAN_DECODE preclose n={len(pre)} null={int(np.isnan(pre).sum())} date_dicts={[len(x) for x in date_dicts]} code_dicts={[len(x) for x in code_dicts]}")

    d=np.load(f"{DATA}/cache_full5_v2.npz",allow_pickle=False)
    O,C,H,L=(d[k].astype(float) for k in "OCHL")
    days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
    bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
    ISST=bs["isST"].astype(bool); CB=bs["close_bs"].astype(float)
    T,N=C.shape; di={x:i for i,x in enumerate(days)}
    print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
    def rows_index(dicts,idx_parts,targets,transform=lambda x:x):
        tix=pd.Index(targets); out=np.full(len(pre),-1,dtype=np.int64); pos=0
        for di_,full in idx_parts:
            lut=tix.get_indexer([transform(x) for x in dicts[di_]])
            m=full>=0; seg=np.full(len(full),-1,dtype=np.int64); seg[m]=lut[full[m]]
            out[pos:pos+len(full)]=seg; pos+=len(full)
        assert pos==len(pre),(pos,len(pre))
        return out
    ti=rows_index(date_dicts,date_idx,days)
    si=rows_index(code_dicts,code_idx,syms,lambda c:c.replace(".",""))
    del date_dicts,code_dicts,date_idx,code_idx
    inpanel=(ti>=0)&(si>=0)
    print(f"ALIGN parquet_rows_in_panel={int(inpanel.sum())}/{len(pre)}")
    def tomat(v):
        M=np.full((T,N),np.nan); M[ti[inpanel],si[inpanel]]=v[inpanel]; return M
    PRE=tomat(pre)
    def ffill(X):
        Y=X.copy()
        for t in range(1,T): Y[t]=np.where(np.isfinite(Y[t]),Y[t],Y[t-1])
        return Y
    Cf,CBf=ffill(C),ffill(CB)
    R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
    valid=np.isfinite(C)&(np.abs(R)<=0.25)
    main=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
    def lu_prevclose(close,close_f,tol):
        LU=np.zeros_like(valid); rate=np.where(ISST[1:],0.05,0.10)
        lim=np.floor(close_f[:-1]*(1+rate)*100+0.5)/100.0
        LU[1:]=valid[1:]&np.isfinite(close_f[:-1])&(close[1:]>=lim-tol)
        return LU
    def lu_preclose(tol=0.001):
        rate=np.where(ISST,0.05,0.10)
        lim=np.floor(PRE*(1+rate)*100+0.5)/100.0
        LU=valid&np.isfinite(PRE)&np.isfinite(CB)&(CB>=lim-tol)
        LU[0]=False
        return LU
    LU_ADJ=lu_prevclose(C,Cf,1e-9); LU_PRE=lu_preclose()
    H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy()
    L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
    H60[:60]=np.nan; L60[:60]=np.nan
    with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
    s0=di["2021-01-04"]; e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
    def funnel(LU):
        stages=dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"],0); sig=set()
        for t in range(max(2,s0),e0):
            a=LU[t-1]; stages["lu_prev"]+=int(a.sum())
            a=a&~LU[t-2]; stages["no_lu_prev2"]+=int(a.sum())
            a=a&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3); stages["main_valid_nonST_price3"]+=int(a.sum())
            a=a&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5); stages["rp60_le05"]+=int(a.sum())
            cand=np.where(a)[0]
            if len(cand):
                opx=O[t,cand]/Cf[t-1,cand]; keep=cand[(opx>=0.96)&(opx<=0.97)]
                stages["open_band_9697"]+=int(len(keep)); sig.update((t,int(i)) for i in keep)
        return stages,sig
    st_adj,sig_adj=funnel(LU_ADJ); st_pre,sig_pre_raw=funnel(LU_PRE)
    # first-row exclusion: limit day u=t-1 has no prior bs close (CBf[u-1] nan) = first bs row
    sig_pre=set(); excl=[]
    for t,i in sorted(sig_pre_raw):
        if t-2<0 or not np.isfinite(CBf[t-2,i]): excl.append((t,i))
        else: sig_pre.add((t,i))
    print(f"FUNNEL adj "+" ".join(f"{k}={v}" for k,v in st_adj.items()))
    print(f"FUNNEL preclose_raw "+" ".join(f"{k}={v}" for k,v in st_pre.items()))
    print(f"FIRST_ROW_EXCLUDED n={len(excl)} "+" ".join(f"{days[t]}/{syms[i]}" for t,i in excl))
    print(f"SETS adj={len(sig_adj)} preclose_excl_first={len(sig_pre)} adj_subset_pre={sig_adj<=sig_pre} "
          f"extra={len(sig_pre-sig_adj)} adj_only={len(sig_adj-sig_pre)}")
    extra=sorted(sig_pre-sig_adj)
    assert len(sig_adj)==220 and len(sig_pre)==229 and sig_adj<=sig_pre and len(extra)==9, "reproduction failed"

    # event returns: buy O[t] (adj), sell C[t+1] (adj); defer if exit day invalid
    # (suspension/no adj close/|R|>25%) or sealed limit-down approx
    # (raw close <= round_half_up(preclose*(1-rate),2)+0.001); max defer 20 trading days.
    rate_all=np.where(ISST,0.05,0.10)
    lim_dn=np.floor(PRE*(1-rate_all)*100+0.5)/100.0
    sealed_dn=np.isfinite(CB)&np.isfinite(lim_dn)&(CB<=lim_dn+0.001)
    def event(t,i):
        entry=O[t,i]; x=t+1; defer=0
        while x<T-1 and defer<20 and ((not valid[x,i]) or sealed_dn[x,i]):
            x+=1; defer+=1
        return entry,C[x,i],x,defer, bool(valid[x,i]), bool(sealed_dn[x,i])


    # ===== 581 construction reused: split adj220 by cold gate above[signal day t-1] (577 definition) =====
    # Gate (577 verbatim logic, 9y panel): mret[t]=mean Rc over main&traded&~bad (Rc=0 if |R|>0.25,
    # R from ffilled adj close), lvl=cumprod(1+mret), ma20=rolling20 mean(lvl), above=lvl>ma20.
    # Alignment: W4 entry day t, limit/signal day t-1 -> gate=above[t-1] (same s=t-1 as 577 cold).
    # NOTE gate series is computed on the 9y panel (577), W4 events on v2 panel (576); joined by date.
    import datetime, gc
    rows=[]
    for t,i in sorted(sig_adj):
        en,ex,x,defer,ok,sd=event(t,i)
        rows.append(dict(t=t,i=i,entry_date=days[t],signal_date=days[t-1],sym=syms[i],exit_date=days[x],
                         defer=defer,gross=ex/en-1,ok=ok,sealed_at_exit=sd))
    df=pd.DataFrame(rows)
    assert len(df)==220
    net005_mean=df.gross.mean()-0.005
    print(f"\n== ADJ220 n={len(df)} defer_gt0={int((df.defer>0).sum())} max_defer={int(df.defer.max())} "
          f"exit_invalid={int((~df.ok).sum())} exit_sealed_dn={int(df.sealed_at_exit.sum())} "
          f"entry {df.entry_date.min()}..{df.entry_date.max()} mean_net005={net005_mean:+.6f} ==")
    assert abs(net005_mean-0.008498)<5e-7, f"576 reproduction failed {net005_mean}"
    print("REPRODUCE_576 funnel_adj220=220 mean_net005=+0.008498 OK")
    _O,_C=O,C
    del O,C,H,L,PRE,LU_ADJ,LU_PRE,H60,L60,rp60,Cf,CBf,CB,ISST,valid,pre,ti,si,inpanel,sealed_dn,lim_dn,rate_all
    gc.collect()

    d9=np.load(f"{DATA}/cache_full5_9y.npz",allow_pickle=False)
    C9=d9["C"].astype(float); V9=d9["V"].astype(float)
    days9=[str(x)[:10] for x in d9["days"]]; syms9=[str(s) for s in d9["syms"]]
    T9,N9=C9.shape
    main9=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms9])
    traded9=np.isfinite(C9)&(np.nan_to_num(V9)>0)
    Cf9=C9.copy()
    for t in range(1,T9): Cf9[t]=np.where(np.isfinite(Cf9[t]),Cf9[t],Cf9[t-1])
    R9=np.zeros_like(C9); R9[1:]=Cf9[1:]/Cf9[:-1]-1; R9[~np.isfinite(R9)]=0; R9[0]=0
    bad9=np.abs(R9)>0.25; Rc9=np.where(bad9,0.0,R9)
    m9=main9&traded9&~bad9&(np.arange(T9)[:,None]>0)
    mret9=np.array([Rc9[t,m9[t]].mean() if m9[t].any() else 0 for t in range(T9)])
    lvl9=np.cumprod(1+mret9); ma20_9=pd.Series(lvl9).rolling(20).mean().values
    above9=lvl9>ma20_9; gate_dist9=lvl9/ma20_9-1.0
    print(f"GATE9Y T={T9} N={N9} {days9[0]}..{days9[-1]} main={int(main9.sum())} above_days={int(above9.sum())} "
          f"above_frac={above9.mean():.4f} ma20_nan_days={int(np.isnan(ma20_9).sum())}")
    gate_by_date={d:bool(a) for d,a in zip(days9,above9)}
    dist_by_date={d:float(g) for d,g in zip(days9,gate_dist9)}
    assert all(s in gate_by_date for s in df.signal_date)
    df["gate_on"]=[gate_by_date[s] for s in df.signal_date]
    df["gate_dist"]=[dist_by_date[s] for s in df.signal_date]
    df["net005"]=df.gross-0.005
    df["year"]=df.entry_date.str[:4].astype(int)
    df["week"]=[datetime.date.fromisoformat(x).isocalendar()[:2] for x in df.entry_date]
    print(f"GATE_ALIGN signal_date {df.signal_date.min()}..{df.signal_date.max()} distinct_signal_days={df.signal_date.nunique()} "
          f"gate_on_events={int(df.gate_on.sum())} gate_off_events={int((~df.gate_on).sum())} "
          f"gate_on_signal_days={df.loc[df.gate_on,'signal_date'].nunique()} gate_off_signal_days={df.loc[~df.gate_on,'signal_date'].nunique()} "
          f"gate_on_entry_days={df.loc[df.gate_on,'entry_date'].nunique()} gate_off_entry_days={df.loc[~df.gate_on,'entry_date'].nunique()}")
    for lab,m in [("GATE_ON",df.gate_on),("GATE_OFF",~df.gate_on)]:
        sub=df[m]
        print(f"GATE_DIST {lab} median={sub.gate_dist.median():+.6f} p10={sub.gate_dist.quantile(0.10):+.6f} "
              f"p90={sub.gate_dist.quantile(0.90):+.6f} min={sub.gate_dist.min():+.6f} max={sub.gate_dist.max():+.6f}")


    return df,_O,_C,days


df,W4O,W4C,w4days=build_w4()
sealed_close=sum(int(W4C[int(r.t),int(r.i)]/W4C[int(r.t)-1,int(r.i)]-1>=0.095) for _,r in df.iterrows() if np.isfinite(W4C[int(r.t)-1,int(r.i)]) and W4C[int(r.t)-1,int(r.i)]>0)
checked=sum(int(np.isfinite(W4C[int(r.t)-1,int(r.i)]) and W4C[int(r.t)-1,int(r.i)]>0) for _,r in df.iterrows())
print(f"W4_632 n={len(df)} entry_open_finite={int(np.isfinite([W4O[int(r.t),int(r.i)] for _,r in df.iterrows()]).sum())} sealed_at_open_by_construction=0 open_band=96-97%_prior_close entry_close_up_ge9.5pct_approx={sealed_close}/{checked} defer_gt0={int((df.defer>0).sum())}")
for y,g in df.groupby('year'): print(f"W4YEAR632 {y} n={len(g)} sealed_at_open=0 share=0.00%")
print("NOTE632 sealed=luS approx (traded & R>=9.5% & close>=high*0.999, 626), queue/fill 未核实 assumed unbuyable; incl-sealed=infeasible counterfactual at sealed close; not-traded excluded both; cohort alloc10%/entry-day per-event exit booking (630 approx); survivorship/delisted inherited 未核实; paper only.")
print("DONE")
