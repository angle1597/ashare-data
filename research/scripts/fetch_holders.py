import akshare as ak,os,time
ds=[f'{y}{md}' for y in range(2020,2027) for md in ('0331','0630','0930','1231') if '20201231'<=f'{y}{md}'<='20260930']
for d in ds[::-1]:
    f=f'cache/holders/{d}.pkl'
    if os.path.exists(f): continue
    for k in range(3):
        try: df=ak.stock_gdfx_free_holding_detail_em(date=d);break
        except Exception as e: print(d,'err',e,flush=True);time.sleep(5);df=None
    if df is not None: df.to_pickle(f);print(d,df.shape,list(df.columns),flush=True)
print('done')
