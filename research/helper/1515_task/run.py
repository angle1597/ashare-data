u22,u24,gap=5.4333,5.4481,1.9556
s22,s24=u22-gap,u24-gap
dbl=u22+u24-gap
print(f"single2022={s22:.4f} single2024={s24:.4f} double={dbl:.4f}")
print(f"double-sum_singles={dbl-(s22+s24):.4f} (=gap {gap}, gap counted once vs twice)")
print(f"double-single2022={dbl-s22:.4f} (=u24) double-single2024={dbl-s24:.4f} (=u22)")
print(f"check_todo_double=8.9259 diff={dbl-8.9259:+.4f} rounding")
print("new_params=0 formal_pass=False")
