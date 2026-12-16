#!/usr/bin/env python3
"""5407 剔真实ST核对: ST起止日期来源与缺口期(2026-12-09后)对结论的影响上界.
来源链(本地可追溯): daily_bs.parquet(Baostock日线,03_align_bs.py注释) isST列
 -> 03_align_bs.py 对齐到(days,syms)网格 -> bs_aligned*.npz bool矩阵.
关键: 对齐脚本 isST=np.zeros(bool) 初始化, 无行格默认False(与真实非ST不可区分).
厂商(Baostock)isST口径/生效时点: 本地无文档, 未核实. 真实戴帽/摘帽公告日: 本地无, 未核实.
缺口期: data-3y csv.gz 2026-12-09..12-16 新浪补数行 isST/amount留空(接口无字段),
面板 bs_aligned_9y 止2026-12-08. 本项只量化误纳上界, 不编造替代数据, 不前填冒充真值.
formal_pass=0."""
import csv, gzip, os
from collections import Counter, defaultdict
import numpy as np

W = os.path.expanduser("~/workspace")
b = np.load(f"{W}/18w-work/bs_aligned_9y.npz")
isST, amt = b["isST"].astype(bool), b["amt"].astype(float)
days = [str(x)[:10] for x in b["days"]]; syms = [str(s) for s in b["syms"]]
d = np.load(f"{W}/18w-work/data/cache_full5_9y.npz")
C, V = d["C"].astype(float), d["V"].astype(float)
assert list(d["days"].astype(str)) == days or [str(x)[:10] for x in d["days"]] == days
assert [str(s) for s in d["syms"]] == syms
T, N = isST.shape
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
print(f"panel bs_aligned_9y T={T} N={N} {days[0]}..{days[-1]}")
print(f"funnel grid={T*N} traded={int(traded.sum())} ST_cells={int(isST.sum())} "
      f"ST&traded={int((isST&traded).sum())} ST_share_traded={(isST&traded).sum()/traded.sum():.4f} "
      f"ST_share_grid={isST.mean():.4f}")
print(f"syms ever_ST={int(isST.any(0).sum())} ST_firstday={int(isST[0].sum())} ST_lastday({days[-1]})={int(isST[-1].sum())}")
# 默认False暴露: 成交但amt缺失(疑无daily_bs行)且isST=False
sus = traded & ~np.isfinite(amt)
print(f"default_false_exposure traded&amt_nan={int(sus.sum())} of_traded={sus.sum()/traded.sum():.4f} "
      f"of_which_isST_true={int((sus&isST).sum())} (amt缺失格isST恒False则与无行默认False相容)")
print(f"isST&~traded={int((isST&~traded).sum())}")

print("\n== by year (traded ST share) ==")
years = np.array([int(x[:4]) for x in days])
for y in sorted(set(years.tolist())):
    m = years == y
    print(f"{y}: days={int(m.sum())} traded={int(traded[m].sum())} ST&traded={int((isST[m]&traded[m]).sum())} "
          f"share={(isST[m]&traded[m]).sum()/max(traded[m].sum(),1):.4f} ST_syms_yearday_last={int(isST[np.where(m)[0][-1]].sum())}")

# 转换: 原始翻转 + 相邻成交日转换 + 翻转->首个成交新状态滞后 (对照5340 v2口径)
raw_dai = raw_zhai = 0; lags_d, lags_z = [], []; trans_d = trans_z = 0
dec_dai = Counter(); dai_by_month = Counter()
for j in range(N):
    flips = np.where(isST[1:, j] != isST[:-1, j])[0] + 1
    for idx, t in enumerate(flips):
        end = flips[idx+1] if idx+1 < len(flips) else T
        cand = np.where(traded[t:end, j] & (isST[t:end, j] == isST[t, j]))[0]
        lag = int(cand[0]) if len(cand) else None
        if isST[t, j]:
            raw_dai += 1; dai_by_month[days[t][5:7]] += 1
            if lag is not None: lags_d.append(lag)
        else:
            raw_zhai += 1
            if lag is not None: lags_z.append(lag)
    tr = np.where(traded[:, j])[0]
    if len(tr) > 1:
        s = isST[tr, j]
        trans_d += int(((~s[:-1]) & s[1:]).sum()); trans_z += int((s[:-1] & (~s[1:])).sum())
for name, lags in [("dai_mao", lags_d), ("zhai_mao", lags_z)]:
    a = np.array(lags, float)
    print(f"{name}: observable_flips={len(a)} lag_flip_to_first_traded_newstate median={np.median(a):.1f} "
          f"mean={a.mean():.2f} p90={np.percentile(a,90):.1f} max={a.max():.0f} lag0={int((a==0).sum())}")
print(f"raw_flips dai={raw_dai} zhai={raw_zhai} total={raw_dai+raw_zhai}; "
      f"consecutive_traded_transitions dai={trans_d} zhai={trans_z} total={trans_d+trans_z}")
