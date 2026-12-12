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


# ===== 594 W4 gate-on right-tail audit: construction+gate copied verbatim from 586 run.py (586 copied 581/576), trim calibre copied from 586/576, zero new params =====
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


# ===== 594 audit: right-tail concentration inside GATE_ON 71 (586/576 trim calibre, descriptive only, no gate added) =====
import math
assert len(off)==149 and len(on)==71
off_mean005=off.net005.mean(); on_mean005=on.net005.mean()
print(f"\nREPRODUCE_581 gate_off_n=149 mean_net005={off_mean005:+.6f} median={off.net005.median():+.6f} "
      f"win={(off.net005>0).mean():.4f} weekly_t={t_off:+.4f}")
assert abs(off_mean005-0.012574)<5e-7, f"581 gate-off reproduction failed {off_mean005}"
print(f"REPRODUCE_581 gate_on_n=71 mean_net005={on_mean005:+.6f} median={on.net005.median():+.6f} "
      f"win={(on.net005>0).mean():.4f} weekly_t={t_on:+.4f} sum_net005={on.net005.sum():+.6f}")
assert abs(on_mean005-(-0.000056))<5e-7, f"581 gate-on reproduction failed {on_mean005}"
assert abs((on.net005>0).mean()-0.3380)<5e-5
print("REPRODUCE_581 gate_off mean_net005=+0.012574 (+1.2574%) gate_on mean_net005=-0.000056 (-0.0056%) win_on=0.3380 OK")
print(f"DIFF_ON_MINUS_OFF mean_net005={on_mean005-off_mean005:+.6f} median_diff={on.net005.median()-off.net005.median():+.6f} "
      f"win_diff_pp={((on.net005>0).mean()-(off.net005>0).mean())*100:+.4f} weekly_t_on={t_on:+.4f} weekly_t_off={t_off:+.4f}")

ranked_on=on.sort_values("gross",ascending=False).reset_index(drop=True)
k=math.ceil(0.05*len(on))
topk=ranked_on.iloc[:k]; top10=ranked_on.iloc[:10]; rest=ranked_on.iloc[k:]
print(f"TRIM_DEF subset=GATE_ON k=ceil(0.05*{len(on)})={k} rank_by=gross(=net any cost) "
      f"thresh_gross={topk.gross.iloc[-1]:+.6f} next_gross={rest.gross.iloc[0]:+.6f} "
      f"topk_gross_median={topk.gross.median():+.6f} topk_gross_max={topk.gross.max():+.6f} rest_n={len(rest)}")
# overlap with 576 full220 top11/top10 (descriptive)
ranked_full=df.sort_values("gross",ascending=False).reset_index(drop=True)
full_top11=set((r.entry_date,r.sym) for _,r in ranked_full.iloc[:11].iterrows())
full_top10=set((r.entry_date,r.sym) for _,r in ranked_full.iloc[:10].iterrows())
on_topk_set=set((r.entry_date,r.sym) for _,r in topk.iterrows())
on_top10_set=set((r.entry_date,r.sym) for _,r in top10.iterrows())
print(f"OVERLAP_576 on_top{k}_in_full_top11={len(on_topk_set&full_top11)}/{k} "
      f"on_top10_in_full_top11={len(on_top10_set&full_top11)}/10 on_top10_in_full_top10={len(on_top10_set&full_top10)}/10 "
      f"gate_on_in_full_top11={sum(1 for _,r in on.iterrows() if (r.entry_date,r.sym) in full_top11)}/11 "
      f"gate_off_in_full_top11={sum(1 for _,r in off.iterrows() if (r.entry_date,r.sym) in full_top11)}/11")

wk_rest,t_rest=stats(rest,"GATE_ON_TRIM_BEST5PCT_REST67")
# shares at 0.5% net within gate-on subset; total sum near zero -> share_of_sum explodes, also / positive sum
tot=on.net005.sum(); pos=on.loc[on.net005>0,"net005"].sum(); neg=on.loc[on.net005<=0,"net005"].sum()
for lab,sub in [(f"ON_TOP{k}_BEST5PCT",topk),("ON_TOP10",top10),("ON_REST67",rest)]:
    ssum=sub.net005.sum()
    print(f"SHARE {lab} n={len(sub)} sum_net005={ssum:+.6f} share_of_on_sum_net={ssum/tot:.4f} share_of_on_pos_sum={ssum/pos:.4f} "
          f"share_of_full220_sum_net={ssum/df.net005.sum():.4f} mean_net005={sub.net005.mean():+.6f} "
          f"median_net005={sub.net005.median():+.6f} win={(sub.net005>0).mean():.4f}")
print(f"SHARE_BASE on_total_sum_net005={tot:+.6f} on_pos_sum_net005={pos:+.6f} "
      f"on_neg_sum_net005={neg:+.6f} on_n_pos={int((on.net005>0).sum())} on_n_neg={int((on.net005<=0).sum())} "
      f"full220_sum_net005={df.net005.sum():+.6f}")
