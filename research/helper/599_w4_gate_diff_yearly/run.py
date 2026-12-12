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

def weekly(d,cost=0.005):
    wk=(d.gross-cost).groupby(d.week).mean()
    tstat=wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk))) if len(wk)>1 else np.nan
    return wk,tstat
def stats(d,label):
    print(f"\n-- {label} n={len(d)} share={len(d)/220:.4f} entry {d.entry_date.min()}..{d.entry_date.max()} --")
    for cost in [0.0,0.0025,0.005,0.01]:
        net=d.gross-cost
        print(f"STAT {label} cost={cost:.4f} n={len(d)} mean_net={net.mean():+.6f} median_net={net.median():+.6f} "
              f"p10={net.quantile(0.10):+.6f} p90={net.quantile(0.90):+.6f} win_rate={(net>0).mean():.4f} sd={net.std(ddof=1):.6f} sum_net={net.sum():+.6f}")
    wk,tstat=weekly(d)
    print(f"WEEKLY {label} cost=0.0050 n_weeks={len(wk)} weekly_mean={wk.mean():+.6f} weekly_sd={wk.std(ddof=1):.6f} weekly_t={tstat:+.4f}")
    for lab2,m in [("2021-2023",d.year<=2023),("2024-2026",d.year>=2024)]:
        sub=d[m]; net=sub.gross-0.005
        if len(sub):
            wk2,tw2=weekly(sub)
            print(f"SEGMENT {label} {lab2} n={len(sub)} mean_net005={net.mean():+.6f} median={net.median():+.6f} win={(net>0).mean():.4f} weekly_t={tw2:+.4f} n_weeks={len(wk2)}")
        else:
            print(f"SEGMENT {label} {lab2} n=0")
    for y in range(2021,2027):
        sub=d[d.year==y]; net=sub.gross-0.005
        if len(sub):
            print(f"YEAR {label} {y} n={len(sub)} mean_net005={net.mean():+.6f} median={net.median():+.6f} win={(net>0).mean():.4f}")
        else:
            print(f"YEAR {label} {y} n=0")
    return wk,tstat

wk_full,t_full=stats(df,"FULL220")
on=df[df.gate_on]; off=df[~df.gate_on]
wk_on,t_on=stats(on,"GATE_ON")
wk_off,t_off=stats(off,"GATE_OFF")



# ===== 599 audit: 594 decomposition split by entry year (global best5% tail membership frozen) =====
import math
assert len(off)==149 and len(on)==71
off_mean005=off.net005.mean(); on_mean005=on.net005.mean()
print(f"\nREPRODUCE_581 gate_off_n=149 mean_net005={off_mean005:+.6f} median={off.net005.median():+.6f} win={(off.net005>0).mean():.4f} weekly_t={t_off:+.4f}")
assert abs(off_mean005-0.012574)<5e-7
print(f"REPRODUCE_581 gate_on_n=71 mean_net005={on_mean005:+.6f} median={on.net005.median():+.6f} win={(on.net005>0).mean():.4f} weekly_t={t_on:+.4f} sum_net005={on.net005.sum():+.6f}")
assert abs(on_mean005-(-0.000056))<5e-7
ranked_on=on.sort_values("gross",ascending=False).reset_index(drop=True)
ranked_off=off.sort_values("gross",ascending=False).reset_index(drop=True)
k_on=math.ceil(0.05*len(on)); k_off=math.ceil(0.05*len(off))
top_on=ranked_on.iloc[:k_on]; rest_on=ranked_on.iloc[k_on:]
top_off=ranked_off.iloc[:k_off]; rest_off=ranked_off.iloc[k_off:]
print(f"TRIM_DEF global_best5pct on_k=ceil(0.05*71)={k_on} off_k=ceil(0.05*149)={k_off} rank_by=gross "
      f"on_thresh_gross={top_on.gross.iloc[-1]:+.6f} on_next_gross={rest_on.gross.iloc[0]:+.6f} "
      f"off_thresh_gross={top_off.gross.iloc[-1]:+.6f} off_next_gross={rest_off.gross.iloc[0]:+.6f}")
