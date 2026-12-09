# Coverage and unused code (2026-12-08)

Measured on `f341362be`, Windows, Python 3.14, FEMM 5.0: every test but the `very_slow` and Elmer ones
(11 553 passed). `gui/resources` and the `ui_*` modules are left out, `_vendor` too in the total. To run it again:

```
uv run pytest -m "not very_slow and not elmer" --cov=pyleecan --cov-report=html
```

## Lines run by the tests: 84 % (47 779 of 57 147)

80 % on 2026-12-02 (`03d12abe8`, 45 610 of 57 174).

| Package | Covered | Lines |
|---|---:|---:|
| `mechanics` | 17 % | 552 |
| `interfaces/elmer` | 45 % | 271 |
| `interfaces/motorcad` | 57 % | 2 001 |
| `loss` | 66 % | 986 |
| `magnetics` | 68 % | 1 606 |
| `scidatatool` | 70 % | 5 753 |
| `interfaces/pyvista` | 70 % | 70 |
| `optimization` | 72 % | 721 |
| `output` | 76 % | 1 706 |
| `post` | 78 % | 95 |
| `force` | 80 % | 266 |
| `material` | 80 % | 281 |
| `simulation` | 81 % | 2 059 |
| `electrical` | 83 % | 1 140 |
| `mesh` | 83 % | 1 592 |
| `gui` | 84 % | 10 021 |
| `machine` | 86 % | 5 741 |
| `import_data` | 86 % | 599 |
| `interfaces/femm` | 91 % | 1 133 |
| `interfaces/gmsh` | 93 % | 758 |
| `geometry` | 93 % | 1 468 |
| `_core` | 94 % | 3 122 |
| `slot` | 95 % | 14 351 |
| `use_case` | 97 % | 811 |

Why the lowest ones are low:

- `mechanics`, `interfaces/elmer`, `magnetics` (`MagElmer.solve_FEA`): Elmer is not on the computer of the
  measure, and `StructElmer` is skipped (labels of v1, backlog).
- `loss` (40 % on 2026-12-02): the `comp_loss` of the loss models run in the FEMM tests (Steinmetz, Bertotti
  since 2026-12-08, `tests/src_pyleecan/loss/test_loss_model_bertotti.py`). Left: the 6 `comp_loss_time` methods
  (about 220 lines), never called since `LossFEA` was removed, and `LossModelWinding`, used nowhere (backlog).
- `interfaces/motorcad`: conversion pyleecan -> Motor-CAD (`convert_*_to_P`), left for later.
- `scidatatool`: `VectorField.get_*_along` (4 functions, 347 lines), animations, comparisons.
- `interfaces/femm` (64 % on 2026-12-02): the pyfemm wrappers never called left `femm_handler.py`.

On 2026-12-02, functions never run by the tests but used by the package or the tutorials: 925, of which 558 in
`interfaces` (FEMM wrappers mostly) and 96 in `gui`.

## Machine types

Coverage of the machine classes and the library machines of each type (how many test and
tutorial files name them):

| Class | Coverage | Library machines (uses) |
|---|---:|---|
| `MachineIPMSM` | 84 % | Toyota_Prius (74), LSRPM_001 (5), BMW_i3 (3), Slotless_CEFC (3), Toyota_Prius_loss (3), 8 others (2 or less), IPMSM_B (0) |
| `MachineSIPMSM` | 78 % | Benchmark (15), SPMSM_001 (8), SPMSM_015 (7, external rotor), SPMSM_003 (5), Protean_InWheel (3, external rotor), 7 others |
| `MachineSCIM` | 78 % | Railway_Traction (18), AUDI_eTron (6), SCIM_006 (6), SCIM_5kw_Zaheer (3), 3 others, SCIM_5kw_Zaheer_no_skew (0) |
| `MachineWRSM` | 79 % | Renault_Zoe (3) |
| `MachineSyRM` | 52 % | SynRM_001 (7) |
| `MachineLSPM` | 46 % | LSPM_001 (4) |
| `MachineUD` | 50 % | none (built in 11 tests) |
| `MachineSRM` | 37 % | none (built in 1 test) |
| `MachineDFIM` | 32 % | none (built in 26 tests, but not simulated) |

