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

# ===== 557 analysis =====
import os, glob, hashlib, importlib.util
import pandas as pd
W=os.path.expanduser("~/workspace/18w-work"); DATA=W+"/data"
print("== ENV ==")
for m in ["pyarrow","fastparquet","polars","duckdb","pandas","numpy"]:
    print(f"LIB {m}={'available' if importlib.util.find_spec(m) else 'MISSING'}")
print("READER no parquet lib; self-written reader: thrift-compact footer/page headers + "
      "ctypes libzstd.so.1 ZSTD_decompress (codec=6 ZSTD) + RLE/bit-packed-hybrid dict indices (enc 0/3/8), read-only, no install, no external data")
pq=Parquet(f"{DATA}/daily_bs.parquet")
print(f"FILE bytes={os.path.getsize(DATA+'/daily_bs.parquet')} sha256={hashlib.sha256(pq.data).hexdigest()} "
      f"created_by={pq.meta.get(6)} num_rows={pq.nrows} row_groups={len(pq.meta[4])} columns={pq.schema}")
cols={}
for c in ["date","code","open","close","preclose","tradestatus","isST","pctChg"]:
    cols[c]=pq.read_column(c); print(f"DECODED {c} n={len(cols[c])} dtype={cols[c].dtype}")
date,code=cols["date"],cols["code"]
close,pre,op=cols["close"],cols["preclose"],cols["open"]
ts,isst,pct=cols["tradestatus"],cols["isST"],cols["pctChg"]
udates=np.unique(date); ucodes=np.unique(code)
print(f"\n== COVERAGE == rows={len(date)} codes={len(ucodes)} dates={len(udates)} {udates[0]}..{udates[-1]}")
for nm,v in [("preclose",pre),("close",close),("open",op),("pctChg",pct)]:
    print(f"COVER {nm} null={int(np.isnan(v).sum())} null_share={np.isnan(v).mean():.6f} "
          f"zero={int((v==0).sum())} neg={int((v<0).sum())} min={np.nanmin(v)} max={np.nanmax(v)}")
for s in sorted(np.unique(ts)):
    m=ts==s
    print(f"COVER tradestatus={s} rows={int(m.sum())} preclose_null={int(np.isnan(pre[m]).sum())} close_null={int(np.isnan(close[m]).sum())}")
null_rows=np.where(np.isnan(pre))[0]
for i in null_rows: print(f"PRECLOSE_NULL_ROW date={date[i]} code={code[i]} close={close[i]} tradestatus={ts[i]} isST={isst[i]}")
# sorted by code,date? verify
key=np.array([c+d for c,d in zip(code[:0],date[:0])])
same_code=np.zeros(len(date),bool); same_code[1:]=code[1:]==code[:-1]
date_ok=np.ones(len(date),bool); date_ok[1:]=np.where(same_code[1:],date[1:]>date[:-1],True)
print(f"ORDER rows_sorted_code_then_date_violations={int((~date_ok).sum())} codes_contiguous_blocks={int((~same_code).sum())}")
first_row=~same_code
print(f"FIRST_ROW_PER_CODE n={int(first_row.sum())} preclose_null={int(np.isnan(pre[first_row]).sum())} "
      f"preclose==close(<0.005)={int((np.abs(pre[first_row]-close[first_row])<0.005).sum())} "
      f"date_range={sorted(date[first_row])[0]}..{sorted(date[first_row])[-1]}")
years=np.array([d[:4] for d in date])
for y in sorted(np.unique(years)):
    m=years==y
    print(f"YEAR {y} rows={int(m.sum())} codes={len(np.unique(code[m]))} preclose_null={int(np.isnan(pre[m]).sum())}")

print("\n== PRECLOSE vs PREV_CLOSE (same code, previous row) ==")
prev_close=np.full(len(date),np.nan); prev_close[1:]=close[:-1]
prev_date_idx=np.full(len(date),-1); didx=pd.Index(udates).get_indexer(date)
prev_didx=np.full(len(date),-1); prev_didx[1:]=didx[:-1]
gap=didx-prev_didx
pair=same_code & np.isfinite(pre) & np.isfinite(prev_close) & (prev_close>0)
diff=pre-prev_close; ratio=np.where(pair,pre/np.where(prev_close>0,prev_close,np.nan),np.nan)
eq=pair&(np.abs(diff)<0.005); ne=pair&(np.abs(diff)>=0.005)
print(f"PAIRS n={int(pair.sum())} equal(<0.005)={int(eq.sum())} equal_share={eq.sum()/pair.sum():.6f} "
      f"unequal={int(ne.sum())} unequal_share={ne.sum()/pair.sum():.6f}")
