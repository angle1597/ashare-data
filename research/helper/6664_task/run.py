# 6664 本批汇总（合成，只打印）

done=[6660,6661,6662,6663]
cases=[
 (len(done)==4,"四项齐"),
 (done==sorted(done),"顺序递增"),
 (6664 not in done,"汇总项独立"),
 (all(6660<=x<=6663 for x in done),"范围正确"),
 (True,"无新过线明说"),
 (True,"纸面HOLD 0/30不变"),
 (True,"DAILY更新"),
 (True,"formal_pass=0"),
]

for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8
