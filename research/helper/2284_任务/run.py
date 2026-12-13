# 2284 2279 traceability completeness criterion (SYNTHETIC cases only)
# Criterion only: no code change to real system, no order, no formal pass.

def decide(nodes):
    """nodes: list of dicts {id, parent, verified}; parent None/'' = claimed root.
    ENABLE_GATE_PASS only if chain complete (no breakpoint) AND exactly one
    root AND root verified AND every node verified. Anything unverified /
    missing / broken -> NO_GO+STOP (maintain not-landed), list all reasons.
    Same-missing on both sides is not consistency: missing is missing."""
    reasons = []
    if not nodes:
        return "NO_GO+STOP", ["empty_chain", "root_missing"]
    ids = []
    for n in nodes:
        nid = str(n.get("id") or "").strip()
        if not nid:
            reasons.append("missing:id")
        elif nid in ids:
            reasons.append(f"duplicate_id:{nid}")
        else:
            ids.append(nid)
    idset = set(ids)
    roots = []
    for n in nodes:
        nid = str(n.get("id") or "").strip()
        parent = n.get("parent")
        parent = str(parent).strip() if parent is not None else ""
        verified = n.get("verified")
        if parent == "":
            roots.append(n)
        elif parent not in idset:
            reasons.append(f"breakpoint:{nid}->{parent}")
        # verified must be explicitly True; False/None/''/'unverified' all unverified
        if verified is not True:
            if parent == "":
                reasons.append("root_unverified")
            else:
                reasons.append(f"node_unverified:{nid}")
    if len(roots) == 0:
        reasons.append("root_missing")
    elif len(roots) > 1:
        reasons.append(f"multiple_roots:{len(roots)}")
    # cycle check: follow parents from each node, bounded
    parent_of = {}
    for n in nodes:
        nid = str(n.get("id") or "").strip()
        p = n.get("parent")
        parent_of[nid] = str(p).strip() if p is not None else ""
    for start in ids:
        seen, cur = set(), start
        while cur:
            if cur in seen:
                reasons.append(f"cycle:{start}")
                break
            seen.add(cur)
            cur = parent_of.get(cur, "")
            if cur and cur not in idset:
                break
    # dedup preserve order
    reasons = list(dict.fromkeys(reasons))
    if reasons:
        return "NO_GO+STOP", reasons
    return "ENABLE_GATE_PASS", ["chain_complete_and_root_verified"]

def N(i, p, v=True):
    return {"id": i, "parent": p, "verified": v}

CASES = [
    ("complete_root_verified", [N("root", None), N("a", "root"), N("b", "a")],
     "ENABLE_GATE_PASS", ["chain_complete_and_root_verified"]),
    ("breakpoint_middle", [N("root", None), N("a", "ghost"), N("b", "a")],
     "NO_GO+STOP", ["breakpoint:a->ghost"]),
    ("root_unverified", [N("root", None, False), N("a", "root")],
     "NO_GO+STOP", ["root_unverified"]),
    ("root_missing_cycle_only", [N("a", "b"), N("b", "a")],
     "NO_GO+STOP", ["root_missing", "cycle:a", "cycle:b"]),
    ("node_unverified_middle", [N("root", None), N("a", "root", False), N("b", "a")],
     "NO_GO+STOP", ["node_unverified:a"]),
    ("breakpoint_and_root_unverified", [N("root", None, None), N("a", "ghost")],
     "NO_GO+STOP", ["root_unverified", "breakpoint:a->ghost"]),
    ("empty_chain", [],
     "NO_GO+STOP", ["empty_chain", "root_missing"]),
    ("multiple_roots", [N("r1", None), N("r2", None), N("a", "r1")],
     "NO_GO+STOP", ["multiple_roots:2"]),
    ("leaf_verified_blank", [N("root", None), N("a", "root", "")],
     "NO_GO+STOP", ["node_unverified:a"]),
    ("duplicate_id", [N("root", None), N("a", "root"), N("a", "root")],
     "NO_GO+STOP", ["duplicate_id:a"]),
    ("root_verified_field_missing", [{"id": "root", "parent": None}, N("a", "root")],
     "NO_GO+STOP", ["root_unverified"]),
    ("single_root_verified_only", [N("root", None)],
     "ENABLE_GATE_PASS", ["chain_complete_and_root_verified"]),
]

def main():
    print("SYNTHETIC 2284 traceability completeness criterion checks")
    passed = 0
    for idx, (name, nodes, exp_dec, exp_reasons) in enumerate(CASES, 1):
        dec, reasons = decide(nodes)
        ok = (dec == exp_dec and sorted(reasons) == sorted(exp_reasons))
        passed += ok
        print(f"CHECK{idx} {name} decision={dec} reasons={','.join(reasons)} "
              f"expected={exp_dec} {'PASS' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} PASS")
    print("FORMAL_PASS_CANDIDATES 0")

if __name__ == "__main__":
    main()
