"""baostock 季度利润表(净利润/营收/EPS/ROE) + 公告日pubDate，主板全部含退市，2018Q1起。
python fetch_fin.py --shard i --n N ; python fetch_fin.py --merge"""
import argparse, glob, os, time
import pandas as pd
import fetch_bs as fb
OUT="outfin"
def shard(i,n):
    import baostock as bs
    bs.login(); m=fb.meta(bs); codes=m.code.tolist()[i::n]; parts=[]; t0=time.time()
    for j,c in enumerate(codes):
        for y in range(2018,2027):
            for qt in (1,2,3,4):
                if y==2026 and qt==4: continue
                for k in range(3):
                    try:
                        rs=bs.query_profit_data(code=c,year=y,quarter=qt)
                        rows=[]
                        while rs.error_code=="0" and rs.next(): rows.append(rs.get_row_data())
                        if rows: parts.append(pd.DataFrame(rows,columns=rs.fields))
                        break
                    except Exception as e:
                        time.sleep(2*(k+1))
                        try: bs.logout(); bs.login()
                        except Exception: pass
        if j%20==0: print(f"{j}/{len(codes)} {time.time()-t0:.0f}s",flush=True)
        if time.time()-t0>320*60: break
    os.makedirs(OUT,exist_ok=True)
    pd.concat(parts).to_parquet(f"{OUT}/fin_{i}.parquet"); print("done",flush=True)
def merge():
    fs=sorted(glob.glob(f"{OUT}/**/fin_*.parquet",recursive=True))
    df=pd.concat([pd.read_parquet(f) for f in fs]); df.to_parquet("fin_bs.parquet",compression="zstd"); print(len(df),df.code.nunique())
if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--shard",type=int); ap.add_argument("--n",type=int,default=10); ap.add_argument("--merge",action="store_true")
    a=ap.parse_args(); merge() if a.merge else shard(a.shard,a.n)
