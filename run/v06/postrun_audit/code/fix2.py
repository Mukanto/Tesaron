import re, json
B = "E:/Independent/tasks/tesaron_v06_postrun/out/"; p = B + "PART2.md"; t = open(p, encoding="utf-8").read()
def rep(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a[:60]); t = t.replace(a, b)
rep("are on relation atoms of **other** folds, whose reports did train the degrees.", "are on relation atoms of **other** folds, whose reports, where there are any, trained the degrees.")
rep("None expected: the search ran on the machine that held `SALT.json`.", "None expected: the draft speaks of a local process.")
rep("all hashes, ids and times: right.", "all hashes, ids and times: right. The p of the PRR agent (8.427925584491927e-22) stands in none of my files; mine is 8.4279255844922e-22.")
open(p, "w", encoding="utf-8", newline="\n").write(t)
def table(path):
    out = []
    for l in open(path, encoding="utf-8"):
        if re.match(r"\| [AB]\d+ \|", l):
            c = [x.strip().replace("\\|", "|") for x in re.split(r"(?<!\\)\|", l.strip())[1:-1]]; assert len(c) == 6, (len(c), l[:80])
            out.append(dict(zip(("id", "severity", "location", "claim", "failure_scenario", "verdict_impact"), c)))
    return out
a, b = table(B + "PART1.md"), table(B + "PART2.md"); sev = lambda f: {s: sum(x["severity"].startswith(s) for x in f) for s in ("High", "Medium", "Low")}
for x in b: x["severity"] = x["severity"].split(" ")[0]
doc = {"part1": a, "part2": b,
 "provenance": {"salt_matches": True, "receipt_matches": True, "clone_freeze_verifies": True, "commit_order_ok": True, "files_identical": True, "seeds_equal": True, "arrays_equal": True, "worlds_equal": True,
  "notes": "Clone at 861591b68b4cafdb2761a496df14a2dc06b66255. v0.6 verified with coverage, v0.5, v0.3 and v0.2 plain; exactly one commit (48e0037) touches the v0.6 manifest. After the freeze: efc3842 (freeze record only), 2a34bf1 (the two salt files only), 861591b (the run's files only). "
           "Commit times come from git; push times and the public visibility before the draw could not be checked. Seeds: own code, 1,473 of 1,473. Arrays: 30 split permutations and the bootstrap index array, NumPy. "
           "Worlds: generated again with the frozen code, a check of determinism, not an independent one; the truth closure, |H| and the PCM degrees were also recomputed with own code (largest difference 2.9e-15). "
           "All fields of RESULTS.json and 164 numeric lines of REPORT.txt were recomputed with own code without a difference (p within 3e-35)."},
 "final_log": {"manifest_sha256": "97dd10e5238cb6b8df985fce755d68824de38275532c550ff86e1f7e25ff88f5", "run_log_sha256": "c75893631195bddc4d8f5c1284b0b0658ca45d6385a63f75dce32cf2280a538f", "run_log_byte_length": 4329},
 "summary": f"The verdict (H1 supported, mean 0.686, t(29) = 25.69) is reproduced from the published inputs and follows from the pre-registered rule; the provenance holds. Part 1: {sev(a)}. Part 2: {sev(b)}. "
            "The main limits: H1 has almost no way to fail in these worlds (equal degrees pass with t = 26.9, inverted true reliabilities with t = 14.6, on the run's own worlds); arm S keeps learned order between the pairs, so 0.013 is not the gain over a random assignment (0.032 by a post hoc check); "
            "for negative relation claims the learned scores are at chance (0.495). One sentence of the draft's section 1 is false: only 41% of the scored claims are on held-out atoms."}
json.dump(doc, open(B + "AUDIT.json", "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=2); d = json.load(open(B + "AUDIT.json", encoding="utf-8")); print(sev(a), sev(b), list(d))
import hashlib; print("PART1 unchanged", hashlib.sha256(open(B + "PART1.md", "rb").read()).hexdigest() == "13ef3bdeeceb285422549d137b93e5fd3e6da94433b0fa928cae9494bf297c2a")
L = open(B + "scratch/clone/run/v06/RUN_LOG.jsonl", "rb").read(); assert hashlib.sha256(L).hexdigest() == d["final_log"]["run_log_sha256"] and len(L) == 4329
