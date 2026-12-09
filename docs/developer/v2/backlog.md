# Backlog of v2

The tasks left before the release of v2.0.0. The plan is [phase2_release.md](phase2_release.md); what
v2 changes compared with v1.5.2 is in the [CHANGELOG](../../../CHANGELOG.md). The tasks done, with the
findings and the reasons of the decisions, are in [backlog_archive.md](backlog_archive.md) (frozen on
2026-12-02) and in the git history.

A task done leaves this file: its change goes to the CHANGELOG when a user sees it.

## Decisions for the maintainer

- [ ] **Sign of the torque against the rotation** (2026-12-09, found writing `docs/reference/conventions.md`): `Tem`
      is the torque on the rotor, counterclockwise positive (FEMM), and `Pem_av = 2 pi N0 / 60 Tem_av` takes no
      direction; by default the rotor turns clockwise (`rot_dir=-1`). On the Toyota Prius at Id = -50, Iq = 100 Arms,
      `Tem` is +29.5 N.m with the default directions and with all of them reversed (+1; the same currents and rotor
      position at t = 0): with the defaults the torque is against the rotation (a generator) while `Pem_av` is
      positive. Also, the radial flux density on the d-axis of the stator at t = 0 (the d-axis of the rotor on it) is
      -1.86 T: the first magnet "+" sends its flux inward? To decide: the meaning of `Tem` (in the direction of
      `rot_dir`?) and of `Pem_av`, the sign of the d-axis; then the conventions page says it. The equivalent circuit
      at the same point (2000 rpm, 250 A peak at 140 degrees, `docs/getting_started/05_electrical_model.py`) gives
      Ud = -201.4 V, Uq = -13.0 V: the voltage of the magnets on d, where Uq would be expected (a d-axis turned?).
- [ ] **Default of `Magnet.Lmag`: 0.95 m** (2026-12-09, found converting the tutorial of the machine): a magnet whose
      length is not given is 0.95 m long whatever its lamination (the tutorial of v1 defined the Toyota Prius with
      magnets 11 times too long: 14.0 kg instead of 1.24 kg). None already means the length of the lamination
      (`Magnet.comp_length`): None as the default? (a change of the default: CHANGELOG, files of v1 saved without
      `Lmag` load the default).
- [ ] **Tests duplicated by the test cells of the notebooks of `docs`** (2026-12-09, flagged while converting the
      tutorials; to delete or reduce once the notebooks run in the CI):
  - `electrical/test_eec_pmsm_femm.py::test_torque_yang`: its FEMM half (the torque of the Prius at 13 current angles
    within 25 N.m of Yang et al.) is `test_torque_of_yang` of `docs/getting_started/04_operating_points.py`, its
    equivalent circuit half the one of `05_electrical_model.py` (run in one process there).
  - `magnetics/test_magnetics_losses_spmsm.py::test_losses_spmsm_femm_wiki`: the losses of the SPMSM of the FEMM wiki
    against the wiki (within 10 %) are `test_losses_of_the_wiki` of `docs/getting_started/07_losses.py` (at the fidelity
    "fast", 128 time steps); its references of a v2 run (within 1 %) are not.
  - `optimization/test_var_opti.py::test_opti_varopti`: the same optimization of the Prius (2 generations of 4
    individuals, the generations and objectives of every individual checked) is `test_optimization` of
    `docs/getting_started/09_optimization.py` (a use case holding the VarOpti); its plots are checked there too.
  - `simulation/test_var_load_current.py::test_varload`: the same multi-simulation of the Prius on the current angles
    of Yang et al. (every fourth one, the data keepers of I0 and Phi0), with no reference checked.
