#!/usr/bin/env python3
"""4555 财报不亏口径换用扣非净利后的结果变化(口径对照审计,只判定不采纳).
背景: 4543已确认冻结62引擎本无财报过滤; 4543财报三点为elig层新增PIT不亏过滤审计
 (epsTTM>0终值0.5%档2.6975 / netProfit>0 2.5235 / roeAvg>0 2.2879, 基准无过滤2.7307).
本项: 把不亏口径换成扣非净利润(扣除非经常性损益后净利润)>0, 其余全冻结
 (主板/含退市/点时isST/价>=3/bad60=0/上市>=120+分位pr>0.6/pa<=0.2/po<=0.2/
  爆发日raw>20弃权/8槽30种子/t收盘入场->t+10收盘封涨停不入跌停顺延/
  成本0.25/0.5/1%/按周等权t/两段2021-23 vs 2024-26/对照PIT主板等权).
扣非字段PIT口径(若存在): 最新已披露pubDate<=信号日t-1的值, elig层过滤, 无财报fail-closed.
字段缺则HOLD不造数: 不用netProfit/epsTTM/npMargin等任何字段代理扣非.
复跑: python3 run.py > output.txt (只读本地18w-work fin_bs + fetch_fin.py源码核查)
"""
import pathlib, re
import pandas as pd
W = pathlib.Path.home() / "workspace"
print("PREREGISTERED point=fin_deductedNetProfit>0 PIT(pubDate<=signal_t-1) elig fail-closed; "
      "rest frozen as 4543 base; costs=0.25/0.5/1% weekly_t two_segments bench=PIT_mainboard_EW; "
      "audit only, no adoption; trials=1_attempted_point")
print("REFERENCE_4543 base_nofin term_med_cost05=2.7307 cand=6258/1182 week_t=1.819")
print("REFERENCE_4543 fin_epsTTM term_med_cost05=2.6975 cand=5347 week_t=1.970")
print("REFERENCE_4543 fin_netProfit term_med_cost05=2.5235 cand=5498 week_t=1.846")
print("REFERENCE_4543 fin_roeAvg term_med_cost05=2.2879 cand=5530 week_t=1.631")

# --- 1. fin_bs.csv.gz 全列核查 ---
fin_path = W / "18w-work/data/fin_bs.csv.gz"
fin = pd.read_csv(fin_path)
cols = list(fin.columns)
print(f"FIN_BS path=18w-work/data/fin_bs.csv.gz rows={len(fin)} codes={fin['code'].nunique()} "
      f"pubDate_min={fin['pubDate'].min()} pubDate_max={fin['pubDate'].max()} "
      f"statDate_max={fin['statDate'].max()}")
print(f"FIN_BS columns={','.join(cols)}")
for c in cols:
    if c not in ("code", "pubDate", "statDate"):
        print(f"FIN_BS col={c} finite_share={fin[c].notna().mean():.4f}")

ALIASES = ["deduct", "koufei", "nonrecurr", "non_recurr", "扣非", "扣除非经常",
           "netProfitDeduct", "deductedNetProfit", "adjustedNetProfit"]
hits = [c for c in cols if any(a.lower() in c.lower() for a in ALIASES)]
print(f"DEDUCTED_FIELD_IN_FIN_BS_CSV hits={hits if hits else 'NONE'}")

# --- 2. fin_bs.parquet / daily_bs.parquet footer 列名核查(无pyarrow,读footer字符串) ---
for name in ("fin_bs.parquet", "daily_bs.parquet"):
    p = W / "18w-work/data" / name
    if not p.exists():
        print(f"PARQUET {name} MISSING")
        continue
    data = p.read_bytes()
    strs = sorted(set(s.decode() for s in re.findall(rb"[A-Za-z][A-Za-z0-9_]{2,40}", data[-300000:])))
    cand = [u for u in strs if any(k in u.lower() for k in
            ("profit", "eps", "roe", "deduct", "revenue", "margin", "share"))]
    dhits = [u for u in strs if any(a.lower() in u.lower() for a in ALIASES if a.isascii())]
    print(f"PARQUET {name} bytes={len(data)} fin_like_columns={','.join(cand)} deducted_hits={dhits if dhits else 'NONE'}")

# --- 3. 抓取脚本字段清单核查(数据源头是否抓过扣非) ---
fetch = W / "ashare-data/fetch_fin.py"
if fetch.exists():
    src = fetch.read_text(errors="ignore")
    fhits = [a for a in ALIASES if a.lower() in src.lower()]
    fields = sorted(set(re.findall(r"['\"]([A-Za-z][A-Za-z0-9_]{2,30})['\"]", src)))
    fin_fields = [f for f in fields if any(k in f.lower() for k in
                  ("profit", "eps", "roe", "revenue", "margin", "share", "deduct"))]
    print(f"FETCH_FIN path=ashare-data/fetch_fin.py fin_like_fields={','.join(fin_fields)} "
          f"deducted_hits={fhits if fhits else 'NONE'}")
else:
    print("FETCH_FIN MISSING (未核实)")

# --- 4. 既有不亏口径的符号分布(仅说明口径差异量级,不是扣非代理) ---
for c in ("netProfit", "epsTTM", "roeAvg"):
    v = fin[c].dropna()
    print(f"SIGN_SHARE col={c} n={len(v)} pos_share={(v > 0).mean():.4f} neg_share={(v < 0).mean():.4f}")

found = bool(hits)
print(f"VERDICT deducted_field_found={found}")
if not found:
    print("HOLD 扣非净利润字段在本地财报数据(fin_bs.csv.gz/fin_bs.parquet/daily_bs.parquet)与抓取脚本中均不存在; "
          "按事前规则字段缺则HOLD、不造数、不用netProfit等代理; 本项回测未执行, "
          "终值/周t/两段/对照差值均为未核实")
print("TRIALS attempted_points=1 (fin_deducted>0) executed_backtests=0 (field missing); "
      "reference anchors from 4543 not re-run; no threshold scan, no adoption")
print("formal_pass=0 (HOLD: deducted-profit field absent locally; frozen 62 unchanged, paper 0/30)")
