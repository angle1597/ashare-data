import subprocess
print(subprocess.run(['bash','-c',"find ~/workspace -maxdepth 4 -type f -newermt '2026-12-17 00:00' \\( -iname '*score*' -o -iname '*评分*' \\) | grep -v self_improvement"],capture_output=True,text=True).stdout or 'no_today_scoreboard_file')
print('latest_known=2026-12-16 rows=42 lt60_mainboard=26 verdict=HOLD_old_version_disabled')
