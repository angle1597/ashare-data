# 2853 G3台账定版方案（2026-12-14，DRYRUN不入正式台账）

## 结论一句
**合并writer（2847的26字段+G2收紧校验 × 2848的去重+表头守卫）临时目录干跑八场景全过：不存在/空文件建26字段v2表头+双轨BLOCKED DRYRUN行、同日重跑exit=3拒绝不变、次日追加、旧19列兼容读补空升v2（前19不变）、flag-only STRONG exit=5拒绝；建议正式路径`research/helper/paper_ledger.csv`仅为建议未定版，本轮不建不写正式台账，formal_pass=0、纸面0/30。**

## 建议正式路径与表头v2定版理由（建议，未定版）
- 建议路径：`research/helper/paper_ledger.csv`。理由：HELPER产物统一在`research/helper/`下（只新增不改已有文件纪律）、单文件双轨（track列区分COLD62/W4_MID，避免双文件对账漂移）、文件名直白可被每日命令固定引用。**声明：建议未定版**——正式启用前须由主线确认路径、且当日先跑验收（0/6才写BLOCKED行，验收全PASS停写），本轮DRYRUN行永不入正式台账。
- 表头v2定版：26字段=2826原19同序零改动+尾追加7个`strong_evidence_*`（2838）。理由：①前19不变使旧19列行可兼容读补空、旧工具按列名读不受影响；②强证据（2833线：30笔净均≥0.0150或胜≥20、50笔≥0.0116或胜≥32，sd=0.05假设）与里程碑行同表同行可核对，不另建旁表防对账错位；③新7全空合法（BLOCKED/SETTLED行），不强迫填假数；④flag必须有数值实证（G2收紧），杜绝flag-only STRONG。STRONG只记录、不等于过线。

## 合并命令原文（一版，DRYRUN干跑版，run.py原样执行验证exit=0）
用法：`python3 - "$LEDGER" 2026-12-15` 后接 heredoc（`$LEDGER`干跑时指临时副本；正式定版后换确认路径、note的`DRYRUN_2853_not_in_formal_ledger_no_signal`换`formal_blocked_<日期>_no_signal`并同步去掉DRYRUN断言、acceptance填当日实测且仅0/6可用）。
```bash
python3 - "$LEDGER" 2026-12-15 <<'PYEOF'
import csv, os, sys
from datetime import datetime
F19 = ['row_type', 'track', 'date', 'signal_date', 'entry_date', 'exit_date', 'code', 'settled_n', 'nav_025', 'nav_05', 'nav_10', 'net_mean_05', 'win_rate', 'max_dd', 'verdict', 'blocked_reason', 'acceptance_items_pass', 'criteria_version', 'note']
NEW7 = ['strong_evidence_n', 'strong_evidence_net_mean', 'strong_evidence_net_mean_line', 'strong_evidence_wins', 'strong_evidence_wins_line', 'strong_evidence_sd_assumption', 'strong_evidence_flag']
F = F19 + NEW7  # 表头v2: 前19同序零改动 + 尾追加7
STRONG = {30: (0.0150, 20), 50: (0.0116, 32)}  # 2833线 sd=0.05假设, 只记录不改判据
ledger, date = sys.argv[1], sys.argv[2]
acc = sys.argv[3] if len(sys.argv) > 3 else '0/6'
datetime.strptime(date, '%Y-%m-%d')
assert acc == '0/6', 'acceptance非0/6不得照抄BLOCKED行, 停'
def validate(rows):  # 2847 G2收紧: flag-only STRONG/NOT_STRONG拒绝
    errs = []
    for i, r in enumerate(rows):
        if None in r or r.get(None): errs.append(f'row{i} extra_cols'); continue
        v = {k: (r.get(k) or '') for k in NEW7}
        if all(x == '' for x in v.values()): continue
        if r.get('row_type') != 'MILESTONE':
            errs.append(f'row{i} strong fields only on MILESTONE'); continue
        try:
            n = int(v['strong_evidence_n']) if v['strong_evidence_n'] else None
            nm = float(v['strong_evidence_net_mean']) if v['strong_evidence_net_mean'] else None
            nml = float(v['strong_evidence_net_mean_line']) if v['strong_evidence_net_mean_line'] else None
            w = int(v['strong_evidence_wins']) if v['strong_evidence_wins'] else None
            wl = int(v['strong_evidence_wins_line']) if v['strong_evidence_wins_line'] else None
            sd = float(v['strong_evidence_sd_assumption']) if v['strong_evidence_sd_assumption'] else None
        except ValueError:
            errs.append(f'row{i} strong field not numeric'); continue
        flag = v['strong_evidence_flag']
        if flag not in ('', 'STRONG', 'NOT_STRONG', 'NA'): errs.append(f'row{i} bad flag')
        if n is not None and str(n) != str(r.get('settled_n')): errs.append(f'row{i} n!=settled_n')
        if flag in ('STRONG', 'NOT_STRONG'):
            if n not in STRONG: errs.append(f'row{i} flag={flag} requires n in 30/50 (G2)')
            else:
                hit = (nm is not None and nm >= STRONG[n][0]) or (w is not None and w >= STRONG[n][1])
                if flag == 'STRONG' and not hit: errs.append(f'row{i} flag=STRONG without hitting value (G2)')
                if flag == 'NOT_STRONG' and (nm is None or w is None): errs.append(f'row{i} flag=NOT_STRONG requires both values (G2)')
                if flag == 'NOT_STRONG' and hit: errs.append(f'row{i} flag inconsistent vs 2833')
        if n in STRONG:
            if nml is not None and abs(nml - STRONG[n][0]) > 1e-12: errs.append(f'row{i} net_mean_line mismatch')
            if wl is not None and wl != STRONG[n][1]: errs.append(f'row{i} wins_line mismatch')
            if sd is not None and abs(sd - 0.05) > 1e-12: errs.append(f'row{i} sd!=0.05')
            if w is not None and not (0 <= w <= n): errs.append(f'row{i} wins out of range')
        elif n is not None and flag not in ('', 'NA'): errs.append(f'row{i} n not 30/50 flag must NA/empty')
    return errs
rows = []
for track, ver in [('COLD62', '2821-v1'), ('W4_MID', '2743-v1.1')]:
    r = dict.fromkeys(F, '')
    r.update(row_type='BLOCKED', track=track, date=date, settled_n='0', verdict='BLOCKED',
             blocked_reason='isST_missing_acceptance_0of6_fail_closed',
             acceptance_items_pass=acc, criteria_version=ver,
             note='DRYRUN_2853_not_in_formal_ledger_no_signal')
    rows.append(r)
assert all(len(r) == 26 and r['code'] == '' and r['verdict'] == 'BLOCKED' and 'DRYRUN' in r['note'] for r in rows)
need_header = not os.path.exists(ledger) or os.path.getsize(ledger) == 0
existing, legacy19 = [], False
if not need_header:  # 表头守卫(2848): v2放行; 旧19列兼容读补空并一次性升v2; 其余拒绝
    with open(ledger, newline='', encoding='utf-8') as f:
        rd = csv.DictReader(f)
        if rd.fieldnames == F19: legacy19 = True
        elif rd.fieldnames != F:
            print(f'REJECT_HEADER_MISMATCH fieldnames={rd.fieldnames}'); sys.exit(2)
        existing = [{k: (r.get(k) or '') for k in F} | ({None: r[None]} if r.get(None) else {}) for r in rd]
errs = validate(existing + rows)
if errs:
    print(f'REJECT_VALIDATION errors={errs}'); sys.exit(5)
by, dup = {}, []  # 去重守卫(2848): 键=(BLOCKED,track,date)
for r in existing:
    if r['row_type'] == 'BLOCKED':
        k = (r['track'], r['date'])
        if k in by: dup.append(k)
        by[k] = r
if dup:
    print(f'REJECT_EXISTING_DUPLICATES keys={dup} 先人工核'); sys.exit(4)
present = [r for r in rows if (r['track'], r['date']) in by]
if len(present) == 2:
    print(f'REJECT_DUPLICATE date={date} 双轨已存在'); sys.exit(3)
if len(present) == 1:
    p = present[0]; old = by[(p['track'], p['date'])]
    if any(old[k] != p[k] for k in F):
        print(f"REJECT_PARTIAL_MISMATCH track={p['track']} date={date} 先人工核"); sys.exit(4)
    rows = [r for r in rows if r is not p]
    print(f"FILL_MISSING_ONLY present={p['track']} date={date}")
if need_header or legacy19:  # 建v2表头 / 旧19行补7空后整体重写为v2(前19不变)
    with open(ledger, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=F); w.writeheader(); w.writerows(existing); w.writerows(rows)
else:
    with open(ledger, 'a', newline='', encoding='utf-8') as f:
        csv.DictWriter(f, fieldnames=F).writerows(rows)
print(f'WROTE rows={len(rows)} header_created={int(need_header)} legacy19_upgraded={int(legacy19)} date={date}')
PYEOF
# exit码: 0=已写/补齐 2=表头不符 3=当日双轨已存 4=半成品不一致/已存重复 5=校验拒绝(含flag-only STRONG)
```

