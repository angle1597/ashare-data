#!/usr/bin/env python3
"""5676: 632 E01 baseline revision list (5666 local 16643 -> 5671 online 16389).

List-only: no dispatch, no backfill, no source-table write, no network.
Constants copied verbatim from 5666/5671/5661 report.md+output.txt
(pulled via PAT helper 2026-12-17). Acceptance logic is dry-run on
synthetic key sets at real scale; synthetic keys are NOT real art_codes.
"""
import hashlib

# ---- old baseline: 5666 local copy (5666_report.md / 5666_output.txt) ----
OLD = dict(rows=16643, bytes=532819,
           file_sha256="96661292dd4141d62c5e00611e55503846c337d690b170933bb3212569aa873f",
           keyset_sha256="dc9c5ca6c5e7f6f73ac0bc590919938b45ceab83673fb803cb9208028936799a",
           rowcontent_sha256="3138da3ece23a4d77d9328d6b94ca4d30675f1d00aaedd50ac33d9b400e7c3aa",
           em=8340, cninfo=8303, uniq_code=1939, notice_max="2026-12-17")
# ---- new baseline: 5671 online Release asset (5671_report.md / output.txt) ----
NEW = dict(rows=16389, bytes=524200,
           file_sha256="350fe047a8dde96f839a2c423ee34d73205cd516cad5bd5e24b3bd127906e143",
           keyset_sha256="1571a50af478734a3d40ed21eefbc3256b94df881163bfa37676b145ab4b8bb5",
           rowcontent_sha256="7997efe399b674616b5bf7b6001f2712cbdd0b81fc53f3190234e4fdd594d5ff",
           em=8210, cninfo=8179, uniq_code=1920, notice_max="2026-12-16",
           updated_at="2026-12-16T04:58:07Z", asset_id=888739684)
LOCAL_ONLY = 254
LOCAL_ONLY_BY_NOTICE = {"2026-12-15": 1, "2026-12-16": 3, "2026-12-17": 250}
LOCAL_ONLY_BY_SOURCE = {"em": 130, "cninfo": 124}
# daily totals 12-01..12-17: (local, online) from 5671_output.txt DAY lines
DAILY = {
    "2026-12-01": (0, 0), "2026-12-02": (0, 0), "2026-12-03": (0, 0),
    "2026-12-04": (0, 0), "2026-12-05": (0, 0), "2026-12-06": (0, 0),
    "2026-12-07": (106, 106), "2026-12-08": (1996, 1996),
    "2026-12-09": (2032, 2032), "2026-12-10": (2074, 2074),
    "2026-12-11": (1756, 1756), "2026-12-12": (2965, 2965),
    "2026-12-13": (1, 1), "2026-12-14": (189, 189),
    "2026-12-15": (3319, 3318), "2026-12-16": (1955, 1952),
    "2026-12-17": (250, 0),
}

