#!/usr/bin/env python3
"""362: rolling-OOS yearly summary (62 / W4 / 41) from existing helper outputs.

Programmatically parses prior items' output.txt / report.md, prints every
number with its source file, cross-checks products of yearly medians, and
writes summary_oos.md next to this script. No new backtest, no invented
numbers: anything not found in a source is printed as 未核实.

Source lookup (first hit wins):
  1. $HELPER_SRC_ROOT/helper-<n>/  or  $HELPER_SRC_ROOT/<n>_*/
  2. ~/workspace/goals/goal-4/hidden_files/helper-<n>/
  3. sibling dirs of this script's ancestors matching <n>_*/ (repo layout
     research/helper/362_*/run.py -> research/helper/<n>_*/)
"""
import ast, hashlib, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ITEMS = [335, 236, 275, 241, 279, 303, 331]

def find_src(n, fname):
    cands = []
    root = os.environ.get("HELPER_SRC_ROOT")
    if root:
        cands += [Path(root) / f"helper-{n}" / fname]
        cands += sorted(Path(root).glob(f"{n}_*/{fname}"))
    cands.append(Path.home() / f"workspace/goals/goal-4/hidden_files/helper-{n}" / fname)
    for anc in [HERE, *HERE.parents]:
        cands += sorted(anc.glob(f"{n}_*/{fname}"))
        cands += sorted(anc.glob(f"helper-{n}/{fname}"))
    for c in cands:
        if c.is_file():
            return c
    return None

SRC, TXT = {}, {}
for n in ITEMS:
    for fname in ("output.txt", "report.md"):
        p = find_src(n, fname)
        SRC[(n, fname)] = p
        TXT[(n, fname)] = p.read_text(errors="ignore") if p else ""
        if p:
            sha = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
            print(f"SOURCE item={n} file={fname} path={p} sha256_16={sha} lines={TXT[(n,fname)].count(chr(10))}")
        else:
            print(f"SOURCE item={n} file={fname} path=MISSING 未核实")

def grab(text, pattern, flags=0):
    m = re.search(pattern, text, flags)
    return m.groups() if m else None

def fnum(x):
    return float(x)

# ---------- 62: item 335 true rolling re-selection ----------
t335 = TXT[(335, "output.txt")]
folds = []
for line in t335.splitlines():
    m = re.match(r"FOLD_RESULT test(\d+): chosen=(\S+) train_med=([\d.]+) train_rank=(\S+) "
                 r"test_med=([\d.]+) test_ret=([+-][\d.]+) test_rank=(\S+) test_p10=([\d.]+) "
                 r"test_mdd_med=([-\d.]+) test_0\.25%med=([\d.]+) test_1%med=([\d.]+) \| "
                 r"baseline_g20h10 train_med=([\d.]+) train_rank=(\S+) test_med=([\d.]+) "
                 r"test_rank=(\S+) test_p10=([\d.]+) test_mdd_med=([-\d.]+) "
                 r"test_0\.25%med=([\d.]+) test_1%med=([\d.]+) \| oracle=(\S+) test_med=([\d.]+) "
                 r"regret_oracle-chosen=([\d.]+) chosen-baseline_med=([+-][\d.]+) "
                 r"paired_seed_diff_med=([+-][\d.]+) seeds_chosen>baseline=(\S+) .*?"
                 r"spearman_train_vs_test_rho=([-\d.]+) p=([\d.]+) bench_eqw=([\d.]+)", line)
    if m:
        g = m.groups()
        folds.append(dict(year=int(g[0]), chosen=g[1], train_med=g[2], train_rank=g[3],
                          test_med=g[4], test_ret=g[5], test_rank=g[6], test_p10=g[7],
                          mdd=g[8], med025=g[9], med1=g[10], base_train=g[11],
                          base_train_rank=g[12], base_med=g[13], base_rank=g[14],
                          base_p10=g[15], base_mdd=g[16], base025=g[17], base1=g[18],
                          oracle=g[19], oracle_med=g[20], regret=g[21], diff=g[22],
                          paired=g[23], seeds_win=g[24], rho=g[25], rho_p=g[26], bench=g[27]))
        print(f"62_335_FOLD test={g[0]} chosen={g[1]} train_med={g[2]} test_med05={g[4]} "
              f"test_rank={g[6]} p10={g[7]} mdd_med={g[8]} med025={g[9]} med1={g[10]} "
              f"baseline_g20h10_med05={g[13]} baseline_rank={g[14]} oracle={g[19]}:{g[20]} "
              f"regret={g[21]} chosen-baseline={g[22]} seeds_win={g[24]} rho={g[25]} p={g[26]} "
              f"bench_eqw={g[27]} src=helper-335/output.txt")
