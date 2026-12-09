# Tests

`tests/` mirrors the repository:

| Folder | Content |
|---|---|
| `src_pyleecan/<package>` | unit and non-regression tests of `src/pyleecan/<package>` (`_core`: `core`): short, the smallest simulation showing the feature, with a checked value |
| `conventions/` | rules over the whole code (layout, docstrings, imports, names) |
| `docs/` | the code of the pages of this documentation |
| `tools/`, `packaging/` | the tools (the images of the GUI drawn by `tools/gui` included), the wheel |
| `data/` | files and helpers of the tests (`from tests.data import TEST_DATA_DIR`) |

The notebooks of the documentation (marimo, `docs/getting_started`, `docs/use_cases`, `docs/how_to`, `docs/explanation`) are tested by pytest on
their own `test_` cells, not from `tests/`: `docs/conftest.py` collects them (marked `femm` when they use FEMM), and a
`test_` cell runs the use case of the notebook at the fidelity `"fast"` and checks it.

A test module is named after the module it tests: `test_<module>[_<feature>].py`
(`magnetics/test_mag_femm_parallel.py`).

## Markers

| Marker | Meaning |
|---|---|
| `slow`, `very_slow` | more than 5 s, more than 1 min |
| `femm`, `gmsh`, `elmer` | needs the program (skipped without it) |
| `gui` | test of the GUI |

The CI runs the fast tests on Windows and Linux (Python 3.11 and 3.14) and the short FEMM tests on Linux with
FEMM 5.0.

## Rules

- No window: the tests run with `MPLBACKEND=Agg` and `QT_QPA_PLATFORM=offscreen` (set by the `conftest.py` of the root).
- The tests write in `tmp_path`, never in the repository; the folder of the user is a temporary one.
- A fix comes with the test which failed before it.
- A validation case (a comparison with a publication, another code or an analytical solution) goes to the test module
  of the model it validates, with an assert against the reference; a case showing the features of pyleecan is a
  use case (marimo notebook, `docs/use_cases/`); a case giving physical insight into a model, its limits, is a marimo
  notebook documenting the model (`docs/explanation/`). Figures alone, or the values of an earlier run, are not a validation.
  A case is written as a use case with its references (`Reference`: value, tolerances, source; `check()`) or its
  variants (`compare_variants`, `check_variants`), rather than hand-written asserts.
- A test marked `xfail` which passes fails (`xfail_strict`): the mark is removed.
- In parallel: `-n auto` (pytest-xdist, as the CI; 1 min instead of 2.5 for the fast tests); not for the FEMM tests
  (one FEMM per process).

## Coverage

```
uv run pytest -m "not slow and not very_slow and not femm and not elmer" -n auto --cov=pyleecan --cov-report=html
```

The coverage counts the lines and the branches (`branch = true`). The fast tests cover 72 % (2026-12-09; 74 % of the
lines on 2026-12-05; every test but the `very_slow` ones, FEMM included: 84 % of the lines, 2026-12-08); the CI
fails below 70 % (`fail_under` of
`[tool.coverage.report]` in `pyproject.toml`, on Ubuntu with Python 3.14), raised when the coverage grows. A run of
a few tests with `--cov` reports the floor as failed: only the whole fast suite is compared with it. The coverage per
package and the code never run: `docs/developer/v2/coverage.md`.
