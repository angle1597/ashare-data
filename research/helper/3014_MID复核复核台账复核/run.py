# 复核脚本：打印本项结论行（依据HELPER_TODO已打勾行，见report.md）
print("3014 MID复核复核台账一致性复核")
print("MID复核复核台账一致性复核冲突0、复活BLOCKED，只核对不救活，formal_pass=0。")
for k,v in [('对照', '3009入账结论 vs 3004复核结论'), ('冲突', '0（两行结论均为冲突0）'), ('复活状态', 'BLOCKED'), ('动作', '只核对，不救活')]:
    print(f"{k}={v}")
print("formal_pass=0")
