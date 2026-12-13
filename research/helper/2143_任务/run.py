#!/usr/bin/env python3
"""2143 首日空账判定预注册干跑: A无信号 / B全事前失败 / C记录器失败.
口径源: 2128单次计数分区 + 2137判停表 + 2117审计/缺失/版本纪律. 纯本地构造, 不联网不下单.
核心: 三种空账 filled 均为0, 但分母与判停归属不同; NA(0/0)绝不记0%.
"""
import math

CHECKS = []
def check(name, cond):
    CHECKS.append((name, bool(cond)))
    print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")

def wilson(s, n, z=1.959964):
    if n == 0: return (None, None)
    p = s / n; d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d
    h = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return (max(0.0, c-h), min(1.0, c+h))

MILESTONES = (30, 43, 97, 385)
def judge(s, n):
    """2137定版: 只在里程碑判; 返回判停/达标/未判定/未达里程碑/NA"""
    if n == 0: return "NA_0/0不判定"
    if n not in MILESTONES: return "未达里程碑不判定"
    lo, hi = wilson(s, n)
    if hi < 0.90: return "判停"
    if lo >= 0.90: return "达标"
    return "未判定"

def fmt(s, n):
    return "NA(0/0)" if n == 0 else f"{s}/{n}={s/n:.4f}"

class Leg:
    """单腿账: issued/exec(=attempts)/filled + 空账原因计数, 分腿不合并判定(2117)."""
    def __init__(self, name):
        self.name = name
        self.issued = 0; self.exec_ok = 0; self.filled = 0
        self.precheck_fail = 0        # B类终类
        self.attempt_unfilled = 0     # 含封死/停牌/整手/不可核实(C2b)
        self.zero_days = 0            # A类天数
        self.missing_days = 0         # C1类天数(issued未知)
        self.recorder_fail_signals = 0  # C2类已知信号数
    @property
    def attempts(self): return self.exec_ok  # 2128: 尝试=可执行
    def invariant(self):
        return self.filled <= self.attempts <= self.issued and \
            self.issued == self.precheck_fail + self.attempt_unfilled + self.filled
    def audit(self):
        """2117: 点估计<95%触发审计(任一率, 分母>0时); 记录器失败另行即时审计."""
        a = []
        if self.issued and self.exec_ok/self.issued < 0.95: a.append("可执行审计")
        if self.attempts and self.filled/self.attempts < 0.95: a.append("填充审计")
        if self.missing_days or self.recorder_fail_signals: a.append("记录器审计")
        return a or ["无"]
    def report(self, tag):
        print(f"{tag} {self.name}: issued={self.issued} exec={fmt(self.exec_ok,self.issued)} "
              f"fill={fmt(self.filled,self.attempts)} filled={self.filled} "
              f"precheck_fail={self.precheck_fail} attempt_unfilled={self.attempt_unfilled} "
              f"zero_days={self.zero_days} missing_days={self.missing_days} "
              f"recorder_fail_signals={self.recorder_fail_signals}")
        print(f"   判停归属 exec:{judge(self.exec_ok,self.issued)} fill:{judge(self.filled,self.attempts)} "
              f"审计:{','.join(self.audit())} invariant={'OK' if self.invariant() else 'BROKEN'}")

# ---------- 入账规则(写死) ----------
def book_A(leg, recorder_heartbeat_ok, rule_evaluated):
    """A无信号: 须有记录器心跳+规则已评估的肯定证据, 否则不得记A(改记C1)."""
    if not (recorder_heartbeat_ok and rule_evaluated):
        return book_C1(leg)
    leg.zero_days += 1   # issued/exec/filled全不动; 不推进任何里程碑
    return "A"

def book_B(leg, n, reasons):
    """B全事前失败: issued+=n, exec+=0, attempts不变(0), fill=NA不是0%."""
    assert n > 0 and len(reasons) == n
    leg.issued += n; leg.precheck_fail += n
    return "B"

def book_C1(leg):
    """C1记录器失败且issued未知: 不编造分母, 里程碑冻结, 记缺失日, 不得冒充A."""
    leg.missing_days += 1
    return "C1"

def book_C2a(leg, n):
    """C2a已知issued但事前核查记录缺失: 计分母分子0(2117停采纪律), 不入填充分母.
       终类计precheck_fail以守分区, 但原因码=记录器, 判停归可执行/管线, 不归填充."""
    leg.issued += n; leg.precheck_fail += n; leg.recorder_fail_signals += n
    return "C2a"

def book_C2b(leg, n):
    """C2b已证可执行但填充记录缺失: attempts+=n, filled+=0(不可核实保守记未填充,2117)."""
    leg.issued += n; leg.exec_ok += n; leg.attempt_unfilled += n
    leg.recorder_fail_signals += n
    return "C2b"

print("=== 情形A 无信号(12-14构造: 四腿规则评估完成, 均零发出) ===")
legsA = [Leg(x) for x in ("62_entry", "W4", "PANIC_entry", "formal0932")]
for l in legsA: book_A(l, True, True); l.report("A")
check("A_issued_exec_filled_all_zero", all(l.issued == l.exec_ok == l.filled == 0 for l in legsA))
check("A_rates_NA_not_zero", all(judge(l.exec_ok, l.issued).startswith("NA") and
                                 judge(l.filled, l.attempts).startswith("NA") for l in legsA))
check("A_no_milestone_no_audit", all(l.audit() == ["无"] for l in legsA))
# A的证据门: 无心跳的'无信号'必须改记C1
probe = Leg("probe"); r = book_A(probe, recorder_heartbeat_ok=False, rule_evaluated=False)
print(f"A证据门探针: 无心跳无评估 -> 记{r} zero_days={probe.zero_days} missing_days={probe.missing_days}")
check("A_without_evidence_reclassified_C1", r == "C1" and probe.zero_days == 0 and probe.missing_days == 1)

