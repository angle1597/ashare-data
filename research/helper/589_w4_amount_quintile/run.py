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


# ===== 589 W4 amount quintiles: adj220 construction copied from 583/576 (zero new params, descriptive only) =====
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
_,_,amt_parts=read_lean("amount")
amt=np.concatenate(amt_parts)
print(f"LEAN_DECODE amount n={len(amt)} null={int(np.isnan(amt).sum())} schema_has_amount={'amount' in pq.schema}")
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
AMT=tomat(amt)
del amt,amt_parts,pre,pre_parts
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


# cross-sectional amount percentile matrix (main board only)
AMT_PCT=np.full((T,N),np.nan)
main_idx=np.where(main)[0]
for tt in range(T):
    v=AMT[tt,main_idx]
    ok=np.isfinite(v)&(v>0)
    if ok.sum()<10: continue
    vv=v[ok]
    order=np.argsort(vv,kind="mergesort")
    ranks=np.empty(len(vv)); ranks[order]=np.arange(1,len(vv)+1)
    # average ranks for ties
    sv=vv[order]; i=0
    avg=np.empty(len(vv))
    while i<len(sv):
        j=i
        while j+1<len(sv) and sv[j+1]==sv[i]: j+=1
        avg[i:j+1]=(i+1+j+1)/2; i=j+1
    ranks[order]=avg
    pct=np.full(len(main_idx),np.nan); pct[ok]=ranks/ok.sum()
    AMT_PCT[tt,main_idx]=pct

rows=[]
for t,i in sorted(sig_adj):
    en,ex,x,defer,ok,sd=event(t,i)
    rows.append(dict(t=t,i=i,entry_date=days[t],lu_date=days[t-1],sym=syms[i],exit_date=days[x],
                     defer=defer,gross=ex/en-1,
                     rp60=rp60[t-1,i],
                     band_pos=(O[t,i]/Cf[t-1,i]-0.96)/0.01,
                     open_ratio=O[t,i]/Cf[t-1,i],
                     amt_lu=AMT[t-1,i], amt_pct_lu=AMT_PCT[t-1,i],
                     amt_entry=AMT[t,i], amt_pct_entry=AMT_PCT[t,i]))

# ===== 589 W4 amount-percentile quintiles, full adj220, descriptive only =====
# Extension of 583: amt_pct_lu = limit-up day t-1 cross-sectional amount percentile
# (main-board panel, finite amount>0, average rank/n), known before entry t open.
# Two quintile views, both pre-declared here, no threshold search:
#  A fixed percentile bands [0,.2),[.2,.4),[.4,.6),[.6,.8),[.8,1] (ex-ante interpretable)
#  B sample quintiles by rank, 44 each (equal-n monotonicity check)
# Event net = gross - 0.005 (0.5% roundtrip). No filter, 442 unchanged.
from scipy import stats
df=pd.DataFrame(rows)
assert len(df)==220
df["net005"]=df.gross-0.005
assert int(df.amt_pct_lu.isna().sum())==0
ranked=df.sort_values("gross",ascending=False).reset_index(drop=True)
top10=ranked.iloc[:10]
print(f"\n== REPRO adj220 n={len(df)} top10_amt_pct_lu_median={top10.amt_pct_lu.median():.6f} (583: 0.892545) "
      f"rest210_median={ranked.iloc[10:].amt_pct_lu.median():.6f} (583: 0.790720) "
      f"total_net005_sum={df.net005.sum():+.6f} net005_mean={df.net005.mean():+.6f} win_net={float((df.net005>0).mean()):.4f} ==")
assert abs(top10.amt_pct_lu.median()-0.892545)<5e-7
df["is_top10"]=False; df.loc[top10.index,"is_top10"]=True
# NOTE top10.index are positions in ranked; map by (t,i)
top_keys=set(zip(top10.t,top10.i))
df["is_top10"]=[(t,i) in top_keys for t,i in zip(df.t,df.i)]
assert int(df.is_top10.sum())==10

