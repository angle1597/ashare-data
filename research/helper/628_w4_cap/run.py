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
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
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
    rows.append(dict(t=t,i=i,x=x,entry_date=days[t],signal_date=days[t-1],sym=syms[i],exit_date=days[x],
                     defer=defer,gross=ex/en-1,ok=ok,sealed_at_exit=sd))
df=pd.DataFrame(rows)
assert len(df)==220
net005_mean=df.gross.mean()-0.005
print(f"\n== ADJ220 n={len(df)} defer_gt0={int((df.defer>0).sum())} max_defer={int(df.defer.max())} "
      f"exit_invalid={int((~df.ok).sum())} exit_sealed_dn={int(df.sealed_at_exit.sum())} "
      f"entry {df.entry_date.min()}..{df.entry_date.max()} mean_net005={net005_mean:+.6f} ==")
assert abs(net005_mean-0.008498)<5e-7, f"576 reproduction failed {net005_mean}"
print("REPRODUCE_576 funnel_adj220=220 mean_net005=+0.008498 OK")

AMT=np.where(np.isfinite(C)&(np.nan_to_num(V)>0),Cf*np.nan_to_num(V),0.0)*100.0
amt20=np.zeros_like(AMT)
cs=np.cumsum(AMT,0); amt20[19:]=(cs[19:]-np.vstack([np.zeros((1,AMT.shape[1])),cs[:-20]]))/20.0; amt20[:19]=cs[:19]/np.arange(1,20)[:,None]
df["amt_sig"]=[AMT[r.t-1,r.i] for r in df.itertuples()]
df["amt_entry"]=[AMT[r.t,r.i] for r in df.itertuples()]
df["amt20_sig"]=[amt20[r.t-1,r.i] for r in df.itertuples()]
df["amt_exit"]=[AMT[r.x,r.i] for r in df.itertuples()]
del AMT,amt20,cs,V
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

# ===== 628 W4 portfolio capacity: participation caps 5%/10%, capital 10w/100w/1000w, slots 1/8 + same-day equal split; amount=Cf*V*100 estimated UNVERIFIED (624 calibre); no impact function fitted, only breakeven extra-cost budget; descriptive only =====
print("\n== 628 W4 CAPACITY ==")
print("AMOUNT_DEF yuan_est=Cf*V*100, V assumed lots, Cf adjusted close not raw/VWAP, official amount absent -> UNVERIFIED; entry buy is at OPEN auction, auction amount/share unknown -> entry-day full-day amount overstates auction capacity, UNVERIFIED")
assert len(df)==220 and int((~df.gate_on).sum())==149 and int(df.gate_on.sum())==71
assert abs(df.gross.mean()-0.013498)<5e-7 and abs(df.loc[~df.gate_on,'gross'].mean()-0.017574)<5e-7
def qw(x):
    qs=[.05,.10,.25,.50,.75,.90,.95]
    return " ".join(f"p{int(q*100)}={np.quantile(x,q)/1e4:.1f}" for q in qs)+f" mean={x.mean()/1e4:.1f} min={x.min()/1e4:.2f} max={x.max()/1e4:.1f} zeros={int((x<=0).sum())}"
