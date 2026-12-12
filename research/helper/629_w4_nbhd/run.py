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


# ===== 629 W4 parameter neighbourhood heat table =====
# PREDEFINED AXES (frozen here before any cell is computed; no axis added/removed after seeing results):
#   band (open[t]/adjclose[t-1], inclusive both ends, width 1pp): [0.94,0.95] [0.95,0.96] [0.96,0.97]=CENTER [0.97,0.98] [0.98,0.99]
#   rp60 threshold (rp60[t-1]<=thr): 0.3 0.4 0.5=CENTER 0.6 0.7   (nested subsets)
#   hold (exit close t+hold, same invalid/sealed-limit-down deferral, max 20d): 1=CENTER 2 3 4 5
#     (hold<1 would be same-day close, not T+1-executable, so center sits at the executable boundary; no hold=0 cell)
# Total cells = 5*5*5 = 125 = trial count (center cell included). All other W4 rules identical to 618/576:
#   LU_ADJ[t-1], no LU[t-2], main, valid[t-1], ~ISST[t-1], Cf[t-1]>=3, entry t in [2021-01-04, e0), buy O[t].
# Purpose: plateau vs spike check only. Best cell is NOT a new rule/candidate (selection over 125 correlated cells).
import datetime, gc
BANDS=[(0.94,0.95),(0.95,0.96),(0.96,0.97),(0.97,0.98),(0.98,0.99)]
RPS=[0.3,0.4,0.5,0.6,0.7]
HOLDS=[1,2,3,4,5]
print(f"\n== 629 W4 NBHD predefined bands={BANDS} rp_thr={RPS} holds={HOLDS} cells={len(BANDS)*len(RPS)*len(HOLDS)} center=band[0.96,0.97]/rp<=0.5/hold1 ==")
# candidate pool: loosest cell superset (rp<=0.7, opx in [0.94,0.99]); record opx/rp60 once
cand=[]
for t in range(max(2,s0),e0):
    a=LU_ADJ[t-1]&~LU_ADJ[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
    a=a&np.isfinite(rp60[t-1])&(rp60[t-1]<=0.7)
    idx=np.where(a)[0]
    if len(idx)==0: continue
    opx=O[t,idx]/Cf[t-1,idx]
    keep=(opx>=0.94)&(opx<=0.99)
    for i,o in zip(idx[keep],opx[keep]):
        cand.append((t,int(i),float(o),float(rp60[t-1,i])))
print(f"POOL loosest_superset n={len(cand)} entry_range={days[cand[0][0]]}..{days[cand[-1][0]]}")
edge_exact=sum(1 for _,_,o,_ in cand if any(abs(o-e)<1e-12 for e in (0.95,0.96,0.97,0.98)))
print(f"EDGE_EXACT opx exactly on shared band edge (counted in both adjacent bands) n={edge_exact}")
def exit_gross(t,i,hold):
    entry=O[t,i]; x=t+hold; defer=0
    if x>=T: return np.nan,x,defer,False
    while x<T-1 and defer<20 and ((not valid[x,i]) or sealed_dn[x,i]):
        x+=1; defer+=1
    return C[x,i]/entry-1,x,defer,bool(valid[x,i])
rows=[]
for t,i,opx,rpv in cand:
    r=dict(t=t,i=i,entry_date=days[t],sym=syms[i],opx=opx,rp=rpv,year=int(days[t][:4]),
           week=datetime.date.fromisoformat(days[t]).isocalendar()[:2])
    for h in HOLDS:
        g,x,defer,ok=exit_gross(t,i,h)
        r[f"g{h}"]=g; r[f"defer{h}"]=defer; r[f"ok{h}"]=ok; r[f"exit{h}"]=days[x] if x<T else "OUT"
    rows.append(r)
pool=pd.DataFrame(rows)
print(f"POOL exit_out_of_panel "+" ".join(f"hold{h}={int(pool[f'g{h}'].isna().sum())}" for h in HOLDS)+
      f" defer_gt0 "+" ".join(f"hold{h}={int((pool[f'defer{h}']>0).sum())}" for h in HOLDS))
def cell_stats(d,gcol):
    net=d[gcol]-0.005
    wk=net.groupby(d.week).mean()
    wt=wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk))) if len(wk)>1 else np.nan
    s1=d[d.year<=2023][gcol]-0.005; s2=d[d.year>=2024][gcol]-0.005
    return dict(n=len(d),mean=net.mean(),median=net.median(),p10=net.quantile(0.10),p90=net.quantile(0.90),
                win=(net>0).mean(),sd=net.std(ddof=1),sum=net.sum(),weekly_t=wt,n_weeks=len(wk),
                seg1_n=len(s1),seg1_mean=s1.mean() if len(s1) else np.nan,
                seg2_n=len(s2),seg2_mean=s2.mean() if len(s2) else np.nan)
