#!/usr/bin/env python3
"""HELPER_TODO 2590: Shenwan disconnect retry, one serial round.
159 RemoteDisconnected codes from 2565(41)+2582(118) (2586 gap attribution).
Interface identical: webapi.cninfo.com.cn/api/stock/p_stock2110,
SW row F002V==Shenwan standard, sdate=2009-12-27 edate=2026-12-14.
Serial INTERVAL=1.0s (slower than prior 0.5s), timeout=15s skip single,
STOP immediately on 403/429 (no bypass/retry storm). One attempt per code
this round. Resume: fetch_cache.json; rerun skips attempted codes.
Updates 700-stock coverage (2586 base 452/541/700) and estimates
remaining task-caliber 2346 / arithmetic untouched 2146 wall time.
Data only: no backtest/params/scan. formal_pass=0.
"""
import base64, csv, json, math, os, subprocess, time
import urllib.parse, urllib.request, urllib.error
from collections import Counter
HERE=os.path.dirname(os.path.abspath(__file__))
CACHE=os.path.join(HERE,"fetch_cache.json")
INTERVAL=1.0; TIMEOUT=15
FAIL_CODES=["000032", "000049", "000544", "000638", "000688", "000897", "000999", "002028", "002042", "002138", "002182", "002263", "002340", "002467", "002498", "002820", "002860", "600032", "600073", "600089", "600139", "600263", "600381", "600507", "600610", "600736", "600786", "601123", "601567", "601611", "601858", "601890", "603039", "603066", "603300", "603324", "603379", "603738", "603800", "603860", "605338", "000007", "000026", "000058", "000413", "000425", "000545", "000564", "000655", "000715", "000766", "000839", "000858", "000886", "000927", "000958", "000965", "000996", "001289", "001319", "002070", "002085", "002097", "002183", "002240", "002247", "002266", "002304", "002316", "002321", "002335", "002348", "002354", "002363", "002386", "002425", "002437", "002461", "002487", "002493", "002517", "002532", "002537", "002579", "002602", "002607", "002656", "002663", "002674", "002690", "002724", "002736", "002745", "002758", "002777", "002827", "002849", "002863", "002933", "002970", "002991", "003008", "600012", "600061", "600126", "600158", "600165", "600186", "600191", "600199", "600239", "600293", "600389", "600403", "600481", "600501", "600508", "600515", "600533", "600604", "600660", "600682", "600703", "600726", "600745", "600820", "600929", "600966", "600986", "600998", "601231", "601288", "601326", "601388", "601528", "601880", "601963", "601975", "603002", "603008", "603050", "603080", "603136", "603193", "603206", "603321", "603331", "603339", "603387", "603435", "603565", "603583", "603596", "603611", "603648", "603660", "603677", "603936", "603985"]
assert len(FAIL_CODES)==159 and len(set(FAIL_CODES))==159
def enckey():
    key=b"1234567887654321"
    p=subprocess.run(["openssl","enc","-aes-128-cbc","-K",key.hex(),"-iv",key.hex()],
                     input=str(int(time.time())).encode(),capture_output=True)
    return base64.b64encode(p.stdout).decode()
def wilson(k,n):
    if n==0: return [None,None]
    p=k/n; d=1+1.96**2/n; c=(p+1.96**2/(2*n))/d
    h=1.96*math.sqrt(p*(1-p)/n+1.96**2/(4*n*n))/d
    return [round(max(0,c-h),4),round(min(1,c+h),4)]
