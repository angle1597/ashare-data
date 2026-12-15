#!/usr/bin/env python3
"""4201 isST启用门槛G1证据产出规格: 4196清单下G1验收物格式/数据源/判定命令预注册(只写规格不启用信号)。

源(本地只读): ~/workspace/helper-work/4196_topic/{report.md,run.py,output.txt}
              ~/workspace/helper-work/4191_topic/{report.md,run.py,output.txt}
真实检查: 6源文件存在性/大小; 提取4196与4191的G1行(观察类40条等)双源核对
(门名/40条/未满足/未核实=0要求); 提取关键数字(观察类40条/G满足0/9/formal_pass=0)。
预注册规格(写死): G1验收物文件格式与字段/数据源/判定命令检查逻辑/通过与不通过判据/失败处理。
只写规格: 不读PDF、不联网、不启用信号、不测收益、不做五线/分半 formal_pass=0 trials=0。
"""
import os, re, sys

BASE = os.path.expanduser("~/workspace/helper-work")
SOURCES = {
    "4196": ["report.md", "run.py", "output.txt"],
    "4191": ["report.md", "run.py", "output.txt"],
}

def funnel(s, m): print(f"[漏斗] {s}: {m}", flush=True)

texts = {}
for topic, files in SOURCES.items():
    for fn in files:
        p = os.path.join(BASE, f"{topic}_topic", fn)
        ok = os.path.exists(p)
        funnel("1-源文件", f"{topic}/{fn} 存在={ok} 大小={os.path.getsize(p) if ok else '未核实'}")
        texts[f"{topic}/{fn}"] = open(p, encoding="utf-8").read() if ok else ""
if not all(texts.values()):
    funnel("0-源文件缺失", "缺源文件,后续提取未核实"); print("formal_pass=0"); sys.exit(0)

# ---- 提取 G1 行: 4196 report缺口表 / 4196 output缺口表 / 4191 report门槛表 / 4191 output门槛段 ----
def first_line(pat, text):
    for line in text.splitlines():
        if re.search(pat, line):
            return line.strip()
    return "未核实(未提取到)"

g1_lines = {
    "4196/report": first_line(r"^\|\s*G1\s+观察类清零\s*\|", texts["4196/report.md"]),
    "4196/output": first_line(r"^G1\|观察类清零\|", texts["4196/output.txt"]),
    "4191/report": first_line(r"^\|\s*G1\s+观察类清零\s*\|", texts["4191/report.md"]),
    "4191/output": first_line(r"^G1\s+观察类清零[:：]", texts["4191/output.txt"]),
}
for k, v in g1_lines.items():
    funnel("2-G1行提取", f"{k}: {v}")
g1_all = "\n".join(g1_lines.values())
g1_checks = {
    "四处均提取到G1行": "未核实(未提取到)" not in g1_all,
    "四处均含观察类40条": all("40条" in v for v in g1_lines.values()),
    "四处均含未满足": all("未满足" in v for v in g1_lines.values()),
    "4196双源含六字段": all(all(f in g1_lines[k] for f in
        ["announcementId", "代码", "标题", "PDF生效日", "判定", "出处"])
        for k in ("4196/report", "4196/output")),
    "4196双源含未核实计数=0": all("未核实计数=0" in g1_lines[k] for k in ("4196/report", "4196/output")),
    "4191双源含未核实=0要求": all("未核实=0" in g1_lines[k] for k in ("4191/report", "4191/output")),
    "4191双源含40条未读": all("40条未读" in g1_lines[k] for k in ("4191/report", "4191/output")),
}
funnel("2-G1双源核对", f"{g1_checks} 一致={all(g1_checks.values())}")

# ---- 关键数字提取(只复制4196/4191,双源核对) ----
def find(pat, text):
    m = re.search(pat, text)
    return m.group(0) if m else "未核实(未提取到)"
keys = {
    "观察类条数": (r"观察类40条", r"观察类40条"),
    "G满足数": (r"满足0/9", r"G1–G9满足0/9"),
    "formal_pass": (r"formal_pass=0", r"formal_pass=0"),
    "G1产出方(4196建议)": (r"HELPER后续逐条读PDF项", r"4186明示不在其范围"),
    "G1依赖(4196)": (r"无前置；为G4/G7输入", r"4181修正窗观察类40条"),
}
for k, (p96, p91) in keys.items():
    funnel("3-关键数字", f"{k}: 4196[{find(p96, texts['4196/report.md'] + texts['4196/output.txt'])}] "
                         f"4191[{find(p91, texts['4191/report.md'] + texts['4191/output.txt'])}]")

