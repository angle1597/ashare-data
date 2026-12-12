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




# ===== 604 tail timing concentration: construction+gate+tail copied from 599 (594/581/576), zero new params, descriptive only =====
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

# ===== 604 audit: tail entry year/month timing concentration (descriptive, no gate) =====
from collections import Counter
import itertools
assert len(top_on)==4 and len(top_off)==8
# frozen 599 facts
assert [int((top_on.year==y).sum()) for y in range(2021,2027)]==[0,2,0,0,0,2]
assert [int((top_off.year==y).sum()) for y in range(2021,2027)]==[1,1,1,1,1,3]
for d in (df,on,off,top_on,top_off):
    d["month"]=d.entry_date.str[5:7].astype(int)
    d["ym"]=d.entry_date.str[:7]

def hhi(counts):
    tot=sum(counts); sh=[c/tot for c in counts]
    h=sum(x*x for x in sh)
    return h, (1/h if h else float("nan")), max(sh), sum(sorted(sh,reverse=True)[:2])

def distinct_dist(year_ns,k):
    # exact DP: {(chosen,distinct_years): count} choosing k without replacement, grouped by year
    dp={(0,0):1}
    for n in year_ns:
        nd={}
        for (ch,di),cnt in dp.items():
            for j in range(0,min(n,k-ch)+1):
                key=(ch+j,di+(1 if j>0 else 0))
                nd[key]=nd.get(key,0)+cnt*math.comb(n,j)
        dp=nd
    tot=math.comb(sum(year_ns),k)
    return {di:dp.get((k,di),0)/tot for di in range(0,7)}, tot

