# 1377 full-chain dry run: 1368 auction draft + 1369 register + 1371 ledger + 1372 counter, synthetic only, no network
import re
checks=[]
def ck(name,cond,detail=""):
    checks.append(cond); print(f"CHECK {name} {'PASS' if cond else 'FAIL'} {detail}")
# Stage1 candidates (1369: 21 = eps sz001234 + W4 20, last_isST1 sh600818/sh603825; rest synthetic placeholders)
cands=[{"code":"sz001234","layer":"eps","last_isST":0},{"code":"sh600818","layer":"W4","last_isST":1},{"code":"sh603825","layer":"W4","last_isST":1}]
cands+=[{"code":f"W4SYN{i:02d}","layer":"W4","last_isST":0} for i in range(3,21)]
ck("candidates_21",len(cands)==21 and sum(c['layer']=='W4' for c in cands)==20,"eps1+W4_20 last_isST1=2")
# Stage2 auction synthetic sina parse (1368 fields name0/open1/prev2/current3/vol8/date30/time31)
def sina(code,name,open_,prev):
    f=[name,str(open_),str(prev),str(open_)]+["0"]*28; f[30]="2026-12-14"; f[31]="09:25:10"
    return f'var hq_str_{code}="{",".join(f)}";'
# synthetic prev=10.00 all; W4 opens: sh600818 9.65 in-band, sh603825 missing, syn: 9.60 edge,9.70 edge,9.90 out, rest 9.90 out
opens={"sh600818":9.65,"W4SYN03":9.60,"W4SYN04":9.70,"W4SYN05":9.90}
lines=[]
for c in cands:
    if c['layer']!='W4' or c['code']=="sh603825": continue
    lines.append(sina(c['code'],"SYN",opens.get(c['code'],9.90),10.00))
text="\n".join(lines)
parsed={}
for m in re.finditer(r'hq_str_(\w+)="([^"]*)"',text):
    f=m.group(2).split(","); parsed[m.group(1)]={"name":f[0],"open":float(f[1]),"prev_close":float(f[2]),"date":f[30],"time":f[31]}
ck("auction_parse",len(parsed)==19 and parsed["sh600818"]["open"]==9.65,"19/20 parsed, sh603825 missing synthetic")
# Stage3 band judgement [0.960,0.970] (1368/1372)
events=[]
for c in cands:
    if c['layer']!='W4': continue
    p=parsed.get(c['code'])
    if p is None: events.append({**c,"pass_open_band":None,"reject_reason":"no_open_price"}); continue
    r=p["open"]/p["prev_close"]
    events.append({**c,"ratio":round(r,4),"pass_open_band":1 if 0.960<=r<=0.970 else 0})
inband=[e for e in events if e["pass_open_band"]==1]; missing=[e for e in events if e["pass_open_band"] is None]
ck("band",len(inband)==3 and len(missing)==1,f"inband={[e['code'] for e in inband]} missing={[e['code'] for e in missing]}")
# Stage4 ledger rows (1371: daily45/trades37/signals30, name blank, seed0, nav1.0, cost0.005)
ledger={"daily_fields":45,"trades_fields":37,"signals_fields":30,
 "trade_row":{"trade_id":"20261214-eps_cold-sz001234-1","code":"sz001234","name":"","entry_date":"2026-12-14","entry_timepoint":"close","cost_rate_primary":0.005,"rng_seed":0,"entry_price":""},
 "daily_row":{"date":"2026-12-14","data_status":"missing","isst_pit_status":"unknown","nav_base":1.0,"w4_events_today":len(inband)}}
ck("ledger_fields",ledger["daily_fields"]==45 and ledger["trades_fields"]==37 and ledger["signals_fields"]==30)
ck("ledger_prefill",ledger["trade_row"]["name"]=="" and ledger["trade_row"]["rng_seed"]==0 and ledger["daily_row"]["nav_base"]==1.0)
# Stage5 counter intake (1372: pass=1 only, entry>=12-14, net=gross-0.005, f=0 counts; synthetic gross)
gross={"sh600818":0.02,"W4SYN03":0.0,"W4SYN04":-0.01}  # SYN03 f=0 synthetic
counted=[{**e,"entry_date":"2026-12-14","f":0 if e['code']=="W4SYN03" else 1,"net":round(gross[e['code']]-0.005,4)} for e in inband]
ck("counter_intake",len(counted)==3 and sum(e['f']==0 for e in counted)==1,f"counted=3/50 f0=1 nets={[e['net'] for e in counted]} state=COUNTING(not 50)")
ck("correction_gate",any(e['code']=="sh600818" and e['last_isST']==1 for e in counted),"in-band sh600818 last_isST=1 -> correction may remove, count 3->2 (1369/1372)")
# Breakpoints
bp=[
 "B1 executor_placeholder: 1363 09:20 name unfilled -> day not counted until filled",
 "B2 auction_not_live: 1368 draft only, sina GBK/Referer/tencent-current assumption unverified, no live fetch yet",
 "B3 isST_unfilled: 1369 21/21 backfill blank, sh600818/sh603825 suspect; placeholder day bookkeeping not counting (1364)",
 "B4 name_blank: 1371 sz001234 name/eps_ttm/entry_price/gate blank pending close",
 "B5 w4_ledger_link: 1371 daily w4 count field vs 1372 counter intake manual join, no code link yet (this dryrun joins synthetically)",
 "B6 counter_timing: 1372 PENDING two-stage vs instant finalize undecided; gray correction <50 undecided",
 "B7 candidate_names: W4 18 codes beyond suspect2 not in pulled reports (synthetic placeholders here), need 1359 list at execution",
 "B8 panic_leg: nDN/50 gate + eps close-buy seal check only at close, not in morning chain",
]
for b in bp: print("BREAKPOINT",b)
todo0920=["fill executor name (1363)","confirm seed=0/base 2026-12-11=1.0/W4 event layer/eps 240d line","load real W4 20 codes+prev_close template (1359)","verify sina hq fetch path+GBK decode+Referer (1368 draft)","isST backfill source/time or accept placeholder-not-counted","decide counter finalize timing (1372)"]
for t in todo0920: print("TODO_BEFORE_0920",t)
print(f"SUMMARY1377 checks={sum(checks)}/{len(checks)} {'PASS' if all(checks) else 'FAIL'} breakpoints={len(bp)} todo0920={len(todo0920)} network=0 backtest=0 real_count=0/50")
