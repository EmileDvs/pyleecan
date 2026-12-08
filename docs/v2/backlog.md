# Backlog of v2

The tasks left before the release of v2.0.0. The plan is [phase2_release.md](phase2_release.md); what
v2 changes compared with v1.5.2 is in the [CHANGELOG](../../CHANGELOG.md). The tasks done, with the
findings and the reasons of the decisions, are in [backlog_archive.md](backlog_archive.md) (frozen on
2026-12-02) and in the git history.

A task done leaves this file: its change goes to the CHANGELOG when a user sees it.

## Decisions for the maintainer

- [ ] Steinmetz coefficients fitted on the loss data of the lamination of `SCIM_5kw_Zaheer`: `alpha_f` 0.13 and
      `alpha_B` 0.98 (usually about 1 and 2); summed over the harmonics of each slice, the rotor core loss at slip 0
      is 175 W (2.7 W from the flux density averaged along z before 2026-12-07; `test_femm_loss_scim_lut_univ`):
      the data of the material or the bounds of the fit to check.
- [ ] Sign of the nodal forces of `ForceTensor`: the code gives the opposite of the analytical values of its v1
      test; then `test_force_tensor.py` (FEMM, skipped): it plots the forces and their differences with the
      reference but compares nothing (the masks of the nodes above 0.1 % of the maximum force, never used, deleted
      2026-12-08): an assert to write with the sign.
- [ ] `StressElmer` (the former `StructElmer`; 3 tests skipped; runs up to `process_mesh`): the contacts (`paired_bnds` of `gen_case`) and the
      mesh sizes name lines which the geometry does not have since v1 (`Magnet_0_Top`, `Hole_0_Left`...): contact
      pairs to define again (lines shared by a magnet and the lamination, per hole type), no reference for the
      stresses. Disk test: `SlotM11(H0=0)` is refused, another way to define a rotor without magnets.
- [ ] Results of the solve of `EEC_SCIM` (`I1`, `I2`, `U1`, `U2`, `If`, `Im`): kept as fields of the circuit
      (audit of the None, D, 2026-12-05). `output.elec.eec` is the solved circuit at the operating point, and
      `OutElec` already gets `Id`/`Iq`/`Ud`/`Uq`/`Ir`; moving them would add fields to `OutElec` for the SCIM
      only (or an `OutInternal` child) and change the files of the circuit. To decide if `OutElec` should hold
      every result of the solve.

## Step 11: FEMM 5.0

- [ ] Trial on macOS (`macos_build.sh` of FEMM), Python 3.11 to 3.13. Linux: done (CI job `femm`).
- [ ] FEMM 4.2 kept until then only to check that both give the same outputs; removed for the release, with its
      handler (`femm_handler.py`, COM) and the Lua scripts.
- [ ] Benchmark v1 (FEMM 4.2) against v2 (FEMM 5.0), the time gained on use cases: air gap flux density, flux
      linkage, mesh import, look-up tables with losses (`tools/benchmark`; phase2_release.md Step 11).
- [ ] Guide of the users: installation of FEMM 5.0 (next to 4.2: for the user only), files of FEMM 4.2 (they open in
      5.0), links of the messages of the GUI (`s_simu.py`: download page of FEMM 4.2).
- [ ] Python 3.11 on Linux aborts at its exit after the 8 GUI FEMM tests run together (`bool_dealloc`: a C extension
      releases `True` or `False` once too often while the objects left are freed; not with 3.12+, nor with each test
      file alone). Contained in the tests (`os._exit` in `pytest_unconfigure`, `tests/conftest.py`). Left: free each
      group of objects (matplotlib, PyVista, caches) at the end of the session to find the extension; a GUI user on
      3.11 and Linux may see the abort when pyleecan ends.
- [ ] Binding of FEMM 5.0 (`FemmSession`, one object by connection) for `_FEMM5Handler` when it is on PyPI: its module
      is also named `femm` (as pyfemm), and its answers are read by `eval` (a text with `i` is changed).

## Step 12: tests, non-regression and validation

The tasks are in [phase2_release.md](phase2_release.md). Left for the next session (2026-12-02):

