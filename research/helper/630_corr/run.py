"""630 W4 vs cold-pool daily-return correlation + fixed 50/50 joint portfolio.
Caliber (predeclared, no weight scan): PORTFOLIO-NAV daily returns (not event-day
equal-weight). Common window 2021-01-04..2026-12-08 (9y calendar, 1437d).
W4 sleeve: full 220 events (618 construction verbatim below); entry-day basket
equal-weight, 100% of sleeve, SEQUENTIAL single capital (basket taken only if
prev exit date < entry date; skipped counted), daily legs open->close on entry
day then close->close to exit (t+1 close, deferral as 618). Idle days 0.
Cold sleeve: gate-open events (619 construction verbatim below), 2021+ cohorts;
each entry-day cohort =10% of sleeve (10d hold => <=~10 cohorts concurrent),
equal-weight within cohort, daily close->close legs entry+1..exit(+10d, deferral
as 619, P from clipped Rc). Idle capital 0. Cost: roundtrip cost x allocated
fraction deducted on entry day (W4 1.0x, cold 0.10x per cohort).
Joint: 50/50 daily-rebalanced r=0.5*rW4+0.5*rCold, weights fixed ex ante.
Sensitivity (descriptive, not selection): W4 gate-off 149 sequential vs cold.
Paper only."""
import os, hashlib, time, datetime as _dt, gc
import numpy as np, pandas as pd
T_START=time.time()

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

def build_cold():
    """619 cold two-era ex-top5 pooled boundary (614 caliber), descriptive only; copied from 614 (608/603...). 608 cold top5-week concentration by year, descriptive only; copied from 603 (construction verbatim from 598/593/588), appended yearly top-k week sum-share section with 2025 reproduction asserts. Event construction verbatim from 588 (582/551/577/579, zero new params): 9y panel elig/mask, gate above[s], s=t-1, buy t close (skip sealed limit-up/suspended), sell +10d close (defer sealed limit-down/suspended up to 60d/panel end), gate-open events only, net=gross-0.5% (cost sensitivity 0.25/1% by shifting gross). Compare event-weighted vs entry-day-equal-weighted (mean within entry day, then mean over days); weekly-t: event version = ISO-week mean of events; day version = ISO-week mean of day-means; t across weeks. Also entry-day cluster-robust SE/t for event mean, one-way ICC/design-effect/effective-n by entry day, day-mean autocorrelation lags1/5/10 (overlap diagnostic). Eras 2018-20/2021-23/2024-26 + full + 2021-26 + yearly. Paper only, no filter derived."""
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

    def seg_bounds(a,b):
        return di[next(x for x in days if x>=a)], max(i for i,x in enumerate(days) if x<=b)
    ev_t=[]; ev_gross=[]
    for t in range(1,T-1):
        if gate_open_entry[t] and len(ev_cold[t]):
            ev_t.extend([t]*len(ev_cold[t])); ev_gross.extend(ev_cold[t].tolist())
    ev_t=np.array(ev_t); ev_gross=np.array(ev_gross); ev_net=ev_gross-0.005
    years=np.array([int(days[t][:4]) for t in ev_t])
    wk_key=np.array([f"{_dt.date.fromisoformat(days[t]).isocalendar()[0]}-{_dt.date.fromisoformat(days[t]).isocalendar()[1]:02d}" for t in ev_t])

    print(f"REPRO n={len(ev_net)} net_mean={ev_net.mean()*100:+.3f}% net_med={np.median(ev_net)*100:+.3f}% win={(ev_net>0).mean()*100:.1f}%  (593 ref n=7923 mean~+0.104% med~-0.230%)")


    return days,P,cand_cold,gate_open_entry,exit_idx,ev_t,ev_gross

df,O,C,days_w=build_w4(); gc.collect()
assert len(df)==220 and abs(df.gross.mean()-0.005-0.008498)<5e-7
assert int((~df.gate_on).sum())==149 and int(df.gate_on.sum())==71
print(f"REPRO_W4 n=220 entry {df.entry_date.min()}..{df.entry_date.max()} mean_net005={df.gross.mean()-0.005:+.6f} gate_off=149 gate_on=71 OK")
di_w={d:i for i,d in enumerate(days_w)}