# ---- revision table: (id, item, old, new, acceptance_change, rollback_change) ----
REVISIONS = [
 ("R01", "E01-1 快照对象/留档",
  "本地.crawl-tmp副本16643行/532819B为对账参照,线上未核实",
  "Release ann线上ann_202612.parquet 16389行/524200B/digest350fe047..e143为基准件;5671快照仅时点记录,dispatch前须重下重算(时效)",
  "无dispatch前线上快照不dispatch(不变);快照身份以线上digest为准,本地副本不得冒充",
  "回滚源=dispatch前线上快照件,非本地16643副本"),
 ("R02", "E01-2 快照重算期望值",
  "期望16643行/keyset dc9c5ca6..6799a/rowcontent 3138da3e..c3aa/uniq_code1939/em8340+cninfo8303",
  "期望16389行/keyset 1571a50a..b8bb5/rowcontent 7997efe3..d5ff/uniq_code1920/em8210+cninfo8179(全hash见NEW常量)",
  "重算hash与记录期望逐字不等即拒绝该快照为基准(见干跑H组);算法不变(排序art_code|code LF连接)",
  "回滚复验期望同步换线上三hash"),
 ("R03", "E01-3 与基准对账(核心)",
  "与本地16643/逐日表/dc9c5ca6对账,不一致以线上为准(当时线上未核实)",
  "不一致已实证:线上为本地真子集(交集16389/本地独有254/线上独有0),基准直接定版线上16389,不再以16643对账;254键成因未核实",
  "验收不再要求新总数>=16643;本地独有254键缺席不判丢失",
  "回滚目标行数16389而非16643"),
 ("R04", "E01-4 只读留档/放行",
  "快照只读留档+可打开后才允许dispatch",
  "同左,且留档件须为线上下载件并记updated_at/asset_id;5671时点件过期须重下",
  "放行判据不变,对象换线上件",
  "留档件即唯一回滚源(不变)"),
 ("R05", "E01-5+E09 11月资产(连带)",
  "留档线上ann_202611行数/hash防跨月改写(线上现状未核实)",
  "线上无ann_202611(Release资产共1个):无对象可下;回填后出现ann_202611=em溢出新建(非覆盖),行数必远小于本地11月15914,停下核对",
  "E09判读由'出现相邻月停下核对'细化为'出现即溢出新建、停下核对';本地11月raw不受线上影响",
  "无11月线上快照可回滚;新建资产处置未核实,须另行批准,不得假定可删"),
 ("R06", "E01-6 dispatch inputs记录",
  "start=2026-12-01/end=2026-12-07/date=''/force='0',无并发",
  "inputs不变;记录中增记基准行数16389+keyset1571a50a..全hash供回滚定位",
  "无判据变化",
  "回滚定位锚增基准hash"),
 ("R07", "E06 总行数/旧键集(5661)",
  "总行数>=16643且旧键集(16643键,dc9c5ca6)为新键集子集,重复=0",
  "总行数>=16389且旧键集=线上16389键(1571a50a..b8bb5)为新键集子集,重复=0;回填窗12-01~07不带回12-15~17的254键,其补回依赖日常窗",
  "子集判据对象换线上键集:254键缺席PASS,任一线上键丢失FAIL(干跑K组)",
  "回滚后键集须全等线上16389键"),
 ("R08", "E08 逐日对照(5661/5666逐日表)",
  "12-08~17逐日与本地表一致(12-15=3319/12-16=1955/12-17=250)",
  "改线上逐日表:12-15=3318/12-16=1952/12-17=0,其余同旧表;12-17回填后仍0不算减少;日常窗同期publish致增须按日志对账(E11避并发)",
  "减少=不过(不变),但对照表换线上;增须逐条对账(不变)",
  "回滚复验逐日表换线上表"),
 ("R09", "E10-1 upsert行数闸(5666)/E10(5661)",
  "日志N>=16643才继续,N<16643疑clobber立停",
  "N>=16389(dispatch前线上基准,时点值)才继续,N<16389立停;16389<=N<16643不判clobber",
  "闸下限16643->16389(干跑G组:N=16388拒/16389过/16489过)",
  "触发回滚阈值同步下移254"),
 ("R10", "E10-2 停步条件",
  "N<基准或E06非子集或E08逐日减少即停后续步骤",
  "同左,三判据基准全换线上(R07/R08/R09);254键缺席不触发停步",
  "停步逻辑不变,基准换线上",
  "停步后回滚目标为线上快照"),
 ("R11", "RB-1 回滚源/动作",
  "E01快照件同名upload --clobber回Release ann(唯一源,须批准)",
  "同左,快照件明确为dispatch前线上16389件;本地16643副本禁止作回滚源(会把未publish的254键推上线上,成因未核实)",
  "回滚前核快照keyset=1571a50a..(或dispatch前重算值),不符拒绝",
  "目标=恢复线上16389状态"),
 ("R12", "RB-2 回滚复验",
  "重下载与E01快照行数/逐日/keyset/rowcontent全等",
  "期望值定版:16389行/线上逐日表/keyset1571a50a..b8bb5/rowcontent7997efe3..d5ff/file350fe047..e143;交集字段差(display_time抖动6137行/type差9行)说明不得拿本地hash当期望",
  "全等判据不变,期望换线上三hash",
  "复验不过不算恢复成功(不变)"),
 ("R13", "RB-3 11月回滚",
  "用E01-5的11月快照恢复,无快照则不可证",
  "线上本无11月资产,无快照可恢复;若回填新建ann_202611,处置(保留/删除)未核实,另行批准",
  "E09触发即停,不自动处置新建资产",
  "11月回滚目标不存在,不得以本地15914行冒充线上恢复"),
 ("R14", "5666引用锚 S06/R03/R04",
  "S06键集锚=16643键dc9c5ca6;R03日志锚N<16643;R04本地!=线上未核实",
  "S06锚换16389键1571a50a..;R03锚N<16389;R04已实证不一致(真子集),本地副本仅作差异参照",
  "三锚同步换线上,防旧数残留误判",
  "回滚锚同R11/R12"),
 ("R15", "未改项复核 E02-E05/E07/E11/E12/RB-4/RB-5",
  "日志fail:/双源/量级/schema10列/无并发/只验收raw/HOLD/回滚后不直接重试",
  "不涉及16643基准,原文保留;E04的12-07>=106与线上106一致不变",
  "无变化(已逐项核对无旧基准引用)",
  "RB-4/RB-5不变:只恢复raw,632 HOLD 0/30,查明fetch失败再重跑"),
]

