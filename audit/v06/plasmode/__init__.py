"""The sealed plasmode of Tesaron v0.6 (PLAN D5, "Designer's plasmode procedure" and its implementation contract).

Synthetic world draws on the 100 development worlds of the F study (m = 4, omega = 1.00, F = 4): the real claim universes,
groups, reporting structure and (inside the sealed label interface only) the reference labels, with synthetic typicalities and
synthetic source degrees. Nothing here is imported by the development runner (`audit.v06.dev_runner`); the sealed outputs leave
only through `audit.v06.plasmode.output`. Label-free modules: `compiled`, `mechanisms`, `calibrate`, `experiments`; the modules
that touch a World (through `audit.v06.sealed_labels.SealedLabels` only) are `pool` and the CLI `runner`.
"""
