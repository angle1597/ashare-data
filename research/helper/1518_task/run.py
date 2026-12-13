for dc,res in [(-6.79,-6.96),(-10.48,-10.26)]:
    print(f"double={dc:.2f}% residual={res:.2f}% ratio_rounded_inputs={abs(dc)/abs(res)*100:.2f}% remainder={res-dc:+.2f}pp")
print("todo_ratios=97.66%/102.15% from unrounded inputs, exact unrounded 未核实")
print("new_params=0 formal_pass=False")