print(f"ON_TOP{k}_BY_YEAR "+" ".join(f"{y}={int((topk.year==y).sum())}" for y in range(2021,2027)))
print("ON_TOP10_BY_YEAR "+" ".join(f"{y}={int((top10.year==y).sum())}" for y in range(2021,2027)))
print(f"\n== ON_TOP10 DETAIL (rank, entry, signal, sym, exit, defer, gross, net005, in_full_top11) ==")
for rnk,(_,r) in enumerate(top10.iterrows(),1):
    print(f"TOP rank={rnk} entry={r.entry_date} signal={r.signal_date} sym={r.sym} exit={r.exit_date} defer={int(r.defer)} "
          f"gross={r.gross:+.6f} net005={r.gross-0.005:+.6f} in_full_top11={int((r.entry_date,r.sym) in full_top11)}")
# paired weekly diff rest vs gate-on (descriptive; sets overlap 67/71)
common=wk_on.index.intersection(wk_rest.index)
diff=wk_rest.loc[common]-wk_on.loc[common]
t_diff=diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))) if len(common)>1 else np.nan
print(f"\nPAIRED_WEEKLY rest-on common_weeks={len(common)} on_weeks={len(wk_on)} rest_weeks={len(wk_rest)} "
      f"diff_mean={diff.mean():+.6f} diff_sd={diff.std(ddof=1):.6f} paired_t={t_diff:+.4f} (sets overlap {len(rest)}/{len(on)}, descriptive)")
for cost in [0.0025,0.005,0.01]:
    a=on.gross-cost; b=rest.gross-cost
    print(f"DIFF cost={cost:.4f} mean_diff_rest_minus_on={b.mean()-a.mean():+.6f} median_diff={b.median()-a.median():+.6f} "
          f"win_diff_pp={((b>0).mean()-(a>0).mean())*100:+.4f}")
print(f"DIFF weekly_t rest={t_rest:+.4f} on={t_on:+.4f} diff={t_rest-t_on:+.4f}")

# ===== body-vs-tail decomposition vs 586 gate-off (same trim calibre, descriptive) =====
ranked_off=off.sort_values("gross",ascending=False).reset_index(drop=True)
k_off=math.ceil(0.05*len(off)); off_topk=ranked_off.iloc[:k_off]; off_top10=ranked_off.iloc[:10]; off_rest=ranked_off.iloc[k_off:]
wk_off_rest,t_off_rest=stats(off_rest,"GATE_OFF_TRIM_BEST5PCT_REST141_COMPARATOR586")
off_tot=off.net005.sum(); off_pos=off.loc[off.net005>0,"net005"].sum()
for lab,sub,base,posbase in [(f"OFF_TOP{k_off}_BEST5PCT",off_topk,off_tot,off_pos),("OFF_TOP10",off_top10,off_tot,off_pos),("OFF_REST141",off_rest,off_tot,off_pos)]:
    ssum=sub.net005.sum()
    print(f"SHARE586 {lab} n={len(sub)} sum_net005={ssum:+.6f} share_of_off_sum_net={ssum/base:.4f} share_of_off_pos_sum={ssum/posbase:.4f} "
          f"mean_net005={sub.net005.mean():+.6f} median_net005={sub.net005.median():+.6f} win={(sub.net005>0).mean():.4f}")
assert abs(off_rest.net005.mean()-0.004350)<5e-7, f"586 rest reproduction failed {off_rest.net005.mean()}"
print("REPRODUCE_586 off_rest141 mean_net005=+0.004350 (+0.4350%) OK")
# mean decomposition: mean = topk_sum/n_total + rest_sum/n_total (contributions in pp of subset mean)
for lab,sub_top,sub_rest,n_tot in [("ON",topk,rest,len(on)),("OFF",off_topk,off_rest,len(off))]:
    print(f"CONTRIB_BEST5PCT {lab} top{len(sub_top)}_contrib_to_mean={sub_top.net005.sum()/n_tot:+.6f} "
          f"rest{len(sub_rest)}_contrib_to_mean={sub_rest.net005.sum()/n_tot:+.6f} total_mean={sub_top.net005.sum()/n_tot+sub_rest.net005.sum()/n_tot:+.6f} "
          f"rest_mean={sub_rest.net005.mean():+.6f} rest_median={sub_rest.net005.median():+.6f} rest_win={(sub_rest.net005>0).mean():.4f}")
