# Use cases

Complete studies, each a marimo notebook to run and adapt: the machines, the simulation and the results compared.
Open one with `uv run --group notebook marimo edit docs/use_cases/<name>.py` (the FEMM simulations need
[FEMM](../how_to/femm.md)).

| Notebook | Study |
|---|---|
| `ev_motors_comparison.py` | Five interior magnet motors of electric vehicles, each with its drive: torque, output power, losses and efficiency at the same operating points (`UseCaseSimu`, the machines as variants) |
| `efficiency_map.py` | Efficiency and losses of one of these motors in the torque-speed plane: its table of FEMM simulations, the MTPA, then the map (`UseCaseLUTdq`, `UseCaseMTPA`, `UseCaseEfficiencyMap`) |
| `mtpa_pmsm.py` | Maximum torque per ampere of the Toyota Prius within its voltage and current limits (`UseCaseLUTdq`, `UseCaseMTPA`) |
