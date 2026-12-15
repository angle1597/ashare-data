#!/usr/bin/env python3
"""4583 公告催化窄门复核(续4573): 只读核查有无新已分类样本+10日窗成熟度, 无则HOLD不造数.
既有预注册窄门: 46号 ctrl_change/earn_up 两格 + 422号催化x低位首板, 均已测0/5.
不新增扫参, trial_count=0 (本轮未测新格)."""
import glob, importlib.util, json, os
import numpy as np

ANN = '/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann'
WORK = '/home/hatch/workspace/18w-work'
for p in [f'{WORK}/46_ann_narrow_prereg.md', f'{WORK}/422_anncatalyst_lowfirst_prereg.md']:
    print(f'prereg {os.path.basename(p)} exists={os.path.exists(p)} bytes={os.path.getsize(p) if os.path.exists(p) else 0}')
cls = sorted(glob.glob(f'{ANN}/classified/ann_classified_*.parquet'))
print(f'classified_files={len(cls)} max_month={os.path.basename(cls[-1]) if cls else "NONE"}')
dec = '/home/hatch/workspace/.crawl-tmp/run/ann/data/ann_202612.parquet'
print(f'dec_raw_exists={os.path.exists(dec)} bytes={os.path.getsize(dec) if os.path.exists(dec) else 0} classified_dec={os.path.exists(f"{ANN}/classified/ann_classified_202612.parquet")}')
print(f'pyarrow_available={importlib.util.find_spec("pyarrow") is not None}')
for name, p in [('cache', f'{WORK}/data/cache_full5_v2.npz'), ('bs_isST', f'{WORK}/bs_aligned_v2.npz')]:
    d = np.load(p); days = [str(x) for x in d['days']]
    print(f'{name} days={days[0]}..{days[-1]} n_days={len(days)} syms={len(d["syms"])}')
# 既有结果(已测样本止2026-11-30, 非新样本)
r46 = json.load(open(f'{WORK}/46_ann_narrow.json'))
for g in ['ctrl_change', 'earn_up']:
    s = r46[g]['summary']
    print(f'prior46 {g} terminal_median={s["terminal_median"]} p10={s["terminal_p10"]} seg21_23={s["segments"]["21-23"]["median"]} seg24_26={s["segments"]["24-26"]["median"]}')
r422 = json.load(open(f'{WORK}/422_anncatalyst_lowfirst.json'))
a = r422['grids']['A_hold5']
print(f'prior422 A_hold5 median={a["basket"]["median"]} hit10_50pct={a["event"]["hit10_50pct"]} pass_count={a["pass_count"]}/5')
maxm=os.path.basename(cls[-1]) if cls else 'NONE'
new = 1 if maxm>'ann_classified_202611.parquet' else 0
print(f'new_classified_sample={new} max_month={maxm} reason={"none_beyond_202611_dec_raw_unclassified" if not new else "new_month_requires_original_narrow_gate_test"}')
print(f'trial_count=0 verdict={"HOLD" if not new else "NEEDS_TEST"} formal_pass=0')
