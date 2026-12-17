rows=[("62",0,30,"isST/amount/turnover gap 2026-12-09..16未解"),("548",0,30,"fin_bs最新2026-11-02无新鲜披露"),("632",0,30,"同上数据缺口")]
for n,legs,need,cond in rows:
 print(f"D5973 PAPER {n} legs={legs}/{need} HOLD condition_unmet={cond} backfill=False")
assert all(l==0 for _,l,_,_ in rows)
print("D5973 VERDICT three paper ledgers still 0/30 each, no HOLD release condition met, no backfill; formal_pass=0")
print("DONE 5973")
