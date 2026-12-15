#!/usr/bin/env python3
"""4206: isST启用门槛G2证据产出规格预注册(只写规格不启用信号)。
本地只读 4196/4191 六文件 + 4201 report(格式参照),不联网、不扫描公告、不测漏检率。
核对 G2 原文要求后打印预注册规格:验收物格式/分母口径/判定命令/判据/失败处理。
"""
import os, re

BASE = os.path.expanduser("~/workspace/helper-work")
SOURCES = [
    ("4196/report.md", f"{BASE}/4196_topic/report.md"),
    ("4196/run.py", f"{BASE}/4196_topic/run.py"),
    ("4196/output.txt", f"{BASE}/4196_topic/output.txt"),
    ("4191/report.md", f"{BASE}/4191_topic/report.md"),
    ("4191/run.py", f"{BASE}/4191_topic/run.py"),
    ("4191/output.txt", f"{BASE}/4191_topic/output.txt"),
    ("4201/report.md", f"{BASE}/4201_topic/report.md"),
]

def funnel(stage, msg):
    print(f"[漏斗] {stage}: {msg}")

texts = {}
for name, path in SOURCES:
    exists = os.path.isfile(path)
    size = os.path.getsize(path) if exists else 0
    texts[name] = open(path, encoding="utf-8").read() if exists else ""
    funnel("1-源文件", f"{name} 存在={exists} 大小={size}")

def g2_line(text):
    for line in text.splitlines():
        if re.search(r"\bG2\b", line) and ("关键词漏检率" in line or "漏检" in line):
            return line.strip()
    return ""

g2 = {
    "4196/report": g2_line(texts["4196/report.md"]),
    "4196/output": g2_line(texts["4196/output.txt"]),
    "4191/report": g2_line(texts["4191/report.md"]),
    "4191/output": g2_line(texts["4191/output.txt"]),
}
for k, v in g2.items():
    funnel("2-G2行提取", f"{k}: {v}")

KEYWORDS = ["风险警示", "终止上市", "摘牌"]
ACCEPT = ["全集或抽样口径", "分母", "漏检数", "漏检率", "变体清单"]
g2_checks = {
    "四处均提取到G2行": all(g2.values()),
    "四处均含未满足": all("未满足" in v for v in g2.values()),
    "4191双源含三关键词": all(all(k in g2[s] for k in KEYWORDS) for s in ("4191/report", "4191/output")),
    "4191双源含标题变体示例": all("停复牌" in g2[s] and "退市整理" in g2[s] for s in ("4191/report", "4191/output")),
    "4191双源含未核实": all("未核实" in g2[s] for s in ("4191/report", "4191/output")),
    "4196双源含验收物五要素": all(
        ("全集或抽样" in g2[s] and "分母" in g2[s] and "漏检数" in g2[s]
         and "漏检率" in g2[s] and "变体清单" in g2[s])
        for s in ("4196/report", "4196/output")),
    "4196双源含产出方与依赖": all(
        "HELPER后续扫描实测项" in g2[s] and "与G6" in g2[s]
        for s in ("4196/report", "4196/output")),
}
funnel("2-G2双源核对", f"{g2_checks} 一致={all(g2_checks.values())}")

def grab(text, pat):
    m = re.search(pat, text)
    return m.group(0) if m else "未提取到"

funnel("3-关键数字", f"G满足数: 4196[{grab(texts['4196/report.md'], r'满足0/9')}] 4191[{grab(texts['4191/report.md'], r'G1–G9满足0/9')}]")
funnel("3-关键数字", f"formal_pass: 4196[{grab(texts['4196/report.md'], r'formal_pass=0')}] 4191[{grab(texts['4191/report.md'], r'formal_pass=0')}] 4201[{grab(texts['4201/report.md'], r'formal_pass=0')}]")
funnel("3-关键数字", f"4181扫描冻结: 4196[{grab(texts['4196/report.md'], r'4181扫描至2026-12-15')}] 4191[{grab(texts['4191/report.md'], r'4181扫描至2026-12-15')}]")
funnel("3-关键数字", f"基线日: 4191[{grab(texts['4191/report.md'], r'12-08基线140只')}] 4201固定表头={'| 编号 | 题目 | 日期 | formal_pass | 结论一句 | 可复跑命令 |' in texts['4201/report.md']}")
funnel("3-关键数字", f"G2漏检率阈值: 4196/4191均未给出={not re.search(r'漏检率[≤<]', texts['4196/report.md'] + texts['4191/report.md'])} (本项不擅定,未核实)")

