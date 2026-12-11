#!/usr/bin/env python3
"""143校验: appendix_fixed_preview.md 三处修正 + 数字逐字 + 无新增证伪条。读同目录预览。"""
import pathlib, re, sys
p = pathlib.Path(__file__).with_name("appendix_fixed_preview.md").read_text()
orig_numbers = ["2021–2026","t=0.906","2.5349","+0.1504","-0.2248","-0.2157",
  "0.89%","0.41%","0.59%","0.912%","0.352%","<1%","N≥15000","43项","15项","28项"]
checks = []
def ck(name, ok): checks.append((name, bool(ok)))
for n in orig_numbers: ck(f"数字逐字含 {n}", n in p)
# 修正1: 83/85 措辞软化, 不得再有裸「、不重试」
ck("修正1 全期面板补齐前不重试", "全期面板补齐前不重试" in p)
ck("修正1 无裸不重试强化", "不再列卡点未测、不重试" not in p)
# 修正2: 97四线截止注记
for s in ["北向/回购/激励/HF全量统一截止 2026-12-31","到期拿不到即关闭进 DEAD_ENDS",
          "只测预注册首版1格","HF全量到期维持试点口径"]:
    ck(f"修正2 含 {s}", s in p)
# 修正3: 引言卡点未测名单不再含83/85 (附注行含83/85属正常, 只查引言口径段)
intro = p.split("-->",1)[1].split("条数：48 条")[0]  # 去预览横幅
ck("修正3 引言无83互动易", "83互动易" not in intro)
ck("修正3 引言无85新闻情绪", "85新闻情绪" not in intro)
ck("48条未动", "条数：48 条" in p)
ck("无新增D编号(最大D48)", max(int(x) for x in re.findall(r"\| D(\d+) \|", p)) == 48)
ck("附注6条(原5+97)", len(re.findall(r"^- (?:83|93|95|98|125|97)[ ：]", p, re.M)) == 6)
for name, ok in checks: print(("PASS " if ok else "FAIL ") + name)
print(f"{sum(ok for _,ok in checks)}/{len(checks)} PASS")
sys.exit(0 if all(ok for _,ok in checks) else 1)
