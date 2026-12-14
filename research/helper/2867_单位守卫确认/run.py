#!/usr/bin/env python3
"""2867 单位守卫定版确认清单自检: 只清单不启用, 不替换正式版, formal_pass=0.
依据: 2861联调/2857守卫/2856移植版/2827规范报告(仓库只读拉取, 本脚本不联网).
PASS=证据已满足; BLOCKED=启用前须确认/补做, 任一BLOCKED即不得启用.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL2856 = os.path.expanduser('~/workspace/helper2856_2860/2856_验收器移植版/report.md')

# 阈值算术复核(2857: M=1.6773)
M = 1.6773
lo, hi, frac_lo = M/10, M*10, M/1000
assert abs(lo-0.16773) < 1e-9 and abs(hi-16.773) < 1e-9 and abs(frac_lo-0.0016773) < 1e-12
# 本地2856原文锚点(存在才断言, 缺失记未核实不伪造)
anchors = {}
if os.path.exists(LOCAL2856):
    t = open(LOCAL2856, encoding='utf-8').read()
    for k in ['provenance 六键', '40 股', 'exit0=真实 6/6', 'formal_pass=0', '不替换正式版']:
        anchors[k] = (k in t)
print(f"threshold_check M={M} lo={lo} hi={hi} frac_lo={frac_lo} OK")
print(f"local2856_anchors={anchors if anchors else '未核实:本地文件缺失'}")

# (编号, 确认项, 状态, 依据, 确认方/未确认后果)
ITEMS = [
 ("C01","第七键值域定版: turnover_unit∈{percent,fraction},大小写敏感,无别名无默认","PASS",
  "2857方案表#1;2861例1缺失/例2变体'pct'均4/6拦截","定版方照此写死;放宽别名=重新开猜单位口"),
 ("C02","第七键挂载: ITEM6声明检查+ITEM2量级层双挂fail-closed","PASS",
  "2861合并挂载表;例1/2 FAIL项=2,6","验收器定版方;单挂则缺声明仍可能量级放行"),
 ("C03","2827规范同步第七键(6键→7键,版本变更留痕)","BLOCKED",
  "2827现文仍6键;2861未核实明示'版本同步未做'","规范维护方;不同步则补数方照旧模板落盘必被ITEM6拦"),
 ("C04","provenance模板与补数方交付约定更新(模板加键/批次构成约定)","BLOCKED",
  "2827模板6键;2857真实批次构成未核实","补数方+规范方;未约定则首批真实补数大概率整批FAIL"),
 ("C05","中位sanity阈值推导: lo=M/10,hi=M×10,frac_lo=M/1000","PASS",
  "2857面板M=1.6773,724日中位[0.6956,5.4213],两口径分离12.83倍;本脚本算术复核OK","定版方;改阈值须重跑724日分布证据"),
 ("C06","中位分支判定: percent带内/fraction闸后×100/声明不符拒转/超尺度/过低","PASS",
  "2861例3小数误填5/6拦(旧门6/6静默),例4拒转,例5诚实fraction转换6/6,例7超尺度;2857夹具15/15","验收器定版方;分支改动须重跑2861九例+2857十五例"),
 ("C07","转换留痕与不回写: 日志turnover_transform=fraction_x100+转换前后中位/最大值,原始文件不回写,转换后全套复检","PASS",
  "2857方案表#4与取舍段;2861挂载表同口径(设计层PASS)","验收器定版方;无留痕则转换不可审计"),
 ("C08","正式代码打补丁路径: 以2856原码为底打补丁,不得以2861复刻骨架替换","BLOCKED",
  "2861明示run.py为复刻骨架,ITEM5未复刻liqa PIT细节,定版须以2856原码打补丁,未核实","验收器定版方;用复刻替换会丢PIT等2856细节"),
 ("C09","占比层上限二选一留痕: 10%(漏报≤约6%混合行) vs 5%(冷市误报余量仅1.23倍)","BLOCKED",
  "2857占比层10%草案+漏报边界O例明示'定版时二选一须留痕';2861例6混合30%拦截","定版决策方;不留痕则漏报边界无人认领"),
 ("C10","广度闸参数确认: distinct symbols≥500","BLOCKED",
  "2857明示500为草案参数,防选择性窄批次代理,未经真实窄批次验证;2861例8窄批次5/6","定版决策方;参数未认则窄批次误杀/放行口径悬空"),
 ("C11","2856负例全集夹具放大≥500股并重跑12/12","BLOCKED",
  "2861摩擦点:2856的40股夹具与广度500冲突,放大后是否仍12/12未重跑(未核实)","验收器定版方;不重跑则对照集本身过不了ITEM2,回归证据断裂"),
 ("C12","窄批次救济路径定版: 并批或附源单位证据人工核(二选一/并行)","BLOCKED",
  "2857规则#2与误报段:草案不预设放行口,缓解路径属草案外决定","定版决策方+补数方;无路径则低换手子集补数永久卡死"),
 ("C13","误报/漏报边界接受确认: 低换手窄批次/极端热市中位>16.773误报,空带中位放行,≤约6%混合漏报","BLOCKED",
  "2857误报/漏报边界段+2861继承未新增实测","定版决策方;未接受则启用后首例误报无处置依据"),
 ("C14","exit语义改回2824正式版(exit0=真实6/6)并复跑全集","BLOCKED",
  "2856未核实+2861未核实均明示未做","验收器定版方;草案exit语义启用会把负例期望误作真实通过"),
 ("C15","真实补数验证: turnover单位/分布/批次广度构成","BLOCKED",
  "2856真实自检0/6,supplement缺失;2857/2861均明示无真实补数,未核实","补数到位后验收方;无真实批次则广度/占比参数始终草案值"),
 ("C16","六项判据数值不变(|R|>0.25,锚点占比=1.0,合格宇宙≥30/日,turnover≤100)","PASS",
  "2856/2857/2861三报告一致明示未改","定版方;改数值=另立项重验,不属本守卫启用"),
 ("C17","启用/替换正式版决策(本清单不启用不替换,BLOCKED维持)","BLOCKED",
  "2856/2861均'不替换正式版';C03/C04/C08-C15未清","用户/定版决策方;未决策前任何启用都越界"),
]

lines = []
for cid, name, st, basis, owner in ITEMS:
    assert st in ("PASS", "BLOCKED")
    lines.append(f"{cid} [{st}] {name} | 依据:{basis} | 确认方/后果:{owner}")
n_pass = sum(1 for i in ITEMS if i[2] == "PASS")
n_blocked = sum(1 for i in ITEMS if i[2] == "BLOCKED")
assert n_pass + n_blocked == len(ITEMS)
verdict = "BLOCKED_NOT_ENABLED" if n_blocked else "READY"
summary = (f"OVERALL item=2867 pass={n_pass} blocked={n_blocked} total={len(ITEMS)} "
           f"verdict={verdict} enabled=0 formal_pass=0 trials=0_new")
out = "\n".join(lines + [summary]) + "\n"
print(out, end="")
with open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8") as f:
    f.write(f"threshold_check M={M} lo={lo} hi={hi} frac_lo={frac_lo} OK\n")
    f.write(f"local2856_anchors={anchors if anchors else '未核实:本地文件缺失'}\n")
    f.write(out)
sys.exit(0)
