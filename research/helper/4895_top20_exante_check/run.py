#!/usr/bin/env python3
"""4895: latest top20 (2026-12-15, gain10 vs 2026-12-01 close) ex-ante check.
Only records ex-ante features at s=2026-12-01; no new return test, no scan, no buy signal.
Frozen gate from 4824: pos60<=0.3 and prior10<=0 and self-60d turnover rank quantile 0.6-0.9.
pos60 here: BOTH (a) json replicate = close in 60d close min-max, (b) 4824 = close in 60d high-low.
Gate judged on (b) per 4824; (a) shown for reconciliation. Also 4821-style 20d-avg-turnover
cross-sectional quantile shown descriptively (not part of frozen gate).
"""
import json, hashlib, statistics
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
JSONP = Path.home()/"workspace/goals/goal-4/hidden_files/top20_20261215.json"
DATAP = Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
BASE = "2026-12-01"

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

meta = json.loads(JSONP.read_text(encoding="utf-8"))
top20 = meta["top30"][:20]
codes = [r["code"] for r in top20]
print("json funnel", meta["funnel"], "top20 codes", codes)
print("json sha256", sha(JSONP))
print("data sha256", sha(DATAP), "size", DATAP.stat().st_size)

# load needed window for all symbols (cross-section) + isST gap audit
cols = ["date","code","symbol","open","high","low","close","volume","amount","prev_close","isST","turnover","source"]
chunks, total_rows = [], 0
for c in pd.read_csv(DATAP, usecols=cols, dtype={"code": str}, chunksize=400000):
    total_rows += len(c)
    c = c[c["date"] >= "2026-08-01"]
    if len(c): chunks.append(c)
df = pd.concat(chunks, ignore_index=True)
dates = sorted(df["date"].unique())
print("data total_rows(all dates)", total_rows, "window rows", len(df),
      "window dates", dates[0], "..", dates[-1], "n_dates", len(dates))
assert BASE in dates
bi = dates.index(BASE)
print("base", BASE, "base_idx_in_window", bi, "dates around base", dates[max(0,bi-2):bi+3])

# isST / amount / turnover missing audit per date 2026-12-01..end
print("\n[isST/amount/turnover missing by date]")
gap = {}
for d in dates:
    if d < "2026-12-01": continue
    sub = df[df["date"] == d]
    gap[d] = (len(sub), int(sub["isST"].isna().sum()), int(sub["amount"].isna().sum()), int(sub["turnover"].isna().sum()))
    print(d, "rows", gap[d][0], "isST_na", gap[d][1], "amount_na", gap[d][2], "turnover_na", gap[d][3])

# per-symbol series sorted by date (trading rows only)
by = {s: g.sort_values("date").reset_index(drop=True) for s, g in df.groupby("symbol")}

# cross-sectional 20d avg turnover at BASE among eligible (isST==0, close>=3, turnover present 20d)
elig_turn20 = {}
for sym, g in by.items():
    idx = g.index[g["date"] == BASE]
    if len(idx) == 0: continue
    i = int(idx[0])
    if i < 19: continue
    row = g.iloc[i]
    if pd.isna(row["isST"]) or row["isST"] != 0 or pd.isna(row["close"]) or row["close"] < 3: continue
    t = g.iloc[i-19:i+1]["turnover"]
    if t.isna().any(): continue
    elig_turn20[sym] = float(t.mean())
vals = sorted(elig_turn20.values())
print("\ncross-section eligible(isST=0,close>=3,turn20 complete) at base:", len(vals))
def xquant(v):
    if v is None or not vals: return None
    return sum(1 for x in vals if x <= v) / len(vals)

