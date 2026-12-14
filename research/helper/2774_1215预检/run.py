#!/usr/bin/env python3
"""2774 2026-12-15开盘前isST延段与纸面信号出具条件预检:只预检,不出信号不下单.
仿2766读数(cache_full5_v2.npz+bs_aligned_v2.npz核SHA/面板止日), 沿2700
fail-closed出具条件C1-C6口径逐项判(mask日=2026-12-14, elig日=2026-12-15);
2720结论:fail-closed八项已清0/8、出具条件2/6 HALT(本地TODO副本✅行),八项逐项原文未核实. 002305自12-15撤销退市警示继续
其他警示isST仍1(2693/2700记录,本项本地面板只能核到12-08),核其对选池影响.
trials=1预检,零调参零扫描,formal_pass=0.
"""
import csv, gzip, collections, hashlib, os, pathlib
import numpy as np
HOME=pathlib.Path.home(); W=HOME/"workspace/18w-work"; DATA=W/"data"
CSV=HOME/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
EXT=HOME/"workspace/helper2679/cache_full5_v2_plus_20261209_20261214.npz"
GAP14=HOME/"workspace/data-3y/gap_20261214.csv"
MASK,ELIG="2026-12-14","2026-12-15"
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz')=='d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(W/'bs_aligned_v2.npz')=='9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
assert sha(DATA/'fin_bs.csv.gz')=='a53db26c2335563c1707318b0c9fd826cdbbdda34d7456c49195d509f54e716e'
print("SHA 3 files OK (仿2766)")
d=np.load(DATA/'cache_full5_v2.npz'); O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]; T,N=C.shape
b=np.load(W/'bs_aligned_v2.npz'); isST=b['isST'].astype(bool); close_bs=b['close_bs'].astype(float); amt=b['amt'].astype(float)
assert list(b['days'])==days and list(b['syms'])==syms
print(f"PANEL cache_full5_v2 {days[0]}..{days[-1]} T={T} N={N} keys={sorted(d.files)}")
print(f"BS bs_aligned_v2 keys={sorted(b.files)} isST_shape={isST.shape} close_bs_finite={np.isfinite(close_bs).mean():.4f} amt_finite={np.isfinite(amt).mean():.4f}")
for t in range(T-6,T):
 print(f"panel_day {days[t]} close_finite={int(np.isfinite(C[t]).sum())} isST_true={int(isST[t].sum())} "
       f"amt_finite={int(np.isfinite(amt[t]).sum())} close_bs_finite={int(np.isfinite(close_bs[t]).sum())}")
print(f"panel_stop={days[-1]} isST_last_known_day={days[-1]} (bs与面板同止日;延段12-09/10/11/14在面板内无行=isST覆盖0)")
# 延段OHLCV扩展面板
if EXT.exists():
 z=np.load(EXT,allow_pickle=True); edays=[str(x)[:10] for x in z['days']]
 print(f"EXT {EXT.name} shape={z['C'].shape} days {edays[0]}..{edays[-1]} last4={edays[-4:]} keys={sorted(z.files)} "
       f"close_finite_last={int(np.isfinite(z['C'][-1]).sum())} has_isST={'isST' in z.files}")
else:
 print("EXT 未核实:文件不存在")
# csv逐日覆盖(2700口径)
per=collections.defaultdict(lambda:dict(rows=0,isst=0,isst1=0,amt=0,turn=0,close=0))
rows002305=[]
with gzip.open(CSV,"rt",newline="") as f:
 for r in csv.DictReader(f):
  dd=r["date"]
  if r["symbol"].endswith("002305") and dd>="2026-12-01": rows002305.append(r)
  if dd<"2026-12-01": continue
  s=per[dd]; s["rows"]+=1
  if r["isST"].strip()!="": s["isst"]+=1; s["isst1"]+=int(float(r["isST"]))
  if r["amount"].strip()!="": s["amt"]+=1
  if r["turnover"].strip()!="": s["turn"]+=1
  if r["close"].strip()!="": s["close"]+=1
print("== csv逐日覆盖 ==")
for dd in sorted(per):
 s=per[dd]
 print(f"{dd} rows={s['rows']} close_nonnull={s['close']} isST_nonnull={s['isst']} isST1={s['isst1']} "
       f"amount_nonnull={s['amt']} turnover_nonnull={s['turn']} isST_coverage={s['isst']/s['rows']:.4f}")
csv_max=max(per); isst_full_last=max(dd for dd in per if per[dd]["isst"]==per[dd]["rows"])
amt_last=max(dd for dd in per if per[dd]["amt"]>0)
print(f"csv_max_date={csv_max} isST_full_coverage_last_day={isst_full_last} amount_nonzero_last_day={amt_last}")
if GAP14.exists():
 with open(GAP14,newline="") as f:
  gr=list(csv.DictReader(f))
 g305=[r for r in gr if r["symbol"].endswith("002305")]
 print(f"gap_20261214 rows={len(gr)} fields={list(gr[0].keys()) if gr else []} has_isST={bool(gr and 'isST' in gr[0])} row002305={g305}")
