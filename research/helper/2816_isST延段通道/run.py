#!/usr/bin/env python3
"""2816 isST延段(2026-12-09..14)补数通道复核: 只读盘点本地源/脚本, 不联网、不伪造.
逐字段 isST/amount(amt)/Cf/valid/turnover: 现状覆盖实测 + 可得源 + fail-closed解除条件.
Cf口径纠正: 冻结代码2742 Cf=前复权收盘C前向填充(非复权因子); valid=finite(C)&|R|<=0.25.
"""
import csv, gzip, os, re
import numpy as np
W = os.path.expanduser('~/workspace')
def rd(p):
    with open(p, encoding='utf-8', errors='replace') as f: return f.read()

# 1 主面板/bs/turn 止日与末日覆盖
d = np.load(f'{W}/18w-work/data/cache_full5_v2.npz', allow_pickle=True)
b = np.load(f'{W}/18w-work/bs_aligned_v2.npz', allow_pickle=True)
t = np.load(f'{W}/18w-work/turn_aligned_v2.npz', allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(x) for x in d['syms']]
print(f"PANEL {days[0]}..{days[-1]} T={len(days)} N={len(syms)} keys={sorted(d.files)}")
print(f"BS keys={sorted(b.files)} days_end={str(b['days'][-1])[:10]} TURN keys={sorted(t.files)} days_end={str(t['days'][-1])[:10]}")
C = d['C'].astype(float); isST = b['isST'].astype(bool)
amt = b['amt'].astype(float); cbs = b['close_bs'].astype(float); turn = t['turn'].astype(float)
print(f"LASTDAY {days[-1]} C_finite={int(np.isfinite(C[-1]).sum())} isST_true={int(isST[-1].sum())} "
      f"amt_finite={int(np.isfinite(amt[-1]).sum())} close_bs_finite={int(np.isfinite(cbs[-1]).sum())} "
      f"turn_finite={int(np.isfinite(turn[-1]).sum())} /{len(syms)}")
both = np.isfinite(C[-1]) & np.isfinite(cbs[-1]) & (cbs[-1] > 0)
ratio = C[-1][both] / cbs[-1][both]
print(f"RATIO_LASTDAY C/close_bs n={int(both.sum())} median={np.median(ratio):.6f} "
      f"share_|r-1|<0.001={float((np.abs(ratio-1)<0.001).mean()):.4f} min={ratio.min():.4f} max={ratio.max():.4f}")
assert days[-1] == '2026-12-08' and len(syms) == 3446

# 2 合并csv延段逐字段非空 (12-01..12-14)
FIELDS = ['open','close','volume','amount','prev_close','isST','turnover']
cov = {}
with gzip.open(f'{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz','rt',encoding='utf-8') as f:
    for x in csv.DictReader(f):
        if x['date'] >= '2026-12-01':
            c = cov.setdefault(x['date'], {'rows':0,'src':{}})
            c['rows'] += 1; c['src'][x['source']] = c['src'].get(x['source'],0)+1
            for k in FIELDS: c[k] = c.get(k,0) + (x[k] != '')
            c['isST1'] = c.get('isST1',0) + (x['isST'] == '1')
for k in sorted(cov):
    c = cov[k]
    print(f"CSV {k} rows={c['rows']} " + " ".join(f"{f}_nn={c[f]}" for f in FIELDS) +
          f" isST1={c['isST1']} src={c['src']}")
ext = [k for k in cov if k > '2026-12-08']
assert ext == ['2026-12-09','2026-12-10','2026-12-11','2026-12-14']
assert all(cov[k]['isST'] == 0 and cov[k]['amount'] == 0 and cov[k]['turnover'] == 0 for k in ext)

# 3 gap原始文件字段
for gp in ['gap_sina.csv','gap_20261214.csv']:
    with open(f'{W}/data-3y/{gp}', encoding='utf-8') as f:
        r = list(csv.DictReader(f)); cols = list(r[0].keys())
    print(f"GAP {gp} rows={len(r)} dates={sorted(set(x['date'] for x in r))} cols={cols} "
          f"has_isST={'isST' in cols} has_amount={'amount' in cols} has_turnover={'turnover' in cols}")

# 4 通道脚本证据(只读grep, 不执行联网)
col = rd(f'{W}/data-3y/collect_3y.py')
print(f"COLLECT sina_kline={'CN_MarketData.getKLineData' in col} gap_cols_8={'volume_shares' in col} "
      f"merge_blanks_amt_isST_turn={'\"\", \"\", \"\"' in col or chr(34)+chr(34) in col} stop403_429={'403, 429' in col}")
