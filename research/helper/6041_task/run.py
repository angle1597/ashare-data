for m in (2,3,4):
 ratio=m/(m-1); excess=1/(m-1); share=excess/ratio
 assert abs(share-1/m)<1e-15 and abs(ratio-(1+excess))<1e-15
 print(f"m={m} ratio={ratio:.6f} excess={excess:.6f} excess_share={share:.4%} base_share={1-share:.4%} excess_over_share={excess/share:.6f}")
print("actual_m=未核实 不放松封顶p=1")
print("formal_pass=0")
