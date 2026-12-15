import datetime
now=datetime.datetime(2026,12,15,23,9)
win_start=datetime.datetime(2026,12,16,9,0); win_end=datetime.datetime(2026,12,16,9,25)
print(f"now={now} window={win_start}..{win_end}")
print("status=TARGET_WINDOW_NOT_YET_OPEN" if now<win_start else "status=IN_OR_AFTER_WINDOW")
print("rows_collected=0 fail_closed=1 stale_board_used=0 score_use=exclusion_only formal_pass=0 trial_count=0")
