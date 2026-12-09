# CLAUDE.md

Guide to the pyleecan code base for Claude Code. Keep it up to date when the
structure changes; the plan stays in `docs/developer/v2/`.

## Project

Pyleecan (Python Library for Electrical Engineering Computational Analysis):
electrical machine design and simulation (machines, slots, windings, magnetics
with FEMM, forces, losses, mechanics, optimization, GUI in PySide6).

- Python 3.11 to 3.14 (tests: `uvx --with tox-uv tox -e 3.11`), managed with `uv` (`uv.lock`), build backend `uv_build`.
- Source in `src/pyleecan/`, tests in `tests/`, documentation and its notebooks in `docs/` (the old Jupyter
  tutorials in `tutorials/`, until they are converted).
- Pyleecan v2: the classes are pydantic models, with their methods, written by hand
  (no generator, no CSV). v1 is in the branch `legacy`.
- Plan: [docs/developer/v2/phase2_release.md](docs/developer/v2/phase2_release.md), overview
  [docs/developer/v2/roadmap.md](docs/developer/v2/roadmap.md), tasks left [docs/developer/v2/backlog.md](docs/developer/v2/backlog.md) (the `TODO` comments of
  the package: `docs/developer/v2/todo_comments.md`; a task
  done leaves it; tasks done until 2026-12-02, with their findings: `docs/developer/v2/backlog_archive.md`,
  frozen), changes for the users [CHANGELOG.md](CHANGELOG.md).
  Phase 1 is closed: do not edit `docs/developer/v2/phase1_benchmark.md`. These files name the
  paths of before the switch; old and new paths: `tools/migration/name_map.csv`.
- Documentation: Sphinx in `docs/` (`conf.py`, pages in Markdown, API generated from the docstrings by
  `autosummary`; `docs/developer/v2` is not a page), `uv run --group docs sphinx-build -W -j auto docs docs/_build/html`
  (no warning; CI `docs.yml`, GitHub Pages at a release). A field is described by hand in the `Attributes` section
  of the class docstring only (no docstring below the field: Pylance shows the section when hovering the field, a
  docstring below would show twice), ending with its unit in brackets when it has one (`Slot isthmus width [m]`,
  `[m or rad]` when a boolean field chooses it; no unit in `json_schema_extra`, read by `description_unit`);
  `tools/docs/write_attributes.py` writes the line of the field (type, default, limits: `attributes_section`,
  `_core/class_info.py`) and keeps the descriptions (checked by `tests/conventions/test_attributes_sections.py`).
  At run time the descriptions (GUI help texts, `ClassInfo`) are read from this section
  (`_core/docstring_sections.py`), not from the source. Pages written by hand: `getting_started/`,
  `how_to/`, `developer/`; their code runs in `tests/docs/test_pages.py`. Five kinds (Diataxis), one folder
  each, Markdown pages and marimo notebooks side by side (2026-12-09): `getting_started/` (learning path, in order),
  `use_cases/` (complete studies), `how_to/` (one task: a Markdown page, a notebook when the reader should try
  values), `explanation/` (models, methods and workflows: insight and limits), `reference/` (to look up: the API
  `api.md`, the conventions of signs, frames and units `conventions.md`).

## Package layout (`src/pyleecan/`)