for lab,sub in [("FULL220",df),("GATE_OFF149",df[~df.gate_on])]:
    print(f"\n-- {lab} n={len(sub)} entry_days={sub.entry_date.nunique()} entry {sub.entry_date.min()}..{sub.entry_date.max()} gross_mean={sub.gross.mean():+.6f} --")
    for b in ["amt_sig","amt_entry","amt20_sig","amt_exit"]:
        print(f"AMT_WAN628 {lab} {b} {qw(sub[b].values)}")
    print(f"AMT_RATIO628 {lab} entry/sig med={np.median(sub.amt_entry/sub.amt_sig):.3f} p10={np.quantile(sub.amt_entry/sub.amt_sig,.1):.3f} p90={np.quantile(sub.amt_entry/sub.amt_sig,.9):.3f} exit/entry med={np.median(sub.amt_exit/sub.amt_entry):.3f}")
    # events per entry day (portfolio concurrency, hold t->t+1)
    per=sub.groupby("entry_date").size()
    print(f"PERDAY628 {lab} days={len(per)} mean={per.mean():.4f} med={per.median():.1f} p90={per.quantile(.9):.1f} max={per.max()} dist="+" ".join(f"{k}:{int((per==k).sum())}" for k in sorted(per.unique())))
    for rate in (0.05,0.10):
        for cap in (1e5,1e6,1e7):
            for slots in (1,8):
                order=cap/slots
                print(f"OVER628 {lab} rate={rate*100:.0f}% capital_wan={cap/1e4:.0f} slots={slots} order_wan={order/1e4:.2f} "
                      f"over_sig={(order>rate*sub.amt_sig).mean()*100:.2f}% over_entry={(order>rate*sub.amt_entry).mean()*100:.2f}% "
                      f"over_amt20sig={(order>rate*sub.amt20_sig).mean()*100:.2f}% over_exit_sell={(order>rate*sub.amt_exit).mean()*100:.2f}% "
                      f"part_entry_med={np.median(order/sub.amt_entry)*100:.3f}% p90={np.quantile(order/sub.amt_entry,.9)*100:.3f}% p99={np.quantile(order/sub.amt_entry,.99)*100:.3f}% "
                      f"fill_frac_entry_mean={np.minimum(1.0,rate*sub.amt_entry/order).mean():.4f} fill_frac_exit_mean={np.minimum(1.0,rate*sub.amt_exit/order).mean():.4f}")
    for rate in (0.05,0.10):
        for slots in (1,8):
            imp=slots*rate*sub.amt_entry
            print(f"IMPLIED_MAXCAP628 {lab} rate={rate*100:.0f}% slots={slots} base=entry {qw(imp.values)}")
    # same-day portfolio batch: capital split equally among that day's events; day capacity eq = k*rate*min(amt_entry), sum = rate*sum
    for rate in (0.05,0.10):
        eq=[]; sm=[]; ks=[]
        for _,g in sub.groupby("entry_date"):
            eq.append(len(g)*rate*g.amt_entry.min()); sm.append(rate*g.amt_entry.sum()); ks.append(len(g))
        eq=np.array(eq); sm=np.array(sm)
        print(f"DAYBATCH628 {lab} rate={rate*100:.0f}% eq_daycap_wan {qw(eq)} ge10w={(eq>=1e5).mean()*100:.2f}% ge100w={(eq>=1e6).mean()*100:.2f}% ge1000w={(eq>=1e7).mean()*100:.2f}% "
              f"sum_daycap_wan {qw(sm)} sum_ge100w={(sm>=1e6).mean()*100:.2f}% sum_ge1000w={(sm>=1e7).mean()*100:.2f}%")
    # segments + yearly: amt_entry median and 1000w/1slot & 100w/1slot & 1000w/8slot over_entry at 5%
    for slab,m in [("2021-2023",sub.year<=2023),("2024-2026",sub.year>=2024)]+[(str(y),sub.year==y) for y in range(2021,2027)]:
        s=sub[m]
        if len(s)==0: print(f"SEG628 {lab} {slab} n=0"); continue
        print(f"SEG628 {lab} {slab} n={len(s)} gross_mean={s.gross.mean():+.6f} net005_mean={s.net005.mean():+.6f} amt_entry_med_wan={s.amt_entry.median()/1e4:.1f} amt_sig_med_wan={s.amt_sig.median()/1e4:.1f} "
              f"over5_entry_100w1={(1e6>0.05*s.amt_entry).mean()*100:.2f}% over5_entry_1000w8={(1.25e6>0.05*s.amt_entry).mean()*100:.2f}% over5_entry_1000w1={(1e7>0.05*s.amt_entry).mean()*100:.2f}% over10_entry_1000w1={(1e7>0.10*s.amt_entry).mean()*100:.2f}%")
    # impact-cost boundary: NO function; breakeven extra cost budgets (mean/median) and cost sensitivity
    for cost in (0.0025,0.005,0.01):
        net=sub.gross-cost
        print(f"COST628 {lab} cost={cost:.4f} mean_net={net.mean():+.6f} median_net={net.median():+.6f} win={(net>0).mean():.4f}")
    print(f"BREAKEVEN628 {lab} gross_mean={sub.gross.mean():+.6f} gross_median={sub.gross.median():+.6f} extra_budget_over_0.5pct_to_zero_mean={sub.gross.mean()-0.005:+.6f} "
          f"total_cost_to_zero_mean={sub.gross.mean():+.6f} total_cost_to_zero_median={sub.gross.median():+.6f} (arithmetic budget only, impact vs participation relation UNVERIFIED, no function fitted)")
    # participation vs gross descriptive buckets at 100w single / 1000w single (ex-post amount, not a rule)
    for cap in (1e6,1e7):
        part=cap/sub.amt_entry
        for lo,hi in [(0,0.01),(0.01,0.05),(0.05,0.10),(0.10,9e9)]:
            m=(part>lo)&(part<=hi) if lo>0 else (part<=hi)
            s=sub[m]
            print(f"PARTBUCKET628 {lab} capital_wan={cap/1e4:.0f} part_entry=({lo*100:.0f}%,{hi*100 if hi<9 else 999:.0f}%] n={len(s)} gross_mean={s.gross.mean() if len(s) else float('nan'):+.6f} net005_mean={s.net005.mean() if len(s) else float('nan'):+.6f} (ex-post full-day amount bucket, descriptive, not impact estimate)")

for lab,sub in [("FULL220",df),("GATE_OFF149",df[~df.gate_on]),("GATE_ON71",df[df.gate_on])]:
    wk=sub.net005.groupby(sub.week).mean()
    print(f"WEEKLY628 {lab} n={len(sub)} n_weeks={len(wk)} weekly_mean={wk.mean():+.6f} weekly_t={wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk))):+.4f} net005_mean={sub.net005.mean():+.6f} net005_median={sub.net005.median():+.6f} p10={sub.net005.quantile(.1):+.6f} p90={sub.net005.quantile(.9):+.6f} win={(sub.net005>0).mean():.4f}")
print("TRIALS628 1 frozen W4 rule (618/576 construction, FULL220 + GATE_OFF149 descriptive subsets); capacity grid 2 rates x 3 capitals x 2 slots x 4 amount bases + same-day batch, all reported, 0 params selected, 0 filters derived, no impact function.")
print("NOTE628 amount estimated Cf*V*100 UNVERIFIED; open-auction amount unknown so entry-day participation understates auction participation (capacity overstated); caps are assumed participation limits not impact estimates; fill_frac is mechanical cap arithmetic assuming capped remainder unfilled, price impact/slippage within cap UNVERIFIED; hold t->t+1 so capital recycles ~next day but signals sparse (entry days above), idle-cash drag not in capacity numbers; sealed-LD deferral approx. Paper only, no orders, no candidate.")
print("DONE628")
