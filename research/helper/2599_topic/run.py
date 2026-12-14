#!/usr/bin/env python3
"""HELPER_TODO 2599: Shenwan batch3 disconnect retry, one serial round.
144 failed codes from 2595 (RemoteDisconnected 143 + URLError 1).
Interface identical to 2595/2590: webapi.cninfo.com.cn/api/stock/p_stock2110,
SW row F002V==Shenwan standard, sdate=2009-12-27 edate=2026-12-14.
Serial INTERVAL=1.0s, timeout=15s, one attempt per code this round,
STOP immediately on 403/429 (no bypass/retry storm).
Resume: fetch_cache.json; rerun skips attempted codes.
Updates batch3 500-stock coverage (2595 base: attempted500 http200=356
with_sw=276 active448 active_http200=312 active_with=276 empty44 other36)
and estimates remaining task-caliber 1846 / arithmetic untouched 1646.
Data only: no backtest/params/scan. formal_pass=0.
"""
import base64, csv, json, math, os, subprocess, time
import urllib.parse, urllib.request, urllib.error
from collections import Counter
HERE=os.path.dirname(os.path.abspath(__file__))
CACHE=os.path.join(HERE,"fetch_cache.json")
INTERVAL=1.0; TIMEOUT=15
FAIL_CODES=['000008', '000088', '000158', '000400', '000516', '000533', '000590', '000628', '000656', '000716', '000780', '000795', '000802', '000825', '000833', '000899', '000906', '000921', '000988', '001207', '001270', '001296', '002004', '002024', '002041', '002047', '002061', '002071', '002086', '002130', '002155', '002204', '002236', '002293', '002305', '002323', '002355', '002364', '002376', '002382', '002393', '002400', '002432', '002438', '002445', '002457', '002462', '002470', '002475', '002488', '002511', '002533', '002539', '002544', '002580', '002591', '002598', '002627', '002670', '002675', '002692', '002725', '002731', '002751', '002759', '002786', '002835', '002845', '002895', '002902', '002908', '002992', '003035', '600056', '600068', '600094', '600108', '600159', '600187', '600192', '600200', '600233', '600256', '600261', '600343', '600363', '600370', '600415', '600432', '600477', '600488', '600496', '600509', '600575', '600587', '600625', '600654', '600795', '600851', '600861', '600925', '600973', '601006', '601038', '601106', '601116', '601127', '601186', '601200', '601512', '601665', '601799', '601816', '601881', '603020', '603030', '603053', '603081', '603092', '603100', '603194', '603236', '603258', '603293', '603305', '603322', '603333', '603357', '603439', '603500', '603566', '603588', '603598', '603662', '603687', '603816', '603871', '603899', '603938', '603986', '605080', '605108', '605333', '605577']
assert len(FAIL_CODES)==144 and len(set(FAIL_CODES))==144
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
def rate(k,n): return dict(k=k,n=n,rate=round(k/n,4) if n else None,wilson95=wilson(k,n))
cache=json.load(open(CACHE)) if os.path.exists(CACHE) else {}
print(f"FRAME retry_codes={len(FAIL_CODES)} cached={len(cache)} interval={INTERVAL} timeout={TIMEOUT}",flush=True)
print(f"RETRY first5={FAIL_CODES[:5]} last5={FAIL_CODES[-5:]} prefix={dict(sorted(Counter(c[:3] for c in FAIL_CODES).items()))}",flush=True)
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
active=None
try:
    import numpy as np
    NPZ=os.path.expanduser("~/workspace/18w-work/data/cache_full5_v2.npz")
    z=np.load(NPZ,allow_pickle=True); syms=[str(s) for s in z["syms"]]
    arr=z["C"]; idx={s[-6:]:j for j,s in enumerate(syms)}; active={}
    for c in FAIL_CODES:
        col=arr[:,idx[c]]; fin=np.where(np.isfinite(col)&(col>0))[0]
        active[c]=bool(len(fin) and fin[-1]==arr.shape[0]-1)
    print(f"PANEL key=C shape={arr.shape} active_in144={sum(active.values())}",flush=True)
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
succ=round(len(ok)/len(attempted),4) if attempted else None
# 2595 batch3 base
upd=dict(attempted500=500,http200=356+len(ok),with_sw=276+len(with_sw),
    still_disconnected=len(fail)+len(notfetched),not_fetched=len(notfetched),
    empty_total=44+len(empty),other_total=36+len(other),
    gap_remaining=500-(276+len(with_sw)),
    with_of_attempted=rate(276+len(with_sw),500),
    with_of_http200=rate(276+len(with_sw),356+len(ok)))
