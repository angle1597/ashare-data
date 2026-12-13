#!/usr/bin/env python3
"""1644: grade 1636 passing candidate + preregister paper kill-lines + DAILY increment check.
Historical numbers are ONLY regex-extracted from existing output.txt/report.md/HELPER_TODO
checked lines (1634/1635/1636/1637/1638/1639 local dirs; 1629/1614 via TODO checked lines,
their local dirs absent). No new backtest. Preregistration thresholds are new decisions,
labelled PREREG, derived where possible from extracted anchors. No hand-written history.
"""
import math, re, sys
from pathlib import Path

WS = Path.home() / "workspace"
TODO = WS / "goals/goal-4/hidden_files/helper-loop/HELPER_TODO.md"
def read(p): return Path(p).read_text(encoding="utf-8")
def grab(text, pat, name):
    m = re.search(pat, text, re.M)
    assert m, f"EXTRACT_FAIL {name}: {pat}"
    return m
def fnum(text, pat, name): return float(grab(text, pat, name).group(1))

o1634, o1635, o1636, o1637, o1638, o1639 = (read(WS/f"{n}_task/output.txt") for n in (1634,1635,1636,1637,1638,1639))
r1635, r1636 = read(WS/"1635_task/report.md"), read(WS/"1636_task/report.md")
todo = read(TODO)
out = []
def P(s=""): out.append(s)

# ---- extract 1636 halves (0.5% cost) ----
def half(tag):
    d = {}
    m = grab(o1636, rf"^{tag} 62full_half cost=0\.005 med=([\d.]+) p10=([\d.]+) p90=([\d.]+) mdd_med=(-[\d.]+) mdd_worst=(-[\d.]+) trades_med=(\d+) wk_t_vs0_med=([\d.]+) wk_t_vsEQW_med=([\d.]+).*?nweeks=(\d+) wk_mean_med=([\d.]+)", tag)
    d.update(med=float(m.group(1)), p10=float(m.group(2)), p90=float(m.group(3)),
             mdd=float(m.group(4)), mdd_worst=float(m.group(5)), trades=int(m.group(6)),
             wk_t0=float(m.group(7)), wk_t=float(m.group(8)), nweeks=int(m.group(9)), wk_mean=float(m.group(10)))
    s = grab(o1636, rf"^SEG {tag} 62full_half 2021-23=([\d.]+) 2024-26=([\d.]+) 2021=([\d.]+) 2022=([\d.]+) 2023=([\d.]+) 2024=([\d.]+) 2025=([\d.]+) 2026=([\d.]+)", tag+"seg")
    d.update(seg1=float(s.group(1)), seg2=float(s.group(2)),
             years=[float(s.group(i)) for i in range(3,9)])
    fl = grab(o1636, rf"^FIVELINE {tag} TOTAL (\d)/5 ge2_target_med>=2: (YES|NO) med=([\d.]+)", tag+"fl")
    d.update(score=int(fl.group(1)), ge2=fl.group(2))
    assert abs(float(fl.group(3)) - d["med"]) < 1e-9
    d["incr"] = fnum(o1636, rf"^FIVELINE {tag} L4_rand_incr>0\.2 PASS incr=([\d.]+)", tag+"incr")
    d["res_p10"] = fnum(o1636, rf"^FIVELINE {tag} L5_resample_p10>1 PASS resample_p10=([\d.]+)", tag+"res")
    d["eqw"] = fnum(o1636, rf"^EQW_LOCAL {tag} 62full_half terminal=([\d.]+)", tag+"eqw")
    return d
odd, even = half("ODD"), half("EVEN")
full_med = fnum(o1636, r"^ANCHOR_FULL 62full cost=0\.005 med=([\d.]+)", "full_med")
full_wk_mean = fnum(o1636, r"^ANCHOR_FULL 62full cost=0\.005 .*wk_mean_med=([\d.]+)", "full_wk_mean")
full_trades = int(fnum(o1636, r"^ANCHOR_FULL 62full cost=0\.005 .*trades_med=(\d+)", "full_trades"))
full_mdd = fnum(o1636, r"^ANCHOR_FULL 62full cost=0\.005 .*mdd_med=(-[\d.]+)", "full_mdd")
full_wk_t = fnum(o1636, r"^ANCHOR_FULL 62full cost=0\.005 .*wk_t_vsEQW_med=([\d.]+)", "full_wk_t")
assert "VERDICT both_halves_5of5=True PASSING_CANDIDATE" in o1636
assert "8槽" in r1636 and "elig[t]入场复核残余" in r1636  # 8-slot / elig[t] residual anchors

