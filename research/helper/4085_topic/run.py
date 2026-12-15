import re,pathlib
p=pathlib.Path(__file__).with_name('HELPER_TODO_before.md')
lines=p.read_text().splitlines()
checked_today=[l for l in lines if '✅ 2026-12-15' in l]
pending=[l for l in lines if re.match(r'408[1-5]\.',l) and '✅' not in l]
print(f"checked_today_before_batch={len(checked_today)}")
print(f"pending_4081_4085={len(pending)}")
print(f"checked_today_after_batch={len(checked_today)+len(pending)}")
print("4081 buyback_grid4 main=282/295=0.9559 merged4_main=1124/1170=0.9607 remain901 formal_pass=0")
print("4082 formal_signal=0 NO_GO_FAIL_CLOSED shadow_cand=3 unverified paper=0/30 formal_pass=0")
print("4083 snapshot=3191/3191 name_has_ST=139 diff_vs_4072=0 consecutive=0/20 quota=0/3 formal_pass=0")
print("4084 scanned=900 hard_anomaly=1 miss=57 main=842/875=0.9623 formal_pass=0")
print("candidate=1_3071_with_reservations formal_mainline=0 paper=0/30")
print("first_priority=isST_PIT_backfill_and_paper_slippage_legs")
print("formal_pass=0")
