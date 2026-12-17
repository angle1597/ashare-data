import pathlib
for n in (5985,5986,5987,5988):
    out=pathlib.Path.home().joinpath(f"workspace/{n}_task/output.txt").read_text()
    assert "formal_pass=0" in out, n
    print(n,"ok formal_pass=0")
print("5985-5988 all checked, no new pass, paper HOLD 0/30, formal_pass=0")