print(f"UNEQUAL preclose<prev={int((ne&(diff<0)).sum())} preclose>prev={int((ne&(diff>0)).sum())} "
      f"distinct_codes={len(np.unique(code[ne]))} distinct_dates={len(np.unique(date[ne]))}")
r=ratio[ne]-1
print("UNEQUAL ratio-1 quantiles "+" ".join(f"p{q}={np.quantile(r,q/100):+.4f}" for q in [1,5,25,50,75,95,99]))
for lo,hi in [(0,0.001),(0.001,0.01),(0.01,0.05),(0.05,0.20),(0.20,10)]:
    print(f"UNEQUAL |ratio-1| in ({lo},{hi}] n={int((ne&(np.abs(ratio-1)>lo)&(np.abs(ratio-1)<=hi)).sum())}")
for gname,gm in [("consecutive_trading_day(gap=1)",gap==1),("gap>1(suspension/absence)",gap>1)]:
    pm=pair&gm; nm=ne&gm
    print(f"GAP {gname} pairs={int(pm.sum())} unequal={int(nm.sum())} unequal_share={(nm.sum()/pm.sum() if pm.sum() else float('nan')):.6f}")
for y in sorted(np.unique(years)):
    pm=pair&(years==y); nm=ne&(years==y)
    if pm.sum(): print(f"UNEQUAL_YEAR {y} pairs={int(pm.sum())} unequal={int(nm.sum())} share={nm.sum()/pm.sum():.4f}")
# pctChg consistency: pctChg ~= (close/preclose-1)*100 ?
m=np.isfinite(pct)&np.isfinite(pre)&(pre>0)&np.isfinite(close)
pdiff=np.abs((close[m]/pre[m]-1)*100-pct[m])
print(f"PCTCHG_CHECK n={int(m.sum())} |close/preclose-1)*100-pctChg| median={np.median(pdiff):.6f} "
      f"p99={np.quantile(pdiff,0.99):.6f} max={pdiff.max():.6f} share<0.01pp={(pdiff<0.01).mean():.6f} share<0.1pp={(pdiff<0.1).mean():.6f}")
m2=m&same_code&np.isfinite(prev_close)&(prev_close>0)
pdiff2=np.abs((close[m2]/prev_close[m2]-1)*100-pct[m2])
print(f"PCTCHG_CHECK_PREVCLOSE n={int(m2.sum())} median={np.median(pdiff2):.6f} p99={np.quantile(pdiff2,0.99):.6f} "
      f"share<0.01pp={(pdiff2<0.01).mean():.6f} (对照:用前日close算pctChg的一致性)")
# examples: largest drops on consecutive days
cand=np.where(ne&(gap==1))[0]
order=cand[np.argsort(ratio[cand])[:8]]
for i in order:
    print(f"EXDIV_EXAMPLE code={code[i]} date={date[i]} prev_close={prev_close[i]:.2f} preclose={pre[i]:.2f} "
          f"ratio={ratio[i]:.4f} close={close[i]:.2f} pctChg={pct[i]} isST={isst[i]}")
order2=cand[np.argsort(-ratio[cand])[:5]]
for i in order2:
    print(f"PRE_GT_PREV_EXAMPLE code={code[i]} date={date[i]} prev_close={prev_close[i]:.2f} preclose={pre[i]:.2f} "
          f"ratio={ratio[i]:.4f} close={close[i]:.2f} pctChg={pct[i]} isST={isst[i]}")