rows = []
for rank, r in enumerate(top20, 1):
    sym, code = r["symbol"], r["code"]
    g = by.get(sym)
    rec = {"rank": rank, "code": code, "name": r["name"], "gain10_json": r["gain10"],
           "pos60_json": r["pos60_at_base"], "prior20_json": r["prior20"], "limit_days_json": r["limit_days"]}
    if g is None or BASE not in set(g["date"]):
        rec["status"] = "HOLD_no_base_row"; rows.append(rec); continue
    i = int(g.index[g["date"] == BASE][0])
    row = g.iloc[i]
    rec["status"] = "ok"
    rec["close_base"] = float(row["close"]); rec["isST_base"] = None if pd.isna(row["isST"]) else float(row["isST"])
    rec["turnover_base"] = None if pd.isna(row["turnover"]) else float(row["turnover"])
    rec["amount_base"] = None if pd.isna(row["amount"]) else float(row["amount"])
    w60 = g.iloc[max(0, i-59):i+1]
    rec["n60"] = len(w60)
    cmin, cmax = w60["close"].min(), w60["close"].max()
    rec["pos60_close"] = float((row["close"]-cmin)/(cmax-cmin)) if cmax > cmin else None
    hlo, hhi = w60["low"].min(), w60["high"].max()
    rec["pos60_hl"] = float((row["close"]-hlo)/(hhi-hlo)) if hhi > hlo else None
    rec["prior10"] = float(row["close"]/g.iloc[i-10]["close"]-1) if i >= 10 else None
    rec["prior20"] = float(row["close"]/g.iloc[i-20]["close"]-1) if i >= 20 else None
    t60 = w60["turnover"].dropna()
    rec["turn_self60_q"] = float((t60 <= row["turnover"]).mean()) if pd.notna(row["turnover"]) and len(t60) else None
    rec["n_turn60"] = len(t60)
    rec["turn20_avg"] = elig_turn20.get(sym)
    rec["turn20_xq"] = xquant(rec["turn20_avg"])
    # prior10 limit-up approx count (s-9..s, close/prev_close-1>=9.5%)
    lu = 0; lu_n = 0
    for j in range(max(0, i-9), i+1):
        rr = g.iloc[j]
        if pd.notna(rr["close"]) and pd.notna(rr["prev_close"]) and rr["prev_close"] > 0:
            lu_n += 1
            if rr["close"]/rr["prev_close"]-1 >= 0.095: lu += 1
    rec["prior10_lu_approx"] = lu; rec["prior10_lu_n"] = lu_n
    # frozen gate (4824, pos60_hl) + variant on pos60_close for reconciliation only
    def gate(pos):
        if None in (pos, rec["prior10"], rec["turn_self60_q"]): return None
        return bool(pos <= 0.3 and rec["prior10"] <= 0 and 0.6 <= rec["turn_self60_q"] <= 0.9)
    rec["low_hl"] = None if rec["pos60_hl"] is None else bool(rec["pos60_hl"] <= 0.3)
    rec["low_close"] = None if rec["pos60_close"] is None else bool(rec["pos60_close"] <= 0.3)
    rec["not_prerisen"] = None if rec["prior10"] is None else bool(rec["prior10"] <= 0)
    rec["turn_gate"] = None if rec["turn_self60_q"] is None else bool(0.6 <= rec["turn_self60_q"] <= 0.9)
    rec["gate4824"] = gate(rec["pos60_hl"])
    rec["gate_close_variant"] = gate(rec["pos60_close"])
    rec["price_ge3"] = bool(row["close"] >= 3)
    rows.append(rec)

print("\n[per-stock ex-ante at 2026-12-01]")
hdr = ["rank","code","name","gain10%","close","isST","pos60_close(json)","pos60_hl","prior10%","prior20%","turn_q60","turn20_xq","lu10","low_hl","not_pre","turn_gate","GATE4824"]
print(" | ".join(hdr))
for r in rows:
    if r["status"] != "ok":
        print(r["rank"], r["code"], r["name"], r["status"]); continue
    print(" | ".join(str(x) for x in [
        r["rank"], r["code"], r["name"], f"{r['gain10_json']*100:.1f}", r["close_base"], r["isST_base"],
        f"{r['pos60_close']:.3f}({r['pos60_json']:.3f})", f"{r['pos60_hl']:.3f}",
        f"{r['prior10']*100:.2f}", f"{r['prior20']*100:.2f}({r['prior20_json']*100:.2f})",
        f"{r['turn_self60_q']:.3f}", "NA" if r["turn20_xq"] is None else f"{r['turn20_xq']:.3f}",
        r["prior10_lu_approx"], r["low_hl"], r["not_prerisen"], r["turn_gate"], r["gate4824"]]))