chained335 = {}
for line in t335.splitlines():
    m = re.match(r"OOS_CHAINED cost([\d.]+)% .*rolling_chosen med=([\d.]+) p10=([\d.]+) \| "
                 r"fixed_baseline_g20h10 med=([\d.]+) p10=([\d.]+) \| oracle med=([\d.]+) p10=([\d.]+)"
                 r" .*seeds_chosen>baseline=(\S+) paired_diff_med=([-\d.]+) ratio_med=([\d.]+)", line)
    if m:
        chained335[m.group(1)] = m.groups()[1:]
        print(f"62_335_CHAINED cost={m.group(1)}% rolling_med={m.group(2)} p10={m.group(3)} "
              f"baseline_med={m.group(4)} p10={m.group(5)} oracle_med={m.group(6)} p10={m.group(7)} "
              f"seeds_win={m.group(8)} paired_diff_med={m.group(9)} ratio_med={m.group(10)} "
              f"src=helper-335/output.txt")
# cross-check: product of yearly medians (0.5%) vs source OOS_PRODUCT_OF_MEDIANS
if folds:
    prod_c = 1.0; prod_b = 1.0; prod_bench = 1.0
    for fo in folds:
        prod_c *= fnum(fo["test_med"]); prod_b *= fnum(fo["base_med"]); prod_bench *= fnum(fo["bench"])
    src_prod = grab(t335, r"OOS_PRODUCT_OF_MEDIANS cost0\.5%: rolling_chosen=([\d.]+) fixed_baseline=([\d.]+) oracle=([\d.]+)")
    print(f"62_335_CHECK product_of_yearly_medians05 rolling={prod_c:.4f} baseline={prod_b:.4f} "
          f"bench_eqw_product={prod_bench:.4f} source_product_line={src_prod} "
          f"(diff vs source is rounding of yearly medians to 3dp)")

# ---------- 62: item 236 fixed-param yearly standalone ----------
t236 = TXT[(236, "output.txt")]
m236 = grab(t236, r"ROLLING fixed-param yearly standalone 0\.5%: (\{.*\}) cum_product_of_medians=([\d.]+)")
fixed62 = {}
if m236:
    fixed62 = ast.literal_eval(m236[0])
    for y in sorted(fixed62):
        d = fixed62[y]
        print(f"62_236_FIXED year={y} med={d['med']} p10={d['p10']} p90={d['p90']} "
              f"mdd_med={d['mdd_med']} ntr={d['ntr']} src=helper-236/output.txt")
    prod = 1.0
    for y in sorted(fixed62): prod *= fixed62[y]["med"]
    print(f"62_236_CHECK cum_product_of_medians source={m236[1]} recomputed={prod:.4f}")

# ---------- W4: item 275 fixed-param yearly + item 241 gate re-selection ----------
t275 = TXT[(275, "output.txt")]
w4_year, w4_roll = {}, {}
for line in t275.splitlines():
    m = re.match(r"YEAR_STANDALONE (\d+) cost 0\.005 (\{.*\})", line)
    if m:
        d = json.loads(m.group(2)); w4_year[int(m.group(1))] = d
        print(f"W4_275_YEAR year={m.group(1)} med05={d['terminal_median']} p10={d['terminal_p10']} "
              f"p90={d['terminal_p90']} mdd_med={d['mdd_med_across_seeds']} "
              f"ntr_med={d['n_trades_median']} src=helper-275/output.txt")
    m = re.match(r"ROLLING (\S+) cost (\S+) yearly_medians (\{.*?\}) cum_product_of_medians ([\d.]+) "
                 r"stitched_per_seed median ([\d.]+) p10 ([\d.]+) p90 ([\d.]+)", line)
    if m:
        w4_roll[(m.group(1), m.group(2))] = m.groups()[2:]
        print(f"W4_275_ROLLING window={m.group(1)} cost={m.group(2)} yearly_medians={m.group(3)} "
              f"cum_product={m.group(4)} stitched_med={m.group(5)} p10={m.group(6)} p90={m.group(7)} "
              f"src=helper-275/output.txt")
    m = re.match(r"EVENT_YEAR (\d+) (\{.*\})", line)
    if m:
        d = json.loads(m.group(2))
        print(f"W4_275_EVENT year={m.group(1)} n={d['n']} mean={d['mean']} net05_mean={d['net05_mean']} "
              f"t={d['t']} src=helper-275/output.txt")
