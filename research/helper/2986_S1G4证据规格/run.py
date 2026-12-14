#!/usr/bin/env python3
"""2986 S1G4 evidence spec self-check: counts/assertions only, no fetch/backtest."""
total_cells = 42          # 2966: S1G1..S7G6
verified_cells = 0        # 已补证 0/42
order_index = 4           # S1G4 is 4th in 2966 order
prior_gates = ["S1G1", "S1G2", "S1G3"]
prior_pass = 0            # G1-G3 specs done (2971/2976/2981), none pass-verified
g4_definition_verified = False  # G4 gate definition not found locally -> 未核实
formal_pass = 0
mid_paper_blocked = True

assert total_cells == 7 * 6
assert 0 <= verified_cells <= total_cells
assert order_index == len(prior_gates) + 1
assert prior_pass == 0 and formal_pass == 0
assert g4_definition_verified is False
assert mid_paper_blocked is True
# sequence gate: G4 usable only after G1-G3 pass
g4_usable = prior_pass == len(prior_gates)
assert g4_usable is False

print("2986 S1G4 evidence spec self-check")
print(f"total_cells={total_cells} verified_cells={verified_cells}/{total_cells}")
print(f"order_index={order_index} prior_gates={','.join(prior_gates)} prior_pass={prior_pass}")
print(f"g4_definition_verified={g4_definition_verified} (未核实)")
print(f"g4_usable={g4_usable} (G1-G3未pass前只备不用)")
print(f"mid_paper_blocked={mid_paper_blocked} formal_pass={formal_pass}")
print("trials=0 rules=0 fetch=0 backtest=0")
print("OK")
