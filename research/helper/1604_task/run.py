#!/usr/bin/env python3
"""1604 真实ST剔除审计: isST 0->1 生效日 vs 实际ST实施公告日(本地公告表)抽样20只 + 5%板幅旁证.
只审计, 不交易. 公告正文不在本地表内, 故只核 notice_date(公告日)与标题, 正文载明的生效/复牌日未核实.
样本: 2021-2026(公告表覆盖期)内 isST 0->1 转换按年分层等距抽样 3/3/3/3/4/4=20, 年内按(date,code)排序取 floor((i+0.5)*n/k).
全量400个转换同规则匹配作对照漏斗(非抽样结论替代).
"""
import glob, json, re
import numpy as np
import pandas as pd

DAILY = "/home/hatch/workspace/18w-work/data/daily_bs.parquet"
ANN_DIR = "/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/data_raw"
ALLOC = {2021: 3, 2022: 3, 2023: 3, 2024: 3, 2025: 4, 2026: 4}

df = pd.read_parquet(DAILY, columns=["date","code","open","high","low","close","preclose",
                                     "volume","tradestatus","isST","pctChg"])
df = df.sort_values(["code","date"]).reset_index(drop=True)
df["d"] = pd.to_datetime(df.date)
cal = np.array(sorted(df.date.unique()))           # 面板交易日历
cal_d = pd.to_datetime(cal)
print(f"daily_bs rows={len(df)} codes={df.code.nunique()} {df.date.min()}~{df.date.max()} isST1={int((df.isST==1).sum())}")

df["prev_isST"] = df.groupby("code").isST.shift(1)
tr = df[(df.prev_isST == 0) & (df.isST == 1)].copy()
tr["year"] = tr.d.dt.year
tr["bare"] = tr.code.str.split(".").str[-1]
print(f"transitions 0->1 all={len(tr)} codes={tr.code.nunique()}")
print("by year:", tr.year.value_counts().sort_index().to_dict())

# ---------- 公告表 ----------
frames = [pd.read_parquet(f, columns=["code","name","title","notice_date","display_time"])
          for f in sorted(glob.glob(ANN_DIR + "/ann_raw_*.parquet"))]
ann = pd.concat(frames, ignore_index=True)
ann["nd"] = pd.to_datetime(ann.notice_date, errors="coerce")
print(f"ann rows={len(ann)} codes={ann.code.nunique()} notice {ann.notice_date.min()}~{ann.notice_date.max()} files={len(frames)}")
t = ann.title.fillna("")
impl = t.str.contains(r"被实施.*风险警示|被实行.*风险警示|实施退市风险警示|实行其他风险警示|实施其他风险警示", regex=True)
excl = t.str.contains(r"撤销|进展|可能|风险提示|期间|措施|申请|继续", regex=True) | (t.str.contains("叠加") & ~t.str.contains("退市"))
cand = ann[impl & ~excl].copy()
print(f"ann impl-candidates(排撤销/进展/可能/继续/纯叠加其他等; 含实施的提示性公告/退市叠加/将被实施保留)={len(cand)} codes={cand.code.nunique()}")
cand_by = {c: g.sort_values("nd") for c, g in cand.groupby("code")}
ann_by = {c: g for c, g in ann.groupby("code")}

def match(bare, isst_date):
    """窗口[isST-45d, isST+7d]内实施类公告, 取距isST最近者(并列取较早). 返回(match_row|None, 窗内候选df, 窗内全部公告数, 窗内风险警示标题df)"""
    lo, hi = isst_date - pd.Timedelta(days=45), isst_date + pd.Timedelta(days=7)
    g = cand_by.get(bare)
    win = g[(g.nd >= lo) & (g.nd <= hi)] if g is not None else cand.iloc[0:0]
    a = ann_by.get(bare)
    awin = a[(a.nd >= lo) & (a.nd <= hi)] if a is not None else ann.iloc[0:0]
    risk = awin[awin.title.fillna("").str.contains("风险警示")]
    if len(win) == 0:
        return None, win, len(awin), risk
    win = win.assign(dist=(win.nd - isst_date).dt.days.abs()).sort_values(["dist","nd"])
    return win.iloc[0], win, len(awin), risk

def td_diff(notice, isst_date):
    """(notice, isST] 内交易日数; notice为非交易日时按其后首个交易日起算."""
    i = np.searchsorted(cal_d.values, np.datetime64(isst_date), side="right")
    j = np.searchsorted(cal_d.values, np.datetime64(notice), side="right")
    return int(i - j)

