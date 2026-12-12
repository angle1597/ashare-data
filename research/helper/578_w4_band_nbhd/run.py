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



# ===== 578 W4 open-band neighbourhood: four bands, descriptive only =====
# Same caliber as 572 adj220 (LU_ADJ), only open band split into four.
# Partition (no double count, frozen band exact): [0.95,0.96) / [0.96,0.97] / (0.97,0.98] / (0.98,0.99]
# Reader above copied verbatim from 572 run.py (self-written parquet reader).
import os, hashlib, datetime
import pandas as pd
from scipy import stats as st
W=os.path.expanduser("~/workspace/18w-work"); DATA=W+"/data"
pq=Parquet(f"{DATA}/daily_bs.parquet")
print(f"FILE daily_bs.parquet bytes={os.path.getsize(DATA+'/daily_bs.parquet')} sha256={hashlib.sha256(pq.data).hexdigest()} num_rows={pq.nrows}")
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
LU_ADJ=lu_prevclose(C,Cf,1e-9)
H60=pd.DataFrame(H).rolling(60,min_periods=1).max().to_numpy()
L60=pd.DataFrame(L).rolling(60,min_periods=1).min().to_numpy()
H60[:60]=np.nan; L60[:60]=np.nan
with np.errstate(invalid="ignore",divide="ignore"): rp60=(Cf-L60)/(H60-L60)
s0=di["2021-01-04"]; e0=max(i for i,x in enumerate(days) if x<="2026-11-30")
BANDS=[("B1_095_096",0.95,0.96,"[0.95,0.96)"),
       ("B2_096_097_frozen",0.96,0.97,"[0.96,0.97]"),
       ("B3_097_098",0.97,0.98,"(0.97,0.98]"),
       ("B4_098_099",0.98,0.99,"(0.98,0.99]")]
def in_band(opx,k):
    if k==0: return (opx>=0.95)&(opx<0.96)
    if k==1: return (opx>=0.96)&(opx<=0.97)
    if k==2: return (opx>0.97)&(opx<=0.98)
    return (opx>0.98)&(opx<=0.99)
stages=dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05"],0)
sigs=[set() for _ in BANDS]
for t in range(max(2,s0),e0):
    a=LU_ADJ[t-1]; stages["lu_prev"]+=int(a.sum())
    a=a&~LU_ADJ[t-2]; stages["no_lu_prev2"]+=int(a.sum())
    a=a&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3); stages["main_valid_nonST_price3"]+=int(a.sum())
    a=a&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5); stages["rp60_le05"]+=int(a.sum())
    cand=np.where(a)[0]
    if len(cand):
        opx=O[t,cand]/Cf[t-1,cand]
        for k in range(4):
            keep=cand[in_band(opx,k)]
            sigs[k].update((t,int(i)) for i in keep)
print(f"FUNNEL adj "+" ".join(f"{k}={v}" for k,v in stages.items()))
for k,(lab,lo,hi,desc) in enumerate(BANDS):
    print(f"BAND_COUNT {lab} {desc} n={len(sigs[k])}")
print(f"BAND_SUM n={sum(len(s) for s in sigs)} overlap_pairs={sum(len(sigs[i]&sigs[j]) for i in range(4) for j in range(i+1,4))}")
assert len(sigs[1])==220, f"frozen band reproduction failed {len(sigs[1])} != 220"
assert sum(len(sigs[i]&sigs[j]) for i in range(4) for j in range(i+1,4))==0
rate_all=np.where(ISST,0.05,0.10)
lim_dn=np.floor(PRE*(1-rate_all)*100+0.5)/100.0
sealed_dn=np.isfinite(CB)&np.isfinite(lim_dn)&(CB<=lim_dn+0.001)
def event(t,i):
    entry=O[t,i]; x=t+1; defer=0
    while x<T-1 and defer<20 and ((not valid[x,i]) or sealed_dn[x,i]):
        x+=1; defer+=1
    return entry,C[x,i],x,defer,bool(valid[x,i]),bool(sealed_dn[x,i])