cells={}
for bi,(lo,hi) in enumerate(BANDS):
    for rp in RPS:
        d=pool[(pool.opx>=lo)&(pool.opx<=hi)&(pool.rp<=rp)]
        for h in HOLDS:
            dd=d[d[f"g{h}"].notna()]
            st=cell_stats(dd,f"g{h}") if len(dd) else dict(n=0,mean=np.nan,median=np.nan,p10=np.nan,p90=np.nan,win=np.nan,sd=np.nan,sum=0.0,weekly_t=np.nan,n_weeks=0,seg1_n=0,seg1_mean=np.nan,seg2_n=0,seg2_mean=np.nan)
            st.update(band=(lo,hi),rp=rp,hold=h,defer_gt0=int((dd[f"defer{h}"]>0).sum()) if len(dd) else 0,
                      exit_invalid=int((~dd[f"ok{h}"]).sum()) if len(dd) else 0)
            cells[(bi,rp,h)]=st
            print(f"CELL band=[{lo:.2f},{hi:.2f}] rp<={rp:.1f} hold={h} n={st['n']} mean_net005={st['mean']:+.6f} median={st['median']:+.6f} "
                  f"p10={st['p10']:+.6f} p90={st['p90']:+.6f} win={st['win']:.4f} sd={st['sd']:.6f} sum={st['sum']:+.6f} weekly_t={st['weekly_t']:+.4f} n_weeks={st['n_weeks']} "
                  f"seg2123_n={st['seg1_n']} seg2123_mean={st['seg1_mean']:+.6f} seg2426_n={st['seg2_n']} seg2426_mean={st['seg2_mean']:+.6f} defer_gt0={st['defer_gt0']} exit_invalid={st['exit_invalid']}")
center=cells[(2,0.5,1)]
print(f"\nCENTER band=[0.96,0.97] rp<=0.5 hold=1 n={center['n']} mean_net005={center['mean']:+.6f} median={center['median']:+.6f} win={center['win']:.4f} weekly_t={center['weekly_t']:+.4f}")
assert center['n']==220 and abs(center['mean']-0.008498)<5e-7, "center does not align with 576/618 history"
print("REPRODUCE_CENTER n=220 mean_net005=+0.008498 (576/618) OK")
for cost in [0.0,0.0025,0.005,0.01]:
    print(f"CENTER_COST cost={cost:.4f} mean_net={center['mean']+0.005-cost:+.6f} median_net={center['median']+0.005-cost:+.6f}")
# heat tables per hold: rows band, cols rp; mean% (n)
for h in HOLDS:
    print(f"\nHEAT hold={h} mean_net005_pct (n) rows=band cols=rp_thr {RPS}")
    for bi,(lo,hi) in enumerate(BANDS):
        print(f"HEAT hold={h} band=[{lo:.2f},{hi:.2f}] "+" | ".join(
            f"rp{rp:.1f}:{cells[(bi,rp,h)]['mean']*100:+.4f}% (n={cells[(bi,rp,h)]['n']})" for rp in RPS))
    print(f"HEAT_WIN hold={h} win_rate rows=band cols=rp_thr")
    for bi,(lo,hi) in enumerate(BANDS):
        print(f"HEAT_WIN hold={h} band=[{lo:.2f},{hi:.2f}] "+" | ".join(
            f"rp{rp:.1f}:{cells[(bi,rp,h)]['win']:.4f}" for rp in RPS))
# one-axis cross through center
print("\nCROSS band axis (rp<=0.5,hold=1):")
for bi,(lo,hi) in enumerate(BANDS):
    st=cells[(bi,0.5,1)]; print(f"CROSS_BAND [{lo:.2f},{hi:.2f}] n={st['n']} mean={st['mean']:+.6f} median={st['median']:+.6f} win={st['win']:.4f} weekly_t={st['weekly_t']:+.4f} seg2123={st['seg1_mean']:+.6f}({st['seg1_n']}) seg2426={st['seg2_mean']:+.6f}({st['seg2_n']}) diff_vs_center_pp={(st['mean']-center['mean'])*100:+.4f}")
print("CROSS rp axis (band[0.96,0.97],hold=1):")
for rp in RPS:
    st=cells[(2,rp,1)]; print(f"CROSS_RP rp<={rp:.1f} n={st['n']} mean={st['mean']:+.6f} median={st['median']:+.6f} win={st['win']:.4f} weekly_t={st['weekly_t']:+.4f} seg2123={st['seg1_mean']:+.6f}({st['seg1_n']}) seg2426={st['seg2_mean']:+.6f}({st['seg2_n']}) diff_vs_center_pp={(st['mean']-center['mean'])*100:+.4f}")
