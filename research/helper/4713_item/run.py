import pandas as pd, numpy as np
# 4713 top20席后收益年份稳健(续4708): 2024/2025年310 vs非310席后10日同口径对照,
#   并同脚本复跑2026与4708对照. 只记录、不追涨、不作买信号. formal_pass=0 trial=0
# 口径完全复用4708: gain10=close 10行涨幅(pct_change(10),按code行序); 剔isST=1(isST==0才入池,
#   点时isST,缺失整日无席=fail-closed); close>=3门; 每日top20(gain10降序,并列code升序);
#   310码清单取4697 codes310.csv(回溯套用到2024/2025,清单时点属性未核实).
# 席位后收益(T+1可执行): 席位日T次一交易行(T+1,按code行序)open买入,
#   席位日后第10个交易行(T+10)close卖出; 须有完整未来10行,否则剔除并计数.
#   净收益 = close_T+10/open_T+1 - 1 - 成本; 主成本0.5%, 另给0.25%/1%均值.
# 沿4708未建模项(同口径对照故不改): 涨跌停封板成交限制未建模(T+1 open/T+10 close默认可成交),
#   停牌以行序跳过; 退市处理沿用本地文件未核实.
# 注意: 310码close存在缩放污染(4697/4702/4708),各年份污染程度与open/close缩放因子
#   持有期内是否恒定均未核实,故310组收益数值本身未核实;gain10排名与close>=3门亦受污染.
p = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
c310 = pd.read_csv("/home/hatch/workspace/goals/goal-4/hidden_files/helper-0207-1216/4697_item/codes310.csv", dtype={"code": str})
codes310 = set(c310.code.str.zfill(6))
df = pd.read_csv(p, usecols=["date", "code", "open", "close", "isST"], dtype={"code": str})
df["code"] = df.code.str.zfill(6)
df["in310"] = df.code.isin(codes310)
df["year"] = df.date.str[:4]
print(f"[funnel] rows={len(df)} codes={df.code.nunique()} dates={df.date.nunique()} {df.date.min()}..{df.date.max()} codes310={len(codes310)} isST1={int((df.isST==1).sum())} isST_NaN={int(df.isST.isna().sum())}")
nan_days = sorted(df[df.isST.isna()].date.unique())
print(f"[funnel] isST_NaN_days={len(nan_days)} {nan_days}")
for y in ("2024", "2025", "2026"):
    dy = df[df.year == y]
    print(f"[funnel_year_{y}] rows={len(dy)} codes={dy.code.nunique()} dates={dy.date.nunique()} {dy.date.min()}..{dy.date.max()} isST_NaN_days={dy[dy.isST.isna()].date.nunique()}")

df = df.sort_values(["code", "date"]).reset_index(drop=True)
g = df.groupby("code")
df["gain10"] = g.close.pct_change(10)
df["entry_open"] = g.open.shift(-1)
df["entry_date"] = g.date.shift(-1)
df["exit_close"] = g.close.shift(-10)
df["exit_date"] = g.date.shift(-10)
df["future_rows"] = g.cumcount(ascending=False)

base = df[df.gain10.notna() & (df.isST == 0) & (~df.date.isin(nan_days)) & (df.close >= 3)].copy()
print(f"[funnel] pool_rows(close>=3,isST==0,gain10非空,剔isST缺失日)={len(base)} pool_days={base.date.nunique()}")
top = base.sort_values(["date", "gain10", "code"], ascending=[True, False, True]).groupby("date").head(20).copy()

def welch(x, y):
    vx, vy = x.var(ddof=1) / len(x), y.var(ddof=1) / len(y)
    return (x.mean() - y.mean()) / np.sqrt(vx + vy)

def desc(label, s):
    net = s["net_0.005"]
    print(f"[dist_{label}] n={len(s)} codes={s.code.nunique()} days={s.date.nunique()} "
          f"gross_mean={s.gross.mean()*100:.4f}% net0.5_mean={net.mean()*100:.4f}% net0.5_median={net.median()*100:.4f}% "
          f"net0.5_p10={net.quantile(0.10)*100:.4f}% net0.5_p90={net.quantile(0.90)*100:.4f}% "
          f"winrate_net>0={(net>0).mean()*100:.4f}% hit_net>=50%={(net>=0.5).mean()*100:.4f}% hit_n={int((net>=0.5).sum())} "
          f"mean_cost0.25={s['net_0.0025'].mean()*100:.4f}% mean_cost1={s['net_0.01'].mean()*100:.4f}% "
          f"terminal_median={1+net.median():.4f} terminal_p10={1+net.quantile(0.10):.4f} terminal_p90={1+net.quantile(0.90):.4f} "
          f"gain10_mean={s.gain10.mean()*100:.4f}% gain10_median={s.gain10.median()*100:.4f}%")
    return net

