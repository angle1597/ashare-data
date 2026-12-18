#!/usr/bin/env python3
"""6732: 62 cold burst-day shadow funnel 2026-12-18, isST/amount fail-closed.
Paper observation only. formal_pass=0. No orders, no buy recommendation."""
import os
import numpy as np
import pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
TARGET = "2026-12-18"
MAIN_PREFIX = ("600","601","603","605","000","001","002","003")

def main():
    lines=[]
    def out(s=""):
        lines.append(str(s)); print(s)
    df = pd.read_csv(DATA, dtype={"code":str,"symbol":str,"date":str,"isST":str}, low_memory=False)
    out(f"6732 62冷票burst-day 12-18影子漏斗 (fail-closed)")
    out(f"data={DATA} rows={len(df)} cols={list(df.columns)} max_date={df['date'].max()} target={TARGET}")
    # gap audit 12-09..12-18 and target day
    gap = df[(df.date>="2026-12-09")&(df.date<="2026-12-18")]
    for d,g in gap.groupby("date"):
        out(f"gap {d}: rows={len(g)} isST_missing={g['isST'].isna().sum()+(g['isST'].astype(str).str.strip()=='').sum()-g['isST'].isna().sum() if False else int(g['isST'].isna().sum())} amount_missing={int(g['amount'].isna().sum())} turnover_missing={int(g['turnover'].isna().sum())}")
    out(f"gap_total 2026-12-09..2026-12-18: rows={len(gap)} isST_missing={int(gap['isST'].isna().sum())} amount_missing={int(gap['amount'].isna().sum())} turnover_missing={int(gap['turnover'].isna().sum())}")
    # history up to target, per code last rows
    df = df[df.date<=TARGET].sort_values(["code","date"])
    # daily return from close (per code)
    df["ret"] = df.groupby("code")["close"].pct_change()
    recs=[]
    for code,g in df.groupby("code", sort=False):
        if g["date"].iloc[-1]!=TARGET: continue
        last=g.iloc[-1]
        c=g["close"].to_numpy(dtype=float)
        r=g["ret"].to_numpy(dtype=float)
        amt=g["amount"].to_numpy(dtype=float)
        recs.append(dict(
            code=str(code).zfill(6), symbol=last.get("symbol",""), close=float(last["close"]) if pd.notna(last["close"]) else np.nan,
            hist_n=len(g),
            r20=(c[-1]/c[-21]-1) if len(c)>=21 and np.isfinite(c[-21]) and c[-21]>0 else np.nan,
            dd60=(c[-1]/np.nanmax(c[-60:])-1) if len(c)>=60 else np.nan,
            maxabs60=np.nanmax(np.abs(r[-60:])) if len(r)>=60 else np.nan,
            amt20_missing=int(np.isnan(amt[-20:]).sum()) if len(amt)>=20 else 20,
            amt20=np.nanmean(amt[-20:]) if len(amt)>=20 and not np.isnan(amt[-20:]).any() else np.nan,
            isST_missing=bool(pd.isna(last.get("isST")) or str(last.get("isST")).strip()==""),
            amount_missing=bool(pd.isna(last.get("amount"))),
            turnover_missing=bool(pd.isna(last.get("turnover"))),
        ))
    s=pd.DataFrame(recs)
    out(f"funnel0 rows_on_{TARGET}={len(s)}")
    s1=s[s.code.str[:3].isin(MAIN_PREFIX)]; out(f"funnel1 mainboard_prefix={len(s1)}")
    s2=s1[np.isfinite(s1.close)&(s1.close>=3)]; out(f"funnel2 close>=3={len(s2)}")
    s3=s2[s2.hist_n>=120]; out(f"funnel3 hist>=120={len(s3)}")
    s4=s3[np.isfinite(s3.maxabs60)&(s3.maxabs60<=0.25)]; out(f"funnel4 60d_no_absret_gt25pct={len(s4)}")
    out(f"gate_isST: missing_in_funnel4={int(s4.isST_missing.sum())}/{len(s4)} -> fail_closed_pass=0 (missing not treated as non-ST)")
    out(f"gate_amount_targetday: missing_in_funnel4={int(s4.amount_missing.sum())}/{len(s4)} turnover_missing={int(s4.turnover_missing.sum())}/{len(s4)}")
    # shadow branch (observation only, ignores isST/amount gates that are missing)
    sh=s4[np.isfinite(s4.r20)&np.isfinite(s4.dd60)].copy()
    out(f"shadow_pool_r20_dd60_computable={len(sh)}")
    sh["r20_pct"]=sh["r20"].rank(pct=True)
    sh["dd60_pct"]=sh["dd60"].rank(pct=True)  # low pct = deepest drawdown
    a=sh[sh.r20_pct>=0.60]; out(f"shadow_A r20_top40pct(pct>=0.60)={len(a)}")
    b=sh[sh.dd60_pct<=0.20]; out(f"shadow_C dd60_deepest20pct(pct<=0.20)={len(b)}")
    ac=sh[(sh.r20_pct>=0.60)&(sh.dd60_pct<=0.20)]; out(f"shadow_AC both_r20_and_dd60={len(ac)} codes={','.join(sorted(ac.code))}")
    # amount gate within shadow AC / funnel4
    out(f"shadow_AC amt20_complete={int((ac.amt20_missing==0).sum())}/{len(ac)} amt20_missing_days_median={float(ac.amt20_missing.median()) if len(ac) else 'NA'}")
    out(f"funnel4 amt20_complete={int((s4.amt20_missing==0).sum())}/{len(s4)}")
    out(f"gate_amount20_bottom20pct: fail_closed_pass=0 if amt20 incomplete for all shadow_AC (see above); bottom20 not computable on complete-case basis within shadow_AC")
    out(f"burst_gate: shadow_AC_count={len(ac)} >20? {len(ac)>20} ; formal candidate count after isST+amount fail-closed=0, burst determination on formal pool not applicable / 未核实")
    out(f"market_gate_and_epsTTM: 未核实 (burst variant gate ambiguity in sources; epsTTM not in data-3y file) -> not applied, fail-closed formal=0")
    out(f"formal_candidates_2026-12-18=0 paper_HOLD_0of30_unchanged shadow_AC_observation_only={len(ac)}")
    out("note: shadow counts are observation of pool exhaustion only; not paper trades, not buy signals. formal_pass=0")

    with open(os.path.join(BASE,"output.txt"),"w",encoding="utf-8") as f:
        f.write("\n".join(lines)+"\n")

    # extract numbers for report
    gap_rows=len(gap); gap_isst=int(gap['isST'].isna().sum()); gap_amt=int(gap['amount'].isna().sum()); gap_turn=int(gap['turnover'].isna().sum())
    tday=gap[gap.date==TARGET]
    md=f"""# 6732 62冷票burst-day候选12-18影子漏斗（isST缺口fail-closed）

## 结论一句
12-18正式候选 **0只**（isST/amount缺口fail-closed，纸面HOLD 0/30不变、不回填、不报买入）；影子池（只算可算门）r20+dd60两门同过 **{len(ac)}只**，仅作解封前池子是否枯竭的观察，`formal_pass=0`。

## 机制
解封前先知影子池是否枯竭、防解封首日误判：若可算门下影子池已枯竭/爆发（>20），解封首日的候选数变化不应被误读为新信号；影子数不计纸面。

## 冻结规则定义（文件原文引用）
- 冷门定稿 D：`~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/10-62/62_cold_final/report.md` §1.1：主板前缀600/601/603/605/000/001/002/003、信号日收盘≥3、上市≥120日、真实逐日isST剔除、近60日无|单日收益|>25%、epsTTM<0不买（执行层）、候选A 20日涨幅截面前40%、B 20日均成交额截面最低20%、C 相对60日最高价回撤截面最深20%；§1.2：T信号、T+1收盘买、大盘20日线门、8槽、持10日。
- burst-day变体：`~/workspace/goals/goal-4/hidden_files/helper-loop/5024_62_crowding/report.md`：信号日候选>20爆发日不进槽（42/1430日），终值中位0.5% 2.7307；`5030_burst_skip_counterfactual/report.md` 同口径 mask[T]>20。
- **歧义（未核实）**：burst变体来源（5024/5030，ref3071引擎）入场口径未明示大盘20日线门是否保留（其基线2.3811对应D不加门量级），与62定稿D+门不一致；本项不擅自选边，大盘门标未核实、不应用。epsTTM不在data-3y文件内，未核实、不应用。两项歧义/缺失均不影响正式=0结论（isST/amount已fail-closed）。

## 数据与缺口实查（实测，见output.txt）
- 数据 `~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`，行数{len(df)+ (len(pd.read_csv(DATA, usecols=['date']))-len(df)) if False else ''}见output.txt首行；目标日 {TARGET}。
- 2026-12-09..12-18缺口实查：行{gap_rows}，isST空{gap_isst}、amount空{gap_amt}、turnover空{gap_turn}（逐日见output.txt）。
- 12-18当日：行{len(tday)}，isST空{int(tday['isST'].isna().sum())}、amount空{int(tday['amount'].isna().sum())}、turnover空{int(tday['turnover'].isna().sum())}。

## 12-18逐门漏斗（实测）
| 门 | 规则 | 通过数 | 状态 |
|---|---|---:|---|
| 0 | 12-18有行 | {len(s)} | 实算 |
| 1 | 主板前缀 | {len(s1)} | 实算 |
| 2 | close≥3 | {len(s2)} | 实算 |
| 3 | 历史≥120日（data-3y内行数） | {len(s3)} | 实算（上市日口径以文件内行数代理，未核实与面板口径差异） |
| 4 | 近60日无\\|单日收益\\|>25%（close pct_change） | {len(s4)} | 实算 |
| 5 | 非ST（真实isST） | 0 | **缺失fail-closed**：漏斗4内isST空{int(s4.isST_missing.sum())}/{len(s4)} |
| 6 | epsTTM≥0 | — | 未核实（字段不在文件内） |
| 影子A | r20=C/C[t-20]-1截面pct≥0.60（前40%） | {len(a)} | 影子实算（在漏斗4可算池{len(sh)}内排名） |
| 影子C | dd60=C/max60-1截面pct≤0.20（最深20%） | {len(b)} | 影子实算 |
| 影子A∩C | 两门同过 | {len(ac)} | 影子观察，代码见output.txt |
| B | amt20截面最低20% | 0 | **缺失fail-closed**：影子A∩C内amt20完整{int((ac.amt20_missing==0).sum())}/{len(ac)}（20日窗含12-09后amount空缺），漏斗4内完整{int((s4.amt20_missing==0).sum())}/{len(s4)} |
| burst | 正式候选>20跳过 | — | 正式候选0，burst判定不适用/未核实；影子A∩C={len(ac)}（{'>20' if len(ac)>20 else '≤20'}，仅观察） |
| 大盘门 | 等权20日线 | — | 未核实（见歧义），不应用 |
| **正式** | 全部正式门 | **0** | 纸面HOLD 0/30不变 |

判读：影子A∩C={len(ac)}只是amount/isST两门前的可算门计数，量级天然远大于正式候选（还差amt20最低20%一门），**不能据此判burst>20、也不能判池枯竭与否的正式结论**；它只说明可算门下并非零池（观察口径，排名池为漏斗4而非正式合格池，解封后须按正式池重算、数字不可直接沿用）；amount/isST解封前不得据此进纸面。

## P2固定表
| 样本数（笔数/独立周数） | 区间 | 宇宙与ST/退市口径 | 入场与离场时点 | 成本0.25%/0.5%/1% | 终值中位 p10 p90 | 最大回撤 | 两段2021-23/2024-26 | 逐年 | 按周等权t | 对照组及差值t | 滚动样本外 | 结论一句 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0笔正式/影子{len(ac)}只观察/1周 | 2026-12-18单日影子漏斗 | 主板前缀、close≥3、历史≥120、60日无\\|r\\|>25%；isST/amount/turnover缺口fail-closed，退市口径单日不适用 | 无入场/离场（正式0只）；冻结口径T信号T+1收盘买持10日仅引用 | 不适用（无交易） | 不适用 | 不适用 | 不适用 | 不适用 | 不适用 | 无对照组 | 不适用 | 正式0只HOLD 0/30，影子A∩C {len(ac)}只仅观察池枯竭，formal_pass=0，不报买入。 |

## 复跑
```bash
cd ~/workspace/6732_task && python3 run.py
```
产物：report.md、run.py、output.txt。只写本地，不推仓库。数字只报实测；未核实项已标注。
"""
    with open(os.path.join(BASE,"report.md"),"w",encoding="utf-8") as f:
        f.write(md)

if __name__=="__main__":
    main()
