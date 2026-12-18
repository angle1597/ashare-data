# 6622 冲突合并统计登记表与统计行对账合成校验 合成校验(只打印,不接真源/不改真账/不跑收益)

def recon(reg,rows): return "VALID" if set(reg)==set(rows) and len(reg)==len(set(reg)) and len(rows)==len(set(rows)) else "INVALID"
k1=("2026-12-18",2,1); k2=("2026-12-21",1,0)
cases=[
 ("全一致VALID", recon([k1,k2],[k2,k1])=="VALID"),
 ("登记单边多出INVALID", recon([k1,k2],[k1])=="INVALID"),
 ("统计行单边多出INVALID", recon([k1],[k1,k2])=="INVALID"),
 ("登记重复INVALID", recon([k1,k1],[k1])=="INVALID"),
 ("统计行重复INVALID", recon([k1],[k1,k1])=="INVALID"),
 ("键值改数INVALID", recon([k1],[("2026-12-18",3,1)])=="INVALID"),
 ("双空VALID", recon([],[])=="VALID"),
 ("valid_n键参与对账", recon([k1],[("2026-12-18",2,2)])=="INVALID"),
]

for name,passed in cases: print(f"{name}: {'PASS' if passed else 'FAIL'}")
n=sum(p for _,p in cases); print(f"{n}/{len(cases)}")
assert n==len(cases)
print("6622|checked|统计登记与统计行逐键对账合成8/8任一单边多出INVALID只打印不跑收益|formal_pass=0")