# ---- 预注册规格(写死; 本项只定规格, 不产出验收物本身) ----
FIELDS = ["announcementId", "代码", "标题", "PDF生效日", "判定", "出处"]
JUDGEMENTS = ["新增isST", "保持isST", "撤销isST", "摘牌退出", "无isST变更", "未核实"]
SPEC = f"""
G1证据产出规格(预注册,写死;验收物尚未产出,G1保持未满足):
[验收物] 一张40条逐条判定表 + 一行复核行。建议落盘名(产出项定版时写死,本项未核实既定路径):
  g1_observation40_judgements.csv(UTF-8,首行表头,逗号分隔,字段内逗号/引号按CSV转义)
  表头逐字固定({len(FIELDS)}字段,顺序不变): {','.join(FIELDS)}
  数据行恰好40行(观察类40条,一条公告一行,不合并同股多公告,不拆分一条公告);
  复核行不入CSV数据行,写在产出项report/output: 未核实计数=<整数>(通过须=0)。
[字段口径]
  announcementId: 4181修正窗观察类清单原样复制,全表唯一,不得自造/改写;
  代码: 6位股票代码(与公告对应,原样); 标题: 公告标题原文(不截断改写);
  PDF生效日: PDF内文写明的生效/实施/撤销起始日,格式YYYY-MM-DD;
    判定=无isST变更且PDF无生效日者填字面量「无」并在出处注明依据,不得填公告日冒充生效日;
  判定: 封闭枚举{len(JUDGEMENTS)}选1 {JUDGEMENTS}
    (新增isST=isST由0变1;保持isST=已为1且续/叠加;撤销isST=由1变0;
     摘牌退出=终止上市摘牌;无isST变更=读毕确认不改变isST;未核实=未读/读不出,仅作失败标记);
    枚举与baostock isST口径的最终对齐属G3,未对齐前判定只作G1清零证据、不直接启用信号(未核实);
  出处: PDF定位信息,须可复查(公告PDF链接或本地路径 + 页码/关键句定位),不得只写「见PDF」。
[数据源]
  分母源: 4181修正窗观察类40条清单(announcementId集合)——其本地落盘路径/文件哈希在4196/4191中
    未给出,本项未核实;产出项开工前须先冻结该清单(路径+40个announcementId全集+哈希)并写入其report,
    分母冻结后不得增删,增删即规格变更、须另立预注册项;
  判定源: 40条各自公告PDF内文(生效日/判定只认PDF内文,不认标题推断、不认二手摘要);
  规格源: 4196 G1行(六字段+未核实计数=0复核行)+4191 G1行(逐条读PDF定生效日/判定,未核实=0)。
[判定命令](产出项须落为可复跑脚本,如 check_g1.py <判定表.csv>,只读判定表+冻结分母清单,不联网)
  检查逻辑逐条写死,任一不过即整体不通过,输出每条计数与all_pass:
    C1 表头与固定{len(FIELDS)}字段逐字一致;
    C2 数据行数=40;
    C3 announcementId非空、唯一计数=40,且与冻结分母40个announcementId集合差集双向均为空;
    C4 六字段逐格非空(空缺计数=0;PDF生效日「无」为合法非空值);
    C5 代码均为6位数字(不合格计数=0);
    C6 PDF生效日或为合法YYYY-MM-DD日期、或为字面量「无」;且判定=无isST变更时才许填「无」,
       其余判定必须为日期(违规计数=0);
    C7 判定取值全部落在封闭枚举内(枚举外计数=0),且未核实计数=0;
    C8 出处逐行非空且含可复查定位(链接/路径+页码或关键句),只写「见PDF」类空泛出处计数=0
       (定位充分性的人工抽查口径产出项须事前写明,本项未核实);
    C9 复核行未核实计数与C7实测一致且=0。
  判定命令只验格式/齐全/枚举/未核实清零,不验判定对错本身;判定正确性靠出处可复查+后续G4/G5交叉验证。
[通过/不通过判据]
  通过: C1-C9全过(all_pass=True)且判定表+冻结分母清单+判定命令输出三者落盘可复跑,
        方可记G1证据产出完成(G1是否转满足仍须按4191/4196门槛口径另行核定,不自动启用信号);
  不通过: 任一C不过,或40条未齐、未核实计数>0、枚举外判定、生效日以公告日冒充、出处不可复查,
        G1保持未满足、满足数维持0/9口径、fail-closed不变。
[失败处理]
  失败只记录不过项与计数,不部分清零宣称、不删行凑40、不改枚举/字段/判据救活;
  修正后对全表40条重跑判定命令(不只跑修正行);分母清单或规格本身要变,另立预注册项写明变更再产出;
  PDF读不到/读不出者判定填未核实并保留行,未核实计数>0即不通过,不得以标题推断替代;
  联网取PDF遇403/429停止并记录,不绕过、不重试风暴(产出项执行时适用,本项未联网)。
"""
print(SPEC)

checks = {
    "源文件6/6": all(texts.values()),
    "G1四处提取且双源一致": all(g1_checks.values()),
    "规格字段6个源于4196": len(FIELDS) == 6,
    "判定枚举含未核实": "未核实" in JUDGEMENTS,
    "规格含未核实计数=0": "未核实计数=0" in SPEC,
    "规格含40条齐判据": "数据行数=40" in SPEC,
    "formal_pass=0双源": "formal_pass=0" in texts["4196/report.md"] and "formal_pass=0" in texts["4191/report.md"],
}
funnel("4-自检", f"{checks} all_pass={all(checks.values())}")
print(f"""
结论: G1验收物规格已预注册写死——40条逐条判定表({len(FIELDS)}字段:{'/'.join(FIELDS)})+未核实计数=0复核行、
分母=4181修正窗观察类40条冻结清单(路径/哈希未核实)、判定源=逐条PDF内文、
判定命令C1-C9(表头/40条齐/announcementId唯一且与分母差集为空/未核实计数=0/判定封闭枚举{len(JUDGEMENTS)}选1等)、
C1-C9全过才算证据产出完成,任一不过G1保持未满足且不改规格救活;本项未产出验收物、未读PDF、G1仍未满足(满足0/9口径不变)。
停止记录: 无联网(本地只读4196/4191六文件), 无403/429。
只写规格、不读PDF、不联网、不启用信号、不测收益、不做五线/分半、trials=0、paper only、不动真钱、不下单
formal_pass=0""")
