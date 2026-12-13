#!/usr/bin/env python3
# 1827 容量p10档桶外处置表
# 输入硬编码自1822 report (research/helper/1822_任务/report.md, gh_pat get-file拉取2026-12-13):
#   自洽桶[1500,3500)万, 本桶p*=0.648%(1812), A口径1774锚定 p10/中位=11.7/25.8万@(p*=1%),
#   交点Amt* p10/中位=1170/2580万, 情景p* 0.115/0.233/0.399/0.648/0.883/1.000%,
#   桶n=12342, 93497股日/73只, 覆盖73/3446.
# 本项只做恒等式处置表: p10档Amt*=1170万恒在桶外时A/B两口径本金与不可比标注.
# 不读分钟数据、不重跑回测、不扫阈值、不换分半. 金额Decimal半入舍入对齐1822表.
from decimal import Decimal as D, ROUND_HALF_UP
def f2(x): return str(D(x).quantize(D("0.01"), rounding=ROUND_HALF_UP))
BUCKET_LO, BUCKET_HI = D(1500), D(3500)        # 万
A_P10_AT_1PCT, A_MED_AT_1PCT = D("11.7"), D("25.8")  # 万
AMT_P10, AMT_MED = D(1170), D(2580)            # 万, 1822交点
SCEN = [(D("0.00115"), "[30000,inf)桶p*情景"), (D("0.00233"), "[10000,30000)桶p*情景"),
        (D("0.00399"), "[3500,10000)桶p*情景"), (D("0.00648"), "本桶p*(1812)"),
        (D("0.00883"), "[0,1500)桶p*情景"), (D("0.01000"), "1774的1%档参照(非p*)")]

print("== 1827 p10档桶外处置: 基本量 ==")
print(f"桶=[{BUCKET_LO:.0f},{BUCKET_HI:.0f})万 Amt*_p10={AMT_P10:.0f}万 Amt*_中位={AMT_MED:.0f}万")
print(f"p10低于桶下界={BUCKET_LO-AMT_P10:.0f}万 =下界的{float((BUCKET_LO-AMT_P10)/BUCKET_LO)*100:.1f}% ; "
      f"Amt需+{float(BUCKET_LO/AMT_P10-1)*100:.1f}%才入桶 ; p10/中位Amt={float(AMT_P10/AMT_MED):.3f}")
print(f"覆盖=73/3446={73/3446*100:.2f}% (覆盖不足未核实,继承1822)")

print("\n== A/B两口径本金随p* (万) 与不可比标注 ==")
print("p*% | 情景 | A_p10 | A中位 | B下界(1500*p*) | B上界(3500*p*) | B下-A_p10 | B下/A_p10 | B上/A_p10 | 标注")
for p, name in SCEN:
    a_p10 = A_P10_AT_1PCT * (p / D("0.01"))
    a_med = A_MED_AT_1PCT * (p / D("0.01"))
    b_lo, b_hi = BUCKET_LO * p, BUCKET_HI * p
    assert AMT_P10 * p == a_p10  # B公式套p10自身Amt恒等于A_p10, 无独立信息
    print(f"{float(p)*100:.3f} | {name} | {f2(a_p10)} | {f2(a_med)} | {f2(b_lo)} | {f2(b_hi)} | "
          f"+{f2(b_lo-a_p10)} | {float(b_lo/a_p10):.3f} | {float(b_hi/a_p10):.3f} | "
          f"A_p10<B下界,不可比:B下界对应1500万股非p10的1170万股")

print("\n== 本桶p*=0.648% 处置行 ==")
p = D("0.00648")
a_p10, b_lo, b_hi = A_P10_AT_1PCT*(p/D("0.01")), BUCKET_LO*p, BUCKET_HI*p
print(f"处置1 保留A口径: 本金={f2(a_p10)}万 (转录圆整7.6万); 对象=绑定额p10档股; "
      f"标注=唯一与p10档同对象口径,但p*为[1500,3500)桶估计套1170万股,适用性未核实")
print(f"处置2 误用B下界当p10容量: 本金={f2(b_lo)}万; 比A_p10高{f2(b_lo-a_p10)}万/"
      f"{float(b_lo/a_p10-1)*100:.1f}%; 标注=不可比禁用,对象错位(1500万股≠1170万股)")
print(f"处置3 误用B区间当p10容量带: [{f2(b_lo)},{f2(b_hi)})万; 上界为A_p10的{float(b_hi/a_p10):.3f}倍; "
      f"标注=不可比禁用,区间对应桶内成交额带非p10分位")
print(f"处置4 B公式套p10自身Amt: {AMT_P10:.0f}*{float(p)*100:.3f}%={f2(AMT_P10*p)}万=A_p10; "
      f"标注=恒等式无独立验证价值,不能当两口径互证")
p_alt = D("0.00883")
print(f"处置5 改套[0,1500)桶p*=0.883%情景: A_p10缩放={f2(A_P10_AT_1PCT*(p_alt/D('0.01')))}万, "
      f"B套1170万={f2(AMT_P10*p_alt)}万; 标注=情景未核实不采纳(1822:他桶p*套本档适用性未核实),"
      f"且A锚定定义随p*缩放非实测")
print(f"处置6 中位档对照: A中位={f2(A_MED_AT_1PCT*(p/D('0.01')))}万落B内[{f2(b_lo)},{f2(b_hi)}),"
      f"Amt*中位2580万在桶内{float((AMT_MED-BUCKET_LO)/(BUCKET_HI-BUCKET_LO))*100:.1f}%处; "
      f"标注=自洽仅中位档成立,不得外推p10档")

print("\nchecks:")
print(f"- B下/A_p10恒={float(BUCKET_LO/AMT_P10):.3f}, B上/A_p10恒={float(BUCKET_HI/AMT_P10):.3f} (p*消去,六情景同值)")
print(f"- p*=0.648% A_p10={f2(a_p10)} vs 1822转录7.6, B=[{f2(b_lo)},{f2(b_hi)}) vs [9.7,22.7) 圆整差; 六情景表与1822差≤0.01万(1822浮点圆整,本项Decimal半入)")
print("- 结论: p10档只报A口径本金并标p*适用性未核实; B口径对p10档不可比禁用; 不报过线")
