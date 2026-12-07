from __future__ import annotations

from typing import Any, Literal

import numpy as np
from pydantic import Field

from pyleecan._core.io.load import load
from pyleecan._core.pyleecan_model import NDArray
from pyleecan.electrical.eec_pmsm import EEC_PMSM
from pyleecan.electrical.elec_lut_dq import ElecLUTdq
from pyleecan.magnetics.mag_lut_dq import MagLUTdq
from pyleecan.output.lut_dq import LUTdq
from pyleecan.output.output import Output
from pyleecan.output.xoutput import XOutput
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.op_dq import OPdq
from pyleecan.simulation.simu1 import Simu1
from pyleecan.simulation.var_load_current import VarLoadCurrent
from pyleecan.use_case.use_case import UseCase
from pyleecan.use_case.use_case_lut_dq import UseCaseLUTdq


class UseCaseMTPA(UseCase):
    """Maximum Torque Per Ampere of a PMSM from its look-up table.

    At each speed and load rate, an operating point without currents asking a fraction of the largest torque within
    the voltage and current limits (``ElecLUTdq.comp_OP``; the largest one at the load rate 1), solved by the
    electrical model of the table (``ElecLUTdq.solve``: the currents of the torque at the lowest current or losses)
    in one ``VarLoadCurrent``; with ``is_loss``, its magnetic model (``MagLUTdq``) computes the magnetic losses
    (``Magnetics.get_loss_models``: cores, proximity, magnets) on the mesh solutions of the table interpolated (in
    the search with the objective "efficiency": the losses of the table, ``UseCaseLUTdq.is_loss``); values: the
    currents, voltages, torque, power and Joule losses by load rate and speed, and the ``results``.

    The table is given in one of three forms: the use case computing it (``lut_case``, run first at the same
    fidelity), the file of a table (``lut_path``), or the table itself (``lut_dq``).

    Attributes
    ----------
    lut_case : UseCaseLUTdq | LUTdq or None, default None
        Use case of the look-up table, run first (replaced by its table while the use case runs); None: lut_path or lut_dq given
    lut_path : str, default ""
        File of the look-up table (JSON of a LUTdq, as saved by UseCaseLUTdq); "": lut_case or lut_dq given
    lut_dq : LUTdq or None, default None
        Look-up table of the machine; None: lut_case or lut_path given
    N0 : ndarray
        Speeds [rpm]
    load_rate : ndarray, default array([1.])
        Torques asked, as fractions of the maximum torque at each speed (1: the torque-speed curve; 0: no torque)
    Urms_max : float
        Maximum RMS phase voltage [Vrms]
    Irms_max : float
        Maximum RMS phase current [Arms]
    Tsta : float, default 20
        Average stator temperature, for the resistance of the winding [degC]
    n_interp : int, default 100, minimum 2
        Number of points of the search grid of the MTPA, shared between d and q in proportion to the table
    is_loss : bool, default True
        True to compute the magnetic losses (MagLUTdq): the table needs its mesh solutions (UseCaseLUTdq.is_get_meshsolution)
    interp_method : {'linear', 'spline'}, default "linear"
        Interpolation on the grid of the table (ElecLUTdq.interp_method)
    objective : {'torque', 'efficiency'}, default "torque"
        Point below full load: the lowest current (MTPA) or the lowest losses (ElecLUTdq.objective)
    """

    lut_case: UseCaseLUTdq | LUTdq | None = None
    lut_path: str = ""
    lut_dq: LUTdq | None = None
    N0: NDArray
    load_rate: NDArray = Field(default_factory=lambda: np.array([1.0]))
    Urms_max: float = Field(gt=0)
    Irms_max: float = Field(gt=0)
    Tsta: float = 20
    n_interp: int = Field(default=100, ge=2)
    is_loss: bool = True
    interp_method: Literal["linear", "spline"] = "linear"
    objective: Literal["torque", "efficiency"] = "torque"

    def get_lut(self) -> LUTdq:
        """Look-up table of the study, from the one of lut_case, lut_path and lut_dq which is given (lut_case
        already run by the call of the use case).

        Returns
        -------
        lut : LUTdq
            Look-up table with its grid
        """
        # Forms of the table given: exactly one
        given = [
            name
            for name, is_given in (
                ("lut_case", self.lut_case is not None),
                ("lut_path", bool(self.lut_path)),
                ("lut_dq", self.lut_dq is not None),
            )
            if is_given
        ]
        if len(given) != 1:
            raise ValueError(
                f"{self.name}: give the look-up table by one of lut_case, lut_path and lut_dq"
                f" ({', '.join(given) if given else 'none'} given)"
            )

        if self.lut_case is not None:
            # Use case of the table, replaced by its table when the use case is called
            if not isinstance(self.lut_case, LUTdq):
                raise TypeError(
                    f"{self.name}: the table of lut_case is computed by calling the use case (use_case() or"
                    f' use_case(fidelity="fast")), not by get_lut'
                )
            lut = self.lut_case
        elif self.lut_path:
            # File of the table
            lut = load(self.lut_path, LUTdq)
        else:
            # Table given
            assert self.lut_dq is not None  # The one given (checked above)
            lut = self.lut_dq

        # Compute the grid of the table if needed
        if lut.Id is None or lut.Iq is None:
            lut.comp_grid()

        return lut

    def get_simu(self) -> Simu1:
        """Simulation of the MTPA: operating points without currents, by load rate then speed, solved by the
        electrical model of the table (all outputs kept).

        Returns
        -------
        simu : Simu1
            Simulation of the MTPA
        """
        # Table and machine of the table
        lut = self.get_lut()
        machine = lut.simu.machine.model_copy(deep=True)

        # Electrical model of the table: solves the operating points within the limits
        elec = ElecLUTdq(
            eec=EEC_PMSM(Tsta=self.Tsta),
            LUT_enforced=lut,
            Tsta=self.Tsta,
            Urms_max=self.Urms_max,
            Irms_max=self.Irms_max,
            n_interp=self.n_interp,
            interp_method=self.interp_method,
            objective=self.objective,
        )

        # Magnetic model of the table for the magnetic losses (on its mesh solutions)
        mag = None
        if self.is_loss:
            # The periodicities of the simulations of the table (their mesh solutions)
            mag_table = lut.simu.mag
            mag = MagLUTdq(
                LUT_enforced=lut,
                is_get_meshsolution=True,
                type_loss_interp="mesh",
                is_periodicity_a=getattr(mag_table, "is_periodicity_a", True),
                is_periodicity_t=getattr(mag_table, "is_periodicity_t", True),
            )
            mag.loss_dict = mag.get_loss_models(machine=machine)

        # Largest torque at each speed within the limits
        largest = [
            elec.comp_OP(OPdq(N0=float(speed)), machine=machine)["Tem_av"]
            for speed in np.atleast_1d(self.N0)
        ]

        # Torques asked: fractions of the largest torque, by load rate then speed
        points = [
            [speed, load_rate * Tem]
            for load_rate in np.atleast_1d(self.load_rate)
            for speed, Tem in zip(np.atleast_1d(self.N0), largest, strict=True)
        ]

        # Simulation of the operating points without currents (solved by ElecLUTdq)
        simu = Simu1(name=self.name, machine=machine, elec=elec, mag=mag)
        # Time and angle steps: the ones of the table for the magnetic losses (its mesh solutions interpolated at
        # the same steps), a few without (the electrical model only)
        input_table = lut.simu.input
        if self.is_loss and input_table is not None:
            n_time, n_angle = input_table.Nt_tot, input_table.Na_tot
        else:
            n_time, n_angle = 8, 64
        simu.input = InputCurrent(
            OP=OPdq(N0=float(points[0][0])), Nt_tot=n_time, Na_tot=n_angle
        )

        # One simulation per (speed, torque asked), all outputs kept
        simu.var_simu = VarLoadCurrent(is_keep_all_output=True)
        simu.var_simu.set_OP_array(
            np.array(points),
            "N0",
            "Tem_av_ref",
            is_update_input=True,
            input_index=0,
            simu=simu,
        )

        return simu

    def get_values(self, *, output: Output) -> dict[str, Any]:
        """Values of the operating points by load rate and speed (n_load_rate, n_N0): "N0", "load_rate", "Id", "Iq",
        "Ud", "Uq" [Arms, Vrms], "I0", "U0" (RMS magnitudes), "Tem_av" [N.m], "Pem_av" [W], "Pj_losses" [W]; and
        the values asked (``results``).

        Parameters
        ----------
        output : Output
            Output of the simulation of the MTPA (XOutput, one output by operating point)

        Returns
        -------
        values : dict
            Values by name
        """
        if not isinstance(output, XOutput):
            raise TypeError(
                f"The output of a UseCaseMTPA is an XOutput, not {type(output).__name__}"
            )

        # Shape of the values: by load rate (rows) and speed (columns)
        load_rate = np.atleast_1d(self.load_rate)
        speeds = np.atleast_1d(self.N0)
        shape = (load_rate.size, speeds.size)

        # Values of each operating point, in the order of the simulations
        columns: dict[str, list[float]] = {
            name: []
            for name in ("Id", "Iq", "Ud", "Uq", "Tem_av", "Pem_av", "Pj_losses")
        }
        for index in range(len(output)):
            elec = output.get_output(index).elec
            op, tem_av, pem_av, pj_losses = (
                elec.OP,
                elec.Tem_av,
                elec.Pem_av,
                elec.Pj_losses,
            )
            if op is None or tem_av is None or pem_av is None or pj_losses is None:
                raise ValueError(
                    f"{self.name}: the operating point {index} has no electrical output"
                )
            for name, value in op.get_Id_Iq().items():
                columns[name].append(value)
            for name, value in op.get_Ud_Uq().items():
                columns[name].append(value)
            columns["Tem_av"].append(tem_av)
            columns["Pem_av"].append(pem_av)
            columns["Pj_losses"].append(pj_losses)

        # Reshape by load rate and speed
        values = {
            name: np.array(column, dtype=float).reshape(shape)
            for name, column in columns.items()
        }

        # RMS current and voltage
        values["I0"] = np.hypot(values["Id"], values["Iq"])
        values["U0"] = np.hypot(values["Ud"], values["Uq"])

        # Speed and load rate of each point
        values["N0"] = np.broadcast_to(speeds, shape).copy()
        values["load_rate"] = np.broadcast_to(load_rate[:, None], shape).copy()

        return values | super().get_values(output=output)
