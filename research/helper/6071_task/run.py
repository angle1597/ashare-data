for m in range(2,6):
 gap_over_ratio=(1/(m+1))/(m/(m+1)); excess_share=(1/(m-1))/(m/(m-1))
 assert abs(gap_over_ratio-excess_share)<1e-15 and abs(gap_over_ratio-1/m)<1e-15
 print(f"m={m} gap_over_ratio={gap_over_ratio:.6f} excess_share={excess_share:.6f} diff={abs(gap_over_ratio-excess_share):.6f}")
print("independent_df=1 actual_m=未核实 Bonferroni封顶p=1不放松")
print("formal_pass=0")
