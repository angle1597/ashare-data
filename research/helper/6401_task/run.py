cells=[113,107,44,22,19,5,4,2,0]; total=sum(cells); first=cells[0]; rest=sum(cells[1:])
print(cells,total,first,rest,rest-first,f"{first/total*100:.2f}%",f"{rest/total*100:.2f}%",f"{(rest-first)/total*100:.2f}%")
print("九格第一格113占35.76%对末八格203占64.24%差值90占总盘316的28.48%与6396闭合未验收益,formal_pass=0")