ok = [r for r in rows if r["status"] == "ok"]
def cnt(k): return sum(1 for r in ok if r.get(k) is True)
def med(k):
    v = [r[k] for r in ok if r.get(k) is not None]
    return statistics.median(v) if v else None
summary = {
    "n_top20": len(rows), "n_ok": len(ok),
    "low_hl_n": cnt("low_hl"), "low_close_n": cnt("low_close"),
    "not_prerisen_n": cnt("not_prerisen"), "turn_gate_n": cnt("turn_gate"),
    "gate4824_n": cnt("gate4824"), "gate_close_variant_n": cnt("gate_close_variant"),
    "price_ge3_n": cnt("price_ge3"),
    "isST0_n": sum(1 for r in ok if r["isST_base"] == 0),
    "med_pos60_close": med("pos60_close"), "med_pos60_hl": med("pos60_hl"),
    "med_prior10": med("prior10"), "med_prior20": med("prior20"),
    "med_turn_q60": med("turn_self60_q"), "med_turn20_xq": med("turn20_xq"),
    "med_gain10": med("gain10_json"),
    "max_abs_pos60_recon_err": max(abs(r["pos60_close"]-r["pos60_json"]) for r in ok),
    "max_abs_prior20_recon_err": max(abs(r["prior20"]-r["prior20_json"]) for r in ok),
    "gate_codes": [r["code"] for r in ok if r["gate4824"]],
    "low_and_notpre_n": sum(1 for r in ok if r["low_hl"] and r["not_prerisen"]),
}
print("\n[summary]", json.dumps(summary, ensure_ascii=False, indent=1))
print("funnel: json universe", meta["funnel"], "-> top30 -> top20", len(rows), "-> base row ok", len(ok),
      "-> isST=0 at base", summary["isST0_n"], "-> price>=3", summary["price_ge3_n"],
      "-> low_hl", summary["low_hl_n"], "-> not_prerisen", summary["not_prerisen_n"],
      "-> turn_gate", summary["turn_gate_n"], "-> GATE4824 all", summary["gate4824_n"])
print("formal_pass=0 (no new strategy / no return test / no split-half)")

