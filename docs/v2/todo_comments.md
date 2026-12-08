# TODO comments of the package

The `TODO` comments of `src/pyleecan` (without `_vendor`, the `ui_*` modules and the compiled resources
`gui/resources/pyleecan_rc.py`), listed on 2026-12-08 for the task of [backlog.md](backlog.md) ("Conventions and
standards"): each one to do, to turn into a backlog task, or to delete. Nothing is changed in the code yet; the line
numbers are the ones of 2026-12-08. The `XXX` of `interfaces/femm/femm_pyleecan.py` (lines 344, 352, 353) are not
tasks: they stand for the names of FEMM parameters (`meshsize_XXX`).

Linked tasks: (S16) a task of Step 16 (unused code) of the backlog, (SE) the decision on `StressElmer`, (E) the
`MagElmer` tasks.

## electrical

| Place | TODO | Note |
|---|---|---|
| `eec_scim.py:104` | utilize loss models instead here | the iron loss resistance from the loss models of the magnetic model |
| `eec_scim.py:170`, `174`, `198`, `202` | `comp_inductance_leakage_ANL` / `_FEA` of the slots (commented calls) | methods which do not exist: analytical or FEA slot leakage inductances, or delete the comments |
| `eec_scim.py:241`, `571` | `Rfe = 1e12`: calculate (or estimate at least) | iron loss resistance not computed (no iron losses in the circuit) |
| `eec_scim.py:609`, `610` | fix for a single time value; RMS instead of mean flux linkage | `_comp_Lm_FEA` neighbourhood (S16: unfinished since v1) |

## gui

| Place | TODO | Note |
|---|---|---|
| `dialog/d_machine_setup/d_machine_setup.py:156` | handle material data ("connect", set new material) | material library of the setup dialog |
| `widgets/class_tree_widget.py:31` | all classes | the tree shows the base classes only |
| `widgets/w_mesh_solution/w_mesh_solution.py:87` | `renum()`: a bug? the mesh should already be renumbered | check whether the mesh reaching the widget is renumbered, then remove the call |
| `widgets/w_table_data/w_table_data.py:118` | type check | values typed in the table not checked |
| `widgets/w_table_parameter_edit/w_table_parameter_edit.py:14` | QTableWidget for Excel-like editing | wish |
| `widgets/w_table_parameter_edit/w_table_parameter_model.py:26` | better highlight of non editable cells | wish |
| `widgets/w_tree_edit/tree_edit_model.py:176` | checks of `index` and `parent`, row count tests | tests of the tree model |
| `widgets/w_tree_edit/tree_edit_model.py:280` | only ndarrays with more than 2 dimensions | which arrays get a node |
| `widgets/w_tree_edit/w_tree_edit.py:31` | keep the default / user width of the tree view | wish |
| `widgets/w_tree_edit/w_tree_edit.py:126` | another widget for lists of non primitive types (DataND) | wish |

## interfaces

| Place | TODO | Note |
|---|---|---|
| `elmer/elmer_results.py:62` | allow relative path | |
| `elmer/elmer_results.py:80` | try to load names first | column names of the Elmer results |
| `elmer/elmer_results_vtu.py:64` | maybe convert to MeshMat before | |

## loss

| Place | TODO | Note |
|---|---|---|
| `loss_model_bertotti.py:332` | `XXX`: hysteresis loss formula in time domain, losses far too high | in `comp_loss_time`, never called (S16) |

## machine

| Place | TODO | Note |
|---|---|---|
| `cond_type13.py:195`, `229` | `plot`, `plot_schematics` not written (`pass`) | CondType13 drawn nowhere |
| `end_winding_circ.py:58`, `116`; `end_winding_rect.py:108` | utilize the coil pitch of swat_em | coil pitch from the winding instead of the parameters |
| `end_winding_circ.py:129` | better approximation from tooth / slot width for tooth coil windings | |
| `lamination.py:967` | `comp_point_ref`: account for slots, notches and ventilations | the reference point of the lamination ignores them |
| `lam_slot_multi.py:113` | compute the symmetry of LamSlotMulti | returns 1 (no periodicity) |
| `lam_slot_wind.py:736` | implement the end winding length (enforced length) | |
| `lam_slot_wind.py:902` | polar equivalent for the ventilations? | |
| `lam_squirrel_cage.py:271` | `Lewout` 0 for a molded cage; `comp_length()` to account for the skew shape | bar length |
| `machine.py:981` | polar frame | |
| `winding_sc.py:13` | docstring: no elementary circuits, every bar its own current | `comp_connection_mat` of the squirrel cage |

## magnetics

| Place | TODO | Note |
|---|---|---|
| `magnetics.py:782` | store other outputs in lists | outputs of the slices other than the arrays |
| `mag_elmer.py:1232` | load the air gap flux density | (E) |
| `mag_elmer.py:1254` | compute all time steps at once in Elmer | (E) |
| `mag_elmer.py:1260`, `1263` | run the solver in parallel / normal | (E) |
| `mag_elmer.py:1267`, `1272`, `1277`, `1390` | functions for the outputs (flux linkage...) | (E) |
| `mag_elmer.py:1404` | store other Elmer outputs in out_dict | (E) |
| `mag_femm.py:845` | inconsistency for multi-lamination machines | |

## mechanics (SE)

| Place | TODO | Note |
|---|---|---|
| `stress_elmer.py:277` | getting the magnet materials is inconvenient | |
| `stress_elmer.py:302` | check anisotropy | material of the magnets |
| `stress_elmer.py:447` | `draw_GMSH` with `sym_r > sym`? | |
| `stress_elmer.py:565` | utilize the 'translation' dict | |
| `stress_elmer.py:663`, `690` | contacts not implemented | the contact pairs of the decision (SE) |
| `stress_elmer.py:709` | holes which are not air not stored | |
| `stress_elmer.py:792` | remove the unknown / unused physical groups | |
| `stress_elmer.py:978` | test that the entities are not in surf or part of other entities | |
| `stress_elmer.py:1002` | check if the holes are included | |

## mesh

| Place | TODO | Note |
|---|---|---|
| `mesh_mat.py:82` | `clear_element` not implemented (`NotImplementedError`) | (S16) |
| `mesh_mat.py:258` | first check if the point is outside the mesh | `find_element` / interpolation |
| `mesh_mat.py:379` | `get_element_area`: several element types (indices) | |
| `mesh_solution.py:892` | check the field size and axes | |
| `mesh_vtk.py:153` | `gauss_point=None` for the quadratic lines | |
| `ref_line3.py`, `ref_quad4.py`, `ref_quad9.py`, `ref_triangle6.py` (lines 34, 52/54, 57/59, 83/85, 101/103, 106/108) | shape functions, `get_ref_point`, `is_inside`, `jacobian`... return None | (S16: "Not implemented (None)") |
| `ref_segment_p1.py:169` | return the distance to the element from a different method | |
| `ref_triangle3.py:221` | assumes the points are in the same z plane | |
| `solution_data.py:110` | missing SciDataTool syntax to return the proper axis size | |

## optimization, output, scidatatool, simulation, slot

| Place | TODO | Note |
|---|---|---|
| `optimization/opti_gen_alg_nsga2_deap.py:561` | allow redefining the mutators of set variables | |
| `output/out_loss_model.py:313` | time dependent version | loss density over time (S16: `comp_loss_time`) |
| `output/out_mag.py:629` | multi stator / lamination | |
| `output/xoutput.py:294` | colormap of the graphical chart of pyleecan | |
| `scidatatool/utils/nudft_functions.py:50` | criteria to have only positive frequencies, or about 50 % negative ones | |
| `scidatatool/utils/nudft_functions.py:98` | check the axes to perform an ifft if space and frequency sampling match | |
| `simulation/input_current.py:203` | merge `Is_harm` and `Is_fund` | |
| `slot/hole_m57.py:151` | create the surfaces of all the cases | |
| `slot/hole_m57.py:318` | correct the TX index of `vent_label` | |
| `slot/hole_m_lsrpm.py:678` | schematics: W1, W2 not shown | |