# ---------- 板幅旁证 ----------
by_code = {c: g.reset_index(drop=True) for c, g in df.groupby("code")}
def board(code, isst_date):
    g = by_code[code]
    idx = int(g.index[g.date == isst_date.strftime("%Y-%m-%d")][0])
    traded = (g.tradestatus == 1) & (g.volume > 0) & g.pctChg.notna()
    pre = g[(g.index < idx) & traded].tail(10)
    post = g[(g.index >= idx) & traded & (g.isST == 1)].head(10)
    first_row = g.iloc[idx]
    susp_between = g[(g.index >= (pre.index[-1] if len(pre) else idx)) & (g.index <= (post.index[0] if len(post) else idx)) & ~traded]
    def stats(x):
        if len(x) == 0: return dict(n=0, maxabs=None, gt6=0, limitlike=0)
        a = x.pctChg.abs()
        return dict(n=len(x), maxabs=round(float(a.max()), 2), gt6=int((a > 6).sum()),
                    limitlike=int(((a >= 4.4) & (a <= 5.6)).sum()))
    return dict(idx=idx, first_traded=bool(traded.iloc[idx]),
                first_pct=(None if pd.isna(first_row.pctChg) else round(float(first_row.pctChg), 2)),
                pre=stats(pre), post=stats(post),
                pre_last=(pre.date.iloc[-1] if len(pre) else None),
                post_first=(post.date.iloc[0] if len(post) else None),
                post_first_pct=(round(float(post.pctChg.iloc[0]), 2) if len(post) else None),
                susp_n=len(susp_between),
                susp_isst=sorted(susp_between.isST.dropna().unique().astype(int).tolist()),
                neigh=g.iloc[max(0, idx-3):idx+4][["date","close","preclose","pctChg","tradestatus","isST"]])

# ---------- 全量对照(2021-2026) ----------
pop = tr[tr.year.between(2021, 2026)].copy()
print(f"\npopulation 2021-2026 transitions={len(pop)} by year={pop.year.value_counts().sort_index().to_dict()}")
rows = []
for r in pop.itertuples():
    m, win, nawin, risk = match(r.bare, r.d)
    b = board(r.code, r.d)
    rows.append(dict(code=r.code, bare=r.bare, date=r.date, year=r.year,
                     matched=m is not None,
                     notice=(m.notice_date if m is not None else None),
                     cal_diff=(int((r.d - m.nd).days) if m is not None else None),
                     td_diff=(td_diff(m.nd, r.d) if m is not None else None),
                     ann_in_win=nawin, risk_in_win=len(risk),
                     first_traded=b["first_traded"], post_maxabs=b["post"]["maxabs"],
                     post_gt6=b["post"]["gt6"], pre_gt6=b["pre"]["gt6"], susp_n=b["susp_n"]))
popr = pd.DataFrame(rows)
mm = popr[popr.matched]
print(f"pop matched={len(mm)}/{len(popr)} ({len(mm)/len(popr):.3f})")
print("pop cal_diff(isST-notice) dist:", mm.cal_diff.value_counts().sort_index().to_dict())
print("pop td_diff dist:", mm.td_diff.value_counts().sort_index().to_dict())
print(f"pop cal_diff median={mm.cal_diff.median()} p10={mm.cal_diff.quantile(.1)} p90={mm.cal_diff.quantile(.9)} min={mm.cal_diff.min()} max={mm.cal_diff.max()}")
print("pop matched by year:", popr.groupby('year').matched.agg(['sum','count']).to_dict('index'))
print(f"pop first isST row traded={int(popr.first_traded.sum())}/{len(popr)} suspended={int((~popr.first_traded).sum())}")
print(f"pop post10 any |pct|>6 (违5%板): {int((popr.post_gt6>0).sum())}/{len(popr)}; pre10 any |pct|>6: {int((popr.pre_gt6>0).sum())}/{len(popr)}")
print(f"pop unmatched with ann_in_win=0: {int(((~popr.matched)&(popr.ann_in_win==0)).sum())}, with risk-title in win: {int(((~popr.matched)&(popr.risk_in_win>0)).sum())}")

# ---------- 抽样20 ----------
sample = []
for y, k in ALLOC.items():
    g = pop[pop.year == y].sort_values(["date","code"]).reset_index(drop=True)
    picks = [int(np.floor((i + 0.5) * len(g) / k)) for i in range(k)]
    print(f"sample {y}: n={len(g)} k={k} pick_idx={picks}")
    sample.append(g.iloc[picks])
sample = pd.concat(sample).reset_index(drop=True)
assert len(sample) == 20

