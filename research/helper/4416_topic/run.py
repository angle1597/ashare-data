#!/usr/bin/env python3
"""4416 ST判定时点核对(formal_pass=0,核对任务非策略候选)。
口径: 面板cache_full5_v2(1500x3446,2020-09-28..2026-12-08)+bs_aligned_v2.isST
(逐日点时ST标记,来源未核实,形似baostock isST); 当前状态=meta.csv现名/终名含'ST'
(名称为现名非点时名,4415已记)。对照: 若用当前ST状态过滤全部历史 vs 逐日isST,
误判股票数/股票-日数/入选池(price>=3&成交)差异。抽样: 窗口内曾ST池按symbol
排序,default_rng(4416)无放回抽20。4415漏洞复核: 退市eligible股最后60成交日内
曾ST但最后成交日非ST数。成本0.5%/T+1/涨跌停/五线分半: 本项为字段核对,
无交易无收益,故不适用(写明而非编造);trial_count=1,不扫参。本地only,不联网。"""
import csv, hashlib, warnings
warnings.filterwarnings("ignore")
import numpy as np
W = '/home/hatch/workspace/18w-work'
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()[:16]
print('SHA cache_full5_v2', sha(f'{W}/data/cache_full5_v2.npz'),
      'bs_aligned_v2', sha(f'{W}/bs_aligned_v2.npz'), 'meta', sha(f'{W}/data/meta.csv'))
d = np.load(f'{W}/data/cache_full5_v2.npz'); C, V = d['C'].astype(float), d['V'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]; T, N = C.shape
b = np.load(f'{W}/bs_aligned_v2.npz'); isST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
meta = {r['code'].replace('.', ''): r for r in csv.DictReader(open(f'{W}/data/meta.csv'))}
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
print(f'PANEL T={T} N={N} {days[0]}..{days[-1]} trial_count=1 formal_pass=0')

# ---- 全库漏斗: 曾ST / 当前ST(meta现名) / 末日isST ----
ever_st = isST.any(0)
cur_name_st = np.array(['ST' in meta[s]['name'] if s in meta else False for s in syms])
in_meta = np.array([s in meta for s in syms])
last_idx = np.array([T - 1 - int(np.argmax(traded[::-1, j])) if traded[:, j].any() else -1
                     for j in range(N)])
st_at_last = np.array([isST[last_idx[j], j] if last_idx[j] >= 0 else False for j in range(N)])
print(f'FUNNEL cols={N} in_meta={in_meta.sum()} not_in_meta={(~in_meta).sum()} '
      f'ever_ST_PIT={ever_st.sum()} current_name_ST={cur_name_st.sum()} isST_at_last_traded={st_at_last.sum()}')
print(f'MISMATCH ever_ST_but_current_nonST={int((ever_st & ~cur_name_st).sum())} '
      f'current_ST_but_never_ST_PIT={int((cur_name_st & ~ever_st).sum())} '
      f'current_name_vs_isST_at_last_disagree={int((cur_name_st != st_at_last).sum())} '
      f'(of which in_meta={int(((cur_name_st != st_at_last) & in_meta).sum())})')
# 用当前状态过滤全部历史的股票-日误判(仅成交日)
cur_b = np.broadcast_to(cur_name_st, (T, N))
false_excl = traded & (~isST) & cur_b    # 当时非ST被当前ST误删历史
false_incl = traded & isST & (~cur_b)    # 当时ST被当前非ST误纳入
print(f'STOCKDAYS traded={int(traded.sum())} PIT_ST_traded={int((traded & isST).sum())} '
      f'false_exclude_hist={int(false_excl.sum())} false_include_ST={int(false_incl.sum())} '
      f'total_misjudged={int(false_excl.sum() + false_incl.sum())} '
      f'({(false_excl.sum()+false_incl.sum())/traded.sum()*100:.2f}% of traded)')
# 入选池差异(price>=3 & 成交 & 非ST): PIT vs 当前
pool_pit = traded & (~isST) & (C >= 3); pool_cur = traded & (~cur_b) & (C >= 3)
print(f'POOL price>=3 PIT_stockdays={int(pool_pit.sum())} current_stockdays={int(pool_cur.sum())} '
      f'PIT_only={int((pool_pit & ~pool_cur).sum())} current_only_ST_leak={int((pool_cur & ~pool_pit).sum())}')
# isST字段自检: 转换次数/在无成交日变化
trans = isST[1:] != isST[:-1]
print(f'ISST transitions_total={int(trans.sum())} stocks_with_transition={int(trans.any(0).sum())} '
      f'max_transitions_one_stock={int(trans.sum(0).max())} '
      f'transitions_on_nontraded_day={int((trans & ~traded[1:]).sum())} '
      f'isST_true_on_nontraded={int((isST & ~traded).sum())}')

# ---- 4415漏洞复核: 退市股退市整理期摘帽 ----
delisted = {s: r for s, r in meta.items() if r['outDate'] and r['status'] == '0'}
idx = {s: j for j, s in enumerate(syms)}
elig, hole = [], 0
for s in sorted(delisted):
    if s not in idx: continue
    t = np.where(traded[:, idx[s]])[0]
    if len(t) == 0 or delisted[s]['outDate'] < days[0]: continue
    elig.append(s)
    last60 = t[-60:]
    if isST[last60, idx[s]].any() and not isST[t[-1], idx[s]]: hole += 1
print(f'DELIST4415 eligible={len(elig)} ST_in_last60td_but_nonST_at_last={hole} '
      f'nonST_at_last_total={int(sum(1 for s in elig if not isST[np.where(traded[:,idx[s]])[0][-1], idx[s]]))}')

# ---- 确定性抽20只(曾ST池) ----
pool = sorted(syms[j] for j in range(N) if ever_st[j])
rng = np.random.default_rng(4416)
sample = sorted(rng.choice(np.array(pool), size=20, replace=False).tolist())
print(f'SAMPLE pool_ever_ST={len(pool)} rng=4416 n=20: {" ".join(sample)}')
n_diff = 0
for s in sample:
    j = idx[s]; t = np.where(traded[:, j])[0]
    st_days = int((isST[t, j]).sum()); nonst_days = int(len(t) - st_days)
    cur = bool(cur_name_st[j])
    # 差异定义: 当前状态与任一历史成交日PIT状态不一致
    diff = (cur and nonst_days > 0) or ((not cur) and st_days > 0)
    n_diff += diff
    st_t = t[isST[t, j]]
    span = f'{days[st_t[0]]}..{days[st_t[-1]]}' if len(st_t) else 'none'
    print(f'  {s} name={meta[s]["name"] if s in meta else "NOT_IN_META"} curST={int(cur)} '
          f'traded={len(t)} PIT_ST_days={st_days} PIT_nonST_days={nonst_days} '
          f'ST_span={span} transitions={int(trans[:, j].sum())} '
          f'isST_at_last={int(st_at_last[j])} DIFF={int(diff)}')
print(f'SAMPLE_DIFF {n_diff}/20 stocks where current-status filter misjudges some history')
for j, s in enumerate(syms):
    if (cur_name_st[j] != st_at_last[j]) or (cur_name_st[j] and not ever_st[j]):
        print(f'DISAGREE {s} name={meta[s]["name"] if s in meta else "NOT_IN_META"} '
              f'outDate={meta[s]["outDate"] if s in meta else "?"} curST={int(cur_name_st[j])} '
              f'ever_ST={int(ever_st[j])} last_traded={days[last_idx[j]] if last_idx[j] >= 0 else "NEVER"}')
print('NOTE cost0.5/T+1/limit/five-line: N/A field audit, no trades, formal_pass=0')