def keyset_hash(keys):
    return hashlib.sha256("\n".join(sorted(keys)).encode()).hexdigest()

def check_e06(new_keys, baseline_keys):
    missing = baseline_keys - new_keys
    return (len(missing) == 0, len(missing))

def check_e10(n, baseline_rows):
    return n >= baseline_rows

def check_e08(post_daily, baseline_daily):
    dec = [d for d in baseline_daily if post_daily.get(d, 0) < baseline_daily[d]]
    inc = [d for d in baseline_daily if post_daily.get(d, 0) > baseline_daily[d]]
    return (len(dec) == 0, dec, inc)

def check_snapshot(computed_hash, recorded_hash):
    return computed_hash == recorded_hash

def main():
    print("== constants arithmetic (5666 old vs 5671 new) ==")
    assert OLD["rows"] - LOCAL_ONLY == NEW["rows"] == 16389
    assert sum(v[0] for v in DAILY.values()) == OLD["rows"]
    assert sum(v[1] for v in DAILY.values()) == NEW["rows"]
    assert OLD["em"] + OLD["cninfo"] == OLD["rows"]
    assert NEW["em"] + NEW["cninfo"] == NEW["rows"]
    assert sum(LOCAL_ONLY_BY_NOTICE.values()) == LOCAL_ONLY
    assert sum(LOCAL_ONLY_BY_SOURCE.values()) == LOCAL_ONLY
    diff_days = [d for d, (l, o) in DAILY.items() if l != o]
    print(f"old_rows={OLD['rows']} local_only={LOCAL_ONLY} new_rows={NEW['rows']} "
          f"daily_sums=({sum(v[0] for v in DAILY.values())},{sum(v[1] for v in DAILY.values())}) "
          f"diff_days={diff_days}")
    print(f"old_keyset={OLD['keyset_sha256']}")
    print(f"new_keyset={NEW['keyset_sha256']}")
    print(f"new_file={NEW['file_sha256']} new_rowcontent={NEW['rowcontent_sha256']}")
    print("local_only_cause=未核实 (5671: 与本地更新一轮未publish相容,逐行成因未证)")

    print("== revision table (list only, NOT executed) ==")
    for rid, item, old, new, acc, rb in REVISIONS:
        print(f"{rid} | {item} | OLD: {old} | NEW: {new} | ACCEPT: {acc} | ROLLBACK: {rb}")
    print(f"revision_items={len(REVISIONS)}")

    print("== synthetic dry-run (real scale, synthetic keys) ==")
    online = {f"SYN{i:05d}|600000" for i in range(NEW["rows"])}
    local_extra = {f"LOC{i:05d}|600000" for i in range(LOCAL_ONLY)}
    local = online | local_extra
    backfill = {f"BKF{i:05d}|600000" for i in range(100)}  # synthetic +100
    cases = []
    def case(cid, desc, got, want):
        ok = got == want
        cases.append(ok)
        print(f"{cid} {'OK' if ok else 'FAIL'} {desc}: got={got} want={want}")

    # K: E06 subset — 254 local-only keys must not false-report as online loss
    case("K01", "new=online16389,baseline=online E06", check_e06(online, online), (True, 0))
    case("K02", "new=online16389,baseline=OLD local16643 E06(旧判据误报演示)",
         check_e06(online, local), (False, 254))
    case("K03", "new=online+backfill100=16489,baseline=online E06",
         check_e06(online | backfill, online), (True, 0))
    case("K04", "new=online-1key,baseline=online E06真丢失须拒",
         check_e06(online - {sorted(online)[0]}, online), (False, 1))
    case("K05", "new=local16643,baseline=online E06(超集亦过,行数另闸)",
         check_e06(local, online), (True, 0))
    # G: E10 row gate
    case("G01", "N=16388 baseline16389", check_e10(16388, NEW["rows"]), False)
    case("G02", "N=16389 baseline16389", check_e10(16389, NEW["rows"]), True)
    case("G03", "N=16489(回填后<16643) baseline16389不误判clobber",
         check_e10(16489, NEW["rows"]), True)
    case("G04", "N=16489 baselineOLD16643(旧闸误判演示)", check_e10(16489, OLD["rows"]), False)
    case("G05", "N=100(下载失败只写新行) baseline16389须拒", check_e10(100, NEW["rows"]), False)
    # D: E08 daily vs online table
    online_daily = {d: o for d, (l, o) in DAILY.items() if d >= "2026-12-08"}
    post = dict(online_daily)  # 12-17 stays 0
    case("D01", "post=online逐日(12-17=0) E08", check_e08(post, online_daily), (True, [], []))
    post2 = dict(online_daily); post2["2026-12-15"] -= 1
    case("D02", "12-15减少1 E08须拒", check_e08(post2, online_daily)[0], False)
    post3 = dict(online_daily); post3["2026-12-17"] = 250
    ok3, dec3, inc3 = check_e08(post3, online_daily)
    case("D03", "12-17增至250(日常窗publish) E08过但须对账", (ok3, inc3), (True, ["2026-12-17"]))
    local_daily = {d: l for d, (l, o) in DAILY.items() if d >= "2026-12-08"}
    case("D04", "post=online逐日 vs OLD本地表 E08(旧表误报演示)",
         check_e08(post, local_daily)[0], False)
    # H: hash gate — mismatch refuses snapshot/rollback target
    syn_hash = keyset_hash(online)
    case("H01", "合成快照hash与记录一致 ACCEPT", check_snapshot(syn_hash, syn_hash), True)
    case("H02", "合成快照被篡改1键 hash不符 REJECT",
         check_snapshot(keyset_hash(online | {"TAMPER|600000"}), syn_hash), False)
    case("H03", "本地旧keyset dc9c..冒充线上基准 REJECT",
         check_snapshot(OLD["keyset_sha256"], NEW["keyset_sha256"]), False)
    case("H04", "本地旧file 9666..冒充回滚源 REJECT",
         check_snapshot(OLD["file_sha256"], NEW["file_sha256"]), False)
    case("H05", "线上keyset1571a50a..与记录全hash一致 ACCEPT",
         check_snapshot(NEW["keyset_sha256"],
                        "1571a50af478734a3d40ed21eefbc3256b94df881163bfa37676b145ab4b8bb5"), True)
    # N: E01-5/E09 November asset
    online_assets = ["ann_202612.parquet"]  # 5671 O01/O02
    case("N01", "线上无ann_202611 E01-5无对象", "ann_202611.parquet" in online_assets, False)
    case("N02", "回填后出现ann_202611须停(E09溢出新建)",
         "ann_202611.parquet" in online_assets + ["ann_202611.parquet"], True)

    print(f"FUNNEL revisions={len(REVISIONS)} cases={len(cases)} passed={sum(cases)}/{len(cases)}")
    assert all(cases)
    print("executed=False dispatch=False backfill=False source_write=False")
    print("paper=0/30 HOLD=maintained formal_pass=0")

if __name__ == "__main__":
    main()