| Folder | Role |
|---|---|
| `electrical/`, `force/`, `geometry/`, `import_data/`, `loss/`, `machine/`, `magnetics/`, `material/`, `mechanics/`, `mesh/`, `optimization/`, `output/`, `post/`, `scidatatool/`, `simulation/`, `slot/` | Classes, one module per class (`slot/slot_w11.py`); functions of the package in `<package>/utils/` (no `utils/` for all: the lowest package which needs the function, or `_core`). Labels: `machine/utils/labels.py`; schematics: `machine/utils/schematics.py`; figures: `scidatatool/plot/figure.py`, shown by `show_fig(fig)`, equal aspect with fixed limits by `set_equal_limits(ax, xlim, ylim)` (its window, or the interactive viewer of a marimo notebook; `tests/conventions/test_show_fig.py`) |
| `use_case/` | Use cases, three levels: `UseCase` the engine (machines, variants compared as a `VarParamSweep`, `fast` changes, use cases held run first, `save_path`, values asked, `Reference`s; called at a fidelity, `use_case(fidelity="fast")`, a `UseCaseResult`); a kind of study is a child which builds its simulation in its body (`UseCaseLUTdq`, `UseCaseMTPA`, `UseCaseSimu` for the others); a use case is an object of it. Changes (keyword arguments by field): `use_case/utils/changes.py`; paths read in the outputs: `use_case/utils/paths.py`; the table, loss models and steps of the studies on a table (MTPA, efficiency map): `use_case/utils/lut.py` |
| `_core/` | Base class (`PyleecanModel`), class lookup, `ClassInfo`, errors, checks, equality; `_core/config/`: paths, configuration and files of the user, loggers, colors and fonts of the plots, VS Code workspace with the user folder (`pyleecan workspace`, `vscode_workspace.py`) (public names: `definitions.py`: `DATA_DIR`, `config_dict`, `dict_2D`...); `_core/io/`: load, save, retrocompatibility |
| `interfaces/` | `femm/` (handlers of FEMM 4.2, `femm_handler.py`, and 5.0, `femm5_handler.py`; version: `handlers.py`, variable `PYLEECAN_FEMM` or `config_dict["MAIN"]["FEMM_VERSION"]`; FEMM 5.0 on Linux: `tools/femm/build_femm5_linux.sh`; a model file read and checked, the causes of wrong results met: `tools/femm/fem_file.py`, `tools/femm/troubleshooting.md`), `gmsh/`, `pyvista/`; `elmer/`, `motorcad/` (classes too, `CLASS_PACKAGES` of `_core/class_lookup.py`) |
| `gui/` | PySide6 GUI; `ui_*` compiled from the `.ui` files (`tools/gui/compile_ui.py`), images of the setup pages drawn by `tools/gui/draw_*.py` (machine types, dimensions, schematics of the slots, holes and bores), limits and help texts from the classes. Widgets in `gui/widgets`, functions in `gui/utils`. Pages on drafts (`widgets/draft_page.py`, `utils/draft.py`, `utils/float_field.py`): slots, magnets, notches, poles, holes (`sw_slot/slot_page.py`, `sm_slot/mag_page.py`, `sw_pole/pole_page.py`, `sm_hole_mag/hole_page.py`), conductors, bars, ventilations, bores, dimensions, lamination; simulation and materials checked before the run or save (`DirectDraft`) |
| `library/` | Machines and materials, read only (`DATA_DIR`; `load_machine("Toyota_Prius")`, `load_material("Copper1")`, path: `library_path("machine", "Toyota_Prius")`). Subfolders: `machine/<class without Machine>` (`ipmsm`, `scim`...), `material/<kind>` (`lamination`, `magnet`, `conductor`, `steel`, `insulator`); a name is unique in its folder (`tests/src_pyleecan/core/test_load_library.py`); the class expected types and checks the object: `load_machine("Toyota_Prius", MachineIPMSM)`, `load(path, MachineSCIM)` |
| `_vendor/` | Vendored smoot and swat_em (see `VENDORED.md`), edited as little as possible |

- Public imports (users, tutorials): `from pyleecan.slot import SlotW11`,
  `from pyleecan import load, load_machine`, `from pyleecan.errors import SlotCheckError`.
  The package itself imports from the module of the class.
- No parent links: the methods get their containers as arguments
  (`slot.comp_height(lam=lam)`, `eec.comp_parameters(machine=machine)`): keyword-only
  and required when the method always needs it, in all the classes of a family
  (`tests/conventions/test_containers.py`).
- API: `model_dump`, `model_validate`, `model_copy`, `from_object`, `save`, `==`. Conversions
  of the values: `_core/field_values.py`; what only a file accepts: `_core/loading.py`; files:
  `_core/io` (`encoding.py`, `loader.py`, `saver.py`).