cache=json.load(open(CACHE)) if os.path.exists(CACHE) else {}
print(f"FRAME retry_codes={len(FAIL_CODES)} cached={len(cache)} interval={INTERVAL} timeout={TIMEOUT}",flush=True)
todo=[c for c in FAIL_CODES if c not in cache]
print(f"TODO fetch={len(todo)}",flush=True)
stopped=None; fetched=0; t0=time.time()
for i,c in enumerate(todo):
    url="https://webapi.cninfo.com.cn/api/stock/p_stock2110?"+urllib.parse.urlencode(
        {"scode":c,"sdate":"2009-12-27","edate":"2026-12-14"})
    req=urllib.request.Request(url,data=b"",headers={
        "Accept-Enckey":enckey(),"Referer":"https://webapi.cninfo.com.cn/",
        "Origin":"https://webapi.cninfo.com.cn","User-Agent":"Mozilla/5.0",
        "X-Requested-With":"XMLHttpRequest"})
    ts=time.time()
    try:
        with urllib.request.urlopen(req,timeout=TIMEOUT) as resp:
            body=resp.read(); status=resp.status
    except urllib.error.HTTPError as e:
        lat=time.time()-ts
        print(f"HTTPERR http={e.code} code={c} lat_s={lat:.3f}",flush=True)
        cache[c]=dict(http=e.code,latency_s=round(lat,3),err=f"HTTPError:{e.code}")
        json.dump(cache,open(CACHE,"w"),ensure_ascii=False); fetched+=1
        if e.code in (403,429):
            stopped=e.code; print(f"STOP http={e.code} (403/429 rule)",flush=True); break
        if i+1<len(todo): time.sleep(INTERVAL)
        continue
    except Exception as e:
        lat=time.time()-ts
        print(f"ERR code={c} {type(e).__name__}:{e} lat_s={lat:.3f}",flush=True)
        cache[c]=dict(http="ERR",latency_s=round(lat,3),err=f"{type(e).__name__}:{e}")
        json.dump(cache,open(CACHE,"w"),ensure_ascii=False); fetched+=1
        if i+1<len(todo): time.sleep(INTERVAL)
        continue
    lat=time.time()-ts
    try:
        payload=json.loads(body); recs=payload.get("records") or []
    except Exception as e:
        recs=[]; print(f"PARSE_ERR code={c} {e} bytes={len(body)}",flush=True)
    sw=sorted([x for x in recs if x.get("F002V")=="申银万国行业分类标准"],
              key=lambda x:x.get("VARYDATE") or "")
    cache[c]=dict(http=status,latency_s=round(lat,3),bytes=len(body),records=len(recs),
        standards=dict(Counter(x.get("F002V") or "" for x in recs)),
        sw_rows=[dict(VARYDATE=x.get("VARYDATE") or "",F004V=x.get("F004V") or "",
                      F005V=x.get("F005V") or "",F006V=x.get("F006V") or "",
                      F007V=x.get("F007V") or "") for x in sw])
    json.dump(cache,open(CACHE,"w"),ensure_ascii=False); fetched+=1
    if fetched%20==0 or fetched==len(todo):
        print(f"PROGRESS {fetched}/{len(todo)} code={c} elapsed_s={time.time()-t0:.1f}",flush=True)
    if i+1<len(todo): time.sleep(INTERVAL)
elapsed=time.time()-t0
print(f"FETCH this_run={fetched} stopped_http={stopped} elapsed_s={elapsed:.2f}",flush=True)
# active proxy (2586 caliber) if panel present
active=None
try:
    import numpy as np
    NPZ=os.path.expanduser("~/workspace/18w-work/data/cache_full5_v2.npz")
    z=np.load(NPZ,allow_pickle=True); syms=[str(s) for s in z["syms"]]
    # RAW close key: try common keys
    key=next((k for k in z.files if k.lower() in ("close","closes","raw_close","c")),None)
    if key is None:
        print(f"PANEL keys={z.files} active=unverified",flush=True)
    else:
        arr=z[key]; idx={s[-6:]:j for j,s in enumerate(syms)}
        # arr shape (T,N) assumed; stale = last finite row
        active={}
        for c in FAIL_CODES:
            col=arr[:,idx[c]]; fin=np.where(np.isfinite(col)&(col>0))[0]
            active[c]=bool(len(fin) and fin[-1]==arr.shape[0]-1)
        print(f"PANEL key={key} shape={arr.shape} active_in159={sum(active.values())}",flush=True)
except Exception as e:
    print(f"PANEL unavailable {type(e).__name__}:{e} active=unverified",flush=True); active=None
attempted=[c for c in FAIL_CODES if c in cache]
ok=[c for c in attempted if cache[c].get("http")==200]
fail=[c for c in attempted if cache[c].get("http")!=200]
notfetched=[c for c in FAIL_CODES if c not in cache]
with_sw=[c for c in ok if cache[c].get("sw_rows")]
no_sw=[c for c in ok if not cache[c].get("sw_rows")]
empty=[c for c in ok if cache[c].get("records")==0]
other=[c for c in no_sw if cache[c].get("records",0)>0]
lats=sorted(cache[c]["latency_s"] for c in ok)
def q(a,p): return round(a[min(len(a)-1,int(p*len(a)))],3) if a else None
lat_mean=round(sum(lats)/len(lats),3) if lats else None
per_stock=round(lat_mean+INTERVAL,3) if lat_mean else None
# 700 update: 2586 base attempted700 http200=541 with=452 active_attempted644 active_ok492
upd=dict(attempted700=700,http200=541+len(ok),with_sw=452+len(with_sw),
         still_disconnected=len(fail)+len(notfetched),
         gap_remaining=700-(452+len(with_sw)),
         with_of_attempted=dict(k=452+len(with_sw),n=700,
             rate=round((452+len(with_sw))/700,4),wilson95=wilson(452+len(with_sw),700)),
         with_of_http200=dict(k=452+len(with_sw),n=541+len(ok),
             rate=round((452+len(with_sw))/(541+len(ok)),4) if ok else None,
             wilson95=wilson(452+len(with_sw),541+len(ok))))
