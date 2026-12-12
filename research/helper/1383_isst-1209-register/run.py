#!/usr/bin/env python3
"""1383 isST 12-09补数入登记: 只登记不改规则, 不联网不爬取.
数据源(前置实测): 1380 output.txt 中 PKL21/CSV21 行
  (1380已逐行核本地 daily_bs 存量 daily_bs_head.pkl 与 csv.gz;
   本项不重读 pickle 本体, 只解析1380留档输出, 逐只校验后入1369登记表稿).
名单/字段: 1369 register.csv (eps1+W4 20, 最近isST@2026-12-08).
12-10/11缺口: 本地无源(1380), 转1376 B渠道时点计划, 只登记计划不执行爬取.
输出: 同目录 register.csv + 漏斗计数打印."""
import csv, os, re, sys
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser('~')
CANDIDATES = [
    f'{HOME}/workspace/goals/goal-4/hidden_files/helper-loop/1380_isst-channel-a-dryrun/output.txt',
    os.path.join(HERE, '..', '1380_isst-channel-a-dryrun', 'output.txt'),
    'research/helper/1380_isst-channel-a-dryrun/output.txt',
]
# 1369 register.csv 名单原样(代码,候选层,最近isST@2026-12-08)
REGISTER1369 = [
    ('sz001234','eps',0),('sh600127','W4',0),('sh600149','W4',0),('sh600396','W4',0),
    ('sh600682','W4',0),('sh600706','W4',0),('sh600719','W4',0),('sh601086','W4',0),
    ('sh603696','W4',0),('sh603755','W4',0),('sh603991','W4',0),('sh605011','W4',0),
    ('sz000759','W4',0),('sz001219','W4',0),('sz001230','W4',0),('sz002162','W4',0),
    ('sz002432','W4',0),('sz002623','W4',0),('sz003039','W4',0),
    ('sh600818','W4',1),('sh603825','W4',1),
]

src = next((p for p in CANDIDATES if os.path.exists(p)), None)
print('== 1383 isST 12-09补数入登记 (只登记不改规则) ==')
print(f'FUNNEL stage0_1369_register_rows={len(REGISTER1369)} eps={sum(1 for r in REGISTER1369 if r[1]=="eps")} W4={sum(1 for r in REGISTER1369 if r[1]=="W4")} last_isST_1={sum(1 for r in REGISTER1369 if r[2]==1)} last_isST_0={sum(1 for r in REGISTER1369 if r[2]==0)}')
if src is None:
    print('ERROR 1380 output.txt not found in candidates; 未核实, 停'); sys.exit(1)
print(f'SOURCE1380 {src} size={os.path.getsize(src)}')
text = open(src, encoding='utf-8').read()

# 解析1380 PKL21行: gap={'2026-12-09': 'x', '2026-12-10': 'NO_ROW', ...}
pkl = {}
for m in re.finditer(r"^PKL21 (\S+) (\S+) .*gap=\{'2026-12-09': '([^']+)', '2026-12-10': '([^']+)', '2026-12-11': '([^']+)'\}", text, re.M):
    pkl[m.group(2)] = (m.group(3), m.group(4), m.group(5))
# 解析1380 CSV21行最近非空isST作交叉核
csv_last = {}
for m in re.finditer(r"^CSV21 (\S+) (\S+) rows=\d+ last_nonblank_isST=\('([^']+)', '([^']+)'\)", text, re.M):
    csv_last[m.group(2)] = (m.group(3), m.group(4))
print(f'FUNNEL stage1_parsed1380 pkl21_rows={len(pkl)} csv21_rows={len(csv_last)}')

now = datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M %z')
rows, flips, eq1, eq0, gap1011 = [], [], [], [], 0
for code, layer, last in REGISTER1369:
    assert code in pkl, f'{code} missing in 1380 PKL21'
    v09, v10, v11 = pkl[code]
    assert v09 in ('0', '1'), f'{code} 12-09 value illegal: {v09}'
    # 交叉核: csv.gz最近非空(12-08)须与1369最近值一致
    assert csv_last.get(code) == ('2026-12-08', str(last)), f'{code} csv_last mismatch {csv_last.get(code)} vs {last}'
    if int(v09) != last: flips.append(code)
    (eq1 if v09 == '1' else eq0).append(code)
    gap1011 += (v10 == 'NO_ROW') + (v11 == 'NO_ROW')
    rows.append({
        '代码': code, '候选层': layer, '最近isST': f'{last}@2026-12-08',
        '补数值_2026-12-09': v09,
        '补数来源': 'A渠道本地daily_bs存量(daily_bs_head.pkl,1380逐行核)',
        '补数时间': now,
        '缺口_2026-12-10': v10, '缺口_2026-12-11': v11,
        'correction触发': '待定(12-10/11未补,12-09单日值不触发)',
        '处置': '12-09已登记;保持标记,占位日不计数,不提前剔除;12-10/11转B渠道计划',
    })
    print(f'REG1383 {layer} {code} last={last}@2026-12-08 isST_2026-12-09={v09} 12-10={v10} 12-11={v11} flip_vs_1208={int(v09)!=last}')

print(f'FUNNEL stage2_filled_1209={len(rows)}/21 eq1={len(eq1)}{eq1} eq0={len(eq0)} flips_vs_1208={len(flips)}{flips}')
print(f'FUNNEL stage3_gap_1210_1211_cells={gap1011}/42 (NO_ROW=本地无源,转B渠道)')
assert len(rows) == 21 and len(eq1) == 2 and len(eq0) == 19 and not flips and gap1011 == 42

out = os.path.join(HERE, 'register.csv')
with open(out, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(f'REGISTER_CSV {out} rows={len(rows)}')

print('== 12-10/11缺口转B渠道时点计划 (承1376, 只登记不执行) ==')
for t, act in [
    ('2026-12-14 08:30', 'B渠道(GitHub Actions爬虫增量)单次尝试补21只12-10/11 isST;先验产物含isST字段且口径与daily_bs一致,否则只登记不触发;403/429停源记录不绕过不重试'),
    ('2026-12-14 08:50', 'C渠道仅核嫌疑sh600818/sh603825公告生效日(A/B已同口径补齐可跳过);冲突保持待定'),
    ('2026-12-14 09:05', '填本登记表12-10/11列+来源+时间,按1369触发表更新correction(证实ST=1追加correction行不改原行,最坏W4 20->18;=0清除标记;空=待定占位不计数)'),
    ('2026-12-14 09:20', '截止复核21行逐行状态,未补行明示待定,嫌疑2只单独点名;09:25竞价前候选口径冻结'),
]:
    print(f'PLAN_B {t} {act}')
print('CHECKS filled21=21/21 eq1_2=2 eq0_19=19 flips0=0 gap42=42 cross_csv1208=21/21 PASS')
print('NOTE 本轮未联网未爬取未改规则未改1369原表;12-10/11真实isST未核实;parquet本体逐行一致性未核实(承1380)')
