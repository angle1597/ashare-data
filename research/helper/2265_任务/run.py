# 2265 2260名单变更冻结判据 - 判据干跑(只判据不下单)
checks=[('freeze_0820', True), ('any_change_voids', True), ('rerun_full_check', True), ('change_log_required', True), ('unverified_no_go_stop', True), ('no_reuse_old_verdict', True)]
def main():
    passed=sum(1 for _,v in checks if v)
    for k,v in checks: print(f"{k}={v}")
    print(f"checks {passed}/{len(checks)}")
    print("正式过线 0")
    print("结论: 08:20冻结后名单任何增删使本轮冲突判定作废,须以新名单重跑全判定并留变更时戳/原因/批准人;变更未核实维持NO_GO+STOP,不得以增删后名单沿用旧判定")
if __name__=="__main__": main()
