#!/usr/bin/env python3
"""5617 多重检验校正:trials口径下限/估计 + 62 Bonferroni/BH校正显著性。
不跑新回测。可复算量:本地*_task目录计数、本地HELPER_TODO快照编号行/勾选/审计关键词启发式分类。
给定口径(任务书/既有记录,非本脚本核实):HELPER_TODO编号至5616;累计topic 548/632;
4019先例 Bonferroni p=1.0000、已记录trials下限15000/估计上沿18723;
62原始p:4012同池随机安慰剂经验p=0.0040(99.70分位);周t 5601中位种子t=1.87(260周)/3071口径t=1.3381。
精确trials总数未核实:一项可含参数网格/多成本/多种子/分层多格,审计项又非真规则尝试,两向偏差不可净额编造。
formal_pass=0。"""
import math, pathlib, re
from scipy import stats

W = pathlib.Path.home() / "workspace"
ALPHA = 0.05

# ---- 可复算:本地任务目录 ----
dirs = sorted(p.name for p in W.glob("[0-9]*_task") if p.is_dir() and p.name != "5617_task")
nums = [int(re.match(r"(\d+)", d).group(1)) for d in dirs]
print(f"LOCAL task_dirs_excl_self={len(dirs)} min={min(nums)} max={max(nums)} "
      f"dirs_ge5000={sum(n>=5000 for n in nums)} dirs_ge4000={sum(n>=4000 for n in nums)}")
print("NOTE 本地目录只是本机留存子集(并行/未同步/已清理未核实),不等于HELPER_TODO编号至5616的全量")

# ---- 可复算:本地HELPER_TODO快照(陈旧,仅作审计vs真规则构成的启发式样本) ----
todo = W / "helper_current" / "HELPER_TODO.md"
lines = todo.read_text(encoding="utf-8", errors="replace").splitlines()
item_re = re.compile(r"^(\d+)\.\s")
items = [ln for ln in lines if item_re.match(ln)]
checked = [ln for ln in items if "✅" in ln]
AUDIT_KW = ("核对", "审计", "清单", "就绪", "缺口", "干跑", "排程", "记录稿", "材料包",
            "汇总", "验收", "冻结", "纸面", "流程", "执行单", "监控", "爬虫", "数据")
RULE_KW = ("终值", "回测", "过滤", "选股", "策略", "参数", "阈值", "分层", "对照", "安慰剂")
audit_like = [ln for ln in items if any(k in ln for k in AUDIT_KW)]
rule_like = [ln for ln in items if any(k in ln for k in RULE_KW)]
both = [ln for ln in items if any(k in ln for k in AUDIT_KW) and any(k in ln for k in RULE_KW)]
neither = [ln for ln in items if not any(k in ln for k in AUDIT_KW + RULE_KW)]
print(f"LOCAL_TODO_SNAPSHOT path=helper_current/HELPER_TODO.md lines={len(lines)} "
      f"numbered_items={len(items)} checked={len(checked)} "
      f"max_no={max(int(item_re.match(ln).group(1)) for ln in items)}")
print(f"HEURISTIC audit_kw={len(audit_like)} rule_kw={len(rule_like)} both={len(both)} neither={len(neither)} "
      f"audit_share={len(audit_like)/len(items):.4f} rule_share={len(rule_like)/len(items):.4f}")
print("NOTE 快照编号远低于5616(陈旧)且关键词分类只是启发式,构成比例外推到5616未核实")

# ---- 62 原始 p(注明口径) ----
p_emp = 0.0040                      # 4012 同池随机安慰剂1000次经验p,实际2.7307居99.70分位
t_5601, df_5601 = 1.87, 260 - 1     # 5601 中位种子(种子21)260周log和t
t_3071 = 1.3381                     # 3071/4019口径周t,自由度未核实->正态近似(偏乐观)
p_t5601_2 = 2 * stats.t.sf(abs(t_5601), df_5601)
p_t5601_1 = stats.t.sf(t_5601, df_5601)
p_t3071_2 = 2 * stats.norm.sf(abs(t_3071))
print(f"RAW_P empirical_placebo_4012 p={p_emp:.4f} (99.70pct,未计多重试验)")
print(f"RAW_P weekly_t_5601 t={t_5601} df={df_5601} p_two={p_t5601_2:.4f} p_one={p_t5601_1:.4f}")
print(f"RAW_P weekly_t_3071 t={t_3071} df=未核实 normal_approx p_two={p_t3071_2:.4f} p_one={p_t3071_2/2:.4f}")

# ---- trials 情景(下限/估计,非精确总数) ----
# 632:累计topic数(548/632记录口径)——真规则尝试的硬下限代理(topic内参数变体未计,故仍是下限)
# 5616:HELPER编号上限——含大量审计/诊断/纸面项,不能全算trials;按真规则占比情景折算(占比未核实)
# 15000/18723:4019已记录校正下限/估计上沿(历次记录,重叠口径未核实)
scen = [("topic累计632(真规则下限代理)", 632),
        ("HELPER编号5616x真规则占比10%(情景,占比未核实)", round(5616 * 0.10)),
        ("HELPER编号5616x真规则占比25%(情景,占比未核实)", round(5616 * 0.25)),
        ("HELPER编号5616x真规则占比50%(情景,占比未核实)", round(5616 * 0.50)),
        ("HELPER编号5616全算(上界代理,明知高估)", 5616),
        ("4019已记录下限15000", 15000),
        ("4019已记录估计上沿18723(重叠未核实)", 18723)]
for name, m in scen:
    bonf_emp = min(1.0, m * p_emp)
    bonf_t = min(1.0, m * p_t5601_2)
    # BH:q=min(1,m*p/rank);62为被挑出的最优候选,rank=1为基准;另给rank=3/10敏感性
    bh = {r: min(1.0, m * p_emp / r) for r in (1, 3, 10)}
    rank_needed = math.ceil(m * p_emp / ALPHA)   # BH q<=0.05所需最小rank
    m_max_bonf = int(ALPHA / p_emp)              # Bonferroni存活所需m上限
    print(f"SCEN {name} m={m} alpha/m={ALPHA/m:.3e} bonf_p_emp={bonf_emp:.4f} "
          f"bonf_p_weeklyt5601={bonf_t:.4f} BH_q_rank1={bh[1]:.4f} rank3={bh[3]:.4f} rank10={bh[10]:.4f} "
          f"BH_rank_needed_for_q<=0.05={rank_needed} expected_false_pos_at_p0.004={m*p_emp:.2f}")
print(f"SURVIVAL empirical p=0.0040 Bonferroni存活需 m<={int(ALPHA/p_emp)}; "
      f"周t5601双侧p={p_t5601_2:.4f} 未校正(m=1)即>{ALPHA},校正与否都不显著")
print("ASSERT 4019先例复现: m=15000 bonf=min(1,15000*0.0040)=1.0000")
assert min(1.0, 15000 * p_emp) == 1.0
assert all(min(1.0, m * p_emp) == 1.0 for _, m in scen)  # 连632下限都封顶
print("formal_pass=0")
print("DONE 5617")
