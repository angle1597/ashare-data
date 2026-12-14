#!/usr/bin/env python3
"""2607 申万累计覆盖汇总: 合并2565/2582/2590/2595/2599, 按代码去重取最终状态.
诊断非回测. 内嵌汇总数字源各批 results.json/TODO结论; 本地各批文件存在时另做代码级合并交叉核对.
2565/2582 本地无目录, 由 PAT 从仓库拉至 inputs/2565_results.json, inputs/2582_results.json (2026-12-14, status200).
2590=2565+2582失败159只重试; 2599=2595失败144只重试; 重试不新增尝试数.
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.expanduser("~/workspace")

# 内嵌汇总 (源: 各批 results.json, 与 TODO 结论逐项 assert)
B = {
 # batch: attempted, http200, with_sw, empty, other, failed(=断连)
 "2565_pilot200": dict(attempted=200, http200=159, with_sw=129, empty=18, other=12, failed=41),
 "2582_batch2_500": dict(attempted=500, http200=382, with_sw=323, empty=32, other=27, failed=118),
 "2590_retry159": dict(attempted=159, http200=119, with_sw=108, empty=5, other=6, failed=40),
 "2595_batch3_500": dict(attempted=500, http200=356, with_sw=276, empty=44, other=36, failed=144),
 "2599_retry144": dict(attempted=144, http200=102, with_sw=87, empty=8, other=7, failed=42),
}
# 更新后分段 (源 2590 updated700 / 2599 updated_batch3_500)
SEG700 = dict(attempted=700, http200=660, with_sw=560, still_disconnected=40, empty=55, other=45,
              active_attempted=644, active_http200=606, active_with=560)
SEG500 = dict(attempted=500, http200=458, with_sw=363, still_disconnected=42, empty=52, other=43,
              active_attempted=448, active_http200=406, active_with=363)
PANEL, DONE600 = 3446, 600  # done600 不在五批内, 其覆盖未核实 (各批 frame 口径)

def wilson(k, n):
    z = 1.959963984540054; p = k / n; d = 1 + z * z / n
    c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round((c - h) / d, 4), round((c + h) / d, 4)]

def rate(k, n):
    return dict(k=k, n=n, rate=round(k / n, 4), wilson95=wilson(k, n),
                need_for_90pct=max(0, math.ceil(0.9 * n) - k), pp_gap_to_90=round(90 - 100 * k / n, 2))

# --- assert 与各批 TODO 结论一致 ---
assert B["2565_pilot200"]["failed"] + B["2582_batch2_500"]["failed"] == 159 == B["2590_retry159"]["attempted"]
assert B["2595_batch3_500"]["failed"] == 144 == B["2599_retry144"]["attempted"]
for v in B.values():
    assert v["http200"] + v["failed"] == v["attempted"]
    assert v["with_sw"] + v["empty"] + v["other"] == v["http200"]
# 700段: 2565+2582 基础 + 2590 重试救回 (断连159->40)
assert SEG700["with_sw"] == 129 + 323 + 108 == 560
assert SEG700["http200"] == 159 + 382 + 119 == 660
assert SEG700["empty"] == 18 + 32 + 5 and SEG700["other"] == 12 + 27 + 6
assert SEG700["with_sw"] + SEG700["empty"] + SEG700["other"] + SEG700["still_disconnected"] == 700
# 500段: 2595 基础 + 2599 重试救回 (断连144->42)
assert SEG500["with_sw"] == 276 + 87 == 363
assert SEG500["http200"] == 356 + 102 == 458
assert SEG500["empty"] == 44 + 8 and SEG500["other"] == 36 + 7
assert SEG500["with_sw"] + SEG500["empty"] + SEG500["other"] + SEG500["still_disconnected"] == 500

# --- 代码级合并交叉核对 (本地文件齐全时; 缺失则标注未核实, 不编) ---
code_check = "未核实 (本地各批文件不全, 仅内嵌汇总)"
paths = dict(j65=os.path.join(HERE, "inputs/2565_results.json"),
             j82=os.path.join(HERE, "inputs/2582_results.json"),
             j90=os.path.join(WS, "helper2590/results.json"),
             j95=os.path.join(WS, "helper2595/results.json"),
             j99=os.path.join(WS, "helper2599/results.json"))
if all(os.path.exists(p) for p in paths.values()):
    j = {k: json.load(open(p)) for k, p in paths.items()}
    s65, s82, s95 = (set(j[k]["frame"]["sample_codes"]) for k in ("j65", "j82", "j95"))
    assert (len(s65), len(s82), len(s95)) == (200, 500, 500)
    assert not (s65 & s82) and not (s65 & s95) and not (s82 & s95)  # 三基础批两两零重叠
    assert set(j["j90"]["frame"]["codes"]) == set(j["j65"]["fetch"]["fail_codes"]) | set(j["j82"]["fetch"]["fail_codes"])
    assert set(j["j99"]["frame"]["codes"]) == set(j["j95"]["fetch"]["fail_codes"])
    def final(bases, retry):
        st = {}
        for b in bases:
            fails, empty, nosw = set(b["fetch"]["fail_codes"]), set(b["coverage"]["empty_codes"]), set(b["coverage"]["no_sw_codes"])
            for c in b["frame"]["sample_codes"]:
                st[c] = "still_disconnected" if c in fails else "empty" if c in empty else "other" if c in nosw else "with_sw"
        fails = set(retry["fetch"]["fail_codes"]); empty = set(retry["coverage_retry"]["empty_codes"])
        other = set(retry["coverage_retry"]["other_codes"]); withc = set(retry["coverage_retry"]["with_sw_codes"])
        for c in retry["frame"]["codes"]:
            st[c] = "still_disconnected" if c in fails else "empty" if c in empty else "other" if c in other else "with_sw"
            assert c in fails | empty | other | withc
        return st
    from collections import Counter
    st = {**final([j["j65"], j["j82"]], j["j90"]), **final([j["j95"]], j["j99"])}
    cnt = Counter(st.values())
    assert len(st) == 1200 and cnt == {"with_sw": 923, "empty": 107, "other": 88, "still_disconnected": 82}, cnt
    code_check = "已核实: 三基础批零重叠并集1200只, 代码级最终状态 with_sw=923 empty=107 other=88 still_disconnected=82"

# --- 累计 (去重后; 重试只更新状态不新增尝试) ---
cum = dict(attempted=SEG700["attempted"] + SEG500["attempted"],
           http200=SEG700["http200"] + SEG500["http200"],
           with_sw=SEG700["with_sw"] + SEG500["with_sw"],
           still_disconnected=SEG700["still_disconnected"] + SEG500["still_disconnected"],
           empty=SEG700["empty"] + SEG500["empty"],
           other=SEG700["other"] + SEG500["other"])
cum["gap"] = cum["attempted"] - cum["with_sw"]
assert cum == dict(attempted=1200, http200=1118, with_sw=923, still_disconnected=82, empty=107, other=88, gap=277)
act = dict(active_attempted=SEG700["active_attempted"] + SEG500["active_attempted"],
           active_http200=SEG700["active_http200"] + SEG500["active_http200"],
           active_with=SEG700["active_with"] + SEG500["active_with"])
assert act == dict(active_attempted=1092, active_http200=1012, active_with=923)
act["active_gap"] = act["active_attempted"] - act["active_with"]          # 169
act["active_still_disconnected"] = act["active_attempted"] - act["active_http200"]  # 80
act["active_no_sw_of_http200"] = act["active_http200"] - act["active_with"]         # 89
nonact = dict(attempted=cum["attempted"] - act["active_attempted"],       # 108
              http200=cum["http200"] - act["active_http200"],             # 106
              with_sw=cum["with_sw"] - act["active_with"])                # 0
assert nonact == dict(attempted=108, http200=106, with_sw=0)

cov = dict(with_of_attempted=rate(923, 1200), with_of_http200=rate(923, 1118),
           with_of_active_attempted=rate(923, 1092), with_of_active_http200=rate(923, 1012),
           with_of_nonactive_http200=rate(0, 106), http200_of_attempted=rate(1118, 1200))
remaining = dict(panel=PANEL, attempted_in_5batches=1200, done600_excluded=DONE600,
                 not_in_5batches=PANEL - 1200,                    # 2246 (含 done600)
                 arithmetic_untouched=PANEL - DONE600 - 1200,    # 1646
                 task_caliber=1846,                              # 承2595/2599: 2346-500
                 note="1846为任务口径(=算术未触及1646+试点200重复计数, 承2599); 3446-1200=2246含done600, done600覆盖未核实")
assert remaining["not_in_5batches"] == 2246 and remaining["arithmetic_untouched"] == 1646
assert remaining["task_caliber"] - remaining["arithmetic_untouched"] == 200

res = dict(batches=B, seg700=SEG700, seg500=SEG500, cumulative=cum, active=act, nonactive=nonact,
           coverage=cov, remaining=remaining, code_level_check=code_check,
           gap_shares={k: round(cum[k] / cum["gap"], 4) for k in ("still_disconnected", "empty", "other")},
           formal_pass=0, kind="申万累计覆盖汇总诊断, 非回测", trials="configs=1 backtest=0 params=0")
with open(os.path.join(HERE, "results.json"), "w") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)

lines = [
 f"CODE_CHECK {code_check}",
 f"CUMULATIVE attempted={cum['attempted']} http200={cum['http200']} with_sw={cum['with_sw']} gap={cum['gap']} still_disconnected={cum['still_disconnected']} empty={cum['empty']} other={cum['other']}",
 f"GAP_SHARES still_disconnected={res['gap_shares']['still_disconnected']} empty={res['gap_shares']['empty']} other={res['gap_shares']['other']}",
 f"ACTIVE active_attempted={act['active_attempted']} active_http200={act['active_http200']} active_with={act['active_with']} active_gap={act['active_gap']} active_still_disconnected={act['active_still_disconnected']} active_no_sw_of_http200={act['active_no_sw_of_http200']}",
 f"NONACTIVE attempted={nonact['attempted']} http200={nonact['http200']} with_sw={nonact['with_sw']}",
]
for k, v in cov.items():
    lines.append(f"COV {k} {v['k']}/{v['n']}={v['rate']} wilson95={v['wilson95']} need_for_90pct={v['need_for_90pct']} pp_gap_to_90={v['pp_gap_to_90']}")
lines.append(f"REMAINING panel={PANEL} attempted1200 not_in_5batches={remaining['not_in_5batches']} arithmetic_untouched={remaining['arithmetic_untouched']} task_caliber={remaining['task_caliber']} done600_coverage=未核实")
lines.append("DONE formal_pass=0")
out = "\n".join(lines) + "\n"
open(os.path.join(HERE, "output.txt"), "w").write(out)
print(out, end="")
