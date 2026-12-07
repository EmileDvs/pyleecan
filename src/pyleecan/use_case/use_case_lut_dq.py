from __future__ import annotations

from typing import TYPE_CHECKING, Any, Literal

import numpy as np
from pydantic import Field

from pyleecan._core.pyleecan_model import NDArray
from pyleecan.magnetics.mag_elmer import MagElmer
from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.magnetics.mag_lut_dq import _get_slice_fractions
from pyleecan.magnetics.magnetics import Magnetics
from pyleecan.output.lut_dq import LUTdq
from pyleecan.output.output import Output
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.op_dq import OPdq
from pyleecan.simulation.simu1 import Simu1
from pyleecan.simulation.var_load_current import VarLoadCurrent
from pyleecan.use_case.use_case import UseCase
from pyleecan.use_case.utils.lut import get_loss_options

if TYPE_CHECKING:
    from pyleecan.machine.machine import Machine

MagneticModel = Literal["MagFEMM", "MagElmer"]
"""Names of the magnetic models of a look-up table"""


class UseCaseLUTdq(UseCase):
    """Look-up table of a machine on a grid of dq currents.

    One magnetic simulation per (Id, Iq) (InputCurrent, VarLoadCurrent), the outputs kept (for MagLUTdq), and
    its grid (flux linkages, inductances, torque), given to ``ElecLUTdq.LUT_enforced``; values: "grid" (the
    table reduced to its grid) and the ``results``.

    The currents of each axis are given by their values (``Id``) or by their bounds and number (``Id_min``,
    ``Id_max``, ``n_Id``). Several magnetic models (``magnetic_models``) or machines: a table for each, compared.

    A machine with a rotor skew: the table is computed without the skew (one slice), for ``MagLUTdq`` and
    ``ElecLUTdq`` to apply it (each slice at the dq currents turned by p times its rotor shift): the grid is widened,
    at the steps of its edges, so that the currents asked turned by up to p times ``angle_skew_max`` stay in it, and
    the table records the angle it covers (``LUTdq.angle_skew_max``).

    Attributes
    ----------
    N0 : float, default 1000
        Speed of the simulations [rpm]
    Id : ndarray or None, default None
        D-axis RMS currents of the grid; None: given by Id_min, Id_max and n_Id [Arms]
    Id_min : float or None, default None
        Minimum d-axis RMS current of the grid (with Id_max and n_Id) [Arms]
    Id_max : float or None, default None
        Maximum d-axis RMS current of the grid [Arms]
    n_Id : int or None, default None, minimum 1
        Number of d-axis currents of the grid, from Id_min to Id_max
    Iq : ndarray or None, default None
        Q-axis RMS currents of the grid; None: given by Iq_min, Iq_max and n_Iq [Arms]
    Iq_min : float or None, default None
        Minimum q-axis RMS current of the grid (with Iq_max and n_Iq) [Arms]
    Iq_max : float or None, default None
        Maximum q-axis RMS current of the grid [Arms]
    n_Iq : int or None, default None, minimum 1
        Number of q-axis currents of the grid, from Iq_min to Iq_max
    Nt_tot : int, default 120, minimum 1
        Number of time steps of each simulation
    Na_tot : int, default 2048, minimum 1
        Number of angular steps of each simulation
    is_periodicity_t : bool, default True
        True to use the time periodicity of the machine
    is_periodicity_a : bool, default True
        True to use the angular periodicity of the machine
    magnetic_models : list of {'MagFEMM', 'MagElmer'}, default ['MagFEMM']
        Magnetic models ("MagFEMM", "MagElmer"); several: a table for each, compared
    Kmesh_fineness : float, default 1
        Fineness of the mesh of the magnetic models (1: default mesh)
    nb_worker : int, default 1, minimum 1
        Number of processes of the magnetic models
    is_get_meshsolution : bool, default False
        True to keep the magnetic fields on the mesh of each simulation (needed by the loss models on the mesh)
    is_loss : bool, default False
        True to compute the magnetic losses of each simulation (Magnetics.get_loss_models of the first machine), for the search of the operating points with the objective "efficiency" (ElecLUTdq)
    type_loss_model_core : {'Bertotti', 'Steinmetz'}, default "Steinmetz"
        Loss model of the cores (Magnetics.get_loss_models)
    is_stacking_factor : bool, default True
        True to account for the stacking factor of the laminations in the core losses
    k_hy : float or None, default None
        Hysteresis loss coefficient of the cores (None: fitted on the loss curves of the material) [W/(m3*T2*Hz)]
    k_ed : float or None, default None
        Eddy-current loss coefficient of the cores (None: fitted) [W/(m3*T2*Hz2)]
    k_ex : float or None, default None
        Excess loss coefficient of the cores, Bertotti (None: fitted) [W/(m3*T2*Hz2)]
    alpha_B : float or None, default None
        Exponent of the flux density of the core losses (None: fitted)
    alpha_f : float or None, default None
        Exponent of the frequency of the core losses, Steinmetz (None: fitted)
    k_p : float or None, default None
        Proximity loss coefficient (None: computed) [W/(m3*T2*Hz2)]
    angle_skew_max : float or None, default None, minimum 0
        Largest rotor shift relative to the stator that the table covers (its grid widened for it, the table computed without skew); None: the largest one of the rotor skews of the machines (0 without skew) [rad]
    """

    N0: float = Field(default=1000, gt=0)
    Id: NDArray | None = None
    Id_min: float | None = None
    Id_max: float | None = None
    n_Id: int | None = Field(default=None, ge=1)
    Iq: NDArray | None = None
    Iq_min: float | None = None
    Iq_max: float | None = None
    n_Iq: int | None = Field(default=None, ge=1)
    Nt_tot: int = Field(default=120, ge=1)
    Na_tot: int = Field(default=2048, ge=1)
    is_periodicity_t: bool = True
    is_periodicity_a: bool = True
    magnetic_models: list[MagneticModel] = Field(default=["MagFEMM"], min_length=1)
    Kmesh_fineness: float = 1
    nb_worker: int = Field(default=1, ge=1)
    is_get_meshsolution: bool = False
    is_loss: bool = False
    type_loss_model_core: Literal["Bertotti", "Steinmetz"] = "Steinmetz"
    is_stacking_factor: bool = True
    k_hy: float | None = None
    k_ed: float | None = None
    k_ex: float | None = None
    alpha_B: float | None = None
    alpha_f: float | None = None
    k_p: float | None = None
    angle_skew_max: float | None = Field(default=None, ge=0)

    def convert_output(self, output: Output) -> LUTdq:
        """The look-up table of the simulations of a variant, with its grid and the rotor skew it covers
        (``angle_skew_max``).

        Parameters
        ----------
        output : Output
            Output of the simulations of the grid (XOutput)

        Returns
        -------
        lut : LUTdq
            Look-up table with the outputs of its simulations and its grid
        """
        # Look-up table of the outputs of the simulations
        if isinstance(output, LUTdq):
            lut = output
        else:
            lut = LUTdq.from_object(output)

        # Reduce the simulations to the grid
        lut.comp_grid()

        # Rotor skew covered by the grid: the electrical angle of the widening / p of the machine
        lut.angle_skew_max = self._get_angle_skew_elec() / (
            lut.simu.machine.get_pole_pair_number()
        )

        return lut

    def get_axes(self) -> dict[str, dict[str, dict[str, Any]]]:
        """Comparison axes: the machines, the magnetic models (several), the axes of ``axes``.

        Returns
        -------
        axes : dict
            By axis name, the changes of the simulation by variant label
        """
        axes = super().get_axes()

        # Several magnetic models: an axis of comparison, a table for each
        if len(self.magnetic_models) > 1:
            if len(set(self.magnetic_models)) < len(self.magnetic_models):
                raise ValueError(
                    f"{self.name}: a magnetic model given twice in {self.magnetic_models}"
                )
            axes["magnetics"] = {
                name: {"mag": self.get_magnetics(name)} for name in self.magnetic_models
            }
        return axes

    def get_currents(self) -> tuple[np.ndarray, np.ndarray]:
        """RMS currents of the grid, along d and q: the values given, or their bounds and number; widened for a
        rotor skew (``angle_skew_max``): the currents asked turned by up to p times it stay in the grid.

        Returns
        -------
        Id : ndarray
            d-axis RMS currents [Arms]
        Iq : ndarray
            q-axis RMS currents [Arms]
        """
        # Currents asked along d and q
        i_d = _currents("d", self.Id, self.Id_min, self.Id_max, self.n_Id)
        i_q = _currents("q", self.Iq, self.Iq_min, self.Iq_max, self.n_Iq)

        # Largest electrical angle the dq currents of the slices are turned by (0 without skew)
        angle = self._get_angle_skew_elec()
        if angle == 0:
            return i_d, i_q

        # Corners of the rectangle of the currents asked (the extremes of a rectangle turned are at its corners)
        corners = np.array(
            [(d, q) for d in (i_d.min(), i_d.max()) for q in (i_q.min(), i_q.max())]
        )

        # Corners turned by -angle to angle
        turns = np.linspace(-angle, angle, 361)[:, None]
        i_d_turned = np.cos(turns) * corners[:, 0] - np.sin(turns) * corners[:, 1]
        i_q_turned = np.sin(turns) * corners[:, 0] + np.cos(turns) * corners[:, 1]

        # Widen the grid until it covers the turned corners
        return (
            _widen(i_d, i_d_turned.min(), i_d_turned.max()),
            _widen(i_q, i_q_turned.min(), i_q_turned.max()),
        )

    def get_machines(self) -> dict[str, Machine]:
        """Machines of the table, without their rotor skew (``UseCase.get_machines``): the skew is applied to the
        table by the models reading it, within ``angle_skew_max``.

        Returns
        -------
        machines : dict
            Machine objects (copies) by label
        """
        # Copies of the machines, their rotor skew removed (the table is computed on one slice)
        machines = super().get_machines()
        for machine in machines.values():
            machine.rotor.skew = None

        return machines

    def get_magnetics(self, name: MagneticModel) -> MagFEMM | MagElmer:
        """Magnetic model of the table, with the settings of the use case (the loss models with ``is_loss``).

        Parameters
        ----------
        name : str
            "MagFEMM" or "MagElmer"

        Returns
        -------
        mag : MagFEMM or MagElmer
            Magnetic model
        """
        # Magnetic model with the settings of the use case
        model = {"MagFEMM": MagFEMM, "MagElmer": MagElmer}[name]
        mag = model(
            is_periodicity_t=self.is_periodicity_t,
            is_periodicity_a=self.is_periodicity_a,
            Kmesh_fineness=self.Kmesh_fineness,
            nb_worker=self.nb_worker,
            is_get_meshsolution=self.is_get_meshsolution,
        )

        # Loss models of the magnetic losses of the first machine
        if self.is_loss:
            machine = next(iter(self.get_machines().values()))
            mag.loss_dict = mag.get_loss_models(
                machine=machine, **get_loss_options(self)
            )

        return mag

    def get_simu(self) -> Simu1:
        """Simulation of the grid: the currents of the grid at N0 (VarLoadCurrent, all outputs kept), the first
        magnetic model.

        Returns
        -------
        simu : Simu1
            Simulation of the table
        """
        # Operating points of the grid: (N0, Id, Iq) for each pair of currents
        i_d, i_q = np.meshgrid(*self.get_currents(), indexing="ij")
        points = np.column_stack([np.full(i_d.size, self.N0), i_d.ravel(), i_q.ravel()])

        # Simulation of the first machine, imposed currents
        simu = super().get_simu()
        simu.input = InputCurrent(
            OP=OPdq(N0=self.N0),
            Nt_tot=self.Nt_tot,
            Na_tot=self.Na_tot,
        )

        # First magnetic model (the others are an axis of comparison)
        simu.mag = self.get_magnetics(self.magnetic_models[0])

        # One simulation per operating point of the grid, all outputs kept for MagLUTdq
        simu.var_simu = VarLoadCurrent(is_keep_all_output=True)
        simu.var_simu.set_OP_array(
            points, "N0", "Id", "Iq", is_update_input=True, input_index=0, simu=simu
        )

        return simu

    def get_values(self, *, output: Output) -> dict[str, Any]:
        """The table reduced to its grid ("grid": LUTdq without the outputs of its simulations; by variant when
        there are several) and the values asked (``results``).

        Parameters
        ----------
        output : Output
            Look-up table (LUTdq) with the outputs of its simulations; several variants: an XOutput of them

        Returns
        -------
        values : dict
            Values by name
        """

        def grid(lut: Output) -> LUTdq:
            # The table of a variant reduced to its grid
            if not isinstance(lut, LUTdq):
                raise TypeError(
                    f"The output of a UseCaseLUTdq is a LUTdq, not {type(lut).__name__}"
                )
            return lut.get_grid()

        return {"grid": self.map_variants(output, grid)} | super().get_values(
            output=output
        )

    def _get_angle_skew_elec(self) -> float:
        """Largest electrical angle the dq currents of the slices are turned by: p times ``angle_skew_max``, or
        times the largest rotor shift of the skew of each machine (``Magnetics.get_slice_model``) [rad].
        """
        # No widening asked, or no machine
        if self.angle_skew_max == 0 or not self.machines:
            return 0.0

        angle = 0.0
        # The machines with their skew (UseCase.get_machines)
        for machine in UseCase.get_machines(self).values():
            if self.angle_skew_max is not None:
                # Rotor shift given
                shift = self.angle_skew_max
            elif machine.rotor.skew is None:
                # No skew
                continue
            else:
                # Largest rotor shift of the slices of the skew
                slices = Magnetics().get_slice_model(machine=machine)
                shift = max(abs(delta) for delta, _ in _get_slice_fractions(slices))

            # Electrical angle: p times the rotor shift
            angle = max(angle, machine.get_pole_pair_number() * shift)

        return float(angle)