print(f"REPRODUCE_586 off_rest141 n={len(rest_off)} mean_net005={rest_off.net005.mean():+.6f}")
assert len(rest_off)==141 and abs(rest_off.net005.mean()-0.004350)<5e-7
print(f"REPRODUCE_594 on_rest67 n={len(rest_on)} mean_net005={rest_on.net005.mean():+.6f}")
assert len(rest_on)==67 and abs(rest_on.net005.mean()-(-0.012078))<5e-7
# full-period decomposition (594): mean = tail_sum/n_subset + rest_sum/n_subset
on_top_c=top_on.net005.sum()/len(on); off_top_c=top_off.net005.sum()/len(off)
on_rest_c=rest_on.net005.sum()/len(on); off_rest_c=rest_off.net005.sum()/len(off)
full_total=on_mean005-off_mean005; full_tail=on_top_c-off_top_c; full_body=on_rest_c-off_rest_c
print(f"FULL_DECOMP on_mean={on_mean005:+.6f} off_mean={off_mean005:+.6f} total_diff={full_total:+.6f} "
      f"on_tail_contrib={on_top_c:+.6f} off_tail_contrib={off_top_c:+.6f} tail_diff={full_tail:+.6f} "
      f"on_body_contrib={on_rest_c:+.6f} off_body_contrib={off_rest_c:+.6f} body_diff={full_body:+.6f} "
      f"check_tail_plus_body={full_tail+full_body:+.6f}")
assert abs(full_total-(-0.012630))<5e-7, full_total
assert abs(full_tail-(0.002884))<5e-7, full_tail
assert abs(full_body-(-0.015515))<5e-7, full_body
print("REPRODUCE_594 total_diff=-0.012630 (-1.2630pp) tail_diff=+0.002884 (+0.2884pp) body_diff=-0.015515 (-1.5515pp) OK")

# tail membership flags on df (entry_date+sym unique? assert)
assert df.duplicated(subset=["entry_date","sym"]).sum()==0
tail_keys=set((r.entry_date,r.sym) for r in list(top_on.itertuples())+list(top_off.itertuples()))
df["is_tail"]=[(r.entry_date,r.sym) in tail_keys for r in df.itertuples()]
print(f"TAIL_BY_YEAR on "+" ".join(f"{y}={int((top_on.year==y).sum())}" for y in range(2021,2027))+
      " off "+" ".join(f"{y}={int((top_off.year==y).sum())}" for y in range(2021,2027)))
for lab,top in [("ON",top_on),("OFF",top_off)]:
    for _,r in top.iterrows():
        print(f"TAIL_MEMBER {lab} entry={r.entry_date} sym={r.sym} gross={r.gross:+.6f} net005={r.net005:+.6f}")

# A) within-year decomposition: yearly mean diff = tail_contrib_diff + body_contrib_diff,
#    contrib = group_sum_that_year / n_subset_that_year (denominator = all events that year, incl tail)
print("\n== A WITHIN-YEAR DECOMP (denominator=n subset that year; tail membership = global 594 best5%) ==")
rowsA=[]
for y in range(2021,2027):
    o=on[on.year==y]; f=off[off.year==y]
    ot=o[o.apply(lambda r:(r.entry_date,r.sym) in tail_keys,axis=1)]; ob=o.drop(ot.index)
    ft=f[f.apply(lambda r:(r.entry_date,r.sym) in tail_keys,axis=1)]; fb=f.drop(ft.index)
    def c(sub,n): return sub.net005.sum()/n if n else float("nan")
    tot=o.net005.mean()-f.net005.mean()
    td=c(ot,len(o))-c(ft,len(f)); bd=c(ob,len(o))-c(fb,len(f))
    rowsA.append(dict(year=y,total=tot,tail=td,body=bd))
    print(f"YEAR_DECOMP {y} on_n={len(o)} on_tail_n={len(ot)} on_body_n={len(ob)} off_n={len(f)} off_tail_n={len(ft)} off_body_n={len(fb)} "
          f"on_mean={o.net005.mean():+.6f} off_mean={f.net005.mean():+.6f} total_diff={tot:+.6f} "
          f"on_tail_contrib={c(ot,len(o)):+.6f} off_tail_contrib={c(ft,len(f)):+.6f} tail_diff={td:+.6f} "
          f"on_body_contrib={c(ob,len(o)):+.6f} off_body_contrib={c(fb,len(f)):+.6f} body_diff={bd:+.6f} "
          f"check={td+bd:+.6f} on_body_mean={ob.net005.mean() if len(ob) else float('nan'):+.6f} off_body_mean={fb.net005.mean() if len(fb) else float('nan'):+.6f} "
          f"body_mean_diff={(ob.net005.mean()-fb.net005.mean()):+.6f} on_win={(o.net005>0).mean():.4f} off_win={(f.net005>0).mean():.4f}")
