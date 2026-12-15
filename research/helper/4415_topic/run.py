#!/usr/bin/env python3
"""4415 退市股处理核对: 抽10只退市股核对退市前最后价格与收益记账, 写明漏洞.
本地数据 only, 不联网. 退市身份以 meta.csv status=0/outDate 为准 (来源未核实, 见 report).
确定性抽样: eligible 按 symbol 排序, np.random.default_rng(4415).choice 无放回抽10.
formal_pass=0 (核对任务, 非策略).
"""
import csv, gzip, json
from datetime import date
import numpy as np

SEED = 4415
META = '/home/hatch/workspace/18w-work/data/meta.csv'
PANEL = '/home/hatch/workspace/18w-work/data/cache_full5_v2.npz'
BS = '/home/hatch/workspace/18w-work/bs_aligned_v2.npz'
CSV3Y = '/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'

meta = list(csv.DictReader(open(META)))
delisted = {r['code'].replace('.', ''): r for r in meta if r['outDate'] and r['status'] == '0'}

d = np.load(PANEL, allow_pickle=False)
C, V = d['C'].astype(float), d['V'].astype(float)
days = [str(x)[:10] for x in d['days']]
syms = [str(s) for s in d['syms']]
idx = {s: i for i, s in enumerate(syms)}
bs = np.load(BS, allow_pickle=False)
isST, close_bs = bs['isST'], bs['close_bs'].astype(float)
assert [str(x)[:10] for x in bs['days']] == days and [str(s) for s in bs['syms']] == syms

traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
print(f'panel {C.shape} {days[0]}..{days[-1]} syms={len(syms)} meta_rows={len(meta)} '
      f'meta_not_in_panel={sum(1 for r in meta if r["code"].replace(".","") not in idx)} '
      f'panel_not_in_meta={len(syms)-sum(1 for s in syms if any(r["code"].replace(".","")==s for r in meta))}')
print(f'funnel: meta status0+outDate={len(delisted)}')

# --- eligible: 在面板内, outDate 落在面板窗口内, 面板内至少有1个成交日 ---
elig, excl = [], {'not_in_panel': 0, 'out_before_window': 0, 'out_after_window': 0, 'no_traded_day': 0}
for s in sorted(delisted):
    out = delisted[s]['outDate']
    if s not in idx: excl['not_in_panel'] += 1; continue
    if out < days[0]: excl['out_before_window'] += 1; continue
    if out > days[-1]: excl['out_after_window'] += 1; continue
    if not traded[:, idx[s]].any(): excl['no_traded_day'] += 1; continue
    elig.append(s)
print(f'eligible={len(elig)} excl={excl}')

# --- 全体 eligible 的结构性核对 (非抽样) ---
gaps, post_out_rows, last_close_all, zero_vol_tail = [], 0, [], 0
for s in elig:
    i, out = idx[s], delisted[s]['outDate']
    t = np.where(traded[:, i])[0]
    last = t[-1]
    gaps.append((date.fromisoformat(out) - date.fromisoformat(days[last])).days)
    post_out_rows += int(sum(1 for tt in t if days[tt] > out))
    last_close_all.append(C[last, i])
    # 最后成交日之后仍有 finite close 但 volume=0/NaN 的行 (停牌填充?)
    tail = np.isfinite(C[last + 1:, i])
    zero_vol_tail += int(tail.sum())
gaps, last_close_all = np.array(gaps), np.array(last_close_all)
print(f'all-elig last_traded->outDate gap days: min={gaps.min()} med={np.median(gaps):.0f} '
      f'max={gaps.max()} gap<0(last after out)={int((gaps<0).sum())} gap>60={int((gaps>60).sum())}')
print(f'all-elig traded rows AFTER outDate total={post_out_rows}; '
      f'finite-close rows after last traded day total={zero_vol_tail}')
print(f'all-elig last close (panel, rough-adj?): med={np.median(last_close_all):.3f} '
      f'<1yuan={int((last_close_all<1).sum())}/{len(elig)} <0.5={int((last_close_all<0.5).sum())} '
      f'min={last_close_all.min():.3f} max={last_close_all.max():.3f}')

# --- 确定性抽10 ---
rng = np.random.default_rng(SEED)
sample = sorted(rng.choice(np.array(elig), size=10, replace=False).tolist())
print(f'\nseed={SEED} sample10={sample}')

