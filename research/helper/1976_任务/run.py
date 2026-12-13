#!/usr/bin/env python3
"""1976: identity check of the two be_crit formulas (1966/1971 vs 1961 feas).
Self-contained transcription of published numbers; no engine rerun.
1966式: be=6/(1+U*AM/(100*amax)); 1961 feas式: be=6/(1+AM/amax).
"""
U, S, amax = 83, 480, 18.846
AM_LO, AM_HI = 0.6250, 0.6380          # published AM interval (1961/1966/1971)
AM_LO_PRECISE = 0.624991               # precise endpoint (1971)
be = S / U                             # 5.7831
checks = []

def chk(name, cond):
    checks.append((name, bool(cond)))
    print(f"{'PASS' if cond else 'FAIL'} {name}")

def be_1966(AM): return 6 / (1 + U * AM / (100 * amax))
def be_1961(AM): return 6 / (1 + AM / amax)

b66, b61 = be_1966(AM_LO), be_1961(AM_LO)
print(f"be=S/U={be:.6f}  U/100={U/100:.4f}")
print(f"1966式 be_crit(AM_lo)={b66:.6f} -> {b66:.4f}  margin {(b66/be-1)*100:+.4f}%  S_equiv={b66*U:.4f}")
print(f"1961式 be_crit(AM_lo)={b61:.6f} -> {b61:.4f}  margin {(b61/be-1)*100:+.4f}%  S_equiv={b61*U:.4f}")
print(f"diff={b66-b61:.6f} -> {b66-b61:.4f}  rel_to_1961式={(b66-b61)/b61*100:.4f}%")
print(f"AM_hi: 1966式={be_1966(AM_HI):.4f} 1961式={be_1961(AM_HI):.4f} diff={be_1966(AM_HI)-be_1961(AM_HI):.4f}")

# identity: with x=AM/amax, diff = 6*(1-U/100)*x/((1+(U/100)x)(1+x))
x = AM_LO / amax
diff_id = 6 * (1 - U / 100) * x / ((1 + (U / 100) * x) * (1 + x))
print(f"x=AM/amax={x:.6f}  identity diff={diff_id:.6f}")

# implied |r| at baseline be under each normalization
c = 1 / U - 6 / S                       # 1966 coefficient
r66 = AM_LO / (100 * abs(c))            # 1966: |r|=AM/(100|c|)
r61 = AM_LO / (6 / be - 1)              # 1961 feas: |r|=AM/(6/be-1)
print(f"c=1/U-6/S={c:.6f}  6/be-1={6/be-1:.6f}  |c|=(6/be-1)/U={(6/be-1)/U:.6f}")
print(f"implied|r| baseline: 1966式={r66:.4f}pp 1961式={r61:.4f}pp ratio={r66/r61:.6f}")
print(f"1961变空边距复核 AM_lo_precise/(6/be-1)={AM_LO_PRECISE/(6/be-1):.4f} (1961 published 16.6664)")

# equivalent rescalings that make the two formulas coincide
print(f"等价重标: 1961式=1966式若 AM'={AM_LO/(U/100):.4f} 或 amax'={amax*(U/100):.4f} 或 U'=100")
print(f"          1966式=1961式若 AM'={AM_LO*(U/100):.4f} 或 amax'={amax/(U/100):.4f}")
print(f"夹逼 (5.7952,5.8410] 边距 ({(5.7952/be-1)*100:+.4f}%,{(5.8410/be-1)*100:+.4f}%]")

chk("1966式=5.8393", round(b66, 4) == 5.8393)
chk("1961式=5.8074", round(b61, 4) == 5.8074)
chk("diff=0.0319", round(b66 - b61, 4) == 0.0319)
chk("恒等式差与直接差一致", abs(diff_id - (b66 - b61)) < 1e-12)
chk("U/100=0.83精确", U / 100 == 0.83)
chk("|c|=(6/be-1)/U", abs(abs(c) - (6 / be - 1) / U) < 1e-15)
chk("隐含|r|比=0.83", abs(r66 / r61 - 0.83) < 1e-12)
chk("1966隐含|r|=13.8333", round(r66, 4) == 13.8333)
chk("1961隐含|r|=16.6667", round(r61, 4) == 16.6667)
chk("1961变空边距16.6664复现", round(AM_LO_PRECISE / (6 / be - 1), 4) == 16.6664)
chk("两式都在夹逼(5.7952,5.8410]内", 5.7952 < b61 < b66 <= 5.8410)
chk("AM_hi两式5.8360/5.8035", round(be_1966(AM_HI), 4) == 5.8360 and round(be_1961(AM_HI), 4) == 5.8035)
chk("重标AM'=0.7530使两式相等", abs(6 / (1 + U * (AM_LO / 0.83) / (100 * amax)) - b61) < 1e-12)
chk("边距1966式+0.9707%/1961式+0.4197%", round((b66 / be - 1) * 100, 4) == 0.9707
    and round((b61 / be - 1) * 100, 4) == 0.4197)

n = sum(ok for _, ok in checks)
print(f"checks {n}/{len(checks)}")
assert n == len(checks)