print("CROSS hold axis (band[0.96,0.97],rp<=0.5):")
for h in HOLDS:
    st=cells[(2,0.5,h)]; print(f"CROSS_HOLD hold={h} n={st['n']} mean={st['mean']:+.6f} median={st['median']:+.6f} win={st['win']:.4f} weekly_t={st['weekly_t']:+.4f} seg2123={st['seg1_mean']:+.6f}({st['seg1_n']}) seg2426={st['seg2_mean']:+.6f}({st['seg2_n']}) diff_vs_center_pp={(st['mean']-center['mean'])*100:+.4f} defer_gt0={st['defer_gt0']}")
# yearly center
dc=pool[(pool.opx>=0.96)&(pool.opx<=0.97)&(pool.rp<=0.5)]
for y in range(2021,2027):
    s=dc[dc.year==y]; net=s.g1-0.005
    print(f"CENTER_YEAR {y} n={len(s)} mean_net005={net.mean() if len(s) else float('nan'):+.6f} median={net.median() if len(s) else float('nan'):+.6f} win={(net>0).mean() if len(s) else float('nan'):.4f} sum={net.sum():+.6f}")
# plateau diagnostics over all 125 (descriptive; cells correlated: rp nested, holds share trades, bands disjoint)
allst=list(cells.values()); means=np.array([s['mean'] for s in allst]); ns=np.array([s['n'] for s in allst])
order=np.argsort(-means); rank_center=int(np.where([ (s['band'],s['rp'],s['hold'])==((0.96,0.97),0.5,1) for s in [allst[i] for i in order]])[0][0])+1
print(f"\nPLATEAU cells=125 mean_gt0={int((means>0).sum())}/125 mean_gt_center={int((means>center['mean']).sum())}/125 "
      f"cell_mean_median={np.median(means):+.6f} cell_mean_p10={np.quantile(means,0.10):+.6f} cell_mean_p90={np.quantile(means,0.90):+.6f} "
      f"cell_mean_min={means.min():+.6f} cell_mean_max={means.max():+.6f} center_rank_desc={rank_center}/125 center_mean={center['mean']:+.6f} "
      f"n_min={ns.min()} n_max={ns.max()} n_median={np.median(ns):.0f}")
for h in HOLDS:
    m=np.array([cells[(bi,rp,h)]['mean'] for bi in range(5) for rp in RPS])
    print(f"PLATEAU_HOLD hold={h} cells=25 mean_gt0={int((m>0).sum())}/25 median_cell_mean={np.median(m):+.6f} min={m.min():+.6f} max={m.max():+.6f}")
# immediate neighbours of center (one step on one axis; hold-1 does not exist executably)
nbr=[("band[0.95,0.96]",cells[(1,0.5,1)]),("band[0.97,0.98]",cells[(3,0.5,1)]),
     ("rp<=0.4",cells[(2,0.4,1)]),("rp<=0.6",cells[(2,0.6,1)]),("hold2",cells[(2,0.5,2)])]
for lab,st in nbr:
    print(f"NEIGHBOUR {lab} n={st['n']} mean={st['mean']:+.6f} diff_vs_center_pp={(st['mean']-center['mean'])*100:+.4f} win={st['win']:.4f} weekly_t={st['weekly_t']:+.4f}")
nm=np.array([st['mean'] for _,st in nbr])
print(f"NEIGHBOUR_SUMMARY k=5 mean_of_neighbour_means={nm.mean():+.6f} median={np.median(nm):+.6f} min={nm.min():+.6f} max={nm.max():+.6f} gt0={int((nm>0).sum())}/5 center_minus_neighbour_mean_pp={(center['mean']-nm.mean())*100:+.4f}")
# 3x3x3 block around center where executable (band 1..3, rp 0.4/0.5/0.6, hold 1..3) minus center
block=[cells[(bi,rp,h)] for bi in (1,2,3) for rp in (0.4,0.5,0.6) for h in (1,2,3) if not (bi==2 and rp==0.5 and h==1)]
bm=np.array([s['mean'] for s in block])
print(f"BLOCK band[0.95-0.98]xrp[0.4-0.6]xhold[1-3] excl_center cells={len(block)} mean_of_cell_means={bm.mean():+.6f} median={np.median(bm):+.6f} gt0={int((bm>0).sum())}/{len(block)} min={bm.min():+.6f} max={bm.max():+.6f}")
print("TRIALS629 125 cells = 5 bands x 5 rp thresholds x 5 holds, axes frozen in code before computation, center included; "
      "cells correlated (rp nested subsets, holds share entry trades, bands disjoint except edge-exact); no cell selected as rule/candidate.")
print("NOTE629 descriptive plateau check only: best/worst cell and center rank are selection-biased order statistics over 125 correlated cells, not evidence; "
      "open-band fill at O[t], sealed limit-down deferral (price approx, no volume/queue), additive 0.5% cost and adj-price ratio unverified (未核实); "
      "hold axis center at executable boundary (hold=1), longer holds overlap and are not independent trials in economic terms. Paper only, no orders, no candidate.")
print("DONE629")