def stats(sig,label):
    rows=[]
    for t,i in sorted(sig):
        en,ex,x,defer,ok,sd=event(t,i)
        rows.append(dict(t=t,i=i,entry_date=days[t],sym=syms[i],exit_date=days[x],defer=defer,
                         gross=ex/en-1,ok=ok,sealed_at_exit=sd))
    df=pd.DataFrame(rows)
    print(f"\n== BAND {label} n={len(df)} defer_gt0={int((df.defer>0).sum())} max_defer={int(df.defer.max())} "
          f"exit_invalid={int((~df.ok).sum())} exit_sealed_dn={int(df.sealed_at_exit.sum())} ==")
    for cost in [0.0,0.0025,0.005,0.01]:
        net=df.gross-cost
        print(f"STAT {label} cost={cost:.4f} n={len(df)} mean_net={net.mean():+.6f} median_net={net.median():+.6f} "
              f"win_rate={(net>0).mean():.4f} sd={net.std(ddof=1):.6f} p10={net.quantile(0.10):+.6f} p90={net.quantile(0.90):+.6f}")
    df["net005"]=df.gross-0.005
    df["week"]=[datetime.date.fromisoformat(x).isocalendar()[:2] for x in df.entry_date]
    wk=df.groupby("week").net005.mean()
    tstat=wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk))) if len(wk)>1 else np.nan
    p_two=2*st.t.sf(abs(tstat),len(wk)-1) if len(wk)>1 else np.nan
    print(f"WEEKLY {label} cost=0.0050 n_weeks={len(wk)} weekly_mean={wk.mean():+.6f} weekly_sd={wk.std(ddof=1):.6f} "
          f"weekly_t={tstat:+.4f} p_two_sided={p_two:.6f} bonf4_p={min(1.0,4*p_two):.6f}")
    df["year"]=df.entry_date.str[:4].astype(int)
    for lab2,m in [("2021-2023",df.year<=2023),("2024-2026",df.year>=2024)]:
        sub=df[m]
        if len(sub):
            print(f"SEGMENT {label} {lab2} n={len(sub)} mean_net005={sub.net005.mean():+.6f} median={sub.net005.median():+.6f} win={(sub.net005>0).mean():.4f}")
        else:
            print(f"SEGMENT {label} {lab2} n=0 mean_net005=nan median=nan win=nan")
    for y in range(2021,2027):
        sub=df[df.year==y]
        if len(sub):
            print(f"YEAR {label} {y} n={len(sub)} mean_net005={sub.net005.mean():+.6f} median={sub.net005.median():+.6f} win={(sub.net005>0).mean():.4f}")
        else:
            print(f"YEAR {label} {y} n=0 mean_net005=nan median=nan win=nan")
    return df,wk,tstat,p_two
res=[]
for k,(lab,lo,hi,desc) in enumerate(BANDS):
    res.append(stats(sigs[k],lab))
print("\n== MULTIPLE COMPARISON (4 bands, weekly t at 0.5% cost) ==")
print("BONFERRONI family_alpha=0.05 n_tests=4 per_test_alpha=0.0125 two_sided")
for k,(lab,lo,hi,desc) in enumerate(BANDS):
    df,wk,tstat,p_two=res[k]
    crit=st.t.ppf(1-0.0125/2,len(wk)-1)
    crit05=st.t.ppf(1-0.05/2,len(wk)-1)
    print(f"BONF {lab} n_weeks={len(wk)} weekly_t={tstat:+.4f} p={p_two:.6f} bonf4_p={min(1.0,4*p_two):.6f} "
          f"crit_|t|_alpha005={crit05:.4f} crit_|t|_bonf00125={crit:.4f} pass_bonf={bool(abs(tstat)>=crit)}")
print("NOTE picking max of 4 bands ex post would inflate significance; Bonferroni is a discount only, no band is selected here.")
print("\n== DIFF vs frozen B2 (descriptive only, no diff-t selection) ==")
base=res[1][0]
for k,(lab,lo,hi,desc) in enumerate(BANDS):
    if k==1: continue
    df=res[k][0]
    print(f"DIFF {lab}-B2 cost=0.0050 mean_diff={df.net005.mean()-base.net005.mean():+.6f} "
          f"median_diff={df.net005.median()-base.net005.median():+.6f} "
          f"win_diff_pp={((df.net005>0).mean()-(base.net005>0).mean())*100:+.4f} weekly_t_diff={res[k][2]-res[1][2]:+.4f}")
print("NOTE descriptive neighbourhood only; 442 frozen caliber remains [0.96,0.97] adj220; no optimal band selected, no caliber change proposed.")
print("NOTE exit deferral approx: sealed limit-down by raw close<=preclose limit-down price+0.001, no volume/queue check (unverified); adj prices used for return ratio.")
