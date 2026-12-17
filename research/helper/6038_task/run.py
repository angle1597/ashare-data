# 6038 三候选脆弱性统一总表25: 并入6030-6032新数, 只汇总不新报过线
# 联合/删后/随机分位除632封顶p外沿用总表24未重跑, 写未核实; 纸面腿数实查账本(同6033口径, 路径写死本机, 换机需改)
import csv, math, pathlib
from fractions import Fraction
lo,mid,hi=15.6852/4.2567,40.0906/8.3049,24.4054/4.0483
_t=[]
for a,b in [(lo,mid),(mid,hi)]:
 u=0.5*math.log(b/a); corr=(1-math.tanh(u)/u)/(u*u/3); _t.append(math.log(corr/(1-2*u*u/5)))
r=_t[1]/_t[0]; assert abs(r-0.458297)<1e-6
t6=400*0.01**6/(1+r)**7; t8=400*0.01**8/(1+r)**9
assert abs(t6-2.851922e-11)<1e-15 and abs(t6/t8-21266.3090)<1e-3
print(f"548 6030 r={r:.6f} sixth_pp={t6:.6e} eighth_pp={t8:.6e} sixth_over_eighth={t6/t8:.4f}")
for m in (2,3,4):
 assert Fraction(1,m*(m-1))/Fraction(1,m*m)==Fraction(m,m-1)
print("632 6031 ratio_m2=2.000000 ratio_m3=1.500000 ratio_m4=1.333333 capped_p=1.0000 actual_m=unverified")
print("62 6032 err9_3to4=1.140198e-22 tenth_share=98.8518% err10=1.309177e-24 err9_4to5=4.152533e-13 tenth_share=89.7081% err10=4.273759e-14 ex_post_accounting")
print("joint/delete_after/random_percentile: carried_from_table24_not_rerun=unverified (except 632 capped p above)")
BOOKS=[("62","/home/hatch/workspace/5611_task/paper_ledger.csv","计入纸面计数"),("548","/home/hatch/workspace/5631_task/paper_ledger_548.csv","counted_in_paper"),("632","/home/hatch/workspace/5631_task/paper_ledger_632.csv","counted_in_paper")]
for name,path,col in BOOKS:
 p=pathlib.Path(path)
 if not p.exists():
  print(f"{name} MISSING {path} paper=unverified/30 HOLD"); continue
 lines=sum(1 for _ in p.open(encoding="utf-8-sig",newline=""))
 rows=list(csv.DictReader(p.open(encoding="utf-8-sig",newline="")))
 counted=0
 for row in rows:
  try: counted+=int(float((row.get(col) or "0").strip() or 0))
  except ValueError: pass
 print(f"{name} lines={lines} data_rows={len(rows)} counted_legs={counted} paper={counted}/30 HOLD")
print("no new passing candidate; formal_pass=0")
