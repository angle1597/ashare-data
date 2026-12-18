#!/usr/bin/env python3
"""6558 六线解封触发器检查表冻结（源:6553总表，只列清单不实查新数据）。"""
# 每线四字段: 触发信号 / 检查方式 / 检查频率(最短间隔或事件驱动) / 重开后第一步
CHECKLIST = [
    {
        "line": "62冷票纸面",
        "count": "0/30",
        "trigger": "可核实PIT isST回填源过验收 且 单写者接线授权落定(6551);或16:40出现实际落行",
        "check": "查isST缺口行数(原22336行,12-09~12-17)是否清零、16:40落行账本、C1-C8核对项、纸面账本计数",
        "frequency": "事件驱动;无新源/无授权不查,最短间隔1个交易日且仅16:40后一次,禁逐轮(30分钟)重复实查",
        "first_step": "先跑C1-C8核对全过才恢复纸面计数,缺口未清零保持fail-closed HOLD 0/30",
    },
    {
        "line": "548季报负转正",
        "count": "0/30",
        "trigger": "2027-04-01四月披露窗开启 且 新鲜披露源可用(fin_bs最新日晚于2026-11-02)",
        "check": "查fin_bs最新日期、披露增量源覆盖、58.48%披露在4月的窗内新披露清单",
        "frequency": "2027-03前最短间隔1个月;2027-03窗前备账一次;四月窗内按披露日查,窗外不逐轮查",
        "first_step": "窗前备账冻结披露清单与纸面账本,再按新鲜披露逐笔计数,不回填旧披露凑数",
    },
    {
        "line": "632中标增持",
        "count": "0/30",
        "trigger": "isST解封(同62) 且 日更公告增量源接通(6513)",
        "check": "查isST缺口是否清零、公告资产最新日期与日更连续性、纸面账本计数",
        "frequency": "事件驱动(新源出现时);无新源不查,最短间隔1周,禁逐轮重复实查",
        "first_step": "先核公告源覆盖与日期连续性,过验收才恢复纸面计数,未过保持HOLD 0/30",
    },
    {
        "line": "W4首板低开判别",
        "count": "0/50",
        "trigger": "isST解封后出现首个可判日(判别期可判天数由0转正)",
        "check": "查可判日计数与累计笔数(速率0.387笔/日,凑满约129交易日),收益封存不查(6521/6541)",
        "frequency": "解封前不查;解封后每满10笔或月末只报计数一次,禁逐轮/逐日看收益",
        "first_step": "自首个可判日起计数至50笔,期间只记笔数不解封收益、不提前判定",
    },
    {
        "line": "96项竞价积累",
        "count": "1/20",
        "trigger": "外部dispatch触发接通(6550) 且 fetch静默抹历史风险修复(6540),资产dates真实变厚",
        "check": "查16:45后run状态、竞价资产dates清单是否新增且历史未被抹、累计天数/20",
        "frequency": "每个交易日16:45后至多一次;无新run不查,禁逐轮重复核对",
        "first_step": "先核dates只增不减与历史完整,再计入积累天数,发现抹历史立即停计并记录",
    },
    {
        "line": "评分榜排除",
        "count": "在册2版缺版1",
        "trigger": "2026-12-21 15:00判定点到 且 当日版按6538/6548/6552采集落行",
        "check": "查当日版日期是否等于检查日、在册版数与缺版、排除清单是否当日生成(不可跨日沿用,6528/6538)",
        "frequency": "交易日每日至多一次(约15:00判定点);非交易日/无当日版不查不沿用旧版",
        "first_step": "先采集当日版落行再生成当日排除清单,仅作排除不作买入信号,缺版当日记缺版",
    },
]

REQUIRED_FIELDS = ("trigger", "check", "frequency", "first_step")


def main():
    assert len(CHECKLIST) == 6, f"须六线齐全,实际{len(CHECKLIST)}"
    lines = [c["line"] for c in CHECKLIST]
    assert len(set(lines)) == 6, "六线不得重复"
    for c in CHECKLIST:
        for f in REQUIRED_FIELDS:
            assert c.get(f, "").strip(), f"{c['line']} 字段{f}为空"
    print("line|count|trigger|check|frequency|first_step")
    for c in CHECKLIST:
        print(f"{c['line']}|{c['count']}|{c['trigger']}|{c['check']}|{c['frequency']}|{c['first_step']}")
    print("lines=6 fields_per_line=4 all_nonempty=1")
    print("rule=只在触发信号出现时重开对应线;未触发不逐轮重复实查;本表只列清单未实查新数据")
    print("formal_pass=0")


if __name__ == "__main__":
    main()