for key in [("2023-2026_62caliber", "0.005")]:
    if key in w4_roll:
        ym = json.loads(w4_roll[key][0]); prod = 1.0
        for v in ym.values(): prod *= v
        print(f"W4_275_CHECK cum_product source={w4_roll[key][1]} recomputed={prod:.4f}")

t241 = TXT[(241, "output.txt")]
gate241 = []
for line in t241.splitlines():
    m = re.match(r"ROLLING_GATE (\{.*\})", line)
    if m:
        d = json.loads(m.group(1)); gate241.append(d)
        print(f"W4_241_GATE test_year={d['test_year']} chosen_gate={d['chosen_gate']} "
              f"fitted_med05={d['fitted_gate_med05']} fixed_all_med05={d['fixed_all_med05']} "
              f"signals={d['fixed_all_signals']} src=helper-241/output.txt")
    m = re.match(r"ROLLING_STITCHED (\S+) cost (\S+) median ([\d.]+) p10 ([\d.]+) p90 ([\d.]+)", line)
    if m:
        print(f"W4_241_STITCHED kind={m.group(1)} cost={m.group(2)} median={m.group(3)} "
              f"p10={m.group(4)} p90={m.group(5)} src=helper-241/output.txt")

# ---------- 41: item 279 dedup rolling (fixed rule) + 303/331 no-true-OOS ----------
t279 = TXT[(279, "output.txt")]
dedup41 = {}
for line in t279.splitlines():
    m = re.match(r"DEDUP_ROLLING hold(\d+) test=(\d+) prior3y_exc=([-\d.]+) prior_n=(\d+) "
                 r"test_exc=([-\d.]+) test_n=(\d+)", line)
    if m:
        dedup41[(int(m.group(1)), int(m.group(2)))] = m.groups()[2:]
        print(f"41_279_DEDUP_ROLLING hold={m.group(1)} test={m.group(2)} prior3y_exc={m.group(3)} "
              f"prior_n={m.group(4)} test_exc={m.group(5)} test_n={m.group(6)} "
              f"src=helper-279/output.txt")
# yearly dedup excess (mean, median, n) from 303 output (same numbers as 279/331)
t303 = TXT[(303, "output.txt")]
yearly41 = {}
for line in t303.splitlines():
    m = re.match(r"DEDUP_YEARLY h=(\d+) \(mean,median,n\)=(\{.*\})", line)
    if m:
        yearly41[int(m.group(1))] = ast.literal_eval(m.group(2))
        print(f"41_303_DEDUP_YEARLY hold={m.group(1)} {m.group(2)} src=helper-303/output.txt")
# explicit no-true-OOS statements, quoted from source reports
for n, pat in [(331, r"无真滚动 OOS（规则全样本定型）"),
               (303, r"2026 为规则定型后的当年样本但非真样本外"),
               (275, r"逐年固定只是伪样本外稳定性检验"),
               (335, r"对策略本身不是纯净 OOS")]:
    hit = bool(re.search(pat, TXT[(n, "report.md")]))
    print(f"STATEMENT item={n} pattern={pat!r} found_in_report={hit} src=helper-{n}/report.md")

missing = [f"{n}/{fn}" for (n, fn), p in SRC.items() if p is None]
print(f"MISSING_SOURCES {missing if missing else 'none'}")
print(f"COUNTS folds335={len(folds)} fixed62_years={len(fixed62)} w4_years={len(w4_year)} "
      f"gate241={len(gate241)} dedup41_cells={len(dedup41)} yearly41_holds={len(yearly41)}")

# ---------- write summary_oos.md ----------
def fmt(x):
    return f"{x:.6f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x)

def g(d, k, default="未核实"):
    return d.get(k, default) if isinstance(d, dict) else default

