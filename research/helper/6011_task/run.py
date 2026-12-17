# 5991/5996/6001 are three readings of one quantity (6006): independent df=1, not 3.
for m in (1,3):
    print(f"m={m} bonferroni_alpha_0.05_over_m={0.05/m:.6f}")
print(f"threshold_ratio_m1_over_m3={(0.05/1)/(0.05/3):.6f}")
print("reported adjusted p capped at 1.0000 (prior); uncapped p unverified, do not relax")
print("family df correction does not remove the wider search multiplicity")
print("formal_pass=0")
