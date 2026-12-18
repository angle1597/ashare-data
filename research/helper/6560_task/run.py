#!/usr/bin/env python3
"""6560 aucseries fetch 静默抹历史修复提案 — 合成逻辑自检（不联网、不改真源码）

依据 6540 已核实（直接引用，不编新数字）:
- 设计为追加 upsert 非逐日覆盖；crawl/auction.py:95 upsert aucseries_{ym}.parquet keys=[date,code,time]
- crawl/common.py:57-62 fetch_asset 不查 gh release download 返回码，资产不存在与下载失败不区分，失败返回 None，upsert 只用当日数据，publish --clobber (common.py:75) 抹多日历史不报错
- common.py:83-89 concat + drop_duplicates keep=last
- 资产 aucseries_202612.parquet 1,190,430B 仅 2026-12-17 单日、积累 1/20
本脚本只验证拟议守卫的判定逻辑（合成场景），不触网、不改工作流/源码。
"""

# ---- 拟议守卫判定（提案逻辑的合成实现） ----

def fetch_decision(asset_exists, download_rc, http_status=None):
    """区分不存在 vs 下载失败，fail-closed。
    返回 (action, reason): action in {from_zero, use_old, abort}
    """
    if http_status in (403, 429):
        return ("abort", f"HTTP {http_status} 停手不重试，禁 publish")
    if not asset_exists:
        return ("from_zero", "资产不存在，允许从零积累（首日）")
    # 资产存在：必须下载成功
    if download_rc != 0:
        return ("abort", f"资产存在但下载失败 rc={download_rc}，抛错禁 publish")
    return ("use_old", "资产存在且下载成功，与当日合并追加")


def merge_guard(old_dates, old_rows, merged_dates, merged_rows):
    """历史日期集与行数守卫：合并日期集须 ⊇ 旧日期集、行数不减。"""
    if not set(old_dates).issubset(set(merged_dates)):
        missing = sorted(set(old_dates) - set(merged_dates))
        return (False, f"合并丢失历史日期 {missing}，中止且不 publish")
    if merged_rows < old_rows:
        return (False, f"合并行数倒退 old={old_rows} merged={merged_rows}，中止且不 publish")
    return (True, "日期集与行数守卫通过，允许 publish")


def funnel(old_rows, old_dates, new_rows, new_dates, merged_rows, merged_dates):
    return (f"漏斗 old_rows={old_rows} old_dates={sorted(old_dates)} "
            f"new_rows={new_rows} new_dates={sorted(new_dates)} "
            f"merged_rows={merged_rows} merged_dates={sorted(merged_dates)}")


SCENARIOS = [
    # (名称, fetch参数, merge参数或None, 期望)
    ("资产不存在首日", dict(asset_exists=False, download_rc=None), None, "from_zero"),
    ("存在下载成功追加", dict(asset_exists=True, download_rc=0),
     (["2026-12-17"], 100, ["2026-12-17", "2026-12-18"], 200), "use_old+guard_pass"),
    ("存在下载失败中止历史不变", dict(asset_exists=True, download_rc=1), None, "abort"),
    ("合并行数倒退中止", dict(asset_exists=True, download_rc=0),
     (["2026-12-16", "2026-12-17"], 200, ["2026-12-17"], 100), "guard_fail"),
    ("403停手不重试", dict(asset_exists=True, download_rc=1, http_status=403), None, "abort"),
    ("429停手不重试", dict(asset_exists=True, download_rc=1, http_status=429), None, "abort"),
]

REQUIRED = ["资产不存在首日", "存在下载成功追加", "存在下载失败中止历史不变",
            "合并行数倒退中止", "403停手不重试", "429停手不重试"]


def main():
    print("6560 aucseries fetch 静默抹历史修复提案要点")
    print("机制: 96项积累依赖逐日追加 upsert; fetch 下载失败静默可抹多日历史 (6540)")
    print("现状: common.py:57-62 fetch_asset 不查返回码, 不存在/失败不区分, 失败返回 None;")
    print("      publish --clobber (common.py:75) 抹多日历史不报错; 资产仅 2026-12-17 单日 1/20")
    print("修复1: 查返回码/先查资产存在性, 存在但下载失败抛错禁 publish, 不存在才从零")
    print("修复2: 发布前断言合并日期集 ⊇ 旧日期集、行数不减, 断言失败中止且不 publish")
    print("修复3: 打印漏斗 旧/新/合并 行数与日期")
    print("修复4(可选): 发布后回读校验 / 按日 dated 备份")
    print("授权: 改工作流/源码须另行授权, 本项只提案不改真源码")
    print()
    print("验收合成场景自检:")
    names = []
    ok_all = True
    for name, fkw, margs, expect in SCENARIOS:
        names.append(name)
        action, reason = fetch_decision(**fkw)
        if expect == "from_zero":
            ok = action == "from_zero"
            detail = f"action={action} {reason}"
        elif expect == "abort":
            ok = action == "abort"
            detail = f"action={action} {reason}"
        elif expect == "use_old+guard_pass":
            passed, greason = merge_guard(*margs)
            ok = action == "use_old" and passed
            detail = f"action={action} guard={passed} {greason}; " + funnel(
                margs[1], margs[0], 100, ["2026-12-18"], margs[3], margs[2])
        elif expect == "guard_fail":
            passed, greason = merge_guard(*margs)
            ok = action == "use_old" and not passed
            detail = f"action={action} guard={passed} {greason}"
        else:
            ok = False
            detail = "未知期望"
        ok_all &= ok
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    missing = [r for r in REQUIRED if r not in names]
    print(f"场景齐全: required={len(REQUIRED)} present={len(names)} missing={missing}")
    assert not missing, f"缺场景 {missing}"
    assert ok_all, "合成场景判定失败"
    print("SELF-CHECK PASS: 守卫判定逻辑合成验证通过 (未联网, 未改真源码)")
    print("formal_pass=0 (非交易项, 只提案)")


if __name__ == "__main__":
    main()
