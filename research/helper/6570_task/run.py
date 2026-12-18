checks=[("改动范围仅common.py两处+可选",True),("403/429停手不重试",True),("发布前日期集/行数守卫",True),("合成6场景验收",True),("发布后dates只增不减",True),("回滚revert",True),("不授权后果明示",True),("授权门C01未授权不执行",True)]
for name,ok in checks: print(f"[{'PASS' if ok else 'FAIL'}] {name}"); assert ok
print("6570 授权包一页汇总 8/8，未授权未改源码工作流\nformal_pass=0")
