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


# ===== 586 W4 gate-off right-tail audit: construction+gate copied verbatim from 581 run.py (581 copied 576/572+577), trim calibre copied from 576, zero new params =====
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


# ===== 586 audit: right-tail concentration inside GATE_OFF 149 (576 trim calibre, descriptive only, no gate added) =====
import math
assert len(off)==149 and len(on)==71
off_mean005=off.net005.mean()
print(f"\nREPRODUCE_581 gate_off_n=149 mean_net005={off_mean005:+.6f} median={off.net005.median():+.6f} "
      f"win={(off.net005>0).mean():.4f} weekly_t={t_off:+.4f}")
assert abs(off_mean005-0.012574)<5e-7, f"581 gate-off reproduction failed {off_mean005}"
print("REPRODUCE_581 gate_off mean_net005=+0.012574 (+1.2574%) OK")

ranked_off=off.sort_values("gross",ascending=False).reset_index(drop=True)
k=math.ceil(0.05*len(off))
topk=ranked_off.iloc[:k]; top10=ranked_off.iloc[:10]; rest=ranked_off.iloc[k:]
print(f"TRIM_DEF subset=GATE_OFF k=ceil(0.05*{len(off)})={k} rank_by=gross(=net any cost) "
      f"thresh_gross={topk.gross.iloc[-1]:+.6f} next_gross={rest.gross.iloc[0]:+.6f} "
      f"topk_gross_median={topk.gross.median():+.6f} topk_gross_max={topk.gross.max():+.6f} rest_n={len(rest)}")
# overlap with 576 full220 top11/top10 (descriptive)
ranked_full=df.sort_values("gross",ascending=False).reset_index(drop=True)
full_top11=set((r.entry_date,r.sym) for _,r in ranked_full.iloc[:11].iterrows())
full_top10=set((r.entry_date,r.sym) for _,r in ranked_full.iloc[:10].iterrows())
off_topk_set=set((r.entry_date,r.sym) for _,r in topk.iterrows())
off_top10_set=set((r.entry_date,r.sym) for _,r in top10.iterrows())
print(f"OVERLAP_576 off_top{k}_in_full_top11={len(off_topk_set&full_top11)}/{k} "
      f"off_top10_in_full_top11={len(off_top10_set&full_top11)}/10 off_top10_in_full_top10={len(off_top10_set&full_top10)}/10 "
      f"gate_off_in_full_top11={sum(1 for _,r in off.iterrows() if (r.entry_date,r.sym) in full_top11)}/11 "
      f"gate_on_in_full_top11={sum(1 for _,r in on.iterrows() if (r.entry_date,r.sym) in full_top11)}/11")

wk_rest,t_rest=stats(rest,"GATE_OFF_TRIM_BEST5PCT_REST141")
# shares at 0.5% net within gate-off subset (576 analogue: subset sum / subset total; also / positive sum)
tot=off.net005.sum(); pos=off.loc[off.net005>0,"net005"].sum()
for lab,sub in [(f"OFF_TOP{k}_BEST5PCT",topk),("OFF_TOP10",top10),("OFF_REST141",rest)]:
    s=sub.net005.sum()
    print(f"SHARE {lab} n={len(sub)} sum_net005={s:+.6f} share_of_off_sum_net={s/tot:.4f} share_of_off_pos_sum={s/pos:.4f} "
          f"share_of_full220_sum_net={s/df.net005.sum():.4f} mean_net005={sub.net005.mean():+.6f} "
          f"median_net005={sub.net005.median():+.6f} win={(sub.net005>0).mean():.4f}")
print(f"SHARE_BASE off_total_sum_net005={tot:+.6f} off_pos_sum_net005={pos:+.6f} "
      f"off_neg_sum_net005={off.loc[off.net005<=0,'net005'].sum():+.6f} off_n_pos={int((off.net005>0).sum())} "
      f"full220_sum_net005={df.net005.sum():+.6f}")
print(f"OFF_TOP{k}_BY_YEAR "+" ".join(f"{y}={int((topk.year==y).sum())}" for y in range(2021,2027)))
print("OFF_TOP10_BY_YEAR "+" ".join(f"{y}={int((top10.year==y).sum())}" for y in range(2021,2027)))
print(f"\n== OFF_TOP10 DETAIL (rank, entry, signal, sym, exit, defer, gross, net005, in_full_top11) ==")
for rnk,(_,r) in enumerate(top10.iterrows(),1):
    print(f"TOP rank={rnk} entry={r.entry_date} signal={r.signal_date} sym={r.sym} exit={r.exit_date} defer={int(r.defer)} "
          f"gross={r.gross:+.6f} net005={r.gross-0.005:+.6f} in_full_top11={int((r.entry_date,r.sym) in full_top11)}")
# paired weekly diff rest vs gate-off (descriptive; sets overlap 141/149)
common=wk_off.index.intersection(wk_rest.index)
diff=wk_rest.loc[common]-wk_off.loc[common]
t_diff=diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))) if len(common)>1 else np.nan
print(f"\nPAIRED_WEEKLY rest-off common_weeks={len(common)} off_weeks={len(wk_off)} rest_weeks={len(wk_rest)} "
      f"diff_mean={diff.mean():+.6f} diff_sd={diff.std(ddof=1):.6f} paired_t={t_diff:+.4f} (sets overlap {len(rest)}/{len(off)}, descriptive)")
for cost in [0.0025,0.005,0.01]:
    a=off.gross-cost; b=rest.gross-cost
    print(f"DIFF cost={cost:.4f} mean_diff_rest_minus_off={b.mean()-a.mean():+.6f} median_diff={b.median()-a.median():+.6f} "
          f"win_diff_pp={((b>0).mean()-(a>0).mean())*100:+.4f}")
print(f"DIFF weekly_t rest={t_rest:+.4f} off={t_off:+.4f} diff={t_rest-t_off:+.4f}")
print("COMPARE_576 full220: k=ceil(0.05*220)=11 thresh_gross=+0.130556 top10 share_of_sum_net=0.9746 share_of_pos=0.2911 "
      "top11 share=1.0418/0.3112 rest209 mean_net005=-0.000374 median=-0.001622 win=0.4880 weekly_t=+0.4891 (112w) "
      "full mean_net005=+0.008498 win=0.5136 weekly_t=+1.8168 (113w); paired diff t=-2.7361. "
      "Gate-off subset is 149/220 of same events: concentration analogue, not independent sample.")
print("TRIALS 1 audit calibre: gate-off149 vs trim-best5%(k=8) x costs 0/0.25/0.5/1% + top8/top10 shares + segments/years; "
      "0 new parameters, 0 threshold scan, no gate added/changed, trim set ex-post, no selection.")
print("NOTE descriptive only: trim known only after exit, not tradable; share_of_sum_net amplified by pos/neg offset (share_of_pos also shown); "
      "gate state correlates with market regime, gate-off subset is not a tradable filter claim and no W4 gate change proposed; "
      "gate from 9y panel joined by date to v2-panel events (panel universes differ, 未核实 impact); "
      "sealed limit-down deferral approx no volume/queue check (unverified); open-fill assumption unverified. Paper only, no orders, no candidate.")
