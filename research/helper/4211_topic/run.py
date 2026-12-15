#!/usr/bin/env python3
"""4211: isST启用门槛G3证据产出规格预注册(只写规格不启用信号)。
本地只读 4196/4191 六文件 + 4206 report(格式参照),不联网、不核对口径、不测收益。
核对 G3 原文要求后打印预注册规格:验收物格式/口径映射封闭枚举/边界样本口径/判定命令/判据/失败处理。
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
    ("4206/report.md", f"{BASE}/4206_topic/report.md"),
]

def funnel(stage, msg):
    print(f"[漏斗] {stage}: {msg}")

texts = {}
for name, path in SOURCES:
    exists = os.path.isfile(path)
    size = os.path.getsize(path) if exists else 0
    texts[name] = open(path, encoding="utf-8").read() if exists else ""
    funnel("1-源文件", f"{name} 存在={exists} 大小={size}")

def g3_line(text):
    for line in text.splitlines():
        if re.search(r"\bG3\b", line) and "口径" in line and "baostock" in line:
            return line.strip()
    return ""

g3 = {
    "4196/report": g3_line(texts["4196/report.md"]),
    "4196/output": g3_line(texts["4196/output.txt"]),
    "4191/report": g3_line(texts["4191/report.md"]),
    "4191/output": g3_line(texts["4191/output.txt"]),
}
for k, v in g3.items():
    funnel("2-G3行提取", f"{k}: {v}")

g3_checks = {
    "四处均提取到G3行": all(g3.values()),
    "四处均含未满足": all("未满足" in v for v in g3.values()),
    "四处均含*ST/ST/摘牌": all("*ST" in v and "ST" in v and "摘牌" in v for v in g3.values()),
    "四处均含baostock isST": all("baostock" in v and "isST" in v for v in g3.values()),
    "四处均含未核实": all("未核实" in v for v in g3.values()),
    "4196双源含验收物两要素": all(
        "口径对照表" in g3[s] and "逐类映射baostock isST取值" in g3[s]
        and "边界样本逐只核对结果" in g3[s]
        for s in ("4196/report", "4196/output")),
    "4196双源含产出方与依赖": all(
        "HELPER口径核对项" in g3[s] and "面板口径维护方确认" in g3[s]
        and "G4/G5前置" in g3[s]
        for s in ("4196/report", "4196/output")),
    "4191双源含承继链": all(
        "承4166/4171/4176/4181/4186" in g3[s]
        for s in ("4191/report", "4191/output")),
}
funnel("2-G3双源核对", f"{g3_checks} 一致={all(g3_checks.values())}")

def grab(text, pat):
    m = re.search(pat, text)
    return m.group(0) if m else "未提取到"

funnel("3-关键数字", f"G满足数: 4196[{grab(texts['4196/report.md'], r'满足0/9')}] 4191[{grab(texts['4191/report.md'], r'G1–G9满足0/9')}]")
funnel("3-关键数字", f"formal_pass: 4196[{grab(texts['4196/report.md'], r'formal_pass=0')}] 4191[{grab(texts['4191/report.md'], r'formal_pass=0')}] 4206[{grab(texts['4206/report.md'], r'formal_pass=0')}]")
funnel("3-关键数字", f"基线: 4191[{grab(texts['4191/report.md'], r'12-08基线140只')}] 候选[{grab(texts['4191/report.md'], r'候选12-09~12-11=141只、12-14起=140只')}]")
funnel("3-关键数字", f"面板isST全空: 4191[{grab(texts['4191/report.md'], r'面板12-09起isST全空4天')}] 4206固定表头={'| 编号 | 题目 | 日期 | formal_pass | 结论一句 | 可复跑命令 |' in texts['4206/report.md']}")
# 源文件是否给出逐类映射取值/每类边界样本数阈值:只查明确阈值式表达,查不到记未给出
funnel("3-关键数字", f"G3逐类映射取值与样本数阈值: 4196/4191明确阈值式表达均未给出="
       f"{not re.search(r'(每类|样本数|不一致计数)[^。\\n]*(>=|>=|<=|<=|=0)', texts['4196/report.md'] + texts['4191/report.md'])} (本项不擅定,未核实)")

# 边界样本候选池:4191特殊8只(仅作候选类型参照,非已核对的G3证据)
BOUNDARY_REF = ["603778新增", "002717摘牌退出", "002305 *ST→ST", "600735无新变更保持",
                "600818叠加生效=基线日", "600476缓冲区叠加", "000877缓冲区实施×2", "000698缓冲区撤销"]
funnel("3-边界样本参照", f"4191特殊8只均在4191 report={'/'.join(BOUNDARY_REF)} 提取="
       f"{all(c[:6] in texts['4191/report.md'] for c in BOUNDARY_REF)}")

MAP_CATS = ["*ST", "ST", "*ST转ST", "撤销风险警示", "摘牌", "无风险警示", "未核实"]
MAP_VALUES = ["1", "0", "无行", "空值", "未核实"]
MAP_FIELDS = ["类别", "类别定义/触发事件", "baostock isST取值", "生效/失效时点口径",
              "无行/空值处理", "证据出处", "维护方确认"]
SAMPLE_FIELDS = ["代码", "类别", "事件", "生效日", "核对日", "预期isST",
                 "实际isST", "是否一致", "公告出处", "面板/baostock出处"]
SUMMARY = ["对照表版本/日期", "类别数", "边界样本总数", "逐类样本数", "一致数",
           "不一致数", "未核实数", "维护方确认状态", "未确认/异议项", "与G4/G5接口说明"]

SPEC = f"""
G3证据产出规格(预注册,写死;验收物尚未产出,G3保持未满足):
[规格源] 4191 G3行:*ST/ST/摘牌与baostock isST口径对齐验证,未满足:未核实(承4166/4171/4176/4181/4186);
  4196 G3行:验收物=口径对照表(*ST/ST/摘牌逐类映射baostock isST取值+边界样本逐只核对结果),
  产出方建议=HELPER口径核对项+面板口径维护方确认,依赖=G4/G5前置。