on_top_c=topk.net005.sum()/len(on); off_top_c=off_topk.net005.sum()/len(off)
on_rest_c=rest.net005.sum()/len(on); off_rest_c=off_rest.net005.sum()/len(off)
print(f"DECOMP_BEST5PCT on_minus_off_total={on_mean005-off_mean005:+.6f} top_contrib_diff={on_top_c-off_top_c:+.6f} "
      f"rest_contrib_diff={on_rest_c-off_rest_c:+.6f} check_sum={(on_top_c-off_top_c)+(on_rest_c-off_rest_c):+.6f} "
      f"rest_mean_diff={rest.net005.mean()-off_rest.net005.mean():+.6f} rest_median_diff={rest.net005.median()-off_rest.net005.median():+.6f} "
      f"rest_win_diff_pp={((rest.net005>0).mean()-(off_rest.net005>0).mean())*100:+.4f} rest_weekly_t_on={t_rest:+.4f} rest_weekly_t_off={t_off_rest:+.4f}")
# top10 analogue decomposition (fixed 10 each side, as tasked)
on_top10_c=top10.net005.sum()/len(on); off_top10_c=off_top10.net005.sum()/len(off)
on_rest10=ranked_on.iloc[10:]; off_rest10=ranked_off.iloc[10:]
print(f"CONTRIB_TOP10 ON top10_contrib_to_mean={on_top10_c:+.6f} rest61_contrib_to_mean={on_rest10.net005.sum()/len(on):+.6f} "
      f"rest61_mean={on_rest10.net005.mean():+.6f} rest61_median={on_rest10.net005.median():+.6f} rest61_win={(on_rest10.net005>0).mean():.4f} n_rest={len(on_rest10)}")
print(f"CONTRIB_TOP10 OFF top10_contrib_to_mean={off_top10_c:+.6f} rest139_contrib_to_mean={off_rest10.net005.sum()/len(off):+.6f} "
      f"rest139_mean={off_rest10.net005.mean():+.6f} rest139_median={off_rest10.net005.median():+.6f} rest139_win={(off_rest10.net005>0).mean():.4f} n_rest={len(off_rest10)}")
print(f"DECOMP_TOP10 on_minus_off_total={on_mean005-off_mean005:+.6f} top10_contrib_diff={on_top10_c-off_top10_c:+.6f} "
      f"rest_contrib_diff={on_rest10.net005.sum()/len(on)-off_rest10.net005.sum()/len(off):+.6f} "
      f"rest_mean_diff={on_rest10.net005.mean()-off_rest10.net005.mean():+.6f}")
# segment/year rest-vs-rest (body check by period)
for lab2,m_on,m_off in [("2021-2023",rest.year<=2023,off_rest.year<=2023),("2024-2026",rest.year>=2024,off_rest.year>=2024)]:
    a=rest[m_on]; b=off_rest[m_off]
    print(f"SEGMENT_REST {lab2} on_rest_n={len(a)} on_rest_mean005={a.net005.mean():+.6f} on_rest_win={(a.net005>0).mean():.4f} "
          f"off_rest_n={len(b)} off_rest_mean005={b.net005.mean():+.6f} off_rest_win={(b.net005>0).mean():.4f} "
          f"diff_mean={a.net005.mean()-b.net005.mean():+.6f}")
for y in range(2021,2027):
    a=rest[rest.year==y]; b=off_rest[off_rest.year==y]
    if len(a) and len(b):
        print(f"YEAR_REST {y} on_rest_n={len(a)} on_rest_mean005={a.net005.mean():+.6f} off_rest_n={len(b)} off_rest_mean005={b.net005.mean():+.6f} diff_mean={a.net005.mean()-b.net005.mean():+.6f}")
    else:
        print(f"YEAR_REST {y} on_rest_n={len(a)} off_rest_n={len(b)}")
print("COMPARE_586 gate-off149: k=ceil(0.05*149)=8 top8 share_of_sum_net=0.6726 share_of_pos=0.2748 top10 share=0.7852/0.3208 "
      "rest141 mean_net005=+0.004350 median=+0.009045 win=0.5745 weekly_t=+1.2241 (70w); gate-off mean_net005=+0.012574 win=0.5973 weekly_t=+2.4986 (71w). "
      "Gate-on71 is the complementary 71/220 of same events: concentration analogue, not independent sample.")
print("TRIALS 1 audit calibre: gate-on71 vs trim-best5%(k=4) x costs 0/0.25/0.5/1% + top4/top10 shares + segments/years + "
      "586 gate-off comparator decomposition (best5%/top10 contributions, rest-vs-rest); "
      "0 new parameters, 0 threshold scan, no gate added/changed, trim set ex-post, no selection.")
print("NOTE descriptive only: trim known only after exit, not tradable; gate-on total sum_net005 near zero so share_of_sum_net explodes/sign-flips "
      "(share_of_pos also shown, use that for concentration); gate state correlates with market regime, neither subset is a tradable filter claim "
      "and no W4 gate change proposed; gate from 9y panel joined by date to v2-panel events (panel universes differ, 未核实 impact); "
      "sealed limit-down deferral approx no volume/queue check (unverified); open-fill assumption unverified. Paper only, no orders, no candidate.")
print("DONE")
