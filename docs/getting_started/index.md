# Getting started

Learn pyleecan step by step: its concepts, then a first simulation, then the notebooks in order (marimo, one subject
each, on the Toyota Prius). Open one with `uv run --group notebook marimo edit docs/getting_started/<name>.py`.

```{toctree}
:maxdepth: 1

concepts
first_simulation
```

| Notebook | Subject |
|---|---|
| `01_machine.py` | Define a machine: load one of the library, or define it in a script (laminations, slots, winding, holes, materials), and what a script adds (more laminations, ducts, notches, bores) |
| `02_magnetic_simulation.py` | Magnetic simulation with FEMM as a use case: the input, the settings of `MagFEMM` (B(H) curves, periodicities, workers, mesh solution), the airgap flux density, the torque, the fields in the stator |
| `03_plots.py` | Plot the results: fields along an axis, periods, components and slices, spectra, units and normalizations, fields compared, 3D plots and 2D spectra (a load and an open circuit of FEMM, two variants of a use case) |
| `04_operating_points.py` | Set the operating points: `Id`/`Iq` or `I0`/`Phi0`, the discretization, then 13 current angles in a multi-simulation (`VarLoadCurrent`), the torque compared with the measures of Yang et al. 2013 |
| `05_electrical_model.py` | The electrical equivalent circuit (`EEC_PMSM`, its parameters from FEMM): voltages and torque of an operating point, then the torque of the circuit at the 13 current angles of Yang et al. 2013 |
| `06_forces.py` | Compute the magnetic forces: the airgap surface force of the Maxwell stress tensor after FEMM, its plots, and the torque it gives (the one of FEMM) |
| `07_losses.py` | Compute the losses: the loss models of the physical models (cores, magnets, Joule, proximity), the SPMSM of the FEMM wiki against its losses, the losses over speed and on the mesh, the Toyota Prius with loss models built from its machine |
| `08_multi_simulation.py` | Run multi-simulations: operating points (`VarLoadCurrent`, the outputs kept), a parameter sweep of the stator slot opening (the axis of a use case), and both nested (the operating points of each slot opening) |
| `09_optimization.py` | Optimize a machine: objectives, design variables, constraint, the NSGA-II solver, as the multi-simulation (`VarOpti`) of a use case, and its individuals and Pareto front |
