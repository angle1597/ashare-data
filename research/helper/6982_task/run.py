def accept(edition):
    if edition["date"]!="2026-12-21": return "HOLD_stale_edition"
    if edition["rows"]<=0 or edition["rows"]!=edition["manifest_rows"]: return "HOLD_row_mismatch"
    if edition["lt60"] is None or edition["lt60"]<0 or edition["lt60"]>edition["rows"]: return "HOLD_lt60_unverifiable"
    return "OK"
cases=[
 ({"date":"2026-12-21","rows":50,"manifest_rows":50,"lt60":42},"OK"),
 ({"date":"2026-12-18","rows":50,"manifest_rows":50,"lt60":42},"HOLD_stale_edition"),
 ({"date":"2026-12-21","rows":49,"manifest_rows":50,"lt60":42},"HOLD_row_mismatch"),
 ({"date":"2026-12-21","rows":50,"manifest_rows":50,"lt60":None},"HOLD_lt60_unverifiable"),
]
ok=0
for e,exp in cases:
    got=accept(e); ok+=got==exp; print(e,"->",got,"expected",exp)
print(f"synthetic={ok}/{len(cases)} checks=date_stamp,rows,lt60_recount any_fail=whole_edition_HOLD formal_pass=0")
assert ok==len(cases)