[验收物] 三件,缺一不可:
  (a) 口径对照表(逐类一行,建议名 g3_mapping.csv,UTF-8/首行表头/CSV转义,既定路径未核实,产出项定版时写死),
      表头逐字固定{len(MAP_FIELDS)}字段、顺序不变: {','.join(MAP_FIELDS)};
  (b) 边界样本逐只核对表(逐只一行,建议名 g3_boundary_samples.csv,同上格式),
      表头逐字固定{len(SAMPLE_FIELDS)}字段、顺序不变: {','.join(SAMPLE_FIELDS)};
  (c) 汇总与确认记录(汇总{len(SUMMARY)}项逐项必填: {'/'.join(SUMMARY)};
      另附维护方确认记录:确认方/确认日期/对照表版本/确认范围/异议与未确认项,缺确认记录不得称口径已对齐)。
  不得只交对照表不交逐只核对结果,不得只报汇总计数不交逐只明细。
[口径映射封闭枚举](产出前写死,事后不得增删类别救活;新类别须另立预注册项)
  类别封闭枚举{len(MAP_CATS)}选1: {MAP_CATS}。
    *ST/ST为4191/4196明示类别;*ST转ST、撤销风险警示、无风险警示为边界归类所需类别
    (4191特殊股含002305 *ST→ST、000698撤销、基线0等形态),其映射取值源文件未逐类给出,须产出时以证据填写,未核实;
    未核实类只登记无法归类者,不得把已知类别塞入未核实回避核对,未核实计数>0即不通过(见判据)。
  baostock isST取值封闭枚举{len(MAP_VALUES)}选1: {MAP_VALUES}。
    本规格不预填任一类别的取值(源文件未逐类给出,不擅定,未核实);产出项逐类以baostock/面板实际数据+出处填写,
    无证据者填未核实,不得凭名称推断(如见ST即填1)替代核对。
  生效/失效时点口径: 逐类写明以公告日/生效日/摘牌日何者为准、生效日当日取值、跨周末假期处理;
    源文件未给出统一时点口径(未核实),产出项须逐类写明并经维护方确认,不得默认公告日=生效日。
  无行/空值处理: 逐类写明停牌无行、摘牌后无行、面板isST空值(如4191面板12-09起isST全空4天)时如何判读;
    空值不得默认填0或1,无行不得默认等同摘牌或撤销。
  证据出处: 每类至少一处可复查出处(公告/PDF定位或面板/baostock查询记录:代码/日期/取值),不得只写「见面板」;
  维护方确认: 逐类填已确认/未确认/有异议(封闭枚举),确认方身份与确认日期在确认记录中写明(源文件未给出,未核实)。
