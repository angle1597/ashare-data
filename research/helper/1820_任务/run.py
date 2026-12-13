#!/usr/bin/env python3
"""1820 w分布形状取证准备：只做清单与已核实锚点算术校验，不实测w分布。
锚点转录自 research/helper/1815_任务/report.md (sha 0a03ba90) 与
research/helper/1810_任务/report.md (sha 97a72d75)，2026-12-13 拉取 status=200。
逐笔明细字段是否存在/字段名：两报告均未给出，一律未核实。
"""
import math

# 已核实锚点（1815/1810）
A = dict(w_mean=4.00, cand_days=736, total_days=1431, base_trades_med=98,
         d10_trades_med=96, d10_jaccard=0.9797, d19_jaccard_mean=0.0822,
         d19_trades_mean=79.11, hold=10, seeds=30)

# 需从1805/1810逐笔明细提取的字段清单：(组, 字段, 用途/口径, 状态)
FIELDS = [
 # A 基线逐齿（每seed每齿一行）
 ("A基线逐齿","seed","30种子标识；w按seed分组与pooled两口径都需","未核实"),
 ("A基线逐齿","tooth_idx","齿序；相邻齿配对算w，末齿右删失标记","未核实"),
 ("A基线逐齿","attempt_idx/date","基线attempt交易日序号(0..1430)与日期；w主定义锚点","未核实"),
 ("A基线逐齿","entry_idx/date","实际入场日；封死涨停替补/顺延使entry!=attempt时区分","未核实"),
 ("A基线逐齿","entry_defer_days+reason","入场顺延天数与原因(封死涨停替补等)；吸附例外分解","未核实"),
 ("A基线逐齿","sched_exit_idx","计划离场=entry_idx+10(或attempt+10，须核实引擎定义)；w_sched分母","未核实"),
 ("A基线逐齿","actual_exit_idx/date","实际离场日；w_actual=next_attempt-actual_exit","未核实"),
 ("A基线逐齿","exit_defer_days+reason","离场顺延(跌停/停牌)天数与原因；间隔分解10+顺延+w_actual","未核实"),
 ("A基线逐齿","next_attempt_idx","下一齿attempt序号；w_sched=next-(attempt+10)主口径候选","未核实"),
 ("A基线逐齿","is_last_tooth/censored","末齿无下一齿/离场越窗右删失，剔除且计数","未核实"),
 ("A基线逐齿","code","成交代码；仅核对齿身份/去重，不用于挑票","未核实"),
 # B 日历/候选日（算条件密度与直接吸附指示）
 ("B日历候选","trade_idx/date全1431日","交易日序号↔日期映射；所有间隔以交易日计","未核实"),
 ("B日历候选","is_candidate_day","逐日候选标志(736/1431)；核w区间内确无候选日","未核实"),
 ("B日历候选","pool_size+gate_pass","逐日池大小与gate(817/1430)；候选定义复核","未核实"),
 ("B日历候选","is_occupied(seed,idx)","逐seed占用标志；区分空池间隙与占用期候选日","未核实"),
 # C δ=10平移逐attempt（校验w口径与均值4.00对账）
 ("C平移校验","seed+delta+src_tooth_idx","平移attempt来源齿；与基线齿配对","未核实"),
 ("C平移校验","shifted_idx","平移落点=attempt+10；吸附起点","未核实"),
 ("C平移校验","snapped_idx","顺延后落点；snap_delay=snapped-shifted，应≈w_sched","未核实"),
 ("C平移校验","dedup/skipped_flag+reason","去重/占用跳过标志；Jaccard0.9797与96笔对账","未核实"),
 ("C平移校验","matched_base_tooth_idx","吸附命中的基线齿序；例外齿定位","未核实"),
]

# 派生量口径（预登记，实测时不得换口径救活）
DERIVED = [
 ("w_sched","next_attempt_idx-(attempt_idx+10)","主口径候选：与δ=10 snap_delay同定义，均值须对账4.00"),
 ("w_actual","next_attempt_idx-actual_exit_idx","辅口径：剔离场顺延后的纯等候选天数，与w_sched并报"),
 ("P(w=0)","mean(w_sched==0)","1815核心缺口；w=0时δ=20落点恰在保证起点"),
 ("w分位","q10/q25/q50/q75/q90/q95/max","预登记线性插值(numpy默认linear)并报n；另报直方图0,1,2,3,4,5-7,8-10,>10"),
 ("w尾部","P(w<=1),P(w<=2),P(w>=8),P(w>=10),sd","形状判读：零集中vs均匀；sd与均值4.00并报"),
 ("s_emp","mean(a**w_sched), a=695/1431","经验吸附式(独立性+全窗密度假设下)；非真实s，条件密度未核实"),
 ("s_direct","mean([t+20,t+20+w1)内无候选日)","需B组逐日标志；与s_emp对照，差=条件密度/聚集效应"),
 ("(w1,w2)联合","相邻w对相关与P(w2=0|w1)","δ=20吸附只用w1，联合仅查梳齿记忆性，描述用"),
 ("分组","pooled全seed + 逐seed中位(IQR)","seed共享同一日历/候选日(是否共享未核实)，齿非独立样本，分位只描述不作独立推断"),
]