FIELDS = ["announcementId", "代码", "标题", "公告日", "三关键词命中", "变体类别", "PDF判定", "是否漏检", "出处"]
JUDGEMENTS = ["新增isST", "保持isST", "撤销isST", "摘牌退出", "无isST变更", "未核实"]
SUMMARY = ["扫描窗起止", "公告源与检索式", "全集或抽样口径", "变体全集条数",
           "三关键词命中真阳性数", "漏检数", "分母", "漏检率", "变体清单", "未核实计数"]

SPEC = f"""
G2证据产出规格(预注册,写死;验收物尚未产出,G2保持未满足):
[规格源] 4191 G2行:三关键词({'/'.join(KEYWORDS)})外标题变体(仅停复牌/退市整理等)漏检率实测,未满足:未核实(4181);
  4196 G2行:验收物=漏检率实测报告({'/'.join(ACCEPT)}),产出方建议=HELPER后续扫描实测项,依赖=与G6规则冻结互为输入。
[验收物] 两件,缺一不可:
  (a) 漏检率实测报告(汇总,{len(SUMMARY)}项逐项必填): {'/'.join(SUMMARY)};
  (b) 逐条判定明细表(建议名 g2_variant_judgements.csv,UTF-8/首行表头/CSV转义,既定路径未核实,产出项定版时写死),
      表头逐字固定{len(FIELDS)}字段、顺序不变: {','.join(FIELDS)}。
  明细行=扫描窗内三关键词外变体全集(或抽样样本)逐条一行,一条公告一行,不合并同股多公告、不拆分一条公告;
  另须附三关键词命中侧真阳性清单(announcementId集合)供分母复算,不得只报汇总数。
[字段口径]
  announcementId: 公告源原样复制、全表唯一,不得自造/改写; 代码:6位股票代码原样; 标题:公告标题原文,不截断改写;
  公告日: YYYY-MM-DD; 三关键词命中: 明细表内恒为「否」(命中者不入变体表,入命中侧清单并标命中词);
  变体类别: 该标题的变体型式(如仅停复牌/退市整理,开放枚举,新类别须在变体清单中新增登记,不得塞入「其他」不登记);
  PDF判定: 封闭枚举{len(JUDGEMENTS)}选1 {JUDGEMENTS}(与4201 G1枚举同口径;与baostock isST对齐属G3,未核实);
  是否漏检: 是/否——三关键词未命中且PDF判定属isST变更类(新增/保持/撤销/摘牌退出)者=是,其余=否,未核实者不得填否;
  出处: 公告PDF链接或本地路径+页码/关键句定位,须可复查,不得只写「见PDF」。
[分母口径](本规格核心,产出前写死,事后不得换)
  主口径: 分母=扫描窗内全部经PDF核实的isST变更事件数=三关键词命中真阳性数+漏检数;
          漏检率=漏检数/分母。分母=0时漏检率记「未核实(分母为0)」,不得记0%。
  副报计数(只报不作主口径): 变体全集条数、变体中无isST变更数、未核实数,使任一替代分母可复算;
          禁止以变体全集条数冒充主分母报低漏检率,禁止只报漏检率不报漏检数/分母原数。
  扫描窗: 产出项开工前冻结起止日并写入报告;与4181窗对齐时止日=2026-12-15、起日4196/4191未给出(未核实,须冻结写明),
          基线日2026-12-08(4191)与扫描窗关系须写明;窗外公告不入分母,扩窗/缩窗即规格变更、须另立预注册项。
  变体全集的取得须独立于三关键词: 以窗内主板公告标题全集(或独立检索式)为框,剔除三关键词命中后逐条分类;
          检索式/公告源/主板宇宙口径须全文写明;仅用预想变体词(停复牌/退市整理等)检索得到的集合
          只能称「已知变体词检索集」,不得称全集,其框外变体漏检风险记未核实。
  全集优先;抽样仅当全集不可行且事前(见数前)写死抽样框/抽样方法/随机种子/样本量/估计式时许用,
          抽样漏检率须标「抽样估计」并报样本分母/样本漏检数,不得与全集口径混报;未事前写死者抽样结果无效。
[判定命令](产出项须落为可复跑脚本,如 check_g2.py <明细表.csv> <命中侧清单> <汇总报告>,只读本地文件,不联网)
  检查逻辑逐条写死,任一不过即整体不通过,输出每条计数与all_pass:
    C1 明细表表头与固定{len(FIELDS)}字段逐字一致;
    C2 明细数据行数=汇总「变体全集条数」(抽样时=样本量),且announcementId非空、唯一;
    C3 明细与命中侧清单announcementId交集为空(同一公告不得两侧重复计数);
    C4 {len(FIELDS)}字段逐格非空(空缺计数=0),代码均为6位数字,公告日为合法YYYY-MM-DD且落在冻结扫描窗内;
    C5 三关键词命中恒为「否」,且逐条标题复算确不含{'/'.join(KEYWORDS)}任一词(违规计数=0);
    C6 PDF判定全部落在封闭枚举内(枚举外计数=0),且未核实计数=0;
    C7 是否漏检与PDF判定一致复算:漏检=是 当且仅当 判定属isST变更类(不一致计数=0);
    C8 漏检数=明细中是否漏检=是计数,分母=三关键词命中真阳性数+漏检数,漏检率=漏检数/分母复算一致
       (分母=0时漏检率须为未核实标记;汇总三数与复算任一不符即不过);
    C9 变体清单逐类别计数之和=变体全集条数,且明细变体类别集合与变体清单类别集合相等(未登记类别计数=0);
    C10 汇总{len(SUMMARY)}项逐项非空,扫描窗/公告源/检索式/全集或抽样口径与事前冻结记录一致。
  判定命令只验格式/齐全/算术/口径一致,不验PDF判定对错本身;判定正确性靠出处可复查+后续G4/G5交叉验证。
[通过/不通过判据]
  证据产出完成: C1-C10全过(all_pass=True)且报告+明细表+命中侧清单+判定命令输出四者落盘可复跑。
  G2转满足: 还须漏检率通过阈值在实测见数前事前书面定死且实测漏检率达标——阈值4196/4191未给出,
    本项不擅定(未核实);见数后定阈值、或无阈值宣称G2满足,均无效;G2是否转满足另行核定,不自动启用信号,
    且与G6规则冻结互为输入(4196):漏检变体若需新增关键词,属G6冻结内容,不得在本项内改三关键词口径救活。
  不通过: 任一C不过,或分母口径事后更换、未核实计数>0、变体集冒充全集、只报率不报原数,
    G2保持未满足、满足数维持0/9口径、fail-closed不变。
[失败处理]
  失败只记录不过项与计数,不部分宣称、不删行/改类别凑数、不改分母/字段/判据救活;
  修正后对全表重跑判定命令(不只跑修正行);扫描窗/分母/规格本身要变,另立预注册项写明变更再产出;
  PDF读不到/读不出者判定填未核实并保留行,未核实计数>0即不通过,不得以标题推断替代;
  联网取公告/PDF遇403/429停止并记录,不绕过、不重试风暴(产出项执行时适用,本项未联网)。
"""
print(SPEC)

