scen=[("A全顺","GO_PAPER_MAIN"),("B首FAIL回退成功","GO_PAPER_MAIN"),("C二次FAIL","NO_GO_REFUSE_DENOM"),("D污染","GO_RECORD_ONLY"),("E同刻","NO_GO_REFUSE_DENOM")]
fields=["时刻","宣告","终态","分母(issued/attempts/filled_verified)","与干跑一致(Y/N)"]
for name,term in scen:
 print(f"SCENARIO {name} dry_run_terminal={term} fill_fields={fields} mismatch_action=STOP_SUMMARY_REVIEW")
print(f"scenarios={len(scen)} fields_per_scenario={len(fields)} verdict=TEMPLATE_READY")
checks=[len(scen)==5,len(fields)==5]
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
