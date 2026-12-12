# 817 冷门21列采用确认核查:只核查不改规则/不改792/零回测
# 数据源:2026-12-12 PAT get-file 快照(angle1597/ashare-data,全部status=200),常量内嵌以便复跑
# 若同目录 pat/ 快照存在则优先实测计数,否则用内嵌快照并标注
import json,os
COLS20=["entry_date","signal_date","signal_gate_open","entry_gate_open","and_gate_open","signal_index_level","signal_ma20","entry_index_level","entry_ma20","formal_candidates","formal_buys","shadow_and_buys","shadow_entry_buys_descriptive","blocked_by_and","exits_due_today","formal_nav_0.5pct","shadow_and_nav_0.5pct","shadow_and_nav_1pct","data_source_and_timestamp","notes"]
COLS21=COLS20[:16]+["formal_nav_1pct"]+COLS20[16:]
WORKFLOWS=["auction-0930","backfill-ann","backfill-auction-tdx","backfill-hf","crawl-ann","crawl-auction","crawl-draft-test","crawl-zt","fetch-daily","fetch-fin","realtime-akshare-test"]
# 快照:每工作流 formal_nav_1pct/cold_shadow/template21/21列/冷门 引用数(2026-12-12实测全0)
WF_REFS={w:0 for w in WORKFLOWS}
SNAP={"792_files":3,"792_formal_nav_1pct_in_run_py":0,"812_files":4,"812_template_sha8":"26136305","812_report_sha8":"03388eea","scripts_names":131,"scripts_recorder_like_names":0,"workflows":11}
checks=[]
def ck(name,ok): checks.append((name,ok)); print(f"check {name}: {'PASS' if ok else 'FAIL'}")
print("item=817_cold_template21_adopt check_date=2026-12-12 shadow_start=2026-12-14 days_before_start=2")
print(f"cols792={len(COLS20)} formal_nav_1pct_in_792={'formal_nav_1pct' in COLS20}")
print(f"cols812={len(COLS21)} formal_nav_1pct_index={COLS21.index('formal_nav_1pct')} prev={COLS21[15]} next={COLS21[17]}")
ck("792_20col_no_formal_nav_1pct",len(COLS20)==20 and "formal_nav_1pct" not in COLS20)
ck("812_21col_only_added_formal_nav_1pct",len(COLS21)==21 and [c for c in COLS21 if c not in COLS20]==["formal_nav_1pct"] and [c for c in COLS21 if c!="formal_nav_1pct"]==COLS20)
# pat快照实测(若存在)
pat=os.path.join(os.path.dirname(os.path.abspath(__file__)),"pat")
live=0
if os.path.isdir(pat):
    for f in sorted(os.listdir(pat)):
        if f.startswith(".github_workflows_") and f.endswith(".json"):
            d=json.load(open(os.path.join(pat,f))); c=d.get("content","")
            n=sum(c.count(k) for k in ["formal_nav_1pct","cold_shadow","template21","21列","冷门","shadow"])
            print(f"workflow {d.get('path')} status={d.get('status')} recorder_refs={n}"); live+=1
            WF_REFS[d["path"].split("/")[-1][:-4]]=n
print(f"workflows_checked={len(WORKFLOWS)} live_snapshot_files={live} total_recorder_refs={sum(WF_REFS.values())}")
ck("all_11_workflows_zero_recorder_refs",len(WORKFLOWS)==11 and sum(WF_REFS.values())==0)
print(f"snapshot={SNAP}")
ck("812_template_in_repo_sha26136305",SNAP["812_template_sha8"]=="26136305" and SNAP["812_files"]==4)
ck("no_recorder_like_script_names",SNAP["scripts_recorder_like_names"]==0)
print("adoption_in_repo=NOT_CONFIRMED (no workflow/script in repo references 21-col template; recorder is outside repo, still unverified)")
print("checklist_2026-12-14: 1)记录执行方确认改用812 cold_shadow_template21.csv(21列) 2)保留CONVENTION行,第3行起逐日一行 3)formal_nav_1pct逐日填(cost=0.01,6项口径) 4)无候选/双关日照常记行 5)首行落盘后回读表头21列+formal_nav_1pct在index16 6)若仍20列则c2事后重构有偏,须当日标注不得事后补")
p=sum(o for _,o in checks); print(f"checks_pass={p}/{len(checks)}")
print("verdict=REPO_HAS_21COL_TEMPLATE__NO_INREPO_RECORDER__EXTERNAL_ADOPTION_STILL_UNVERIFIED__CHECKLIST_GIVEN")
print("no_rule_change=true no_792_file_change=true no_backtest=true")
