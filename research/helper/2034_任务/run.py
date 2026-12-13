#!/usr/bin/env python3
"""2034 A组9只退市回收公告证据检索.
A组沿2029: 末日真实成交且从未isST的9只, 归零界(cost0.5%) [1.4096,1.4140] 宽0.0044.
证据源: 仓库已有公告表 04_announcements 原始表(本地 data_raw/ann_raw_*.parquet,
71月分片, EM按日爬取主板前缀) + 分类表CSV. 不爬新源.
判定规则(预先固定, 不按名称猜):
 1) 自有代码公告: code==A组代码 的行;
 2) 标题提及: title含该股简称(meta name)精确子串 且含合并类关键词
    (吸收合并/换股/终止上市/摘牌/退市/要约收购/现金选择权/收购请求权);
    法定全称与简称不一致者(如全称不含简称子串)不计证据, 记未核实,
    仅报近似词(机电/重工等)命中数作检索局限披露;
 3) 完成证据: 提及标题含 实施情况/实施结果/换股实施/上市公告书 且日期>=outDate.
回收率: 标题字段无换股比例/对价数值, 数值回收率一律未核实;
仅量化: 已证3只占界宽份额(=回收全额时可收窄上限), 未证6只份额(=剩余界宽).
界复现沿2029手法(v2面板, FILT等权, 月换手成本). 无参数搜索, 纸面计算.
需 pyarrow 读 parquet(本地 venv)."""
import hashlib, glob, csv, collections
import numpy as np
import pyarrow.parquet as pq
W = '/home/hatch/workspace/18w-work'
ANN = '/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann'
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()
checks = []
def ck(n, ok):
    checks.append((n, bool(ok))); print(f"CHECK {n}: {'PASS' if ok else 'FAIL'}")
