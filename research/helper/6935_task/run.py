# Recorded snapshot of PAT list-runs at 2026-12-18 23:30 Asia/Shanghai (status=200,total_count=49).
runs=[("crawl-auction","2026-12-18T15:14:50Z","completed","failure"),("crawl-zt","2026-12-18T14:30:04Z","completed","success"),("auction-0930","2026-12-18T06:53:06Z","completed","success"),("crawl-auction","2026-12-18T06:52:18Z","completed","success"),("crawl-ann","2026-12-17T16:59:26Z","completed","success")]
for r in runs: print(*r)
print("fetch_daily_in_latest5=",any(r[0]=="fetch-daily" for r in runs))
print("conclusion=delay_recorded_not_failure_no_manual_trigger_6712_6725_not_checked")