- None only in the fields typed `X | None` (where None means something: not given, not computed yet); a method
  which needs the value checks it in its body, with a message saying what to do (no `needed` helper,
  `tests/conventions/test_needed.py`); a value set by the code just before: `assert x is not None  # why`; incomplete objects (loaded from a file, drafts
  of the GUI, converters) in `_core/incomplete.py`: `set_empty`, `incomplete_object`, no global switch.
- Heavy libraries: `from pyleecan._core.lazy_modules import plt` (`pv`, `pd`, `scipy_optimize`...), loaded when
  they are used (`tests/conventions/test_imports.py`). Another import inside a function says why in a comment.
- Public API (`docs/developer/api_policy.md`): the `__all__` of the public packages, recorded with their fields and
  methods in `tests/data/public_api.txt` (`python tools/api/public_api.py`, checked by
  `tests/conventions/test_public_api.py`); a change of it is said in the CHANGELOG; after 2.0 a removal or rename
  is deprecated first (`_core/deprecation.py`: `deprecated`, `warn_deprecated`), removed at the next major version.
  Release: a tag `v<version>` (`.github/workflows/release.yml`, `docs/developer/release.md`, `tools/release/`).
- Optional dependencies (extras of `pyproject.toml`: `gui`, `femm`, `mesh`, `excel`, `gif`, `motorcad`, `gmsh`,
  `optimization`, `omp`): `OptionalModule` (`_core/optional_module.py`, also in `lazy_modules`), or `missing_module` /
  `check_module`; a missing one names its extra. Only the GUI, FEMM and PyVista modules need theirs to be imported
  (`tests/packaging/test_packaging.py`); a new extra goes in `all`, the README and `docs/index.md`.
- `if TYPE_CHECKING:` holds only the imports for the types, never a name already imported at run time
  (`tests/conventions/test_type_checking_imports.py`).
- Checks of the values: `_core/fast_fields.py` without pydantic for the usual ones, same result
  (`tests/src_pyleecan/core/test_fast_fields.py`). Speed: `tools/benchmark`.

## Tests

```
uv sync --all-extras
uv run pytest tests/src_pyleecan/core tests/src_pyleecan/slot tests/src_pyleecan/machine
uv run pytest -m "not slow and not very_slow and not femm and not elmer" -n auto   # fast tests (CI), in parallel
```

- Layout: `tests/` mirrors the repository: `src_pyleecan/<package>` (mirror of `src/pyleecan`: unit and
  non-regression tests, short: the smallest simulation showing the feature, a checked value; `_core` ->
  `core`, `_vendor` -> `vendor`), `tools/` (mirror of `tools/`), `docs/` (the Python blocks of the
  pages, run in order), `conventions/` (rules over the whole code), `packaging/` (the wheel), `data/`; apart: `to_check/`
  (tests to classify, when there are some). The marimo notebooks of `docs/` are tested by
  pytest on their own `test_` cells, not from `tests/` (`docs/conftest.py` collects them, `femm` when they use FEMM;
  `testpaths` holds `docs`): a `test_` cell runs the use case of the notebook at the fidelity `"fast"` and checks it.
- Validation cases (2026-12-09; no `tests/validation`): a case validating a model goes to the test module of
  that model, with an assert against its reference (publication, other code, analytical); a case showing the features
  goes to a use case notebook (`docs/use_cases/`); a case giving physical insight into a model, its limits, goes to a marimo notebook
  documenting it (`docs/explanation/`). A case is written as a use case with its references (`Reference`, `check()`) or
  its variants (`compare_variants`, `check_variants`), not hand-written asserts. Figures only, or values of an earlier run, are not a validation.
- Names: `test_<module>[_<feature>].py`, after the module tested (`magnetics/test_mag_femm_parallel.py`,
  `scidatatool/utils/test_fft_functions.py`; `tests/conventions/test_test_names.py`).
- Markers: `slow` (5 s), `very_slow` (1 min), `femm`, `gmsh`, `elmer` (skipped without the tool),
  `gui`. The `very_slow` and `femm` tests are not the usual scope (the short `femm` ones run in the CI, Linux,
  FEMM 5.0 built from its sources).
