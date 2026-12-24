"""Validate PRR_RESULT.json and INPUT_CHECKS.json against OUTPUT_SCHEMA.json (the draft-07 keywords it uses),
and check the forms the patterns cannot state. Usage: python -B check_schema.py <task folder>
"""
import hashlib
import json
import os
import re
import sys
from fractions import Fraction

KNOWN = {"$schema", "$comment", "title", "description", "definitions", "type", "pattern", "oneOf", "allOf", "const", "enum",
         "minimum", "maximum", "minItems", "maxItems", "minProperties", "maxProperties", "items", "properties", "required",
         "additionalProperties", "propertyNames", "if", "then", "else", "not", "$ref"}


def same(a, b):
    return type(a) is type(b) and a == b


def has_type(v, t):
    return {"object": isinstance(v, dict), "array": isinstance(v, list), "string": isinstance(v, str), "null": v is None,
            "boolean": isinstance(v, bool), "integer": type(v) is int,
            "number": type(v) in (int, float)}[t]


def check(v, sch, root, path):
    """List of errors."""
    if sch is True:
        return []
    if sch is False:
        return ["%s: not allowed" % path]
    if "$ref" in sch:
        node = root
        for part in sch["$ref"].lstrip("#/").split("/"):
            node = node[part]
        return check(v, node, root, path)
    unknown = [k for k in sch if k not in KNOWN and not k.startswith("x-prr")]
    if unknown:
        raise SystemExit("keyword not implemented: %s" % unknown)
    e = []
    if "type" in sch:
        ts = sch["type"] if isinstance(sch["type"], list) else [sch["type"]]
        if not any(has_type(v, t) for t in ts):
            return ["%s: type is not %s" % (path, ts)]
    if "const" in sch and not same(v, sch["const"]):
        e.append("%s: const" % path)
    if "enum" in sch and not any(same(v, x) for x in sch["enum"]):
        e.append("%s: enum" % path)
    if isinstance(v, str) and "pattern" in sch and not re.search(sch["pattern"], v):
        e.append("%s: pattern" % path)
    if type(v) in (int, float):
        if "minimum" in sch and v < sch["minimum"] or "maximum" in sch and v > sch["maximum"]:
            e.append("%s: range" % path)
    if isinstance(v, list):
        if len(v) < sch.get("minItems", 0) or len(v) > sch.get("maxItems", len(v)):
            e.append("%s: number of items" % path)
        it = sch.get("items")
        if isinstance(it, list):
            for i, (x, y) in enumerate(zip(v, it)):
                e += check(x, y, root, "%s[%d]" % (path, i))
        elif it is not None:
            for i, x in enumerate(v):
                e += check(x, it, root, "%s[%d]" % (path, i))
    if isinstance(v, dict):
        if len(v) < sch.get("minProperties", 0) or len(v) > sch.get("maxProperties", len(v)):
            e.append("%s: number of properties" % path)
        for k in sch.get("required", ()):
            if k not in v:
                e.append("%s: missing %s" % (path, k))
        pr = sch.get("properties", {})
        for k, x in v.items():
            if "propertyNames" in sch:
                e += check(k, sch["propertyNames"], root, "%s name %s" % (path, k))
            if k in pr:
                e += check(x, pr[k], root, "%s.%s" % (path, k))
            elif "additionalProperties" in sch:
                e += check(x, sch["additionalProperties"], root, "%s.%s" % (path, k))
    for sub in sch.get("allOf", ()):
        e += check(v, sub, root, path)
    if "oneOf" in sch:
        rs = [check(v, sub, root, path) for sub in sch["oneOf"]]
        n = sum(not r for r in rs)
        if n != 1:
            e.append("%s: oneOf matches %d" % (path, n))
            if n == 0:
                e += min(rs, key=len)[:5]
    if "not" in sch and not check(v, sch["not"], root, path):
        e.append("%s: not" % path)
    if "if" in sch:
        e += check(v, sch.get("else", True) if check(v, sch["if"], root, path) else sch.get("then", True), root, path)
    return e


def forms(v, path, e):
    """Every fraction string in lowest terms, every decimal string the repr of its double."""
    if isinstance(v, dict):
        for k, x in v.items():
            forms(x, path + "." + k, e)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            forms(x, "%s[%d]" % (path, i), e)
    elif isinstance(v, float):
        e.append(path + ": a JSON float")
    elif isinstance(v, str):
        if re.match(r"^-?\d+/\d+$", v):
            q = Fraction(v)
            if "%d/%d" % (q.numerator, q.denominator) != v:
                e.append(path + ": fraction not in lowest terms")
        elif re.match(r"^-?\d+(\.\d+)?(e[+-]?\d+)?$", v) and repr(float(v)) != v:
            e.append(path + ": decimal is not the repr of its double")


def unique(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise SystemExit("duplicate key")
    return d


def main(task):
    with open(os.path.join(task, "OUTPUT_SCHEMA.json"), encoding="utf-8") as fh:
        root = json.load(fh)
    with open(os.path.join(task, "inputs", "MANIFEST.json"), "rb") as fh:
        man = hashlib.sha256(fh.read()).hexdigest()
    docs = {}
    for name, node in (("PRR_RESULT.json", "prr_result_file"), ("INPUT_CHECKS.json", "input_checks_file")):
        with open(os.path.join(task, "output", name), encoding="utf-8") as fh:
            doc = docs[name] = json.load(fh, object_pairs_hook=unique)
        e = check(doc, root["definitions"][node], root, "$")
        forms(doc, "$", e)
        print(name, "errors:", len(e))
        for x in e[:20]:
            print(" -", x)
    ok = docs["PRR_RESULT.json"]["inputs_manifest_sha256"] == man == docs["INPUT_CHECKS.json"]["manifest_sha256"]
    want = {("manifest", None), ("attempt_files", None), ("bootstrap", None)}
    for a in docs["PRR_RESULT.json"]["attempts"]:
        if a["status"] in ("eligible", "ineligible"):
            want |= {(c, a["attempt"]) for c in ("split_permutation", "reports", "truth", "rules", "sources")}
    ent = [(c["check"], c["attempt"]) for c in docs["INPUT_CHECKS.json"]["checks"]]
    print("manifest hash fields right:", ok, "| check entries complete:", set(ent) == want and len(ent) == len(want),
          "| failed checks:", sum(not c["passed"] for c in docs["INPUT_CHECKS.json"]["checks"]))


if __name__ == "__main__":
    main(sys.argv[1])