summary = []
for y in ("2024", "2025", "2026"):
    t = top[top.year == y].copy()
    print(f"[seats_{y}] seats={len(t)} days={t.date.nunique()} seat_date_range={t.date.min()}..{t.date.max()} seats310={int(t.in310.sum())} seats_non310={int((~t.in310).sum())} share310={t.in310.mean()*100:.4f}% codes310={t[t.in310].code.nunique()} codes_non310={t[~t.in310].code.nunique()}")
    t["incomplete"] = t.future_rows < 10
    t["bad_price"] = (~t.incomplete) & (t.entry_open.isna() | t.exit_close.isna() | (t.entry_open <= 0) | (t.exit_close <= 0))
    for label, s in [("310", t[t.in310]), ("non310", t[~t.in310]), ("all", t)]:
        inc = s[s.incomplete]
        print(f"[exclude_{y}_{label}] seats={len(s)} incomplete_future<10rows={len(inc)} bad_price={int(s.bad_price.sum())} kept={int((~s.incomplete & ~s.bad_price).sum())} incomplete_seat_dates={sorted(inc.date.unique())}")
    kept = t[~t.incomplete & ~t.bad_price].copy()
    kept["gross"] = kept.exit_close / kept.entry_open - 1
    for c in (0.0025, 0.005, 0.01):
        kept[f"net_{c}"] = kept.gross - c
    print(f"[kept_{y}] n={len(kept)} seat_date_range={kept.date.min()}..{kept.date.max()} entry_date_max={kept.entry_date.max()} exit_date_max={kept.exit_date.max()}")
    a = kept[kept.in310]; b = kept[~kept.in310]
    na = desc(f"{y}_310", a); nb = desc(f"{y}_non310", b); desc(f"{y}_all", kept)
    print(f"[diff_{y}_310_minus_non310] mean_pp={(na.mean()-nb.mean())*100:.4f} median_pp={(na.median()-nb.median())*100:.4f} "
          f"p10_pp={(na.quantile(0.10)-nb.quantile(0.10))*100:.4f} p90_pp={(na.quantile(0.90)-nb.quantile(0.90))*100:.4f} "
          f"winrate_pp={((na>0).mean()-(nb>0).mean())*100:.4f} hit50_pp={((na>=0.5).mean()-(nb>=0.5).mean())*100:.4f} "
          f"welch_t_mean={welch(na, nb):.4f} (naive,重叠席位未修正)")
    summary.append((y, len(a), na.mean()*100, na.median()*100, (na>0).mean()*100,
                    len(b), nb.mean()*100, nb.median()*100, (nb>0).mean()*100,
                    (na.mean()-nb.mean())*100, (na.median()-nb.median())*100))
    # 两段: 上半年/下半年(席位日<Y-07-01 vs >=)
    for seg, s in [(f"{y}H1", kept[kept.date < f"{y}-07-01"]), (f"{y}H2", kept[kept.date >= f"{y}-07-01"])]:
        desc(f"{seg}_310", s[s.in310]); desc(f"{seg}_non310", s[~s.in310])
        sa, sb = s[s.in310]["net_0.005"], s[~s.in310]["net_0.005"]
        if len(sa) > 1 and len(sb) > 1:
            print(f"[diff_{seg}] mean_pp={(sa.mean()-sb.mean())*100:.4f} median_pp={(sa.median()-sb.median())*100:.4f} welch_t={welch(sa, sb):.4f}")
    # 按周等权
    kept["week"] = pd.to_datetime(kept.date).dt.strftime("%G-W%V")
    wk = kept.groupby(["week", "in310"])["net_0.005"].mean().unstack().dropna()
    if len(wk) > 1:
        d = wk[True] - wk[False]
        t_wk = d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))
        print(f"[weekly_{y}] weeks_both_groups={len(wk)} weekly_mean310={wk[True].mean()*100:.4f}% weekly_mean_non310={wk[False].mean()*100:.4f}% weekly_diff_mean_pp={d.mean()*100:.4f} weekly_diff_t={t_wk:.4f} weeks310_better={int((d>0).sum())}/{len(d)}")
    else:
        print(f"[weekly_{y}] weeks_both_groups={len(wk)} t不适用")

print("[year_summary] year n310 mean310% median310% win310% | n_non310 mean_non310% median_non310% win_non310% | diff_mean_pp diff_median_pp")
for r in summary:
    print(f"[year_summary_{r[0]}] n310={r[1]} mean310={r[2]:.4f}% median310={r[3]:.4f}% win310={r[4]:.4f}% n_non310={r[5]} mean_non310={r[6]:.4f}% median_non310={r[7]:.4f}% win_non310={r[8]:.4f}% diff_mean_pp={r[9]:.4f} diff_median_pp={r[10]:.4f}")
print("[note] 310清单回溯套用2024/2025,清单时点属性未核实; 310码close缩放污染各年份程度未核实,310组收益未核实; 涨跌停成交限制沿4708未建模; 只记录不追涨不作买信号.")
print("[verdict] record only. formal_pass=0 trial=0")
