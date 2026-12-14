#!/usr/bin/env python3
"""4039 预检BLOCKED项清障: P11成本公式 / P12哈希基线 / P07影子判定口径. 只清障不下单不启用信号."""
import hashlib, os
from pathlib import Path

HOME = Path.home()
OUT = Path(__file__).resolve().parent / "output.txt"
lines = []
def p(s=""):
    lines.append(s); print(s)

p("4039 预检BLOCKED项清障 (paper only, 不下单, 不启用信号)")
p("SRC 4034=~/workspace/4034_task/report.md+output.txt 4023缺口9 4028滑点表(成本与滑点两回事)")

# ---------- P11 成本公式 ----------
# 4016: net = sell/buy*(1-0.005)-1 = (1+r)*0.995-1   (0.5%按卖出额/毛回收额乘性扣)
# 3079: slot *= (1+r-0.005)        => net = r-0.005    (0.5%按槽初始本金加性扣)
p("")
p("== P11 成本公式复算 ==")
p("FORMULA_4016 net=(1+r)*(1-0.005)-1  # 0.5%按卖出回收额乘性扣")
p("FORMULA_3079 net=r-0.005            # 0.5%按槽初始本金加性扣(3079 P1:往返成本0.5%卖出时扣)")
p("DIFF_3079_MINUS_4016 = 0.005*r  (代数恒等, 与r符号同号)")
for r in (-0.50, -0.10, 0.0, 0.10, 0.50, 1.00):
    n4016 = (1 + r) * (1 - 0.005) - 1
    n3079 = r - 0.005
    p(f"COST_GRID gross_r={r:+.2f} net_4016={n4016:+.6f} net_3079={n3079:+.6f} diff_3079-4016={n3079-n4016:+.6f} nav_diff_per_trade_1of8slot={(n3079-n4016)/8:+.8f}")
# 4023示例复核
r = 0.10
p(f"CHECK_4023_EXAMPLE gross_r=+0.10 net_4016={(1+r)*0.995-1:.6f} net_3079={r-0.005:.6f} diff={0.005*r:.6f} (4023登记0.094500/0.095000/0.000500)")
assert abs(((1+r)*0.995-1) - 0.0945) < 1e-12 and abs((r-0.005) - 0.095) < 1e-12
# 影响量级估算(标注估算): 80笔评估门槛(E1), 1/8槽, 近似NAV相对差 ~= sum(0.005*r_i/8), 忽略复利二阶项
p("IMPACT_ESTIMATE 估算(非实测): NAV相对差近似=sum_i(0.005*r_i/8), 忽略复利二阶与槽再平衡细节")
for n, avg_r in ((80, 0.00), (80, 0.02), (80, 0.05), (80, 0.10), (80, -0.02)):
    approx = n * 0.005 * avg_r / 8
    p(f"IMPACT_SCENARIO trades={n} avg_gross_r={avg_r:+.2f} nav_rel_diff_3079_vs_4016~{approx:+.6f} ({approx*100:+.4f}%) 估算")
p("IMPACT_NOTE 单笔r=+10%时净值差仅0.00006250(0.625bp,1/8槽); 80笔avg_r=+5%估算累计约+0.25%净值, 远小于E2通过线1.10与净值1.0的10%间隔, 但足以在临界值附近翻转E2/E3笔均符号判定(r均值近0时差也近0, 故翻转风险自限)")

# ---------- P12 哈希基线 ----------
p("")
p("== P12 哈希基线 (2026-12-15 建立, 明日比对) ==")
p("BASELINE_FORMAT 每行: <sha256>  <绝对路径>  (sha256sum -c 兼容); 元数据行以#开头: # date|bytes|role|path")
baseline = [
    ("data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz", "面板主输入(预期每日16:30爬取后合法变化)"),
    ("data-3y/manifest.md", "面板manifest(随面板合法变化)"),
    ("data-3y/summary.json", "面板summary"),
    ("data-3y/gap_20261214.csv", "2026-12-14增量gap"),
    ("4021_task/output.txt", "纸面首行/账本14列模板引用(应不变)"),
    ("4023_task/output.txt", "判据台账18条(应不变)"),
    ("4027_task/output.txt", "isST补数验收(应不变)"),
    ("4028_task/output.txt", "滑点记录表13字段(应不变)"),
    ("4034_task/output.txt", "预检13项干跑(应不变)"),
    ("4034_task/report.md", "预检清单报告(应不变)"),
]
p("BASELINE_BEGIN date=2026-12-15")
n_ok = 0
for rel, role in baseline:
    fp = HOME / "workspace" / rel
    if not fp.exists():
        p(f"# MISSING|{rel}|{role}")
        continue
    h = hashlib.sha256()
    with open(fp, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    p(f"# 2026-12-15|{fp.stat().st_size}|{role}|{fp}")
    p(f"{h.hexdigest()}  {fp}")
    n_ok += 1
p(f"BASELINE_END files_hashed={n_ok}/{len(baseline)}")
p("COMPARE_METHOD 明日: 提取BASELINE_BEGIN..END间非#行存为baseline_20261215.sha256后跑 sha256sum -c; 面板/manifest变化须同时核最新数据日与rows推进(16:30爬取)才算可解释, 最新日未推进而哈希变=F3冲突停记账; 其余文件任一FAILED且无书面原因=F3停记账; 全OK=P12 PASS")

# ---------- P07 影子口径 ----------
p("")
p("== P07 影子判定口径(写死) ==")
p("SHADOW_DEF shadow_proxy=同三因子同漏斗但跳过isST剔除的代理复算; 字段名固定 shadow_proxy_elig/shadow_proxy_candidates/shadow_burst_gt20, 禁用formal前缀")
p("SHADOW_LEDGER 影子候选只写日报备注/影子清单列, 候选数列写'正式0(影子代理N,未核实)', 爆发门列写'爆发日门正式判定未核实; isST缺失fail-closed不进槽'")
p("SHADOW_PROHIBIT 不进槽/不计净值/不计paper腿/不计已平仓/不计E5爆发日计数/不作正式爆发判定(shadow<=20不证明formal<=20: 分位在elig内算, isST剔除改变分位阈值, 候选集非子集关系)")
p("SHADOW_NOBACKFILL isST补齐验收后自次一信号日起恢复正式判定; 已BLOCKED日影子行原样保留, 不回填不改判不补进槽(3079 P2)")
p("SHADOW_TODAY 2026-12-14信号日 shadow_proxy_elig=2836 shadow_proxy_candidates=2 [sh603380,sz001234] shadow_burst_gt20=0 formal判定=BLOCKED未核实 (4034 P07)")

p("")
p("SUMMARY P11_diff_source=0.005*r乘性vs加性 P11_recommend=3079加性式(待冻结方确认) P12_baseline_files=%d P07_shadow=只记影子账不进正式不回填 order_placed=0 signal_enabled=0 formal_pass=0" % n_ok)
p("formal_pass=0")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