print("DONE")

# ===== 596: 2026 gate-off 57 monthly breakdown (591 calibre, descriptive only, no gate) =====
# Month attributed by entry_date. Trimmed = remove the 3 tail trades that 591 removed from 2026
# (global best-8 of gate-off149 falling in 2026 == within-2026 best ceil(5%*57)=3, same set, asserted).
off26=off[off.year==2026].copy()
tail26=topk[topk.year==2026].copy()
tail_keys=set((r.entry_date,r.sym) for _,r in tail26.iterrows())
within26=off26.sort_values("gross",ascending=False).iloc[:3]
within_keys=set((r.entry_date,r.sym) for _,r in within26.iterrows())
rest26=off26[[(r.entry_date,r.sym) not in tail_keys for _,r in off26.iterrows()]].copy()
print(f"\n== 596 MONTHLY 2026 gate-off: n={len(off26)} entry {off26.entry_date.min()}..{off26.entry_date.max()} "
      f"tail_n={len(tail26)} tail_same_as_within2026_top3={tail_keys==within_keys} rest_n={len(rest26)} ==")
assert len(off26)==57 and len(tail26)==3 and len(rest26)==54 and tail_keys==within_keys
assert abs(off26.net005.mean()-0.000486)<5e-7, off26.net005.mean()
assert abs(rest26.net005.mean()-(-0.009032))<5e-7, rest26.net005.mean()
print(f"REPRODUCE_591 2026 gate_off57 mean_net005={off26.net005.mean():+.6f} median={off26.net005.median():+.6f} "
      f"win={(off26.net005>0).mean():.4f} sum={off26.net005.sum():+.6f} | trimmed54 mean_net005={rest26.net005.mean():+.6f} "
      f"median={rest26.net005.median():+.6f} win={(rest26.net005>0).mean():.4f} sum={rest26.net005.sum():+.6f} "
      f"tail3_sum={tail26.net005.sum():+.6f} OK")
for lab,sub in [("FULL57",off26),("TRIM54",rest26)]:
    wk26,t26=weekly(sub)
    print(f"QUANT596 {lab} net005 median={sub.net005.median():+.6f} p10={sub.net005.quantile(0.10):+.6f} p90={sub.net005.quantile(0.90):+.6f}")
    print(f"WEEKLY596 {lab} n={len(sub)} weeks={len(wk26)} weekly_mean={wk26.mean():+.6f} weekly_t={t26:+.4f}")
    for cost in [0.0025,0.005,0.01]:
        net=sub.gross-cost
        print(f"COST596 {lab} cost={cost:.4f} mean_net={net.mean():+.6f} median_net={net.median():+.6f} win={(net>0).mean():.4f}")
print("TAIL596 "+" ".join(f"{r.entry_date}/{r.sym}/gross={r.gross:+.6f}/net005={r.net005:+.6f}" for _,r in tail26.sort_values('entry_date').iterrows()))
off26["month"]=off26.entry_date.str[:7]; rest26["month"]=rest26.entry_date.str[:7]; tail26["month"]=tail26.entry_date.str[:7]
rows_m=[]
for mm in range(1,13):
    key=f"2026-{mm:02d}"
    a=off26[off26.month==key]; b=rest26[rest26.month==key]; tl=tail26[tail26.month==key]
    if len(a)==0:
        print(f"MONTH596 {key} n=0 trimmed_n=0 tail_n=0")
        rows_m.append(dict(month=key,n=0,tn=0,mean=np.nan,tmean=np.nan,sum=0.0,tsum=0.0))
    else:
        print(f"MONTH596 {key} n={len(a)} mean_net005={a.net005.mean():+.6f} median={a.net005.median():+.6f} "
              f"win={(a.net005>0).mean():.4f} sum_net005={a.net005.sum():+.6f} | trimmed_n={len(b)} "
              f"trimmed_mean={b.net005.mean():+.6f} trimmed_median={b.net005.median():+.6f} trimmed_win={(b.net005>0).mean():.4f} "
              f"trimmed_sum={b.net005.sum():+.6f} | tail_n={len(tl)} tail_sum={tl.net005.sum():+.6f}")
        rows_m.append(dict(month=key,n=len(a),tn=len(b),mean=a.net005.mean(),tmean=b.net005.mean(),
                           sum=a.net005.sum(),tsum=b.net005.sum()))
M=pd.DataFrame(rows_m); Mt=M[M.n>0]
neg_m=Mt[Mt.tsum<0]; pos_m=Mt[Mt.tsum>0]
print(f"MONTH_SUMMARY596 months_with_trades={len(Mt)} zero_trade_months={','.join(M[M.n==0].month) or 'none'} "
      f"trimmed_neg_months={len(neg_m)} ({','.join(neg_m.month)}) trimmed_pos_months={len(pos_m)} ({','.join(pos_m.month)}) "
      f"full_neg_months={int((Mt['sum']<0).sum())} full_pos_months={int((Mt['sum']>0).sum())}")
print(f"MONTH_SUM596 trimmed_total_sum={Mt.tsum.sum():+.6f} neg_month_sum={neg_m.tsum.sum():+.6f} pos_month_sum={pos_m.tsum.sum():+.6f} "
      f"neg_month_trades={int(neg_m.tn.sum())}/{len(rest26)} pos_month_trades={int(pos_m.tn.sum())}/{len(rest26)}")
worst=Mt.sort_values("tsum")
for kk in [1,2,3]:
    w=worst.iloc[:kk]
    print(f"WORST596 k={kk} months={','.join(w.month)} trimmed_sum={w.tsum.sum():+.6f} "
          f"share_of_neg_month_sum={w.tsum.sum()/neg_m.tsum.sum():.4f} trimmed_trades={int(w.tn.sum())}")
print("MONTH_RANK_BY_TRIMMED_SUM596 "+" ".join(f"{r.month}:{r.tsum:+.6f}(n{r.tn},mean{r.tmean:+.6f})" for _,r in worst.iterrows()))
print("MONTH_RANK_BY_TRIMMED_MEAN596 "+" ".join(f"{r.month}:{r.tmean:+.6f}(n{r.tn})" for _,r in Mt.sort_values('tmean').iterrows()))
# halves / quarters (entry month; 2026 data ends at last entry above, Dec may be empty/incomplete)
for lab,months in [("H1",range(1,7)),("H2",range(7,13)),("Q1",range(1,4)),("Q2",range(4,7)),("Q3",range(7,10)),("Q4",range(10,13))]:
    keys=[f"2026-{m:02d}" for m in months]
    a=off26[off26.month.isin(keys)]; b=rest26[rest26.month.isin(keys)]
    if len(a):
        print(f"PERIOD596 {lab} n={len(a)} mean_net005={a.net005.mean():+.6f} win={(a.net005>0).mean():.4f} sum={a.net005.sum():+.6f} | "
              f"trimmed_n={len(b)} trimmed_mean={b.net005.mean():+.6f} trimmed_win={(b.net005>0).mean():.4f} trimmed_sum={b.net005.sum():+.6f}")
    else:
        print(f"PERIOD596 {lab} n=0")
