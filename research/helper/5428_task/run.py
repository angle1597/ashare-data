#!/usr/bin/env python3
"""5428 R3量比NaN毒化影响面审计(续5423),只审计,formal_pass=0。

(1) 复现968只清单口径:同5423/5403原式 valid=isfinite(C)&|R|<=0.25(R由前填Cf算),
    毒格=valid&~isfinite(V);csV=cumsum(where(valid,V,0))使该股vr自首毒格起永久NaN。
    统计2026-11-30累计涉及只数/占比/首次毒化日期分布,并与v2版206只对照。
(2) 本地grep清单:扫 ~/workspace 下编号<=5423 的 *_task/run.py+report.md
    (5424起为本项开工时并发在跑、未交付,不纳入,标未核实),
    纳入条件=引用9y面板文件(cache_full5_9y/bs_aligned_9y)或量比字段
    (量比/vol_ratio/csV毒化式)或无后缀/stfiltered面板;逐项按代码证据分类:
    受影响=9y面板+毒化式量比;不受影响=未用该字段/非9y面板/单日量比无cumsum;
    未核实=脚本缺失或口径不明。禁止重跑改结论/扫阈值/报过线。
"""
import glob
import os
import re
from collections import Counter

import numpy as np

WORK = '/home/hatch/workspace/18w-work'
WS = '/home/hatch/workspace'


def load(label):
    d = np.load(f'{WORK}/data/cache_full5_{label}.npz', allow_pickle=False)
    bs = np.load(f'{WORK}/bs_aligned_{label}.npz', allow_pickle=False)
    days = [str(x)[:10] for x in d['days']]
    syms = [str(s) for s in d['syms']]
    return d, bs, days, syms


def poison_stats(label):
    d, bs, days, syms = load(label)
    C, V = d['C'].astype(float), d['V'].astype(float)
    S = bs['isST'].astype(bool)
    T, N = C.shape
    Cf = C.copy()
    for t in range(1, T):
        m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
    R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1
    R[~np.isfinite(R)] = 0; R[0] = 0
    valid = np.isfinite(C) & (np.abs(R) <= 0.25)
    poison = valid & ~np.isfinite(V)
    didx = {x: i for i, x in enumerate(days)}
    e = didx['2026-11-30']
    first = np.full(N, -1)
    for j in range(N):
        w = np.where(poison[:e + 1, j])[0]
        if len(w):
            first[j] = w[0]
    hit = first >= 0
    print(f'PANEL {label}: {days[0]}..{days[-1]} T={T} N={N} 截止2026-11-30 '
          f'毒格累计={poison[:e + 1].sum()}格 涉及={hit.sum()}只 '
          f'占宇宙{hit.sum()}/{N}={hit.sum() / N:.4f} '
          f'占曾valid{(hit & valid[:e + 1].any(0)).sum()}/{valid[:e + 1].any(0).sum()}'
          f'={(hit & valid[:e + 1].any(0)).sum() / valid[:e + 1].any(0).sum():.4f}')
    for dt in ('2021-01-04', '2023-01-03', '2026-11-30'):
        t = didx[dt]
        print(f'  SNAP {label} {dt}: 毒格累计{poison[:t + 1].sum()}格/'
              f'涉及{(first >= 0)[:].sum() if False else int(((first >= 0) & (first <= t)).sum())}只')
    yrs = Counter(days[first[j]][:4] for j in np.where(hit)[0])
    print(f'  FIRST {label} 首次毒化年分布: ' +
          ' '.join(f'{y}={yrs[y]}' for y in sorted(yrs)))
    fd = sorted(days[first[j]] for j in np.where(hit)[0])
    print(f'  FIRST {label} 首次毒化日期: 最早{fd[0]} 中位{fd[len(fd) // 2]} 最晚{fd[-1]}')
    # 2026-11-30当日:毒化股中仍在U(非ST/价>=3/r20有限)者
    r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
    U = valid[e] & ~S[e] & (Cf[e] >= 3) & np.isfinite(r20[e])
    print(f'  U {label} 2026-11-30: U={U.sum()}只 其中已毒化={(U & hit).sum()}只 '
          f'({(U & hit).sum() / U.sum():.4f}); 毒化股当日isST={(hit & S[e]).sum()}只 '
          f'Cf<3={(hit & (Cf[e] < 3)).sum()}只 当日无valid={(hit & ~valid[e]).sum()}只')
    return days, syms, first, poison, valid, C


days9, syms, first9, poison9, valid9, C9 = poison_stats('9y')
daysv, _, firstv, poisonv, validv, Cv = poison_stats('v2')
hit9, hitv = first9 >= 0, firstv >= 0
print(f'OVERLAP 截止2026-11-30: 9y毒化{hit9.sum()}只 v2毒化{hitv.sum()}只 '
      f'交集={(hit9 & hitv).sum()}只 仅9y={(hit9 & ~hitv).sum()}只 仅v2={(hitv & ~hit9).sum()}只')
# 首次毒格是否落在9y填充行(共同期内C9有限而Cv无价);共同期前无法对照
i9 = {x: i for i, x in enumerate(days9)}
r9 = np.array([i9[x] for x in daysv])
extra = np.isfinite(C9[r9]) & ~np.isfinite(Cv)
cat = Counter()
for j in np.where(hit9)[0]:
    t = first9[j]
    if days9[t] < daysv[0]:
        cat['首次毒化在v2起点2020-09-28之前(无对照)'] += 1
    elif extra[t - r9[0], j]:
        cat['首次毒格在9y填充行上'] += 1
    else:
        cat['首次毒格不在填充行上'] += 1