CHECKS = []
def chk(name, cond, detail):
    CHECKS.append((name, bool(cond), detail))

p = A["cand_days"]/A["total_days"]; a = 1-p
chk("候选密度p=736/1431≈0.5143", abs(p-0.5143)<5e-5, f"p={p:.6f}")
chk("a=695/1431≈0.4857", abs(a-695/1431)<1e-12 and abs(a-0.4857)<5e-5, f"a={a:.6f}")
chk("Jensen下界a^4≈0.0556", abs(a**4-0.0556)<5e-5, f"a^4={a**4:.6f}")
chk("平均间隔10+4=14.00", A["hold"]+A["w_mean"]==14.00, "14.00")
chk("窗口/笔数1431/98≈14.6020", abs(1431/98-14.6020)<5e-5, f"{1431/98:.6f}")
chk("δ=20纯边界J=(98-2)/98≈0.9796", abs(96/98-0.9796)<5e-5, f"{96/98:.6f}")
chk("δ=10纯边界J=97/98≈0.9898", abs(97/98-0.9898)<5e-5, f"{97/98:.6f}")
chk("δ=10留存96/98≈0.9796", abs(A["d10_trades_med"]/A["base_trades_med"]-0.9796)<5e-5, f"{96/98:.6f}")
chk("字段清单非空且状态全未核实", len(FIELDS)>=20 and all(f[3]=="未核实" for f in FIELDS), f"n_fields={len(FIELDS)}")
chk("三组字段齐全", {f[0] for f in FIELDS}=={"A基线逐齿","B日历候选","C平移校验"},
    str(sorted({f[0] for f in FIELDS})))
chk("派生口径含P(w=0)与分位", any("P(w=0)" in d[0] for d in DERIVED) and any("分位" in d[0] for d in DERIVED),
    f"n_derived={len(DERIVED)}")

print("1820 w分布形状取证准备（只准备不实测）")
print(f"锚点: w均值={A['w_mean']:.2f}日 候选日={A['cand_days']}/{A['total_days']} p={p:.4f} a={a:.4f} a^4={a**4:.4f}")
print(f"基线成交中位={A['base_trades_med']}笔 δ=10成交中位={A['d10_trades_med']}笔 J={A['d10_jaccard']} δ=1-9 J均值={A['d19_jaccard_mean']}")
print(f"\n字段清单 n={len(FIELDS)}（存在性/字段名全部未核实，须查1805/1810逐笔明细）")
for g,f,u,s in FIELDS: print(f"[{g}] {f} | {u} | {s}")
print(f"\n派生口径 n={len(DERIVED)}（预登记）")
for n,d,u in DERIVED: print(f"{n} = {d} | {u}")
print("\n实测前置门（任一不过先停、写明原因，不换口径）:")
for i,g in enumerate([
 "明细可得且一行一齿(seed,tooth_idx)唯一，行数与98笔中位/30种子量级对账（精确总行数未核实）",
 "w_sched均值对账1810的4.00（容差±0.05，四舍五入级）；对不上先查sched_exit定义(attempt+10 vs entry+10)",
 "δ=10 snap_delay逐齿≈w_sched、成交96笔/J0.9797复现；例外齿逐项归因(入场替补/离场顺延/末齿越界)",
 "末齿/越窗删失计数单列，不进w分母；首齿前导跨度不进w",
 "候选日总数复现736/1431；w区间内无候选日逐齿校验通过率报数",
],1): print(f"G{i}. {g}")
fails=[c for c in CHECKS if not c[1]]
print(f"\nchecks {len(CHECKS)} fails {len(fails)}")
for n,ok,d in CHECKS: print(f"{'PASS' if ok else 'FAIL'} {n} ({d})")
raise SystemExit(1 if fails else 0)