inc_p = f'{W}/goals/goal/hidden_files/daily_increment_20261214.py'
inc = rd(inc_p) if os.path.exists(inc_p) else ''
print(f"INCREMENT exists={bool(inc)} blanks_amt_isST_turn={'amount/isST/turnover 留空' in inc}")
align = rd(f'{W}/18w-work/03_align_bs.py')
print(f"ALIGN_BS baostock={'baostock' in align} src=daily_bs.parquet cols=date,code,close,amount,isST "
      f"no_network={'No network' in align}")
try:
    import pyarrow  # noqa
    pq = 'readable'
except Exception as e:
    pq = f'UNREADABLE({type(e).__name__}: no pyarrow/fastparquet)'
for p in ['18w-work/data/daily_bs.parquet','.crawl-tmp/run/zt/data/zt_2026.parquet',
          '.crawl-tmp/run/fflow_hist/data/s0_fflow_sina_2026.parquet']:
    fp = f'{W}/{p}'
    print(f"PARQUET {p} exists={os.path.exists(fp)} bytes={os.path.getsize(fp) if os.path.exists(fp) else 0} {pq}")

# 5 Cf/valid冻结定义(2742) + CAP的liqa源
r2742 = rd(f'{W}/helper2746_2750/base/2742_中盘CAP修正__run.py')
print(f"CF_DEF Cf=C.copy+ffill={'Cf=C.copy()' in r2742} valid=finiteC&~bad|R|>0.25={'valid=np.isfinite(C)&~bad' in r2742} "
      f"CAP_new=close_bs[s-1]*liqaShare={'CAP_NEW[1:]=close_bs[:-1]*liqa[1:]' in r2742}")
mx = ''
with gzip.open(f'{W}/18w-work/data/fin_bs.csv.gz','rt',encoding='utf-8') as f:
    for x in csv.DictReader(f):
        if x.get('pubDate','') > mx: mx = x['pubDate']
print(f"FIN_BS liqaShare max_pubDate={mx} (PIT前填, 延段CAP只差close_bs[s-1]延段值)")

# 6 爬虫目录只读盘点: 含amount/turnover/isST的draft脚本 + data落盘
draft = f'{W}/.crawl-tmp/fixes/draft'
hits = {}
for fn in sorted(os.listdir(draft)):
    if fn.endswith('.py'):
        s = rd(os.path.join(draft, fn))
        h = [k for k in ('isST','amount','turnover') if k in s]
        if h: hits[fn] = h
print(f"CRAWL_DRAFT field_hits={hits}")
for sub in sorted(os.listdir(f'{W}/.crawl-tmp/run')):
    dp = f'{W}/.crawl-tmp/run/{sub}/data'
    if os.path.isdir(dp):
        fs = [(f, os.path.getsize(os.path.join(dp,f))) for f in sorted(os.listdir(dp))]
        print(f"CRAWL_DATA {sub} files={fs}")

# 7 逐字段判定(通道结论, 非数据)
rows = [
 ("isST", "延段0/12766行", "本地无延段源; 历史源=baostock daily_bs.parquet(止12-08对齐,本机parquet不可读); 新浪K线无此字段; 爬虫draft无isST",
  "FAIL_CLOSED维持"),
 ("amount/amt", "延段0/12766行", "历史源=bs amt(baostock); 新浪K线无amount; zt/fflow/board draft含amount但为涨停池/资金流/板块口径且落盘parquet不可读/空, 非全市场日线amt",
  "FAIL_CLOSED维持"),
 ("Cf(前复权C前填)", "延段无qfq C; 仅新浪不复权close", "末日C/close_bs中位见上; 延段除权除息未知, 不复权close冒充Cf未核实; 历史源=cache C(qfq)",
  "FAIL_CLOSED维持"),
 ("valid(finiteC&|R|<=0.25)", "延段不可判(依赖Cf链)", "由Cf派生, 无独立源; 用不复权close算R会在除权日误判, 未核实",
  "FAIL_CLOSED维持"),
 ("turnover", "延段0/12766行", "历史源=turn_aligned_v2(止12-08); 新浪K线无; zt hs/board f8含turnover但口径/覆盖非全市场日线且落盘不可读/空",
  "FAIL_CLOSED维持"),
]
for f, cov_s, src, verdict in rows:
    print(f"FIELD {f} coverage={cov_s} source={src} verdict={verdict}")
print("ACCEPTANCE 解除fail-closed须同时: (1)延段每交易日isST+isST_source全覆盖有行股(未知不填False) "
      "(2)amt/turnover同口径(元/turn原单位)全覆盖 (3)qfq C或复权因子链可复算Cf且与12-08锚点连续性抽检通过 "
      "(4)valid按冻结定义由Cf重算并打印剔除数 (5)close_bs延段齐备供CAP_new (6)漏斗/来源/时点入账, 403/429停手记录; "
      "任一缺失维持BLOCKED, 已BLOCKED行永不转正式")
print("formal_pass=0 trials=0_new paper_only=1 no_network=1")
print("ASSERT OK")
