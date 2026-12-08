# Writing a class

A new class is a module of its package, named after it in snake case (`SlotMine` in `slot/slot_mine.py`):

```python
from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import Field

from pyleecan.slot.slot import Slot

if TYPE_CHECKING:
    from pyleecan.machine.lamination import Lamination


class SlotMine(Slot):
    """Rectangular slot.

    Attributes
    ----------
    W0 : float, default 0.01, minimum 0
        Slot width [m]
    H0 : float, default 0.02, minimum 0
        Slot height [m]
    """

    W0: float = Field(default=0.01, ge=0)
    H0: float = Field(default=0.02, ge=0)

    def comp_surface(self, *, lam: Lamination) -> float:
        """Surface of the slot [m²]."""
        # Rectangle of the opening by the height
        return self.W0 * self.H0
```

- **Layout**: the class first (its fields, then its methods: the special ones (`__eq__`), the public ones, then the
  private ones (`_helper`), alphabetical in each group), then the functions of the module; before the class, only
  what its definition uses. A class module has no module docstring (its class describes it).
- **Fields**: a type and a default (`Field` for the limits). A field is described in the `Attributes` section of the
  class docstring only, by a short phrase without final period, its unit last in brackets (`Slot width [m]`,
  `[m or rad]` when a boolean field chooses it); no docstring below the field (the editors show the section when
  hovering it). `uv run python tools/docs/write_attributes.py` writes the first line of each field (type, default,
  limits) and keeps the descriptions; the documentation and the GUI (help texts, also in an executable) read the
  section (`tests/conventions/test_attributes_sections.py` checks that it is up to date). Another attribute of the
  class (a `ClassVar`, a constant) has a docstring on the line below.
- **Docstrings** in numpy style: one line is enough, a summary with a capital letter and a final period (the summary
  of a class is one line and describes the class, not only its name; details in a paragraph after it); a section,
  when there is one, is complete and matches the signature, without `self`.
- **Comments**: a short comment before each step of a method saying what it does physically, starting with a verb
  ("# Compute the opening angle"); the physical quantities in named variables.
- **Registration**: add the class to the `__init__.py` of its package, in the `TYPE_CHECKING` imports and in the
  call of `lazy_classes` (its name and its module), so that `from pyleecan.slot import SlotMine` works and the files
  holding it load.
- **Tests**: `tests/src_pyleecan/slot/test_slot_mine.py`; `tests/src_pyleecan/core/test_every_class.py` creates,
  copies, saves and loads every class. A public class is recorded in `tests/data/public_api.txt`
  (`uv run python tools/api/public_api.py`) and said in the `CHANGELOG.md`.

The rules are checked by the tests of `tests/conventions` (layout, docstrings, imports, containers): run them
before a commit.
