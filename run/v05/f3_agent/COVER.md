# Cover note: F3 recomputation for Tesaron v0.5

Your task is in `INSTRUCTIONS_F3.md`. Follow it exactly. This note only says where things are and what the rules of
this folder are.

- **Inputs:** `inputs/`, a copy of the run's `run/v05/F3_INPUTS/`: one `<world_seed>.json` per test world (50 files).
- **Reading list:** `SPEC.md`, `SPEC_v0.3.md`, `SPEC_v0.5.md`, `PREREG_v0.5.md` and `OUTPUT_SCHEMA.json`, in this
  folder. The instructions name the sections you need.
- **Your output folder:** `out/`. Write your per-world files, `verdict_table.json` and, if needed, `NOTES.md` there,
  and no other file at the top level of `out/`. Put your own code in `out/code/` and any scratch files in
  `out/scratch/` (neither is compared).
- **Running code:** only with `C:\Users\user\AppData\Local\Python\pythoncore-3.14-64\python.exe` (Python 3.14.2). As
  the instructions say, do not import `tesaron` or `audit` (they are not in this folder anyway). Set
  `PYTHONDONTWRITEBYTECODE=1`.
- **Rules:** read and write only inside this folder, except for the one interpreter above. No network, no git, no
  other agents. Do not edit the inputs.
- You do not get the run's own numbers. A frozen script compares your files with them afterwards.