# leave-one-month-out / remove worst-k months (ex-post descriptive sensitivity, not a rule)
lomo=[]
for _,r in Mt.iterrows():
    b=rest26[rest26.month!=r.month]
    lomo.append((r.month,len(b),b.net005.mean()))
    print(f"LOMO596 drop={r.month} rest_n={len(b)} trimmed_mean_ex_month={b.net005.mean():+.6f}")
lo=min(lomo,key=lambda x:x[2]); hi=max(lomo,key=lambda x:x[2])
print(f"LOMO596_RANGE min_ex={lo[0]}:{lo[2]:+.6f} max_ex={hi[0]}:{hi[2]:+.6f} any_positive={any(x[2]>0 for x in lomo)}")
for kk in [1,2,3]:
    drop=list(worst.month.iloc[:kk]); b=rest26[~rest26.month.isin(drop)]
    print(f"DROP_WORST596 k={kk} drop={','.join(drop)} rest_n={len(b)} trimmed_mean={b.net005.mean():+.6f} trimmed_sum={b.net005.sum():+.6f} (ex-post, not tradable)")
print("TRIALS596 1 descriptive calibre: 2026 gate-off57 by entry month x (full, 591-trimmed54) at 0.5% + pooled costs 0.25/0.5/1% + halves/quarters + LOMO/drop-worst sensitivity; 0 new parameters, 0 threshold scan, no gate added/changed, month/tail ex-post.")
print("NOTE596 descriptive only; monthly n small, month by entry_date (signal day may be prior month-end); 2026 sample ends at last entry date above so late months may be incomplete vs calendar year (未核实 beyond panel); trim known only after exit, not tradable; gate/panel/sealed/open-fill caveats as 586/591, unverified items remain 未核实. Paper only, no orders, no candidate.")
print("DONE596")

# ===== 601: 2026-06/07 negative-cluster contemporaneous main-board EW control (descriptive, no gate) =====
# EW calibre (single, frozen here): SAME v2 panel (cache_full5_v2, 3446 main-board incl delisted,
# ST included as in 577/581 gate mret; no price>=3 / non-ST / profit filter -- market control, not
# a tradable universe). For each gate-off 2026 trade, EW gross = equal-weight mean over main stocks j
# with finite O[entry_t,j]>0, finite C[exit_x,j], V[entry_t,j]>0, V[exit_x,j]>0 and
# |C[exit_x,j]/O[entry_t,j]-1|<=0.25 (bad-adj exclusion, same 0.25 as gate Rc) of C[exit_x,j]/O[entry_t,j]-1.
# Holding aligned trade-by-trade: entry open -> actual exit close (incl. deferral, same x as W4 trade).
# EW net = EW gross - same roundtrip cost; diff = W4 net - EW net = W4 gross - EW gross (cost cancels).
# Negative cluster = 596 two dominant negative months 2026-06+2026-07 (trimmed sum share 99.00% of
# negative-month sum); full and 591/596-trimmed sets both shown. Rest-of-2026 / all-2026 = context only.
d_ew=np.load(f"{DATA}/cache_full5_v2.npz",allow_pickle=False)
O_ew=d_ew["O"].astype(float); C_ew=d_ew["C"].astype(float); V_ew=d_ew["V"].astype(float)
days_ew=[str(x)[:10] for x in d_ew["days"]]; syms_ew=[str(s) for s in d_ew["syms"]]
assert days_ew==days and syms_ew==syms, "v2 panel mismatch vs 596 construction"
main_ew=np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms_ew])
print(f"\n== 601 EW CONTROL panel T={len(days_ew)} N={len(syms_ew)} main={int(main_ew.sum())} {days_ew[0]}..{days_ew[-1]} ==")
ew_cache={}
def ew_for(t,x):
    if (t,x) in ew_cache: return ew_cache[(t,x)]
    o=O_ew[t]; c=C_ew[x]
    elig=main_ew&np.isfinite(o)&(o>0)&np.isfinite(c)&(np.nan_to_num(V_ew[t])>0)&(np.nan_to_num(V_ew[x])>0)
    r=np.full(len(o),np.nan); r[elig]=c[elig]/o[elig]-1
    bad=elig&(np.abs(r)>0.25)
    keep=elig&~bad
    out=(float(np.mean(r[keep])),float(np.median(r[keep])),int(keep.sum()),int(bad.sum()),int(elig.sum()))
    ew_cache[(t,x)]=out; return out
off26=off26.copy(); rest26=rest26.copy()
for frame in (off26,rest26):
    vals=[ew_for(int(r.t),di[r.exit_date]) for _,r in frame.iterrows()]
    frame["ew_gross"]=[v[0] for v in vals]; frame["ew_median_stock"]=[v[1] for v in vals]
    frame["ew_n"]=[v[2] for v in vals]; frame["ew_bad_excl"]=[v[3] for v in vals]
    frame["ew_net005"]=frame.ew_gross-0.005
    frame["diff005"]=frame.net005-frame.ew_net005
    assert np.allclose(frame.diff005,frame.gross-frame.ew_gross)
# reproduce 596 anchors before any 601 reading
jun_t=rest26[rest26.month=="2026-06"]; jul_t=rest26[rest26.month=="2026-07"]
assert len(jun_t)==8 and abs(jun_t.net005.mean()-(-0.032131))<5e-7, jun_t.net005.mean()
assert len(jul_t)==18 and abs(jul_t.net005.mean()-(-0.031408))<5e-7, jul_t.net005.mean()
print(f"REPRODUCE_596 jun_trim n=8 mean_net005={jun_t.net005.mean():+.6f} sum={jun_t.net005.sum():+.6f} | "
      f"jul_trim n=18 mean_net005={jul_t.net005.mean():+.6f} sum={jul_t.net005.sum():+.6f} | "
      f"junjul_trim n=26 sum={jun_t.net005.sum()+jul_t.net005.sum():+.6f} OK")
def tstat(s):
    s=pd.Series(s,dtype=float)
    return float(s.mean()/(s.std(ddof=1)/np.sqrt(len(s)))) if len(s)>1 and s.std(ddof=1)>0 else float("nan")
def report601(label,sub):
    day=sub.groupby("entry_date").agg(n=("net005","size"),w4=("net005","mean"),ew=("ew_net005","mean"),diff=("diff005","mean"))
    wk=sub.groupby("week")["diff005"].mean()
    print(f"EW601 {label} n={len(sub)} entry_days={sub.entry_date.nunique()} weeks={len(wk)} "
          f"w4_net005_mean={sub.net005.mean():+.6f} median={sub.net005.median():+.6f} win={(sub.net005>0).mean():.4f} sum={sub.net005.sum():+.6f} | "
          f"ew_gross_mean={sub.ew_gross.mean():+.6f} ew_net005_mean={sub.ew_net005.mean():+.6f} ew_net005_median_trade={sub.ew_net005.median():+.6f} "
          f"ew_pos_trade_share={(sub.ew_gross>0).mean():.4f} ew_sum_net005={sub.ew_net005.sum():+.6f} | "
          f"diff_mean={sub.diff005.mean():+.6f} diff_median={sub.diff005.median():+.6f} diff_win={(sub.diff005>0).mean():.4f} "
          f"diff_sd={sub.diff005.std(ddof=1):.6f} diff_sum={sub.diff005.sum():+.6f} | "
          f"dayw_w4_mean={day.w4.mean():+.6f} dayw_ew_net005_mean={day.ew.mean():+.6f} dayw_diff_mean={day['diff'].mean():+.6f} "
          f"day_diff_t={tstat(day['diff']):+.4f} weekly_diff_mean={wk.mean():+.6f} weekly_diff_t={tstat(wk):+.4f} | "
          f"ew_n_min={int(sub.ew_n.min())} ew_n_median={sub.ew_n.median():.1f} ew_n_max={int(sub.ew_n.max())} ew_bad_excl_max={int(sub.ew_bad_excl.max())} defer_gt0={int((sub.defer>0).sum())}")
    return day
