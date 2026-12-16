#!/usr/bin/env python3
"""HELPER_TODO 4892: 公告窄门六类历史事件率基线 (续4823/4834)
只计数: classified 2021-2026 六类逐年事件数/唯一代码数/月均,
为 2026-12 增量 372 条提供历史分母。不测收益、不扫参。
"""
import glob, os, sys
import pandas as pd

BASE = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified")
# 题目六类 -> 数据实际 category 标签 (以 category_cn 核对, 见下方打印)
MAP = [("restructure", "重组"), ("buyback", "回购"), ("contract", "合同"),
       ("increase", "增持"), ("ctrl_change", "控变"), ("earn_up", "预增")]
DEC2026_GIVEN = 372      # 4823 给定: 12月 raw 14,682 分类得窄门372 (本脚本未复算raw)
DEDUP_GIVEN = 189        # 4823 给定去重审计数; 4834 已核实188条/唯一代码127

files = sorted(glob.glob(os.path.join(BASE, "ann_classified_20??.csv")))
print(f"classified dir: {BASE}")
print(f"year csv files ({len(files)}): {[os.path.basename(f) for f in files]}")
assert len(files) == 6, files

frames = []
for f in files:
    d = pd.read_csv(f, dtype=str, low_memory=False)
    print(f"  {os.path.basename(f)}: rows={len(d)} cols={list(d.columns)} "
          f"announce_date {d['announce_date'].min()}..{d['announce_date'].max()} "
          f"signal_date {d['signal_date'].min()}..{d['signal_date'].max()}")
    frames.append(d)
df = pd.concat(frames, ignore_index=True)
print(f"\n漏斗: 年csv合计行数 = {len(df)}")

need = ["code", "announce_date", "signal_date", "category", "stage", "title"]
assert all(c in df.columns for c in need)
print(f"  code/announce_date/category 缺失: "
      f"{int(df[['code','announce_date','category']].isna().any(axis=1).sum())}")
df["ym"] = df["announce_date"].str[:7]
df["year"] = df["announce_date"].str[:4].astype(int)
bad_date = int((~df["announce_date"].str.match(r"^\d{4}-\d{2}-\d{2}$")).sum())
print(f"  announce_date 格式异常行: {bad_date}")
assert bad_date == 0

print("\n== 实际标签: category x category_cn ==")
print(df.groupby(["category", "category_cn"]).size().to_string())
print("\n== 实际标签: category x stage (全期) ==")
print(pd.crosstab(df["category"], df["stage"], margins=True).to_string())
print("\n== code 前三位分布 (宇宙核查) ==")
print(df["code"].str[:3].value_counts().to_string())

cats = [c for c, _ in MAP]
unknown = sorted(set(df["category"]) - set(cats))
print(f"\n六类映射: {MAP}")
print(f"  数据中六类之外的 category: {unknown if unknown else '无 (classified 本身即六类窄门)'}")
assert not unknown
six = df[df["category"].isin(cats)].copy()
print(f"漏斗: 六类行数 = {len(six)} (占合计 {len(six)/len(df):.2%})")
dup_exact = int(six.duplicated(["code", "announce_date", "category", "title"]).sum())
dup_cdc = int(six.duplicated(["code", "announce_date", "category"]).sum())
print(f"  其中 (code,announce_date,category,title) 完全重复行: {dup_exact}")
print(f"  其中 (code,announce_date,category) 同日同类多条(多为不同标题/阶段, 不去重): {dup_cdc}")
print(f"  主口径=行数即事件数(不去重); 去重口径仅作对照: {len(six)-dup_exact}")
months_all = sorted(six["ym"].unique())
print(f"  覆盖月份: {months_all[0]}..{months_all[-1]} 共 {len(months_all)} 个月")
# 月份连续性
exp = [str(p) for p in pd.period_range(months_all[0], months_all[-1], freq="M")]
missing_months = [m for m in exp if m not in set(months_all)]
print(f"  区间内缺失月份: {missing_months if missing_months else '无'}")
assert not missing_months