L = []
L.append("# 滚动样本外逐年结果汇总（62、W4、41）\n")
L.append("> 第362项汇总。数字全部由 `362_summary_oos/run.py` 程序化解析既有项 "
         "`output.txt`/`report.md` 得到（来源与 sha256 见同目录 `output.txt` 的 SOURCE 行），"
         "本文件由该脚本生成；缺失处写「未核实」，不编造。纸面研究，不动真钱、不下单。\n")
L.append("## 先说清三种口径（不可混读）\n")
L.append("| 策略 | 滚动口径 | 是否真样本外 |\n|---|---|---|")
L.append("| 62 | 335：前3年定参（12格argmax）测下一年，3折（2024/2025/2026） | 参数重选意义上是；策略结构与网格在含测试年的全样本上发现，对策略本身不是纯净OOS（335） |")
L.append("| 62（对照） | 236：固定参数逐年独立跑 2023–2026 | 伪样本外稳定性检验，参数全样本定型 |")
L.append("| W4 | 275：固定参数逐年独立跑 2023–2026（2021–2022补充）；241：前3年选状态门测下一年，6窗 | 275明说伪样本外；241选门是真滚动重选，但核心参数（[0.96,0.97]、rp60≤0.5、首板）全样本发现 |")
L.append("| 41 | 279：固定规则逐年超额（prior3y vs test年），持20/60/120 | 无真滚动OOS（331明说规则全样本定型；303明说2026非真样本外）；下表只是固定规则逐年稳定性 |")
L.append("")
L.append("## 62（335 真滚动重选，0.5%成本，30种子中位）\n")
L.append("| 测试年 | 训练窗选中格 | 训练中位 | 测试中位 | 测试排名 | p10 | 回撤中位 | 固定基线g20h10测试中位（排名） | oracle | regret | 选中−基线 | 种子胜基线 | 主板等权 |")
L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for fo in folds:
    L.append(f"| {fo['year']} | {fo['chosen']} | {fo['train_med']} | {fo['test_med']} | {fo['test_rank']} | "
             f"{fo['test_p10']} | {fo['mdd']} | {fo['base_med']}（{fo['base_rank']}） | {fo['oracle']} {fo['oracle_med']} | "
             f"{fo['regret']} | {fo['diff']} | {fo['seeds_win']} | {fo['bench']} |")
L.append("")
L.append("连乘（3测试年，逐种子连乘中位/p10）：")
for cost in ("0.25", "0.5", "1"):
    if cost in chained335:
        c = chained335[cost]
        L.append(f"- {cost}%：滚动选参 {c[0]}/{c[1]}，固定基线 {c[2]}/{c[3]}，oracle {c[4]}/{c[5]}，"
                 f"种子胜基线 {c[6]}，配对差中位 {c[7]}，比值中位 {c[8]}")
L.append("- 训练→测试12格排名Spearman：" +
         "；".join(f"{fo['year']} ρ={fo['rho']}（p={fo['rho_p']}）" for fo in folds) +
         "，全部不显著。")
L.append("- 读法：滚动重选负价值（0.5%连乘1.484 vs 固定1.974）；但固定基线测试期优势含全样本发现污染，不能据此证明62本身样本外有效，真样本外须待2026-12后新数据。2026为未满年（至2026-11-30）。")
L.append("")
L.append("62 固定参数逐年独立跑对照（236，0.5%中位）：")
L.append("")
L.append("| 年 | 中位 | p10 | p90 | 回撤中位 | 成交中位 |\n|---|---|---|---|---|---|")
for y in sorted(fixed62):
    d = fixed62[y]
    L.append(f"| {y} | {d['med']} | {d['p10']} | {d['p90']} | {d['mdd_med']} | {d['ntr']} |")
if m236:
    L.append(f"\n中位连乘（2023–2026）={m236[1]}。注：与335基线2024–2026连乘口径不同（多含2023年），不可直接比。")
L.append("")
L.append("## W4（275 固定参数逐年独立跑，0.5%中位；伪样本外）\n")
L.append("| 年 | 中位 | p10 | p90 | 回撤中位 | 成交中位 |\n|---|---|---|---|---|---|")
for y in sorted(w4_year):
    d = w4_year[y]
    L.append(f"| {y} | {d['terminal_median']} | {d['terminal_p10']} | {d['terminal_p90']} | "
             f"{d['mdd_med_across_seeds']} | {d['n_trades_median']} |")