subsets601=[
 ("JUN_FULL",off26[off26.month=="2026-06"]),("JUN_TRIM",jun_t),
 ("JUL_FULL",off26[off26.month=="2026-07"]),("JUL_TRIM",jul_t),
 ("JUNJUL_FULL",off26[off26.month.isin(["2026-06","2026-07"])]),
 ("JUNJUL_TRIM",rest26[rest26.month.isin(["2026-06","2026-07"])]),
 ("REST2026_FULL",off26[~off26.month.isin(["2026-06","2026-07"])]),
 ("REST2026_TRIM",rest26[~rest26.month.isin(["2026-06","2026-07"])]),
 ("ALL2026_FULL",off26),("ALL2026_TRIM",rest26),
]
days601={}
for lab,sub in subsets601: days601[lab]=report601(lab,sub)
for lab in ["JUNJUL_FULL","JUNJUL_TRIM","ALL2026_TRIM"]:
    sub=dict(subsets601)[lab]
    for cost in [0.0025,0.005,0.01]:
        print(f"COST601 {lab} cost={cost:.4f} w4_mean_net={sub.gross.mean()-cost:+.6f} ew_mean_net={sub.ew_gross.mean()-cost:+.6f} "
              f"diff_mean={sub.diff005.mean():+.6f} (cost-invariant)")
    # decomposition of the pooled net sum: EW part vs excess part (signs as printed)
    print(f"DECOMP601 {lab} w4_sum_net005={sub.net005.sum():+.6f} = ew_sum_net005={sub.ew_net005.sum():+.6f} + diff_sum={sub.diff005.sum():+.6f} | "
          f"ew_share_of_w4_sum={sub.ew_net005.sum()/sub.net005.sum():.4f} diff_share_of_w4_sum={sub.diff005.sum()/sub.net005.sum():.4f}")
print("\n== 601 JUNJUL_TRIM per entry day (day mean over that day's trimmed trades) ==")
day=days601["JUNJUL_TRIM"]
for dte,r in day.iterrows():
    print(f"DAY601 {dte} n={int(r.n)} w4_net005_mean={r.w4:+.6f} ew_net005={r.ew:+.6f} diff={r['diff']:+.6f}")
print(f"DAY_SUMMARY601 junjul_trim entry_days={len(day)} ew_neg_days={int((day.ew<0).sum())} ew_pos_days={int((day.ew>0).sum())} "
      f"diff_neg_days={int((day['diff']<0).sum())} diff_pos_days={int((day['diff']>0).sum())} "
      f"w4_neg_days={int((day.w4<0).sum())} corr_day_w4_ew={day.w4.corr(day.ew):+.4f}")
jj=rest26[rest26.month.isin(["2026-06","2026-07"])]
print(f"TRADE_CORR601 junjul_trim corr_w4net_ewnet={jj.net005.corr(jj.ew_net005):+.4f} n={len(jj)} "
      f"(same entry day shares one EW value; clustered, descriptive)")
print("TRIALS601 1 descriptive calibre: 596 negative months 2026-06/07 (full+trim) vs same-panel main-board EW "
      "entry-open->actual-exit-close, rest/all-2026 context; 0 new parameters, 0 threshold scan, no gate added/changed.")
print("NOTE601 descriptive only; EW includes ST/price<3 (market control, not tradable universe, no suspension/queue/"
      "limit fill check for EW legs, 未核实); EW is gross of any real EW portfolio friction beyond the flat cost shown; "
      "same-day trades share one EW value so trade-level diffs are clustered (day/weekly t shown); months/tail ex-post "
      "from 596/591, not tradable; gate/panel/sealed/open-fill caveats as 596, unverified items remain 未核实. "
      "Paper only, no orders, no candidate.")
print("DONE601")

# ===== 606: 2026-06/07 negative-cluster entry-day clustering (601 set, descriptive, no gate) =====
# Question: is the 601 negative excess (diff = W4 net - contemporaneous EW net, cost-invariant)
# concentrated in a minority of entry days, or spread uniformly day by day?
# Set frozen from 601: gate-off 2026-06+07 trimmed 26 trades / 17 entry days. No new parameter,
# no threshold scan, no gate added/changed. Day diff = mean of that day's trade diffs;
# day diff_sum = sum of that day's trade diffs (= n * day diff). Concentration shares use both
# denominators: total diff_sum (neg, pos days offset) and neg-day diff_sum (gross negative part).
jj606=rest26[rest26.month.isin(["2026-06","2026-07"])].copy()
assert len(off)==149 and len(off26)==57 and len(jj606)==26
assert jj606.entry_date.nunique()==17
assert abs(jj606.diff005.mean()-(-0.031616))<5e-7, jj606.diff005.mean()
assert abs(jj606.diff005.sum()-(-0.822022))<5e-7, jj606.diff005.sum()
assert abs(jj606.net005.mean()-(-0.031630))<5e-7 and abs(jj606.net005.sum()-(-0.822386))<5e-7
assert abs(jj606.ew_net005.mean()-(-0.000014))<5e-7
print(f"\n== 606 NEGCLUSTER ENTRY-DAY CLUSTERING junjul_trim n={len(jj606)} entry_days={jj606.entry_date.nunique()} ==")
print(f"REPRODUCE_601 gate_off=149 y2026=57 junjul_trim n=26 entry_days=17 diff_mean={jj606.diff005.mean():+.6f} "
      f"diff_sum={jj606.diff005.sum():+.6f} w4_net005_mean={jj606.net005.mean():+.6f} ew_net005_mean={jj606.ew_net005.mean():+.6f} OK")
day606=jj606.groupby("entry_date").agg(n=("diff005","size"),diff_mean=("diff005","mean"),diff_sum=("diff005","sum"),
        w4_mean=("net005","mean"),w4_sum=("net005","sum"),ew=("ew_net005","mean"),
        diff_min=("diff005","min"),diff_max=("diff005","max"),neg_trades=("diff005",lambda s:int((s<0).sum())))
