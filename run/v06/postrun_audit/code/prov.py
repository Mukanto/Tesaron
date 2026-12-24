import hashlib, json, os, sys
B = "E:/Independent/tasks/tesaron_v06_postrun/"; C = B + "out/scratch/clone/"; P = B + "part2/"; R = "run/v06/run-5cfa967cd6d57d6c/"
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
def tree(r): return {os.path.relpath(os.path.join(d, f), r).replace("\\", "/"): os.path.join(d, f) for d, _, fs in os.walk(r) for f in fs}
a, b = tree(P + "run/v06"), tree(C + "run/v06"); print("run/v06 same names", set(a) == set(b), len(a), "same bytes", all(sha(a[k]) == sha(b[k]) for k in a))
print("freeze record same", sha(P + "prereg/v06/FREEZE_RECORD.md") == sha(C + "prereg/v06/FREEZE_RECORD.md"))
S = "E:/Independent/tasks/tesaron_v06_salt/out/SALT_RECORD.json"; RR = "E:/Independent/tasks/tesaron_v06_receipt/out/RECEIPT_RECORD.json"
print("SALT_RECORD session/clone", sha(S), sha(C + "run/v06/SALT_RECORD.json"), sha(S) == sha(C + "run/v06/SALT_RECORD.json"))
sd = json.load(open(C + "run/v06/SALT.json")); rd = json.load(open(S)); print("independent_record_sha256 ok", sd["independent_record_sha256"] == sha(S))
dg = hashlib.sha256(bytes.fromhex(rd["salt"])).hexdigest(); print("digest", dg, dg in open(C + "prereg/v06/FREEZE_RECORD.md", encoding="utf-8").read(), dg in open("E:/Independent/tasks/tesaron_v06_salt/out/RELEASE_CHECK.md", encoding="utf-8").read())
rr = json.load(open(RR)); print("receipt record same", sha(RR) == sha(C + "run/v06/RECEIPT_RECORD.json")); mh = sha(C + R + "RUN_MANIFEST.json"); print("manifest", mh, rr["manifest_sha256"] == mh)
log = open(C + "run/v06/RUN_LOG.jsonl", "rb").read(); n = rr["run_log_byte_length"]; print("log prefix ok", hashlib.sha256(log[:n]).hexdigest() == rr["run_log_sha256"], "ends line", log[:n].endswith(b"\n"), "final", hashlib.sha256(log).hexdigest(), len(log), "n", n)
rc = json.load(open(C + R + "RECEIPT.json")); print("RECEIPT shares", all(rc[k] == rr[k] for k in rc), sorted(rc))
man = json.load(open(C + R + "RUN_MANIFEST.json")); print([k for k in man]); files = man["files"]
ent = files if isinstance(files, dict) else {e["path"]: e["sha256"] for e in files}; mine = {k: sha(v) for k, v in tree(C + R).items() if k not in ("RUN_MANIFEST.json", "RECEIPT.json")}
print("manifest entries", len(ent), "equal files", ent == mine); print({k: (v if not isinstance(v, (list, dict)) else type(v).__name__ + str(len(v))) for k, v in man.items()})
raw = open(C + R + "RUN_MANIFEST.json", "rb").read(); print("canonical", (json.dumps(man, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode() == raw)
fz = json.load(open(C + "prereg/v06/FREEZE_v0.6.json")); print("core", fz["core_sha256"], fz["core_sha256"] == sd["core_sha256"], len(fz["files"]) if "files" in fz else [k for k in fz])
ff = fz.get("files"); ff = ff if isinstance(ff, dict) else {e["path"]: e["sha256"] for e in ff}
core = hashlib.sha256("\n".join(f"{k}:{v}" for k, v in sorted(ff.items())).encode()).hexdigest(); core2 = hashlib.sha256(("\n".join(f"{k}:{v}" for k, v in sorted(ff.items())) + "\n").encode()).hexdigest(); print("core recomputed", core == fz["core_sha256"], core2 == fz["core_sha256"])
base = C + "prereg/v06/"; print("files hash ok", all(sha(os.path.join(base, k)) == v for k, v in ff.items()))
F = B + "part1/repo/"; miss = []; diff = []
for k, v in ff.items():
    p = os.path.normpath(os.path.join(F + "prereg/v06/", k))
    if not os.path.exists(p): miss.append(k)
    elif sha(p) != v: diff.append(k)
print("part1 vs manifest: missing", miss, "different", diff)
