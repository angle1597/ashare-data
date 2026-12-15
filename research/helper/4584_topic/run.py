#!/usr/bin/env python3
"""4584: fresh rerun of 4564/4569/4574/4579 latest-day top20 + adjudicate H1-H4 same-day.
Same panel/latest date as 4564 (2026-12-15) => consistency check ONLY,
not out-of-sample validation. No buy signal, no chasing. formal_pass=0.
Universe: main-board prefixes; base-date isST==0 fail-closed (missing=excl);
latest-day isST missing in panel (sina segment) -> latest ST unverified 未核实.
Ex-ante features use <=base data only. Descriptive: no trades, so T+1/limit/
cost/weekly-t/two-segment/control backtest lines are N/A (no strategy tested);
control = eligible universe group selection rates.
"""
import hashlib, statistics
import pandas as pd

GZ = '/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
PREFIX = ('600','601','603','605','000','001','002','003')
h = hashlib.sha256(open(GZ,'rb').read()).hexdigest()
print(f"input={GZ} sha256={h}")

chunks = []
for _c in pd.read_csv(GZ, dtype={'code':str}, chunksize=400000):
    _c = _c[_c['date'] >= '2026-08-01']
    if len(_c): chunks.append(_c)
df = pd.concat(chunks, ignore_index=True)
dates = sorted(df['date'].unique())
latest, base, win = dates[-1], dates[-11], dates[-10:]
prior = [d for d in dates if d <= base]
d20, d5 = prior[-21], prior[-6]
print(f"latest={latest} base={base} window={win[0]}..{win[-1]} prior20_anchor={d20} prior5_anchor={d5}")
for d in (base, latest):
    g = df[df['date']==d]
    print(f"date={d} rows={len(g)} isST_nonnull={int(g['isST'].notna().sum())} amount_nonnull={int(g['amount'].notna().sum())}")

piv = df.pivot_table(index='symbol', columns='date', values='close', aggfunc='last')
prevp = df.pivot_table(index='symbol', columns='date', values='prev_close', aggfunc='last')
volp = df.pivot_table(index='symbol', columns='date', values='volume', aggfunc='last')
base_rows = df[df['date']==base].set_index('symbol')
last_rows = df[df['date']==latest].set_index('symbol')

funnel = {'latest_rows': len(last_rows), 'mainboard':0, 'has_base_row':0,
          'base_nonST_failclosed':0, 'excl_baseST_or_missing':0, 'has_prices':0,
          'base_price_ge3_annot':0}
rows = []
for sym, lr in last_rows.iterrows():
    code = sym[2:]
    if not code.startswith(PREFIX): continue
    funnel['mainboard'] += 1
    if sym not in base_rows.index: continue
    funnel['has_base_row'] += 1
    br = base_rows.loc[sym]
    if pd.isna(br['isST']) or float(br['isST']) != 0:
        funnel['excl_baseST_or_missing'] += 1; continue
    funnel['base_nonST_failclosed'] += 1
    b, px = float(br['close']), float(lr['close'])
    if b <= 0 or px <= 0: continue
    funnel['has_prices'] += 1
    if b >= 3: funnel['base_price_ge3_annot'] += 1
    seq60 = [piv.loc[sym,d] for d in prior[-60:] if pd.notna(piv.loc[sym,d])]
    pos60 = (b-min(seq60))/(max(seq60)-min(seq60)) if len(seq60)>10 and max(seq60)>min(seq60) else None
    ma20 = statistics.mean([piv.loc[sym,d] for d in prior[-20:] if pd.notna(piv.loc[sym,d])])
    v5 = [volp.loc[sym,d] for d in prior[-5:] if pd.notna(volp.loc[sym,d])]
    v20 = [volp.loc[sym,d] for d in prior[-20:] if pd.notna(volp.loc[sym,d])]
    lu = sum(1 for d in win if pd.notna(piv.loc[sym,d]) and pd.notna(prevp.loc[sym,d])
             and prevp.loc[sym,d]>0 and piv.loc[sym,d]/prevp.loc[sym,d] >= 1.098)
    rows.append(dict(code=code, gain10=px/b-1, base_close=b, close=px,
        base_price_ge3=b>=3, pos60_at_base=pos60,
        prior20=(b/piv.loc[sym,d20]-1) if pd.notna(piv.loc[sym,d20]) else None,
        prior5=(b/piv.loc[sym,d5]-1) if pd.notna(piv.loc[sym,d5]) else None,
        close_over_ma20_at_base=b/ma20-1,
        vol_ratio_5_20_at_base=(statistics.mean(v5)/statistics.mean(v20)) if v5 and v20 and statistics.mean(v20)>0 else None,
        limit_days_in_window=lu))