def w4_daily(sub):
    """Sequential 100%-sleeve baskets -> dict date->(gross_ret,cost_coeff,invested)"""
    out={}; taken=skipped=taken_days=skipped_days=0; last_exit=""
    for date,g in sorted(sub.groupby("entry_date")):
        if date<=last_exit:
            skipped+=len(g); skipped_days+=1; continue
        taken+=len(g); taken_days+=1; last_exit=max(g.exit_date); w=1.0/len(g)
        for _,r in g.iterrows():
            t,i=int(r.t),int(r.i); x=di_w[r.exit_date]
            legs=[(t,C[t,i]/O[t,i]-1.0)]+[(d,C[d,i]/C[d-1,i]-1.0) for d in range(t+1,x+1)]
            for d,ret in legs:
                assert np.isfinite(ret),(date,r.sym,days_w[d])
                a=out.setdefault(days_w[d],[0.0,0.0,0.0]); a[0]+=w*ret; a[2]+=w
        out[date][1]+=1.0
    return out,taken,skipped,taken_days,skipped_days

w4_all=w4_daily(df); w4_off=w4_daily(df[~df.gate_on])
for lab,(o,tk,sk,tkd,skd) in [("W4_FULL220",w4_all),("W4_GATEOFF149",w4_off)]:
    print(f"{lab} sequential taken_events={tk} skipped_events={sk} taken_basket_days={tkd} skipped_basket_days={skd} active_days={len(o)}")
del O,C,df; gc.collect()

days,P,cand,gate,exidx,ev_t,ev_gross=build_cold(); gc.collect()
assert len(ev_t)==7923
cal=[d for d in days if "2021-01-01"<=d<="2026-12-31"]
di={d:i for i,d in enumerate(days)}; T=len(days)
cold={}; cohorts=events21=incomplete_ev=0; cohort_sizes=[]
for t in range(1,T-1):
    if days[t]<"2021-01-01" or not gate[t] or not cand[t].any(): continue
    idx=np.where(cand[t])[0]; cohorts+=1; events21+=len(idx); cohort_sizes.append(len(idx))
    w=0.10/len(idx)
    a=cold.setdefault(days[t],[0.0,0.0,0.0]); a[1]+=0.10; a[2]+=0.10
    for i in idx:
        x=int(exidx[t,i])
        if x>=T-1: incomplete_ev+=1
        for d in range(t+1,x+1):
            b=cold.setdefault(days[d],[0.0,0.0,0.0]); b[0]+=w*(P[d,i]/P[d-1,i]-1.0); b[2]+=w
print(f"REPRO_COLD all_events=7923 window2021+ cohorts={cohorts} events={events21} cohort_size_med={np.median(cohort_sizes):.0f} max={max(cohort_sizes)} incomplete_exit_events_at_panel_end={incomplete_ev} active_days={len(cold)}")
assert cohorts==772 and events21==6129
del P,cand,exidx; gc.collect()

def series(dct):
    g=np.array([dct.get(d,[0,0,0])[0] for d in cal]); c=np.array([dct.get(d,[0,0,0])[1] for d in cal])
    inv=np.array([dct.get(d,[0,0,0])[2] for d in cal]); return g,c,inv
gW,cW,invW=series(w4_all[0]); gO,cO,invO=series(w4_off[0]); gC,cC,invC=series(cold)
print(f"CAL {cal[0]}..{cal[-1]} n_days={len(cal)} W4_active={(invW>0).sum()} cold_active={(invC>0).sum()} both_active={((invW>0)&(invC>0)).sum()} neither={((invW==0)&(invC==0)).sum()} avg_invested W4={invW.mean():.4f} cold={invC.mean():.4f} max_invested W4={invW.max():.4f} cold={invC.max():.4f}")

def nav_stats(r,lab):
    nav=np.cumprod(1+r); peak=np.maximum.accumulate(nav); dd=nav/peak-1
    k=int(np.argmin(dd)); pk=int(np.argmax(nav[:k+1])) if k>0 else 0
    print(f"NAV {lab} terminal={nav[-1]:.4f}x maxDD={dd.min()*100:.2f}% peak={cal[pk]} trough={cal[k]} daily_mean={r.mean()*100:+.4f}% daily_sd={r.std(ddof=1)*100:.3f}% ann_vol={r.std(ddof=1)*np.sqrt(252)*100:.1f}% worst_day={r.min()*100:+.2f}%({cal[int(np.argmin(r))]}) best_day={r.max()*100:+.2f}%({cal[int(np.argmax(r))]})")
    return nav,dd.min()
def corr(a,b):
    return float(np.corrcoef(a,b)[0,1]) if len(a)>2 and a.std()>0 and b.std()>0 else float("nan")
def rank(x): return pd.Series(x).rank().values
def weekly(r):
    wk={}
    for d,v in zip(cal,r):
        y,w,_=_dt.date.fromisoformat(d).isocalendar(); wk.setdefault((y,w),[]).append(v)
    return np.array([np.prod(1+np.array(v))-1 for _,v in sorted(wk.items())])
