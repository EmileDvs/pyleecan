# Troubleshooting a FEMM simulation

A guide to find why a `MagFEMM` simulation gives an unexpected result: what to compare, how to look at the model FEMM
was given (`fem_file.py`), and the causes already met, with their symptoms. Add each new case to the last section.

## 1. Look at the model

- The drawn model is saved in `<simu.path_result>/Femm/<machine name>_model.fem`
  (`output.simu.mag.get_path_save_fem(output)`), the solution of the last time step next to it (`.ans`). Without
  a sliding band the drawn file is kept as drawn (each time step turns the rotor of a copy).
- `MagFEMM(is_show_window=True, is_close_femm=False)`: FEMM shown and left open after the run (one worker:
  `nb_worker=1`).
- `fem_file.py` reads the file and checks it, without FEMM:

```
uv run python tools/femm/fem_file.py <file.fem>                   # summary: materials, labels, magnets, circuits, boundaries
uv run python tools/femm/fem_file.py <file.fem> --sym 4           # points and lines without their image (rotation 2 pi / 4)
uv run python tools/femm/fem_file.py <file.fem> --sym 4 --antiper # rotation pi / 4
uv run python tools/femm/fem_file.py <file.fem> --radius 0.014    # the lines of a circle and their boundary conditions
uv run python tools/femm/fem_file.py <file.fem> --plot geometry.png
```

  In Python: `read_fem(path)` gives the points, lines (`boundary`, `group`, `angle` of an arc), labels (`material`,
  `magdir`, `circuit`, `group`), materials and circuits; `periodicity_errors(sym, is_antiper)`,
  `lines_on_circle(radius)`, `plot(path, center, width)` (zoom).
- Periodicity of the whole machine (`is_periodicity_a=False`): the only errors expected are the nodes of the sliding
  band on its cut (at 0 and 180 deg, in the middle of the air gap) and the arcs which end there. On the model of a
  symmetry, only the items whose image is drawn are checked: the antiperiodic rotation (`--antiper`) when the
  symmetry has two periods or more.
- The circuits of the file are the ones drawn (zero currents): the currents of each time step are set afterwards.

## 2. Separate the causes

Run the variants of a `UseCaseSimu` (`tests/src_pyleecan/interfaces/femm/test_femm_pyleecan_draw.py`, `femm_case`)
and compare them with `result.compare_variants(paths)` (relative error: largest difference over the largest value of
the reference).

| Variant | Separates |
|---|---|
| `is_periodicity_a=False` against the symmetry | the drawing of the symmetry (boundary conditions, cut surfaces) |
| the four quarters of the whole machine (`B.components["radial"]` reshaped by period) | the drawing of the whole machine: it must be periodic itself |
| `type_BH_stator=2, type_BH_rotor=2` (infinite permeability), `1` (linear) | the geometry and sources from the saturation |
| `is_mmfs=False`, `is_mmfr=False` (linear iron: the fields add) | the stator from the rotor sources |
| `Kmesh_fineness`, `Kgeo_fineness` | the mesh (count the elements: `meshsolution.mesh.get_element_nb()`) |
| another machine of the same kind (`Toyota_Prius`) | the noise of the meshes: what a correct model gives |
| `PYLEECAN_FEMM=4.2` against `5.0` | the version of FEMM (same file format, same results) |

To find where a field differs from its image (the whole machine), compare each element with the element at its
rotated center (`is_get_meshsolution=True`; `B_S`: stator frame, `B_R`: rotor frame, each on its elements):

```python
import numpy as np
from scipy.spatial import cKDTree

ms = output.mag.meshsolution
centers = next(iter(ms.mesh.get_element_coordinate().values())).mean(axis=1)[:, :2]
indices, norms = [], []
for label in ("B_S", "B_R"):
    component = next(iter(ms.get_solution(label).field.components.values()))
    axis = next(axis for axis in component.axes if axis.name == "indice")
    indices.append(np.asarray(axis.get_values(), dtype=int))
    norms.append(
        np.linalg.norm(ms.get_field("indice", "component", label=label), axis=-1)
    )
z = centers[np.concatenate(indices)] @ [1, 1j]
norm = np.concatenate(norms)
rotated = z * np.exp(2j * np.pi / 4)  # one period of 4
distance, image = cKDTree(np.c_[z.real, z.imag]).query(
    np.c_[rotated.real, rotated.imag]
)
difference = np.where(distance < 3e-4, np.abs(norm[image] - norm), 0)
for k in np.argsort(-difference)[:10]:
    print(
        f"{np.degrees(np.angle(z[k])):.2f} deg, r = {abs(z[k]) * 1e3:.2f} mm: {norm[k]:.3f} T, image {norm[image[k]]:.3f} T"
    )
```

## 3. What to expect (FEMM, `Kmesh_fineness=1`)