assert len(day606)==17 and int(day606.n.sum())==26
assert abs(day606.diff_sum.sum()-jj606.diff005.sum())<1e-12
for dte,r in day606.iterrows():
    print(f"DAY606 {dte} n={int(r.n)} diff_mean={r.diff_mean:+.6f} diff_sum={r.diff_sum:+.6f} "
          f"w4_mean={r.w4_mean:+.6f} w4_sum={r.w4_sum:+.6f} ew_net005={r.ew:+.6f} "
          f"diff_range=[{r.diff_min:+.6f},{r.diff_max:+.6f}] neg_trades={int(r.neg_trades)}/{int(r.n)}")
# trades-per-day distribution
for nn in sorted(day606.n.unique()):
    sub=day606[day606.n==nn]
    print(f"DAYCOUNT606 n_per_day={int(nn)} days={len(sub)} day_share={len(sub)/len(day606):.4f} trades={int(sub.n.sum())} "
          f"trade_share={sub.n.sum()/len(jj606):.4f} diff_sum={sub.diff_sum.sum():+.6f} "
          f"day_diff_mean_of_days={sub.diff_mean.mean():+.6f} neg_days={int((sub.diff_mean<0).sum())}/{len(sub)}")
multi=day606[day606.n>=2]; single=day606[day606.n==1]
print(f"MULTI606 single_days={len(single)} trades={int(single.n.sum())} diff_sum={single.diff_sum.sum():+.6f} "
      f"neg_days={int((single.diff_mean<0).sum())}/{len(single)} | multi_days={len(multi)} trades={int(multi.n.sum())} "
      f"diff_sum={multi.diff_sum.sum():+.6f} neg_days={int((multi.diff_mean<0).sum())}/{len(multi)} "
      f"max_n={int(day606.n.max())} mean_n_per_day={day606.n.mean():.4f} median_n_per_day={day606.n.median():.1f}")
# day-diff distribution (unweighted over 17 days) vs trade-weighted
dd=day606.diff_mean
print(f"DAYDIFF606 days={len(dd)} mean={dd.mean():+.6f} median={dd.median():+.6f} sd={dd.std(ddof=1):.6f} "
      f"min={dd.min():+.6f} p25={dd.quantile(0.25):+.6f} p75={dd.quantile(0.75):+.6f} max={dd.max():+.6f} "
      f"neg_days={int((dd<0).sum())} pos_days={int((dd>0).sum())} neg_day_share={(dd<0).mean():.4f} t={tstat(dd):+.4f}")
print(f"TRADEDIFF606 trades={len(jj606)} mean={jj606.diff005.mean():+.6f} median={jj606.diff005.median():+.6f} "
      f"neg_trades={int((jj606.diff005<0).sum())} neg_trade_share={(jj606.diff005<0).mean():.4f} "
      f"trades_on_neg_days={int(day606.loc[dd<0,'n'].sum())} share={day606.loc[dd<0,'n'].sum()/len(jj606):.4f} "
      f"trades_on_pos_days={int(day606.loc[dd>0,'n'].sum())}")
# sign/magnitude split of day diff_sum
neg_days=day606[dd<0]; pos_days=day606[dd>0]
print(f"SPLIT606 neg_day_diff_sum={neg_days.diff_sum.sum():+.6f} ({len(neg_days)} days, {int(neg_days.n.sum())} trades) "
      f"pos_day_diff_sum={pos_days.diff_sum.sum():+.6f} ({len(pos_days)} days, {int(pos_days.n.sum())} trades) "
      f"total_diff_sum={day606.diff_sum.sum():+.6f} pos_offset_share_of_neg={pos_days.diff_sum.sum()/abs(neg_days.diff_sum.sum()):.4f}")
# concentration: worst-k entry days by diff_sum (pre-set k=1,2,3,5; descriptive, ex-post)
worst606=day606.sort_values("diff_sum")
print("WORSTDAYS606 "+" ".join(f"{d}(n{int(r.n)},diff_sum{r.diff_sum:+.6f},diff_mean{r.diff_mean:+.6f})" for d,r in worst606.iterrows()))
for kk in [1,2,3,5]:
    w=worst606.iloc[:kk]; rest_d=worst606.iloc[kk:]
    rest_tr=jj606[~jj606.entry_date.isin(w.index)]
    print(f"CONC606 worst_k={kk} days={','.join(w.index)} trades={int(w.n.sum())} trade_share={w.n.sum()/len(jj606):.4f} "
          f"diff_sum={w.diff_sum.sum():+.6f} share_of_total_diff_sum={w.diff_sum.sum()/day606.diff_sum.sum():.4f} "
          f"share_of_neg_day_diff_sum={w.diff_sum.sum()/neg_days.diff_sum.sum():.4f} | "
          f"ex_worstk trade_diff_mean={rest_tr.diff005.mean():+.6f} (n={len(rest_tr)}) "
          f"day_diff_mean={rest_d.diff_mean.mean():+.6f} (days={len(rest_d)}) ex_neg_days={int((rest_d.diff_mean<0).sum())}/{len(rest_d)}")
# leave-one-day-out range (trade-weighted and day-weighted)
lodo=[]
for dte in day606.index:
    tr=jj606[jj606.entry_date!=dte]; dy=day606.drop(index=dte)
    lodo.append((dte,tr.diff005.mean(),dy.diff_mean.mean()))
for dte,tm,dm in lodo:
    print(f"LODO606 drop={dte} trade_diff_mean_ex={tm:+.6f} day_diff_mean_ex={dm:+.6f}")
lo_t=min(lodo,key=lambda x:x[1]); hi_t=max(lodo,key=lambda x:x[1])
lo_d=min(lodo,key=lambda x:x[2]); hi_d=max(lodo,key=lambda x:x[2])
print(f"LODO606_RANGE trade_mean min_ex={lo_t[0]}:{lo_t[1]:+.6f} max_ex={hi_t[0]}:{hi_t[1]:+.6f} any_positive={any(x[1]>0 for x in lodo)} | "
      f"day_mean min_ex={lo_d[0]}:{lo_d[2]:+.6f} max_ex={hi_d[0]}:{hi_d[2]:+.6f} any_positive={any(x[2]>0 for x in lodo)}")
# June vs July day structure (same frozen split as 601)
for lab,mm in [("JUN","2026-06"),("JUL","2026-07")]:
    sub=jj606[jj606.month==mm]; ds=day606[day606.index.str[:7]==mm]
    print(f"MONTH606 {lab} trades={len(sub)} days={len(ds)} diff_mean_trade={sub.diff005.mean():+.6f} diff_sum={sub.diff005.sum():+.6f} "
          f"day_diff_mean={ds.diff_mean.mean():+.6f} day_diff_median={ds.diff_mean.median():+.6f} "
          f"neg_days={int((ds.diff_mean<0).sum())}/{len(ds)} max_n={int(ds.n.max())} "
          f"worst_day={ds.diff_sum.idxmin()} worst_day_diff_sum={ds.diff_sum.min():+.6f}")
# costs (diff cost-invariant; W4/EW levels as 601)
for cost in [0.0025,0.005,0.01]:
    print(f"COST606 junjul_trim cost={cost:.4f} w4_mean_net={jj606.gross.mean()-cost:+.6f} "
          f"ew_mean_net={jj606.ew_gross.mean()-cost:+.6f} diff_mean={jj606.diff005.mean():+.6f} (cost-invariant)")
