"""2281: 2276 field-format-difference normalization criterion (synthetic cases only).

Rule: if normalization rules are NOT frozen, any format difference
(space/case/numeric representation/date format) is a mismatch -> fail-closed.
If frozen, normalize ONLY per the frozen whitelist (field -> allowed rules);
differences outside the whitelist still fail-closed; pass only if every
field is equal after allowed normalization. Criterion only, no orders.
All cases below are synthetic (labelled SYNTHETIC), no market data.
"""
from decimal import Decimal, InvalidOperation
from datetime import datetime

# Frozen whitelist example (synthetic): field -> allowed normalization rules.
# Anything not listed here must match exactly.
FROZEN_RULES = {
    "name": ["strip", "casefold"],
    "code": ["strip"],            # case NOT allowed for code
    "price": ["numeric"],         # Decimal canonical; thousand-sep NOT allowed
    "date": ["date_iso"],         # only %Y-%m-%d and %Y/%m/%d -> ISO
}


def normalize(field, value, rules):
    """Apply only whitelisted rules for this field; raise ValueError if a
    value cannot be canonicalized under the allowed rule (fail-closed)."""
    v = value
    for rule in rules:
        if rule == "strip":
            v = v.strip()
        elif rule == "casefold":
            v = v.casefold()
        elif rule == "numeric":
            if "," in v or " " in v.strip():
                raise ValueError("numeric separator/space not in whitelist")
            try:
                v = format(Decimal(v.strip()).normalize(), "f")
            except InvalidOperation:
                raise ValueError("not numeric")
        elif rule == "date_iso":
            parsed = None
            for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
                try:
                    parsed = datetime.strptime(v.strip(), fmt)
                    break
                except ValueError:
                    continue
            if parsed is None:
                raise ValueError("date format not in whitelist")
            v = parsed.strftime("%Y-%m-%d")
        else:
            raise ValueError(f"unknown rule {rule}")
    return v


def consistent(a, b, frozen, rules=None):
    """Return (pass_bool, reason). Fail-closed on any doubt."""
    if set(a) != set(b):
        return False, "field_set_diff"
    if not frozen:
        # No frozen rules: exact raw equality only; any format diff fails.
        for f in a:
            if a[f] != b[f]:
                return False, f"unfrozen_format_or_value_diff:{f}"
        return True, "exact_equal"
    rules = rules or {}
    for f in a:
        allowed = rules.get(f, [])
        try:
            na = normalize(f, a[f], allowed)
            nb = normalize(f, b[f], allowed)
        except ValueError as e:
            return False, f"not_normalizable:{f}:{e}"
        if na != nb:
            return False, f"diff_after_allowed_normalization:{f}"
    return True, "equal_after_frozen_normalization"


BASE = {"name": "Alpha", "code": "ABC", "price": "1.00", "date": "2026-12-14"}

CASES = [
    # (id, a, b, frozen, expected_pass, note)
    ("C1", BASE, {**BASE, "name": " Alpha "}, False, False, "unfrozen space diff"),
    ("C2", BASE, {**BASE, "name": "ALPHA"}, False, False, "unfrozen case diff"),
    ("C3", BASE, {**BASE, "price": "1.0"}, False, False, "unfrozen numeric repr diff"),
    ("C4", BASE, {**BASE, "date": "2026/12/14"}, False, False, "unfrozen date format diff"),
    ("C5", BASE, dict(BASE), False, True, "unfrozen exact equal"),
    ("C6", BASE, {"name": " alpha ", "code": " ABC ", "price": "1.0",
                  "date": "2026/12/14"}, True, True,
     "frozen whitelist strip/casefold/numeric/date_iso all normalize equal"),
    ("C7", BASE, {**BASE, "code": "abc"}, True, False,
     "frozen but code casefold not in whitelist"),
    ("C8", BASE, {**BASE, "price": "1,000.00"}, True, False,
     "frozen but thousand separator not in whitelist"),
    ("C9", BASE, {**BASE, "price": "1.01"}, True, False,
     "frozen normalized value still differs"),
    ("C10", BASE, {k: v for k, v in BASE.items() if k != "date"}, True, False,
     "frozen missing field"),
    ("C11", BASE, {**BASE, "date": "14-12-2026"}, True, False,
     "frozen date format outside whitelist"),
]

print("SYNTHETIC2281 synthetic cases only, no market data, criterion only, no orders")
print(f"FROZEN_RULES2281 {FROZEN_RULES}")
passed = 0
for cid, a, b, frozen, expected, note in CASES:
    got, reason = consistent(a, b, frozen, FROZEN_RULES)
    ok = got == expected
    passed += ok
    print(f"CHECK2281 {cid} frozen={frozen} expected_pass={expected} "
          f"got_pass={got} reason={reason} ok={ok} note={note}")
print(f"SUM2281 checks={len(CASES)} passed={passed} failed={len(CASES)-passed} "
      f"formal_pass_candidates=0 conclusion=unfrozen_any_format_diff_fail_closed;"
      f"frozen_whitelist_only;outside_whitelist_fail_closed")
assert passed == len(CASES)