- [ ] Gaps of [coverage.md](coverage.md): machine types without a library machine (`MachineDFIM`, `MachineSRM`,
      `MachineUD`); the 6 `comp_loss_time` of the loss models (about 220 lines, never called since `LossFEA` was
      removed) and `LossModelWinding` (used nowhere): to delete, or to call from the loss models.
- [ ] CI: the job `femm` runs all the non-regression FEMM tests of `tests/src_pyleecan` (81 tests, 4 min on
      Windows, of which about 95 s for the FEMM 4.2 variants of `test_mag_femm_parallel`, gone at the release);
      its duration on Linux measured.
- [ ] Validation cases (`tests/validation`) listed with what they compare to; their rework and the files of
      `tests/to_check`: maintainer. The skipped loss cases (`test_femm_jaguar_i_pace`, `test_femm_loss_pmsm_prius`,
      `test_loss_dq_prius`, 6 tests) still build `Loss(is_get_meshsolution=..., Tsta=...)`, refused since the loss
      models went to the physical models (2026-12-07): `Electrical.loss_dict` (Joule, `Tsta`) and
      `Magnetics.loss_dict` (cores, proximity, magnets), as `test_femm_loss_spmsm_18s16p`, when they run again. The magnetic cases
      without a check (`test_femm_skew`, `test_compare_kmesh`, `test_em_bh_model_001`, `test_agsf_slotless`: figures
      only; `test_femm_torque`: its Syr-e curve plotted, 4 of its points checked by `test_mag_femm::test_synrm_torque`
      since 2026-12-08): a check, or deleted.
- [ ] Test modules named after the module they test, `test_<module>[_<feature>].py`
      (`tests/conventions/test_test_names.py`; 87 renamed, 2026-12-02). Left, in `TO_RENAME` of the test: the
      tests over several modules, to split or rename: `core` (11: `test_every_class`, `test_save_load`,
      `test_compare`, `test_copy`, `test_library`...), `machine` (`test_containers`, `test_lam_meth`, `test_lsrpm_plot`,
      `test_plot_axis`, `test_resistance_inductance`, `test_wind_schematics`), `slot` (`test_implicit_none_returns`,
      `test_plot_schematics`, `test_rounding`), `vendor/test_vendor`. The GUI tests apart (their own layout).
- [ ] Tests of the interfaces, one file per module (done for `femm`: `test_femm_handler`, `test_femm5_handler`,
      `test_handlers`, `test_femm_pyleecan`, and with FEMM `test_femm_pyleecan_draw`, `_materials`, `_solver`):
      `elmer`, `gmsh`, `pyvista` (no test of its own).
- [ ] `MagFEMM.is_save_meshsolution_as_file` (set by the GUI only) and `Magnetics.is_current_harm` (read nowhere):
      delete or apply.
- [ ] LSRPM_001 at no load: a mean torque of 9.65 N.m at every rotor position (both torque methods, its symmetry
      and the whole machine alike), 0 with an infinite permeability: a torque without current averages to zero, to
      explain (`tools/femm/troubleshooting.md`, "Open").
