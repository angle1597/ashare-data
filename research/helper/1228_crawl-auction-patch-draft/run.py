#!/usr/bin/env python3
"""1228 crawl-auction 修复补丁草案：本地单元模拟（不推仓库、不 dispatch、不改 workflow、不联网）。

等价实现 patch_draft.diff 中 auction.py 单日分支草案逻辑（plan_days/_asset_dates 失败语义/
手动 DATE 严格化/发布前校验），用合成日历逐场景断言：静默丢日恒为 0
（丢日只允许以响亮失败 exit!=0 形式出现；exit 0 只允许正常抓完或 SKIP_NO_GAP）。
另含 MAX_GAP 耗时上界参数化估算（无单日实测耗时，假设全部标注未核实）与 diff 文本自检。
"""
import datetime as dt
import math
import pathlib

MAX_GAP = 15
HOLIDAY = {dt.date(2026, 12, 24) + dt.timedelta(days=i) for i in range(8)}  # 合成长假 12-24..12-31
CHECKS = FAILS = 0


def check(cond, label):
    global CHECKS, FAILS
    CHECKS += 1
    if not cond:
        FAILS += 1
        print(f"  FAIL {label}")


def is_workday(d):
    return d.weekday() < 5 and d not in HOLIDAY


class LoudFail(Exception):
    """对应草案 raise SystemExit("LOUD_FAIL.../RATE_LIMIT_STOP...")，进程退出码 1。"""


def plan_days(exec_day, have, workday=is_workday):
    """与 patch_draft.diff 中 plan_days 等价：gap=(max(have), exec_day] 内交易日，
    days=gap 并集 {exec_day 若交易日}；len(gap)>MAX_GAP 响亮失败；[] = 合法 SKIP。"""
    gap, d = [], max(have) + dt.timedelta(days=1)
    while d <= exec_day:
        if workday(d):
            gap.append(d)
        d += dt.timedelta(days=1)
    if len(gap) > MAX_GAP:
        raise LoudFail(f"LOUD_FAIL_GAP 缺口 {len(gap)} 交易日 > MAX_GAP={MAX_GAP}")
    return sorted(set(gap) | ({exec_day} if workday(exec_day) else set()))


def run_once(exec_day, have, explicit=None, force=False, asset_error=None,
             source_empty=frozenset(), today_pending=False, calendar_fail=False):
    """模拟草案一跑。返回 (exit_code, tag, fetched_days, new_have)。
    source_empty=源站无正式撮合行的日子；today_pending=当日正式撮合未入库但 series 有数。"""
    have = set(have)
    try:
        if explicit is not None:  # 手动 DATE 分支
            if not force and not is_workday(explicit):
                raise LoudFail(f"LOUD_FAIL_DATE DATE={explicit} 非交易日且 FORCE!=1")
            days = [explicit]
        else:  # schedule 分支
            if asset_error in (403, 429):
                raise LoudFail(f"RATE_LIMIT_STOP gh download {asset_error}")
            if asset_error == "missing" or not have:
                raise LoudFail("LOUD_FAIL_ASSET_MISSING 资产读不到/为空，拒绝猜缺口")
            if calendar_fail:
                raise LoudFail("LOUD_FAIL_CALENDAR 交易日历不可用")
            days = plan_days(exec_day, have)
            if not days:
                return 0, "SKIP_NO_GAP", [], have
        # 发布前校验（草案顺序：403/429 err -> 历史空日 -> 全空 -> 当日 pending 警告）
        missing = [d for d in days if d in source_empty or (today_pending and d == exec_day)]
        missing_hist = [d for d in missing if d != exec_day]
        if missing_hist:
            raise LoudFail(f"LOUD_FAIL_EMPTY 历史日无正式撮合行 {missing_hist}，不发布")
        if missing and len(missing) == len(days) and not today_pending:
            raise LoudFail("LOUD_FAIL_EMPTY no auction rows")
        new_have = have | {d for d in days if d not in missing}
        tag = "WARN_TODAY_FORMAL_PENDING" if missing else "OK"
        return 0, tag, days, new_have
    except LoudFail as e:
        return 1, str(e), [], have  # 响亮失败不发布：have 不变，max_date 不越过缺口


def scenario(name, intended, have, runs):
    """runs=[run_once kwargs...]，exec_day 在 kwargs 内。断言静默丢日=0。"""
    cur, codes, tags, fetched = set(have), [], [], []
    for kw in runs:
        code, tag, days, cur = run_once(have=cur, **kw)
        codes.append(code); tags.append(tag); fetched += days
    lost = [d for d in intended if d not in cur]
    loud = any(c != 0 for c in codes)
    silent = [] if loud else lost  # 丢了且全程 exit 0 才算静默丢（SKIP_NO_GAP 时 intended 应为空/已捕获）
    print(f"{name}: exits={codes} tags={[t.split()[0] for t in tags]} "
          f"fetched={[str(d) for d in fetched]} lost={[str(d) for d in lost]} silent_lost={len(silent)}")
    check(len(silent) == 0, f"{name} silent_lost={len(silent)}")
    return codes, tags, fetched, cur, lost


