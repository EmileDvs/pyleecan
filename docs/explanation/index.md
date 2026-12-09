# Explanation

What pyleecan computes and why: its models, their methods and limits, and its workflows. Each a marimo notebook to run
and vary.
Open one with `uv run --group notebook marimo edit docs/explanation/<name>.py`.

| Notebook | Subject |
|---|---|
| `skew_cogging.py` | Skew of a rotor in steps, computed slice by slice, and the cancellation of the cogging torque |
| `airgap_surface_force.py` | Airgap surface force by the Maxwell stress tensor: its dependence on the radius of the airgap, and its transfer to the stator bore (Benchmark: transferred from a coarse mesh against computed on it) |
| `bh_curve_models.py` | B(H) curve of the laminations: measured curve, analytical models and constant permeability, at no load and under load |
| `magnetostrictive_forces.py` | Magnetostrictive nodal forces (`ForceTensor`, the tensor of Vandevelde et al.): their model, on the stator of the Benchmark, against the forces computed by L. Vandevelde |
| `bayesian_optimization.py` | Surrogate-based (Bayesian) optimization simply explained: Gaussian processes, prior and posterior, exploration |
| `demagnetization.py` | Irreversible demagnetization of the magnets: the demagnetization curve of a grade, the demagnetizing field from the mesh solution of FEMM, the demagnetized area and the fall of the remanence (Prius, N42SH and N42UH at 120 °C) |
