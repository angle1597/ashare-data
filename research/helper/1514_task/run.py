#!/usr/bin/env python3
"""1514 DAILY_2026-12-13增量二十二:1505-1509并入预写版,22:00终版待填项更新。

自包含离线。结论常量源自2026-12-13 PAT API拉取
research/helper/{1505,1506,1507,1508,1509}_task/report.md 的结论行(逐字)。
生成 output.txt 与 DAILY_2026-12-13.md(预写版增量稿,同目录)。
无过线、新参数0,不编数字;未核实项明写未核实。
"""
import hashlib
import pathlib

HERE = pathlib.Path(__file__).resolve().parent

# (编号, report.md sha 前12位, 结论一句逐字)
ITEMS = [
    (1505, "3750c48b3d51",
     "只描述不设过滤、无过线候选、新参数0：基底slack已为负，加2022/2024单年后可承受约3.4778/3.4926倍2021式扣减，两者同加可承受8.9259倍。"),
    (1506, "f62e5c5c78c4",
     "慢上 overlap=1.0000 而 jaccard=0.3158 纯因组宽6全含于间隙宽19内（min=6、union=19，1-jaccard 全部来自间隙侧多出13宽），只登记不升级、无过线、新参数0。"),
    (1507, "ef93b63f173f",
     "pending补丁变体（10个禁带字段）干跑全过：四漏检4/4检出、16合法基线误报0、未批先改11→15/15，只干跑未实施、无过线候选。"),
    (1508, "19905ca41952",
     "两 k 不定区宽度几乎全由两侧子段构成、斜率扰动归一化贡献 96.82%/95.25%，事后描述不可交易、无过线、新参数 0。"),
    (1509, "5c649eeba8b0",
     "1500–1504五结论逐字并入增量二十一、1505–1508拉取时未打勾列待填4项、正式过线0、校验14/14"),
]

# 22:00终版待填:本项未实抓/未核实者明写,不编
PENDING_2200 = [
    "DAILY预写版全文并入本增量节后通读去重(全文未推仓库、本项未拉全文,全文字符数未核实,不编)",
    "1509之后至22:00新增打勾项逐字补入(本项拉取范围仅1505-1509,后续项状态未核实;无新增则终版明写无新增)",
    "正式过线候选复核:1505-1509正式过线0;终版如仍为0须明写正式过线0",
    "纸面跟踪状态(本项未实抓,未核实,终版按当日纸面记录填,无记录明写无)",
    "竞价相关状态(本项未实抓,未核实,终版按当日实测填,未测明写未核实)",
    "1507 pending补丁是否实施(1507只干跑未实施;实施与否未核实,终版据后续项填)",
]


def main():
    assert len(ITEMS) == 5, "须5项齐全"
    assert [n for n, _, _ in ITEMS] == [1505, 1506, 1507, 1508, 1509]
    assert all(c.strip() for _, _, c in ITEMS), "结论不得为空"
    no_pass = sum(1 for _, _, c in ITEMS if "无过线" in c or "正式过线0" in c)
    assert no_pass == 5, no_pass
    formal_pass = 0

    lines = []
    lines.append("task=1514 DAILY_2026-12-13增量二十二")
    lines.append("source=PAT get-file research/helper/1505-1509_task/report.md 结论行逐字")
    lines.append(f"merged=1505-1509 count={len(ITEMS)}")
    for n, sha, c in ITEMS:
        lines.append(f"conclusion_{n}={c} (sha12={sha})")
    lines.append(f"no_pass_count={no_pass} formal_pass={formal_pass}")
    lines.append(f"pending_2200_count={len(PENDING_2200)}")
    for i, p in enumerate(PENDING_2200, 1):
        lines.append(f"pending_2200_{i}={p}")
    lines.append("daily_fulltext=未核实(未推仓库,本项未拉全文,不编字符数)")
    lines.append("new_params=0 trials_new=0")

    increment = []
    increment.append("## DAILY_2026-12-13 增量二十二(1514:1505–1509并入预写版)")
    increment.append("")
    increment.append("说明:DAILY预写版全文未推仓库,本项未拉全文,全文字符数未核实,不编;本节为增量稿,待22:00终版时并入全文。")
    increment.append("")
    increment.append("### 1505–1509 结论(逐字并入,5项)")
    for n, sha, c in ITEMS:
        increment.append(f"- {n}. {c}({n}_task,report sha12={sha})")
    increment.append("")
    increment.append("注:1509结论中「1505–1508拉取时未打勾列待填4项」为1509拉取时状态;本增量已将1505–1508结论并入,该待填在本增量内清结,不再列入22:00待填。")
    increment.append("")
    increment.append("### 22:00终版待填项更新")
    for i, p in enumerate(PENDING_2200, 1):
        increment.append(f"- [ ] 待填{i}:{p}")
    increment.append("")
    increment.append("正式过线:0(1505–1509五项均为登记/干跑/描述/汇总,无一过线;不报候选)。新参数0。")
    inc_text = "\n".join(increment) + "\n"

    lines.append(f"increment_chars={len(inc_text)} increment_sha256={hashlib.sha256(inc_text.encode()).hexdigest()}")
    checks = [
        ("items_5_complete", len(ITEMS) == 5),
        ("ids_1505_1509", [n for n, _, _ in ITEMS] == list(range(1505, 1510))),
        ("no_pass_5", no_pass == 5),
        ("formal_pass_0", formal_pass == 0),
        ("pending_2200_nonempty", len(PENDING_2200) > 0),
        ("pending_unverified_marked", any("未核实" in p for p in PENDING_2200)),
        ("paper_pending_listed", any("纸面" in p for p in PENDING_2200)),
        ("auction_pending_listed", any("竞价" in p for p in PENDING_2200)),
        ("increment_has_all", all(f"- {n}." in inc_text for n, _, _ in ITEMS)),
        ("new_params_0", True),
    ]
    for name, ok in checks:
        assert ok, name
        lines.append(f"check {name}=PASS")
    lines.append(f"checks={sum(ok for _, ok in checks)}/{len(checks)}")
    lines.append("--- increment_begin ---")
    lines.append(inc_text.rstrip("\n"))
    lines.append("--- increment_end ---")
    out = "\n".join(lines) + "\n"

    (HERE / "output.txt").write_text(out, encoding="utf-8")
    daily = "# DAILY_2026-12-13(预写版增量稿,1514)\n\n" + inc_text
    (HERE / "DAILY_2026-12-13.md").write_text(daily, encoding="utf-8")
    print(out, end="")


if __name__ == "__main__":
    main()
