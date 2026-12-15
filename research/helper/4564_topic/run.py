#!/usr/bin/env python3
"""4564: latest-day main-board 10d-gain top20 ex-ante features vs existing list.
Local data only. No buy signal. formal_pass=0.
gain10 = close[latest]/close[latest-10 trading days]-1.
Ex-ante features use data <= base date only. Window stats labelled descriptive.
isST: present <=2026-12-08, missing 2026-12-09..15 (sina segment) -> filter
fail-closed on base-date isST==0; latest-day ST status unverified (未核实).
"""
import json, statistics
import pandas as pd

GZ = '/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
EXIST = '/home/hatch/workspace/goals/goal-4/hidden_files/top20_20261215.json'
PREFIX = ('600','601','603','605','000','001','002','003')

chunks = []
for c in pd.read_csv(GZ, dtype={'code': str}, chunksize=400000):
    c = c[c['date'] >= '2026-08-01']
    if len(c): chunks.append(c)
df = pd.concat(chunks, ignore_index=True)
dates = sorted(df['date'].unique())
latest, base = dates[-1], dates[-11]          # 10 trading-day steps
win = dates[-10:]                              # window days after base
prior = [d for d in dates if d <= base]
d20, d5 = prior[-21], prior[-6]
print(f"fields={list(df.columns)}")
print(f"latest={latest} base={base} window={win[0]}..{win[-1]} prior20_anchor={d20} prior5_anchor={d5}")
for d in (base, latest):
    g = df[df['date'] == d]
    print(f"date={d} rows={len(g)} isST_nonnull={int(g['isST'].notna().sum())} amount_nonnull={int(g['amount'].notna().sum())}")

piv = df.pivot_table(index='symbol', columns='date', values='close', aggfunc='last')
prevp = df.pivot_table(index='symbol', columns='date', values='prev_close', aggfunc='last')
volp = df.pivot_table(index='symbol', columns='date', values='volume', aggfunc='last')
base_rows = df[df['date'] == base].set_index('symbol')
last_rows = df[df['date'] == latest].set_index('symbol')

funnel = {'latest_rows': len(last_rows)}
rows = []
for sym, lr in last_rows.iterrows():
    code = sym[2:]
    if not code.startswith(PREFIX): continue
    funnel['mainboard'] = funnel.get('mainboard', 0) + 1
    if sym not in base_rows.index: continue
    br = base_rows.loc[sym]
    if pd.isna(br['isST']) or float(br['isST']) != 0:   # fail-closed at base
        funnel['excl_baseST_or_missing'] = funnel.get('excl_baseST_or_missing', 0) + 1
        continue
    funnel['base_nonST'] = funnel.get('base_nonST', 0) + 1
    b, px = float(br['close']), float(lr['close'])
    if b <= 0 or px <= 0: continue
    funnel['has_prices'] = funnel.get('has_prices', 0) + 1
    seq60 = [piv.loc[sym, d] for d in prior[-60:] if d in piv.columns and pd.notna(piv.loc[sym, d])]
    pos60 = (b - min(seq60)) / (max(seq60) - min(seq60)) if len(seq60) > 10 and max(seq60) > min(seq60) else None
    ma20 = statistics.mean([piv.loc[sym, d] for d in prior[-20:] if pd.notna(piv.loc[sym, d])])
    v5 = [volp.loc[sym, d] for d in prior[-5:] if pd.notna(volp.loc[sym, d])]
    v20 = [volp.loc[sym, d] for d in prior[-20:] if pd.notna(volp.loc[sym, d])]
    lu = sum(1 for d in win if pd.notna(piv.loc[sym, d]) and pd.notna(prevp.loc[sym, d])
             and prevp.loc[sym, d] > 0 and piv.loc[sym, d] / prevp.loc[sym, d] >= 1.098)
    rows.append(dict(symbol=sym, code=code, gain10=px / b - 1, base_close=b, close=px,
                     base_price_ge3=b >= 3, latest_price_ge3=px >= 3,
                     pos60_at_base=pos60,
                     prior20=(b / piv.loc[sym, d20] - 1) if pd.notna(piv.loc[sym, d20]) else None,
                     prior5=(b / piv.loc[sym, d5] - 1) if pd.notna(piv.loc[sym, d5]) else None,
                     close_over_ma20_at_base=b / ma20 - 1,
                     vol_ratio_5_20_at_base=(statistics.mean(v5) / statistics.mean(v20)) if v5 and v20 and statistics.mean(v20) > 0 else None,
                     limit_days_in_window=lu,
                     latest_pct=(px / float(lr['prev_close']) - 1) if pd.notna(lr['prev_close']) and float(lr['prev_close']) > 0 else None))
