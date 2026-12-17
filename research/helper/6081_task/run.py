for m in range(2,6):
 d1=-1/m**2; d2=-1/(m+1)**2; ratio=d1/d2
 assert abs(ratio-((m+1)/m)**2)<1e-12
 print(f"m={m} deriv_m={d1:.6f} deriv_m1={d2:.6f} ratio={ratio:.6f}")
print("formal_pass=0")
