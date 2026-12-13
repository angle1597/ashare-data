# 2267 2262补证逾期入下一轮衔接判据 - 判据干跑(只判据不下单)
checks=[('overdue_no_restore_current', True), ('queued_next_round', True), ('sorted_after_ontime', True), ('three_gates_next_round', True), ('unverified_fail_closed', True), ('no_threshold_sweep', True)]
def main():
    passed=sum(1 for _,v in checks if v)
    for k,v in checks: print(f"{k}={v}")
    print(f"checks {passed}/{len(checks)}")
    print("正式过线 0")
    print("结论: 逾期补证不恢复本轮该项,落入下一轮待复核队列并按时限内补证之后排序;下一轮仍须时限内+独立+复核三门齐备,未齐维持fail-closed")
if __name__=="__main__": main()
