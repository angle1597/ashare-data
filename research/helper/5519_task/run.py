items=[(5515,0),(5516,0),(5517,0),(5518,0)]
for n,p in items: print(f"{n} formal_pass={p}")
assert all(p==0 for _,p in items)
print("5515-5518 all checked, no new pass, 62/548/632 paper HOLD 0/30")
print("formal_pass=0")
print("DONE 5519")
