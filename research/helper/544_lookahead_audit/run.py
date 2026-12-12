"""544 未来函数全面审计: 静态扫描本地已✅回测脚本(522-536 + P_replay + 537-540)
+ HELPER_TODO 已✅计数 + P3 t=0 下标回绕复现(合成最小例 + trades csv 实证)。
只读本地文件, 无网络, 不加载行情面板, 不推 GitHub。判定表为人工审计结论,
证据计数由本脚本扫描产生。"""
import csv, glob, os, re, collections
import numpy as np

H = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
TODO = f"{H}/helper-20261212-0927/HELPER_TODO.md"
FILES = sorted([f for f in glob.glob(f"{H}/helper-0907/5*/run.py")
                if 522 <= int(os.path.basename(os.path.dirname(f))[:3]) <= 536]
               + [f for f in glob.glob(f"{H}/helper-20261212-0927/5*/run.py")
                  if 537 <= int(os.path.basename(os.path.dirname(f))[:3]) <= 540]
               + [f"{H}/helper-20261212-0917/P_replay/run.py"])
REPORTS = sorted(glob.glob(f"{H}/helper-0907/5*/report.md"))

# --- 1. HELPER_TODO 已✅计数 ---
lines = open(TODO, encoding="utf-8", errors="ignore").read().splitlines()
done = [l for l in lines if "✅" in l and re.match(r"\s*\d+\.", l)]
print(f"TODO done_items={len(done)} total_lines={len(lines)}")
print(f"SCAN run_py={len(FILES)} report_md_522_536={len(REPORTS)}")
for f in FILES:
    print(f"FILE {os.path.basename(os.path.dirname(f))}/run.py lines={len(open(f,errors='ignore').read().splitlines())}")

texts = {f: open(f, encoding="utf-8", errors="ignore").read() for f in FILES}
allt = "\n".join(texts.values())

# --- 2. 信号字段词频(文件数/总命中) ---
FIELDS = ["r20","off60","amt20","turn20","isST","ISST","above","rp60","nDN","vr",
          "pubDate","statDate","netProfit","epsTTM","luS","dnS","bad60","nhist",
          "elig","maskA","Cf","AMT","LU","LD","traded","valid"]
print("== FIELD_FREQ field files hits ==")
for fd in FIELDS:
    pat = re.compile(rf"\b{re.escape(fd)}\b")
    nf = sum(1 for t in texts.values() if pat.search(t))
    nh = len(pat.findall(allt))
    print(f"FIELD {fd} files={nf} hits={nh}")

# --- 3. 滞后/前视模式 ---
PATTERNS = {
 "lag_t_minus1": r"\[(t|en|s)-1\]",
 "lag_en_minus2": r"\[en-2\]",
 "signal_s_index": r"\b(maskA|mask|elig|above)\[s\]",
 "entry_t_exec_filter": r"(traded|luS|dnS)\[t\]|R\[t,",
 "shift_neg": r"\.shift\(-",
 "rolling_center": r"center=True",
 "bfill": r"\bbfill\b|method=['\"]bfill",
 "interpolate": r"\.interpolate\(",
 "merge_asof": r"merge_asof",
 "pubDate_le_s": r"pubDate<=|pubDate <|pubDate<",
 "statDate_effective_labelled": r"statDate.*lookahead|lookahead.*statDate|misaligned",
 "rolling_past": r"\.rolling\(",
 "rsum_past": r"\brsum\(",
 "guard_t_minus1_ge0": r"t-1>=0|t>0 else False",
 "guard_max_a_2": r"max\(a,2\)",
}
print("== PATTERNS name files hits ==")
for name, pat in PATTERNS.items():
    rx = re.compile(pat)
    nf = sum(1 for t in texts.values() if rx.search(t))
    print(f"PATTERN {name} files={nf} hits={len(rx.findall(allt))}")

# --- 4. P_replay 三腿守卫逐行核查 ---
pre = texts[f"{H}/helper-20261212-0917/P_replay/run.py"].splitlines()
print("== P_REPLAY_GUARDS ==")
for i, l in enumerate(pre, 1):
    if re.search(r"def run_cold|def w4_events|def run_w4|def run_panic|above\[t-1\]|maskA\[t-1\]|range\(max\(a,2\)|t-1>=0|nDN\[t-1\]|LU\[en-1\]|LU\[en-2\]", l):
        print(f"P_LINE {i}: {l.strip()}")

# --- 5. trades_pre2021_seed0.csv 实证: signal>entry 异常按腿计 ---
rows = list(csv.DictReader(open(f"{H}/helper-20261212-0917/P_replay/trades_pre2021_seed0.csv")))
cnt = collections.Counter(r["leg"] for r in rows)
anom = [r for r in rows if r["signal"] > r["entry"]]
acnt = collections.Counter(r["leg"] for r in anom)
print(f"TRADES_PRE2021 total={len(rows)} by_leg={dict(cnt)} anomaly_signal_gt_entry={len(anom)} by_leg={dict(acnt)}")
for r in anom:
    print(f"ANOMALY leg={r['leg']} sym={r['sym']} signal={r['signal']} entry={r['entry']} exit={r['exit']} gross={r['gross']} net={r['net']}")
