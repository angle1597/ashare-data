#!/usr/bin/env python3
"""1238 crawl-auction hunk2 重生成草案验证（本地离线；不推仓库、不 dispatch、不改 workflow、不联网）。

基线 = 1233 只读拉取的仓库 HEAD crawl/auction.py 副本 head_auction.py（97 行）。
验证三层：(1) patch_draft.diff 对 HEAD 副本 git apply --check / patch --dry-run / 实apply+py_compile；
(2) 从 apply 后文件 AST 抽取真实 MAX_GAP/_is_workday/_asset_dates/plan_days 代码执行（stub gh/DATA/ON_GH）；
(3) 尾段发布前校验为 __main__ 内联代码，用等价镜像函数 + 真 pandas DataFrame 逐场景模拟。
断言静默丢=0：丢日只允许伴随响亮失败 exit!=0，或当日 pending 警告且下档按缺口重抓补齐。
"""
import ast
import datetime as dt
import hashlib
import os
import pathlib
import py_compile
import shutil
import subprocess
import tempfile
import types

import pandas as pd

HERE = pathlib.Path(__file__).parent
CHECKS = FAILS = SCENARIOS = SILENT = 0
HOLIDAY = {dt.date(2026, 12, 24) + dt.timedelta(days=i) for i in range(8)}  # 合成长假 12-24..12-31


def check(cond, label):
    global CHECKS, FAILS
    CHECKS += 1
    if not cond:
        FAILS += 1
        print(f"  FAIL {label}")


def is_workday_syn(d):
    return d.weekday() < 5 and d not in HOLIDAY


class FakeWorkdays:
    def __init__(self, fail=False):
        self.fail = fail

    def is_workday(self, d):
        if self.fail:
            raise RuntimeError("calendar down (synthetic)")
        return is_workday_syn(d)


class FakeClient:
    def __init__(self, fail=False):
        self.workdays = FakeWorkdays(fail)