for lab,sub,top in [("ON",on,top_on),("OFF",off,top_off)]:
    k=len(top); n=len(sub)
    ycounts=[int((top.year==y).sum()) for y in range(2021,2027)]
    yns=[int((sub.year==y).sum()) for y in range(2021,2027)]
    h,eff,top1,top2=hhi(ycounts)
    # HHI of subset event years (baseline concentration of opportunity) and of expected tail shares (=same shares)
    hb,effb,top1b,top2b=hhi(yns)
    print(f"\n== TAIL_TIMING {lab} subset_n={n} tail_k={k} ==")
    for y,yc,yn in zip(range(2021,2027),ycounts,yns):
        exp=k*yn/n
        tsub=top[top.year==y]
        print(f"YEAR {lab} {y} tail_n={yc} tail_share={yc/k:.4f} subset_n={yn} subset_share={yn/n:.4f} "
              f"expected_tail_n={exp:.4f} obs_minus_exp={yc-exp:+.4f} tail_rate_in_year={yc/yn if yn else float('nan'):.4f} "
              f"tail_net005_sum={tsub.net005.sum():+.6f} tail_net_share_of_tail={tsub.net005.sum()/top.net005.sum():.4f}")
    print(f"CONC_YEAR {lab} distinct_years={sum(1 for c in ycounts if c>0)}/6 hhi={h:.4f} eff_years={eff:.4f} top1_share={top1:.4f} top2_share={top2:.4f} "
          f"baseline_subset hhi={hb:.4f} eff_years={effb:.4f} top1_share={top1b:.4f} top2_share={top2b:.4f} hhi_ratio_vs_baseline={h/hb:.4f}")
    # segments
    for slab,ys in [("2021-2023",[2021,2022,2023]),("2024-2026",[2024,2025,2026])]:
        tc=int(top.year.isin(ys).sum()); sn=int(sub.year.isin(ys).sum())
        print(f"SEGMENT {lab} {slab} tail_n={tc}/{k} tail_share={tc/k:.4f} subset_n={sn}/{n} subset_share={sn/n:.4f} expected_tail_n={k*sn/n:.4f}")
    # calendar month (aggregated) + year-month
    mc=Counter(top.month); ymc=Counter(top.ym)
    mcounts=[mc.get(m,0) for m in range(1,13)]
    mh,meff,mtop1,mtop2=hhi(mcounts)
    sub_mc=[int((sub.month==m).sum()) for m in range(1,13)]
    print(f"MONTH {lab} "+" ".join(f"{m:02d}={mc.get(m,0)}" for m in range(1,13))+
          f" distinct_months={len(mc)}/12 hhi={mh:.4f} eff_months={meff:.4f} top1_share={mtop1:.4f} top2_share={mtop2:.4f}")
    print(f"MONTH_BASELINE {lab} subset "+" ".join(f"{m:02d}={c}" for m,c in zip(range(1,13),sub_mc)))
    print(f"YEARMONTH {lab} "+" ".join(f"{ym}={c}" for ym,c in sorted(ymc.items()))+f" distinct_ym={len(ymc)}")
    # quarters
    qc=Counter((int(m)-1)//3+1 for m in top.month)
    print(f"QUARTER {lab} "+" ".join(f"Q{q}={qc.get(q,0)}" for q in range(1,5)))
    # sorted timing, gaps, same-day
    ts=top.sort_values(["entry_date","sym"]).reset_index(drop=True)
    dates=[datetime.date.fromisoformat(x) for x in ts.entry_date]
    gaps=[(dates[i+1]-dates[i]).days for i in range(len(dates)-1)]
    dc=Counter(ts.entry_date)
    print(f"SPAN {lab} first={ts.entry_date.iloc[0]} last={ts.entry_date.iloc[-1]} span_days={(dates[-1]-dates[0]).days} "
          f"distinct_entry_dates={ts.entry_date.nunique()}/{k} max_same_day={max(dc.values())} gaps_days={gaps} "
          f"median_gap={float(np.median(gaps)) if gaps else float('nan'):.1f} min_gap={min(gaps) if gaps else 'na'} max_gap={max(gaps) if gaps else 'na'}")
    for _,r in ts.iterrows():
        print(f"TAIL_SORTED {lab} entry={r.entry_date} ym={r.ym} sym={r.sym} gross={r.gross:+.6f} net005={r.net005:+.6f} "
              f"net_share_of_tail={r.net005/top.net005.sum():.4f}")
    # exact reference: if k tail labels were random subset of the subset events (labels exchangeable),
    # distribution of distinct years covered. Descriptive reference only (tail is return-selected, not random).
    dist,tot=distinct_dist(yns,k)
    obs_distinct=sum(1 for c in ycounts if c>0)
    p_le=sum(p for di,p in dist.items() if di<=obs_distinct)
    p_ge=sum(p for di,p in dist.items() if di>=obs_distinct)
    exp_distinct=sum(di*p for di,p in dist.items())
    print(f"RANDOM_LABEL_REF {lab} year_ns={yns} k={k} distinct_year_dist="+
          " ".join(f"{di}:{dist[di]:.4f}" for di in range(7) if dist[di]>0)+
          f" expected_distinct={exp_distinct:.4f} obs_distinct={obs_distinct} p_distinct_le_obs={p_le:.4f} p_distinct_ge_obs={p_ge:.4f}")
    # zero-tail years vs expected
    zero_years=[y for y,c in zip(range(2021,2027),ycounts) if c==0]
    print(f"ZERO_YEARS {lab} {zero_years} subset_events_in_zero_years={sum(yns[y-2021] for y in zero_years)}/{n} "
          f"expected_tail_in_zero_years={k*sum(yns[y-2021] for y in zero_years)/n:.4f}")

# specific post-hoc sets (labelled post-hoc, not tests)
on_2226_n=int(on.year.isin([2022,2026]).sum())
p_on_all_2226=math.comb(on_2226_n,4)/math.comb(len(on),4)
print(f"\nPOSTHOC ON all4 in 2022+2026 subset_events_there={on_2226_n}/71 random_label_p={p_on_all_2226:.4f} (set chosen after seeing tails, not a test)")
off_2026_n=int((off.year==2026).sum())
# P(>=3 of 8 in 2026) hypergeometric
p_off_ge3_2026=sum(math.comb(off_2026_n,j)*math.comb(len(off)-off_2026_n,8-j) for j in range(3,9))/math.comb(len(off),8)
print(f"POSTHOC OFF >=3of8 in 2026 subset_events_2026={off_2026_n}/149 expected={8*off_2026_n/149:.4f} random_label_p_ge3={p_off_ge3_2026:.4f} (post-hoc year, not a test)")
# combined 12 tails
top_all=pd.concat([top_on,top_off])
print(f"COMBINED tail12 year "+" ".join(f"{y}={int((top_all.year==y).sum())}" for y in range(2021,2027))+
      f" distinct_years={top_all.year.nunique()}/6 distinct_ym={top_all.ym.nunique()} distinct_entry_dates={top_all.entry_date.nunique()}/12")
ch,ceff,ct1,ct2=hhi([int((top_all.year==y).sum()) for y in range(2021,2027)])
print(f"COMBINED CONC_YEAR hhi={ch:.4f} eff_years={ceff:.4f} top1_share={ct1:.4f} top2_share={ct2:.4f}")
print("TRIALS 1 audit calibre: 599 frozen global best5% tails (on k=4/off k=8) entry year/month timing only, "
      "HHI/effective-years + subset-share baseline + exact random-label distinct-year reference; 0 new parameters, 0 threshold scan, no gate added/changed, tail ex-post, no selection.")
print("NOTE descriptive only: k=4/8 tiny, one tail moving year swings shares by 25pp/12.5pp; random-label reference assumes exchangeable labels "
      "which return-selected tails violate (year return regimes differ), so p-values are scale references not significance; post-hoc sets labelled; "
      "gate from 9y panel joined by date to v2-panel events (未核实 impact); sealed limit-down deferral approx, open-fill and additive 0.5% cost unverified. "
      "Paper only, no orders, no candidate, no gate proposed.")
print("DONE")

# ===== 609 W4 gate-off 2026 tail-3 composition vs 2026 gate-off 57 (body=54 non-tail): descriptive only, no gate =====
print("\n== 609 GATE_OFF 2026 TAIL3 vs BODY54 (57 total) ==")
off26=off[off.year==2026].copy()
tail26=top_off[top_off.year==2026].copy().sort_values("entry_date")
tail_keys26=set((r.entry_date,r.sym) for r in tail26.itertuples())
body26=off26[[(r.entry_date,r.sym) not in tail_keys26 for r in off26.itertuples()]].copy()
assert len(off26)==57 and len(tail26)==3 and len(body26)==54, (len(off26),len(tail26),len(body26))
assert list(tail26.entry_date)==["2026-03-27","2026-06-08","2026-07-31"]
assert list(tail26.sym)==["sz002361","sz002631","sh603171"]
assert abs(tail26.net005.sum()-0.515476)<5e-7, tail26.net005.sum()
assert abs(off26.net005.mean()-0.000486)<1e-6, off26.net005.mean()
print(f"REPRODUCE_604 off2026_n=57 tail_n=3 tail_net005_sum={tail26.net005.sum():+.6f} off2026_mean_net005={off26.net005.mean():+.6f} OK")
for lab,d in [("OFF26_ALL57",off26),("TAIL26_3",tail26),("BODY26_54",body26)]:
    for cost in [0.0025,0.005,0.01]:
        net=d.gross-cost
        print(f"STAT609 {lab} cost={cost:.4f} n={len(d)} mean_net={net.mean():+.6f} median_net={net.median():+.6f} "
              f"p10={net.quantile(0.10):+.6f} p90={net.quantile(0.90):+.6f} min={net.min():+.6f} max={net.max():+.6f} "
              f"win_rate={(net>0).mean():.4f} sd={net.std(ddof=1) if len(d)>1 else float('nan'):.6f} sum_net={net.sum():+.6f}")
    wk,tstat=weekly(d)
    print(f"WEEKLY609 {lab} cost=0.0050 n_weeks={len(wk)} weekly_mean={wk.mean():+.6f} weekly_sd={wk.std(ddof=1):.6f} weekly_t={tstat:+.4f} entry {d.entry_date.min()}..{d.entry_date.max()}")
# decomposition of 2026 mean (pp contributions)
tail_c=tail26.net005.sum()/57; body_c=body26.net005.sum()/57
print(f"DECOMP609 off26_mean={off26.net005.mean():+.6f} tail_contrib={tail_c:+.6f} body_contrib={body_c:+.6f} check={tail_c+body_c:+.6f} "
      f"tail_sum={tail26.net005.sum():+.6f} body_sum={body26.net005.sum():+.6f} total_sum={off26.net005.sum():+.6f} "
      f"tail_share_of_events={3/57:.4f} tail_sum_over_abs_body_sum={tail26.net005.sum()/abs(body26.net005.sum()):.4f} "
      f"body_offset_frac_of_tail={abs(body26.net005.sum())/tail26.net005.sum():.4f}")
# tail members with rank within 2026 and share
ranked26=off26.sort_values("gross",ascending=False).reset_index(drop=True)
rank_of={(r.entry_date,r.sym):i+1 for i,r in ranked26.iterrows()}
for _,r in tail26.iterrows():
    print(f"TAIL26 entry={r.entry_date} month={int(r.month):02d} sym={r.sym} gross={r.gross:+.6f} net005={r.net005:+.6f} "
          f"rank_in_off26={rank_of[(r.entry_date,r.sym)]}/57 share_of_tail_sum={r.net005/tail26.net005.sum():.4f} "
          f"contrib_to_off26_mean_pp={r.net005/57*100:+.4f}")
print(f"TAIL26_GAP best_body26 gross={body26.gross.max():+.6f} net005={body26.net005.max():+.6f} entry={body26.loc[body26.gross.idxmax(),'entry_date']} "
      f"sym={body26.loc[body26.gross.idxmax(),'sym']} gap_smallest_tail_minus_best_body_gross={tail26.gross.min()-body26.gross.max():+.6f}")
dates26=[datetime.date.fromisoformat(x) for x in tail26.entry_date]
print(f"TAIL26_SPAN first={tail26.entry_date.iloc[0]} last={tail26.entry_date.iloc[-1]} span_days={(dates26[-1]-dates26[0]).days} "
      f"gaps_days={[(dates26[i+1]-dates26[i]).days for i in range(2)]} months={sorted(int(m) for m in tail26.month)}")
# body magnitude structure
pos=body26[body26.net005>0]; neg=body26[body26.net005<0]
worst3=body26.nsmallest(3,"net005"); best3b=body26.nlargest(3,"net005")
print(f"BODY26_SIGN pos_n={len(pos)}/{len(body26)} pos_sum={pos.net005.sum():+.6f} pos_mean={pos.net005.mean():+.6f} "
      f"neg_n={len(neg)}/{len(body26)} neg_sum={neg.net005.sum():+.6f} neg_mean={neg.net005.mean():+.6f} "
      f"tail_sum_over_body_pos_sum={tail26.net005.sum()/pos.net005.sum():.4f}")
print(f"BODY26_WORST3 sum={worst3.net005.sum():+.6f} mean={worst3.net005.mean():+.6f} members="+
      ",".join(f"{r.entry_date}/{r.sym}/{r.net005:+.6f}" for r in worst3.itertuples()))
print(f"BODY26_BEST3 sum={best3b.net005.sum():+.6f} mean={best3b.net005.mean():+.6f} members="+
      ",".join(f"{r.entry_date}/{r.sym}/{r.net005:+.6f}" for r in best3b.itertuples()))
print(f"MAGNITUDE609 tail_mean_net005={tail26.net005.mean():+.6f} body_mean_net005={body26.net005.mean():+.6f} "
      f"mean_gap={tail26.net005.mean()-body26.net005.mean():+.6f} tail_median={tail26.net005.median():+.6f} body_median={body26.net005.median():+.6f} "
      f"tail_min={tail26.net005.min():+.6f} body_p90={body26.net005.quantile(0.90):+.6f} body_max={body26.net005.max():+.6f} "
      f"tail_mean_over_body_sd={tail26.net005.mean()/body26.net005.std(ddof=1):.4f}")
# month table 2026 gate-off
for m in range(1,13):
    a=off26[off26.month==m]; t=tail26[tail26.month==m]; b=body26[body26.month==m]
    if len(a)==0:
        print(f"MONTH609 2026-{m:02d} all_n=0 tail_n=0 body_n=0"); continue
    print(f"MONTH609 2026-{m:02d} all_n={len(a)} tail_n={len(t)} body_n={len(b)} all_mean={a.net005.mean():+.6f} all_sum={a.net005.sum():+.6f} "
          f"tail_sum={t.net005.sum():+.6f} body_mean={b.net005.mean() if len(b) else float('nan'):+.6f} body_sum={b.net005.sum():+.6f} "
          f"body_median={b.net005.median() if len(b) else float('nan'):+.6f} body_win={(b.net005>0).mean() if len(b) else float('nan'):.4f}")
tail_months=sorted(int(m) for m in tail26.month)
for lab,ms in [("TAIL_MONTHS_03_06_07",tail_months),("NONTAIL_MONTHS",[m for m in range(1,13) if m not in tail_months])]:
    a=off26[off26.month.isin(ms)]; b=body26[body26.month.isin(ms)]; t=tail26[tail26.month.isin(ms)]
    print(f"MONTHGROUP609 {lab} months={ms} all_n={len(a)} tail_n={len(t)} body_n={len(b)} all_mean={a.net005.mean():+.6f} all_sum={a.net005.sum():+.6f} "
          f"tail_sum={t.net005.sum():+.6f} body_mean={b.net005.mean():+.6f} body_sum={b.net005.sum():+.6f} body_median={b.net005.median():+.6f} body_win={(b.net005>0).mean():.4f}")
# halves of 2026 by entry date median split? use calendar H1/H2 fixed
for lab,ms in [("2026H1",list(range(1,7))),("2026H2",list(range(7,13)))]:
    a=off26[off26.month.isin(ms)]; b=body26[body26.month.isin(ms)]; t=tail26[tail26.month.isin(ms)]
    print(f"HALF609 {lab} all_n={len(a)} tail_n={len(t)} body_n={len(b)} all_mean={a.net005.mean() if len(a) else float('nan'):+.6f} all_sum={a.net005.sum():+.6f} "
          f"tail_sum={t.net005.sum():+.6f} body_mean={b.net005.mean() if len(b) else float('nan'):+.6f} body_sum={b.net005.sum():+.6f}")
print("TRIALS609 1 audit calibre: 604 frozen gate-off tail, 2026 subset only (57=3 tail+54 body), month/magnitude/decomposition; 0 new parameters, 0 threshold scan, no gate added/changed, tail ex-post, no selection.")
print("NOTE609 descriptive only: tail is ex-post return-selected (global best5%), 2026 body defined as residual, coexistence is accounting identity not a tradable signal; "
      "k=3 tiny; gate 9y-panel join, sealed limit-down deferral, open-fill and additive cost unverified (未核实). Paper only, no orders, no candidate, no gate proposed.")
print("DONE609")


# ===== 613 W4 gate-off tail month distribution full period: 609 tail3 months vs gate-off149 tail8 months & body141 months, overlap with negative-body months; descriptive only, no gate =====
print("\n== 613 GATE_OFF149 TAIL8 vs BODY141 MONTH DISTRIBUTION FULL PERIOD ==")
body_off=rest_off.copy()
body_off["month"]=body_off.entry_date.str[5:7].astype(int)
body_off["ym"]=body_off.entry_date.str[:7]
tail_off=top_off.copy().sort_values("entry_date")
assert len(off)==149 and len(tail_off)==8 and len(body_off)==141
assert abs(off.net005.mean()-0.012574)<5e-7 and abs(body_off.net005.mean()-0.004350)<5e-7
assert sorted(int(m) for m in tail26.month)==[3,6,7]
print(f"REPRODUCE613 off_n=149 tail_n=8 body_n=141 off_mean_net005={off.net005.mean():+.6f} tail_sum={tail_off.net005.sum():+.6f} body_mean_net005={body_off.net005.mean():+.6f} body_sum={body_off.net005.sum():+.6f} tail26_months=[3, 6, 7] OK")
for lab,d in [("OFF149",off),("TAIL8",tail_off),("BODY141",body_off)]:
    for cost in [0.0025,0.005,0.01]:
        net=d.gross-cost
        print(f"STAT613 {lab} cost={cost:.4f} n={len(d)} mean_net={net.mean():+.6f} median_net={net.median():+.6f} "
              f"p10={net.quantile(0.10):+.6f} p90={net.quantile(0.90):+.6f} min={net.min():+.6f} max={net.max():+.6f} "
              f"win_rate={(net>0).mean():.4f} sd={net.std(ddof=1):.6f} sum_net={net.sum():+.6f}")
    wk,tstat=weekly(d)
    print(f"WEEKLY613 {lab} cost=0.0050 n_weeks={len(wk)} weekly_mean={wk.mean():+.6f} weekly_sd={wk.std(ddof=1):.6f} weekly_t={tstat:+.4f} entry {d.entry_date.min()}..{d.entry_date.max()}")
    for slab,ys in [("2021-2023",[2021,2022,2023]),("2024-2026",[2024,2025,2026])]:
        s=d[d.year.isin(ys)]; wk2,t2=weekly(s)
        print(f"SEGMENT613 {lab} {slab} n={len(s)} mean_net005={s.net005.mean():+.6f} median={s.net005.median():+.6f} win={(s.net005>0).mean():.4f} sum={s.net005.sum():+.6f} weekly_t={t2:+.4f} n_weeks={len(wk2)}")
    for y in range(2021,2027):
        s=d[d.year==y]
        print(f"YEAR613 {lab} {y} n={len(s)} mean_net005={s.net005.mean() if len(s) else float('nan'):+.6f} median={s.net005.median() if len(s) else float('nan'):+.6f} win={(s.net005>0).mean() if len(s) else float('nan'):.4f} sum={s.net005.sum():+.6f}")
# calendar-month table (aggregated across years)
neg_body_months=[]; tail_months_all=sorted(set(int(m) for m in tail_off.month))
month_rows={}
for m in range(1,13):
    a=off[off.month==m]; t=tail_off[tail_off.month==m]; b=body_off[body_off.month==m]
    month_rows[m]=(a,t,b)
    if len(b) and b.net005.mean()<0: neg_body_months.append(m)
    print(f"MONTH613 {m:02d} all_n={len(a)} tail_n={len(t)} body_n={len(b)} tail_share_of_tail={len(t)/8:.4f} all_share={len(a)/149:.4f} body_share={len(b)/141:.4f} "
          f"expected_tail_n={8*len(a)/149:.4f} obs_minus_exp={len(t)-8*len(a)/149:+.4f} tail_rate_in_month={len(t)/len(a) if len(a) else float('nan'):.4f} "
          f"all_mean={a.net005.mean() if len(a) else float('nan'):+.6f} all_sum={a.net005.sum():+.6f} tail_sum={t.net005.sum():+.6f} "
          f"body_mean={b.net005.mean() if len(b) else float('nan'):+.6f} body_sum={b.net005.sum():+.6f} body_median={b.net005.median() if len(b) else float('nan'):+.6f} "
          f"body_win={(b.net005>0).mean() if len(b) else float('nan'):.4f} body_neg={int(len(b)>0 and b.net005.mean()<0)}")
print(f"MONTHSETS613 tail_months={tail_months_all} neg_body_months={neg_body_months} overlap_months={sorted(set(tail_months_all)&set(neg_body_months))} "
      f"tail_only_months={sorted(set(tail_months_all)-set(neg_body_months))} neg_body_only_months={sorted(set(neg_body_months)-set(tail_months_all))} "
      f"neither_months={sorted(set(range(1,13))-set(tail_months_all)-set(neg_body_months))}")
# overlap quantified at trade level (calendar month)
for lab,ms in [("TAIL_MONTHS",tail_months_all),("NONTAIL_MONTHS",[m for m in range(1,13) if m not in tail_months_all]),
               ("NEG_BODY_MONTHS",neg_body_months),("NONNEG_BODY_MONTHS",[m for m in range(1,13) if m not in neg_body_months]),
               ("OVERLAP_TAIL_AND_NEG",sorted(set(tail_months_all)&set(neg_body_months))),
               ("TAIL_NOT_NEG",sorted(set(tail_months_all)-set(neg_body_months))),
               ("TAIL26_MONTHS_03_06_07",[3,6,7]),("NON_TAIL26_MONTHS",[m for m in range(1,13) if m not in [3,6,7]])]:
    a=off[off.month.isin(ms)]; t=tail_off[tail_off.month.isin(ms)]; b=body_off[body_off.month.isin(ms)]
    print(f"MONTHGROUP613 {lab} months={ms} all_n={len(a)} tail_n={len(t)} tail_share={len(t)/8:.4f} body_n={len(b)} "
          f"all_mean={a.net005.mean() if len(a) else float('nan'):+.6f} all_sum={a.net005.sum():+.6f} tail_sum={t.net005.sum():+.6f} tail_sum_share={t.net005.sum()/tail_off.net005.sum():.4f} "
          f"body_mean={b.net005.mean() if len(b) else float('nan'):+.6f} body_sum={b.net005.sum():+.6f} body_median={b.net005.median() if len(b) else float('nan'):+.6f} body_win={(b.net005>0).mean() if len(b) else float('nan'):.4f}")
# each tail trade with its calendar-month body and its year-month body context
for _,r in tail_off.iterrows():
    m=int(r.month); b_m=body_off[body_off.month==m]; b_ym=body_off[body_off.ym==r.ym]; a_ym=off[off.ym==r.ym]
    print(f"TAIL613 entry={r.entry_date} month={m:02d} ym={r.ym} sym={r.sym} gross={r.gross:+.6f} net005={r.net005:+.6f} in2026={int(r.year==2026)} "
          f"calmonth_body_n={len(b_m)} calmonth_body_mean={b_m.net005.mean():+.6f} calmonth_body_sum={b_m.net005.sum():+.6f} calmonth_body_neg={int(b_m.net005.mean()<0)} "
          f"ym_all_n={len(a_ym)} ym_body_n={len(b_ym)} ym_body_mean={b_ym.net005.mean() if len(b_ym) else float('nan'):+.6f} ym_body_sum={b_ym.net005.sum():+.6f} ym_body_neg={int(len(b_ym)>0 and b_ym.net005.mean()<0)}")
# year-month level: distinct ym, negative-body ym, tail ym overlap
ym_stats=[]
for ym,g in body_off.groupby("ym"):
    ym_stats.append((ym,len(g),g.net005.mean(),g.net005.sum()))
neg_yms=[ym for ym,n,mu,su in ym_stats if mu<0]
tail_yms=sorted(set(tail_off.ym))
print(f"YM613 body_distinct_ym={len(ym_stats)} neg_body_ym_n={len(neg_yms)} neg_body_ym_share={len(neg_yms)/len(ym_stats):.4f} "
      f"body_trades_in_neg_ym={int(body_off[body_off.ym.isin(neg_yms)].shape[0])}/141 body_sum_in_neg_ym={body_off[body_off.ym.isin(neg_yms)].net005.sum():+.6f} "
      f"tail_distinct_ym={len(tail_yms)} tail_yms={tail_yms} tail_ym_in_neg_body_ym={sorted(set(tail_yms)&set(neg_yms))} "
      f"tail_trades_in_neg_ym={int(tail_off[tail_off.ym.isin(neg_yms)].shape[0])}/8 tail_sum_in_neg_ym={tail_off[tail_off.ym.isin(neg_yms)].net005.sum():+.6f} "
      f"tail26_ym_in_neg={sorted(set(tail26.ym)&set(neg_yms))}")
for ym in tail_yms:
    b=body_off[body_off.ym==ym]; t=tail_off[tail_off.ym==ym]; a=off[off.ym==ym]
    print(f"TAILYM613 ym={ym} all_n={len(a)} tail_n={len(t)} body_n={len(b)} tail_sum={t.net005.sum():+.6f} "
          f"body_mean={b.net005.mean() if len(b) else float('nan'):+.6f} body_sum={b.net005.sum():+.6f} body_win={(b.net005>0).mean() if len(b) else float('nan'):.4f} all_sum={a.net005.sum():+.6f}")
# concentration / association descriptive (12 calendar months)
for lab,d,k in [("TAIL8",tail_off,8),("BODY141",body_off,141),("OFF149",off,149)]:
    counts=[int((d.month==m).sum()) for m in range(1,13)]
    h,eff,top1,top2=hhi(counts)
    print(f"CONC613 {lab} month_counts={counts} distinct_months={sum(1 for c in counts if c>0)}/12 hhi={h:.4f} eff_months={eff:.4f} top1_share={top1:.4f} top2_share={top2:.4f}")
tail_counts=np.array([int((tail_off.month==m).sum()) for m in range(1,13)],dtype=float)
body_means=np.array([body_off[body_off.month==m].net005.mean() for m in range(1,13)],dtype=float)
body_sums=np.array([body_off[body_off.month==m].net005.sum() for m in range(1,13)],dtype=float)
def rankdata(x):
    order=np.argsort(x); ranks=np.empty(len(x),dtype=float); i=0
    sx=np.array(x)[order]
    while i<len(x):
        j=i
        while j+1<len(x) and sx[j+1]==sx[i]: j+=1
        ranks[order[i:j+1]]=(i+j)/2+1; i=j+1
    return ranks
print(f"CORR613 months12 pearson_tailcount_vs_bodymean={np.corrcoef(tail_counts,body_means)[0,1]:+.4f} spearman={np.corrcoef(rankdata(tail_counts),rankdata(body_means))[0,1]:+.4f} "
      f"pearson_tailcount_vs_bodysum={np.corrcoef(tail_counts,body_sums)[0,1]:+.4f} spearman_bodysum={np.corrcoef(rankdata(tail_counts),rankdata(body_sums))[0,1]:+.4f} (n=12 months, descriptive only)")
# quarters
for q in range(1,5):
    ms=[3*q-2,3*q-1,3*q]; a=off[off.month.isin(ms)]; t=tail_off[tail_off.month.isin(ms)]; b=body_off[body_off.month.isin(ms)]
    print(f"QUARTER613 Q{q} months={ms} all_n={len(a)} tail_n={len(t)} body_n={len(b)} tail_sum={t.net005.sum():+.6f} body_mean={b.net005.mean():+.6f} body_sum={b.net005.sum():+.6f} all_mean={a.net005.mean():+.6f} all_sum={a.net005.sum():+.6f}")
# 609 tail3 months in full-period context vs other tail months
for lab,ms in [("TAIL26_MONTHS_FULL",[3,6,7]),("OTHER_TAIL_MONTHS_FULL",[m for m in tail_months_all if m not in [3,6,7]])]:
    t=tail_off[tail_off.month.isin(ms)]; b=body_off[body_off.month.isin(ms)]
    print(f"TAIL26CTX613 {lab} months={ms} tail_n={len(t)}/8 tail_sum={t.net005.sum():+.6f} body_n={len(b)} body_mean={b.net005.mean():+.6f} body_sum={b.net005.sum():+.6f}")
print("TRIALS613 1 audit calibre: 604/609 frozen gate-off tail (149=8 tail+141 body), calendar-month + year-month distribution and negative-body-month overlap only; 0 new parameters, 0 threshold scan, no gate added/changed, tail ex-post, no selection.")
print("NOTE613 descriptive only: tail is ex-post return-selected (global best5%), body is residual, negative-body month defined by body mean<0 at 0.5% cost after seeing data; k=8 tiny, one tail moving month swings tail share 12.5pp; gate 9y-panel join, sealed limit-down deferral, open-fill and additive cost unverified (未核实). Paper only, no orders, no candidate, no gate proposed.")
print("DONE613")

# ===== 618 W4 gate-off body negative months {6,7,9,12} yearly: is negativity same-sign across years or 2026-dominated; descriptive only, no gate =====
print("\n== 618 GATE_OFF BODY141 NEG_MONTHS {6,7,9,12} BY YEAR ==")
NEG=[6,7,9,12]
# recompute negative body months from 613 definition, assert frozen set
neg_recomputed=[m for m in range(1,13) if len(body_off[body_off.month==m]) and body_off[body_off.month==m].net005.mean()<0]
assert neg_recomputed==NEG, neg_recomputed
assert len(body_off)==141 and len(off)==149 and len(tail_off)==8
print(f"REPRODUCE618 neg_body_months_recomputed={neg_recomputed} body_n=141 off_n=149 tail_n=8 OK")
neg_body=body_off[body_off.month.isin(NEG)].copy()
nonneg_body=body_off[~body_off.month.isin(NEG)].copy()
print(f"NEGPOOL618 months={NEG} n={len(neg_body)} share_of_body={len(neg_body)/141:.4f} entry {neg_body.entry_date.min()}..{neg_body.entry_date.max()} "
      f"nonneg_n={len(nonneg_body)}")
for lab,d in [("NEGPOOL",neg_body),("NONNEG",nonneg_body),("BODY141",body_off)]:
    for cost in [0.0025,0.005,0.01]:
        net=d.gross-cost
        print(f"STAT618 {lab} cost={cost:.4f} n={len(d)} mean_net={net.mean():+.6f} median_net={net.median():+.6f} "
              f"p10={net.quantile(0.10):+.6f} p90={net.quantile(0.90):+.6f} win_rate={(net>0).mean():.4f} sd={net.std(ddof=1):.6f} sum_net={net.sum():+.6f}")
    wk,tstat=weekly(d)
    print(f"WEEKLY618 {lab} cost=0.0050 n_weeks={len(wk)} weekly_mean={wk.mean():+.6f} weekly_sd={wk.std(ddof=1):.6f} weekly_t={tstat:+.4f}")
    for slab,mask in [("2021-2023",d.year<=2023),("2024-2026",d.year>=2024),("EX2026",d.year<2026),("ONLY2026",d.year==2026)]:
        s=d[mask]
        if len(s):
            wk2,tw2=weekly(s)
            print(f"SEGMENT618 {lab} {slab} n={len(s)} mean_net005={s.net005.mean():+.6f} median={s.net005.median():+.6f} win={(s.net005>0).mean():.4f} sum={s.net005.sum():+.6f} weekly_t={tw2:+.4f} n_weeks={len(wk2)}")
        else:
            print(f"SEGMENT618 {lab} {slab} n=0")
    for y in range(2021,2027):
        s=d[d.year==y]
        if len(s):
            print(f"YEAR618 {lab} {y} n={len(s)} mean_net005={s.net005.mean():+.6f} median={s.net005.median():+.6f} win={(s.net005>0).mean():.4f} sum={s.net005.sum():+.6f}")
        else:
            print(f"YEAR618 {lab} {y} n=0")
# control diff (descriptive, post-hoc months; Welch t on trade net005, not significance)
a=neg_body.net005; b=nonneg_body.net005
welch_t=(a.mean()-b.mean())/np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
print(f"CONTROL618 negpool_mean={a.mean():+.6f} nonneg_mean={b.mean():+.6f} diff_neg_minus_nonneg={a.mean()-b.mean():+.6f} welch_t_descriptive={welch_t:+.4f} (months post-hoc, not a test)")
# per negative month by year
for m in NEG:
    d=body_off[body_off.month==m]
    print(f"\n-- MONTH618 {m:02d} body_n={len(d)} mean_net005={d.net005.mean():+.6f} sum={d.net005.sum():+.6f} median={d.net005.median():+.6f} win={(d.net005>0).mean():.4f} --")
    neg_years=[]; pos_years=[]; zero_years=[]
    for y in range(2021,2027):
        s=d[d.year==y]
        if len(s):
            print(f"MONTHYEAR618 {m:02d} {y} n={len(s)} mean_net005={s.net005.mean():+.6f} median={s.net005.median():+.6f} win={(s.net005>0).mean():.4f} sum={s.net005.sum():+.6f} share_of_month_n={len(s)/len(d):.4f}")
            (neg_years if s.net005.mean()<0 else pos_years if s.net005.mean()>0 else zero_years).append(y)
        else:
            print(f"MONTHYEAR618 {m:02d} {y} n=0")
            zero_years.append(y)
    ex=d[d.year<2026]; only=d[d.year==2026]
    print(f"MONTH618_SUMMARY {m:02d} neg_years={neg_years} pos_years={pos_years} no_trade_years={[y for y in range(2021,2027) if len(d[d.year==y])==0]} "
          f"ex2026_n={len(ex)} ex2026_mean={ex.net005.mean() if len(ex) else float('nan'):+.6f} ex2026_sum={ex.net005.sum():+.6f} "
          f"only2026_n={len(only)} only2026_mean={only.net005.mean() if len(only) else float('nan'):+.6f} only2026_sum={only.net005.sum():+.6f} "
          f"share2026_n={len(only)/len(d):.4f} share2026_sum_over_month_sum={only.net005.sum()/d.net005.sum() if d.net005.sum()!=0 else float('nan'):.4f} "
          f"ex2026_still_neg={int(len(ex)>0 and ex.net005.mean()<0)}")
# pooled sign consistency + 2026 dominance
for lab,d in [("NEGPOOL",neg_body)]+[(f"MONTH{m:02d}",body_off[body_off.month==m]) for m in NEG]:
    yrs=[(y,d[d.year==y]) for y in range(2021,2027) if len(d[d.year==y])]
    neg_y=[y for y,s in yrs if s.net005.mean()<0]; pos_y=[y for y,s in yrs if s.net005.mean()>0]
    ex=d[d.year<2026]; only=d[d.year==2026]
    print(f"SIGN618 {lab} years_with_trades={len(yrs)}/6 neg_years={neg_y} pos_years={pos_y} "
          f"neg_year_frac={len(neg_y)/len(yrs) if yrs else float('nan'):.4f} ex2026_mean={ex.net005.mean() if len(ex) else float('nan'):+.6f} "
          f"only2026_mean={only.net005.mean() if len(only) else float('nan'):+.6f} share2026_n={len(only)/len(d):.4f} "
          f"share2026_sum={only.net005.sum()/d.net005.sum() if d.net005.sum()!=0 else float('nan'):.4f}")
# year x month n/mean matrix compact
for y in range(2021,2027):
    cells=[]
    for m in NEG:
        s=body_off[(body_off.year==y)&(body_off.month==m)]
        cells.append(f"{m:02d}:n={len(s)},mean={s.net005.mean():+.6f}" if len(s) else f"{m:02d}:n=0")
    print(f"MATRIX618 {y} "+" ".join(cells))
print("TRIALS618 1 audit calibre: 613 frozen negative body months {6,7,9,12} (body141 residual), yearly n/mean/sum + ex-2026 vs 2026 only; 0 new parameters, 0 threshold scan, no gate added/changed, months post-hoc, no selection.")
print("NOTE618 descriptive only: negative months defined after seeing full-period body means, yearly cells tiny (some n=0/1/2), sign counts are accounting description not seasonality evidence; gate 9y-panel join, sealed limit-down deferral, open-fill and additive cost unverified (未核实). Paper only, no orders, no candidate, no gate proposed.")
print("DONE618")
