#!/usr/bin/env python3
"""5681: 5676改版后 E01-E12 全表旧16643基准残留扫描 + 判据自洽机检。
只读: 不dispatch/不回填/不改源清单/不联网。源文件SHA前后打印比对。
分类口径(逐处, 窗口+-45字, 顺序判定):
  OLD_COL   改版表「旧基准」列 / output的 OLD: 段 —— 历史对照, 非现行判据
  NEGATED   否定/禁止/防残留语境(不再要求/禁止/不得/不判/冒充/不涉及/防旧数/->新值过渡叙述)
  HIST      历史叙述/误报演示(旧基准/旧判据/旧闸/本地独有/涉及..改版/演示)
  RESIDUAL  以上皆非且旧token出现在现行判据位置 —— 真残留, 须为0
"""
import hashlib, re
from pathlib import Path

HOME = Path.home()
SRC = {
    "5676_report": HOME/"workspace/goals/goal-4/hidden_files/helper-0717-1217/5676_task/report.md",
    "5676_output": HOME/"workspace/goals/goal-4/hidden_files/helper-0717-1217/5676_task/output.txt",
    "5661_report": HOME/"workspace/5661_task/report.md",
    "5666_report": HOME/"workspace/5666_task/report.md",
    "5671_report": HOME/"workspace/5671_task/report.md",
}
OLD_TOKENS = ["16,643", "16643",
              "dc9c5ca6c5e7f6f73ac0bc590919938b45ceab83673fb803cb9208028936799a",
              "3138da3ece23a4d77d9328d6b94ca4d30675f1d00aaedd50ac33d9b400e7c3aa",
              "96661292dd4141d62c5e00611e55503846c337d690b170933bb3212569aa873f",
              "dc9c5ca6", "3138da3e", "96661292",
              "1,939", "1939", "8,340", "8340", "8,303", "8303", "532,819", "532819"]
# 注: 短hash为全hash前缀, 扫描时全hash先占位避免重复计数
NEW = dict(rows=16389, em=8210, cninfo=8179, uniq=1920, bytes=524200,
           keyset="1571a50af478734a3d40ed21eefbc3256b94df881163bfa37676b145ab4b8bb5",
           row="7997efe399b674616b5bf7b6001f2712cbdd0b81fc53f3190234e4fdd594d5ff",
           file="350fe047a8dde96f839a2c423ee34d73205cd516cad5bd5e24b3bd127906e143")
OLD = dict(rows=16643, em=8340, cninfo=8303, uniq=1939, bytes=532819,
           keyset="dc9c5ca6c5e7f6f73ac0bc590919938b45ceab83673fb803cb9208028936799a",
           row="3138da3ece23a4d77d9328d6b94ca4d30675f1d00aaedd50ac33d9b400e7c3aa",
           file="96661292dd4141d62c5e00611e55503846c337d690b170933bb3212569aa873f")
DAILY_OLD = {"12-07":106,"12-08":1996,"12-09":2032,"12-10":2074,"12-11":1756,
             "12-12":2965,"12-13":1,"12-14":189,"12-15":3319,"12-16":1955,"12-17":250}
DAILY_NEW = dict(DAILY_OLD, **{"12-15":3318,"12-16":1952,"12-17":0})

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
before = {k: sha(p) for k, p in SRC.items()}
texts = {k: p.read_text(encoding="utf-8") for k, p in SRC.items()}
for k in SRC: print(f"SRC {k} sha256={before[k]}")

NEG = ["不再要求","禁止","不得","不判","冒充","不涉及","防旧数","非本地","→16,389","->16389",
       "仍 <16,643","仍<16643","<16,643 不判","<16643不判","不得拿本地","禁止作回滚源"]
HIST = ["旧基准","旧判据","旧闸","旧表","误报","误判","演示","本地独有","涉及","本地副本",
        "本地 16,643","本地16643","本地多","真子集","old_","OLD","旧keyset","旧文件","旧键集",
        "本地=","新集=本地","new=local","旧基准（5666 本地）","baseline=OLD","baselineOLD","vs OLD","对旧","旧数残留","下移"]

def classify(line, pos, tok):
    # 改版表: | 条目 | 旧基准 | 新基准 | 判据 | 回滚 | -> token落在第2格
    if line.startswith("| R"):
        cells = line.split("|")
        acc = 0
        for i, c in enumerate(cells):
            if acc <= pos < acc + len(c) + 1:
                if i == 2: return "OLD_COL"
                break
            acc += len(c) + 1
    if "OLD:" in line and pos < line.find("| NEW:") if "| NEW:" in line else False:
        return "OLD_COL"
    if line.startswith("old_") or " old_" in line[:pos+1]:
        return "HIST"
    if "旧基准（5666 本地）" in line[:pos]: return "HIST"
    win = line[max(0, pos-45): pos+len(tok)+45]
    if any(m in win for m in NEG): return "NEGATED"
    if any(m in win for m in HIST): return "HIST"
    return "RESIDUAL"