# segments same calibre
for lab,ys in [("2021-2023",[2021,2022,2023]),("2024-2026",[2024,2025,2026])]:
    o=on[on.year.isin(ys)]; f=off[off.year.isin(ys)]
    ot=o[o.apply(lambda r:(r.entry_date,r.sym) in tail_keys,axis=1)]; ob=o.drop(ot.index)
    ft=f[f.apply(lambda r:(r.entry_date,r.sym) in tail_keys,axis=1)]; fb=f.drop(ft.index)
    td=ot.net005.sum()/len(o)-ft.net005.sum()/len(f); bd=ob.net005.sum()/len(o)-fb.net005.sum()/len(f)
    print(f"SEGMENT_DECOMP {lab} on_n={len(o)} on_tail_n={len(ot)} off_n={len(f)} off_tail_n={len(ft)} "
          f"on_mean={o.net005.mean():+.6f} off_mean={f.net005.mean():+.6f} total_diff={o.net005.mean()-f.net005.mean():+.6f} "
          f"tail_diff={td:+.6f} body_diff={bd:+.6f} check={td+bd:+.6f}")

# B) attribution of full-period diff by year (denominator = full subset n 71/149; sums over years = 594 full diffs)
print("\n== B FULL-PERIOD ATTRIBUTION BY YEAR (denominator=71/149; year rows sum to 594 full diffs) ==")
sum_tot=sum_tail=sum_body=0.0
for y in range(2021,2027):
    o=on[on.year==y]; f=off[off.year==y]
    ot=o[o.apply(lambda r:(r.entry_date,r.sym) in tail_keys,axis=1)]; ob=o.drop(ot.index)
    ft=f[f.apply(lambda r:(r.entry_date,r.sym) in tail_keys,axis=1)]; fb=f.drop(ft.index)
    tot=o.net005.sum()/len(on)-f.net005.sum()/len(off)
    td=ot.net005.sum()/len(on)-ft.net005.sum()/len(off)
    bd=ob.net005.sum()/len(on)-fb.net005.sum()/len(off)
    sum_tot+=tot; sum_tail+=td; sum_body+=bd
    print(f"YEAR_ATTRIB {y} on_n={len(o)} off_n={len(f)} total_attrib={tot:+.6f} tail_attrib={td:+.6f} body_attrib={bd:+.6f} check={td+bd:+.6f}")
print(f"YEAR_ATTRIB_SUM total={sum_tot:+.6f} tail={sum_tail:+.6f} body={sum_body:+.6f} "
      f"vs_full total={full_total:+.6f} tail={full_tail:+.6f} body={full_body:+.6f}")
assert abs(sum_tot-full_total)<1e-12 and abs(sum_tail-full_tail)<1e-12 and abs(sum_body-full_body)<1e-12

# sign verdicts
def sign(x): return "+" if x>0 else ("-" if x<0 else "0")
print("SIGN_A total "+" ".join(f"{r['year']}:{sign(r['total'])}" for r in rowsA))
print("SIGN_A tail "+" ".join(f"{r['year']}:{sign(r['tail'])}" for r in rowsA))
print("SIGN_A body "+" ".join(f"{r['year']}:{sign(r['body'])}" for r in rowsA))
print(f"SIGN_COUNT_A body_neg_years={sum(1 for r in rowsA if r['body']<0)}/6 tail_pos_years={sum(1 for r in rowsA if r['tail']>0)}/6 "
      f"tail_neg_years={sum(1 for r in rowsA if r['tail']<0)}/6 total_neg_years={sum(1 for r in rowsA if r['total']<0)}/6")
# costs: diffs invariant to additive cost only if tail membership fixed and... mean diff invariant, contrib diffs shift by cost*(tail share diff) - report body/tail at 0.25/1% for completeness
for cost in [0.0025,0.01]:
    ot_c=(top_on.gross-cost).sum()/len(on); ft_c=(top_off.gross-cost).sum()/len(off)
    ob_c=(rest_on.gross-cost).sum()/len(on); fb_c=(rest_off.gross-cost).sum()/len(off)
    print(f"FULL_DECOMP_COST cost={cost:.4f} total_diff={(on.gross-cost).mean()-(off.gross-cost).mean():+.6f} tail_diff={ot_c-ft_c:+.6f} body_diff={ob_c-fb_c:+.6f}")
print("TRIALS 1 audit calibre: 594 global best5% tail (on k=4/off k=8) split by entry year 2021-2026, within-year + full-attribution denominators, "
      "cost 0.5% primary (0.25/1% full check); 0 new parameters, 0 threshold scan, no gate added/changed, tail ex-post, no selection.")
print("NOTE descriptive only: tail known only after exit, not tradable; yearly n small (on 5-23/yr, off 5-57/yr) so yearly diffs noisy, sign count is description not significance; "
      "gate from 9y panel joined by date to v2-panel events (panel universes differ, 未核实 impact); sealed limit-down deferral approx no volume/queue check (unverified); "
      "open-fill assumption unverified; additive cost assumption, real slippage unverified. Paper only, no orders, no candidate, no gate proposed.")
print("DONE")