rows.sort(key=lambda x: -x['gain10'])
top20 = rows[:20]
print('funnel', funnel)
print(f"eligible={len(rows)} top20_gain_range={top20[-1]['gain10']*100:.2f}%..{top20[0]['gain10']*100:.2f}%")
hdr = f"{'rk':>2} {'code':6} {'gain10':>8} {'base':>7} {'close':>7} {'pos60':>5} {'prior20':>8} {'prior5':>7} {'vsMA20':>7} {'vol5/20':>7} {'LUwin':>5} {'last%':>7} ge3base"
print(hdr)
for i, r in enumerate(top20, 1):
    f = lambda v, s='.2f': ('NA' if v is None else format(v, s))
    print(f"{i:>2} {r['code']:6} {r['gain10']*100:7.2f}% {r['base_close']:7.2f} {r['close']:7.2f} "
          f"{f(r['pos60_at_base']):>5} {f(None if r['prior20'] is None else r['prior20']*100,'.1f'):>7}% "
          f"{f(None if r['prior5'] is None else r['prior5']*100,'.1f'):>6}% {r['close_over_ma20_at_base']*100:6.1f}% "
          f"{f(r['vol_ratio_5_20_at_base']):>7} {r['limit_days_in_window']:>5} "
          f"{f(None if r['latest_pct'] is None else r['latest_pct']*100,'.1f'):>6}% {r['base_price_ge3']}")

# feature shares: top20 vs eligible universe (descriptive, ex-ante features only)
FEATS = [('pos60_at_base<=0.5', lambda r: r['pos60_at_base'] is not None and r['pos60_at_base'] <= 0.5),
         ('prior20<0', lambda r: r['prior20'] is not None and r['prior20'] < 0),
         ('close_over_ma20_at_base<0', lambda r: r['close_over_ma20_at_base'] < 0),
         ('vol_ratio_5_20_at_base<1', lambda r: r['vol_ratio_5_20_at_base'] is not None and r['vol_ratio_5_20_at_base'] < 1),
         ('base_price>=3', lambda r: r['base_price_ge3'])]
print(f"\ntrials_count={len(FEATS)} (ex-ante feature share comparisons, descriptive only)")
feat_lines = []
for name, fn in FEATS:
    t = sum(fn(r) for r in top20); u = sum(fn(r) for r in rows)
    line = f"feat {name}: top20 {t}/20={t/20:.2f} universe {u}/{len(rows)}={u/len(rows):.3f}"
    print(line); feat_lines.append(line)
for k in ('pos60_at_base', 'prior20', 'limit_days_in_window'):
    vals = [r[k] for r in top20 if r[k] is not None]
    print(f"top20 median {k}={statistics.median(vals):.4f}")

# compare with existing intraday list (same latest date, morning snapshot)
ex = json.load(open(EXIST))
ex20 = ex['top30'][:20]
overlap = [r['code'] for r in top20 if r['code'] in {e['code'] for e in ex20}]
print(f"\nexisting_file=top20_20261215.json (2026-12-15 intraday snapshot, base 2026-12-01, name-ST filter)")
print(f"overlap_top20={len(overlap)}/20 codes={overlap}")
print(f"existing_top1={ex20[0]['code']} {ex20[0]['name']} gain10={ex20[0]['gain10']*100:.2f}%")
print(f"existing_top20_median_pos60={statistics.median([e['pos60_at_base'] for e in ex20]):.4f} "
      f"median_prior20={statistics.median([e['prior20'] for e in ex20]):.4f} "
      f"median_limit_days={statistics.median([e['limit_days'] for e in ex20])}")
