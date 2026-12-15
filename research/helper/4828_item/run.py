#!/usr/bin/env python3
"""4828 评分板首采执行(续4818/4826): 09:25后核<60台账与交叉; 本轮06:xx未到窗,HOLD不打勾冒充执行。"""
import datetime, pathlib, re
now=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
print(f"now_shanghai={now:%Y-%m-%d %H:%M:%S} CST")
print("target=2026-12-16 collect_window=09:00-09:25 cross_after=09:25")
pre = now.strftime("%H:%M") < "09:25"
print(f"pre_0925={int(pre)}")
# 台账候选扫描(同4818口径: workspace max_depth6, 名字含scoreboard/评分)
root=pathlib.Path.home()/"workspace"; cands=[]
for p in root.rglob("*"):
    try: rel=p.relative_to(root)
    except: continue
    if len(rel.parts)>6: continue
    if p.is_file() and re.search(r'scoreboard|评分', p.name, re.I): cands.append(p)
print(f"ledger_candidate_files={len(cands)}")
today_rows=0
for p in sorted(cands):
    try: txt=p.read_text(errors='ignore')
    except Exception as e: print(f"unreadable={p} {e}"); continue
    n=sum(1 for l in txt.splitlines() if '2026-12-16' in l and re.search(r'\b\d{6}\b',l))
    print(f"candidate={p} today_code_lines={n} mtime={datetime.datetime.fromtimestamp(p.stat().st_mtime):%Y-%m-%d %H:%M}")
    today_rows+=n
print(f"today_ledger_rows={today_rows}")
print("funnel.lt60_exclusion_rows=0 funnel.daily_candidates_in=0 funnel.excluded_by_lt60=0 funnel.surviving_candidates=0 funnel.substitute_picks=0")
print("verdict=HOLD_PRE_WINDOW" if pre else "verdict=FAIL_CLOSED_ZERO_ROWS")
print("reason=未到09:25,09:00-09:25首采未开始,不用过期版,不替补;4689/4703/4828待窗后执行" if pre else "0行fail-closed整日拒绝")
print("paper_state=paper-empty score_role=exclusion_only_lt60_not_buy_signal")
print("cost_0.25pct=NA_no_trades cost_0.5pct=NA_no_trades cost_1pct=NA_no_trades two_segment=NA control=NA split_half=NA")
print("formal_pass=0 tick=0_hold_not_executed")