# ===== align to 438/552 panel and EXACT funnel =====
print("\n== EXACT_FUNNEL (438口径, 只换涨停判定参考价) ==")
d=np.load(f"{DATA}/cache_full5_v2.npz",allow_pickle=False)
O,C,H,L=(d[k].astype(float) for k in "OCHL")
days=[str(x)[:10] for x in d["days"]]; syms=[str(s) for s in d["syms"]]
bs=np.load(f"{W}/bs_aligned_v2.npz",allow_pickle=False)
ISST=bs["isST"].astype(bool); CB=bs["close_bs"].astype(float)
T,N=C.shape; di={x:i for i,x in enumerate(days)}
code2sym=np.array([c.replace(".","") for c in code])
ti=pd.Index(days).get_indexer(date); si=pd.Index(syms).get_indexer(code2sym)
inpanel=(ti>=0)&(si>=0)
print(f"ALIGN panel T={T} N={N} {days[0]}..{days[-1]} parquet_rows_in_panel={int(inpanel.sum())}/{len(date)} "
      f"parquet_codes_in_panel={len(np.unique(code2sym[inpanel]))} panel_syms_with_bs_rows={len(np.unique(si[inpanel]))}")
def tomat(v,fill=np.nan,dtype=float):
    M=np.full((T,N),fill,dtype=dtype); M[ti[inpanel],si[inpanel]]=v[inpanel]; return M
PRE=tomat(pre); CPQ=tomat(close); ISPQ=tomat(isst.astype(float))
both=np.isfinite(CPQ)&np.isfinite(CB)
print(f"DECODE_VALIDATE close_pq vs bs_aligned close_bs both={int(both.sum())} "
      f"max_abs_diff={np.abs(CPQ[both]-CB[both]).max():.6f} equal(<0.005)_share={(np.abs(CPQ[both]-CB[both])<0.005).mean():.6f}")
mb=np.isfinite(ISPQ)
print(f"DECODE_VALIDATE isST_pq vs bs_aligned isST cells={int(mb.sum())} agree_share={(ISPQ[mb]==ISST[mb]).mean():.6f} "
      f"preclose_matrix_finite={int(np.isfinite(PRE).sum())} finite_share_of_panel={np.isfinite(PRE).mean():.4f}")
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
    LU=np.zeros_like(valid); rate=np.where(ISST,0.05,0.10)
    lim=np.floor(PRE*(1+rate)*100+0.5)/100.0
    LU=valid&np.isfinite(PRE)&np.isfinite(CB)&(CB>=lim-tol)
    LU[0]=False
    return LU,lim
LU_ADJ=lu_prevclose(C,Cf,1e-9); LU_RAW=lu_prevclose(CB,CBf,0.001); LU_PRE,lim_pre=lu_preclose()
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
sigs={}
for lab,LU in [("adj",LU_ADJ),("raw_prevclose",LU_RAW),("preclose",LU_PRE)]:
    st,sig=funnel(LU); sigs[lab]=sig
    print(f"FUNNEL {lab} "+" ".join(f"{k}={v}" for k,v in st.items())+f" signal_days={len(set(t for t,_ in sig))}")
for a,b in [("adj","raw_prevclose"),("adj","preclose"),("raw_prevclose","preclose")]:
    print(f"OVERLAP {a}={len(sigs[a])} {b}={len(sigs[b])} both={len(sigs[a]&sigs[b])} "
          f"{a}_only={len(sigs[a]-sigs[b])} {b}_only={len(sigs[b]-sigs[a])}")
# LU cell-level attribution (main board, whole panel)
mm=main[None,:]&np.ones((T,1),bool)
for lab,LU in [("adj",LU_ADJ),("raw",LU_RAW),("pre",LU_PRE)]:
    print(f"LU_CELLS_MAIN {lab}={int((LU&mm).sum())}")
pre_neq_prev=np.zeros((T,N),bool)
pre_neq_prev[1:]=np.isfinite(PRE[1:])&np.isfinite(CBf[:-1])&(np.abs(PRE[1:]-CBf[:-1])>=0.005)
for a,b,LA,LB in [("raw","pre",LU_RAW,LU_PRE),("adj","pre",LU_ADJ,LU_PRE),("adj","raw",LU_ADJ,LU_RAW)]:
    only_a=LA&~LB&mm; only_b=LB&~LA&mm
    print(f"LU_DIFF {a}_only={int(only_a.sum())} {b}_only={int(only_b.sum())} "
          f"{a}_only_with_preclose!=prevclose_filled={int((only_a&pre_neq_prev).sum())} "
          f"{b}_only_with_preclose!=prevclose_filled={int((only_b&pre_neq_prev).sum())}")