def band(p):
    return min(int(p//0.2),4)  # p=1.0 -> 4
df["q_fixed"]=df.amt_pct_lu.map(band)
order=df.sort_values(["amt_pct_lu","t","i"]).reset_index(drop=True)
order["q_sample"]=np.repeat(np.arange(5),44)
df=df.merge(order[["t","i","q_sample"]],on=["t","i"],how="left")
assert df.q_sample.notna().all()

def summ(sub):
    net=sub.net005; n=len(sub)
    return (f"n={n} amt_pct_range=[{sub.amt_pct_lu.min():.6f},{sub.amt_pct_lu.max():.6f}] "
            f"amt_pct_median={sub.amt_pct_lu.median():.6f} gross_mean={sub.gross.mean():+.6f} "
            f"net005_mean={net.mean():+.6f} net005_median={net.median():+.6f} net005_sd={net.std(ddof=1) if n>1 else float('nan'):.6f} "
            f"net005_se={(net.std(ddof=1)/np.sqrt(n)) if n>1 else float('nan'):.6f} "
            f"win_net={float((net>0).mean()):.4f} win_gross={float((sub.gross>0).mean()):.4f} "
            f"net005_sum={net.sum():+.6f} share_total_net={net.sum()/df.net005.sum():+.4f} "
            f"top10_count={int(sub.is_top10.sum())}")
for col,label in [("q_fixed","A_FIXED_BANDS_0-0.2-0.4-0.6-0.8-1"),("q_sample","B_SAMPLE_QUINTILES_44EACH")]:
    print(f"\n== {label} ==")
    means=[]
    for q in range(5):
        sub=df[df[col]==q]
        means.append(sub.net005.mean() if len(sub) else np.nan)
        print(f"Q{q+1} {summ(sub)}")
    print("ADJACENT_DIFF net005_mean "+" ".join(f"Q{q+2}-Q{q+1}={means[q+1]-means[q]:+.6f}" for q in range(4)))
    print(f"MONOTONE_increasing={all(means[q+1]>=means[q] for q in range(4))} Q5-Q1={means[4]-means[0]:+.6f}")
    # one-sample t of each quintile net mean vs 0, Bonferroni x5
    for q in range(5):
        sub=df[df[col]==q].net005
        if len(sub)>1:
            tt=stats.ttest_1samp(sub,0.0)
            print(f"T_VS0 Q{q+1} t={tt.statistic:+.4f} p={tt.pvalue:.6f} p_bonf_x5={min(1,5*tt.pvalue):.6f}")
    # pairwise Welch, Bonferroni x10
    print(f"-- pairwise Welch {label}, Bonferroni x10 (alpha 0.005) --")
    for a in range(5):
        for b in range(a+1,5):
            xa=df[df[col]==a].net005; xb=df[df[col]==b].net005
            if len(xa)>1 and len(xb)>1:
                tt=stats.ttest_ind(xb,xa,equal_var=False)
                print(f"PAIR Q{b+1}-Q{a+1} diff_mean={xb.mean()-xa.mean():+.6f} t={tt.statistic:+.4f} "
                      f"p={tt.pvalue:.6f} p_bonf_x10={min(1,10*tt.pvalue):.6f}")
    # Kruskal-Wallis across 5
    groups=[df[df[col]==q].net005 for q in range(5) if (df[col]==q).sum()>0]
    kw=stats.kruskal(*groups)
    print(f"KRUSKAL H={kw.statistic:.4f} p={kw.pvalue:.6f}")

rho=stats.spearmanr(df.amt_pct_lu,df.net005)
pear=stats.pearsonr(df.amt_pct_lu,df.net005)
print(f"\nSPEARMAN amt_pct_lu vs net005 rho={rho.statistic:+.6f} p={rho.pvalue:.6f}")
print(f"PEARSON amt_pct_lu vs net005 r={pear.statistic:+.6f} p={pear.pvalue:.6f} (reference, fat right tail)")
# Spearman within segments as stability description (not selection)
for lab,mask in [("2021-2023",df.entry_date<="2023-12-31"),("2024-2026",df.entry_date>="2024-01-01")]:
    sub=df[mask]; r=stats.spearmanr(sub.amt_pct_lu,sub.net005)
    print(f"SEGMENT {lab} n={len(sub)} net005_mean={sub.net005.mean():+.6f} win_net={float((sub.net005>0).mean()):.4f} "
          f"spearman_rho={r.statistic:+.6f} p={r.pvalue:.6f}")
for y in sorted(df.entry_date.str[:4].unique()):
    sub=df[df.entry_date.str[:4]==y]; r=stats.spearmanr(sub.amt_pct_lu,sub.net005) if len(sub)>2 else None
    print(f"YEAR {y} n={len(sub)} net005_mean={sub.net005.mean():+.6f} win_net={float((sub.net005>0).mean()):.4f} "
          f"spearman_rho={r.statistic:+.6f} p={r.pvalue:.6f}" if r else f"YEAR {y} n={len(sub)}")
print("TRIALS 1 descriptive calibre, 2 pre-declared quintile views (fixed bands + sample quintiles) "
      "of 1 ex-ante field; tests shown: per view 5 one-sample t (Bonferroni x5), 10 pairwise Welch "
      "(Bonferroni x10), 1 Kruskal; Spearman full + 2 segments + yearly reference. No threshold scan, "
      "no filter proposed, 442 unchanged. Note this field was flagged by 583 on the SAME 220 events, "
      "so all p-values here are in-sample/descriptive and further discounted by that prior look; "
      "Bonferroni above does not cover the 583 selection step.")
print("NOTE amt_pct denominator=main-board panel stocks with finite amount>0 that day (panel 3446 incl "
      "delisted, not full-market); amount unit/coverage beyond parquet column unverified; open-fill "
      "and sealed-limit-down deferral approx unverified as in 576/583. Events overlap in time and are "
      "not independent, so t/Kruskal p-values are optimistic. Paper only, no orders.")
