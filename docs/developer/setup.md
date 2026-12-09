# Setup

The project is managed with [uv](https://docs.astral.sh/uv/) (`pyproject.toml`, `uv.lock`); Python 3.11 to 3.14.

```
git clone <repository>        # Until the release, its URL is to be defined (README)
cd pyleecan
uv sync --all-extras          # Environment in .venv, with the test tools
uv run pytest tests/src_pyleecan/slot
```

| Task | Command |
|---|---|
| fast tests (as the CI) | `uv run pytest -m "not slow and not very_slow and not femm and not elmer" -n auto` |
| one Python version | `uvx --with tox-uv tox -e 3.11` |
| lint, format | `uv run ruff check`, `uv run ruff format` (the ruff of `uv.lock`; the GUI and the vendored code are not formatted, `[tool.ruff.format]` of `pyproject.toml`; the notebooks of the tutorials are formatted, not linted) |
| spelling | `uvx typos` (`_typos.toml`: files excluded, misspelled public names and domain words allowed; `uvx typos -w` fixes the unambiguous ones) |
| checks before each commit | `uvx pre-commit install` (ruff, TOML, YAML, end of files); convention tests: `uvx pre-commit run --hook-stage manual` |
| types | `uv run ty check` (the only type checker: not pyright nor Pylance) |
| documentation | `uv run --group docs sphinx-build -W -j auto docs docs/_build/html` |
| GUI | `uv run pyleecan` |
| VS Code | `uv run pyleecan workspace`: a workspace with the repository and the folder of the user |
| images of the GUI | `tools/gui/draw_*.py` (machine types, dimensions, slot schematics), then `uv run python tools/gui/compile_ui.py --resources` |

The GUI is in PySide6: the `ui_*.py` modules are compiled from the `.ui` files by `tools/gui/compile_ui.py`.

A change comes with its test, an entry in `CHANGELOG.md`, and no warning of `ruff`, `ty` or the documentation.