def _widen(values: np.ndarray, low: float, high: float) -> np.ndarray:
    """Currents of an axis with the ones added below and above, at the step of their edge (the extension of a single
    current), until low and high are covered.
    """
    values = np.sort(values)

    # Extent to cover below and above the currents
    below = values[0] - low
    above = high - values[-1]

    # Steps of the edges (a single current: the extent itself)
    if values.size > 1:
        step_low = values[1] - values[0]
        step_high = values[-1] - values[-2]
    else:
        step_low = step_high = max(below, above)

    # Number of currents to add below and above
    n_low = int(np.ceil(below / step_low - 1e-9)) if below > 0 else 0
    n_high = int(np.ceil(above / step_high - 1e-9)) if above > 0 else 0

    return np.concatenate(
        [
            values[0] - step_low * np.arange(n_low, 0, -1),
            values,
            values[-1] + step_high * np.arange(1, n_high + 1),
        ]
    )


def _currents(
    axis: str,
    values: np.ndarray | None,
    minimum: float | None,
    maximum: float | None,
    number: int | None,
) -> np.ndarray:
    """Currents of an axis of the grid: the values given, or their bounds and number (one or the other)."""
    bounds = (minimum, maximum, number)

    if values is not None:
        # Values given (not with the bounds)
        if any(value is not None for value in bounds):
            raise ValueError(
                f"I{axis} and I{axis}_min, I{axis}_max, n_I{axis} are given: give one or the other"
            )
        return np.asarray(values, dtype=float)

    # Else the bounds and the number, all of them
    if minimum is None or maximum is None or number is None:
        raise ValueError(
            f"The currents of the {axis}-axis are not set: give I{axis}, or I{axis}_min, I{axis}_max and n_I{axis}"
        )

    return np.linspace(minimum, maximum, number)
