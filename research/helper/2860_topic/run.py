#!/usr/bin/env python3
"""2860 DAILY_2026-12-14夜间十九更: 解析HELPER_TODO当日打勾数+本批汇总。

用法: python3 run.py [HELPER_TODO.md路径]  (缺省按仓库相对路径 research/HELPER_TODO.md)
"""
import pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent

def find_todo():
    if len(sys.argv) > 1:
        return pathlib.Path(sys.argv[1])
    for cand in [HERE / '..' / '..' / 'HELPER_TODO.md',
                 pathlib.Path.home() / 'workspace/goals/goal-4/hidden_files/helper-2247-1214/HELPER_TODO.md']:
        if cand.exists():
            return cand
    return None

def main():
    p = find_todo()
    checked_today = max_checked = None
    if p and p.exists():
        txt = p.read_text(encoding='utf-8')
        nums = [int(m.group(1)) for m in re.finditer(
            r'^(\d+)\..*✅ 2026-12-14', txt, re.M)]
        checked_today = len(set(nums))
        max_checked = max(nums) if nums else None
    lines = [
        f'INPUT todo={p} checked_2026-12-14={checked_today} max_checked={max_checked}',
        'BATCH 2856验收器移植版负例12/12拦截对照6/6真实0/6草案不替换; '
        '2857turnover单位守卫草案夹具15/15; 2858台账定版PASS9/BLOCKED6不启用; '
        '2859首行演练二版四情景全过; 2860本汇总',
        f'PROJECTION checked_incl_batch={checked_today + 5 if checked_today else "NA"} '
        '(实测+本批5, 投影非实测)',
        'VERDICT 正式过线0 fail-closed纸面0/30 明日第一优先=isST补数+当日验收实跑, '
        '仍0/6且定版确认后才写双轨BLOCKED首行',
        'formal_pass=0 paper=0/30 signals_emitted=0 trials=0_new',
    ]
    out = '\n'.join(lines) + '\n'
    (HERE / 'output.txt').write_text(out, encoding='utf-8')
    print(out, end='')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
