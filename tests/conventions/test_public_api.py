"""Public API: the one of the code is the one recorded (API policy, docs/developer/api_policy.md)."""

import difflib
import inspect
import sys
from importlib import import_module

from tests.data import REPO_DIR

sys.path.insert(0, str(REPO_DIR / "tools" / "api"))
sys.path.insert(0, str(REPO_DIR / "tools" / "release"))

from check_wheel import PACKAGES
from public_api import (
    PUBLIC_MODULES,
    RECORD,
    public_api,
    public_names,
    signature,
    type_name,
)


def test_public_api():
    """A change of the public API is recorded on purpose.

    If it fails: a name, field or method of the public API was added, renamed or removed, or its parameters changed.
    Record it (``python tools/api/public_api.py``) and say it in the CHANGELOG; after 2.0, a removal or a rename
    keeps the old name, deprecated, for at least one minor version (``pyleecan._core.deprecation``).
    """
    recorded = RECORD.read_text(encoding="utf-8").splitlines()
    current = public_api()
    diff = list(
        difflib.unified_diff(recorded, current, "recorded", "code", n=0, lineterm="")
    )
    assert not diff, (
        "Public API changed (record it: python tools/api/public_api.py):\n"
        + "\n".join(diff[:60])
    )


def test_public_api_typed():
    """Every parameter and return of the public functions and methods has a type (the editors show it)."""
    untyped = []
    for module_name in PUBLIC_MODULES:
        module = import_module(module_name)
        for name in public_names(module):
            value = getattr(module, name)
            functions = [value] if inspect.isfunction(value) else []
            if inspect.isclass(value):
                for attribute, item in vars(value).items():
                    item = getattr(item, "__func__", item)  # noqa: PLW2901
                    if not attribute.startswith("_") and inspect.isfunction(item):
                        functions.append(item)
            for function in functions:
                function_signature = inspect.signature(function)
                missing = [
                    parameter.name
                    for parameter in function_signature.parameters.values()
                    if parameter.annotation is parameter.empty
                    and parameter.name not in ("self", "cls")
                ]
                if function_signature.return_annotation is function_signature.empty:
                    missing.append("return")
                if missing:
                    untyped.append(f"{module_name}.{function.__qualname__}: {missing}")
    assert not untyped, "Types missing:\n" + "\n".join(sorted(set(untyped)))


def test_wheel_packages():
    """The check of the wheel imports every public package."""
    assert set(PACKAGES) == set(PUBLIC_MODULES) - {"pyleecan"}


def test_lines():
    """Types without modules nor metadata, parameters and returns with their types, defaults written if simple."""
    from typing import Annotated, Literal

    def function(a, b: int = 1, *args, c=None, d=[1], **kwargs):  # noqa: B006
        pass

    def keywords(self, *, lam: "list[int]", x: str | None = "text") -> float:
        return 0.0

    assert signature(function) == "(a, b: int = 1, *args, c=None, d=..., **kwargs)"
    assert (
        signature(keywords)
        == "(self, *, lam: list[int], x: str | None = 'text') -> float"
    )
    assert type_name(Annotated[float, "meta"] | None) == "float | None"
    assert type_name(list[Literal["B", "H"]]) == "list[Literal['B', 'H']]"
    assert type_name(dict[str, int]) == "dict[str, int]"