No type is untested, but `MachineDFIM`, `MachineSRM` and `MachineUD` have no machine in the
library, and `MachineSRM` is built by one test only. `LamHoleNS` (non-salient holes, 44 %) has no
machine either. Library machines never named by a test: `IPMSM_B`, `SCIM_5kw_Zaheer_no_skew`.

### Minimum list of machines to test

The most used machine of each type, and an external rotor:

| Type | Machine | Why |
|---|---|---|
| `MachineIPMSM` | Toyota_Prius | reference of most simulations (HoleM50, SlotW11) |
| `MachineSIPMSM` | Benchmark | surface magnets, inner rotor (SlotM11, SlotW22) |
| `MachineSIPMSM`, external rotor | SPMSM_015 | most used external rotor (SlotM11, SlotW23) |
| `MachineSCIM` | Railway_Traction | squirrel cage, ventilation ducts |
| `MachineSyRM` | SynRM_001 | holes without magnets (HoleM54) |
| `MachineWRSM` | Renault_Zoe | wound rotor (SlotW60) |
| `MachineLSPM` | LSPM_001 | cage and magnets |

Their common checks: `tests/src_pyleecan/machine/test_machine_minimum_list.py` (check, masses the sum of the parts,
area of the symmetric geometry, save and load, air gap flux density of the angular periodicity with FEMM). They
found: LSPM_001 had 14 phases for 28 bars, and its stator winding no conductor (refused by `check`, backlog);
the mass of the windings of a cage includes its rings (`Mring` a part of `Mwind`).

To add for the 3 types without a library machine: a `MachineDFIM`, a `MachineSRM` and a `MachineUD`
(from the tests which build them).

## Unused code

Functions and methods whose name is used nowhere else (package, tests, tutorials): 125, all
never run by the tests. 88 are pyfemm wrappers of `femm_handler.py` (kept: whole FEMM API).
The 37 others, sorted with the maintainer (Step 16, 2026-12-09):

- Tested (they worked): `OPdq.set_U0_UPhi0`, `OPslip.set_U0_UPhi0`, `Slot.comp_height_opening`,
  `HoleMag.comp_mass_magnet_id` (fixed: it returned a volume), `HoleM52R.get_height_magnet_id`, `Bore.comp_Rmax`,
  `ImportGenVectLin.comp_step`, `XOutput.get_symbol_list`, `Winding.plot_radial` (returns its Qt chart now),
  `has_period` of `Data1D`, `DataLinspace`, `DataND`, `DataPattern`.
- Deleted: `EEC_SCIM._comp_flux_mean`, `RuleComplex._set_fct_name` (not a custom setter of its class),
  `ClassInfo.get_prop_types`, `is_complex_annotation`, `ElmerResults.load_columns` (empty),
  `MeshSolution.pop_solution`, the GUI `update_text` (`d_mat_lib.py`), `MPLCanvas.refresh_fig`,
  `SidebarWindow.close_application`, `ObjectItem.clearChildren`.
- Not unused: `Data._set_normalizations`, `DataND._set_values` (custom setters, called by name by
  `_core/custom_setters.py`), `CheckableComboBox.timerEvent` (Qt override), `qCleanupResources` (generated).
- Implemented in `DataND` and tested (2026-12-09): `VectorField.change_periodicity` (calls `DataND.change_periodicity`).
- Tested (2026-12-09): `DataND.compare_magnitude_along`, `DataND.compare_phase_along` and `compare_along` (unused as
  well), one shared private method (three copies of 70 lines before).
- Deleted (2026-12-09): `OutLoss.get_loss_density_ag`, `LUT.set_default_simulation`.
- Replaced (2026-12-09): `OutMag.get_demag` by `OutMag.comp_demagnetization` (tested on the Prius with FEMM).

Used by the tests only (34, public methods mostly): `DriveWave.get_wave`,
`EEC_PMSM.comp_torque_sync_rel`, `Machine.plot_anim_rotor`, `DataND.plot_3D_Data_Animated`,
`MeshMat.find_element`, `get_real_point` of the reference elements, `XOutput.get_pareto_index`,
`plot_fitting` of the loss models, `Slot.convert_to_SlotUD2`, `Hole.convert_to_UD`...
