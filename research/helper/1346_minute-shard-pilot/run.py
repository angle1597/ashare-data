#!/usr/bin/env python3
"""1346 分钟数据分片补源试点: HF 1min 信号票子集量级核算 (只读本地, 不下载/不联网).

口径 (冻结引擎 helper981, 0 新参数, 试次=1 次量级核算):
- HF 可用窗: 入场日 2021-01-04..2026-08-07 (1337/TODO第3项: 数据集止 2026-08-07,
  试点 73只/93650股日 至 2026-08-06, 原始约35GB, 单文件上限40MB -- 均为 TODO 自报, 未在本机全量核实).
- W4 信号票: w4_events 事件 (前日涨停+~LU[en-2]+rp60<=0.5+次日开盘比[0.96,0.97]);
  另报带前候选 (同条件去开盘带) 作漏斗.
- 冷门信号票: maskA 候选 (信号日 s, 入场 t=s+1 收盘买); 分全部候选 / 门开(above[s])候选 /
  30seeds 实际入场并集 三层.
- 股日三种范围: narrow=入场日; practical=W4[en-1,en,en+1] / 冷门[入场,入场+10] 去重;
  fullhist=并集票在 HF 窗内全部有交易日 (面板 traded).
- 行数: 股日 x 240 根/日 (A股 1min 常规根数假设; 241 根敏感性并列, HF 实际根数未核实).
- 字节三锚: (1) 35GB 按票数/股日比例缩放 (2) 本地 hf_m5 parquet 实测 B/行 x 1min行数
  (3) 日聚合表 1行/股日 x 同 B/行 (03项交付形态). 分片数=ceil(字节/40MB), 40MB=40,000,000B.
- 缺口: 2026-08-08..2026-12-11 入场信号量 (HF 补不了) + 若延伸所需股日/行数.
面板 helper942 至 2026-12-11; 2026-12-09..11 isST占位/amount缺失未核实 (缺口段信号计数受此影响).
"""
import importlib.util, math, os, warnings
warnings.filterwarnings('ignore')
import numpy as np