- [ ] Redundant or outdated tests (audit of 2026-12-02, `tests/` without `validation` and `to_check`), to delete,
      merge or give a check:
  - **Tests with nothing checked** (88, figures or a run only; GUI apart): the plots of `machine`
    (`test_winding_plot` 10, `test_schematics_machine_dimensions` and `_mag` 7, `test_wind_schematics` 3,
    `test_notch_even_dist_plot`, `test_conductor_plot_schematics`, `test_machine_lspm`, `test_lsrpm_plot`, `test_machine_img`), of `slot`
    (`test_plot_schematics`, `test_slot_lsrpm_plot` 5, `test_hole_lsrpm` 3: mass, surface and volume printed
    only, `test_hole_convention` 3, `test_slot_16_plot`, `test_hole_50_plot`, `test_rounding`), of `mesh`
    (`test_mesh_solution_plot_contour`, `_plot_mesh`, `_plot` 4), of `scidatatool`
    (`plot/test_plot_2d_octave`, `test_data_nd_export`, `utils/test_conversions::test_noct`,
    `test_data_nd_axes_request::test_request_sum`), `gmsh` (4), `import_data/test_import_gen_pwm::testDPWM`, `test_import_mesh_unv`, `machine/test_machine_review::
    test_check*` (2). The plots: one figure test per plot method (a file written, its count), the others
    deleted; the computations (`test_hole_lsrpm`): a recorded value.
  - **Same bodies**: the template of the analytical methods (value of the case, numerical method of `Slot` or
    `Hole`) is in `slot/test_slot_analytical.py` since 2026-12-08 (505 checks, the `CHECKED` table and `CASES`
    of each `test_*_meth.py`; 170 test methods removed). Left: `build_geometry_active` (17 files, labels and
    positions of the winding surfaces), `comp_mec_radius` (8 identical); `test_hole_m52r_meth` repeats
    `test_hole_m52_meth` (and `test_comp_surface_r`).
  - **Overlapping files**: `interfaces/gmsh/test_gmsh_pyleecan_3d` and `_2d` (no check, 4 machines);
    `core/test_save_load_array`, `core/test_copy` (`test_copy_out`, docstring "the compare method") next to
    `test_save_load` and `test_every_class`; the `*_review.py` files left (written during the switch: `core/test_output_review`, `electrical`, `machine`, `mesh`,
    `slot`, and 3 of the GUI; `geometry`, `core/test_small_packages`, `motorcad` split on 2026-12-08):
    their tests to the file of the module they test.
  - **Outdated**: `slot/test_plot_schematics::test_slotCirc_old` ("old H0 definition" of v1);
    `mechanics/test_stress_elmer` (3 skipped):
    finish or delete;
    `TODO`s left in the tests (`test_get_data_along` 2 discrepancies, `test_slice` `'X<2'` error,
    `test_import_mesh_unv` mixed elements, `test_lam_slot_wind_meth` assert commented, `test_elmer_result_load_data`,
    `test_struct_elmer`): solved or turned into tasks.

## Step 13: look-up tables

The tasks are in [phase2_release.md](phase2_release.md) (MTPA, tutorials, tolerance of `test_LossFEMM_Prius`
with FEMM 5.0, `OutElec.Pj_losses` after the losses split between the electrical, magnetic and mechanical models).

Rework of the look-up tables, before the release (maintainer, 2026-12-02):

- **SCIM from a slip table given by hand** (2026-12-07): `test_femm_loss_scim_lut_univ.py::test_FEMM_loss_SCIM_with_param`
  (skipped) gives 142 Arms and 15.6 kW of stator Joule losses at its first point (202.5 V, 728.7 rpm, slip 0.284),
  where its parameters say 9 A, 24.6 N.m, 50 W (MotorAnalysis): its equivalent circuit (`R2` 1.4 µOhm, `L2` 44 nH,
  `Lm_table` times 10) to set from the machine (with the decision on `OutElec` and the `EEC_SCIM` solve), then the
  parameters as references. v1 printed the losses, asserted nothing.
- **Validation case: losses between the points of a coarse table** (2026-12-07; postponed by the maintainer: a
  validation case in `tests/validation/`, not a fix). `MagLUTdq` gives the losses of FEMM at the points of the
  table; between them, on the 5 x 5 table of `tests/validation/test_efficiency_map.py` (Prius, 229 Arms; at -117.7,
  18.9 Arms and 6000 rpm, 40 time steps), the stator core losses of FEMM are 1287 W, 883 W from the interpolated mesh
  solution ("mesh", -31 %), 1504 W from the interpolated loss coefficients ("coeff", +17 %). The case: the methods
  ("mesh", "coeff", spline interpolation of the coefficients) against FEMM, by the coarseness of the dq grid and the
  time steps of the table (rotor core 24 W at 40 steps, 331 W at 120).
- **`type_torque="model"` and `solution_list` with Elmer** (2026-12-07): tested with FEMM (Step 13 of
  [phase2_release.md](phase2_release.md)); with `MagElmer` (torque of the rotor group, a label missing from the
  Elmer results) to run where Elmer is installed.