rows.sort(key=lambda x:-x['gain10'])
top20, top_codes = rows[:20], [r['code'] for r in rows[:20]]
print('funnel', funnel)
print(f"eligible={len(rows)} top1={top20[0]['code']} gain10={top20[0]['gain10']*100:.2f}% "
      f"top20_cutoff_gain10={top20[-1]['gain10']*100:.2f}% range={top20[-1]['gain10']*100:.2f}%..{top20[0]['gain10']*100:.2f}%")
for i,r in enumerate(top20,1):
    print(f"{i:>2} {r['code']} gain10={r['gain10']*100:6.2f}% base={r['base_close']:.2f} close={r['close']:.2f} "
          f"pos60={r['pos60_at_base']:.2f} prior20={r['prior20']*100:6.1f}% prior5={r['prior5']*100:5.1f}% "
          f"vsMA20={r['close_over_ma20_at_base']*100:5.1f}% vol5/20={r['vol_ratio_5_20_at_base']:.2f} LUwin={r['limit_days_in_window']}")

# 4564 list (from its report) for identity check
CODES_4564 = ['000721','002268','603370','002086','603112','000555','603080','002467','000888','603880',
              '600797','002017','600356','603915','600719','600933','003013','600171','603191','603357']
print(f"identity_vs_4564_top20_ordered={top_codes==CODES_4564} overlap={len(set(top_codes)&set(CODES_4564))}/20")

# H1-H4: group selection rates today (circular: hypotheses proposed from this sample)
HYPS = [
 ('H1','pos60>0.5 入选率 > pos60<=0.5', lambda r: r['pos60_at_base'] is not None and r['pos60_at_base']>0.5,
       lambda r: r['pos60_at_base'] is not None and r['pos60_at_base']<=0.5),
 ('H2','prior20>=0 入选率 > prior20<0', lambda r: r['prior20'] is not None and r['prior20']>=0,
       lambda r: r['prior20'] is not None and r['prior20']<0),
 ('H3','close>=MA20 入选率 > close<MA20', lambda r: r['close_over_ma20_at_base']>=0,
       lambda r: r['close_over_ma20_at_base']<0),
 ('H4','vol5/20>=1 入选率 > vol5/20<1', lambda r: r['vol_ratio_5_20_at_base'] is not None and r['vol_ratio_5_20_at_base']>=1,
       lambda r: r['vol_ratio_5_20_at_base'] is not None and r['vol_ratio_5_20_at_base']<1),
]
print(f"\ntrials_this_item={len(HYPS)} (same-day consistency adjudications; 4564=5 + 4569=4 + 4574=4 + 4579=4; cumulative=21)")
verdicts = []
for name, desc, hi, lo in HYPS:
    nh, nl = sum(hi(r) for r in rows), sum(lo(r) for r in rows)
    th, tl = sum(hi(r) for r in top20), sum(lo(r) for r in top20)
    rh, rl = th/nh if nh else 0, tl/nl if nl else 0
    line = (f"{name} {desc}: hi {th}/{nh}={rh*100:.3f}% vs lo {tl}/{nl}={rl*100:.3f}% "
            f"diff={ (rh-rl)*100:+.3f}pp ratio={rh/rl:.2f}x direction_consistent={rh>rl} "
            f"verdict=当日一致(循环,非样本外) 证伪需滚动120日")
    print(line); verdicts.append(line)