print("TRIALS606 1 descriptive calibre: 601 junjul_trim 26 trades/17 entry days, per-day n and diff distribution, "
      "pre-set worst-k=1/2/3/5 concentration + leave-one-day-out; 0 new parameters, 0 threshold scan, no gate added/changed, worst-k ex-post.")
print("NOTE606 descriptive only; day diff shares one EW value within a day (clustered, day t shown); months/tail/worst-days ex-post, "
      "not tradable, no avoid-day rule implied; EW includes ST/price<3, EW legs fill/friction 未核实; gate/panel/sealed/open-fill caveats as 601, "
      "unverified items remain 未核实. Paper only, no orders, no candidate.")
print("DONE606")

# ===== 611: pre-entry features of 606 worst-3 entry days vs rest of negative cluster =====
# Question: do the event stocks on 606's worst-3 entry days (by day diff_sum, ex-post)
# share an ex-ante common feature vs the other 18 negative-cluster trades?
# Descriptive only: no filter, no gate, no threshold scan, no selection.
# Frozen calibre (single, set before computing features):
#   worst3 days = 3 smallest day diff_sum in 606 (asserted dates/counts below), 8 trades;
#   rest = remaining 18 trades / 14 entry days of the same 601/606 junjul_trim 26.
#   Feature 1 ret20 = adj close C[t-1]/C[t-21]-1 (20 trading intervals ending on the
#     signal/limit-up day t-1, known before entry open t; mechanically includes the
#     limit-up day). Decomposition ret20_exsig = C[t-2]/C[t-22]-1 (20 intervals ending
#     the day before the signal day) shown only to separate that mechanical part.
#   Feature 2 amt_pct20 = cross-sectional percentile (share of main-board stocks with
#     value <= event stock, among finite that day) of the stock's mean daily amount
#     (bs_aligned_v2 amt, yuan) over the 20 trading days t-20..t-1 incl. signal day,
#     ranked against every main-board stock's same-window mean ending t-1.
#     Decomposition amt_pct_sig = same percentile for signal-day amount amt[t-1] alone.
#   Missing: non-finite/non-positive closes -> ret missing (counted, not filled);
#     amt mean over finite positive days in window, day count printed per trade.
#   Summaries trade-level (8 vs 18) AND entry-day level (3 vs 14 day means, cluster-aware);
#   AUC = P(worst > rest) + 0.5*P(equal), descriptive separation only.
bs611=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
AMT611=bs611["amt"].astype(float)
assert [str(x)[:10] for x in bs611["days"]]==days and [str(s) for s in bs611["syms"]]==syms, "amt panel mismatch"
worst3_dates=list(worst606.index[:3])
assert worst3_dates==["2026-07-13","2026-07-28","2026-07-02"], worst3_dates
assert abs(worst606.diff_sum.iloc[:3].sum()-(-0.778762))<5e-7
jj611=jj606.copy()
jj611["worst3"]=jj611.entry_date.isin(worst3_dates)
assert int(jj611.worst3.sum())==8 and int((~jj611.worst3).sum())==18
assert jj611.loc[jj611.worst3,"entry_date"].nunique()==3 and jj611.loc[~jj611.worst3,"entry_date"].nunique()==14
print(f"\n== 611 WORST3 PRE-ENTRY FEATURES worst3_days={','.join(worst3_dates)} trades=8 rest_trades=18 rest_days=14 ==")
print(f"REPRODUCE_606 worst3 diff_sum={worst606.diff_sum.iloc[:3].sum():+.6f} share_total={worst606.diff_sum.iloc[:3].sum()/day606.diff_sum.sum():.4f} "
      f"junjul_trim n=26 diff_mean={jj611.diff005.mean():+.6f} diff_sum={jj611.diff005.sum():+.6f} OK")
# rolling 20d mean amount (finite positive days only) for cross-sectional ranks
amt_pos=np.where(np.isfinite(AMT611)&(AMT611>0),AMT611,np.nan)
amt20_all=pd.DataFrame(amt_pos).rolling(20,min_periods=1).mean().to_numpy()
amt20_cnt=pd.DataFrame(np.isfinite(amt_pos).astype(float)).rolling(20,min_periods=1).sum().to_numpy()
def pct_rank(day_idx,col_values,value):
    vals=col_values[main_ew]; vals=vals[np.isfinite(vals)]
    return float((vals<=value).mean()), int(len(vals))
rows611=[]
for _,r in jj611.sort_values(["entry_date","sym"]).iterrows():
    t=int(r.t); i=int(r.i)
    def ret(a,b):
        ca,cb=C_ew[a,i],C_ew[b,i]
        return float(ca/cb-1) if np.isfinite(ca) and np.isfinite(cb) and ca>0 and cb>0 else np.nan
    r20=ret(t-1,t-21); r20x=ret(t-2,t-22)
    a20=float(amt20_all[t-1,i]) if np.isfinite(amt20_all[t-1,i]) else np.nan
    p20,n20=pct_rank(t-1,amt20_all[t-1],a20) if np.isfinite(a20) else (np.nan,0)
    asig=float(AMT611[t-1,i]) if np.isfinite(AMT611[t-1,i]) and AMT611[t-1,i]>0 else np.nan
    psig,nsig=pct_rank(t-1,amt_pos[t-1],asig) if np.isfinite(asig) else (np.nan,0)
    rows611.append(dict(entry_date=r.entry_date,signal_date=r.signal_date,sym=r.sym,worst3=bool(r.worst3),
                        diff005=float(r.diff005),net005=float(r.net005),ret20=r20,ret20_exsig=r20x,
                        amt20_mean=a20,amt20_days=int(amt20_cnt[t-1,i]),amt_pct20=p20,amt_pct20_univ=n20,
                        amt_sig=asig,amt_pct_sig=psig,amt_pct_sig_univ=nsig))
F611=pd.DataFrame(rows611)
for _,r in F611.iterrows():
    print(f"TRADE611 {'WORST3' if r.worst3 else 'REST'} entry={r.entry_date} signal={r.signal_date} sym={r.sym} "
          f"diff={r.diff005:+.6f} net005={r.net005:+.6f} ret20={r.ret20:+.6f} ret20_exsig={r.ret20_exsig:+.6f} "
          f"amt_pct20={r.amt_pct20:.4f} (univ={int(r.amt_pct20_univ)},amt20_days={int(r.amt20_days)},amt20_mean_yuan={r.amt20_mean:.0f}) "
          f"amt_pct_sig={r.amt_pct_sig:.4f} (univ={int(r.amt_pct_sig_univ)},amt_sig_yuan={r.amt_sig:.0f})")
print(f"MISSING611 ret20={int(F611.ret20.isna().sum())} ret20_exsig={int(F611.ret20_exsig.isna().sum())} "
      f"amt_pct20={int(F611.amt_pct20.isna().sum())} amt_pct_sig={int(F611.amt_pct_sig.isna().sum())} "
      f"amt20_days_min={int(F611.amt20_days.min())} amt20_days_max={int(F611.amt20_days.max())}")