# ---- extract cross-checks: 1634 / 1635 / 1637 / TODO 1614+1629 ----
mt = grab(o1634, r"多重检验存活 (\d+)/(\d+)（出处1614）", "1634_mt"); mt_a, mt_b = int(mt.group(1)), int(mt.group(2))
todo1614 = grab(todo, r"^1614\..*?存活(\d+)/(\d+)", "todo1614")
assert (int(todo1614.group(1)), int(todo1614.group(2))) == (mt_a, mt_b), "1614 TODO vs 1634 mismatch"
nom = grab(o1634, r"62名义判定 (\d+)/(\d+)（出处1629）", "1634_nom")
todo1629 = grab(todo, r"^1629\..*?62全修正名义(\d+)/(\d+)\(终值([\d.]+)", "todo1629")
assert (nom.group(1), nom.group(2)) == (todo1629.group(1), todo1629.group(2))
assert abs(float(todo1629.group(3)) - full_med) < 1e-9
fresh = {y: fnum(o1635, rf"^YEAR{y}_FRESH 62full cost=0\.005 med=([\d.]+)", f"fresh{y}") for y in (2022,2023,2024,2025,2026)}
splice = fnum(o1635, r"^SPLICE36 62full cost=0\.005 med=([\d.]+)", "splice")
share2025 = math.log(fresh[2025]) / sum(math.log(fresh[y]) for y in (2024,2025,2026))  # log share of splice
w4 = grab(o1637, r"^VERDICT frozen odd=(\d)/5 even=(\d)/5 both_pass=False", "1637_w4")
assert "62_SLOTS 8-slot" in o1638 and "elig[2026-12-14]" in o1638

# ---- grading table (pass / fail / unverified) ----
P("=== 1644 1636过线候选定级 + 纸面判死线预注册（只用已有output数字，无新回测）===")
P(f"ANCHOR full_med={full_med:.4f} full_trades_med={full_trades} full_mdd_med={full_mdd:.4f} full_wk_t_vsEQW={full_wk_t:.3f} full_wk_mean={full_wk_mean:.5f}")
for name, d in (("ODD奇半", odd), ("EVEN偶半", even)):
    P(f"{name} med={d['med']:.4f} p10={d['p10']:.4f} p90={d['p90']:.4f} mdd={d['mdd']:.4f} worst={d['mdd_worst']:.4f} "
      f"segs={d['seg1']:.4f}/{d['seg2']:.4f} years={'/'.join(f'{y:.4f}' for y in d['years'])} "
      f"wk_t_vsEQW={d['wk_t']:.3f} wk_t_vs0={d['wk_t0']:.3f} wk_mean={d['wk_mean']:.5f} nweeks={d['nweeks']} "
      f"trades_med={d['trades']} rand_incr={d['incr']:.4f} resample_p10={d['res_p10']:.4f} eqw={d['eqw']:.4f} fiveline={d['score']}/5 ge2={d['ge2']}")
P(f"CROSS 1635 fresh2022-2026={'/'.join(f'{fresh[y]:.4f}' for y in sorted(fresh))} splice36={splice:.4f} log_share_2025_in_splice={share2025:.4f}")
P(f"CROSS 1629 nominal={nom.group(1)}/{nom.group(2)} (TODO checked line, cross-checked vs 1634) ; 1614 multiple_testing_survivors={mt_a}/{mt_b} (TODO+1634 agree)")
P(f"CROSS 1637 W4 frozen odd={w4.group(1)}/5 even={w4.group(2)}/5 both_pass=False (context: W4 not candidate)")
P("")
P("--- 定级表（过/不过/未核实）---")
rows = [
 ("五线全样本(1636锚点复现)", "过", f"full med={full_med:.4f} ANCHOR match (1636 output)"),
 ("分半五线 奇半", "过" if odd["score"]==5 else "不过", f"{odd['score']}/5 med={odd['med']:.4f}"),
 ("分半五线 偶半", "过" if even["score"]==5 else "不过", f"{even['score']}/5 med={even['med']:.4f}"),
 ("中位>=2目标 奇半", "过" if odd["med"]>=2 else "不过", f"{odd['med']:.4f} < 2 (ge2={odd['ge2']})"),
 ("中位>=2目标 偶半", "过" if even["med"]>=2 else "不过", f"{even['med']:.4f} (ge2={even['ge2']})"),
 ("单票可执行(用户单票规则)", "不过", "8槽组合口径 (1636/1635 report, 1638 62_SLOTS 8-slot); 非单票"),
 ("周t显著(vs等权, 两半)", "不过", f"奇{odd['wk_t']:.3f}/偶{even['wk_t']:.3f} 约1.0, 全{full_wk_t:.3f}; 未校正多重检验"),
 ("多重检验存活(1614)", "不过", f"{mt_a}/{mt_b}"),
 ("1629名义三线", "不过", f"{nom.group(1)}/{nom.group(2)} (滚动OOS当时未核实; 1635补滚动稳定性但非真OOS)"),
 ("elig[t]入场复核残余", "未核实", "沿1625未修 (1636 report); 1638 elig[2026-12-14]入场日才可知"),
 ("年份集中2025", "不过", f"fresh2025={fresh[2025]:.4f} log占拼接{share2025:.1%}; 奇半2025={odd['years'][4]:.4f} 2026={odd['years'][5]:.4f}"),
 ("真OOS(规则选择层)", "未核实", "规则经历史筛选; 真OOS自2026-12-14纸面起 (1635/1636 NOTE)"),
 ("退市覆盖/isST戳义", "未核实", "沿1625未核实清单 (1636 report)"),
]
for k, v, note in rows: P(f"GRADE {k}: {v} | {note}")
P("GRADE_SUMMARY 定级=过线候选(五线+分半门槛)但降格标注: 非单票/奇半未达2/周t约1.0/多重检验0存活/elig残余/2025集中; 不等于可执行单票策略, 不报真钱")