- No window, and the folder of the user is a temporary one (`conftest.py` of the root). The tests write
  in `tmp_path` (kept for the last 3 runs in the temporary folder), never in the repository.
- Every class: `tests/conventions/test_every_class.py`. Paths in `tests/data/__init__.py`
  (`from tests.data import REPO_DIR, TEST_DATA_DIR`), shared winding matrices `tests/data/windings.py`, modules
  checked by the conventions `tests/conventions/modules.py`. `conftest.py` stays at the root of the repository (it applies to
  every test, the notebooks of `docs/` included).
- Lint: `uv run ruff check` (the ruff of `uv.lock`, also in pre-commit and the CI) (no warning; the rules in `[tool.ruff.lint]` of `pyproject.toml`, listed in the CHANGELOG, "Code quality": a new rule is added there too), `ruff format` (not the GUI; the notebooks of the tutorials formatted, not linted); spelling: `uvx typos` (`_typos.toml`: the misspelled public names and the domain words allowed; pre-commit and the CI); types: `uv run ty check`
  (no error; `_vendor` and the `ui_*` modules excluded, `[tool.ty.src]` of `pyproject.toml`). ty is the only type
  checker (not pyright/Pylance); `possibly-unresolved-reference` is an error in the whole package (Step 17).

## Migration from v1

`tools/migration/pyleecan_migration` (`pyleecan-migrate`): conversion of the user code
(`convert.py`) and of the user classes (CSV files, `classes.py`), `GUIDE.md`.
`migration_map.json` and `v1_classes.json` were written before the switch: edited by
hand when a target changes, then `python tools/migration/build_v1_imports.py` (errors of
the v1 imports, `_core/v1_imports.py`; `tests/src_pyleecan/core/test_v1_imports.py`).

## Conventions

- Class module (`slot_w11.py`: `SlotW11`): the class first (its body, then its methods: the special ones
  (`__eq__`), the public ones, then the private ones (`_helper`), alphabetical in each group), then the internal
  functions and classes of the module; before the class only what its definition or the values before it use
  (`tests/conventions/test_class_layout.py`).
- Absolute imports (`ruff` TID252, `tests/conventions/test_absolute_imports.py`),
  relative ones only in `_vendor`.
- Packages and modules in lowercase snake_case, without `_` before a number.
- Docstrings (numpy style, PEP 257): one line is enough; a summary starts with a capital letter (an identifier
  kept as written) and ends with a period (ruff D400, D403, D415; capitals of modules and classes:
  `tests/conventions/test_docstrings.py`); the summary of a class is one line (details in a paragraph after it); a
  section, if any, follows a blank line, is complete and matches the signature, without `self` or `cls` (numpydoc). A field description (`Attributes` section) is a short phrase: capital letter, no final period, the
  unit last (`Slot isthmus width [m]`, `tests/conventions/test_attributes_sections.py`). A module without classes
  has a docstring; a class module has none (its class describes it, no duplicate); a class summary describes the
  class, not only its name (`SlotW11`: its shape). Another attribute (of a module or class, constants included) has
  a docstring on the line below (hover text of the editors).
- Comments of the steps (the style of the maintainer, `output/lut_dq.py`, `electrical/elec_lut_dq.py`): in the
  code written or substantially modified, tutorials included, a short comment before each step of a function saying
  what it does physically, starting with a verb ("# Calculate voltage (Ud/Uq)", "# Interpolate the losses of the
  table"), the steps separated by a blank line; physical quantities in named variables, a one-line comment for the
  ones not obvious ("# Electrical pulsation [rad/s]"); an if/else with a comment in each branch when the branches are
  different physical cases (an inline `x if c else y` for a trivial default); no comment repeating the next line.
  No restyling of whole modules apart from a change: a module takes the style when it is next edited, in a commit of
  comments and layout only.
- A test for each fix or feature; CHANGELOG and `docs/developer/v2` up to date.
- White space or renames of whole files: commit apart, listed in
  `.git-blame-ignore-revs` (`git config blame.ignoreRevsFile .git-blame-ignore-revs`).
