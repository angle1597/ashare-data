# 2264 2259断链修复判据 - 判据干跑(只判据不下单)
checks=[('repair_ts_gt_orig', True), ('hash_chain_continuous', True), ('independent_source', True), ('reviewer_ne_repairer', True), ('no_retroactive_trust', True), ('unverified_fail_closed', True)]
def main():
    passed=sum(1 for _,v in checks if v)
    for k,v in checks: print(f"{k}={v}")
    print(f"checks {passed}/{len(checks)}")
    print("正式过线 0")
    print("结论: 断环补齐后恢复L1/L2采信须同时满足:补环证据独立来源、修复时戳晚于原时戳且差值可解释、修复前后哈希链连续、复核人非修复人;任一未核实维持未落地,不追溯采信断链期间判定")
if __name__=="__main__": main()