if active is not None:
    act_ok=[c for c in ok if active.get(c)]; act_with=[c for c in with_sw if active.get(c)]
    upd["active"]=dict(active_in159=sum(active.values()),retry_active_ok=len(act_ok),
        retry_active_with=len(act_with),active_attempted=644,active_http200=492+len(act_ok),
        active_with=452+len(act_with),
        with_of_active_attempted=dict(k=452+len(act_with),n=644,
            rate=round((452+len(act_with))/644,4),wilson95=wilson(452+len(act_with),644)),
        with_of_active_http200=dict(k=452+len(act_with),n=492+len(act_ok),
            rate=round((452+len(act_with))/(492+len(act_ok)),4),
            wilson95=wilson(452+len(act_with),492+len(act_ok))),
        note="active=stale_td==0 proxy 2586 caliber; true delist unverified")
else:
    upd["active"]="unverified (panel unavailable)"
succ_rate=round(len(ok)/len(attempted),4) if attempted else None
res=dict(frame=dict(retry_codes=159,source="2565 fail41 + 2582 fail118 (2586 attribution)",
        interval_s=INTERVAL,timeout_s=TIMEOUT,one_attempt_each=True,stop_403_429=True,
        codes=FAIL_CODES),
    fetch=dict(attempted=len(attempted),http200=len(ok),failed=len(fail),
        fail_codes=fail,fail_detail={c:cache[c].get("err") for c in fail},
        fail_kinds=dict(Counter(cache[c].get("err","") for c in fail)),
        not_fetched=len(notfetched),not_fetched_codes=notfetched,stopped_http=stopped,
        success_rate=succ_rate,success_wilson95=wilson(len(ok),len(attempted)),
        elapsed_this_run_s=round(elapsed,2),fetched_this_run=fetched,
        latency_s=dict(mean=lat_mean,median=q(lats,.5),p90=q(lats,.9),
                       max=max(lats) if lats else None,min=min(lats) if lats else None)),
    coverage_retry=dict(with_sw=len(with_sw),with_sw_codes=with_sw,no_sw=len(no_sw),
        no_sw_codes=no_sw,empty_records=len(empty),empty_codes=empty,
        other_nosw=len(other),other_codes=other,
        with_sw_rate_of_ok=round(len(with_sw)/len(ok),4) if ok else None,
        with_sw_wilson95=wilson(len(with_sw),len(ok)),
        sw_rows_total=sum(len(cache[c]["sw_rows"]) for c in with_sw)),
    updated700=upd,
    remaining=dict(task_caliber_unattempted=2346,arithmetic_untouched=2146,
        note="2346=task caliber (2846-500,2582); 2146=3446-600done-200-500 arithmetic; done600 coverage excluded/unverified",
        per_stock_wall_s=per_stock,
        task2346_min=round(2346*per_stock/60,1) if per_stock else None,
        untouched2146_min=round(2146*per_stock/60,1) if per_stock else None,
        task2346_retry_adj_min=round(2346*per_stock/60/succ_rate,1) if per_stock and succ_rate else None,
        untouched2146_retry_adj_min=round(2146*per_stock/60/succ_rate,1) if per_stock and succ_rate else None,
        est_note="serial latency_mean+1.0s; retry_adj divides by this-round success rate; independence unverified"),
    formal_pass=0,kind="disconnect retry data diagnostic, not backtest",
    trials="configs=1 backtest=0 params=0")
print("RESULT "+json.dumps({k:v for k,v in res.items() if k!="frame"},ensure_ascii=False),flush=True)
print(f"RETRY attempted={len(attempted)}/159 http200={len(ok)} fail={len(fail)} not_fetched={len(notfetched)} with_sw={len(with_sw)} no_sw={len(no_sw)} empty={len(empty)} other={len(other)}",flush=True)
print(f"UPDATED700 http200={upd['http200']}/700 with_sw={upd['with_sw']} with_of_attempted={upd['with_of_attempted']['rate']} with_of_http200={upd['with_of_http200']['rate']} gap={upd['gap_remaining']}",flush=True)
print(f"REMAINING task2346_min={res['remaining']['task2346_min']} untouched2146_min={res['remaining']['untouched2146_min']} retry_adj2346={res['remaining']['task2346_retry_adj_min']}",flush=True)
with open(os.path.join(HERE,"sw_rows_2590.csv"),"w",newline="") as f:
    w=csv.writer(f); w.writerow(["code","VARYDATE","F004V","F005V","F006V","F007V"])
    for c in with_sw:
        for r in cache[c]["sw_rows"]:
            w.writerow([c,r["VARYDATE"],r["F004V"],r["F005V"],r["F006V"],r["F007V"]])
json.dump(res,open(os.path.join(HERE,"results.json"),"w"),ensure_ascii=False,indent=1)
print("DONE formal_pass=0",flush=True)