print(f"dai_by_month={dict(sorted(dai_by_month.items()))}")
dec_years = len([y for y in set(years.tolist()) if y < 2026])
print(f"dec_dai_total={dai_by_month['12']} over_decembers_2018_2025={dec_years} "
      f"expected_new_dai_in_6_trading_days~{dai_by_month['12']/dec_years/22*6:.2f} (月均摊假设,仅量级)")

# v2重叠一致性 (5340所用面板)
b2 = np.load(f"{W}/18w-work/bs_aligned_v2.npz")
d2 = [str(x)[:10] for x in b2["days"]]
i0 = days.index(d2[0]); assert days[i0:i0+len(d2)] == d2 and [str(s) for s in b2["syms"]] == syms
mism = int((isST[i0:i0+len(d2)] != b2["isST"].astype(bool)).sum())
print(f"\nv2_overlap {d2[0]}..{d2[-1]} isST_mismatch_cells_vs_9y={mism}")

# 近期ST率 (缺口上界的率假设)
for label, sl in [("2026_ytd", years == 2026), ("last60d", np.arange(T) >= T-60),
                  ("last20d", np.arange(T) >= T-20), ("last_day_2026-12-08", np.arange(T) == T-1)]:
    print(f"ST_rate {label}: traded={int(traded[sl].sum())} ST&traded={int((isST[sl]&traded[sl]).sum())} "
          f"share={(isST[sl]&traded[sl]).sum()/traded[sl].sum():.4f}")

# 缺口期 data-3y csv.gz 实测
gap_dates = ["2026-12-09","2026-12-10","2026-12-11","2026-12-14","2026-12-15","2026-12-16"]
st_last = {syms[j] for j in np.where(isST[-1])[0]}
rows = Counter(); isst_empty = Counter(); amt_empty = Counter()
gap_syms = set(); persist_rows = Counter(); persist_ge3 = Counter(); gap_ge3 = Counter()
path = f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
with gzip.open(path, "rt", newline="") as f:
    for r in csv.DictReader(f):
        dt = r["date"][:10]
        if dt not in gap_dates: continue
        rows[dt] += 1; gap_syms.add(r["symbol"])
        if not (r.get("isST") or "").strip(): isst_empty[dt] += 1
        if not (r.get("amount") or "").strip(): amt_empty[dt] += 1
        try: ge3 = float(r["close"]) >= 3
        except Exception: ge3 = False
        if ge3: gap_ge3[dt] += 1
        if r["symbol"] in st_last:
            persist_rows[dt] += 1
            if ge3: persist_ge3[dt] += 1
tot = sum(rows.values())
print(f"\n== gap 2026-12-09..12-16 (data-3y csv.gz 实测) ==")
for dt in gap_dates:
    print(f"{dt}: rows={rows[dt]} isST_empty={isst_empty[dt]} amount_empty={amt_empty[dt]} "
          f"close>=3={gap_ge3[dt]} syms_ST_on_2026-12-08_present={persist_rows[dt]} (close>=3:{persist_ge3[dt]})")
print(f"gap_total_rows={tot} isST_empty_total={sum(isst_empty.values())} amount_empty_total={sum(amt_empty.values())} "
      f"distinct_syms={len(gap_syms)} trading_days={len(gap_dates)}")
assert tot == 19146 and sum(isst_empty.values()) == tot and sum(amt_empty.values()) == tot

print("\n== 误纳上界 (若把空isST当非ST放行) ==")
print(f"absolute_upper_bound_stock_days={tot} (全部缺口行) distinct_syms={len(gap_syms)}")
for label, sl in [("9y_traded_share", np.ones(T, bool)), ("2026_share", years == 2026),
                  ("last60d_share", np.arange(T) >= T-60), ("last_day_share", np.arange(T) == T-1)]:
    rate = (isST[sl] & traded[sl]).sum() / traded[sl].sum()
    print(f"hist_rate {label}={rate:.4f} expected_ST_stock_days_in_gap={rate*tot:.1f}")
print(f"persistence_scenario_ST_stock_days={sum(persist_rows.values())} "
      f"(假设12-08的{len(st_last)}只ST在缺口期状态不变且有行者; 假设非真值, 摘帽/新戴帽未核实) "
      f"share_of_gap={sum(persist_rows.values())/tot:.4f} close>=3_subset={sum(persist_ge3.values())}")
print(f"single_slot_daily_pick_max_mistaken_picks={len(gap_dates)} (6交易日x1只/日, 上界; "
      f"冷门/低位选股与ST相关, 不可用均匀率折算期望, 未核实)")
print(f"basket_event_absolute_upper_bound_distinct_syms={len(gap_syms)} (公告型候选在缺口期的真实事件数未核实)")
print("paper_0of30_impact: 缺口6日最多新增6条单槽纸面腿(<30, 无法完成验证); "
      "任一腿isST/amount不可核实即污染纸面账; 历史回测面板止2026-12-08不受缺口影响; HOLD维持")
print("source_vendor_caliber=未核实 (Baostock isST定义/生效时点本地无文档) "
      "real_announcement_date=未核实 (本地无戴帽/摘帽公告日)")
print("formal_pass=0 (ST来源与缺口上界审计; 不跑收益, 不改冻结)")
