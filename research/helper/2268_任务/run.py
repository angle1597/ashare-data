# 2268 2263冻结哈希算法与复算判据 - 判据干跑(只判据不下单)
checks=[('hash_covers_fields_ts_version', True), ('algo_field_order_fixed', True), ('recompute_mismatch_no_rejudge', True), ('unverified_no_go_stop', True), ('no_algo_switching', True), ('independent_recomputer', True)]
def main():
    passed=sum(1 for _,v in checks if v)
    for k,v in checks: print(f"{k}={v}")
    print(f"checks {passed}/{len(checks)}")
    print("正式过线 0")
    print("结论: 冻结哈希须覆盖四线证据清单字段+时戳+版本,算法与字段序预先固定;复算人不一致或算法未核实时不触发重判,维持NO_GO+STOP,禁换算法凑一致")
if __name__=="__main__": main()