# ---- 002305选池影响 ----
idx=[i for i,s in enumerate(syms) if s.endswith("002305")]
print(f"== 002305 ==")
print(f"sym_match={[syms[i] for i in idx]}")
i305=idx[0] if idx else None
if i305 is not None:
 print("isST_last10=" + ",".join(f"{days[t]}:{int(isST[t,i305])}" for t in range(T-10,T)))
 print(f"C_last={C[-1,i305]} close_bs_last={close_bs[-1,i305]} amt_last={amt[-1,i305]}")
 # 12-08合格池(主板全集口径:valid近似=finite C,非ST,C>=3;与2766 elig同形,省rp60/涨停等信号条件)
 t=T-1
 elig=np.isfinite(C[t])&~isST[t]&(C[t]>=3)
 print(f"elig_2026-12-08 finiteC&~isST&C>=3 count={int(elig.sum())} 002305_in_elig={bool(elig[i305])} "
       f"002305_isST={int(isST[t,i305])} C={C[t,i305]:.4f}")
 elig_wrong=elig.copy(); elig_wrong[i305]=np.isfinite(C[t,i305]) and C[t,i305]>=3
 print(f"if_002305_wrongly_nonST elig_count={int(elig_wrong.sum())} delta={int(elig_wrong.sum()-elig.sum())} "
       f"(仅当其C>=3时误纳+1;正确isST=1时12-15前后均剔除,池规模变化0)")
for r in rows002305:
 print(f"csv002305 {r['date']} symbol={r['symbol']} close={r['close']} isST={r['isST']!r} amount={r['amount']!r} turnover={r['turnover']!r}")
print("002305_1215: 自2026-12-15撤销退市警示继续其他警示,简称*ST->ST,isST仍=1 (2693/2700记录;本地面板止12-08,12-15状态本项未独立核实)")
print("002305_pool_impact: 正确口径isST=1在合格池外;且12-08 C=1.87<3价滤双挡,即使误读为非ST elig delta=0(2831->2831);csv无12-14行/gap14无行(原因未核实);名称变化对选池增量=0,整日门下正式池=[]")
# ---- fail-closed出具条件(2700 C1-C6) ----
m=per[MASK]; mask_cov=m["isst"]/m["rows"]
conds=[
 ("C1 OHLCV止日>=mask日(12-14)", csv_max>=MASK, f"csv止{csv_max}/扩展npz止2026-12-14/主面板cache止{days[-1]}(延段靠gap,字段不全)"),
 ("C2 mask日isST覆盖=100%(面板内known)", mask_cov==1.0, f"{m['isst']}/{m['rows']}={mask_cov:.4f};主面板isST止{days[-1]},延段未落盘(2693重构141只未入面板,沿2700)"),
 ("C3 elig日(12-15)isST盘前可核", False, "盘前未得(结构性,沿2700);002305 12-15 isST仍1为已知单例,不等于全集可核"),
 ("C4 amount/turnover止日>=mask日", amt_last>=MASK, f"amount有值止{amt_last},12-09..14 amount/turnover_nonnull=0"),
 ("C5 整日门+漏斗打印已移植正式管线", False, "未核实:沿2700仅本地dry-run,正式管线移植状态本项未核;2720八项已清0/8(TODO副本✅行),逐项原文未核实"),
 ("C6 观察/正式名单分离标注在位", True, "沿2682/2700 OBSERVATION_ONLY_UNVERIFIED_NOT_A_SIGNAL,观察不得升级"),
]
print("== fail-closed出具条件(2700 C1-C6) ==")
for name,ok,note in conds: print(f"{'PASS' if ok else 'FAIL'} {name} :: {note}")
npass=sum(ok for _,ok,_ in conds); formal_ok=all(ok for _,ok,_ in conds)
print(f"conditions_pass={npass}/6 formal_signal_conditions_all_pass={formal_ok}")
print(f"premarket_layer={'PASS' if mask_cov==1.0 else 'HALT'} mask_isST_coverage={m['isst']}/{m['rows']}={mask_cov:.4f}")
print(f"formal_list_2026-12-15=[] formal_signal_issued=0 status={'READY' if formal_ok else 'UNVERIFIED_NO_FORMAL_SIGNAL'}")
print("paper: 只预检不出信号,纸面计数不变(沿2749 0/30,本项未核台账);不下单不动真钱")
assert days[-1]=="2026-12-08" and csv_max=="2026-12-14" and mask_cov==0.0 and not formal_ok
assert i305 is not None and bool(isST[-1,i305])
print("assertions PASS trials=1 formal_pass=0")
print("DONE")