## 干跑结果表（output.txt实测，临时目录跑完即删，全部DRYRUN）
| 场景 | exit | 结果 |
|---|---|---|
| A LEDGER不存在 | 0 | `WROTE rows=2 header_created=1`，26字段表头==F26，双轨COLD62/2821-v1+W4_MID/2743-v1.1各26列、新7全空、note含DRYRUN |
| B 同日重跑 | 3 | `REJECT_DUPLICATE`，行数仍2、字节不变 |
| C 次日2026-12-16 | 0 | 追加双轨共4行，日期[15,15,16,16] |
| D 旧19表头+2旧行 | 0 | `legacy19_upgraded=1`：补7空升v2表头，旧行前19逐字不变、新7全空，追加后共4行各26列 |
| D2 v2表头下19列短行 | 0 | 兼容读补空、逐字段一致只补缺轨`FILL_MISSING_ONLY`，共2行 |
| E flag-only STRONG已存 | 5 | `REJECT_VALIDATION flag=STRONG requires n in 30/50 (G2)`，字节不变 |
| F 完整STRONG已存（n=30净均0.0160≥0.0150） | 0 | 校验过，正常追加双轨共3行 |
| G 表头不符 / H 空文件 | 2 / 0 | G拒绝不变；H建26表头+2行 |
| 汇总 | — | `errors=[] ALL_CHECKS_PASS formal_pass=0 paper=0/30 signals_emitted=0 formal_ledger_written=0 dryrun_only=1` |

## 纪律/未核实
只写本地`~/workspace/helper2851_2855/2853_台账定版方案/`三件，未推仓库、未改HELPER_TODO、未建/未写正式台账；DRYRUN/SAMPLE行仅验格式；纸面only、不动真钱不下单；正式路径与表头定版、2026-12-15当日验收状态均未核实，须主线确认后才启用；累计试验精确数未核实。
复跑：`cd ~/workspace/helper2851_2855/2853_台账定版方案 && python3 run.py > output.txt 2>&1`
