s=open("DAILY_new.md",encoding="utf-8").read()
assert "夜间二十四更" in s and "正式过线0" in s
print("DAILY 23rd update ok, bytes", len(s.encode()))