def scan(name, text):
    counts = {"OLD_COL":0,"NEGATED":0,"HIST":0,"RESIDUAL":0}
    residuals = []
    for ln, line in enumerate(text.splitlines(), 1):
        masked = list(line)
        for tok in OLD_TOKENS:  # 长token优先, 命中后涂抹防短token重复
            start = 0
            while True:
                i = "".join(masked).find(tok, start)
                if i < 0: break
                cat = classify(line, i, tok)
                counts[cat] += 1
                if cat == "RESIDUAL":
                    residuals.append(f"{name}:{ln} tok={tok} :: {line.strip()[:160]}")
                for j in range(i, i+len(tok)): masked[j] = "#"
                start = i + len(tok)
    print(f"SCAN {name} total={sum(counts.values())} " +
          " ".join(f"{k}={v}" for k, v in counts.items()))
    for r in residuals: print("  RESIDUAL_LINE", r)
    return counts

print("== 1. 旧基准token残留扫描 (5676改版清单=现行判据载体) ==")
c76r = scan("5676_report", texts["5676_report"])
c76o = scan("5676_output", texts["5676_output"])
print("== 1b. 原表扫描 (改版前原文, 旧token为已被5676取代的原判据, 仅计数防误用) ==")
for k in ["5661_report","5666_report","5671_report"]:
    scan(k, texts[k])

print("== 2. 改版后E01-E12全表 (据5676 R01-R15转写现行判据) 旧token扫描 ==")
E_TABLE = [
 ("E01","R01-R06","dispatch前线上快照16389行/digest350fe047为基准件;重算keyset1571a50a/全行7997efe3/uniq1920/em8210+cninfo8179,不等拒绝;254键缺席不判丢失;线上无ann_202611,出现=溢出新建停;inputs start2026-12-01/end2026-12-07记基准16389+keyset全hash"),
 ("E02","R15未改","日志7天逐日fetch齐全且无fail:/retry:,有则停记录不判过"),
 ("E03","R15未改","12-01~05逐日各>=1000行"),
 ("E04","R15未改","12-06周日允许0~数行;12-07周一最终>=106(与线上106一致)"),
 ("E05","R15未改","12-01~05每日em与cninfo均>0且量级接近,单源缺失不过"),
 ("E06","R07","总行数>=16389且旧键集=线上16389键1571a50a为新键集子集,重复=0;254键缺席PASS,任一线上键丢失FAIL"),
 ("E07","R15未改","schema10列全等;notice_date无空无2026-12外日期,溢出逐条说明"),
 ("E08","R08","12-08~17逐日与线上表一致(12-15=3318/12-16=1952/12-17=0),减少不过,增逐条对账"),
 ("E09","R05","出现ann_202611=em溢出新建停下核对(线上本无此资产)"),
 ("E10","R09-R10","日志N>=16389继续,N<16389疑clobber立停;E06非子集/E08减少亦停;254键缺席不触发停步"),
 ("E11","R15未改","执行窗无backfill-ann/日常crawl-ann并发"),
 ("E12","R15未改","只验收raw,后续步骤与纸面append不在本步,HOLD不解除"),
]
e_resid = 0
for eid, rref, crit in E_TABLE:
    hits = [t for t in OLD_TOKENS if t in crit]
    e_resid += len(hits)
    print(f"{eid} [{rref}] old_token_hits={hits} :: {crit}")
print(f"E_TABLE rows={len(E_TABLE)} ids={[e[0] for e in E_TABLE]} old_residual_hits={e_resid}")

print("== 3. 判据自洽机检 ==")
checks = []
def chk(cid, desc, ok):
    checks.append(ok); print(f"{cid} {'OK' if ok else 'GAP'} {desc}")
chk("C01","行数差 16643-254=16389", OLD["rows"]-254 == NEW["rows"])
chk("C02","双源闭合新 8210+8179=16389 / 旧 8340+8303=16643",
    NEW["em"]+NEW["cninfo"]==NEW["rows"] and OLD["em"]+OLD["cninfo"]==OLD["rows"])
chk("C03","双源差 em130+cninfo124=254",
    OLD["em"]-NEW["em"]==130 and OLD["cninfo"]-NEW["cninfo"]==124)