ck('sha_cache', sha(f'{W}/data/cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605')
ck('sha_bs', sha(f'{W}/bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf')
d = np.load(f'{W}/data/cache_full5_v2.npz'); C = d['C'].astype(float); V = d['V'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
b = np.load(f'{W}/bs_aligned_v2.npz'); IS = b['isST'].astype(bool)
ck('align', b['days'].tolist() == days and b['syms'].tolist() == syms)
T, N = C.shape; di = {x: i for i, x in enumerate(days)}; s, e = di['2021-01-04'], di['2026-11-30']
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0., R); valid = np.isfinite(C) & ~bad
FILT = valid & ~IS & (Cf >= 3)
last = np.array([np.max(np.where(np.isfinite(C[:, j]))[0]) if np.isfinite(C[:, j]).any() else -1 for j in range(N)])
cand = np.where((last >= s) & (e - last > 60))[0]
hits = [j for j in cand if FILT[last[j], j]]
meta = {r['code'].replace('.', ''): r for r in csv.DictReader(open(f'{W}/data/meta.csv'))}
A = []
for j in sorted(hits, key=lambda j: last[j]):
    L = int(last[j])
    if np.isfinite(V[L, j]) and V[L, j] > 0 and not IS[:, j].any():
        A.append(dict(code=syms[j], code6=syms[j][-6:], name=meta[syms[j]]['name'],
                      L=L, last=days[L], out=meta[syms[j]]['outDate'], sel=int(FILT[L].sum())))
print(f"A9 n={len(A)} " + " ".join(f"{r['code']}:{r['name']}:last={r['last']}:out={r['out']}:sel={r['sel']}:w={1/r['sel']:.6f}" for r in A))
ck('A9_nine', len(A) == 9)
# --- 公告表扫描 ---
KW = ['吸收合并', '换股', '终止上市', '摘牌', '退市', '要约收购', '现金选择权', '收购请求权']
NEAR = {'sz002013': '机电', 'sh601989': '重工', 'sz000666': '经纬', 'sh601028': '玉龙',
        'sh600705': '产融', 'sh603056': '德邦'}
files = sorted(glob.glob(f'{ANN}/data_raw/ann_raw_*.parquet'))
own = collections.Counter(); mention = {r['code']: [] for r in A}
near = collections.Counter(); codes = set(); total = 0
for f in files:
    for row in pq.read_table(f, columns=['code', 'name', 'title', 'type_name', 'notice_date', 'art_code']).to_pylist():
        total += 1; c6 = str(row['code']).zfill(6); codes.add(c6); t = row['title'] or ''
        for r in A:
            if c6 == r['code6']:
                own[r['code']] += 1
            if r['name'] in t and any(k in t for k in KW):
                mention[r['code']].append(row)
            nk = NEAR.get(r['code'])
            if nk and nk in t and any(k in t for k in KW) and r['name'] not in t:
                near[r['code']] += 1
print(f"ANN_RAW files={len(files)} rows={total} distinct_codes={len(codes)} range={files[0][-14:-8]}..{files[-1][-14:-8]}")
ck('ann_rows_2235859', total == 2235859)
ck('ann_codes_3197', len(codes) == 3197)
# meta退市股在公告表中的覆盖(幸存者口径核查)
delisted = [c for c, m in meta.items() if m['status'] == '0']
in_ann = [c for c in delisted if c[-6:] in codes]
print(f"META delisted_status0={len(delisted)} of_which_code_in_ann={len(in_ann)} panel_codes={N} ann_codes={len(codes)}")
cls_own = collections.Counter(); cls_rows = 0
for f in sorted(glob.glob(f'{ANN}/classified/ann_classified_20??.csv')):
    for r in csv.DictReader(open(f, encoding='utf-8')):
        cls_rows += 1
        for a in A:
            if str(r['code']).zfill(6) == a['code6']:
                cls_own[a['code']] += 1
print(f"ANN_CLASSIFIED rows={cls_rows} own_rows_A9={dict(cls_own)}")
DONE_KW = ['实施情况', '实施结果', '换股实施', '上市公告书']
evidenced = []
for r in A:
    ms = sorted({(x['notice_date'], x['code'], x['name'], x['type_name'], x['title']) for x in mention[r['code']]})
    done = [x for x in ms if any(k in x[4] for k in DONE_KW) and x[0] >= r['out']]
    merger = [x for x in ms if '换股吸收合并' in x[4]]
    first = merger[0] if merger else (ms[0] if ms else None)
    verdict = '换股吸收合并完成(标题证据)' if done else ('换股吸收合并预案提及(完成未证)' if merger else '未核实')
    if done:
        evidenced.append(r)
    print(f"EVID {r['code']} {r['name']} own_rows={own[r['code']]} mention_kw_rows={len(mention[r['code']])} "
          f"mention_dedup={len(ms)} near_term_rows={near[r['code']]} verdict={verdict} recovery=未核实")
    if first:
        print(f"  FIRST {first[0]} code={first[1]} {first[2]} type={first[3]} title={first[4]}")
    for x in done[:2]:
        print(f"  DONE {x[0]} code={x[1]} {x[2]} type={x[3]} title={x[4]}")
ck('own_rows_all_zero', all(own[r['code']] == 0 for r in A))
print(f"EVIDENCED n={len(evidenced)} {[r['code'] for r in evidenced]} UNVERIFIED n={9-len(evidenced)} "
      f"{[r['code'] for r in A if r not in evidenced]}")
# --- 界复现与份额量化(沿2029) ---
sel = FILT[s:e+1]; dy = np.array([Rc[s+i, sel[i]].mean() for i in range(e-s+1)])
turn = np.zeros(e-s+1)
for i in range(e-s):
    w = np.zeros(N); w[sel[i]] = (1/sel[i].sum())*(1+Rc[s+i, sel[i]])/(1+dy[i])
    tg = np.zeros(N); tg[sel[i+1]] = 1/max(sel[i+1].sum(), 1); turn[i] = .5*np.abs(w-tg).sum()
months = {}
for i in range(e-s):
    months[days[s+i][:7]] = months.get(days[s+i][:7], 0) + turn[i]
def apply_cost(dyv, rate):
    eq = np.cumprod(1+dyv).copy()
    for i in range(len(dyv)-1):
        if days[s+i][:7] != days[s+i+1][:7]:
            eq[i:] *= (1-rate*months[days[s+i][:7]])
    return float(eq[-1])
def variant(name, evrows):
    dz = dy.copy(); fac = 1.0
    for r in evrows:
        i = r['L']-s; dz[i+1] = (1+dy[i+1])*(1-1/r['sel'])-1; fac *= 1-1/r['sel']
    eq = np.cumprod(1+dz); term = float(eq[-1]); dd = float((eq/np.maximum.accumulate(eq)-1).min())
    yrs = np.array([int(x[:4]) for x in days])
    seg1 = float(np.prod(1+dz[yrs[s:e+1] <= 2023])); seg2 = float(np.prod(1+dz[yrs[s:e+1] >= 2024]))
    by = {y: float(np.prod(1+dz[yrs[s:e+1] == y])) for y in range(2021, 2027)}
    from datetime import date
    fri = [i for i in range(len(dz)) if date.fromisoformat(days[s+i]).weekday() == 4]
    wk = eq[fri[1:]]/eq[fri[:-1]] - 1; wt = float(wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk))))
    costs = [apply_cost(dz, r) for r in (.0025, .005, .01)]
    print(f"{name}: n_events={len(evrows)} zero_factor={fac:.6f} terminal_gross={term:.4f} cost025={costs[0]:.4f} "
          f"cost05={costs[1]:.4f} cost1={costs[2]:.4f} maxDD={dd:.4f} seg21-23={seg1:.4f} seg24-26={seg2:.4f} "
          f"by_year=" + " ".join(f"{y}:{v:.4f}" for y, v in by.items()) + f" weekly_t={wt:.2f} n_weeks={len(wk)}")
    return costs[1], term
unver = [r for r in A if r not in evidenced]
c_orig = variant('orig_zero0', [])
c_A = variant('zeroA9_only', A)
c_unver = variant('zero_unverified_only', unver)
c_ev = variant('zero_evidenced_only', evidenced)
width = c_orig[0] - c_A[0]
print(f"BOUNDS cost05 orig={c_orig[0]:.4f} zeroA9={c_A[0]:.4f} width={width:.4f}")
print(f"SHARE evidenced{len(evidenced)}_width_part={c_orig[0]-c_ev[0]:.4f} "
      f"pct={(c_orig[0]-c_ev[0])/width*100:.2f}% unverified{len(unver)}_width_part={c_orig[0]-c_unver[0]:.4f} "
      f"pct={(c_orig[0]-c_unver[0])/width*100:.2f}%")
print(f"IF_FULL_RECOVERY_EVIDENCED bound=[{c_unver[0]:.4f},{c_orig[0]:.4f}] width={c_orig[0]-c_unver[0]:.4f} "
      f"narrowed_by={width-(c_orig[0]-c_unver[0]):.4f}")
ck('replicate_orig_1.4140', abs(c_orig[0]-1.4140) < 0.0005)
ck('replicate_zeroA9_1.4096', abs(c_A[0]-1.4096) < 0.0005)
ck('share_sum_approx_width', abs((c_orig[0]-c_ev[0]) + (c_orig[0]-c_unver[0]) - width) < 0.0002)
print(f"CHECKS {sum(v for _, v in checks)}/{len(checks)}")
assert all(v for _, v in checks)
print('2034 DONE')