- [ ] **`VarLoadCurrent` given to a use case with its matrix** (2026-12-09, converting the tutorial of the operating
      points): the reference simulation runs the operating point of the input, so the input needs one (the first row
      of the matrix: `InputCurrent.OP` without current fails, "InputCurrent.Is, InputCurrent.OP.Id_ref, and
      InputCurrent.OP.Iq_ref missing"); in v1, `set_OP_array(..., simu=simu)` set it. The multi-simulation could take
      the first row of its matrix itself.
- [ ] **The flux linkages of an equivalent circuit in parallel workers** (2026-12-09, converting the tutorial of the
      electrical model): a `VarLoadCurrent` of an `Electrical(EEC_PMSM(fluxlink=MagFEMM(...)))` without magnetic model
      of the simulation, in processes (`nb_worker` > 1), fails: every worker draws its flux linkages in the same files
      (`results/<machine>_FluxLinkFEMM/Femm/<machine>_model_0.fem`), locked or overwritten by the others ("meshing
      failed", "Failed to open"). With the magnetic model too (`test_torque_yang`) it passes. The notebook runs in one
      process. The notebook itself to rework with `ElecLUTdq` (maintainer, 2026-12-09).
- [ ] **Slot pitch of `Skew.rate`** (2026-12-09, converting the tutorial of the skew): its description says the stator
      slot pitch for an SCIM and the rotor slot pitch for a PMSM; `Skew.comp_angle` does the opposite (the stator for a
      PMSM, the rotor otherwise): the rate 36/28 of the SCIM of the tutorial (36 stator slots, 28 bars) gives 16.5 deg
      (36/28 rotor pitches), one rotor pitch (12.9 deg) with the description. Which one is meant? Then the code or the
      description, and `docs/how_to/skew.py` (it says what the code does).
- [ ] **A two-sided spectrum back to time** (2026-12-09, converting the tutorial of the data objects): `DataFreq` of
      the frequencies -100 to 100 Hz with 3 + 5j at -50 Hz and 3 - 5j at 50 Hz: `freq_to_time` gives 8 times over 40 ms,
      a signal of 25 Hz with a zero every other time (6, 0, -10, 0, -6...); the one-sided spectrum (0, 50, 100 Hz,
      3 - 5j at 50 Hz) gives 3 cos + 5 sin of 50 Hz over 20 ms. The same in SciDataTool (v1). The tutorial of v1 used the
      two-sided one: a two-sided spectrum to support, or to refuse with a message?
- [ ] Steinmetz coefficients fitted on the loss data of the lamination of `SCIM_5kw_Zaheer`: `alpha_f` 0.13 and
      `alpha_B` 0.98 (usually about 1 and 2); summed over the harmonics of each slice, the rotor core loss at slip 0
      is 175 W (2.7 W from the flux density averaged along z before 2026-12-07; `test_femm_loss_scim_lut_univ`):
      the data of the material or the bounds of the fit to check.
- [ ] Sign of the magnetostrictive nodal forces of `ForceTensor` to check in the article (Vandevelde et al., IEEE
      TMAG 40(2), 2004): the code takes f = div T (kept, 2026-12-09), which stretches the iron along M with the
      coefficients of the article, and the reference forces of the Benchmark of v1 have its sign
      (`force/test_force_tensor_compforce.py`, cosine 0.957 on the teeth); the analytical values of the triangle of
      v1 had the opposite sign (f = -div T), now asserted with the sign of the code. The reference
      forces (`tests/data/Benchmark_model_stator_ms.csv`) were computed by L. Vandevelde himself (Ghent University,
      first author of the article; the tutorial of v1, `docs/explanation/magnetostrictive_forces.py`): the sign of the
      code is the one of the author, the article only to confirm it.
- [ ] `StressElmer` (postponed by the user, 2026-12-09; the former `StructElmer`; 3 tests skipped; runs up to `process_mesh`): the contacts (`paired_bnds` of `gen_case`) and the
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
      `MachineUD`); the `comp_loss_time` of the loss models: see Step 13 (option of the time
      domain).
- [ ] CI: the job `femm` runs all the non-regression FEMM tests of `tests/src_pyleecan` (81 tests, 4 min on
      Windows, of which about 95 s for the FEMM 4.2 variants of `test_mag_femm_parallel`, gone at the release);
      its duration on Linux measured.
- [ ] **Airgap flux density of an eccentric rotor** (`magnetics/test_mag_femm_transform.py`, 2026-12-09): the rotor of
      SPMSM_015 translated by 75 % of the airgap (`transform_list`, value > 0) gives a weaker flux density around the
      angle 0 than around pi (ratio 0.57), not the stronger one expected on the side of the smaller airgap: the
      direction of the translation, or the circle of the centered airgap passing in the rotor there, to study (a
      notebook of `docs/explanation` on the limits of the airgap flux density, with the AGSF cases).
- [ ] **Validation of the Bayesian optimizer** (`OptiBayesAlgSmoot`, 2026-12-09): the v1 benchmarks (Binh and Korn,
      ZDT3) ran 10 or 300 starting points and 1 iteration, which is random sampling: on Binh and Korn its Pareto point
      lies 0.04 to 5 % from the front depending on the run, as random feasible points (median 2.8 %); on ZDT3 one point
      far from the front. Deleted; a case with enough iterations to show the optimization, with its spread (the fit of
      the surrogate models of smt differs between runs even with `random_state`). NSGA-II:
      `optimization/test_opti_gen_alg_nsga2_deap.py`.
- [ ] **FEMM against the subdomain model of MANATEE for `SIPMSM_001`** (armature load, inset magnets; case of v1
      deleted 2026-12-09 with its data `EM_SIPMSM_AL_001_MANATEE_SDM.mat`, in the history of git): no input fitted.
      Over the rotor positions (the field of FEMM repeats every 60 degrees), the angle origins, signs and directions,
      the largest difference stayed 40 % of the largest value (58 to 73 % at the rotor angles of v1): spikes where the
      iron between the magnets (air gap 1 mm, 8 mm above the 7 mm magnets) faces a tooth tip, at other angles and
      heights in FEMM; the harmonics 1 to 12 near those of MANATEE at 75 degrees except the 3rd (0.041 T against
      0.063). The machine and the settings are the ones of the case of 2019 (no loss in the conversions). To redo with
      the parameters of the article (A. Rahideh and T. Korakianitis, IEEE Trans. Magn. 48(10), 2012; not open
      access): its geometry against `SIPMSM_001` (slot opening, magnet arc), then a use case in
      `magnetics/test_mag_femm_compare.py`. `SPMSM_003` (load) and `SPMSM_015` (no load) fitted by their inputs and
      moved there: phases B and C swapped in the currents of `SPMSM_003`, the rotor of `SPMSM_015` at 0 given as one
      period (2 pi / 9).
- [ ] `angle_rotor_initial=0` (2026-12-09): the default of v2, replaced by `comp_angle_rotor_initial()`, where v1
      (default None) put the rotor at 0: code of v1 giving 0 gets another rotor position, silently (the cases of
      MANATEE). A None default again, or the migration tool to flag it.
- [ ] `Magnetics.angle_stator_shift` and `angle_rotor_shift` (2026-12-09): public fields, but `Magnetics.run`
      overwrites them with the skew angles of the slices (0 without skew): a value given (`angle_stator_shift=-pi / 6`
      of the SIPMSM case of v1) is ignored. Private fields, or an input applied on top of the skew.
- [ ] **The notebooks of `docs` without test cells, and their publication** (2026-12-09; every tutorial is a marimo
      notebook of `docs`, `docs/conftest.py` collects their cells `test_*`, `femm` for the ones using FEMM): the three
      use cases (`efficiency_map`, `ev_motors_comparison`, `mtpa_pmsm`: references of their studies to write) and three
      explanations (`skew_cogging`, `airgap_surface_force`, `bh_curve_models`; the validations of their models are in
      the test modules) have no test cell yet. The notebooks to publish with Sphinx (export of marimo: the pages list
      them by name today).
- [ ] LSRPM_001 at no load: a mean torque of 9.65 N.m at every rotor position (both torque methods, its symmetry
      and the whole machine alike), 0 with an infinite permeability: a torque without current averages to zero, to
      explain (`tools/femm/troubleshooting.md`, "Open").
- [ ] Redundant or outdated tests (audit of 2026-12-02, `tests/` without `validation` and `to_check`), to delete,
      merge or give a check:
  - **Found by the tests given a check** (2026-12-08; the tests with nothing checked done, the crash regressions
    apart): the third octave bands of `get_magnitude_along("freqs->1/3oct")` are 1.8 dB above the reference bands of
    the same pink noise (`tests/data/pinknoise_third_oct.npy`: which convention?), and a band without a fine-band line
    is 0 (shown 0 dB) instead of absent; `export_along("time", "order")` of a components axis without indices writes
    one curve without legend (the header without the names of the orders; `"order[0,1]"` names them).
  - **Overlapping files**: `interfaces/gmsh/test_gmsh_pyleecan_3d` and `_2d` (no check, 4 machines);
    `core/test_save_array`, `core/test_pyleecan_model_copy` (`test_copy_out`, docstring "the compare method") next to
    `core/test_saver_load` and `conventions/test_every_class` (the `*_review.py` files of the switch split on 2026-12-08 and 09).

## Step 13: look-up tables

The tasks are in [phase2_release.md](phase2_release.md) (MTPA, tutorials, tolerance of `test_LossFEMM_Prius`
with FEMM 5.0, `OutElec.Pj_losses` after the losses split between the electrical, magnetic and mechanical models).

Rework of the look-up tables, before the release (maintainer, 2026-12-02):

- [ ] **Losses over time** (`LossModel.is_time_domain`, 2026-12-09, maintainer): to validate against the frequency
      domain (the case of v1, skipped "work in progress", deleted 2026-12-09;
      Prius at 1200 rpm, Steinmetz: stator core 10.8 kW over time for 0.29 kW, the Joule losses equal).
      The cores (Steinmetz, Bertotti: `comp_loss_time`), the proximity and magnet losses to check; then the
      magnetic model could add `"H"` to its solutions when a core model computes over time.
- [ ] **`UseCaseLUTslip`** (`use_case/use_case_lut_slip.py`, maintainer 2026-12-09): the calculation of a `LUTslip`,
      as `UseCaseLUTdq` for a `LUTdq`, including the series of FEMM simulations which give the magnetizing inductance
      of the SCIM against its magnetizing current (`EEC_SCIM.Lm_table`, `Im_table`, given by hand today). The
      unfinished `EEC_SCIM._comp_Lm_FEA` (v1, `NotImplementedError`) was deleted 2026-12-09.
- **SCIM from a slip table given by hand** (2026-12-07): `test_femm_loss_scim_lut_univ.py::test_FEMM_loss_SCIM_with_param`
  (skipped) gives 142 Arms and 15.6 kW of stator Joule losses at its first point (202.5 V, 728.7 rpm, slip 0.284),
  where its parameters say 9 A, 24.6 N.m, 50 W (MotorAnalysis): its equivalent circuit (`R2` 1.4 µOhm, `L2` 44 nH,
  `Lm_table` times 10) to set from the machine (with the decision on `OutElec` and the `EEC_SCIM` solve), then the
  parameters as references. v1 printed the losses, asserted nothing.
- **Validation case: losses between the points of a coarse table** (2026-12-07; postponed by the maintainer: a
  validation case, not a fix). `MagLUTdq` gives the losses of FEMM at the points of the
  table; between them, on the 5 x 5 table of the efficiency map case of v1 (Prius, 229 Arms; at -117.7,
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

- [ ] **Physical issues of the loss tutorials** (`docs/use_cases/ev_motors_comparison.py`, `efficiency_map.py`; 2026-12-09,
      to look at with the maintainer before the release; "fast" fidelity, 250 Arms and 400 Vdc for every machine):
  - `Tesla_model_3`: phase resistance 1.08 Ohm at 20 degC (1 parallel path, 15 turns per coil, conductor of
    0.58 mm2): 281 kW of Joule losses at 250 Arms, efficiency 33 % at 2000 rpm; its winding data to check (hairpins).
  - `Stellantis_IPMSM_test`: phase resistance 5 mOhm, but 94 kW of Joule losses at 250 Arms (about 1.2 kW without
    skin effect): the skin effect factor of its winding (8 parallel paths, `type_skin_effect=1`) is about 75.
  - The rotor core and magnet losses of every machine are tiny (0.1 to 11 W at 5000 rpm, 16 time steps): to compare
    at the fidelity "full" (40 time steps) and with the frequency domain of the time steps.
  - `Jaguar_I_Pace`: 134 N.m at 250 Arms for the 348 N.m published (its drive gives more current); the drives of the
    machines to set from the published data (battery voltage, current, maximum speed; none for the Stellantis machine,
    12000 rpm for the moment).
  - The comparison imposes the current: the voltage limit of the drive is not checked (the efficiency map checks it).
  - `BMW_i3`: time periodicity 12, 16 time steps (fidelity "fast") and 1024 angle steps not divisible by it, the
    periodicity removed (slower): the steps of each machine to choose from its periodicities.

## Steps 9, 14, 15: documentation, use cases, mechanical model

The tasks are in [phase2_release.md](phase2_release.md) (proposals of the maintainer, 2026-12-02). Decided: Sphinx
(`autosummary`, `napoleon`, PyData theme, MyST optional), marimo, use cases as callable Python objects on generic
classes shipped with the package, Step 15 before the release.

- [ ] README: a short presentation and summary of the main use cases and features of pyleecan 2 (the section
      "Origin and Current Status of the Project" of v1 was removed by the maintainer, 2026-12-05), once the use
      cases (Step 14) and the documentation (Step 9) are done.

## Bugs and small fixes

- [ ] Materials of the library machines differing from the library materials of the same name (2026-12-09: 35 machines
      of 37; M19, M400-50A, Copper1, Insulator1, MagnetPrius, Magnet1, Magnet3...): the GUI shows them as "<name>_old"
      (`load_machine_materials`). Align the values (or rename the copies), then check every material as
      `test_machine_magnet_grades` does for N42SH and N42UH (`tests/src_pyleecan/core/test_load_library.py`).
- [ ] `OutMag.get_meshsolution` fails when the rotor frame keeps one time step per period (`AxisError: must provide
      delta for symmetries with one sample`; the Prius on 1/8 with `Nt_tot=8` and `is_periodicity_t`): found
      2026-12-09, `comp_demagnetization` reads the rotor frame directly.
- [ ] `MeshSolution.get_area(indices=...)` passes `indices` to `MeshMat.get_element_area`, whose argument is
      `element_indices` (TypeError; called by the removed `OutMag.get_demag` only, found 2026-12-09).
- [ ] Null dimensions, left (2026-12-09, the other cases refused or drawn): a slot without height (all its H at 0) is
      accepted as a slotless lamination but draws on the stator of `Slotless_CEFC` only (SlotM11, SlotM18), its
      schematics never; the shapes of the notches (SlotM10, SlotM11, SlotM19: a null magnet is no key) not refused,
      though a magnet slot of `H1` or `W1` of 0 draws on its schematics only (refused as a slot, not as a notch?).
- [ ] `BoreFlower` with a small `Rarc` (2026-12-09, found by the test of `Bore.comp_Rmax`): the flower arcs are only
      right for `Rarc` near the bore radius (0.8 Rbo: tips on Rbo); its default 0.01 m on a bore of 20 mm or more gives
      NaN points (`comp_flower_arc`: square root of a negative number), 0.05 m on 100 mm points inside 38 mm. A check
      of `Rarc` (range to derive), or the arcs computed for any radius.
- [ ] `MagElmer`: the phases D to F (more than 3 phases) get body forces 8 to 13, which are never written (only A to
      C): an error of Elmer (v1 too).
- [ ] `Machine.check` refuses 5 of the 37 machines of the library (`REFUSED` in
      `tests/src_pyleecan/machine/test_machine_check.py`, 2026-12-08): `SCIM_006` and `SCIM_L2EP_48s_2p` (ring larger
      than the bore of the stator), `SPMSM_LamSlotMultiWind` (magnets which touch), `LSPM_001` and `SCIM_010` (stator
      winding without conductor: the abstract `Conductor`, no mass nor resistance; the wires to choose): machine or
      check to review.
- [ ] pyleecan -> Motor-CAD conversion (left for later, 2026-12-01): error without frame or shaft, empty dimensions
      (`SPMSM_020`, `SPMSM_skew`), materials not converted (`Convert.select_material_rules` skips them).

## Conventions and standards

Suggested on 2026-12-05 after the review of the conventions (lint rules widened, extras, minimum versions).

- [ ] `BLE001` in the GUI (114 `except Exception`, exempted in `pyproject.toml`: the GUI shows the error of any
      computation): the handlers which only show "?" or swallow the error could name the exceptions expected.

Second review (2026-12-05), counts without `_vendor` and the `ui_*` modules:

- [ ] Sphinx: `intersphinx` (numpy, scipy, pydantic, matplotlib), `nitpicky` (cross-references not found are silent
      today), a `linkcheck` job.
- [ ] Type hints of the code outside the public API (internal functions, `utils`, GUI): 2026-12-09 the public API is
      fully typed; the rest where a module is edited (ruff `ANN`, not enforced). `OP.get_OP_array` and
      `OPMatrix.get_OP_array`/`set_OP_array` still accept one tuple of names (`str | tuple[str, ...]`), as the data
      queries did before 2026-12-09 (names only now).
- [ ] The `TODO` comments of the package (about 100), listed in [todo_comments.md](todo_comments.md) with the tasks
      they belong to (2026-12-08): each one done, a backlog task, or deleted.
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