| Comparison | Difference |
|---|---|
| symmetry against whole machine, radial air gap flux density | about 5 % at no load, 10 to 12 % at load (each its mesh; locally, where the field varies fast) |
| time periodicity (`is_periodicity_t`) on the symmetry | none (< 1e-6, both frames, losses too): the same mesh |
| time periodicity on the whole machine | about 5 % (the mesh does not repeat) |
| four quarters of the whole machine (Toyota Prius, no load) | 0.04 T |
| air gap meshed (`is_sliding_band=False`) against sliding band | about 3 % on the radial component; the tangential one, small and piecewise constant in the elements, more; a small torque (0.13 N.m of `Slotless_CEFC`) 5 to 16 % |
| two workers against one (`nb_worker`) | the precision of the solver (1e-5): a worker starts from another solution |
| the same lines drawn by two descriptions (`HoleUD` from `convert_to_UD`) | none: the same mesh |
| torque `type_torque="MST"` against `"model"` | 0.5 % |

## 4. Causes met

**The whole machine not periodic: the shaft drawn over the bore of the rotor** (fixed 2026-12-07). Symptom: the
symmetry differs from the whole machine (LSRPM_001: 7 % torque, 11 % radial flux density); the quarters of the whole
machine differ by 0.2 T; periodic with an infinite permeability, not with the B(H) curve; the elements next to the
bore of the rotor at 4.9 T, their images at 0.1 T. Found with `--radius <Rint>`: two of the eight arcs of the bore
without boundary condition, group 0. The shaft (not meshed) was drawn as a circle after the lamination: its arcs
replaced the ones of the bore, which had A = 0. Its label only is placed now.

**Linear iron on an interior magnet machine** (physical). `type_BH=1` or `2` on Toyota_Prius at no load: 0.03 T or
0.001 T in the air gap instead of 0.40 T: the bridges, not saturated, short-circuit the magnets. Linear iron on surface
magnet machines only (`SPMSM_001`, `Benchmark`).

**No sliding band on a symmetry** (refused since 2026-12-07). `is_sliding_band=False` turns the rotor groups in FEMM;
on a symmetry the rotor leaves the symmetry lines of the stator: "region has no material". `MagFEMM` raises an
`InputError` asking for `is_periodicity_a=False`.

**Variants giving the same results** (fixed 2026-12-07, `UseCaseSimu`). The variants of an axis inherited the changes
of the reference (a variant without change kept the `Kgeo_fineness` of the first one): count the elements of the meshes
to see a mesh variant applied. Results equal to 1e-12 can also be right (the same lines drawn): change the variant a
little (a magnetization turned) and check that the result moves.

**The slices of a skew** (fixed 2026-12-07, SciDataTool). The field of a step skew by `z[index]` gave the stored
pattern of the slices, not the slice asked (`DataPattern`: the indices of the whole axis). `MagFEMM.angle_rotor_shift`
is overwritten by the skew model of `Magnetics`: to simulate one slice, shift `input.angle_rotor_initial`.

**Fast draw: open winding surfaces** (fixed before). FEMM selects the lines of a surface to copy by their middle: a
winding line on a slot line (`SlotW22` with `W0 < 0.75 W2`) left the copied surfaces open. Compare with
`is_fast_draw=False`.

**A rotor from a DXF file**: its lines differ from the ones of pyleecan next to the holes: the peaks of the air gap flux
density by 10 %, the torque the same.

**FEMM 4.2 slow**: about 5 times FEMM 5.0 on the whole machine without sliding band. The version is the one of
`PYLEECAN_FEMM`, else `config_dict["MAIN"]["FEMM_VERSION"]`, else 5.0 when installed.

**A comparison passing on zeros** (2026-12-08). Without magnets (`SynRM_001`, `Railway_Traction`, `Renault_Zoe`),
the default `OPdq(Id_ref=0, Iq_ref=0)` of `femm_case` gives B = 0 everywhere: every variant agrees. Give stator
currents (`op=OPdq(N0=1000, Id_ref=-20, Iq_ref=40)`) and check that the reference field is not null
(`B.components["radial"].values.std()`), as `tests/src_pyleecan/machine/test_machine_minimum_list.py` does.

**Core losses of a skewed machine changed** (2026-12-07). Since the losses are the mean of the losses of the slices,
not the losses of B averaged along z, the core losses rise (SCIM_5kw_Zaheer: stator 190 W to 206 W, rotor 2.7 W to
176 W: averaged over the slices, B loses most of its rotor harmonics; the losses of the slices keep them). Compare a reference with
`skew=None` first; an old reference of a skewed machine is the one of B averaged.

**Where the loss models go** (since 2026-12-07). The physical models compute their own losses: the Joule model in
`Electrical.loss_dict` (with `Tsta`), the cores, proximity and magnets in `Magnetics.loss_dict`; `Loss.model_dict`
adds others after them. The core models need the mesh solution: `MagFEMM(is_get_meshsolution=True)` (no longer a
field of `Loss`). A v1 script setting `Loss(is_get_meshsolution=True)` fails on the unknown field.

**A parallel test failing once** (`nb_worker`, many FEMM programs started together by other tests): run it alone
before looking for a cause.

## 5. Open

- LSRPM_001 at no load: a mean torque of 9.65 N.m at every position (both torque methods, symmetry and whole machine
  alike), 0 with an infinite permeability. A torque without current must average to zero: to explain (the B(H) curve,
  the bore with A = 0 next to the saturated bridges of the spokes, the tangential magnetization of `HoleMLSRPM`).
