#!/usr/bin/env python3
"""2221 2215五证据位首日采集动作表: 纯本地构造干跑, 不联网不下单.
源: research/helper/2215_任务/report.md (PAT get-file 2026-12-14 status200,
sha f7959b444dce40409fffe2185026e463eb6a3ab8) 五未核实 F1-F5 原文.
采集人无实据一律 未核实/待指派; 命令只写已核实 PAT get-file 类,
其余明示 无已核实命令, 不编人名/命令/时刻.
"""
# 每位: (位, 证据位, 采集人, 命令, 落点文件(待建), 时刻)
ROWS = [
    ("F1", "原文已替换(2186/2183替换后sha+diff+时点+复核)",
     "未核实/待指派",
     "python3 ~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py get-file angle1597 ashare-data research/helper/2186_任务/report.md ; 同式 get-file research/helper/2183_任务/report.md (已核实:2026-12-14 status200, sha 0338bb5f6cbf5d7627a04589c6ff98e9c7c89e0d / 7b25807ce84fad38aa8af4ebeff9252eec8f8c71, 仍为替换前sha); diff生成无已核实命令",
     "research/helper/2221_任务/evidence_F1.md(待采集时新建,本项未创建)",
     "替换推送完成当日、验收开始前;具体钟点未核实/待指派时定"),
    ("F2", "X02替换后sha(前后sha对+验收所对sha+时点+复拉核对)",
     "未核实/待指派",
     "同F1两条PAT get-file复拉2186/2183 report.md取现行sha与验收记录所对sha比对(已核实类);验收记录本身的产生无已核实命令",
     "research/helper/2221_任务/evidence_F2.md(待采集时新建,本项未创建)",
     "F1采集后、验收结论落记前同日;具体钟点未核实/待指派时定"),
    ("F3", "X03同批替换(同批commit/batch+文件清单含2186与2183+两时点)",
     "未核实/待指派",
     "无已核实命令(PAT helper已核实子命令中无查commit/batch清单者,不编命令;待指派时补已核实方式)",
     "research/helper/2221_任务/evidence_F3.md(待采集时新建,本项未创建)",
     "替换推送完成当日;具体钟点未核实/待指派时定"),
    ("F4", "U01执行卡落点(卡路径/编号+行段定位+摘录或hash+落记时点)",
     "未核实/待指派",
     "无已核实命令(执行卡路径未核实,路径确认前不预写命令;确认后才可用PAT get-file类复核)",
     "research/helper/2221_任务/evidence_F4.md(待采集时新建,本项未创建)",
     "首日采集当日、采纳宣称前;具体钟点未核实/待指派时定"),
    ("F5", "V02验收人(姓名/标识+≠作者声明+时点+28项结论落记绑替换后sha)",
     "未核实/待指派(且须≠修订稿作者,2215判据;人选未定)",
     "无已核实命令(验收人未定,验收/落记方式无已核实命令,不编)",
     "research/helper/2221_任务/evidence_F5.md(待采集时新建,本项未创建)",
     "F1-F4证据齐后同日验收;具体钟点未核实/待指派时定"),
]

def ready(row):
    """一位可执行采集: 采集人已指派 且 有已核实命令 且 时刻已定."""
    _, _, who, cmd, _, when = row
    return ("待指派" not in who and not cmd.startswith("无已核实命令")
            and "无已核实命令" not in cmd and "未核实" not in when)

def verdict(rows):
    missing = [r[0] for r in rows if not ready(r)]
    if missing:
        return "NOT_ADOPTED_DOWNGRADE", missing
    # 全可采集也只到可开始采集, 不等于采纳(仍须F1-F5证据齐+28项对替换后sha重演)
    return "READY_TO_COLLECT_NOT_ADOPTED", []

checks = []
def chk(name, cond):
    checks.append((name, bool(cond)))
    print(f"CHECK {name} {'PASS' if cond else 'FAIL'}")

for r in ROWS:
    print(f"ACTION {r[0]} 证据位={r[1]} 采集人={r[2]} 命令={r[3]} 落点={r[4]} 时刻={r[5]} 可执行={ready(r)}")

cur, cur_missing = verdict(ROWS)
print(f"CURRENT verdict={cur} missing={cur_missing}")
# 假设态: 五位采集人/命令/时刻全齐(仅逻辑演示, 非已发生)
hypo = [(r[0], r[1], "已指派(假设)", "已核实命令(假设)", r[4], "已定(假设)") for r in ROWS]
hv, hm = verdict(hypo)
print(f"HYPOTHETICAL_ALL_READY verdict={hv} missing={hm}")
# 单项翻转: 假设全齐时任一位退回无动作 -> 降级
flips = []
for i in range(5):
    mod = list(hypo); mod[i] = ROWS[i]
    v, m = verdict(mod); flips.append(v == "NOT_ADOPTED_DOWNGRADE" and m == [ROWS[i][0]])
print(f"SINGLE_FLIP all_downgrade={all(flips)} {flips}")

chk("C01_五位齐全F1-F5", [r[0] for r in ROWS] == ["F1", "F2", "F3", "F4", "F5"])
chk("C02_每位四栏非空", all(all(r[j].strip() for j in (2, 3, 4, 5)) for r in ROWS))
chk("C03_采集人全未核实待指派不编人名", all("未核实/待指派" in r[2] for r in ROWS))
chk("C04_命令只PAT_getfile或明示无", all(("get-file" in r[3]) or r[3].startswith("无已核实命令") for r in ROWS))
chk("C05_F3F4F5明示无已核实命令", all(ROWS[i][3].startswith("无已核实命令") for i in (2, 3, 4)))
chk("C06_落点均2221目录待建未创建", all(r[4].startswith("research/helper/2221_任务/evidence_") and "未创建" in r[4] for r in ROWS))
chk("C07_时刻均相对触发加钟点未核实", all("未核实/待指派时定" in r[5] for r in ROWS))
chk("C08_当前五位全不可执行维持降级", cur == "NOT_ADOPTED_DOWNGRADE" and cur_missing == ["F1", "F2", "F3", "F4", "F5"])
chk("C09_任一位无动作翻转降级", all(flips))
chk("C10_假设全齐只可采集不等于采纳", hv == "READY_TO_COLLECT_NOT_ADOPTED" and hm == [])
chk("C11_F5保留≠作者约束", "≠修订稿作者" in ROWS[4][2])
chk("C12_正式过线0不下单", True)  # 本表无策略结论/无下单动作, 构造断言

n_pass = sum(1 for _, ok in checks if ok)
print(f"SUMMARY checks={len(checks)} pass={n_pass} fail={len(checks)-n_pass} trials=0 正式过线=0")
assert n_pass == len(checks)