- **Operating points solved by `ElecLUTdq`** (done 2026-12-06: `ElecLUTdq.solve` in `run`, `comp_OP` without
  simulation, check simulations of the losses with "efficiency"; `MagLUT` on `Magnetics.run`; `LUTdq` the
  interpolation only). Left: the largest torque of a speed is searched again by each `solve` (`UseCaseMTPA` asks a
  fraction of it: 2 searches a point, milliseconds); a generator (a negative torque or power; done 2026-12-07:
  tested on a table with negative Iq, an error without, its efficiency; `Input.is_generator` not read by
  `ElecLUTdq`); the torque ripple a limit of the search (done 2026-12-07: `Tem_rip_max`, interpolated in
  the ripples of the table, of the grid of the skewed machine for a skew), not an objective; the check simulations copy the input (PWM included: slow with PWM).
- **Skewed machine with `MagLUTdq` and `ElecLUTdq`** (done 2026-12-06: slice by slice from a table without skew, currents turned by p delta, times shifted by delta / rotor speed, Fourier interpolation in time; `ElecLUTdq` on the grid of the skewed machine, `MagLUTdq.get_skew_grid`; `LUTdq.angle_skew_max` and the grid of `UseCaseLUTdq` widened for it, the table computed without skew; 2026-12-07: the mesh solution of each slice, the losses the mean of the losses of the slices, `loss/utils/slices.py`). Left: the mesh solution of a slice is on the mesh of the table, its rotor not turned by the shift of the slice (the values of the elements are right, the plots of the rotor of a slice show it at the position of the table); `UseCaseLUTdq` widens the grid for the skew: the outer points of the grid of the skewed machine (`get_skew_grid`) are extrapolated, out of the currents asked; the search of `ElecLUTdq` spans the widened grid (limited by `Irms_max`); `ElecLUTdq` interpolates the grid of the skewed machine (the table resampled at its dq currents), `MagLUTdq` the table at the currents of each slice: 3 % apart between the points of the 3 x 3 Prius table, equal at them; `ElecLUTdq` takes the slices of `Magnetics` by default (not `Nslices_enforced` of the magnetic model of the simulation); the accuracy is the one of the grid in Id, Iq (Prius 3 x 3 table at 50/100 A steps: 3.5 % on the torque).
- **Multi-simulations in processes** (done 2026-12-07: `VarSimu.nb_worker`, `simulation/utils/parallel.py`; spawn
  processes, the simulations sent once to each with the table written once, the `__main__` of the user not
  imported, the outputs sent back with the table as a reference; one after the other with MagFEMM and MagElmer, or
  objects which can not be sent). MTPA with all the losses, 350 points, 6 physical cores: 15.5 s, 7.0 s with 4
  processes, 6.6 s with 8 (79.5 s before the copies sharing the table, the vectorized node coordinates, the fit cache
  of the core loss models and the parser of the indices). Left:
  - The speed-up stops at about 6 processes (memory bound: a step takes 42 ms alone, 75 ms with 6 processes), and
    each process takes 1.3 s to start (imports, the 34.5 MB of the simulations): worth it above about 50 points.
  - `VarOpti` (NSGA-II of `optimization/`): the individuals of a generation are evaluated one after the other. A pool
    kept for the whole optimization would fit, but the objective, constraint and preprocessing functions are the
    user's (`eval_func`, functions of `__main__`), sent by reference to their module: with processes, the
    script needs `if __name__ == "__main__":` (its module imported by the processes) or the functions given by their
    source (`SourceFunction`). To decide with the maintainer (2.1).
  - (`UseCase.nb_worker`, and the defaults from the cores of the computer done 2026-12-07: `MagFEMM` the logical
    ones, `VarSimu` the physical ones above 5 s of simulations, `_core/cpus.py`.) `MagElmer.nb_worker` (MPI
    processes of ElmerSolver) kept at 1: its default to measure where Elmer is installed (physical cores expected).