def main():
    global SCENARIOS, SILENT
    head = (HERE / "head_auction.py").read_bytes()
    diff = (HERE / "patch_draft.diff").read_text()
    print("1238 crawl-auction hunk2 regen draft check (offline; no push/dispatch/network)")
    print(f"head_auction.py lines={len(head.decode().splitlines())} bytes={len(head)} "
          f"sha256={hashlib.sha256(head).hexdigest()}")
    print("head blob sha (from 1233 PAT get-file, recorded): bae85087ccc7dccc6057d9e3e1595472f4720fd1")
    print(f"patch_draft.diff lines={len(diff.splitlines())} "
          f"sha256={hashlib.sha256(diff.encode()).hexdigest()}")
    hunks = [l for l in diff.splitlines() if l.startswith("@@ ")]
    print(f"diff hunks={hunks}")
    check(len(hunks) == 2, "diff has 2 hunks")

    # ---- (1) apply 实测：git apply --check / patch --dry-run / 实 apply 双法一致 + py_compile ----
    applied_texts = []
    with tempfile.TemporaryDirectory() as td:
        for method in ("git", "patch"):
            root = pathlib.Path(td) / method
            (root / "crawl").mkdir(parents=True)
            (root / "crawl" / "auction.py").write_bytes(head)
            (root / "p.diff").write_text(diff)
            if method == "git":
                r_check = subprocess.run(["git", "apply", "--check", "p.diff"], cwd=root,
                                         capture_output=True, text=True)
                r_apply = subprocess.run(["git", "apply", "p.diff"], cwd=root,
                                         capture_output=True, text=True)
            else:
                r_check = subprocess.run(["patch", "-p1", "--dry-run", "-i", "p.diff"], cwd=root,
                                         capture_output=True, text=True)
                r_apply = subprocess.run(["patch", "-p1", "-i", "p.diff"], cwd=root,
                                         capture_output=True, text=True)
            print(f"apply {method}: check/dry-run exit={r_check.returncode} apply exit={r_apply.returncode}")
            check(r_check.returncode == 0, f"{method} check exit 0")
            check(r_apply.returncode == 0, f"{method} apply exit 0")
            applied_texts.append((root / "crawl" / "auction.py").read_text())
        check(applied_texts[0] == applied_texts[1], "git/patch applied bytes identical")
        patched = applied_texts[0]
        print(f"patched lines={len(patched.splitlines())} sha256={hashlib.sha256(patched.encode()).hexdigest()}")
        src = pathlib.Path(td) / "patched.py"
        src.write_text(patched)
        try:
            py_compile.compile(str(src), doraise=True)
            print("py_compile patched: OK")
            check(True, "py_compile")
        except py_compile.PyCompileError as e:
            print(f"py_compile patched: FAIL {e}")
            check(False, "py_compile")

    # ---- diff/patched 文本自检：只动 auction.py、空守卫合并为一条、校验在 upsert 前 ----
    print("\n== TEXT CHECKS")
    headers = [l for l in diff.splitlines() if l.startswith(("--- ", "+++ "))]
    print(f"  diff file headers: {headers}")
    check(headers == ["--- a/crawl/auction.py", "+++ b/crawl/auction.py"], "diff touches only crawl/auction.py")
    check("workflows" not in diff and "common.py" not in diff, "diff no workflow/common.py")
    for tok in ("MAX_GAP = 15", "SKIP_NO_GAP", "RATE_LIMIT_STOP", '"403" in err or "429" in err',
                "LOUD_FAIL_GAP", "LOUD_FAIL_EMPTY", "LOUD_FAIL_DATE", "LOUD_FAIL_ASSET_MISSING",
                "LOUD_FAIL_SERIES", "WARN_TODAY_FORMAL_PENDING no auction rows, series only",
                "def plan_days", "def _asset_dates", "raise SystemExit(0)", "a_pub"):
        ok = tok in diff
        print(f"  token {tok!r}: {'present' if ok else 'MISSING'}")
        check(ok, f"diff token {tok}")
    n_guard = patched.count("if a.empty and s.empty:")
    print(f"  patched 'if a.empty and s.empty:' count={n_guard} (merged single guard)")
    check(n_guard == 1, "single merged empty guard")
    check("9:30 主跑时 TDX opening_match_history" in patched and "2026-12-11 午间实测 recs=0" in patched,
          "HEAD series-only comments retained")
    check("(a.groupby" not in patched, "1228 draft groupby guard removed (HEAD if/else kept)")
    check('print("WARN no auction rows, series only", flush=True)' not in patched,
          "old HEAD warn line merged into WARN_TODAY_FORMAL_PENDING")
    i_rate, i_series, i_upsert = patched.index("RATE_LIMIT_STOP 源站"), patched.index("LOUD_FAIL_SERIES"), patched.index("upsert(TAG")
    print(f"  order: RATE_LIMIT_STOP@{i_rate} LOUD_FAIL_SERIES@{i_series} first upsert@{i_upsert}")
    check(i_rate < i_upsert and i_series < i_upsert, "pre-publish validation before any upsert")

    # ---- (2) 抽取 patched 真实函数执行：plan_days / _asset_dates ----
    tree = ast.parse(patched)
    wanted = {"_is_workday", "_asset_dates", "plan_days"}
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in wanted]
    max_gap_node = [n for n in tree.body if isinstance(n, ast.Assign)
                    and getattr(n.targets[0], "id", "") == "MAX_GAP"]
    check(len(nodes) == 3 and len(max_gap_node) == 1, "AST extract 3 functions + MAX_GAP")
    mod = ast.Module(body=max_gap_node + nodes, type_ignores=[])
    gh_state = {"rc": 0, "err": ""}

    def fake_gh(*args):
        return types.SimpleNamespace(returncode=gh_state["rc"], stderr=gh_state["err"], stdout="")

    fake_pd = types.SimpleNamespace(
        read_parquet=lambda p, columns=None: pd.DataFrame({"date": ["2026-12-04", "2026-12-07"]}))
    ns = {"os": os, "dt": dt, "pd": fake_pd, "TAG": "auction", "DATA": "/nonexistent-1238",
          "ON_GH": True, "gh": fake_gh}
    exec(compile(mod, "patched_extract", "exec"), ns)
    plan_days, asset_dates = ns["plan_days"], ns["_asset_dates"]
    print(f"\n== EXTRACTED REAL CODE (MAX_GAP={ns['MAX_GAP']})")
    check(ns["MAX_GAP"] == 15, "MAX_GAP=15")

    D = dt.date
    fri, mon, tue, thu, fri2, sat, mon2 = (D(2026, 12, 4), D(2026, 12, 7), D(2026, 12, 8),
                                           D(2026, 12, 10), D(2026, 12, 11), D(2026, 12, 12), D(2026, 12, 14))

    def plan_scenario(name, fn, expect_days=None, expect_fail=None):
        global SCENARIOS
        SCENARIOS += 1
        try:
            days = fn()
            print(f"{name}: days={[str(d) for d in days]}")
            check(expect_fail is None and (expect_days is None or days == expect_days), name)
            return days
        except SystemExit as e:
            print(f"{name}: SystemExit {e}")
            check(expect_fail is not None and expect_fail in str(e), name)
            return None

    plan_scenario("P1 normal Mon", lambda: plan_days(FakeClient(), mon, {fri}), [mon])
    plan_scenario("P2 gap1 late Tue", lambda: plan_days(FakeClient(), tue, {fri}), [mon, tue])
    gap15 = plan_scenario("P3 gap15 boundary", lambda: plan_days(FakeClient(), mon2, {D(2026, 11, 23)}))
    check(gap15 is not None and len(gap15) == 15, "P3 exactly 15 days")
    plan_scenario("P4 gap16 over limit", lambda: plan_days(FakeClient(), mon2, {D(2026, 11, 20)}),
                  expect_fail="LOUD_FAIL_GAP")
    plan_scenario("P5 Fri late to Sat", lambda: plan_days(FakeClient(), sat, {thu}), [fri2])
    plan_scenario("P6 weekend no gap SKIP", lambda: plan_days(FakeClient(), sat, {fri2}), [])
    plan_scenario("P7 holiday no gap SKIP", lambda: plan_days(FakeClient(), D(2026, 12, 28), {D(2026, 12, 23)}), [])
    plan_scenario("P8 pre-holiday late into holiday",
                  lambda: plan_days(FakeClient(), D(2026, 12, 28), {D(2026, 12, 22)}), [D(2026, 12, 23)])
    plan_scenario("P9 calendar fail", lambda: plan_days(FakeClient(fail=True), mon, {fri}),
                  expect_fail="LOUD_FAIL_CALENDAR")

    def asset_scenario(name, rc, err, on_gh, data_dir, expect=None, expect_fail=None):
        global SCENARIOS
        SCENARIOS += 1
        gh_state.update(rc=rc, err=err)
        ns["ON_GH"], ns["DATA"] = on_gh, data_dir
        try:
            have = asset_dates(mon)
            print(f"{name}: have={sorted(str(d) for d in have)}")
            check(expect_fail is None and have == expect, name)
        except SystemExit as e:
            print(f"{name}: SystemExit {e}")
            check(expect_fail is not None and expect_fail in str(e), name)

    asset_scenario("A1 gh download 403 stop", 1, "HTTP 403 rate limit", True, "/nonexistent-1238",
                   expect_fail="RATE_LIMIT_STOP")
    asset_scenario("A2 gh download 429 stop", 1, "HTTP 429 too many", True, "/nonexistent-1238",
                   expect_fail="RATE_LIMIT_STOP")
    asset_scenario("A3 asset missing all 3 months", 1, "not found", True, "/nonexistent-1238",
                   expect_fail="LOUD_FAIL_ASSET_MISSING")
    with tempfile.TemporaryDirectory() as td:
        pathlib.Path(td, "auc_202612.parquet").write_bytes(b"stub")  # read_parquet stubbed above
        asset_scenario("A4 asset read ok", 0, "", True, td, expect={fri, mon})

    # ---- (3) 尾段镜像模拟（与 patched __main__ 校验顺序/语义等价，真 DataFrame）----
    print("\n== TAIL MIRROR SIMULATION (pre-publish validation, merged empty guard)")

    def tail(days, a, s, want_series, today):
        """返回 (exit_code, tag, published_auc_dates, published_series_dates)。"""
        try:
            if "err" in a and a.err.dropna().astype(str).str.contains("403|429").any():
                raise SystemExit("RATE_LIMIT_STOP")
            valid = set(a.loc[a.auc_price.notna(), "date"]) if "auc_price" in a else set()
            missing = [x for x in days if x.isoformat() not in valid]
            missing_hist = [x for x in missing if x != today]
            if missing_hist:
                raise SystemExit("LOUD_FAIL_EMPTY hist")
            if a.empty and s.empty:
                raise SystemExit("LOUD_FAIL_EMPTY no auction rows")
            s_days = set(s["date"]) if not s.empty else set()
            missing_series = [x for x in days if want_series and x >= D(2025, 7, 22)
                              and x.isoformat() not in s_days]
            if missing_series:
                raise SystemExit("LOUD_FAIL_SERIES")
            a_pub = a[a.auc_price.notna()] if "auc_price" in a else a.iloc[0:0]
            tag = "WARN_TODAY_FORMAL_PENDING" if missing else "OK"
            if a_pub.empty:
                tag = "WARN_TODAY_FORMAL_PENDING series-only"
            return 0, tag, sorted(set(a_pub["date"])) if not a_pub.empty else [], sorted(s_days)
        except SystemExit as e:
            return 1, str(e), [], []  # 发布前失败：整批不落盘

    def df_a(rows):
        return pd.DataFrame(rows, columns=["date", "code", "auc_price", "err"])

    def df_s(days_list):
        return pd.DataFrame([(d.isoformat(), "600000", "09:25", 10.0, 100, 0, 0) for d in days_list],
                            columns=["date", "code", "time", "price", "matched_vol", "unmatched_vol", "unmatched_dir"])

    empty_a, empty_s = pd.DataFrame(), df_s([])

    def tail_scenario(name, intended_auc, runs):
        """runs=[(days,a,s,want_series,today)...]；断言静默丢=0（响亮失败或 pending 后补齐不算静默）。"""
        global SCENARIOS, SILENT
        SCENARIOS += 1
        codes, tags, pub_auc, pub_s = [], [], [], []
        for days, a, s, ws, today in runs:
            code, tag, pa, ps = tail(days, a, s, ws, today)
            codes.append(code); tags.append(tag); pub_auc += pa; pub_s += ps
        lost = [d.isoformat() for d in intended_auc if d.isoformat() not in pub_auc]
        loud = any(c != 0 for c in codes)
        silent = [] if loud else lost
        SILENT += len(silent)
        print(f"{name}: exits={codes} tags={tags} pub_auc={pub_auc} pub_series={pub_s} "
              f"lost={lost} silent_lost={len(silent)}")
        check(len(silent) == 0, f"{name} silent_lost=0")
        return codes, tags, pub_auc, pub_s

    ok_mon = df_a([(mon.isoformat(), "600000", 10.0, None)])
    # S1 正常日
    c, t, pa, ps = tail_scenario("S1 normal", [mon], [([mon], ok_mon, df_s([mon]), True, mon)])
    check(c == [0] and t == ["OK"] and pa == [mon.isoformat()], "S1 ok")
    # S2 当日 pending：a 空、series 有 -> 警告 series-only 落盘，auc 不记当日；16:30 档重抓补齐（T14 复测）
    c, t, pa, ps = tail_scenario("S2 today pending a-empty then refill", [mon],
                                 [([mon], empty_a, df_s([mon]), True, mon),
                                  ([mon], ok_mon, df_s([mon]), True, mon)])
    check(c == [0, 0] and "series-only" in t[0] and pa == [mon.isoformat()], "S2 refill")
    # S3 当日 pending 但 a 全是 err 行（带 date）：err 行不落盘，max_date 不越过当日；下档补齐
    err_mon = df_a([(mon.isoformat(), "600000", None, "timeout"), (mon.isoformat(), "000001", None, "timeout")])
    c, t, pa, ps = tail_scenario("S3 today pending err-only rows then refill", [mon],
                                 [([mon], err_mon, df_s([mon]), True, mon),
                                  ([mon], ok_mon, df_s([mon]), True, mon)])
    check(c == [0, 0] and "series-only" in t[0] and pa == [mon.isoformat()], "S3 err rows not published")
    # S4 缺口批：历史日有效 + 当日 pending err -> 警告，历史落盘、当日不记，下档只补当日
    batch = df_a([(fri.isoformat(), "600000", 9.0, None), (mon.isoformat(), "600000", None, "timeout")])
    c, t, pa, ps = tail_scenario("S4 gap batch hist ok + today pending", [fri, mon],
                                 [([fri, mon], batch, df_s([fri, mon]), True, mon),
                                  ([mon], ok_mon, df_s([mon]), True, mon)])
    check(c == [0, 0] and t[0] == "WARN_TODAY_FORMAL_PENDING" and pa == [fri.isoformat(), mon.isoformat()], "S4 partial warn")
    # S5 全空（a、s 皆空，当日）-> 合并守卫响亮失败
    c, t, pa, ps = tail_scenario("S5 both empty today", [mon], [([mon], empty_a, empty_s, True, mon)])
    check(c == [1] and "LOUD_FAIL_EMPTY no auction rows" in t[0] and pa == [] and ps == [], "S5 loud empty")
    # S6 a 有效、series 整日空（应有）-> LOUD_FAIL_SERIES 不发布
    c, t, pa, ps = tail_scenario("S6 series empty but expected", [mon], [([mon], ok_mon, empty_s, True, mon)])
    check(c == [1] and t == ["LOUD_FAIL_SERIES"] and pa == [], "S6 loud series")
    # S7 SERIES=0：series 空合法
    c, t, pa, ps = tail_scenario("S7 SERIES=0 series empty ok", [mon], [([mon], ok_mon, empty_s, False, mon)])
    check(c == [0] and t == ["OK"], "S7 series off ok")
    # S8 2025-07-22 前历史日 series 本就不存在 -> 不拦截
    old = D(2025, 7, 21)
    c, t, pa, ps = tail_scenario("S8 pre-2025-07-22 no series ok", [old],
                                 [([old], df_a([(old.isoformat(), "600000", 8.0, None)]), empty_s, True, mon)])
    check(c == [0] and t == ["OK"], "S8 pre-cutoff ok")
    # S9 历史缺口日 a 空、series 有 -> 历史空响亮失败，series 也不落盘（max_date 不越缺口）
    c, t, pa, ps = tail_scenario("S9 hist day empty, series present", [mon, tue],
                                 [([mon, tue], df_a([(tue.isoformat(), "600000", 10.0, None)]),
                                   df_s([mon, tue]), True, tue)])
    check(c == [1] and "LOUD_FAIL_EMPTY hist" in t[0] and pa == [] and ps == [], "S9 loud hist no-publish")
    # S10/S11 err 列 403/429 -> RATE_LIMIT_STOP 发布前停
    for code_http in (403, 429):
        bad = df_a([(mon.isoformat(), "600000", None, f"HTTP {code_http}")])
        c, t, pa, ps = tail_scenario(f"S{10 if code_http == 403 else 11} source err {code_http} stop",
                                     [mon], [([mon], bad, df_s([mon]), True, mon)])
        check(c == [1] and t == ["RATE_LIMIT_STOP"] and pa == [], f"S{code_http} stop")
    # S12 缺口批 series 缺历史日 -> LOUD_FAIL_SERIES 整批不发布
    both_ok = df_a([(fri.isoformat(), "600000", 9.0, None), (mon.isoformat(), "600000", 10.0, None)])
    c, t, pa, ps = tail_scenario("S12 batch series missing hist day", [fri, mon],
                                 [([fri, mon], both_ok, df_s([mon]), True, mon)])
    check(c == [1] and t == ["LOUD_FAIL_SERIES"] and pa == [], "S12 loud series hist")

    print(f"\nSCENARIOS={SCENARIOS} CHECKS={CHECKS} FAILS={FAILS} silent_lost_total={SILENT} trials=0")
    print("DONE no push, no dispatch, no workflow modified, no network")
    raise SystemExit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
