#!/usr/bin/env python3
"""860 把已有证伪方向整理成 NEGATIVE.md,每条一句数字结论(只引TODO原文,不编数字).

解析 HELPER_TODO.md 全文编号条目:
- 入表(证伪/关闭):结论(勾后)明示证伪/全灭/关闭且为方向检验条目.
- 人工核对排除(逐条留痕,见EXCLUDE):汇总/元条目、对照汇总、多重检验方法条目、
  未救活类、误报、数据卡点关闭(DEAD_ENDS先例观察/卡点不入表)、容量复核、台账.
- 观察不入表:结论明示观察且未入表者,只计数+列工单号(与证伪分开).
- 另收文件头动态调整节关闭一行(无编号).
每条NEGATIVE一行:工单号+条目标题(截断)+结论原文一句.数字引TODO原文;
无数字条目标数字未核实.生成同目录NEGATIVE.md(推送对应 research/helper/NEGATIVE.md,
本项只产本地文件不推仓库).
"""
import os, re, hashlib, collections

TODO = os.environ.get('HELPER_TODO', os.path.expanduser(
    '~/workspace/goals/goal-4/hidden_files/helper-20261212-1717/HELPER_TODO.md'))
HERE = os.path.dirname(os.path.abspath(__file__))
raw = open(TODO, encoding='utf-8').read()
print(f'INPUT860 {TODO} sha256={hashlib.sha256(raw.encode()).hexdigest()} bytes={len(raw.encode())}')
lines = raw.splitlines()
items = []
for ln in lines:
    m = re.match(r'^(\d+)\.\s+(.*)$', ln)
    if not m:
        continue
    num, rest = int(m.group(1)), m.group(2).strip()
    if '✅' in rest:
        title, concl = rest.split('✅', 1)
        concl = re.sub(r'^\s*\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}\s*', '', concl.strip())
    else:
        title, concl = rest, None
    items.append((num, title.strip(), concl, rest))
nums = [n for n, *_ in items]
dup = sorted(n for n, c in collections.Counter(nums).items() if c > 1)
missing = [n for n in range(1, max(nums) + 1) if n not in set(nums)]
print(f'PARSE860 numbered_lines={len(items)} range={min(nums)}..{max(nums)} '
      f'checked={sum(1 for _, _, c, _ in items if c is not None)} '
      f'unchecked={sum(1 for _, _, c, _ in items if c is None)} '
      f'dup_nums={dup} missing_nums={missing}')

EXCLUDE = {
    23: '未救活类汇总,非新方向证伪', 24: '未救活类汇总,非新方向证伪',
    83: '数据卡点关闭(无全期面板),DEAD_ENDS先例卡点不入表',
    85: '数据卡点关闭(无全期面板),DEAD_ENDS先例卡点不入表',
    97: '数据卡点截止日汇总,非方向证伪',
    102: 'DEAD_ENDS建表元条目', 105: '三线对照汇总,证伪已在103/104入表',
    110: '接入汇总,证伪已在103/104/107/109入表', 115: '达标线总判定汇总',
    116: '结论为维持观察不证伪(误报)', 122: '批次汇总元条目',
    126: '未打勾台账元条目', 281: '多重检验方法条目,非方向',
    365: '多重检验方法条目,非方向', 457: '连接被远端关闭(误报)',
    475: '容量复核,非方向证伪', 521: '批次汇总元条目',
    545: '批次汇总元条目', 570: '批次汇总元条目', 812: '缺口关闭(误报)',
}
KEYS = ('证伪', '全灭', '关闭')
neg, obs, excl_hit, other_checked = [], [], [], 0
for num, title, concl, _ in items:
    if concl is None:
        continue
    hit = any(k in concl for k in KEYS)
    if hit and num in EXCLUDE:
        excl_hit.append(num)
    elif hit:
        neg.append((num, title, concl))
    elif '观察' in concl:
        obs.append(num)
    else:
        other_checked += 1
header_close = [ln.strip() for ln in lines if ln.strip().startswith('- 【关闭】')]
print(f'CLASS860 negative_in={len(neg)} excluded_manual={len(excl_hit)} {sorted(excl_hit)} '
      f'observation_not_in={len(obs)} other_checked={other_checked} header_close_lines={len(header_close)}')
print(f'OBS860 nums={obs}')
for n in sorted(EXCLUDE):
    print(f'EXCLUDE860 {n} {EXCLUDE[n]}')


def clean_title(t):
    t = re.sub(r'【[^】]*】', '', t)
    t = re.split(r'[：:。；;]', t)[0].strip()
    t = re.sub(r'\s+', ' ', t)
    return t[:60]


def clean_concl(c):
    c = re.sub(r'（[0-9A-Za-z_\-./ ]*）\s*$', '', c.strip())
    return c.rstrip('。').strip()


no_num, rows = [], []
for num, title, concl in neg:
    cc = clean_concl(concl)
    if not re.search(r'\d', cc):
        no_num.append(num)
    rows.append((num, clean_title(title), cc))
print(f'NONUM860 negative_without_digit_in_conclusion={no_num}')
bands = collections.Counter((n - 1) // 100 * 100 + 1 for n, _, _ in rows)
print('BAND860 ' + ' '.join(f'{k}-{k + 99}:{bands[k]}' for k in sorted(bands)))
print(f'NEGNUMS860 {[n for n, _, _ in rows]}')

with open(f'{HERE}/NEGATIVE.md', 'w', encoding='utf-8') as f:
    f.write('# NEGATIVE 已证伪/关闭方向清单（第860项整理，推送对应 research/helper/NEGATIVE.md）\n\n')
    f.write('来源：HELPER_TODO.md 全文编号条目结论明示「证伪/全灭/关闭」且为方向检验者，'
            '每条一句、数字引TODO原文、附工单号；汇总/元条目/数据卡点关闭/误报经人工核对排除'
            '（清单见860_item/output.txt EXCLUDE860行）；明示「观察」者不入本表（与证伪分开，'
            '工单号见output.txt OBS860行）。已有DEAD_ENDS 48条（第102项，8类含重测条件）为先行清单，'
            '本表为TODO全文逐条提取、含102项之后的维持证伪复核条目，两表口径不同不互相替代。'
            '无数字结论标「数字未核实」。纸面研究，不下单。\n\n')
    if header_close:
        hc = header_close[0].replace('- 【关闭】', '').rstrip('。')
        f.write(f'- 【工单：动态调整节】关闭清单：{hc}。\n')
    for num, title, cc in rows:
        tag = '（数字未核实）' if num in no_num else ''
        f.write(f'- 【工单{num}】{title}：{cc}{tag}。\n')
    f.write(f'\n共{len(rows)}条编号证伪/关闭条目'
            + ('+1条动态调整节关闭行' if header_close else '')
            + f'；观察不入表{len(obs)}条；人工排除{len(excl_hit)}条。\n')
print(f'WROTE860 {HERE}/NEGATIVE.md rows={len(rows)} header_close={len(header_close)}')
print('TRIALS860 解析规则1套(关键词3+人工排除20条逐条留痕),零回测零参数搜索')
print('NOTE860 仅明示证伪/全灭/关闭入表;未明示但结果负者归观察或其他不入表,可能漏收未核实;同一方向多次复核各占一条不去重;数字引TODO原文未独立复算')
print('DONE860')