# ---- report.md (numbers only from above) ----
def pct(x, nd=2): return "未核实" if x is None else f"{x*100:.{nd}f}%"
def num(x, nd=3): return "未核实" if x is None else f"{x:.{nd}f}"
tbl = ["| # | 代码 | 名称 | gain10(json,入榜口径) | 基准收盘 | isST(12-01) | pos60_close(json复算) | pos60_hl(4824口径) | prior10 | prior20 | 换手自身60日分位 | 20日均换手横截面分位(4821描述) | prior10涨停近似 | 低位(hl≤0.3) | 未先涨(prior10≤0) | 换手门(0.6–0.9) | 冻结门4824 |",
       "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in rows:
    if r["status"] != "ok":
        tbl.append(f"| {r['rank']} | {r['code']} | {r['name']} | {pct(r['gain10_json'],1)} | HOLD | HOLD | HOLD | HOLD | HOLD | HOLD | HOLD | HOLD | HOLD | HOLD | HOLD | HOLD | HOLD |")
        continue
    yn = lambda b: "是" if b else "否"
    tbl.append(f"| {r['rank']} | {r['code']} | {r['name']} | {pct(r['gain10_json'],1)} | {r['close_base']} | {r['isST_base']} | {num(r['pos60_close'])} | {num(r['pos60_hl'])} | {pct(r['prior10'])} | {pct(r['prior20'])} | {num(r['turn_self60_q'])} | {num(r['turn20_xq'])} | {r['prior10_lu_approx']} | {yn(r['low_hl'])} | {yn(r['not_prerisen'])} | {yn(r['turn_gate'])} | **{yn(r['gate4824'])}** |")

gap_lines = "; ".join(f"{d} 行{gap[d][0]}/isST缺{gap[d][1]}" for d in sorted(gap))
report = f"""# 4895 top20赢家事前特征在最新top20逐只核对（2026-12-15榜，事前点2026-12-01）

**结论一句：最新top20事前中位 pos60_hl={num(summary['med_pos60_hl'])}、prior10={pct(summary['med_prior10'])}，低位{summary['low_hl_n']}/20、未先涨{summary['not_prerisen_n']}/20、换手门{summary['turn_gate_n']}/20，三门全过（4824冻结门）仅{summary['gate4824_n']}/20（{','.join(summary['gate_codes']) if summary['gate_codes'] else '无'}）——事前共性在本期赢家身上仍可见但远非全员，且4824/4882已证冻结门池10日+50%命中仅0.15%、冷门池反富集（富集0.2221），故只记录、不作买信号、追涨证伪，formal_pass=0。**

## 机制先行（为何事前特征可能对应10日涨50%，及反方）

假想买方/强制流：低位（pos60低）+未先涨（prior10≤0）意味着筹码未透支、上方套牢/获利盘压力小；若此时出现增量买家（题材催化、资金轮动、被迫补仓/指数调仓等强制流）且换手抬升至自身高分位，小流通盘下净买入可被涨停板机制放大、连续封板形成10日+50%路径。反方（已有证据）：低位未涨同样是基本面恶化/无催化价值陷阱，换手抬升无方向（卖压同样放大）；4824把该共性冻成门后全历史命中仅0.15%、中位为负，4882冷门池反富集——机制无明确可事前识别的买家/催化/强制流，特征存在≠池子富集。本项只逐只核对本期赢家事前是否具备该共性，不测新收益、不扫参、不反推买规则。

## 逐只核对（事前点 s=2026-12-01 收盘，gain10=2026-12-15价/12-01收盘-1 为入榜口径、非新收益测试）

{chr(10).join(tbl)}

中位：pos60_close={num(summary['med_pos60_close'])}（json复算最大误差{summary['max_abs_pos60_recon_err']:.2e}）、pos60_hl={num(summary['med_pos60_hl'])}、prior10={pct(summary['med_prior10'])}、prior20={pct(summary['med_prior20'])}（json复算最大误差{summary['max_abs_prior20_recon_err']:.2e}）、换手自身60日分位={num(summary['med_turn_q60'])}、20日均换手横截面分位={num(summary['med_turn20_xq'])}、gain10中位={pct(summary['med_gain10'],1)}。对照4821历史赢家中位 pos60=0.172/prior10=-4.28%/换手横截面分位0.742（继承4882，未在本项复核）：本期三项中位均弱于4821历史赢家（位置更高、先涨跌幅更小、换手分位更低），且逐只离散明显，三门全过仅{summary['gate4824_n']}/20，低位且未先涨{summary['low_and_notpre_n']}/20。

口径注：json的pos60_at_base为60日close min-max位置，本项复算一致；4824冻结门pos60为close在60日high-low区间位置（pos60_hl），门判定用后者；若用close口径变体三门全过{summary['gate_close_variant_n']}/20（仅对账，不选优）。换手门为4824定义（当日turnover在自身含当日60日rank分位0.6–0.9）；4821的20日均换手横截面分位仅描述列示。prior20为json原字段复算（基准收盘/20交易日前收盘-1）。

## P2固定表

| 项 | 值 |
|---|---|
| 机制 | 见上：低位未先涨+换手抬升假想增量/强制买流被涨停放大；反方价值陷阱+换手无方向，4824命中0.15%/4882反富集已否定可交易性 |
| 数据与哈希/行数 | top20_20261215.json sha256={sha(JSONP)}；data-3y csv.gz sha256={sha(DATAP)}、{DATAP.stat().st_size}字节、全文件{total_rows}行、本项窗口(2026-08-01起){len(df)}行/{len(dates)}交易日({dates[0]}..{dates[-1]})；横截面合格池(isST=0,close≥3,20日换手完整)={len(vals)}只 |
| 漏斗 | json: universe{meta['funnel']['universe']}→sina_ok{meta['funnel']['sina_ok']}→nonST(名称剔ST){meta['funnel']['nonST']}→has_base{meta['funnel']['has_base']}→top30→top20={len(rows)}→基准行齐{len(ok)}→isST(12-01)=0共{summary['isST0_n']}→close≥3共{summary['price_ge3_n']}→低位hl{summary['low_hl_n']}→未先涨{summary['not_prerisen_n']}→换手门{summary['turn_gate_n']}→三门全过{summary['gate4824_n']} |
| 宇宙/ST/退市 | 主板（json宇宙为12-14有行主板{meta['funnel']['universe']}只，含退市口径继承data-3y manifest、本期榜单本身为现存股）；事前点12-01点时isST逐只核（上表），缺失fail-closed；**2026-12-09..15 isST/amount/turnover整段缺失须明说**：{gap_lines}——故入榜日ST状态只能靠json名称剔ST、点时isST未核实，本项不以现名删历史、不造数 |
| 结果 | 低位{summary['low_hl_n']}/20、未先涨{summary['not_prerisen_n']}/20、换手门{summary['turn_gate_n']}/20、三门全过{summary['gate4824_n']}/20；中位pos60_hl={num(summary['med_pos60_hl'])}、prior10={pct(summary['med_prior10'])}（逐只见上表，数字只取脚本输出） |
| 对照组 | 不适用/HOLD：本项不测收益、无新对照回测；历史对照继承4882（4824门池命中0.15%对宽池、4864冷门池富集0.2221、4821左尾pos60=0.730/prior10=+12.64%），未在本项复跑 |
| 入场离场/T+1/涨跌停 | 不适用/HOLD：无入场离场、无交易；gain10为入榜排序口径非可执行收益（12-01收盘买入假设含事后选股、封板可成交性未核实），不作T+1可执行表述 |
| 成本滑点0.25/0.5/1% | 不适用/HOLD：不测收益故无成本扣减；历史4824门池中位-0.14%/-0.39%/-0.89%（继承4882） |
| 周等权t | 不适用/HOLD：单期20只描述性核对，无周序列 |
| 两段/逐年 | 不适用/HOLD：单期截面；历史两段/逐年继承4882（4824后半中位-0.82%、4864富集两段0.2484/0.1916恒<1） |
| 分半（代码末位奇偶） | 不适用：无过线候选判定，不触发分半；不换分半方式、不扫阈值救活 |
| formal_pass | **0**（无新策略过线判定；只写文件，不报过线候选） |
| 试次 | 本项新门0、新扫参0（冻结门继承4824）；累计试次未核实 |
| 未核实项 | 2026-12-09..15点时isST/amount/turnover缺失（入榜日ST仅名称口径）；close复权口径（除权对pos60/prior/gain10影响）；json的12-15价为新浪快照口径、与日线收盘一致性未核实；换手单位以文件原值为准；本期20只为何上涨的催化/买家未核实（不在本项范围）；4821/4824/4882继承数字未在本项复跑 |

纸面only，不动真钱、不下单；不推仓库、不改HELPER_TODO（主代理统一推）。
复跑：`cd ~/workspace/goals/goal-4/hidden_files/helper-0827-1216/4895_top20_exante_check && python3 run.py > output.txt 2>&1`（脚本同时重写本 report.md）。
"""
(HERE/"report.md").write_text(report, encoding="utf-8")
print("\nwrote", HERE/"report.md")
