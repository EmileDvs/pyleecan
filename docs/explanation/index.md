# Models

What the models and methods of pyleecan compute, and where their limits are, each a marimo notebook to run and vary.
Open one with `uv run --group notebook marimo edit docs/models/<name>.py`.

| Notebook | Model |
|---|---|
| `skew_cogging.py` | Skew of a rotor in steps, computed slice by slice, and the cancellation of the cogging torque |
| `airgap_surface_force.py` | Airgap surface force by the Maxwell stress tensor: its dependence on the radius of the airgap, and its transfer to the stator bore |
| `bh_curve_models.py` | B(H) curve of the laminations: measured curve, analytical models and constant permeability, at no load and under load |