spec = importlib.util.spec_from_file_location('h981', os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
p = h.Panel(os.path.expanduser('~/workspace/helper942/cache_full5_v3_ext.npz'),
            os.path.expanduser('~/workspace/helper942/bs_aligned_v3_ext.npz'))

A = p.di['2021-01-04']; HF = p.di['2026-08-07']; END = p.T - 1
print(f"WINDOW hf_entry={p.days[A]}..{p.days[HF]} hf_days={HF-A+1} gap_entry={p.days[HF+1]}..{p.days[END]} gap_days={END-HF}")
print(f"PANEL days={p.days[0]}..{p.days[END]} T={p.T} N={p.N} main={int(p.main.sum())}")

# ---- 本地分钟样本锚 (hf_backfill 单只) ----
m5 = os.path.expanduser('~/workspace/.crawl-tmp/run/hf_backfill/data/hf_m5_s00.parquet')
auc = os.path.expanduser('~/workspace/.crawl-tmp/run/hf_backfill/data/hf_auc_s00.parquet')
M5_ROWS, AUC_ROWS = 66407, 1356  # 1337 output.txt 实测
m5_b = os.path.getsize(m5); auc_b = os.path.getsize(auc)
BPR = m5_b / M5_ROWS
print(f"ANCHOR_LOCAL m5_bytes={m5_b} m5_rows={M5_ROWS} bytes_per_row={BPR:.2f} "
      f"m5_rows_per_auc_day={M5_ROWS/AUC_ROWS:.2f} auc_bytes={auc_b} auc_rows={AUC_ROWS} auc_bytes_per_row={auc_b/AUC_ROWS:.2f}")

# ---- 全量参照 (面板实算) ----
full_sd = int((p.traded[A:HF+1] & p.main[None, :]).sum())
print(f"FULL main_traded_stockdays_hfwindow={full_sd} per_sym={full_sd/int(p.main.sum()):.1f} "
      f"rows240={full_sd*240} hf_raw_35GB_per_sym_MB={35e9/int(p.main.sum())/1e6:.2f} "
      f"hf_raw_bytes_per_row240={35e9/(full_sd*240):.2f} shards40MB_full={math.ceil(35e9/40e6)}")
print(f"PILOT03 todo_reported syms=73 stockdays=93650 per_sym={93650/73:.1f} "
      f"share_of_full_stockdays={93650/full_sd:.4f} (TODO自报,未在本机核实)")

def uniq_sd(pairs):
    s = set(pairs); return len(s), len({i for _, i in s})

def report_scope(name, pairs):
    sd, ns = uniq_sd(pairs)
    rows = sd * 240
    b_hf = 35e9 * sd / full_sd
    b_loc = rows * BPR
    b_agg = sd * BPR
    print(f"SCOPE {name} syms={ns} stockdays={sd} rows240={rows} rows241={sd*241} "
          f"MB_hfscaled={b_hf/1e6:.1f} shards_hf={math.ceil(b_hf/40e6)} "
          f"MB_localBPR={b_loc/1e6:.1f} shards_local={math.ceil(b_loc/40e6)} "
          f"MB_dailyagg={b_agg/1e6:.2f} shards_agg={math.ceil(b_agg/40e6)}")
    return sd, ns

# ---- W4 漏斗 ----
w4_cand, w4_ev = [], []
for en in range(max(A, 2), HF + 1):
    cnd = np.where(p.LU[en-1] & ~p.LU[en-2] & p.main & p.valid[en-1] & ~p.ISST[en-1]
                   & (p.Cf[en-1] >= 3) & np.isfinite(p.rp60[en-1]) & (p.rp60[en-1] <= 0.5))[0]
    w4_cand += [(en, int(i)) for i in cnd]
by = h.w4_events(p, A, HF + 1)  # en<=HF (引擎 range(a,b) 入场 en<b)
w4_ev = [(en, i) for en, lst in by.items() for i, op, x in lst]
print(f"FUNNEL_W4 cand_stockdays={len(w4_cand)} cand_syms={len({i for _,i in w4_cand})} "
      f"events={len(w4_ev)} event_syms={len({i for _,i in w4_ev})} event_days={len(by)} "
      f"fill={len(w4_ev)/len(w4_cand):.4f}")

# ---- 冷门漏斗 (信号日 s=A-1..HF-1, 入场 t=s+1<=HF) ----
cold_all, cold_gate = [], []
for s in range(A - 1, HF):
    idx = np.where(p.maskA[s])[0]
    cold_all += [(s + 1, int(i)) for i in idx]
    if p.above[s]:
        cold_gate += [(s + 1, int(i)) for i in idx]
print(f"FUNNEL_COLD cand_entry_stockdays={len(cold_all)} cand_syms={len({i for _,i in cold_all})} "
      f"gate_entry_stockdays={len(cold_gate)} gate_syms={len({i for _,i in cold_gate})}")
picks = set()
for sd_ in range(30):
    _, tr = h.run_cold(p, A, HF, 0.005, sd_)
    picks |= {(en, i) for en, x, i, r, c in tr}
print(f"FUNNEL_COLD_PICKS30 entries={len(picks)} syms={len({i for _,i in picks})} (30seeds并集,含占用抽签差异)")

# ---- 并集范围 ----
w4_narrow = w4_ev
w4_prac = [(d, i) for en, i in w4_ev for d in (en - 1, en, en + 1) if A <= d <= HF]
cold_narrow = cold_gate
cold_prac = [(d, i) for t, i in cold_gate for d in (t, t + 10) if d <= HF]
report_scope('W4_events_narrow', w4_narrow)
report_scope('W4_events_practical_pm1', w4_prac)
report_scope('COLD_gatecand_narrow', cold_narrow)
report_scope('COLD_gatecand_practical_entry_exit', cold_prac)
report_scope('UNION_narrow', w4_narrow + cold_narrow)
report_scope('UNION_practical', w4_prac + cold_prac)
report_scope('UNION_picks30_narrow', w4_narrow + list(picks))
union_syms = sorted({i for _, i in w4_ev} | {i for _, i in cold_gate})
fullhist = [(t, i) for i in union_syms for t in range(A, HF + 1) if p.traded[t, i]]
report_scope('UNION_fullhist_per_sym', fullhist)
picks_syms = sorted({i for _, i in w4_ev} | {i for _, i in picks})
report_scope('UNION_picks30_fullhist', [(t, i) for i in picks_syms for t in range(A, HF + 1) if p.traded[t, i]])
print(f"UNION syms_gate={len(union_syms)} syms_picks30={len(picks_syms)} "
      f"overlap_w4_coldgate={len({i for _,i in w4_ev} & {i for _,i in cold_gate})}")

# ---- 2026-08-08 后缺口 (HF 补不了) ----
by_gap = h.w4_events(p, HF + 1, END)  # 入场 en in (HF, END)
gap_w4 = [(en, i) for en, lst in by_gap.items() for i, op, x in lst]
gap_cold = []
for s in range(HF, END):
    if p.above[s]:
        gap_cold += [(s + 1, int(i)) for i in np.where(p.maskA[s])[0]]
gap_union = set(gap_w4) | set(gap_cold)
print(f"GAP entry_days={END-HF} w4_events={len(gap_w4)} w4_syms={len({i for _,i in gap_w4})} "
      f"cold_gate_cand={len(gap_cold)} cold_syms={len({i for _,i in gap_cold})} "
      f"union_stockdays={len(gap_union)} union_syms={len({i for _,i in gap_union})} "
      f"rows240={len(gap_union)*240} MB_localBPR={len(gap_union)*240*BPR/1e6:.1f}")
gap_full_sd = int((p.traded[HF+1:END+1] & p.main[None, :]).sum())
print(f"GAP_FULL main_traded_stockdays={gap_full_sd} rows240={gap_full_sd*240} "
      f"MB_hfscaled={35e9*gap_full_sd/full_sd/1e6:.0f} (全市场缺口量级; 12-09..11 isST占位未核实)")
# 逐年信号量 (HF窗内)
for y in range(2021, 2027):
    w = sum(1 for en, i in w4_ev if p.days[en][:4] == str(y))
    c = sum(1 for t, i in cold_gate if p.days[t][:4] == str(y))
    print(f"YEAR {y} w4_events={w} cold_gate_cand={c}")
print("DONE1346 trials=1 sizing_only no_download no_network")
