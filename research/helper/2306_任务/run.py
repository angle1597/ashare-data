#!/usr/bin/env python3
"""2306: 2301 coverage-manifest change criterion (SYNTHETIC).

Rule: enable only if ALL hold:
  1) manifest frozen before use (事前冻结)
  2) no field added/deleted after freeze (冻结后无增删); any add/delete
     after freeze voids the manifest (变更作废) and stays fail-closed,
     even if coverage would still / would newly be complete
  3) current fields cover all required fields (覆盖全部字段)
  4) does not reference the old baseline (不引用旧基准)
Otherwise fail-closed (disabled). Criterion only; no orders.
"""
from dataclasses import dataclass

REQUIRED = frozenset({"code", "date", "close", "isST", "delisted_flag"})


@dataclass(frozen=True)
class Decision:
    enabled: bool
    voided: bool
    reason: str


def evaluate(*, frozen_before_use, frozen_fields, current_fields,
             required_fields=REQUIRED, references_old_baseline=False):
    frozen = frozenset(frozen_fields)
    current = frozenset(current_fields)
    added = current - frozen
    deleted = frozen - current
    # Change after freeze voids first, regardless of coverage outcome.
    if added or deleted:
        return Decision(False, True,
                        f"change_after_freeze_void added={sorted(added)} deleted={sorted(deleted)}")
    if not frozen_before_use:
        return Decision(False, False, "not_frozen_before_use")
    if not required_fields.issubset(current):
        return Decision(False, False,
                        f"incomplete_coverage missing={sorted(required_fields - current)}")
    if references_old_baseline:
        return Decision(False, False, "references_old_baseline")
    return Decision(True, False, "frozen_no_change_full_coverage_no_old_baseline")


def main():
    full = set(REQUIRED) | {"amount"}
    cases = [
        # (name, kwargs, expect_enabled, expect_voided)
        ("valid_frozen_no_change_full_no_old",
         dict(frozen_before_use=True, frozen_fields=full, current_fields=set(full)),
         True, False),
        ("add_field_after_freeze_void",
         dict(frozen_before_use=True, frozen_fields=full, current_fields=full | {"turnover"}),
         False, True),
        ("delete_field_after_freeze_void",
         dict(frozen_before_use=True, frozen_fields=full, current_fields=full - {"amount"}),
         False, True),
        ("delete_required_after_freeze_void",
         dict(frozen_before_use=True, frozen_fields=full, current_fields=full - {"isST"}),
         False, True),
        ("add_to_complete_coverage_still_void",
         dict(frozen_before_use=True, frozen_fields=full - {"delisted_flag"},
              current_fields=set(full)),
         False, True),
        ("swap_same_size_after_freeze_void",
         dict(frozen_before_use=True, frozen_fields=full,
              current_fields=(full - {"amount"}) | {"turnover"}),
         False, True),
        ("not_frozen_before_use_fail_closed",
         dict(frozen_before_use=False, frozen_fields=full, current_fields=set(full)),
         False, False),
        ("incomplete_coverage_fail_closed",
         dict(frozen_before_use=True, frozen_fields=full - {"isST", "amount"},
              current_fields=full - {"isST", "amount"}),
         False, False),
        ("references_old_baseline_fail_closed",
         dict(frozen_before_use=True, frozen_fields=full, current_fields=set(full),
              references_old_baseline=True),
         False, False),
        ("add_and_old_baseline_still_void",
         dict(frozen_before_use=True, frozen_fields=full,
              current_fields=full | {"turnover"}, references_old_baseline=True),
         False, True),
    ]
    passed = 0
    print("2306 coverage-manifest change criterion SYNTHETIC")
    print(f"required_fields={sorted(REQUIRED)}")
    for name, kwargs, exp_en, exp_void in cases:
        d = evaluate(**kwargs)
        ok = (d.enabled == exp_en and d.voided == exp_void)
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'} {name} enabled={d.enabled} "
              f"voided={d.voided} reason={d.reason}")
    print(f"CHECKS {passed}/{len(cases)} PASS")
    print("FORMAL_PASS_CANDIDATES 0")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
