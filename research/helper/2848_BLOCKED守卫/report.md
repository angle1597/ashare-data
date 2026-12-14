# 2848 BLOCKED行去重与表头守卫（2026-12-14晚，DRYRUN）

## 结论先行
**守卫版writer临时副本干跑六场景全过（errors=[]、复跑output逐字一致）：LEDGER不存在/空文件先建19字段表头再写双轨BLOCKED行、同日重跑exit=3拒绝且字节不变（修2844隐患1原版行数2→4）、次日可追加、仅一轨已存且逐字段一致时只补缺轨（不一致exit=4拒绝）、表头不符exit=2拒绝；未写正式台账、signals=0、formal_pass=0、纸面0/30。**

## 背景（2844两隐患，均为临时副本实测）
- 隐患1无去重：2839 CMD2原版重跑一次exit仍0、行数2→4。
- 隐患2无表头：LEDGER路径不存在时原版追加exit=0但建无表头文件。
- 本项守卫：去重键=(row_type=BLOCKED, track, date)；不存在/0字节先`writeheader`；已存文件先验表头与2826模板19字段逐字一致；另保留原版assert（code空/verdict=BLOCKED/note无SAMPLE）并加acceptance须0/6、日期格式守卫。已存重复键（如已被原版写重复）exit=4拒绝、先人工核，不自动清理。

## 场景D抉择与理由
选「一致才补缺轨」而非一律拒绝：单轨已存最常见成因是上次写入中断，逐字段一致证明已存行正是本命令拟写行，补缺轨是幂等补全、不产生新信息；一旦不一致（人工改过/口径漂移）即exit=4拒绝，fail-closed交人工核，不猜测半成品状态。

## 结果表（output.txt实测，全部DRYRUN临时副本）
| 场景 | exit | 结果 |
|---|---|---|
| A LEDGER不存在 | 0 | `WROTE rows=2 header_created=1`，表头19字段吻合，双轨COLD62/2821-v1＋W4_MID/2743-v1.1，行与2839候选行逐字一致 |
| B 同日重跑 | 3 | `REJECT_DUPLICATE`，数据行仍2、文件字节不变 |
| C 次日2026-12-16 | 0 | `WROTE rows=2 header_created=0`，共4行，日期[15,15,16,16] |
| D 仅COLD62已存（一致） | 0 | `FILL_MISSING_ONLY`＋`WROTE rows=1`，补齐双轨共2行 |
| D2 仅一轨已存（不一致） | 4 | `REJECT_PARTIAL_MISMATCH`，字节不变 |
| E 表头不符 | 2 | `REJECT_HEADER_MISMATCH`，字节不变 |
| F 空文件0字节 | 0 | `header_created=1`，表头吻合＋2行 |

## 守卫版命令原文（替代2839 CMD2；先跑CMD1当日验收、0/6才可用）
```bash
LEDGER=<明日确认的正式台账csv路径>  # 未核实,先确认
python3 - "$LEDGER" 2026-12-15 <<'PY'
import csv, os, sys
from datetime import datetime
F = ['row_type', 'track', 'date', 'signal_date', 'entry_date', 'exit_date', 'code', 'settled_n', 'nav_025', 'nav_05', 'nav_10', 'net_mean_05', 'win_rate', 'max_dd', 'verdict', 'blocked_reason', 'acceptance_items_pass', 'criteria_version', 'note']
ledger, date = sys.argv[1], sys.argv[2]
acc = sys.argv[3] if len(sys.argv) > 3 else '0/6'
datetime.strptime(date, '%Y-%m-%d')  # 日期格式守卫
assert acc == '0/6', 'acceptance非0/6不得照抄BLOCKED行, 停'
rows = []
for track, ver in [('COLD62', '2821-v1'), ('W4_MID', '2743-v1.1')]:
    r = dict.fromkeys(F, '')
    r.update(row_type='BLOCKED', track=track, date=date, settled_n='0', verdict='BLOCKED',
             blocked_reason='isST_missing_acceptance_0of6_fail_closed',
             acceptance_items_pass=acc, criteria_version=ver,
             note='formal_blocked_' + date.replace('-', '') + '_no_signal')
    rows.append(r)
assert all(r['code'] == '' and r['verdict'] == 'BLOCKED' and 'SAMPLE' not in r['note'] for r in rows)
need_header = not os.path.exists(ledger) or os.path.getsize(ledger) == 0
existing = []
if not need_header:  # 表头守卫: 已存文件表头必须与19字段逐字一致
    with open(ledger, newline='', encoding='utf-8') as f:
        rd = csv.DictReader(f)
        if rd.fieldnames != F:
            print(f'REJECT_HEADER_MISMATCH fieldnames={rd.fieldnames}'); sys.exit(2)
        existing = list(rd)
# 去重守卫: 以(row_type=BLOCKED, track, date)为键查当日双轨是否已存
by, dup = {}, []
for r in existing:
    if r['row_type'] == 'BLOCKED':
        k = (r['track'], r['date'])
        if k in by: dup.append(k)
        by[k] = r
if dup:
    print(f'REJECT_EXISTING_DUPLICATES keys={dup} 先人工核台账'); sys.exit(4)
present = [r for r in rows if (r['track'], r['date']) in by]
if len(present) == 2:
    print(f'REJECT_DUPLICATE date={date} 双轨BLOCKED行已存在, 不重复追加'); sys.exit(3)
if len(present) == 1:  # 半成品: 一致才补缺轨, 不一致拒绝
    p = present[0]; old = by[(p['track'], p['date'])]
    if any(old[k] != p[k] for k in F):
        print(f"REJECT_PARTIAL_MISMATCH track={p['track']} date={date} 已存行与拟写行不一致, 先人工核"); sys.exit(4)
    rows = [r for r in rows if r is not p]
    print(f"FILL_MISSING_ONLY present={p['track']} date={date}")
with open(ledger, 'w' if need_header else 'a', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=F)
    if need_header: w.writeheader()  # 表头守卫: 不存在/空文件先建表头
    w.writerows(rows)
print(f'WROTE rows={len(rows)} header_created={int(need_header)} date={date}')
PY
# exit码: 0=已写/补齐 2=表头不符 3=当日双轨已存(勿重跑) 4=半成品不一致/已存重复(人工核)
# 写后核对: tail -n 2 "$LEDGER"
```

## 纪律/未核实
DRYRUN标注：干跑产物只在TemporaryDirectory（退出即删、复跑后无残留），输出逐行DRYRUN前缀；formal_ledger_written=0、未推仓库未改HELPER_TODO、不动真钱不下单。正式台账路径、2026-12-15当日验收/补数状态未核实，须明日按2839顺序先验收后写；acceptance非0/6时守卫版assert拦截、不得照抄BLOCKED行。累计试验精确数未核实。
复跑：`cd ~/workspace/helper2846_2850/2848_BLOCKED守卫 && python3 run.py > output.txt 2>&1`