print("\n== 逐年 x 六类: 事件数 / 唯一代码数 / 月均事件 (月均=事件/该年覆盖月数) ==")
rows = []
for y in sorted(six["year"].unique()):
    sub = six[six["year"] == y]
    nmo = sub["ym"].nunique()
    for cat, cn in MAP:
        s = sub[sub["category"] == cat]
        rows.append(dict(year=y, months=nmo, cat=cat, cn=cn, events=len(s),
                         uniq_codes=s["code"].nunique(),
                         per_month=round(len(s) / nmo, 1)))
    rows.append(dict(year=y, months=nmo, cat="TOTAL", cn="六类合计", events=len(sub),
                     uniq_codes=sub["code"].nunique(),
                     per_month=round(len(sub) / nmo, 1)))
tab = pd.DataFrame(rows)
for y in sorted(tab["year"].unique()):
    t = tab[tab["year"] == y]
    print(f"-- {y} (覆盖 {int(t['months'].iloc[0])} 个月) --")
    print(t[["cn", "cat", "events", "uniq_codes", "per_month"]]
          .to_string(index=False))
# 校验: 六类之和 = 合计
for y in sorted(tab["year"].unique()):
    t = tab[tab["year"] == y]
    assert t[t.cat != "TOTAL"]["events"].sum() == \
        int(t[t.cat == "TOTAL"]["events"].iloc[0]), y
print("断言: 每年六类事件数之和 = 六类合计  OK")
assert tab[tab.cat == "TOTAL"]["events"].sum() == len(six)

print("\n== 月度分布 (2021-01..2026-11, 每月事件数) ==")
monthly = six.groupby(["ym", "category"]).size().unstack(fill_value=0)
monthly["TOTAL"] = monthly.sum(axis=1)
for cat, cn in MAP + [("TOTAL", "六类合计")]:
    s = monthly[cat]
    print(f"  {cn:6s} {cat:12s} 月均={s.mean():7.1f} 中位={s.median():6.0f} "
          f"p10={s.quantile(.1):6.0f} p90={s.quantile(.9):6.0f} "
          f"min={s.min()} max={s.max()}")
dec = monthly[monthly.index.str[5:7] == "12"]
print(f"\n历史12月 (2021-2025, n={len(dec)}): 合计月均={dec['TOTAL'].mean():.1f} "
      f"中位={dec['TOTAL'].median():.0f} 逐年={dec['TOTAL'].to_dict()}")
for cat, cn in MAP:
    print(f"  历史12月 {cn}: 月均={dec[cat].mean():.1f} 逐年={dec[cat].to_dict()}")
m2026 = monthly[monthly.index.str[:4] == "2026"]
print(f"\n2026年1-11月: 合计月均={m2026['TOTAL'].mean():.1f} "
      f"逐月={m2026['TOTAL'].to_dict()}")

print(f"\n== 2026-12 增量 {DEC2026_GIVEN} 条 (4823给定, 本脚本未复算) 的相对位置 ==")
tot = monthly["TOTAL"]
pct_rank = float((tot < DEC2026_GIVEN).mean() * 100)
print(f"  vs 全期71个月月均 {tot.mean():.1f}: {DEC2026_GIVEN/tot.mean():.2f}x")
print(f"  vs 全期月度中位 {tot.median():.0f}: {DEC2026_GIVEN/tot.median():.2f}x")
print(f"  vs 历史12月月均 {dec['TOTAL'].mean():.1f}: {DEC2026_GIVEN/dec['TOTAL'].mean():.2f}x")
print(f"  vs 2026年1-11月月均 {m2026['TOTAL'].mean():.1f}: "
      f"{DEC2026_GIVEN/m2026['TOTAL'].mean():.2f}x")
print(f"  历史71个月中低于{DEC2026_GIVEN}的月份占比: {pct_rank:.1f}% "
      f"(即约第{pct_rank:.0f}百分位; 但12月为未完月/含缺口, 不可直接比, 见report)")
print(f"  去重口径对照: 4823去重{DEDUP_GIVEN}条 / 4834已核实188条(唯一代码127), "
      f"约为历史月均的 {188/tot.mean():.2f}x")

print("\n== stage 构成逐年 (other 占比高 => 窄门含大量进展/其他阶段公告) ==")
st = pd.crosstab(six["year"], six["stage"], normalize="index").round(3)
print(st.to_string())
print("\n全部断言通过, exit=0")