checks = {
    "源文件7/7": all(texts.values()),
    "G2四处提取且双源一致": all(g2_checks.values()),
    "三关键词源于4191": len(KEYWORDS) == 3,
    "验收物五要素源于4196": len(ACCEPT) == 5,
    "明细字段9个": len(FIELDS) == 9,
    "汇总10项": len(SUMMARY) == 10,
    "判定枚举含未核实": "未核实" in JUDGEMENTS,
    "规格含主分母定义": "分母=扫描窗内全部经PDF核实的isST变更事件数" in SPEC,
    "规格含阈值不擅定": "本项不擅定" in SPEC,
    "formal_pass=0三源": all("formal_pass=0" in texts[k] for k in ("4196/report.md", "4191/report.md", "4201/report.md")),
}
funnel("4-自检", f"{checks} all_pass={all(checks.values())}")
print(f"""
结论: G2验收物规格已预注册写死——漏检率实测报告(汇总{len(SUMMARY)}项)+逐条判定明细表({len(FIELDS)}字段:{'/'.join(FIELDS)})+命中侧真阳性清单、
主分母=窗内全部经PDF核实isST变更事件(三关键词命中真阳性+漏检数)、漏检率=漏检数/分母(分母0记未核实)、
变体全集须独立于三关键词取得(已知变体词检索集不得称全集)、全集优先抽样须事前写死、
判定命令C1-C10(表头/行数/两侧不重/标题复算不含三关键词/未核实计数=0/漏检算术复算/变体清单勾稽等)、
C1-C10全过才算证据产出完成,G2转满足还须漏检率阈值事前定死(源文件未给出,本项不擅定,未核实);
本项未产出验收物、未扫描公告、未测漏检率、G2仍未满足(满足0/9口径不变)。
停止记录: 无联网(本地只读4196/4191六文件+4201 report), 无403/429。
只写规格、不扫描公告、不联网、不启用信号、不测收益、不做五线/分半、trials=0、paper only、不动真钱、不下单
formal_pass=0""")
