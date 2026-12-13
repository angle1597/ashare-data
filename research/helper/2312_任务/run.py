# 2312 2307映射冲突判据 SYNTHETIC 合成验证，只判据不下单
def judge(mapping,old_items,new_items):
    # mapping: dict old -> list of new
    targets=[t for v in mapping.values() for t in v]
    if any(len(v)!=1 for v in mapping.values()) or len(targets)!=len(set(targets)):
        return False,"MAPPING_CONFLICT_FAIL_CLOSED"
    if set(mapping.keys())!=set(old_items) or set(targets)!=set(new_items):
        return False,"MAPPING_INCOMPLETE_FAIL_CLOSED"
    return True,"ENABLED_BIJECTIVE_MAPPING"

CASES=[('bijective', {'mapping': {'a': ['x'], 'b': ['y']}, 'old_items': ['a', 'b'], 'new_items': ['x', 'y']}, True, 'ENABLED'), ('one_to_many', {'mapping': {'a': ['x', 'y'], 'b': ['z']}, 'old_items': ['a', 'b'], 'new_items': ['x', 'y', 'z']}, False, 'MAPPING_CONFLICT'), ('many_to_one', {'mapping': {'a': ['x'], 'b': ['x']}, 'old_items': ['a', 'b'], 'new_items': ['x']}, False, 'MAPPING_CONFLICT'), ('missing_old', {'mapping': {'a': ['x']}, 'old_items': ['a', 'b'], 'new_items': ['x']}, False, 'MAPPING_INCOMPLETE'), ('extra_new_unmapped', {'mapping': {'a': ['x']}, 'old_items': ['a'], 'new_items': ['x', 'y']}, False, 'MAPPING_INCOMPLETE'), ('empty_mapping', {'mapping': {}, 'old_items': ['a'], 'new_items': ['x']}, False, 'MAPPING_INCOMPLETE'), ('single_ok', {'mapping': {'a': ['x']}, 'old_items': ['a'], 'new_items': ['x']}, True, 'ENABLED')]
def main():
    passed=0
    for name,kw,exp_enabled,exp_sub in CASES:
        enabled,verdict=judge(**kw)
        ok=(enabled==exp_enabled and exp_sub in verdict)
        passed+=ok
        print(f"{name} enabled={enabled} verdict={verdict} expected_enabled={exp_enabled} {'OK' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} {'PASS' if passed==len(CASES) else 'FAIL'}")
    print("FORMAL_PASS_CANDIDATES 0")
if __name__=="__main__": main()