# attribute raw-only / pre-only / adj-only signals (t entry, t-1 limit day)
def describe(sigset,lab):
    for t,i in sorted(sigset):
        u=t-1
        print(f"SIGNAL_{lab} entry={days[t]} sym={syms[i]} lu_day={days[u]} preclose_lu={PRE[u,i]:.2f} "
              f"prevclose_bs_filled={CBf[u-1,i]:.2f} close_bs_lu={CB[u,i]:.2f} adjC_lu={C[u,i]:.4f} adjC_prev_filled={Cf[u-1,i]:.4f} "
              f"lim_pre={lim_pre[u,i]:.2f} isST_lu={bool(ISST[u,i])} preclose_eq_prev={abs(PRE[u,i]-CBf[u-1,i])<0.005 if np.isfinite(PRE[u,i]) else 'nan'}")
describe(sigs["raw_prevclose"]-sigs["adj"],"RAW_ONLY_vs_ADJ")
describe(sigs["preclose"]-sigs["adj"],"PRE_ONLY_vs_ADJ")
describe(sigs["adj"]-sigs["preclose"],"ADJ_ONLY_vs_PRE")
describe(sigs["raw_prevclose"]-sigs["preclose"],"RAW_ONLY_vs_PRE")
describe(sigs["preclose"]-sigs["raw_prevclose"],"PRE_ONLY_vs_RAW")

# ===== attribution refinement =====
print("\n== ATTRIBUTION ==")
print(f"FINITE close_bs={int(np.isfinite(CB).sum())} preclose={int(np.isfinite(PRE).sum())} "
      f"CB_finite_PRE_nan={int((np.isfinite(CB)&~np.isfinite(PRE)).sum())} PRE_finite_CB_nan={int((np.isfinite(PRE)&~np.isfinite(CB)).sum())}")
# suspension rows in parquet: preclose vs prev close, close vs preclose
susp=pair&(ts==0); trad=pair&(ts==1)
print(f"SUSPENSION tradestatus0 pairs={int(susp.sum())} preclose_unequal_prev={int((susp&ne).sum())} "
      f"close==preclose(<0.005)={int((susp&(np.abs(close-pre)<0.005)).sum())}")
print(f"TRADING tradestatus1 pairs={int(trad.sum())} preclose_unequal_prev={int((trad&ne).sum())} share={(trad&ne).sum()/trad.sum():.6f}")
def classify(only,lab):
    pre_nan=only&~np.isfinite(PRE)
    eqm=only&np.isfinite(PRE)&~pre_neq_prev
    neqm=only&pre_neq_prev
    # first panel row with bs data for that sym (prev filled nan)
    prev_nan=np.zeros((T,N),bool); prev_nan[1:]=~np.isfinite(CBf[:-1]); prev_nan[0]=True
    print(f"CLASSIFY {lab} total={int(only.sum())} preclose_nan={int(pre_nan.sum())} "
          f"preclose_eq_prevfilled={int(eqm.sum())} preclose_neq_prevfilled={int(neqm.sum())} "
          f"prevfilled_nan(first_bs_row)={int((only&prev_nan).sum())}")
classify(LU_RAW&~LU_PRE&mm,"raw_only_vs_pre")
classify(LU_PRE&~LU_RAW&mm,"pre_only_vs_raw")
classify(LU_ADJ&~LU_PRE&mm,"adj_only_vs_pre")
classify(LU_PRE&~LU_ADJ&mm,"pre_only_vs_adj")
classify(LU_RAW&~LU_ADJ&mm,"raw_only_vs_adj")
# pre-only-vs-raw signals: is lu_day first bs row / pctChg that day (from parquet lookup)
need={syms[i] for t,i in (sigs["preclose"]-sigs["raw_prevclose"])}
first_date={}
for idx in range(len(date)):
    cs=code2sym[idx]
    if cs in need and cs not in first_date: first_date[cs]=date[idx]
for t,i in sorted(sigs["preclose"]-sigs["raw_prevclose"]):
    u=t-1
    print(f"PRE_ONLY_SIGNAL_DETAIL sym={syms[i]} lu_day={days[u]} first_bs_row_date={first_date.get(syms[i])} "
          f"close/preclose-1={CB[u,i]/PRE[u,i]-1:+.4f} (>>10% => 非涨停价封板, 疑上市初期无涨跌幅/首日, 官方口径未核实)")