print("\n=== 情形B 信号全事前失败(构造: 62:1 ST误纳 / W4:2 带外+数据迟到 / 恐慌:1 无空槽 / 09:32:1 价<3) ===")
legsB = [Leg(x) for x in ("62_entry", "W4", "PANIC_entry", "formal0932")]
book_B(legsB[0], 1, ["ST误纳"]); book_B(legsB[1], 2, ["W4带外", "数据迟到"])
book_B(legsB[2], 1, ["恐慌无空槽"]); book_B(legsB[3], 1, ["价<3"])
for l in legsB: l.report("B")
check("B_exec_zero_fill_NA", all(l.exec_ok == 0 and l.attempts == 0 and l.filled == 0 for l in legsB))
check("B_audit_exec_only", all(l.audit() == ["可执行审计"] for l in legsB))
check("B_day1_no_milestone_no_stop", all(judge(l.exec_ok, l.issued) == "未达里程碑不判定" for l in legsB))
check("B_invariant", all(l.invariant() for l in legsB))

print("\n=== 情形C 记录器失败(三亚型) ===")
c1 = Leg("C1_issued未知"); book_C1(c1); c1.report("C")
c2a = Leg("C2a_已知issued核查记录缺失"); book_C2a(c2a, 2); c2a.report("C")
c2b = Leg("C2b_已证可执行填充记录缺失"); book_C2b(c2b, 2); c2b.report("C")
check("C1_no_fabricated_denominator", c1.issued == 0 and c1.zero_days == 0 and c1.missing_days == 1)
check("C2a_exec_fail_fill_NA", c2a.exec_ok == 0 and c2a.attempts == 0 and c2a.recorder_fail_signals == 2)
check("C2b_fill_zero_of_attempts", c2b.exec_ok == 2 and c2b.filled == 0 and c2b.attempts == 2)
check("C_all_recorder_audit", all("记录器审计" in l.audit() for l in (c1, c2a, c2b)))
check("C_invariant", all(l.invariant() for l in (c1, c2a, c2b)))

print("\n=== 累计到里程碑的判停归属(构造续跑, 验证归属不串) ===")
# B续: issued累计30全事前失败 -> 只判停可执行, 填充仍NA永不判停
b30 = Leg("B累计"); book_B(b30, 30, ["事前失败"]*30); b30.report("B30")
print(f"   Wilson95 exec0/30上界={wilson(0,30)[1]:.4f} (<0.90判停, 2137边界成功<=23)")
check("B30_stop_exec_only", judge(b30.exec_ok, b30.issued) == "判停" and judge(b30.filled, b30.attempts).startswith("NA"))
# C2a续: 同样30 -> 判停归可执行/管线(记录器), 不归填充
c2a30 = Leg("C2a累计"); book_C2a(c2a30, 30); c2a30.report("C2a30")
check("C2a30_stop_exec_only", judge(c2a30.exec_ok, c2a30.issued) == "判停" and judge(c2a30.filled, c2a30.attempts).startswith("NA"))
# C2b续: attempts30全不可核实 -> 只判停填充; exec30/30在n=30达标不可能=未判定(2137)
c2b30 = Leg("C2b累计"); book_C2b(c2b30, 30); c2b30.report("C2b30")
check("C2b30_stop_fill_only", judge(c2b30.filled, c2b30.attempts) == "判停" and judge(c2b30.exec_ok, c2b30.issued) == "未判定")
# C1续: 30个缺失日 -> 两率皆NA不判停, 但缺失日占比100%>30%不判定+审计(2117缺失纪律类推, 本项预注册)
c1x = Leg("C1累计")
for _ in range(30): book_C1(c1x)
c1x.report("C1x30")
missing_rate = c1x.missing_days / (c1x.missing_days + c1x.zero_days) if (c1x.missing_days + c1x.zero_days) else None
print(f"   缺失日占比={missing_rate:.4f} (>0.30不判定; 两率NA, 不判停任一率, 暂停判定先修记录器)")
check("C1x30_no_stop_but_no_judgment", c1x.issued == 0 and missing_rate > 0.30 and "记录器审计" in c1x.audit())
# A续: 30个零信号日 -> 仍0/0, 里程碑不推进, 不判停不审计(事件腿合法空账)
ax = Leg("A累计")
for _ in range(30): book_A(ax, True, True)
ax.report("Ax30")
check("Ax30_still_NA", ax.issued == 0 and ax.zero_days == 30 and ax.audit() == ["无"])
# 混合守恒: A日+B信号+C2b信号同腿, 分区仍守恒
mix = Leg("混合"); book_A(mix, True, True); book_B(mix, 1, ["ST误纳"]); book_C2b(mix, 1); mix.report("MIX")
check("mix_partition_invariant", mix.invariant() and mix.issued == 2 and mix.exec_ok == 1 and mix.filled == 0)

n_pass = sum(1 for _, ok in CHECKS if ok)
print(f"\nSUMMARY checks={len(CHECKS)} pass={n_pass} fail={len(CHECKS)-n_pass}")
print("VERDICT empty_ledger A:0/0_NA_no_milestone(requires_heartbeat+eval_evidence) "
      "B:exec0/issued_fill_NA_stop_exec_only_at_milestone "
      "C1:unknown_issued_no_denominator_missing_day_no_stop_no_judgment "
      "C2a:exec0/issued_stop_exec_pipeline C2b:fill0/attempts_stop_fill_only "
      "dry_run_only real_1214_outcome=unverified no_pass_claim")