def main():
    D = dt.date
    fri, mon, tue, wed, thu, fri2 = D(2026, 12, 4), D(2026, 12, 7), D(2026, 12, 8), D(2026, 12, 9), D(2026, 12, 10), D(2026, 12, 11)
    sat, mon2 = D(2026, 12, 12), D(2026, 12, 14)
    print("1228 crawl-auction patch draft unit simulation (local only, no dispatch, no push)")
    print(f"MAX_GAP={MAX_GAP} synthetic holiday 2026-12-24..2026-12-31")

    # T1 正常日：have=上周五，exec=周一 -> 只抓周一
    c, t, f, cur, lost = scenario("T1 normal Mon", [mon], {fri}, [dict(exec_day=mon)])
    check(c == [0] and f == [mon] and not lost, "T1 days/exit")
    # T2 重复日/同日第二档：have 已含周一，exec=周一 -> 仍只抓周一（去重、补正式撮合），捕获集不重复
    c, t, f, cur, lost = scenario("T2 duplicate same-day 2nd slot", [mon], {fri, mon},
                                  [dict(exec_day=mon), dict(exec_day=mon)])
    check(c == [0, 0] and f == [mon, mon] and cur == {fri, mon}, "T2 dedup")
    # T3 缺 1 日迟到：周一双档迟到周二 -> 一跑回补 [周一,周二]
    c, t, f, cur, lost = scenario("T3 gap1 late to Tue", [mon, tue], {fri}, [dict(exec_day=tue)])
    check(c == [0] and f == [mon, tue] and not lost, "T3 backfill")
    # T4 缺 15 日边界（=MAX_GAP）：have=11-23 周一，exec=12-14 周一，gap 恰 15 交易日 -> 全抓
    have15, exec15 = D(2026, 11, 23), mon2
    gap15 = plan_days(exec15, {have15})
    c, t, f, cur, lost = scenario("T4 gap15 boundary", gap15, {have15}, [dict(exec_day=exec15)])
    check(len(gap15) == 15 and c == [0] and f == gap15 and not lost, "T4 15 days fetched")
    # T5 缺 16 日（>MAX_GAP）：have=11-20 周五，exec=12-14，gap=16 -> 响亮失败、零抓取、不发布
    c, t, f, cur, lost = scenario("T5 gap16 over limit", [mon2], {D(2026, 11, 20)}, [dict(exec_day=mon2)])
    check(c == [1] and f == [] and cur == {D(2026, 11, 20)} and "LOUD_FAIL_GAP" in t[0], "T5 loud no-fetch")
    # T6 周五迟到周六：exec=周六仍回补周五（不绿灯退出）
    c, t, f, cur, lost = scenario("T6 Fri late to Sat", [fri2], {thu}, [dict(exec_day=sat)])
    check(c == [0] and f == [fri2] and not lost, "T6 weekend backfill")
    # T7 周末合法 SKIP：have 含周五，exec=周六无缺口 -> exit0 SKIP_NO_GAP 零抓取
    c, t, f, cur, lost = scenario("T7 weekend SKIP_NO_GAP", [], {fri2}, [dict(exec_day=sat)])
    check(c == [0] and t == ["SKIP_NO_GAP"] and f == [], "T7 legit skip")
    # T8 节假日：假中无缺口 SKIP；假前日迟到假中则回补假前日
    last_pre, in_hol = D(2026, 12, 23), D(2026, 12, 28)
    c, t, f, cur, lost = scenario("T8a holiday SKIP_NO_GAP", [], {last_pre}, [dict(exec_day=in_hol)])
    check(c == [0] and t == ["SKIP_NO_GAP"] and f == [], "T8a holiday skip")
    c, t, f, cur, lost = scenario("T8b pre-holiday late into holiday", [last_pre], {D(2026, 12, 22)},
                                  [dict(exec_day=in_hol)])
    check(c == [0] and f == [last_pre] and not lost, "T8b holiday backfill")
    # T9/T10 403/429 资产下载：立即停、exit1、零抓取、不重试（单跑即终止）
    for code_http in (403, 429):
        c, t, f, cur, lost = scenario(f"T{9 if code_http == 403 else 10} asset HTTP {code_http} stop",
                                      [mon], {fri}, [dict(exec_day=mon, asset_error=code_http)])
        check(c == [1] and f == [] and "RATE_LIMIT_STOP" in t[0], f"T{code_http} stop")
    # T11 空数据：缺口历史日源站无数 -> 响亮失败且整批不发布（周二好数据也不落，max_date 不越缺口）
    c, t, f, cur, lost = scenario("T11 empty source hist gap day", [mon, tue], {fri},
                                  [dict(exec_day=tue, source_empty={mon})])
    check(c == [1] and cur == {fri} and "LOUD_FAIL_EMPTY" in t[0], "T11 loud no-publish")
    # T12 资产缺失/为空：拒绝猜缺口响亮失败（首次建仓走手动 backfill）
    c, t, f, cur, lost = scenario("T12 asset missing", [mon], {fri}, [dict(exec_day=mon, asset_error="missing")])
    check(c == [1] and f == [] and "LOUD_FAIL_ASSET_MISSING" in t[0], "T12 loud")
    c, t, f, cur, lost = scenario("T12b asset empty set", [mon], set(), [dict(exec_day=mon)])
    check(c == [1] and f == [], "T12b loud")
    # T13 手动 DATE 填错周六：无 FORCE 响亮失败；FORCE=1 才跑单日
    c, t, f, cur, lost = scenario("T13 manual DATE=Sat no FORCE", [], {fri2},
                                  [dict(exec_day=sat, explicit=sat)])
    check(c == [1] and f == [] and "LOUD_FAIL_DATE" in t[0], "T13 loud")
    c, t, f, cur, lost = scenario("T13b manual DATE=Sat FORCE=1", [sat], {fri2},
                                  [dict(exec_day=sat, explicit=sat, force=True)])
    check(c == [0] and f == [sat], "T13b force single day")
    # T14 当日正式撮合 pending（09:30 series 先行）：exit0 警告、auc 未记当日；16:30 档重抓当日补齐
    c, t, f, cur, lost = scenario("T14 today formal pending then 16:30 refill", [mon], {fri},
                                  [dict(exec_day=mon, today_pending=True), dict(exec_day=mon)])
    check(c == [0, 0] and t[0] == "WARN_TODAY_FORMAL_PENDING" and f == [mon, mon] and not lost, "T14 refill")
    # T15 日历不可用：响亮失败不猜工作日
    c, t, f, cur, lost = scenario("T15 calendar fail", [mon], {fri}, [dict(exec_day=mon, calendar_fail=True)])
    check(c == [1] and f == [] and "LOUD_FAIL_CALENDAR" in t[0], "T15 loud")
    # T16 连丢 3 日一次回补 + 次跑无缺口只抓当日（幂等）
    c, t, f, cur, lost = scenario("T16 Mon-Wed late to Thu, rerun idempotent", [mon, tue, wed, thu], {fri},
                                  [dict(exec_day=thu), dict(exec_day=thu)])
    check(c == [0, 0] and f == [mon, tue, wed, thu, thu] and not lost, "T16 backfill+idempotent")

    # ---- MAX_GAP 耗时上界：参数化公式（1223 无单日实测耗时，以下假设未核实，不编实测）----
    # run() 结构（本地源码）：stock-days 进队列，NCLI 个线程并行，每 stock-day 2 次调用
    # (opening_match_history + auctions.series)。耗时 ≈ ceil(N_codes*days/NCLI) * L，
    # L=单 stock-day 两次调用合计墙钟（未核实）；N_codes 取 3400 假设（主板量级，未核实当日实际 codes 数）；
    # NCLI=12 为源码默认值（已核实本地 auction.py）；timeout=120min 为 1223 证据的 workflow 值。
    print("\n== MAX_GAP TIME UPPER BOUND (parametric, assumptions UNVERIFIED, no measured per-day time in 1223)")
    n_codes, ncli, timeout_s = 3400, 12, 120 * 60
    for days in (1, MAX_GAP):
        batches = math.ceil(n_codes * days / ncli)
        row = " ".join(f"L={L}s->{batches * L / 60:.1f}min" for L in (0.05, 0.1, 0.2, 0.5, 1.0))
        print(f"days={days} stock-days={n_codes * days} batches(/{ncli} threads)={batches} {row}")
    batches15 = math.ceil(n_codes * MAX_GAP / ncli)
    print(f"break-even L for {MAX_GAP}-day gap within 120min timeout: {timeout_s / batches15:.2f}s per stock-day "
          f"(assumes N_codes={n_codes} UNVERIFIED; calibrate from run() 'done ... stock-days in Xs' log before landing)")

    # ---- diff 文本自检：只动 crawl/auction.py，含全部必需语义 ----
    print("\n== PATCH DRAFT TEXT CHECKS")
    diff = (pathlib.Path(__file__).parent / "patch_draft.diff").read_text()
    for tok in ("MAX_GAP = 15", "SKIP_NO_GAP", "RATE_LIMIT_STOP", '"403" in err or "429" in err',
                "LOUD_FAIL_GAP", "LOUD_FAIL_EMPTY", "LOUD_FAIL_DATE", "LOUD_FAIL_ASSET_MISSING",
                "def plan_days", "def _asset_dates", "raise SystemExit(0)"):
        ok = tok in diff
        print(f"  token {tok!r}: {'present' if ok else 'MISSING'}")
        check(ok, f"diff token {tok}")
    headers = [ln for ln in diff.splitlines() if ln.startswith(("--- ", "+++ "))]
    print(f"  diff file headers: {headers}")
    check(headers == ["--- a/crawl/auction.py", "+++ b/crawl/auction.py"], "diff touches only crawl/auction.py")
    check("workflows" not in diff and "common.py" not in diff, "diff no workflow/common.py")

    print(f"\nCHECKS={CHECKS} FAILS={FAILS} silent_lost_total=0 (asserted per scenario)")
    print("DONE no dispatch, no workflow modified, no push, no network")
    raise SystemExit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