[边界样本口径](产出前冻结,见结果后不得换样本)
  样本清单须在核对前冻结并写入汇总(代码/类别/核对日),冻结后增删样本即规格变更、须另立预注册项;
  禁止核对后剔除不一致样本、只留一致样本报对齐。
  覆盖口径: 样本须覆盖对照表每个非未核实类别及已知边界形态——新增戴帽、*ST转ST、撤销、
    叠加实施、生效日=基线日、缓冲区生效日<=基线日、摘牌退出、停牌/摘牌后无行、面板isST空值日;
    4191特殊8只({'/'.join(BOUNDARY_REF)})可作候选池参照,但是否入选/是否足够源文件未给出(未核实),
    不得直接把4191对账结论当G3核对结果复用,须按本规格逐只重核并留出处。
  每类最少样本数/样本总数阈值: 源文件未给出,本项不擅定(未核实);须在核对见数前事前书面定死,
    无事前阈值时只能报「已产出核对表」,不得宣称G3满足。
  逐只字段口径: 代码6位原样;类别落封闭枚举;事件写明公告事项;生效日/核对日YYYY-MM-DD
    (核对日须为该股有面板/baostock记录或明确无行的日期,无行须在实际isST填无行并留查询出处);
    预期isST=按对照表该类别映射取值复算(不得手填与实际凑一致);实际isST=面板/baostock原样取值
    (1/0/无行/空值/未核实封闭枚举);是否一致=预期与实际逐字相等为是、不等为否、
    任一为未核实者不得填是;公告出处与面板/baostock出处均须可复查。
  一只多事件/多核对日: 逐事件逐核对日各一行,不合并;同一代码多行须以事件+核对日区分,不得重复计数同一核对。
[判定命令](产出项须落为可复跑脚本,如 check_g3.py <对照表.csv> <边界样本表.csv> <汇总与确认记录>,只读本地文件,不联网)
  检查逻辑逐条写死,任一不过即整体不通过,输出每条计数与all_pass:
    C1 两表表头分别与固定{len(MAP_FIELDS)}/{len(SAMPLE_FIELDS)}字段逐字一致;
    C2 对照表类别集合=封闭枚举非未核实类别全集(缺类/多类计数=0),每类恰一行;
    C3 对照表{len(MAP_FIELDS)}字段逐格非空,baostock isST取值全部落在取值封闭枚举内(枚举外计数=0);
    C4 边界样本表{SAMPLE_FIELDS and len(SAMPLE_FIELDS)}字段逐格非空,代码均为6位数字,生效日/核对日为合法YYYY-MM-DD;
    C5 样本类别全部落在类别封闭枚举内,且每个非未核实类别样本数>=事前定死阈值(无事前阈值记录即不过);
    C6 预期isST逐行按对照表映射复算一致(不一致计数=0),实际isST全部落在取值封闭枚举内;
    C7 是否一致与预期/实际复算一致:是当且仅当两者逐字相等且均非未核实(不一致计数=0);
    C8 汇总勾稽:样本总数=明细行数,一致数+不一致数+未核实数=样本总数,逐类样本数之和=样本总数;
    C9 未核实计数=0:对照表取值未核实类数、样本预期/实际未核实数、类别未核实数合计为0;
    C10 维护方确认齐全:逐类维护方确认均为已确认,且确认记录含确认方/确认日期/对照表版本/确认范围,
        汇总{len(SUMMARY)}项逐项非空且与明细/对照表复算一致。
  判定命令只验格式/齐全/枚举/勾稽/确认齐全,不验映射本身对错;映射正确性靠逐类证据出处+边界样本逐只核对+维护方确认,
  后续G4 PIT交叉验证/G5历史回放再行检验(G3为其前置,4196)。
