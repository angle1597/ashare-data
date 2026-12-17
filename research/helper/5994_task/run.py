import pathlib
for n in (5990,5991,5992,5993):
    out=pathlib.Path.home().joinpath(f"workspace/{n}_task/output.txt").read_text()
    assert "formal_pass=0" in out, n
    print(n,"ok formal_pass=0")
print("5990-5993 all checked, no new pass, paper HOLD 0/30, formal_pass=0")