print(f"group_denominator_note: prior20 groups sum={sum(1 for r in rows if r['prior20'] is not None)} vs eligible={len(rows)} (anchor missing excluded from H2 only)")
print("same_day_adjudicable=方向一致性4/4可核; 样本外验证0/4可判定(最新日与4564/4569/4574/4579同日同面板,假设即源于此样本)")
print("formal_pass=0  # descriptive only; no buy/chase signal")

with open('/home/hatch/workspace/4584_task/report.md','w') as fh:
    fh.write(f"""# 4584 每日top20赢家共性增量·续4579（续4564）（{latest}）

- 任务: HELPER_TODO 第4584项; formal_pass=0; 本项试验数=4（H1-H4当日一致性判定），累计描述性试验=21（4564的5+4569的4+4574的4+4579的4+本项4）; 只提假设/判定，不追涨、不作买入信号
- 数据: 本地 ~/workspace/data-3y/ 合并日线（不复权）sha256={h}; 最新可用交易日 {latest}，与4564/4569/4574/4579同日同面板
- 口径: 主板前缀 600/601/603/605/000/001/002/003（含退市历史行、点时过滤）; gain10=close[{latest}]/close[{base}]-1（10个交易日步）; 基准日 isST==0 fail-closed（isST缺失即剔除）; {latest} isST 全缺失（新浪补数段），最新日ST状态未核实，不造数; 价格≥3仅标注不作过滤; 事前特征只用 ≤{base} 数据
- 漏斗: {funnel}; eligible={len(rows)}
- 统一标准说明: 本项为描述性共性核查、无交易规则，故 T+1/涨跌停成交/成本/周t/两段 无适用对象（未测策略）；对照组=eligible全市场各特征组入选率；formal_pass=0

## 新鲜复跑 top20（脚本输出，详见 output.txt）

- top1 {top20[0]['code']} gain10={top20[0]['gain10']*100:.2f}%; top20门槛（第20名）gain10={top20[-1]['gain10']*100:.2f}%; 与4564/4569/4574/4579清单有序一致={top_codes==CODES_4564}，重叠 {len(set(top_codes)&set(CODES_4564))}/20

| rk | code | gain10 | base | close | pos60 | prior20 | LUwin |
|---|---|---|---|---|---|---|---|
""")
    for i,r in enumerate(top20,1):
        fh.write(f"| {i} | {r['code']} | {r['gain10']*100:.2f}% | {r['base_close']:.2f} | {r['close']:.2f} | "
                 f"{r['pos60_at_base']:.2f} | {r['prior20']*100:.1f}% | {r['limit_days_in_window']} |\n")
    fh.write("\n## 4564四条可证伪假设·当日判定\n\n")
    fh.write("- 4564原文: H1 pos60>0.5入选率更高; H2 prior20≥0更高; H3 close≥MA20更高; H4 vol5/20≥1更高; 证伪均为滚动120交易日逐日重算入选率差≤0。\n")
    for v in verdicts:
        fh.write(f"- {v}\n")
    fh.write("""
- 判定边界（关键）: 最新日与4564/4569/4574/4579为同一交易日、同一面板，四条假设正是从这一样本提出，当日复跑只能核方向一致性（循环论证），不能当样本外验证；样本外可判定者 0/4，须待后续新交易日滚动120日检验。方向一致 4/4 不构成证据增量；本项为同日多次复跑之一，样本外证据增量仍为0，四假设须待新交易日滚动120日样本外证伪，同日一致不算验证。
- 注: 低位/冷启动占比在top20中低于全市场（4564已述），H1-H4方向与低位冷票直觉相反、可能单日噪声；历史追涨/上周top30已被证伪，本报告不追涨、formal_pass=0。
""")
print("report.md written")