- **File holding a `LossFEA`** (2026-12-07): its conversion to the loss models of the physical models keeps the models
  and their groups, not `LossFEA.is_dynamic` nor its own temperatures (`Tsta`, `Trot`; the models take the ones of
  the simulation): to convert too, or to say in the message of the conversion.
- **Temperatures of the magnetic losses** (2026-12-04, to confirm with the maintainer): `Magnetics.comp_losses`
  gives the loss models the temperature of the magnets (`T_mag`) for the rotor, and the one of the windings of the
  electrical model (`simu.elec.Tsta`, 20 degrees Celsius without it) for the stator (proximity losses). The loss
  models take `Tsta` and `Trot` in place of the `Loss` object (they only read its temperatures; the checks of
  `is_get_meshsolution` removed: `Output.get_frame_meshsolution` checks the mesh solution).

## Steps 9, 14, 15: documentation, use cases, mechanical model

The tasks are in [phase2_release.md](phase2_release.md) (proposals of the maintainer, 2026-12-02). Decided: Sphinx
(`autosummary`, `napoleon`, PyData theme, MyST optional), marimo, use cases as callable Python objects on generic
classes shipped with the package, Step 15 before the release.

- [ ] Sphinx pages to bring in line with the README (2026-12-05, left for later by the maintainer):
      `developer/setup.md` (clone URL "to be defined", setup per system, VS Code, ruff format exclusions now in
      `pyproject.toml`, ty only), `developer/new_class.md` (outdated; order of the methods: special, public, then private), the docstring convention (Attributes section
      only, units last).
- [ ] README: a short presentation and summary of the main use cases and features of pyleecan 2 (the section
      "Origin and Current Status of the Project" of v1 was removed by the maintainer, 2026-12-05), once the use
      cases (Step 14) and the documentation (Step 9) are done.

## Step 16: unused code

Each item deleted, or wired and tested when it is a feature to keep (Step 16 of the plan). Found by the audit of
the fields accepting None (2026-12-05) and before.

- [ ] [coverage.md](coverage.md): the 37 functions never used (`VectorField.change_periodicity`,
      `DataND.compare_*_along`, `has_period`...): delete or test (the gaps of the tests: Step 12).
- [ ] Fields never computed nor read: `OutElec.Arms`, `OutElec.Erms`, `OutLossModel.loss_data`,
      `DataKeeper.physic`.
- [ ] Fields read but never computed: `OutGeoLam.per_t`, `OutGeoLam.is_antiper_t` (one reading each),
      `OutLossModel.loss_model` (never set by the loss models).
- [ ] Parameters never applied: `MagElmer.rotor_dxf` and `stator_dxf` (only `MagFEMM` passes its own on);
      `VarSimu.post_keeper_postproc_list` passed to the generated simulations but applied nowhere found (a bug if it
      is a feature: its post-processings never run).
- [ ] Two parameter studies without any check (`test_agsf_rag_variation.py`, `test_compare_rag_var.py`): delete, or
      keep as examples.
- [ ] `EEC_SCIM._comp_Lm_FEA`: unfinished in v1 (`NotImplementedError`): finish or delete (`EEC_LSRPM` deleted
      2026-12-02).
- [ ] Not implemented (None): `jacobian`, `get_ref_point` of `RefLine3`, `RefQuad4`, `RefQuad9`, `RefTriangle6`.

## Bugs and small fixes

- [ ] Summaries of functions and methods over several lines (PEP 257: one line, the details in a paragraph after
      it): the classes are checked (`test_docstrings.py`); 339 functions rewritten on 2026-12-08 (first sentence as
      summary, the rest in a paragraph); 179 left, whose first sentence is over 120 characters (ruff D205: 184), to
      rewrite by hand, then the same check (D205 in the rules of ruff).

