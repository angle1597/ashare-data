#!/usr/bin/env python3
"""Fetch EM popularity rank history (getHisList, ~120 calendar days) for main-board panel codes.
Checkpointed jsonl; stops on 403/429. Throttled: 6 workers."""
import requests, json, os, time, threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
OUT=os.path.dirname(os.path.abspath(__file__))
CK=os.path.join(OUT,"em_his.jsonl")
d=np.load(os.path.expanduser("~/workspace/18w-work/data/cache_full5_v2.npz"),allow_pickle=True)
syms=[str(s) for s in d["syms"]]
main=[s for s in syms if s[-6:][:3] in ("600","601","603","605","000","001","002","003")]
done=set()
if os.path.exists(CK):
    for line in open(CK):
        try: done.add(json.loads(line)["sym"])
        except: pass
todo=[s for s in main if s not in done]
print(f"main={len(main)} done={len(done)} todo={len(todo)}",flush=True)
H={"User-Agent":"Mozilla/5.0","Content-Type":"application/json"}
B={"appId":"appId01","globalId":"786e4c21-70dc-435a-93bb-38"}
stop=threading.Event(); lock=threading.Lock(); cnt=[0]; fails=[]
def one(sym):
    if stop.is_set(): return None
    code=sym[-6:]; sc=("SH" if code[0]=="6" else "SZ")+code
    try:
        r=requests.post("https://emappdata.eastmoney.com/stockrank/getHisList",
            json={**B,"srcSecurityCode":sc},headers=H,timeout=20)
        if r.status_code in (403,429):
            stop.set(); return (sym,f"STOP {r.status_code}")
        if r.status_code!=200: return (sym,f"http{r.status_code}")
        data=r.json().get("data") or []
        with lock:
            with open(CK,"a") as f: f.write(json.dumps({"sym":sym,"data":data})+"\n")
            cnt[0]+=1
            if cnt[0]%200==0: print(cnt[0],flush=True)
        time.sleep(0.05)
        return (sym,f"ok{len(data)}")
    except Exception as e:
        return (sym,"ERR "+repr(e)[:80])
with ThreadPoolExecutor(max_workers=6) as ex:
    for fut in as_completed([ex.submit(one,s) for s in todo]):
        sym,st=fut.result()
        if not st.startswith("ok"): fails.append((sym,st)); print("FAIL",sym,st,flush=True)
print(f"DONE fetched={cnt[0]} fails={len(fails)} stopped={stop.is_set()}")