out = []
print("\n=== SAMPLE 20 ===")
for r in sample.itertuples():
    m, win, nawin, risk = match(r.bare, r.d)
    b = board(r.code, r.d)
    rec = dict(code=r.code, isst_date=r.date, year=int(r.year),
               first_traded=b["first_traded"], first_pct=b["first_pct"],
               pre_last=b["pre_last"], pre=b["pre"], post_first=b["post_first"],
               post_first_pct=b["post_first_pct"], post=b["post"],
               susp_n=b["susp_n"], susp_isst=b["susp_isst"],
               ann_in_win=int(nawin),
               notice=(m.notice_date if m is not None else None),
               display_time=(str(m.display_time) if m is not None and pd.notna(m.display_time) and str(m.display_time) else None),
               title=(m.title if m is not None else None),
               cal_diff=(int((r.d - m.nd).days) if m is not None else None),
               td_diff=(td_diff(m.nd, r.d) if m is not None else None),
               cand_in_win=[f"{x.notice_date} {x.title}" for x in win.itertuples()],
               risk_in_win=[f"{x.notice_date} {x.title}" for x in risk.itertuples()])
    out.append(rec)
    print(f"\n{r.code} isST首日={r.date} 首行成交={b['first_traded']} 首行pct={b['first_pct']} "
          f"前末成交={b['pre_last']} 后首成交={b['post_first']}({b['post_first_pct']}%) 停牌行={b['susp_n']}(isST={b['susp_isst']})")
    print(f"  板幅 pre10 n={b['pre']['n']} max|pct|={b['pre']['maxabs']} >6%:{b['pre']['gt6']} 贴5%:{b['pre']['limitlike']} | "
          f"post10 n={b['post']['n']} max|pct|={b['post']['maxabs']} >6%:{b['post']['gt6']} 贴5%:{b['post']['limitlike']}")
    print("  邻域:\n" + b["neigh"].to_string(index=False))
    if m is not None:
        print(f"  公告 notice={m.notice_date} display={rec['display_time']} cal_diff={rec['cal_diff']} td_diff={rec['td_diff']} title={m.title}")
    else:
        print(f"  公告 未核实: 窗内公告数={nawin} 风险警示标题={len(risk)}")
    for c in rec["cand_in_win"]: print(f"    cand: {c}")
    for c in rec["risk_in_win"]: print(f"    risk-title: {c}")

s = pd.DataFrame(out)
sm = s[s.notice.notna()]
print("\n=== SAMPLE SUMMARY ===")
print(f"matched={len(sm)}/20 unmatched={20-len(sm)}")
if len(sm):
    print("cal_diff dist:", sm.cal_diff.value_counts().sort_index().to_dict(),
          f"median={sm.cal_diff.median()} min={sm.cal_diff.min()} max={sm.cal_diff.max()}")
    print("td_diff dist:", sm.td_diff.value_counts().sort_index().to_dict())
print("by year matched:", s.groupby('year').notice.apply(lambda x: f"{x.notna().sum()}/{len(x)}").to_dict())
print(f"first row traded={int(s.first_traded.sum())}/20 suspended={int((~s.first_traded).sum())}/20")
print(f"post10 any>6%: {int(s.post.apply(lambda x: x['gt6']>0).sum())}/20; pre10 any>6%: {int(s.pre.apply(lambda x: x['gt6']>0).sum())}/20")
print(f"post10 max|pct| list: {sorted(s.post.apply(lambda x: x['maxabs']).tolist())}")
print(f"pre10 max|pct| list: {sorted(s.pre.apply(lambda x: x['maxabs']).tolist())}")
print(f"susp rows between pre-last and post-first: {s.susp_n.tolist()} susp_isST sets: {s.susp_isst.tolist()}")
json.dump(dict(sample=out, pop=dict(n=len(popr), matched=int(len(mm)),
            cal_diff_dist={str(k): int(v) for k, v in mm.cal_diff.value_counts().sort_index().items()},
            td_diff_dist={str(k): int(v) for k, v in mm.td_diff.value_counts().sort_index().items()})),
          open("results.json", "w"), ensure_ascii=False, indent=1, default=str)
print("wrote results.json")

print("\n=== POP OUTLIERS ===")
print("cal_diff<=0:")
print(popr[popr.cal_diff <= 0].to_string(index=False))
for r in popr[popr.cal_diff <= 0].itertuples():
    m, win, nawin, risk = match(r.bare, pd.to_datetime(r.date))
    print(r.code, r.date, "notice", r.notice, "title", (m.title if m is not None else None))
    print(board(r.code, pd.to_datetime(r.date))["neigh"].to_string(index=False))
print("post10 gt6>0:")
print(popr[popr.post_gt6 > 0].to_string(index=False))
print("first row suspended:")
print(popr[~popr.first_traded].to_string(index=False))
# display_time vs pre_last for matched sample
print("\ndisplay_time present in matched sample:", int(sm.display_time.notna().sum()), "/", len(sm))

print("\n=== isST=1 traded |pct|>6 share by year-month (board regime check) ===")
st = df[(df.isST == 1) & (df.tradestatus == 1) & (df.volume > 0) & df.pctChg.notna()].copy()
st["ym"] = st.date.str[:7]
g = st.groupby("ym").pctChg.apply(lambda x: f"{(x.abs()>6).mean():.4f} n={len(x)} max={x.abs().max():.2f}")
print(g.to_string())