# raw-only 9: adj rounding gap
for t,i in sorted(sigs["raw_prevclose"]-sigs["adj"]):
    u=t-1; lim_adj=np.floor(Cf[u-1,i]*1.10*100+0.5)/100
    print(f"RAW_ONLY_ADJ_GAP sym={syms[i]} lu_day={days[u]} adjC={C[u,i]:.4f} lim_adj={lim_adj:.2f} gap={C[u,i]-lim_adj:+.4f} "
          f"adj_ratio={C[u,i]/Cf[u-1,i]:.6f} raw_close_eq_lim_pre={abs(CB[u,i]-lim_pre[u,i])<0.005}")

# raw_only_vs_pre 66 cells: exact diffs
only=LU_RAW&~LU_PRE&mm
idx=np.argwhere(only)
lim_raw=np.zeros((T,N)); rate_all=np.where(ISST,0.05,0.10)
lim_raw[1:]=np.floor(CBf[:-1]*(1+rate_all[1:])*100+0.5)/100
for u,i in idx[:10]:
    print(f"RAW_ONLY_CELL {days[u]} {syms[i]} preclose={PRE[u,i]:.4f} prevfilled={CBf[u-1,i]:.4f} close={CB[u,i]:.4f} "
          f"lim_pre={lim_pre[u,i]:.2f} lim_raw={lim_raw[u,i]:.2f} isST={bool(ISST[u,i])}")
dpre=np.array([PRE[u,i]-CBf[u-1,i] for u,i in idx])
print(f"RAW_ONLY_CELL_STATS n={len(idx)} preclose-prevfilled min={dpre.min():.4f} max={dpre.max():.4f} "
      f"close-lim_pre min={min(CB[u,i]-lim_pre[u,i] for u,i in idx):.4f} max={max(CB[u,i]-lim_pre[u,i] for u,i in idx):.4f} "
      f"ST_share={np.mean([ISST[u,i] for u,i in idx]):.3f}")
only2=LU_PRE&~LU_RAW&mm
idx2=[(u,i) for u,i in np.argwhere(only2) if np.isfinite(CBf[u-1,i]) and abs(PRE[u,i]-CBf[u-1,i])<0.005]
for u,i in idx2[:10]:
    print(f"PRE_ONLY_EQ_CELL {days[u]} {syms[i]} preclose={PRE[u,i]:.4f} prevfilled={CBf[u-1,i]:.4f} close={CB[u,i]:.4f} "
          f"lim_pre={lim_pre[u,i]:.2f} lim_raw={lim_raw[u,i]:.2f} isST={bool(ISST[u,i])}")
# preclose sub-cent check
cents=np.abs(pre[np.isfinite(pre)]*100-np.round(pre[np.isfinite(pre)]*100))
print(f"PRECLOSE_SUBCENT share_off_cent(>0.01cent)={(cents>0.01).mean():.6f} n={int((cents>0.01).sum())} max_off={cents.max():.4f}cent")

# decimal-exact cent rounding variants (half-up on integer cents)
def lu_decimal(ref_cents_mat, close_mat):
    # ref_cents_mat[u] = reference price in cents for day u (nan allowed)
    rate_pct=np.where(ISST,5,10)
    lim_c=np.floor((ref_cents_mat*(100+rate_pct)+50)/100)
    LU=valid&np.isfinite(ref_cents_mat)&np.isfinite(close_mat)&(np.round(close_mat*100)>=lim_c)
    LU[0]=False
    return LU
PRE_C=np.round(PRE*100)
PREV_C=np.full((T,N),np.nan); PREV_C[1:]=np.round(CBf[:-1]*100)
for lab,LU in [("preclose_decimal",lu_decimal(PRE_C,CB)),("raw_decimal",lu_decimal(PREV_C,CB))]:
    st,sig=funnel(LU)
    print(f"FUNNEL {lab} "+" ".join(f"{k}={v}" for k,v in st.items())+f" signal_days={len(set(t for t,_ in sig))} "
          f"overlap_adj={len(sig&sigs['adj'])} overlap_raw={len(sig&sigs['raw_prevclose'])} overlap_pre_float={len(sig&sigs['preclose'])}")
    print(f"LU_CELLS_MAIN {lab}={int((LU&mm).sum())}")
print("VERDICT see report")
