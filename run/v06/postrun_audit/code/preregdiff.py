import difflib
B = "E:/Independent/tasks/tesaron_v06_postrun/"
a = open(B + "out/scratch/clone/prereg/PREREG_v0.6.md", encoding="utf-8").read().split("\n"); b = open(B + "part1/repo/prereg/PREREG_v0.6.md", encoding="utf-8").read().split("\n")
later = "\n".join(open(B + "part2/prereg_later/" + f, encoding="utf-8").read() for f in ("SECTION_10.md", "APPENDIX_A8.md", "APPENDIX_A10_A16.md")).split("\n"); L = set(later)
for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
    if tag != "equal": print(tag, i1 + 1, i2, "->", b[j1:j2][:3], "| first", a[i1:i2][:1], "| all removed lines in part2/prereg_later:", all(x in L for x in a[i1:i2]))