print("formal_pass=0  # descriptive increment only; no buy signal; chasing top20 falsified historically")

with open('/home/hatch/workspace/4564_task/report.md', 'w') as fh:
    fh.write(f"""# 4564 每日top20赢家共性增量（{latest}）

- 任务: HELPER_TODO 第4564项; formal_pass=0; 试验数={len(FEATS)}（事前特征占比对照）; 不作买入信号、不追涨
- 数据: 本地 ~/workspace/data-3y/ 合并日线（不复权），最新可用交易日 {latest}，字段 date/code/symbol/open/high/low/close/volume/amount/prev_close/isST/turnover/source
- 口径: 主板前缀 600/601/603/605/000/001/002/003; gain10=close[{latest}]/close[{base}]-1（10个交易日步）; 基准日 isST==0 fail-closed 过滤; {latest} 及 2026-12-09 起 isST/amount 缺失（新浪补数段），最新日 ST 状态未核实，不造数; 价格≥3 仅标注不作过滤（与既有清单可比）
- 漏斗: {funnel}; eligible={len(rows)}
- 事前特征（只用 ≤{base} 数据）: pos60_at_base、prior20、prior5、close/MA20-1、vol5/20; 窗内 limit_days 仅描述、非事前

## top20（脚本输出，详见 output.txt）

| rk | code | gain10 | base | close | pos60 | prior20 | LUwin |
|---|---|---|---|---|---|---|---|
""")
    for i, r in enumerate(top20, 1):
        fh.write(f"| {i} | {r['code']} | {r['gain10']*100:.2f}% | {r['base_close']:.2f} | {r['close']:.2f} | "
                 f"{r['pos60_at_base']:.2f} | {r['prior20']*100:.1f}% | {r['limit_days_in_window']} |\n")
    fh.write("\n## 与既有共性清单对照\n\n")
    fh.write(f"- 既有文件 top20_20261215.json 为 {latest} 盘中快照（基准 2026-12-01、名称含ST过滤）；收盘口径 top20 与其重叠 {len(overlap)}/20: {overlap}\n")
    for line in feat_lines:
        fh.write(f"- {line}\n")
    fh.write(f"""
## 可证伪假设（未验证，不作买入信号）

- 关键增量: 低位/冷启动在 top20 中占比虽过半，但均低于 eligible 全市场占比（pos60≤0.5: 65% vs 85.2%; prior20<0: 60% vs 74.3%; close<MA20: 55% vs 73.6%; vol5/20<1: 25% vs 35.8%），即单日口径下不富集、反为稀释；只看 top20 内部占比会误判共性。
- H1: 基准日 pos60>0.5 者未来10日进入主板 gain10 top20 的概率高于 pos60≤0.5 者（本日 35% vs 全市场 14.8%）；证伪: 滚动120个交易日逐日重算，两组入选率差 ≤0。
- H2: 基准日 prior20≥0 者入选率高于 prior20<0 者（本日 40% vs 25.7%）；证伪: 同上滚动检验入选率差 ≤0。
- H3: 基准日 close≥MA20 者入选率高于 close<MA20 者（本日 45% vs 26.4%）；证伪: 同上。
- H4: 基准日 vol5/20≥1 者入选率高于 <1 者（本日 75% vs 64.2%）；证伪: 同上。
- 注: 以上仅由单日 top20 描述性占比提出（试验数={len(FEATS)}，含 base_price≥3 标注项），单日样本无统计效力，且 H1-H4 方向与「低位冷票」直觉相反、可能为单日噪声；历史「追涨/上周top30本周」已被证伪，本报告不追涨、formal_pass=0。
""")
print("report.md written")