for leg in ("cold", "w4", "panic"):
    sub = [r for r in rows if r["leg"] == leg]
    if sub:
        print(f"FIRST {leg} signal={sub[0]['signal']} entry={sub[0]['entry']} anomaly_in_leg={acnt.get(leg,0)}")

# --- 6. 合成最小复现: t=0 时 [t-1] 回绕到末行 ---
days = np.array(["2018-01-02", "2018-01-03", "2026-12-08"])
above = np.array([False, False, True])          # 末日门开
maskA = np.array([[False], [False], [True]])    # 末日有候选
t = 0
print(f"REPRO cold_no_guard t=0 above[t-1]={bool(above[t-1])} maskA[t-1]={bool(maskA[t-1][0])} signal_day={days[t-1]} entry_day={days[t]} -> WRAPAROUND")
print(f"REPRO panic_guard t=0 (t-1>=0)={t-1>=0} -> blocked, no signal")
print(f"REPRO w4_guard en starts at max(a,2)={max(0,2)} en-1={max(0,2)-1} en-2={max(0,2)-2} -> indices >=0, no wraparound")
# 522-536 窗口起点: S/E 定义行(证明 t 从 2021 年索引起, t-1 不回绕面板首行)
print("== WINDOW_STARTS 522-536 ==")
for f in sorted(glob.glob(f"{H}/helper-0907/5*/run.py")):
    for l in texts[f].splitlines():
        if re.search(r"S\s*,\s*E\s*=\s*di\[", l):
            print(f"WIN {os.path.basename(os.path.dirname(f))}: {l.strip()[:130]}")
            break

# --- 7. 风险分级(人工判定, 与 report.md 一致) ---
RISKS = [
 ("HIGH", "选择层前视: 规则/参数在2021-26全样本上选出(~15000组试验量级,计数未核实), 回放与2018-20均为伪OOS"),
 ("HIGH", "P3冷门腿t=0下标回绕: run_cold无t>=1守卫, a=0时above[-1]/maskA[-1]/days[-1]=面板末日信号买入2018-01-02(实证1笔,终值约+0.005偏乐观,538已修正0.8883->0.8831); W4(max(a,2))与恐慌腿(t-1>=0)不受影响"),
 ("HIGH", "宇宙名单后验: 3446只为后期名单回溯填2018-20, 当年退市且不在名单者缺失数量未核实, 幸存者偏差方向偏乐观幅度未核实"),
 ("MED", "Cf水平量: 价>=3门与amt20=Cf*V用前复权式粗复权价, 历史水平被未来送转回溯缩放(491: 价门255文件/amt191文件); 定稿mask翻转0(384)只保定稿信号, 价格分档类结论翻转量未核实; 现金分红未调绝对终值偏低量级未核实"),
 ("MED", "isST逐日PIT但源头生效时刻/事后修订未核实; 信号日s用ISST[s], 入场t=s+1, 若s日晚间公告ST则t日实际不可买而回测已买"),
 ("MED", "财报pubDate<=s同日边界+修订值无vintage: 526主口径同日披露盘前/盘后未知, 严格版pubDate<s已备; 526过滤未采纳, 冻结三腿不含财报字段"),
 ("MED", "行业当前快照映射回填历史(491: 25个行业文件15个快照/仅5个严格PIT); 冻结三腿不用行业, 行业类已✅结论量级未核实"),
 ("MED", "同日执行过滤: 冷门/恐慌t收盘买却用luS[t]/R[t]<9.5%剔除, t日收盘信息与成交同刻, 盘中可近似观察封板但非严格事前; 480量化偏差近零"),
 ("LOW", "W4开盘带[0.96,0.97]须09:25竞价下单, 09:31后追价不成立(119); 信号本身t-1已知, 属执行约束非前视"),
 ("LOW", "W4事件预计算exit扫描未来跌停顺延+面板末x>=T丢弃事件: 顺延为固定执行规则合法, 末端丢弃在窗口贴面板末时可能截断, 量级未核实"),
 ("LOW", "rp60 rolling60 min_periods=1: 上市初期窗口不足60日仍出值, 用的是过去信息无前视, 但与off60(须满60)口径不一致"),
 ("LOW", "rsum早期窗口: amt20/bad60在面板最初w日内为累计和而非满窗, 只用过去无前视; nhist>=120暖机使实际信号远离面板首行(唯P3冷门a=0回绕例外)"),
]
print("== RISK_REGISTER ==")
for lv, desc in RISKS:
    print(f"RISK {lv} {desc}")
rc = collections.Counter(lv for lv, _ in RISKS)
print(f"RISK_COUNT HIGH={rc['HIGH']} MED={rc['MED']} LOW={rc['LOW']} total={len(RISKS)}")
print("VERDICT field_layer=clean_except_P3_cold_wraparound selection_layer=lookahead_true_OOS_starts_at_freeze")
print("NOTE paper only; no GitHub push; HELPER_TODO untouched; unverified items marked in report")