if active is not None:
    act_ok=[c for c in ok if active.get(c)]; act_with=[c for c in with_sw if active.get(c)]
    act_fail=[c for c in fail if active.get(c)]
    upd["active"]=dict(active_in144=sum(active.values()),retry_active_ok=len(act_ok),
        retry_active_with=len(act_with),retry_active_fail=len(act_fail),
        active_attempted=448,active_http200=312+len(act_ok),active_with=276+len(act_with),
        with_of_active_attempted=rate(276+len(act_with),448),
        with_of_active_http200=rate(276+len(act_with),312+len(act_ok)),
        note="active=stale_td==0 proxy 2595 caliber; true delist unverified")
else:
    upd["active"]="unverified (panel unavailable)"
res=dict(frame=dict(retry_codes=144,source="2595 fail_codes (RemoteDisconnected143+URLError1)",
        interval_s=INTERVAL,timeout_s=TIMEOUT,one_attempt_each=True,stop_403_429=True,
        codes=FAIL_CODES),
    fetch=dict(attempted=len(attempted),http200=len(ok),failed=len(fail),
        fail_codes=fail,fail_detail={c:cache[c].get("err") for c in fail},
        fail_kinds=dict(Counter(cache[c].get("err","") for c in fail)),
        not_fetched=len(notfetched),not_fetched_codes=notfetched,stopped_http=stopped,
        success_rate=succ,success_wilson95=wilson(len(ok),len(attempted)),
        elapsed_this_run_s=round(elapsed,2),fetched_this_run=fetched,
        latency_s=dict(mean=lat_mean,median=q(lats,.5),p90=q(lats,.9),
                       max=max(lats) if lats else None,min=min(lats) if lats else None)),
    coverage_retry=dict(with_sw=len(with_sw),with_sw_codes=with_sw,no_sw=len(no_sw),
        no_sw_codes=no_sw,empty_records=len(empty),empty_codes=empty,
        other_nosw=len(other),other_codes=other,
        with_sw_rate_of_ok=round(len(with_sw)/len(ok),4) if ok else None,
        with_sw_wilson95=wilson(len(with_sw),len(ok)),
        sw_rows_total=sum(len(cache[c]["sw_rows"]) for c in with_sw)),
    updated_batch3_500=upd,
    remaining=dict(task_caliber=1846,arithmetic_untouched=1646,
        still_disconnected=len(fail)+len(notfetched),
        note="1846=2346-500 task caliber (2595); 1646=2146-500 arithmetic untouched; done600 coverage unverified",
        per_stock_wall_s=per_stock,
        task1846_min=round(1846*per_stock/60,1) if per_stock else None,
        untouched1646_min=round(1646*per_stock/60,1) if per_stock else None,
        task1846_retry_adj_min=round(1846*per_stock/60/succ,1) if per_stock and succ else None,
        untouched1646_retry_adj_min=round(1646*per_stock/60/succ,1) if per_stock and succ else None,
        still_disc_retry_min=round((len(fail)+len(notfetched))*per_stock/60,1) if per_stock else None,
        still_disc_expected_rescue=round((len(fail)+len(notfetched))*succ,1) if succ else None,
        est_note="serial latency_mean+1.0s; retry_adj divides by this-round success rate; independence unverified"),
    formal_pass=0,kind="batch3 disconnect retry data diagnostic, not backtest",
    trials="configs=1 backtest=0 params=0")
print("RESULT "+json.dumps({k:v for k,v in res.items() if k!="frame"},ensure_ascii=False),flush=True)
print(f"RETRY attempted={len(attempted)}/144 http200={len(ok)} fail={len(fail)} not_fetched={len(notfetched)} with_sw={len(with_sw)} no_sw={len(no_sw)} empty={len(empty)} other={len(other)}",flush=True)
print(f"UPDATED500 http200={upd['http200']}/500 with_sw={upd['with_sw']} with_of_attempted={upd['with_of_attempted']['rate']} with_of_http200={upd['with_of_http200']['rate']} gap={upd['gap_remaining']}",flush=True)
if active is not None: print(f"ACTIVE {upd['active']}",flush=True)
print(f"REMAINING task1846_min={res['remaining']['task1846_min']} untouched1646_min={res['remaining']['untouched1646_min']} retry_adj1846={res['remaining']['task1846_retry_adj_min']}",flush=True)
with open(os.path.join(HERE,"sw_rows_2599.csv"),"w",newline="") as f:
    w=csv.writer(f); w.writerow(["code","VARYDATE","F004V","F005V","F006V","F007V"])
    for c in with_sw:
        for r in cache[c]["sw_rows"]:
            w.writerow([c,r["VARYDATE"],r["F004V"],r["F005V"],r["F006V"],r["F007V"]])
json.dump(res,open(os.path.join(HERE,"results.json"),"w"),ensure_ascii=False,indent=1)
print("DONE formal_pass=0",flush=True)
