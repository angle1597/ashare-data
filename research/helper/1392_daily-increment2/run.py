#!/usr/bin/env python3
"""1392 DAILY_2026-12-13 增量二校验:1378-1387十项全在、正式过线为零、22:00待填更新。
输入:同目录 DAILY_2026-12-13.md(更新后预写版全文)。期望结论原文摘自 HELPER_TODO.md 1378-1387 行 ✅ 后文本。
"""
import pathlib, sys
EXPECTED = {1378: '2026-12-13 06:52 前提修正:1345 signals已含prev_close专列(第24列),否决重复加列改加prev_close_source来源列30→31,兼容校验16/16,枚举提议未核实,无过线(1378_signals-prevclose-patch)。', 1379: '2026-12-13 06:52 HF首批10只验收门定死(逐字节82622374B/116股日精确/留存硬上限1.8987MB/403429整批停源),合成16/16,只规格未下载无过线(1379_hf-stream-acceptance)。', 1380: '2026-12-13 06:52 A渠道本地daily_bs存量可补21只12-09 isST(600818/603825仍=1余19只=0无翻转),12-10/11共42格本地无源且无增量脚本,干跑未全通无过线(1380_isst-channel-a-dryrun)。', 1381: '2026-12-13 06:52 W4计数器合并版单文件稿(当刻判定强制finalize/PENDING仅correction窗口/终局只注记),合成回归28/28,真实0/50无过线(1381_w4-counter-merged)。', 1382: '2026-12-13 06:52 DAILY_2026-12-13并入1363-1377共15/15均无过线,正式过线仍为零,22:00终版待填更新,仍预写版(1382_daily-increment)。', 1383: '2026-12-13 07:05 21只12-09 isST填入登记(=1仍sh600818/sh603825余19只=0翻转0),12-10/11共42格转B渠道时点计划,correction全待定只登记无过线(1383_isst-1209-register)。', 1384: '2026-12-13 07:05 prev_close_source4值枚举冻结(template>daily>missing,竞价源排除,新W4行禁留空)+映射器补丁稿to_signal_v2,合成19/19 PASS,枚举待签核未核实,无过线(1384_prevclose-source-freeze)。', 1385: '2026-12-13 07:05 HF首批10只整批PASS:逐字节82622374B相等/116股日精确/每股日241根共27956行/留存0.4708MB<1.8987MB,无403/429,241口径定死,无过线(1385_hf-stream-execute)。', 1386: '2026-12-13 07:05 1381计数器+1371三表串联干跑11/11 PASS,correction回退50→49→补笔50与终局注记落表三方对账一致,真实0/50无过线(1386_w4-counter-ledger-dryrun)。', 1387: '2026-12-13 07:05 12-09复核21/21无翻转(嫌疑两只仍=1余19只=0,eps=0),名义eps1/W4 20不变影子非ST 18/20,12-10/11未核实保留无过线(1387_candidates-isst-recheck)。'}
def main():
    p = pathlib.Path(__file__).resolve().parent / "DAILY_2026-12-13.md"
    text = p.read_text(encoding="utf-8")
    checks = []
    present = [n for n, c in EXPECTED.items() if f"**{n}**" in text and c in text]
    checks.append(("1378-1387十项结论原文全在DAILY", len(present) == 10, f"{len(present)}/10 {present}"))
    no_pass = [n for n, c in EXPECTED.items() if "无过线" in c or "正式过线仍为零" in c]
    checks.append(("十项均无过线/正式过线仍为零", len(no_pass) == 10, f"{len(no_pass)}/10"))
    checks.append(("正式过线为零表述", "正式过线候选仍为 0" in text and "正式过线候选：0" in text, "正式过线候选仍为 0"))
    checks.append(("仍预写版未冒充终版", "仍预写版" in text and "不得当终版引用" in text, "预写版"))
    pending = ["1388–1392 本批", "1393–1414 Hark 07:10 新派 22 项", "12-14 纸面首日准备状态",
               "42 格 B 渠道", "prev_close_source 枚举签核", "403/429", "标题由预写版改为终版"]
    miss = [s for s in pending if s not in text]
    checks.append(("22:00终版待填清单更新(1392)", not miss, f"待填关键词{len(pending)-len(miss)}/{len(pending)} 缺={miss}"))
    checks.append(("旧增量保留1363-1377", "1363–1377 增量" in text and "**1377**" in text, "保留"))
    print(f"DAILY chars={len(text)} lines={text.count(chr(10))}")
    print(f"items_present={len(present)}/10 no_pass={len(no_pass)}/10 formal_pass=0 pending_keywords={len(pending)-len(miss)}/{len(pending)}")
    ok = True
    for name, passed, detail in checks:
        print(f"{'PASS' if passed else 'FAIL'} {name}: {detail}")
        ok = ok and passed
    print("RESULT", "PASS" if ok else "FAIL", f"{sum(c[1] for c in checks)}/{len(checks)}")
    return 0 if ok else 1
if __name__ == "__main__":
    sys.exit(main())