- [ ] Slots and holes with a null dimension accepted by `check()` but not drawn (2026-12-08; the quotes of the
      schematics are fixed: a line of null size is not plotted). Each dimension of `ge=0` set to 0 on a lamination
      (internal and external), `check()` passed, then `plot_schematics()`: the geometry fails (degenerate lines,
      intersections not found) for HoleM51, HoleM54 (Alpha0, H0, H1, W0), HoleM57 (H2, W0, W4), HoleMLSRPM (R1, W0),
      SlotCirc (W0), SlotM10/M11 (H0, H1, W0, W1), SlotM12 (H1, W1), SlotM13/M15 (W1), SlotM14 (H1, Rtopm, W1),
      SlotM16 (W0), SlotM18 (H0), SlotM19 (H0, W0, W1), SlotW10 (H2, W0), SlotW12 (H0), SlotW13 (H2, W2, W3),
      SlotW14 (H0, H1, H3, W0), SlotW15 (H0, H1, H2, R1, R2, W0), SlotW16 (H0, H2, R1, W0), SlotW21 (H0, W2),
      SlotW22/W24 (H2), SlotW26 (W0), SlotW28 (H3, R1, W0), SlotW61 (W2), SlotWLSRPM (H2, R1), VentilationPolar
      (W1), VentilationTrap (W1, W2). For each: refused by `check()` (`gt=0`) or the null line dropped (as
      `SlotW30`); the defaults of some classes (M10, M11, M19, W14, W15, M51, M54) do not fit a lamination of
      Rint 0.02 m and Rext 0.1 m (the probe, not a bug).
- [ ] `MagElmer`: the phases D to F (more than 3 phases) get body forces 8 to 13, which are never written (only A to
      C): an error of Elmer (v1 too).
- [ ] `Machine.check` refuses 5 of the 37 machines of the library (`REFUSED` in
      `tests/src_pyleecan/machine/test_machine_check.py`, 2026-12-08): `SCIM_006` and `SCIM_L2EP_48s_2p` (ring larger
      than the bore of the stator), `SPMSM_LamSlotMultiWind` (magnets which touch), `LSPM_001` and `SCIM_010` (stator
      winding without conductor: the abstract `Conductor`, no mass nor resistance; the wires to choose): machine or
      check to review.
- [ ] GUI: `WGuiOption.change_matlib_dir` calls `DMatLib.load_mat_ref` and `add_machine_mat`, which do not exist (v1
      too).
- [ ] GUI: `PWSlotUD` and `PHoleMUD` (shape from a file, no field) edit the object of the machine, not a draft.
- [ ] pyleecan -> Motor-CAD conversion (left for later, 2026-12-01): error without frame or shaft, empty dimensions
      (`SPMSM_020`, `SPMSM_skew`), materials not converted (`Convert.select_material_rules` skips them).

## Conventions and standards

Suggested on 2026-12-05 after the review of the conventions (lint rules widened, extras, minimum versions).

- [ ] `BLE001` in the GUI (114 `except Exception`, exempted in `pyproject.toml`: the GUI shows the error of any
      computation): the handlers which only show "?" or swallow the error could name the exceptions expected.

Second review (2026-12-05), counts without `_vendor` and the `ui_*` modules:

- [ ] `ruff format` of `tutorials` (done 2026-12-08 for `tests`, `tools`, `docs` but `docs/v2`: one commit in
      `.git-blame-ignore-revs`, checked by the CI and pre-commit).
- [ ] CI: `permissions: contents: read` in `tests.yml` (default token rights today), actions pinned by SHA (updated by
      Dependabot), `zizmor` (workflow audit) in the lint job.
- [ ] Sphinx: `intersphinx` (numpy, scipy, pydantic, matplotlib), `nitpicky` (cross-references not found are silent
      today), a `linkcheck` job.
- [ ] Type hints before the release: 1355 parameters and 868 return types missing in `src` (ruff `ANN`); target: the
      public API fully typed (`tests/data/public_api.txt` shows the types).
- [ ] Tests: `pytest-xdist` (parallel runs), `xfail_strict = true`, branch coverage.
- [ ] 103 `TODO` comments in 43 modules of the package, linked to no task: each one done, a backlog task, or deleted.
- [ ] Spelling checked (`typos` or `codespell` in pre-commit), `.gitattributes` cleaned (`export-ignore` of v1,
      unused by `uv_build`; `* text=auto`).