def wt(r):
    w=weekly(r); return w.mean()/(w.std(ddof=1)/np.sqrt(len(w))),len(w),w.mean()

for cost in (0.0025,0.005,0.01):
    rW,rC=gW-cW*cost,gC-cC*cost; rJ=0.5*rW+0.5*rC
    print(f"\n-- COST {cost*100:.2f}% --")
    nav_stats(rW,"W4"); nav_stats(rC,"COLD"); nav_stats(rJ,"JOINT50/50")
    if cost==0.005:
        print(f"CORR pearson_all_days={corr(rW,rC):+.4f} spearman_all={corr(rank(rW),rank(rC)):+.4f} pearson_both_active={corr(rW[(invW>0)&(invC>0)],rC[(invW>0)&(invC>0)]):+.4f}(n={int(((invW>0)&(invC>0)).sum())}) pearson_either_active={corr(rW[(invW>0)|(invC>0)],rC[(invW>0)|(invC>0)]):+.4f}(n={int(((invW>0)|(invC>0)).sum())})")
        for lab,r in [("W4",rW),("COLD",rC),("JOINT",rJ)]:
            t,n,m=wt(r); print(f"WEEKLY_T {lab} weeks={n} week_mean={m*100:+.4f}% t={t:+.3f}")
        wJ,wW,wC=weekly(rJ),weekly(rW),weekly(rC)
        for lab,d in [("JOINT-W4",wJ-wW),("JOINT-COLD",wJ-wC)]:
            print(f"PAIRED_WEEKLY_DIFF {lab} mean={d.mean()*100:+.4f}% t={d.mean()/(d.std(ddof=1)/np.sqrt(len(d))):+.3f} weeks={len(d)}")
        # segments + yearly at 0.5%
        yrs=np.array([int(d[:4]) for d in cal])
        for lab,m in [("2021-23",yrs<=2023),("2024-26",yrs>=2024)]+[(str(y),yrs==y) for y in range(2021,2027)]:
            f=lambda r: float(np.prod(1+r[m]))
            ddJ=(lambda nav:(nav/np.maximum.accumulate(nav)-1).min())(np.cumprod(1+rJ[m]))
            print(f"SEG {lab} days={int(m.sum())} termW4={f(rW):.4f}x termCOLD={f(rC):.4f}x termJOINT={f(rJ):.4f}x joint_maxDD_inseg={ddJ*100:.2f}% corr={corr(rW[m],rC[m]):+.4f} both_active={int(((invW>0)&(invC>0)&m).sum())}")
        rc250=np.array([corr(rW[i-249:i+1],rC[i-249:i+1]) for i in range(249,len(cal))])
        print(f"ROLL250_CORR n={len(rc250)} min={rc250.min():+.4f} p10={np.quantile(rc250,0.1):+.4f} median={np.median(rc250):+.4f} p90={np.quantile(rc250,0.9):+.4f} max={rc250.max():+.4f} share_negative={(rc250<0).mean()*100:.1f}%")
        # gate-off sensitivity at 0.5%
        rO=gO-cO*cost; rJO=0.5*rO+0.5*rC
        print(f"\nSENS_GATEOFF corr_all={corr(rO,rC):+.4f} corr_both_active={corr(rO[(invO>0)&(invC>0)],rC[(invO>0)&(invC>0)]):+.4f}(n={int(((invO>0)&(invC>0)).sum())})")
        nav_stats(rO,"W4_GATEOFF"); nav_stats(rJO,"JOINT_GATEOFF50/50")
print("\nTRIALS 1 primary (W4 full220 sequential + cold gate-open cohorts, 50/50 fixed, no weight scan) + 1 descriptive sensitivity (W4 gate-off149); costs 0.25/0.5/1% deterministic shifts")
print("NOTE portfolio-NAV caliber: W4 sequential skips overlapping baskets (not the 220-event mean); cold cohort=10% sleeve so idle capital dilutes; daily-rebalanced 50/50; basket/cohort daily equal-weight rebalancing differs slightly from event-mean compounding; cold P uses clipped Rc (|R|>25%->0, inherited 619); sealed-limit/open-fill/slippage beyond flat cost unverified (未核实); survivorship/delisted as inherited panels, unverified; correlation on zero-filled idle days is diluted toward 0, both-active corr is the conditional read; no fitting so no OOS, rolling corr descriptive only. Paper only, no candidate claimed.")
print(f"Elapsed {time.time()-T_START:.0f}s"); print("DONE")
