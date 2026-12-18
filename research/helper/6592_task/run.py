
# 6592: whitelist from 6526 checkpoint ledger header
WHITELIST=["checkpoint_date","n_counted","target_n","date_range_start","date_range_end","isST_complete_days","funnel_cand_priceonly","funnel_band_priceonly","funnel_band_counted","note"]
BANNED_SUBSTR=["return","pnl","win","t_stat","mean","profit","yield","收益","胜率"]
def validate(fields):
    unknown=[f for f in fields if f not in WHITELIST]
    if unknown: return f"REJECT unknown {unknown}"
    if fields!=WHITELIST: return "REJECT field order/missing"
    return "PASS"
cases=[
 ("exact 6526 header", WHITELIST, "PASS"),
 ("return field appended", WHITELIST+["return_mean"], "REJECT"),
 ("pnl variant", WHITELIST+["pnl_pct"], "REJECT"),
 ("renamed funnel field", [f.replace("funnel_band_counted","band_ret") for f in WHITELIST], "REJECT"),
 ("missing note", WHITELIST[:-1], "REJECT"),
 ("reordered", WHITELIST[::-1], "REJECT"),
 ("chinese return field", WHITELIST+["收益率"], "REJECT"),
]
ok=0
for name,fields,exp in cases:
    got=validate(fields); good=got.startswith(exp); ok+=good
    print(f"{'PASS' if good else 'FAIL'} {name}: {got}")
print("banned substrings (defence in depth):", ",".join(BANNED_SUBSTR))
print(f"6592 W4 checkpoint whitelist {ok}/{len(cases)} fields={len(WHITELIST)}")
print("formal_pass=0")