- Style rules not planned (low value, many changes): `SIM` (679), `RET` (507), `C4` (561), `ARG` (748 unused
  arguments, mostly interface methods: Step 16 may use them), `G003`/`G004` (54 log messages built before the call),
  `NPY002` (6 legacy `np.random`), `PT` (236, of which 129 `assert a and b`).
- Lint rules not planned: `PTH` (pathlib, 1100, churn without bugs), complexity (`PLR09xx`), `E501` (the formatter
  handles the code; long docstrings), `ERA001` (1871 blocks of commented code: removed package by package with the
  cleanup of Steps 16 and 17).

## Release

- [ ] `README.md`: maintenance notice, installation (Python 3.11 to 3.14, PySide6, extras; the warning on Python 3.11
      and PySide2 is wrong), new documentation in place of the pyleecan.org links, FEMM 5.0 (Linux), ruff badge
      instead of black, migration from v1 (`GUIDE.md`), tutorials, roadmap.
- [ ] Benchmark of v2 against v1 before the release (2026-12-05), to check the claims of the CHANGELOG
      (Performance): the real speed gains and the memory, on named cases kept in `tools/benchmark` so that they
      can be run again.
      - Speed of whole use cases, not only the overhead of pyleecan (imports, objects, files): a FEMM simulation of
        the Toyota Prius with losses, a look-up table and its MTPA, a sweep of operating points; v1 with FEMM 4.2,
        v2 with FEMM 4.2 then 5.0, so that the gain of the rewrite and the one of FEMM 5.0 are told apart.
      - Memory of the same cases: peak of the process (RSS) and of Python (`tracemalloc`), imports included; the
        451 MB / 1045 MB of the CHANGELOG name no simulation.
      - The gain of `_core/fast_fields.py` (second implementation of the checks of pydantic) on a real workflow (an
        optimization creating thousands of machines, the GUI): kept if it matters there, else removed.
      - Same computer, medians of several runs, versions of the libraries recorded; the CHANGELOG table and text
        updated with the results.
- [ ] Release workflow ready (`.github/workflows/release.yml`, 2026-12-05); left to the maintainer, once
      (`docs/developer/release.md`): the trusted publisher of `pyleecan` on PyPI (workflow `release.yml`,
      environment `pypi`), the environment `pypi` on GitHub, the repository enabled on Zenodo; a first pre-release
      tag (`v2.0.0a1`) to try the workflow; the private reports of vulnerabilities enabled (Settings, Security:
      `SECURITY.md` points to them).
- [ ] `CITATION.cff` (written 2026-12-05): the authors (today "Pyleecan Developers") with their ORCID, and the DOI of the
      reference article (Bonneel et al., ICEM 2020, from the v1 tutorial), to ask the maintainer.
- [ ] Tutorials rewritten for v2 (outdated, written for v1; the webinar notebooks use classes removed in v1 already).
- [ ] User documentation and release note, with the public imports; say that a file with a function given by its
      source runs it when it is loaded (as in v1).
- [ ] Migration tool published with the package (uvx path of the README); it could also remove `field=-1` in a
      constructor (same default) and report `field=None` in a required field.
- [ ] Tag `v2-before-switch` and branch `legacy` published on the main repository (pushed to the fork on 2026-11-30).
- [ ] Executables for Windows, Ubuntu and macOS (phase2_release.md Step 8): `uv sync --frozen`, then PyInstaller with a
      rewritten `tools/exe/pyleecan.spec` (paths of v1: `run_GUI.py`, `Data`; the library and `v1_imports.json` in
      its data), one build per system (a CI job each); installer format per system (Inno Setup is Windows only),
      code signing (macOS), FEMM 5.0, gmsh and PyVista binaries. Not built with `-OO` (PyInstaller
      `optimize=2`): it deletes the docstrings, and the field descriptions (GUI help texts) are read from the
      Attributes sections of the class docstrings. Test: the built application has
      `SlotW11.model_fields["W0"].description`.
- [ ] CI on macOS never run: the weekly run only happens on the default branch of the repository; run it once by hand
      (`workflow_dispatch`, or `[macos]` in a commit message).
