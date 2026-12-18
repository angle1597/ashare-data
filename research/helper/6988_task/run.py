# 合成演练：合格判定行与计日数同写，任一缺失维持2/20
def update(qual_row, count_write):
    if qual_row and count_write: return '3/20'
    return '2/20_annotate_only'
cases=[(True,True,'3/20'),(True,False,'2/20_annotate_only'),(False,True,'2/20_annotate_only'),(False,False,'2/20_annotate_only')]
ok=sum(update(a,b)==e for a,b,e in cases)
print(f"atomic_update synthetic={ok}/{len(cases)} current=2/20")
print("rule qual_row_and_count_same_write else_hold_2/20 formal_pass=0")
assert ok==len(cases)
