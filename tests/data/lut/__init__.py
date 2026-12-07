"""Look-up tables of the tests, computed with FEMM once and stored reduced to their grid (for the tests without FEMM).

To compute a table again (after a change of its machine or of the magnetic model): ``save_prius_lut()``, then
check the differences (``tests/src_pyleecan/use_case/test_use_case_mtpa_prius.py::test_stored_table``).
"""

from multiprocessing import cpu_count
from pathlib import Path

from pyleecan import load
from pyleecan.output import LUTdq
from pyleecan.use_case import UseCaseLUTdq

LUT_DIR = Path(__file__).resolve().parent
"""Folder of the look-up tables of the tests"""

PRIUS_LUT_PATH = LUT_DIR / "Toyota_Prius_LUTdq.json"
"""Grid of the look-up table of the Toyota Prius (PRIUS_LUT_CASE, FEMM 5.0), 75 kB"""

PRIUS_LUT_CASE = UseCaseLUTdq(
    name="LUT_Prius",
    description="Look-up table of the Toyota Prius on a 9 x 9 grid of dq currents (FEMM), up to 200 Arms",
    machines=["Toyota_Prius"],
    Id_min=-200,
    Id_max=0,
    n_Id=9,
    Iq_min=0,
    Iq_max=200,
    n_Iq=9,
    Nt_tot=64,
    Na_tot=1600,
    nb_worker=cpu_count(),
)
"""Use case of the table of the Toyota Prius stored in PRIUS_LUT_PATH"""


def prius_lut() -> LUTdq:
    """Grid of the look-up table of the Toyota Prius, read in its file (no FEMM)."""
    return load(PRIUS_LUT_PATH, LUTdq)


def save_prius_lut() -> LUTdq:
    """Compute the table of the Toyota Prius with FEMM (PRIUS_LUT_CASE) and store its grid in PRIUS_LUT_PATH."""
    grid = PRIUS_LUT_CASE().values["grid"]
    grid.save(PRIUS_LUT_PATH)
    return grid
