# adjusted p = min(1, m*p_raw); reported capped value 1.0000 only implies m*p_raw>=1
for m in (1,3):
    print(f"m={m} capped_p=1.0000 implies p_raw>={1/m:.6f}; exact p_raw unverified")
print("capped reading cannot distinguish p_raw just above threshold from p_raw=1")
print("do not relax threshold from capped value alone")
print("formal_pass=0")