# ---- preregistration (NEW thresholds, fixed before 2026-12-14 paper start) ----
# Expected pace from extracted weekly mean; judgment horizon PREREG=120 trading days (~24 weeks).
weeks = 24
exp_term = (1 + full_wk_mean) ** weeks
pass_term = math.exp(0.5 * math.log(exp_term))  # half the expected log gain
entries_per_day = full_trades / 1431  # 1431 = panel ndays extracted below check
ndays = int(fnum(o1636, r"ndays=(\d+)", "ndays")); entries_per_day = full_trades / ndays
P("")
P("--- 纸面判死线预注册 PREREG（2026-12-13事前定死，2026-12-14起算，不许事后改/不换口径救活）---")
P(f"PREREG_DERIVE wk_mean={full_wk_mean:.5f} horizon_weeks={weeks} expected_terminal={exp_term:.4f} pass_terminal_half_log={pass_term:.4f} entries_per_day_hist={entries_per_day:.4f} expected_entries_120d={entries_per_day*120:.1f}")
P("PREREG 口径: 62全修正8槽原样(1630冻结口径), 0.5%往返成本, t收盘买/持10日收盘卖, elig[t]复核结果逐笔记录(残余不修只记), 纸面净值=8槽等权现金含空槽")
P("PREREG 样本量/期限: 主判定时点=2026-12-14起第120个交易日收盘; 若届时已完成成交<40笔, 顺延至满40笔或第180个交易日孰先(顺延只此一次, 事前定死); 中途不判定、不改线")
P("PREREG 判死(任一触发即死, 降级观察不再报候选): (a)主判时纸面终值<1.0000; (b)已完成成交净均值(扣0.5%成本)<=0; (c)纸面净值相对等权基准同期终值比<=1.0000; (d)任一时点回撤<=-30%(硬停, 不等主判)")
P(f"PREREG 通过(全部满足才维持候选并可报): 终值>={pass_term:.4f}(=历史周均值24周期望终值{exp_term:.4f}的半对数) 且 净均值>0 且 相对等权比>1.0000 且 回撤>-30%")
P("PREREG 灰区: 终值在[1.0000, 通过线)或三项不一致 = 不通过不判死, 定级降观察, 不延长、不改线、不换分半/阈值重跑; 新证据只能来自下一预注册窗")
P("PREREG 记录: 逐日信号/elig[t]复核/成交/净值/等权基准同表记录; 缺字段日记缺失不补造; 周t只描述不作显著性宣称(历史周t约1.0, 短窗无检验力)")

# ---- DAILY increment: verbatim conclusions 1634-1639 from each report's ## 结论 ----
P("")
P("--- DAILY_2026-12-13增量稿 并入1634-1639六结论（逐字抽取校验）---")
concl = {}
for n in range(1634, 1640):
    txt = read(WS/f"{n}_task/report.md")
    m = grab(txt, r"^## 结论\s*\n\s*\n(.+?)\s*$", f"concl{n}")
    # take first paragraph only
    concl[n] = m.group(1).split("\n\n")[0].strip()
    P(f"DAILY_ITEM {n} VERBATIM: {concl[n]}")
rep_path = WS/"1644_task/report.md"
if rep_path.exists():
    rep = read(rep_path)
    for n, c in concl.items():
        ok = c in rep
        P(f"CHECK daily_verbatim_{n}_in_1644_report={'PASS' if ok else 'FAIL'}")
        assert ok, f"1634-1639 conclusion {n} not verbatim in report.md"
else:
    P("CHECK daily_verbatim_in_report=SKIP report.md not yet written")
P(f"DAILY_SUMMARY items=6 passing_candidate_items=1 (1636 only, with downgrade labels above); others no-passing/dry-run/framework per verbatim text")
P("NOTE 本项无新回测; P2表无新回测处写未核实/沿用锚点; 不改HELPER_TODO.md, 不推DAILY全文")
P("DONE")
print("\n".join(out))