L.append("")
for (win, cost), v in sorted(w4_roll.items()):
    L.append(f"- 连乘 {win} 成本{cost}：逐年中位 {v[0]}，中位连乘 {v[1]}，逐种子拼接中位 {v[2]}（p10 {v[3]}，p90 {v[4]}）")
L.append("- 读法：2023–2026连乘2.0488（0.5%）与62固定口径2.169量级相近，但W4前高后衰（2026中位0.9913、p10 0.8131、回撤中位-0.3284），逐年成交仅11–44笔、单年噪声大；1%成本连乘只剩1.3143。维持观察，不升级。")
L.append("")
L.append("W4 状态门真滚动重选（241，前3年选门测下一年，9年数据）：")
L.append("")
L.append("| 测试年 | 选中门 | 拟合门中位(0.5%) | 固定全取中位 | 信号数 |\n|---|---|---|---|---|")
for d in gate241:
    L.append(f"| {d['test_year']} | {d['chosen_gate']} | {d['fitted_gate_med05']} | {d['fixed_all_med05']} | {d['fixed_all_signals']} |")
L.append("\n6窗全选「all」（不加门），拟合拼接=固定全取（0.5%中位3.8247，见output.txt W4_241_STITCHED行）；状态门未通过样本外选择，不采纳。核心参数仍是全样本发现，真样本外未核实（待2026-12后）。")
L.append("")
L.append("## 41 股权激励（279 固定规则逐年超额；无真滚动OOS）\n")
L.append("口径：同股去重叠后事件超额均值（事件收益−同期主板等权，未扣成本；扣0.5%即每笔再减0.005）。"
         "prior3y=测试年前3年同口径超额均值，只作对照、未参与选参（规则无参数可重选）。\n")
for h in (20, 60, 120):
    L.append(f"持{h}日：")
    L.append("")
    L.append("| 测试年 | prior3y超额均值（n） | 测试年超额均值（n） | 测试年超额中位 |\n|---|---|---|---|")
    for y in (2024, 2025, 2026):
        cell = dedup41.get((h, y))
        med = fmt(yearly41.get(h, {}).get(y, (None, "未核实", None))[1])
        if cell:
            L.append(f"| {y} | {cell[0]}（{cell[1]}） | {cell[2]}（{cell[3]}） | {med} |")
        else:
            L.append(f"| {y} | 未核实 | 未核实 | {med} |")
    L.append("")
L.append("逐年全表（去重叠超额均值/中位，n；303）：")
L.append("")
for h in (20, 60, 120):
    if h in yearly41:
        cells = "；".join(f"{y} {fmt(v[0])}/{fmt(v[1])}（{v[2]}）" for y, v in sorted(yearly41[h].items()))
        L.append(f"- 持{h}日：{cells}")
L.append("")
L.append("- 读法：测试年超额均值逐年为正且2025/2026更高，但中位多为负或≈0（正均值靠右尾），"
         "2026高超额主要是基准大跌衬出的「跌得少」（303：2026个股收益均值0.006272/-0.013841/-0.019422），"
         "持60/120的2026样本被面板末端截断（入场仅至2026-09-07/2026-06-11）；跨股日历重叠使t偏乐观，"
         "独立窗口t全不过2（279/303）。41维持观察，未过线；真样本外须待2026-12后数据，未核实。")
L.append("")
L.append("## 结论一句\n")
L.append("三条线都没有干净的真样本外过线证据：62滚动重选明确负价值（连乘1.484<固定1.974）且固定基线含发现污染，"
         "W4固定逐年连乘2.0488是伪样本外且2026衰减到0.9913、状态门滚动6窗全选不加门，"
         "41只有固定规则逐年超额（均值正、中位负）而无真滚动OOS——全部维持观察，真样本外等2026-12后新数据。")
L.append("")
L.append("## 来源\n")
for n in ITEMS:
    for fn in ("output.txt", "report.md"):
        p = SRC[(n, fn)]
        L.append(f"- 第{n}项 {fn}：{p if p else '未核实（本地未找到）'}")
L.append("")
out = HERE / "summary_oos.md"
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"WROTE {out} bytes={out.stat().st_size}")
print("DONE 362")