def auc611(a,b):
    a=np.asarray(a,dtype=float); b=np.asarray(b,dtype=float)
    a=a[np.isfinite(a)]; b=b[np.isfinite(b)]
    if not len(a) or not len(b): return np.nan
    return float(np.mean([(x>y)+0.5*(x==y) for x in a for y in b]))
def summ611(label,sub,col):
    s=sub[col].dropna()
    print(f"SUM611 {label} {col} n={len(s)} mean={s.mean():+.6f} median={s.median():+.6f} "
          f"p25={s.quantile(0.25):+.6f} p75={s.quantile(0.75):+.6f} min={s.min():+.6f} max={s.max():+.6f} sd={s.std(ddof=1):.6f}")
    return s
W3=F611[F611.worst3]; REST=F611[~F611.worst3]
for col in ["ret20","ret20_exsig","amt_pct20","amt_pct_sig","diff005"]:
    a=summ611("WORST3",W3,col); b=summ611("REST",REST,col)
    pooled=F611[col].dropna()
    print(f"CMP611 {col} mean_diff_worst_minus_rest={a.mean()-b.mean():+.6f} median_diff={a.median()-b.median():+.6f} "
          f"auc_worst_gt_rest={auc611(a,b):.4f} pooled_median={pooled.median():+.6f} "
          f"worst_above_pooled_median={int((a>pooled.median()).sum())}/{len(a)} rest_above_pooled_median={int((b>pooled.median()).sum())}/{len(b)} "
          f"range_overlap_worst_in_rest_range={int(((a>=b.min())&(a<=b.max())).sum())}/{len(a)}")
# per entry-day means (cluster-aware; worst3 = 3 days vs rest 14 days)
day611=F611.groupby(["entry_date","worst3"],as_index=False).agg(
    n=("sym","size"),diff_mean=("diff005","mean"),ret20=("ret20","mean"),
    ret20_exsig=("ret20_exsig","mean"),amt_pct20=("amt_pct20","mean"),amt_pct_sig=("amt_pct_sig","mean"))
for _,r in day611.sort_values("entry_date").iterrows():
    print(f"DAY611 {'WORST3' if r.worst3 else 'REST'} {r.entry_date} n={int(r.n)} diff_mean={r.diff_mean:+.6f} "
          f"ret20_mean={r.ret20:+.6f} ret20_exsig_mean={r.ret20_exsig:+.6f} amt_pct20_mean={r.amt_pct20:.4f} amt_pct_sig_mean={r.amt_pct_sig:.4f}")
DW=day611[day611.worst3]; DR=day611[~day611.worst3]
for col in ["ret20","ret20_exsig","amt_pct20","amt_pct_sig"]:
    a=summ611("WORST3_DAYS",DW,col); b=summ611("REST_DAYS",DR,col)
    print(f"DAYCMP611 {col} day_mean_diff={a.mean()-b.mean():+.6f} day_median_diff={a.median()-b.median():+.6f} "
          f"auc_worstday_gt_restday={auc611(a,b):.4f} worst_days_above_rest_day_median={int((a>b.median()).sum())}/3 "
          f"worst_days_below_rest_day_median={int((a<b.median()).sum())}/3")
for cost in [0.0025,0.005,0.01]:
    print(f"COST611 junjul_trim cost={cost:.4f} w4_mean_net={jj611.gross.mean()-cost:+.6f} "
          f"ew_mean_net={jj611.ew_gross.mean()-cost:+.6f} diff_mean={jj611.diff005.mean():+.6f} (cost-invariant, as 606)")
print("TRIALS611 1 descriptive calibre: 606 worst-3 entry days (8 trades) vs rest of junjul_trim (18 trades/14 days); "
      "2 pre-entry features (ret20 incl. signal day, amt_pct20) + 2 pre-set decompositions (ret20_exsig, amt_pct_sig); "
      "trade-level and day-level summaries + AUC; 0 thresholds scanned, 0 filter/gate proposed, worst-3 ex-post.")
print("NOTE611 descriptive only; worst-3 days chosen ex-post by realised diff_sum so any feature gap is not a tradable "
      "signal and no filter is implied; n=8 vs 18 trades clustered in 3 vs 14 days, no significance claim; "
      "ret20 includes the signal limit-up day (exsig decomposition shown); amt from bs_aligned_v2 (baostock amount, yuan), "
      "percentile universe = main-board finite that day (incl. ST/price<3, as EW control); adj-close suspension gaps counted "
      "as missing above; gate/panel/sealed/open-fill caveats as 606, unverified items remain 未核实. Paper only, no orders, no candidate.")
print("DONE611")

# ===== 616: W4 2026-07-28 two-case path / volume-price description (descriptive only) =====
# Question: for the two 611 worst-3-day trades entering 2026-07-28, is the extreme loss
# a continuation decline after entry, or a gap? Only describe; no filter, no new parameter.
# Frozen calibre (single, set before computing paths):
#   Cases = jj611 (601/606 junjul_trim, gate-off) trades with entry_date == 2026-07-28 (assert n=2).
#   Path window = trading days t-5 .. max(exit_x, t+1) inclusive, t = entry day index.
#   Prices O/H/L/C = adj panel cache_full5_v2; amt/isST/close_bs = bs_aligned_v2; V = adj panel volume.
#   Pre-entry fields (known at signal-day t-1 close, before entry open): 611 ret20 / ret20_exsig /
#     amt_pct20 / amt_pct_sig, gate_on/gate_dist (signal day), signal-day OHLC shape, prior-5d closes.
#   Auction-known field (known 09:25 on entry day, listed separately, NOT pre-entry): entry gap
#     O[t]/C[t-1]-1 (W4 band -4%..-3% by construction).
#   Decomposition (multiplicative, exact): gross+1 = (O[t]/C[t-1]) * (C[t]/O[t]) *
#     prod over d=t+1..x of (O[d]/C[d-1]) * (C[d]/O[d]); each factor-1 printed.
#     Verdict wording only: compare entry-gap factor vs post-entry factors (entry-day intraday,
#     overnight(s), exit-day intraday); the most negative segment names the shape. No threshold rule.
d616=np.load(f"{DATA}/cache_full5_v2.npz",allow_pickle=False)
O6,H6,L6,V6=(d616[k].astype(float) for k in "OHLV")
assert [str(x)[:10] for x in d616["days"]]==days and [str(s) for s in d616["syms"]]==syms
bs616=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
ISST6=bs616["isST"].astype(bool); CB6=bs616["close_bs"].astype(float)
cases=jj611[jj611.entry_date=="2026-07-28"].sort_values("sym").copy()
print(f"\n== 616 W4 2026-07-28 CASES n={len(cases)} ==")
assert len(cases)==2, f"expected 2 cases on 2026-07-28, got {len(cases)}"
day728=day606.loc["2026-07-28"]
print(f"REPRODUCE_606_611 2026-07-28 n={int(day728.n)} diff_sum={day728.diff_sum:+.6f} diff_mean={day728.diff_mean:+.6f} "
      f"w4_mean_net005={day728.w4_mean:+.6f} ew_net005={day728.ew:+.6f} worst3_rank=2/3 OK")
