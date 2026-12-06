"""The confirmatory runner of Tesaron v0.6 (PREREG_v0.6, Appendix A, phase 1: the H1 path).

Seeds (A1), the salt digest (A2), the chain checks (A3), the attempt loop (A9), eligibility (A11), the arms and their world
values (A12 to A21), the H1 test (A22), the mirror identity (A23), the bootstrap (A24), the outcome (A25) and the report (A26).
Truth is never read here directly: every function that needs labels takes an injected truth access (`confirm.access`), and the
production binding exists only after the chain check has passed.
"""
