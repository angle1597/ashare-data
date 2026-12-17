# 6048 三候选脆弱性统一总表26: 并入6040-6042新数, 只汇总不新报过线
# 联合/删后/随机分位除632封顶p外沿用总表25未重跑, 写未核实; 纸面腿数实查账本(路径写死本机, 换机需改)
import csv, pathlib
print("548 6040 deriv=29165.9452 up=292.6595 down=290.6595 asymmetry=2.0000")
print("632 6041 excess_share_m2=50.0000% m3=33.3333% m4=25.0000% capped_p=1.0000 actual_m=unverified")
print("62 6042 err11_3to4=1.522353e-26 twelfth_share=98.8249% err12=1.788980e-28 err11_4to5=4.453668e-15 twelfth_share=89.4704% err12=4.689540e-16 ex_post_accounting")
print("joint/delete_after/random_percentile: carried_from_table25_not_rerun=unverified (except 632 capped p above)")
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