print('FIRST-CELL 9y首次毒格归因: ' + '; '.join(f'{k}={v}只' for k, v in sorted(cat.items())))
assert hit9.sum() == 968 and hitv.sum() == 206, '968/206复现失败'
assert int(((first9 >= 0) & (first9 <= i9['2021-01-04'])).sum()) == 27
assert int(((first9 >= 0) & (first9 <= i9['2023-01-03'])).sum()) == 390
print('ASSERT OK: 968只(2026-11-30)/390只(2023-01-03)/27只(2021-01-04)与5423一致;v2=206只')

# ---------- (2) 本地grep清单 ----------
LIANGBI = re.compile(r'(?<![增据])量比|vol_ratio|volume[_ ]ratio', re.I)
CSV_FORMULA = re.compile(r'cumsum\(\s*np\.where\(\s*valid\s*,\s*V\b')
P9 = re.compile(r'cache_full5_9y|bs_aligned_9y')
P9_LOAD = re.compile(r'(load|CACHE9Y|name in).*9y|9y.*(load|npz)')
PV2 = re.compile(r'cache_full5_v2|bs_aligned_v2|632_bidincseq|548_qturn')
PGEN = re.compile(r'cache_full5\.npz|bs_aligned\.npz|cache_full5_stfiltered|bs_aligned_stfiltered')
SINGLE = re.compile(r'V\[en[^\]]*\]\s*/\s*V\[en-1|V\[en,i\]/V\[en-1,i\]')


def evidence(text, rx, limit=2):
    out = []
    for i, l in enumerate(text.splitlines(), 1):
        if rx.search(l):
            out.append(f'L{i}:{l.strip()[:110]}')
            if len(out) >= limit:
                break
    return ' | '.join(out)


rows = []
all_tasks = sorted(glob.glob(f'{WS}/*_task'))
for path in all_tasks:
    name = os.path.basename(path)
    num = name.split('_')[0]
    if not num.isdigit() or int(num) > 5423:
        continue
    run_p, rep_p = f'{path}/run.py', f'{path}/report.md'
    run = open(run_p, errors='ignore').read() if os.path.exists(run_p) else ''
    rep = open(rep_p, errors='ignore').read() if os.path.exists(rep_p) else ''
    p9, p9load = bool(P9.search(run)), bool(P9_LOAD.search(run))
    lb_run, lb_rep = bool(LIANGBI.search(run)), bool(LIANGBI.search(rep))
    csvf, pgen = bool(CSV_FORMULA.search(run)), bool(PGEN.search(run))
    if not (p9 or lb_run or csvf or pgen or lb_rep):
        continue
    if num == '2069':
        cls, why = '不受影响', 'v2面板成交额中位比r=amt/base(isfinite过滤),无cumsum量比'
    elif num == '5423':
        cls, why = '受影响', '本源审计:复现5403原式毒化+NaN安全修复对照(非其他结论)'
    elif not run:
        cls, why = '未核实', 'run.py缺失,口径不明'
    elif p9load and csvf:
        cls, why = '受影响', '9y面板+csV毒化式量比'
    elif csvf and not p9:
        cls, why = '不受影响', '同毒化式但v2面板(不受968影响;v2自有206只未展开)'
    elif p9 and not (lb_run or csvf):
        cls, why = '不受影响', '用/提9y面板但未用量比字段'
    elif lb_run and SINGLE.search(run):
        cls, why = '不受影响', '单日量比V[en]/V[en-1],无cumsum,v2口径'
    elif lb_run and not p9:
        cls, why = '不受影响', '量比非9y面板口径(见证据)'
    elif lb_rep and not lb_run:
        cls, why = '不受影响', '仅report引用量比,run.py未计算该字段'
    elif pgen and not (lb_run or csvf):
        cls, why = '不受影响', '无后缀/stfiltered面板但未用量比字段'
    else:
        cls, why = '未核实', '口径不明,需人工核'
    ev, src = '', 'run.py'
    for rx in (CSV_FORMULA, LIANGBI, P9, PGEN):
        ev = evidence(run, rx)
        if ev:
            break
    if not ev:
        ev, src = evidence(rep, LIANGBI), 'report.md'
    rows.append((int(num), cls, why, f'{num}_task/{src} {ev}'))

cnt = Counter(c for _, c, _, _ in rows)
print(f'\nGREP 扫描编号<=5423的*_task共{sum(1 for p in all_tasks if os.path.basename(p).split("_")[0].isdigit() and int(os.path.basename(p).split("_")[0]) <= 5423)}个,'
      f'纳入清单{len(rows)}项: ' + ' '.join(f'{k}={cnt[k]}' for k in ('受影响', '不受影响', '未核实')))
for num, cls, why, ev in rows:
    print(f'ITEM {num} [{cls}] {why} :: {ev}')
print('NOTE 5424起任务本项开工时并发在跑未交付,未纳入,影响未核实;'
      '*_task之外的结论(如18w-work冻结脚本)不在本清单,548/632脚本经查为v2且无vr(见report)')
print('formal_pass=0')
print('DONE 5428')