# data-3y 不复权价对照 (仅 last_date>=2023-12-12 的抽样股)
want = {s: None for s in sample}
with gzip.open(CSV3Y, 'rt') as f:
    for row in csv.DictReader(f):
        if row['symbol'] in want:
            want[row['symbol']] = row  # 文件按日期升序, 最后一行=最后日期

print('\n=== 抽样10只逐只核对 ===')
rows = []
for s in sample:
    i, m = idx[s], delisted[s]
    t = np.where(traded[:, i])[0]
    last = t[-1]
    def back(k):  # 最后成交日前第k个成交日 (含最后日为0)
        j = t[max(0, len(t) - 1 - k)]
        return days[j], C[j, i]
    d60, c60 = back(60); d20, c20 = back(20); d5, c5 = back(5)
    lc = C[last, i]
    gap = (date.fromisoformat(m['outDate']) - date.fromisoformat(days[last])).days
    post = int(sum(1 for tt in t if days[tt] > m['outDate']))
    tail_finite = int(np.isfinite(C[last + 1:, i]).sum())
    csv_row = want[s]
    csv_txt = (f"csv3y_last={csv_row['date']} close={csv_row['close']} vol={csv_row['volume']}"
               if csv_row else 'csv3y: 窗口内无行(最后成交早于2023-12-12或无数据,未核实)')
    # 三种记账: 入场=最后成交日前60个成交日收盘
    r_ffill = lc / c60 - 1          # ffill冻结在最后价 (本地回测 Cf/R=0 口径)
    r_zero = -1.0                   # 退市归零
    # 剔除口径: 退出日无有限价 -> 整笔丢弃 (收益不计, 等效于从样本消失)
    rows.append(dict(sym=s, name=m['name'], out=m['outDate'], last=days[last], lc=lc,
                     r_ffill=r_ffill, gap=gap))
    print(f"{s} {m['name']} outDate={m['outDate']} status={m['status']} "
          f"last_traded={days[last]} gap_out_minus_last={gap}d post_out_traded_rows={post} "
          f"tail_finite_close_rows={tail_finite}")
    print(f"   panel_close: -60td {d60}={c60:.3f}  -20td {d20}={c20:.3f}  -5td {d5}={c5:.3f}  "
          f"last={lc:.3f}  last_vol={V[last,i]:.0f} isST_last={bool(isST[last,i])} "
          f"close_bs_last={close_bs[last,i]:.3f}")
    print(f"   ret -60td->last={r_ffill*100:.1f}%  -20td->last={(lc/c20-1)*100:.1f}%  "
          f"-5td->last={(lc/c5-1)*100:.1f}%  | 记账: ffill冻结={r_ffill*100:.1f}% 归零=-100% 剔除=不计")
    print(f"   {csv_txt}")

rf = np.array([r['r_ffill'] for r in rows])
print(f"\n抽样10只 -60td->last (ffill口径): median={np.median(rf)*100:.1f}% mean={rf.mean()*100:.1f}% "
      f"min={rf.min()*100:.1f}% max={rf.max()*100:.1f}% 亏>50%={int((rf<-0.5).sum())}/10")
print(f"同10只若归零记账: 每笔-100%; 若剔除记账: 10笔全部从样本消失, 组合收益被系统性抬高(方向确定,幅度取决于权重,未核实)")
print('formal_pass=0')

# --- 补充: 尾部finite行是否冻结价; panel无meta的49只 ---
frozen = moved = 0
for s in elig:
    i = idx[s]; t = np.where(traded[:, i])[0]; last = t[-1]
    tail = C[last + 1:, i]; tail = tail[np.isfinite(tail)]
    frozen += int((np.abs(tail - C[last, i]) < 1e-9).sum())
    moved += int((np.abs(tail - C[last, i]) >= 1e-9).sum())
meta_syms = {r['code'].replace('.', '') for r in meta}
no_meta = [s for s in syms if s not in meta_syms]
no_meta_traded_end = sum(1 for s in no_meta if traded[-1, idx[s]])
print(f'tail finite rows: frozen_at_last_close={frozen} moved={moved}')
print(f'panel_not_in_meta={len(no_meta)} of which traded_on_last_panel_day={no_meta_traded_end} '
      f'example={no_meta[:5]} (退市身份未核实)')
nm_last = []
for s in no_meta:
    t = np.where(traded[:, idx[s]])[0]
    nm_last.append(days[t[-1]] if len(t) else 'never')
print(f'panel_not_in_meta last_traded range={min(nm_last)}..{max(nm_last)} never_traded={nm_last.count("never")}')