chk("C04","逐日和 新16389/旧16643", sum(DAILY_NEW.values())==16389 and sum(DAILY_OLD.values())==16643)
chk("C05","逐日差仅3天且差和254 (1+3+250)",
    [d for d in DAILY_OLD if DAILY_OLD[d]!=DAILY_NEW[d]]==["12-15","12-16","12-17"]
    and sum(DAILY_OLD[d]-DAILY_NEW[d] for d in DAILY_OLD)==254)
chk("C06","E08子集12-08~17线上和=16389-106=16283",
    sum(v for d,v in DAILY_NEW.items() if d!="12-07")==16283)
chk("C07","E04阈值106=线上12-07逐日106", DAILY_NEW["12-07"]==106)
chk("C08","E06阈值=E10闸下限=16389=E01基准行数 (三处同一基准)",
    NEW["rows"]==16389 and ">=16389" in E_TABLE[5][2] and "N>=16389" in E_TABLE[9][2])
chk("C09","uniq差 1939-1920=19; 字节差 532819-524200=8619",
    OLD["uniq"]-NEW["uniq"]==19 and OLD["bytes"]-NEW["bytes"]==8619)
chk("C10","新三hash互异/64位hex/均!=旧对应hash",
    len({NEW['keyset'],NEW['row'],NEW['file']})==3
    and all(re.fullmatch(r"[0-9a-f]{64}", NEW[k]) for k in ("keyset","row","file"))
    and all(NEW[k]!=OLD[k] for k in ("keyset","row","file")))
# 截断hash在5676中须能对应某个全hash(新或旧)前缀+后缀
fulls = [NEW[k] for k in ("keyset","row","file")] + [OLD[k] for k in ("keyset","row","file")]
truncs = re.findall(r"`([0-9a-f]{8})…([0-9a-f]{4,5})`", texts["5676_report"])
bad_trunc = [(a,b) for a,b in truncs if not any(f.startswith(a) and f.endswith(b) for f in fulls)]
chk("C11",f"5676截断hash共{len(truncs)}处全部可对应全hash, 孤儿={bad_trunc}", not bad_trunc)
chk("C12","5671与5676新基准全hash三件逐字一致(两文均含)",
    all(NEW[k] in texts["5671_report"] and NEW[k] in texts["5676_report"]
        for k in ("keyset","row","file")))
chk("C13","旧全hash三件在5676旧基准定版行出现; 5671以截断形同值引用(96661292/dc9c5ca6/3138da3e)",
    all(OLD[k] in texts["5676_report"] for k in ("keyset","row","file"))
    and all(OLD[k][:8] in texts["5671_report"] for k in ("keyset","row","file")))
chk("C14","键集口径一致: 5666定版[art_code,code]排序art_code|code LF; 5671同5666算法; 5676算法不变",
    "[art_code,code]" in texts["5666_report"] and "排序 `art_code|code`" in texts["5666_report"]
    and "同 5666 算法" in texts["5671_report"]
    and "算法不变(排序art_code|code LF连接)" in texts["5676_output"])
r_items = sorted(set(re.findall(r"^R(\d\d) \|", texts["5676_output"], re.M)))
chk("C15",f"5676改版条目R01-R15齐全 found={r_items}", r_items==[f"{i:02d}" for i in range(1,16)])
chk("C16","E01-E12映射覆盖12/12且无重复 (改版E01/E06/E08/E09/E10 + 未改E02-E05/E07/E11/E12)",
    [e[0] for e in E_TABLE]==[f"E{i:02d}" for i in range(1,13)])
chk("C17","5676干跑21/21且executed/dispatch/backfill全False, formal_pass=0在文",
    "passed=21/21" in texts["5676_output"]
    and "executed=False dispatch=False backfill=False" in texts["5676_output"]
    and "formal_pass=0" in texts["5676_report"])
chk("C18","E09/R05/R13口径一致: 线上无ann_202611(资产共1个), 11月本地15914不得冒充线上",
    "线上无 `ann_202611`" in texts["5676_report"] and "15,914" in texts["5676_report"])

after = {k: sha(p) for k, p in SRC.items()}
print(f"source_sha_unchanged={before==after}")
resid_total = c76r["RESIDUAL"] + c76o["RESIDUAL"] + e_resid
print(f"FUNNEL e_rows=12 checks={len(checks)} passed={sum(checks)}/{len(checks)} "
      f"residual_criterion_old_tokens={resid_total}")
print("dispatch=False backfill=False source_write=False")
print("paper=0/30 HOLD=maintained formal_pass=0")