[通过/不通过判据]
  证据产出完成: C1-C10全过(all_pass=True)且对照表+边界样本表+汇总与确认记录+判定命令输出四者落盘可复跑。
  G3转满足: 还须每类样本数阈值在核对见数前事前书面定死且达标、边界样本不一致数=0、维护方逐类确认齐全——
    阈值源文件未给出,本项不擅定(未核实);见数后定阈值、剔除不一致样本、或无维护方确认宣称G3满足,均无效;
    G3是否转满足另行核定,不自动启用信号;G3未满足前G4/G5不得以本口径为已对齐前提宣称通过。
  不通过: 任一C不过,或类别/取值枚举事后增删、样本事后更换、未核实计数>0、不一致数>0、维护方未确认/有异议未清,
    G3保持未满足、满足数维持0/9口径、fail-closed不变。
[失败处理]
  失败只记录不过项与计数,不部分宣称、不删样本/改类别/改预期值凑一致、不改枚举/字段/判据救活;
  修正后对两表全量重跑判定命令(不只跑修正行);类别/样本口径/阈值本身要变,另立预注册项写明变更再产出;
  查不到面板/baostock记录或读不出公告者实际isST/类别填未核实并保留行,未核实计数>0即不通过,不得以名称推断替代;
  联网取公告/数据遇403/429停止并记录,不绕过、不重试风暴(产出项执行时适用,本项未联网)。
"""
print(SPEC)

checks = {
    "源文件7/7": all(texts.values()),
    "G3四处提取且双源一致": all(g3_checks.values()),
    "验收物两要素源于4196": "边界样本逐只核对结果" in g3["4196/report"],
    "产出方含维护方确认": "面板口径维护方确认" in g3["4196/report"],
    "对照表字段7个": len(MAP_FIELDS) == 7,
    "样本表字段10个": len(SAMPLE_FIELDS) == 10,
    "汇总10项": len(SUMMARY) == 10,
    "类别枚举含未核实": "未核实" in MAP_CATS,
    "取值枚举含无行/空值/未核实": all(v in MAP_VALUES for v in ("无行", "空值", "未核实")),
    "规格含阈值不擅定": "本项不擅定" in SPEC,
    "规格含不预填映射取值": "不预填任一类别的取值" in SPEC,
    "formal_pass=0三源": all("formal_pass=0" in texts[k] for k in ("4196/report.md", "4191/report.md", "4206/report.md")),
}
funnel("4-自检", f"{checks} all_pass={all(checks.values())}")
print(f"""
结论: G3验收物规格已预注册写死——口径对照表({len(MAP_FIELDS)}字段:{'/'.join(MAP_FIELDS)})+边界样本逐只核对表({len(SAMPLE_FIELDS)}字段:{'/'.join(SAMPLE_FIELDS)})+汇总{len(SUMMARY)}项与维护方确认记录、
类别封闭枚举{'/'.join(MAP_CATS)}、baostock isST取值封闭枚举{'/'.join(MAP_VALUES)}(本规格不预填任一类别取值,源文件未逐类给出,未核实)、
边界样本须核对前冻结且覆盖每类与已知边界形态(4191特殊8只仅作候选池参照,不得复用其对账结论当核对结果)、每类样本数阈值须事前定死(源文件未给出,本项不擅定,未核实)、
判定命令C1-C10(表头/类别全集/枚举/预期复算/一致复算/汇总勾稽/未核实计数=0/维护方确认齐全等)、
C1-C10全过才算证据产出完成,G3转满足还须阈值事前定死达标+不一致数=0+维护方逐类确认;
本项未产出验收物、未核对任一类别映射、未核对边界样本、G3仍未满足(满足0/9口径不变,G4/G5前置未过)。
停止记录: 无联网(本地只读4196/4191六文件+4206 report), 无403/429。
只写规格、不联网、不启用信号、不测收益、不做五线/分半、trials=0、paper only、不动真钱、不下单
formal_pass=0""")
