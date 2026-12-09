# Benchmark

`benchmark.py` times pyleecan v1 (branch `legacy`) and v2 with the same cases: see its docstring.
Results and objectives: Step 10 of `docs/developer/v2/phase2_release.md`.

`phase1_benchmark.md`: the report of Phase 1 of v2 (the two class backends built, validated against v1 and compared;
closed, not edited).

`benchmark_processes.py` (v2 only) times a multi-simulation on a look-up table, the MTPA of the Toyota Prius with all
its losses on the table of the efficiency map tutorial, one simulation after the other and in processes
(`nb_worker`), the steps of a run (`--phases`) and the profile of a few points (`--profile`): see its docstring.
`benchmark_femm_workers.py` (v2 only) times `MagFEMM` with its number of workers (FEMM instances).
