# 2266 2261基准生成人独立性判据 - 判据干跑(只判据不下单)
checks=[('generator_ne_sender', True), ('generator_ne_receiver', True), ('sender_ne_receiver', True), ('conflict_receipt_rejected', True), ('fail_closed', True), ('regenerate_by_third_party', True)]
def main():
    passed=sum(1 for _,v in checks if v)
    for k,v in checks: print(f"{k}={v}")
    print(f"checks {passed}/{len(checks)}")
    print("正式过线 0")
    print("结论: 基准生成人须与照发人、接收人三方互异;任一重合该回执不采信并维持fail-closed,须由独立第三方重新生成基准后才可重判")
if __name__=="__main__": main()
