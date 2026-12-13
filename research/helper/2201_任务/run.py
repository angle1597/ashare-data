codes={
 "GO_PAPER_MAIN":["filled_verified>0","denom_triple","gap_flag=False"],
 "GO_RECORD_ONLY":["filled_verified=0","gap_flag=True"],
 "GO_RECORD_ATTEMPTS_ONLY":["filled_verified=0","attempts>0","gap_flag=False"],
 "GO_PAPER_EMPTY_RECORD":["issued=0","attempts=0","filled_verified=0"],
}
# 已核实模板字段: 仅2185三前置明示位+denom三元组口径; 首日记录模板文件未核实, 无go_code枚举字段证据
verified_fields={"classification_explicit","main_counted_explicit","reconciliation_pass","issued","attempts","filled_verified"}
for code,req in codes.items():
 missing=[r for r in req if r.split("=")[0].split(">")[0] not in verified_fields]
 print(f"CODE {code} requires={req} unverified_fields={missing} go_code_field_verified=False")
need=[c for c in codes if "ATTEMPTS_ONLY" in c or "EMPTY_RECORD" in c]
print(f"codes={len(codes)} attempts_or_empty={need} verdict=MUST_FIX_TEMPLATE")
checks=[len(codes)==4,len(need)==2]
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
