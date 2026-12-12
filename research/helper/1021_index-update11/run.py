# 1021 索引增量更新十一: 1007-1016并入00_index, 正式过线复核
# 可复跑: python3 run.py  (读同目录00_index.md, 仓库内则读 ../00_index.md)
import re, pathlib, collections, hashlib
NEW_ROWS = ['| 1007 | 冷门suppressed连续带门开日构成 | 待定 | 未过线 | 2026-12-12 20:50 带内65段-日raw127=pool36(门开18日)+suppressed91(门关47日),门开/门关raw日均2.0000/1.9362同量级,pool集中COOOO三段32/36,只描述无过线（1007_band-gate-open-day-composition）。 |', '| 1008 | 恐慌最差五批d9+d10形成构成 | 待定 | 未过线 | 2026-12-12 20:50 d9+d10合计-0.1930占增量80.10%,rank1+rank2主导58.71%,15票贡献全负最负3票占45.18%,只描述无过线（1008_panic-worst5-d9d10-formation）。 |', '| 1009 | 恐慌价步分位高组dn纠缠构成 | 待定 | 未过线 | 2026-12-12 20:50 高组dn均值244.6系极端尾部构成(前5事件占合计62.62%,剔除后39笔均值103.2与低/中同档),中位仅83.0,原因未核实无过线（1009_panic-pctile-high-dn-composition）。 |', '| 1010 | 三腿2026-08 W4腿队列集中度构成 | 待定 | 未过线 | 2026-12-12 20:50 8-05+8-26两队列+0.2455占W4腿8月正贡献0.8408,逐种子份额双峰中位0.9700,离散主源8-05抽票,只描述无过线（1010_three-leg-2026aug-w4-cohort-concentration）。 |', '| 1011 | 索引增量更新十 | 待定 | 未过线 | 2026-12-12 20:50 1002-1006共5行并入00_index.md旧条目零改动,正式过线复核仍0（1011_index-update10）。 |', '| 1012 | 冷门带内pool集中段构成 | 待定 | 未过线 | 2026-12-12 20:55 COOOO三段15/65段-日拿走带pool32/36(0.8889),rank13占0.5000/rank18含isST占位未核实pool10,只描述无过线（1012_coooo-pool-concentration）。 |', '| 1013 | 恐慌d9+d10最负3票逐日构成 | 待定 | 未过线 | 2026-12-12 20:55 最负3票无共同节奏(sh605086靠d10/sh600227靠d9/sh603171两日均负),合计-0.0872占45.18%,只描述无过线（1013_panic-worst3-d9d10-daily-vs-mates）。 |', '| 1014 | 恐慌高组dn前5事件构成 | 待定 | 未过线 | 2026-12-12 20:55 dn前5事件net05均值+0.0515高于其余39的+0.0259但由2024-02-05单笔+0.1419撑起,前5仅占高组net05合计0.2120,原因未核实无过线（1014_panic_high_dn_top5_vs_rest39）。 |', '| 1015 | 三腿2026-08 W4腿8-24队列构成 | 待定 | 未过线 | 2026-12-12 20:55 8-24单票13/30种子入选全正正部0.0423,并入后三队列份额双峰差只剩0.0001系分母构成效应,只描述无过线（1015_three-leg-2026aug-w4-0824-cohort-composition）。 |', '| 1016 | DAILY_20261212深夜终版 | 待定 | 未过线 | 2026-12-12 20:55 DAILY_20261212深夜终版已推(打勾998/当日855/997-1011全打勾/正式过线0/卡点13/明日124)（1016_daily-late-final）。 |']
INC = '1021增量(2026-12-12): 1007-1016共10行并入,正式过线计数复核仍为0。'
BEFORE_SHA256 = '06a9ba2b04e1de55ab36d52df238793a41da93122c620308b59fa5d06574d15b'
here = pathlib.Path(__file__).parent
src = here / "00_index.md"
if not src.exists():
    src = here.parent / "00_index.md"
out = src.read_text()
for r in NEW_ROWS:
    assert out.count(r) == 1, r
assert out.count(INC) == 1
# 旧条目零改动: 剔除新增10行与增量注记后须逐字还原并入前索引(哈希比对)
recon = out.replace("\n" + "\n".join(NEW_ROWS) + "\n", "", 1)
assert recon.endswith("\n\n" + INC + "\n")
recon = recon[:-(len(INC) + 3)] + "\n"
assert hashlib.sha256(recon.encode()).hexdigest() == BEFORE_SHA256, "old entries changed"
rows = [int(m.group(1)) for m in re.finditer(r"^\| (\d+) \|", out, re.M)]
assert len(rows) == len(set(rows)), "duplicate row numbers"
status = collections.Counter(); klass = collections.Counter()
for l in out.splitlines():
    if re.match(r"\| \d+ \|", l):
        p = [x.strip() for x in l.strip().strip("|").split("|")]
        if len(p) >= 4:
            klass[p[2]] += 1; status[p[3]] += 1
formal_pass = klass.get("通过", 0)
assert formal_pass == 0
print(f"rows_before={len(rows)-len(NEW_ROWS)} added={len(NEW_ROWS)} rows_after={len(rows)} max={max(rows)} missing={[i for i in range(1007,1017) if i not in rows]}")
print("status_dist=" + str(dict(status)))
print("class_dist=" + str(dict(klass)))
print(f"formal_pass={formal_pass}")
print("old_entries_unchanged=OK")
