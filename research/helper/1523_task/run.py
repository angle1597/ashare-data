#!/usr/bin/env python3
# Inherited 1518
rows=[(-6.79,-6.96,97.66),(-10.48,-10.26,102.15)]
lines=["1523 residual remainder sign-crossing registration (post-hoc, not tradable)"]
for dbl,res,todo_ratio in rows:
    rem=res-dbl; ratio=dbl/res*100
    lines.append(f"double={dbl:.2f}% residual={res:.2f}% remainder={rem:+.2f}pp ratio_rounded={ratio:.2f}% todo_ratio={todo_ratio:.2f}% cross100={ratio>100} remainder_sign={'+' if rem>0 else '-'}")
lines.append("rule: |double|>|residual| iff remainder opposite sign to double (both negative here) iff ratio>100%")
lines.append("unrounded exact inputs 未核实; post-hoc description, not tradable, new_params=0 formal_pass=False")
print("\n".join(lines))
