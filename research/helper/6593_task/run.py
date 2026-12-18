
# 6593: review-result row format for 6588 silent-expiry table
FIELDS=["line","review_at","trigger_present","postponed_to","basis","rule_version"]
LINES={"62","548","632","W4","96","scoreboard"}
def validate(row, seen):
    if list(row)!=FIELDS: return "REJECT fields"
    if row["line"] not in LINES: return "REJECT line"
    if row["rule_version"]!="silent-review-v1": return "REJECT version"
    if row["trigger_present"] not in ("yes","no"): return "REJECT trigger flag"
    if row["trigger_present"]=="yes" and row["postponed_to"]!="": return "REJECT triggered but postponed"
    if row["trigger_present"]=="no":
        if not row["postponed_to"] or row["postponed_to"]<=row["review_at"]: return "REJECT postponement must be future"
        if not row["basis"]: return "REJECT basis required"
    key=(row["line"],row["review_at"])
    if key in seen: return "REJECT duplicate review row"
    return "PASS"
base={"line":"96","review_at":"2026-12-18T16:45","trigger_present":"no","postponed_to":"2026-12-21T16:45","basis":"dates still 1/20 (synthetic)","rule_version":"silent-review-v1"}
cases=[
 ("not triggered, postponed with basis", dict(base), set(), "PASS"),
 ("triggered, no postponement", {**base,"trigger_present":"yes","postponed_to":""}, set(), "PASS"),
 ("triggered but postponed", {**base,"trigger_present":"yes"}, set(), "REJECT"),
 ("postpone into past", {**base,"postponed_to":"2026-12-17T16:45"}, set(), "REJECT"),
 ("missing basis", {**base,"basis":""}, set(), "REJECT"),
 ("duplicate row", dict(base), {("96","2026-12-18T16:45")}, "REJECT"),
 ("unknown line", {**base,"line":"999"}, set(), "REJECT"),
]
ok=0
for name,row,seen,exp in cases:
    got=validate(row,seen); good=got.startswith(exp); ok+=good
    print(f"{'PASS' if good else 'FAIL'} {name}: {got}")
print(f"6593 silent-review row format {ok}/{len(cases)}")
print("formal_pass=0")
