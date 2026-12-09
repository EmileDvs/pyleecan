# How-to guides

Short recipes for one task each.

```{toctree}
:maxdepth: 1

modify_machine
operating_points
femm
motorcad
migration
```

Notebooks (marimo; open one with `uv run --group notebook marimo edit docs/how_to/<name>.py`):

| Notebook | Task |
|---|---|
| `skew.py` | Skew a lamination: the kinds of skew, continuous or in steps, their angles |
| `data_create.py` | Create data objects: axes and fields, periodicities, patterns, frequency domain, normalizations, components and vector fields |
| `data_slices.py` | Extract slices of a field: the syntax of the axes asked, spectra, normalizations |
| `data_plot.py` | Plot a field: along one or two axes, periods, components, slices, spectra, units, comparisons, pattern axes |
| `data_omp.py` | Recover a signal from a few samples by the Orthogonal Matching Pursuit (the extra `omp`) |
| `mesh_solution.py` | Use mesh solutions: a mesh, its groups and fields built by hand, a mesh of a file, the mesh solution of FEMM (plots, interfaces, fields extracted and computed) |
| `migration_v1.py` | Migrate files and classes of v1: `.h5` files, user classes (CSV files and methods), the scripts using them |
| `optimization_bayes.py` | Optimize with the Bayesian algorithm (`OptiBayesAlgSmoot`) and an evaluation function of your own (the test function ZDT3) |
| `multi_simulation_functions.py` | Use functions of your own in a multi-simulation: setters, data keepers, post-processings after each simulation and after all of them (a slot scaled, a GIF) |
