"""Development tools of Tesaron v0.6 (prereg/v06/PLAN_v0.6_A7b.md, section 7: the development redaction boundary).

The development runner (`audit.v06.dev_runner`) exports only truth-free structural diagnostics. No module reachable from it
computes an AUC, reads a truth label or compares arms by performance.
"""