f611_by_sym={r.sym:r for _,r in F611.iterrows()}
for _,r in cases.iterrows():
    t=int(r.t); i=int(r.i); x=di[r.exit_date]; f=f611_by_sym[r.sym]
    print(f"\nCASE616 sym={r.sym} signal={r.signal_date} entry={r.entry_date} exit={r.exit_date} defer={int(r.defer)} "
          f"gross={r.gross:+.6f} net005={r.net005:+.6f} ew_gross={r.ew_gross:+.6f} ew_net005={r.ew_net005:+.6f} "
          f"diff005={r.diff005:+.6f} ew_n={int(r.ew_n)} gate_on={bool(r.gate_on)} gate_dist={r.gate_dist:+.6f}")
    # --- pre-entry fields only (known at t-1 close) ---
    sig_close_pos=(C_ew[t-1,i]-L6[t-1,i])/(H6[t-1,i]-L6[t-1,i]) if H6[t-1,i]>L6[t-1,i] else np.nan
    amt20=float(amt20_all[t-1,i])
    print(f"PRE616 sym={r.sym} ret20={f.ret20:+.6f} ret20_exsig={f.ret20_exsig:+.6f} amt_pct20={f.amt_pct20:.4f} "
          f"amt_pct_sig={f.amt_pct_sig:.4f} amt20_mean_yuan={amt20:.0f} amt_sig_yuan={f.amt_sig:.0f} "
          f"amt_sig_over_amt20={f.amt_sig/amt20:.4f} signal_close_pos_in_range={sig_close_pos:.4f} "
          f"signal_isST={bool(ISST6[t-1,i])} signal_close_bs={CB6[t-1,i]:.4f} signal_adj_close={C_ew[t-1,i]:.4f}")
    print(f"PRE616_PATH sym={r.sym} " + " ".join(
        f"{days[d]}:C={C_ew[d,i]:.4f},ret={C_ew[d,i]/C_ew[d-1,i]-1:+.6f},amt_yuan={AMT611[d,i]:.0f},amt_over_amt20={AMT611[d,i]/amt20:.4f}"
        for d in range(t-5,t)))
    # --- auction-known entry gap (separate from pre-entry) ---
    gap=O6[t,i]/C_ew[t-1,i]-1
    print(f"AUCTION616 sym={r.sym} entry_gap_O_over_prevC={gap:+.6f} entry_open_adj={O6[t,i]:.4f} prev_adj_close={C_ew[t-1,i]:.4f} "
          f"(W4 band -0.04..-0.03 by construction; known at auction, not in PRE616)")
    # --- full path t-5 .. max(x,t+1) ---
    end=max(x,t+1)
    for d in range(t-5,end+1):
        rng=H6[d,i]-L6[d,i]
        cpos=(C_ew[d,i]-L6[d,i])/rng if rng>0 else np.nan
        print(f"PATH616 sym={r.sym} {days[d]} rel_entry={d-t:+d} O={O6[d,i]:.4f} H={H6[d,i]:.4f} L={L6[d,i]:.4f} C={C_ew[d,i]:.4f} "
              f"gap_O_over_prevC={O6[d,i]/C_ew[d-1,i]-1:+.6f} intraday_C_over_O={C_ew[d,i]/O6[d,i]-1:+.6f} "
              f"close_ret={C_ew[d,i]/C_ew[d-1,i]-1:+.6f} close_pos={cpos:.4f} V={V6[d,i]:.0f} amt_yuan={AMT611[d,i]:.0f} "
              f"amt_over_amt20pre={AMT611[d,i]/amt20:.4f} isST={bool(ISST6[d,i])} close_bs={CB6[d,i]:.4f}")
    # --- exact multiplicative decomposition entry open -> exit close, plus gap leg ---
    segs=[("entry_gap",gap),("entry_day_intraday",C_ew[t,i]/O6[t,i]-1)]
    for d in range(t+1,x+1):
        segs.append((f"overnight_to_{days[d]}",O6[d,i]/C_ew[d-1,i]-1))
        segs.append((f"intraday_{days[d]}",C_ew[d,i]/O6[d,i]-1))
    prod=1.0
    for _,v in segs: prod*=1+v
    # prod includes gap leg: prod-1 = C[x]/C[t-1]-1; gross = C[x]/O[t]-1
    assert abs((prod-1)-(C_ew[x,i]/C_ew[t-1,i]-1))<1e-9
    assert abs((C_ew[x,i]/O6[t,i]-1)-r.gross)<1e-9
    post=[(k,v) for k,v in segs if k!="entry_gap"]
    worst_seg=min(segs,key=lambda kv:kv[1]); worst_post=min(post,key=lambda kv:kv[1])
    print(f"DECOMP616 sym={r.sym} " + " ".join(f"{k}={v:+.6f}" for k,v in segs) +
          f" | Cexit_over_Csignal={prod-1:+.6f} gross_entryopen_to_exitclose={r.gross:+.6f} "
          f"most_negative_segment={worst_seg[0]}:{worst_seg[1]:+.6f} most_negative_post_entry={worst_post[0]}:{worst_post[1]:+.6f}")
    for cost in [0.0025,0.005,0.01]:
        print(f"COST616 sym={r.sym} cost={cost:.4f} net={r.gross-cost:+.6f} ew_net={r.ew_gross-cost:+.6f} diff={r.diff005:+.6f} (diff cost-invariant)")
# pooled two-case event-level numbers (n=2, same entry day: no t, no terminal/drawdown meaning)
for cost in [0.0025,0.005,0.01]:
    net=cases.gross-cost
    print(f"POOL616 cost={cost:.4f} n=2 mean_net={net.mean():+.6f} median_net={net.median():+.6f} "
          f"p10={net.quantile(0.10):+.6f} p90={net.quantile(0.90):+.6f} min={net.min():+.6f} max={net.max():+.6f} "
          f"win={(net>0).mean():.4f} sum_net={net.sum():+.6f}")
print(f"POOL616 diff005 mean={cases.diff005.mean():+.6f} sum={cases.diff005.sum():+.6f} "
      f"ew_net005_mean={cases.ew_net005.mean():+.6f} defer_gt0={int((cases.defer>0).sum())}/2 "
      f"share_of_junjul_trim_diff_sum={cases.diff005.sum()/jj611.diff005.sum():.4f} "
      f"share_of_worst3_diff_sum={cases.diff005.sum()/worst606.diff_sum.iloc[:3].sum():.4f}")
print("TRIALS616 1 descriptive calibre: 2 cases (2026-07-28 entry, from 611 worst-3 days) path t-5..exit, "
      "pre-entry fields separated from auction gap and post-entry path; 0 new parameters, 0 threshold scan, "
      "0 filter/gate proposed, cases ex-post.")
print("NOTE616 descriptive only; n=2 same entry day, no significance/terminal/drawdown/weekly-t/rolling-OOS meaning; "
      "adj prices for path/decomposition, amt yuan from bs_aligned_v2, volume units as panel (未核实); "
      "sealed-limit-down/open-fill/queue caveats as 611, unverified items remain 未核实. Paper only, no orders, no candidate.")
print("DONE616")
