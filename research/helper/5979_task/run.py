import pathlib
for n in (5975,5976,5977,5978):
    out=pathlib.Path.home().joinpath(f"workspace/{n}_task/output.txt").read_text()
    assert "formal_pass=0" in out, n
    print(n,"ok")
print("5975-5978 all checked, no new pass, paper HOLD 0/30, formal_pass=0")
