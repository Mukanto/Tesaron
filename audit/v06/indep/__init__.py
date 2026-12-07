"""Independent implementations of the fidelity controls of PREREG_v0.6 section 6.1 (F1 to F8).

The independence boundary (PREREG_v0.6 Appendix A): nothing here imports `tesaron.decoder`, `tesaron.encoder`, `tesaron.belnap`
or any production module whose result is verified (`audit.v06.confirm`, `scores`, `universe`, `groups`, `auc`, `estimate`,
`pairs`, `folds`, `units`, `ttest`, `audit.v05.statements`, `audit.v05.estimator`, `audit.v04.diagnosis`). The inputs are read as
plain data by attribute; no algorithm under test is shared through a common helper. A static test scans the import graph.

    folds      F1  the fold split                              closure   the naive least fixed point (used by F2 to F4)
    s12        F2  the S-12 estimator, M_s                     scores    F3  max-min fixed-point scores
    universe   F3, F4  universe and the first R1-5 test        groups    F4  groups and the second R1-5 test
    auc        F5  AUCs, world values, t                       mirror    F7  the mirror identity
    selection  F8  eligibility and the selection of the first N worlds
    h3         F6  the H3 estimator: key features, matching, the 16 permutation AUCs (uses the independent closure, scores, groups, s12, auc)
"""
