"""Look-up tables of the studies on a table (MTPA, efficiency map): the table given in one of its forms, the magnetic
model of its losses, the steps of the simulations.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pyleecan._core.io.load import load
from pyleecan.magnetics.mag_lut_dq import MagLUTdq
from pyleecan.output.lut_dq import LUTdq

if TYPE_CHECKING:
    from pyleecan.machine.machine import Machine
    from pyleecan.use_case.use_case import UseCase


LOSS_OPTIONS = (
    "type_loss_model_core",
    "is_stacking_factor",
    "k_hy",
    "k_ed",
    "k_ex",
    "alpha_B",
    "alpha_f",
    "k_p",
)
"""Fields of a use case choosing its magnetic loss models (arguments of ``Magnetics.get_loss_models``)"""


def get_loss_options(use_case: UseCase) -> dict[str, Any]:
    """Options of the magnetic loss models of a use case (``LOSS_OPTIONS``), for ``Magnetics.get_loss_models``.

    Parameters
    ----------
    use_case : UseCase
        Use case with the fields of ``LOSS_OPTIONS``

    Returns
    -------
    options : dict
        Keyword arguments of ``Magnetics.get_loss_models``
    """
    return {name: getattr(use_case, name) for name in LOSS_OPTIONS}


def get_lut(
    name: str, *, lut_case: UseCase | LUTdq | None, lut_path: str, lut_dq: LUTdq | None
) -> LUTdq:
    """Look-up table of a study, from the one of its three forms which is given, with its grid.

    Parameters
    ----------
    name : str
        Name of the use case (in the messages)
    lut_case : UseCase or LUTdq or None
        Use case of the table, replaced by its table when the use case is called
    lut_path : str
        File of the table ("": not given)
    lut_dq : LUTdq or None
        Table

    Returns
    -------
    lut : LUTdq
        Look-up table with its grid
    """
    # Forms of the table given: exactly one
    given = [
        form
        for form, is_given in (
            ("lut_case", lut_case is not None),
            ("lut_path", bool(lut_path)),
            ("lut_dq", lut_dq is not None),
        )
        if is_given
    ]
    if len(given) != 1:
        raise ValueError(
            f"{name}: give the look-up table by one of lut_case, lut_path and lut_dq"
            f" ({', '.join(given) if given else 'none'} given)"
        )

    if lut_case is not None:
        # Use case of the table, replaced by its table when the use case is called
        if not isinstance(lut_case, LUTdq):
            raise TypeError(
                f"{name}: the table of lut_case is computed by calling the use case (use_case() or"
                f' use_case(fidelity="fast")), not by get_lut'
            )
        lut = lut_case
    elif lut_path:
        # File of the table
        lut = load(lut_path, LUTdq)
    else:
        # Table given
        assert lut_dq is not None  # The one given (checked above)
        lut = lut_dq

    # Compute the grid of the table if needed
    if lut.Id is None or lut.Iq is None:
        lut.comp_grid()

    return lut


def get_loss_mag(lut: LUTdq, *, machine: Machine, **options: Any) -> MagLUTdq:
    """Magnetic model of the table computing the magnetic losses on its mesh solutions interpolated
    (``Magnetics.get_loss_models``: cores, proximity, magnets).

    Parameters
    ----------
    lut : LUTdq
        Look-up table, with the mesh solutions of its simulations
    machine : Machine
        Machine of the simulation
    **options : Any
        Options of the loss models (``Magnetics.get_loss_models``: ``get_loss_options`` of the use case)

    Returns
    -------
    mag : MagLUTdq
        Magnetic model with its loss models
    """
    # The periodicities of the simulations of the table (their mesh solutions)
    mag_table = lut.simu.mag
    mag = MagLUTdq(
        LUT_enforced=lut,
        is_get_meshsolution=True,
        type_loss_interp="mesh",
        is_periodicity_a=getattr(mag_table, "is_periodicity_a", True),
        is_periodicity_t=getattr(mag_table, "is_periodicity_t", True),
    )
    mag.loss_dict = mag.get_loss_models(machine=machine, **options)
    return mag


def get_steps(lut: LUTdq, *, is_loss: bool) -> tuple[int, int]:
    """Time and angle steps of the simulations on a table: the ones of the table for the magnetic losses (its mesh
    solutions interpolated at the same steps), a few without (the electrical model only).

    Parameters
    ----------
    lut : LUTdq
        Look-up table
    is_loss : bool
        True when the simulations compute the magnetic losses

    Returns
    -------
    n_time : int
        Number of time steps
    n_angle : int
        Number of angular steps
    """
    input_table = lut.simu.input
    if is_loss and input_table is not None:
        return input_table.Nt_tot, input_table.Na_tot
    return 8, 64
