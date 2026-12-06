from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from pyleecan._core.errors import InputError
from pyleecan.magnetics.mag_lut import MagLUT, _time_shift
from pyleecan.output.lut_dq import LUTdq
from pyleecan.scidatatool.utils.dqh_transformation import n2dqh
from pyleecan.simulation.op_dq import OPdq

if TYPE_CHECKING:
    from pyleecan.output.output import Output
    from pyleecan.scidatatool.data import Data


class MagLUTdq(MagLUT):
    """Magnetic model of a PMSM from a look-up table on a grid of dq currents.

    The quantities of the table (air gap flux density, winding flux linkage, torque, solutions of the mesh) are
    interpolated linearly on the grid at the dq currents of each time step (PWM currents included), the torque
    computed from the flux density (Maxwell stress tensor) or interpolated (``type_torque="model"``).

    A skewed machine from a table without skew: each slice, whose rotor is shifted by delta relative to the stator,
    is the machine without skew at the time shifted by the time the rotor takes to turn by delta, with the same
    phase currents: the dq currents of the slice are the ones of these phase currents at the electrical angle of the
    shifted time (their angle shifted by p delta).

    Constant currents at an operating point of the table: its outputs (``MagLUT``).

    Attributes
    ----------
    LUT_enforced : LUTdq or None, default None
        Look-up table on a grid of dq currents with the outputs of its simulations (``UseCaseLUTdq``)
    """

    LUT_enforced: LUTdq | None = None  # ty: ignore[invalid-mutable-override]

    def comp_weights(
        self, output: Output, *, Time: Data, delta: float = 0
    ) -> dict[int, np.ndarray]:
        """Weights of the simulations of the table at the time steps of the simulation: bilinear on the grid at the
        dq currents of each time step (``LUTdq.get_interp_weights``); constant currents at an operating point of
        the table: its simulation.

        Parameters
        ----------
        output : Output
            Output of the simulation (its stator currents)
        Time : Data
            Time axis of the simulation (its smallest period)
        delta : float
            Shift of the rotor of the slice relative to the stator (skew) [rad]: the dq currents of the phase
            currents at the electrical angle of the time shifted by the time the rotor takes to turn by delta

        Returns
        -------
        weights : dict
            Weights on the time steps (Nt,) by index of the simulation in the table
        """
        LUT = self.get_LUT()
        if not isinstance(LUT, LUTdq):
            raise InputError(
                f"MagLUTdq.LUT_enforced is a LUTdq, not {type(LUT).__name__}"
            )
        time = Time.get_values(is_smallestperiod=True)
        if delta == 0:
            Is_dqh = output.elec.get_Is(Time=Time, is_dqh=True, output=output)
            Idq = np.asarray(
                Is_dqh.get_along(
                    "time=axis_data",
                    "phase",
                    axis_data={"time": time},
                    is_squeeze=False,
                )[Is_dqh.symbol]
            )
        else:
            # Phase currents at the times of the slice, transformed at the electrical angles of the shifted times
            Is = output.elec.get_Is(Time=Time, output=output)
            Is_n = np.asarray(
                Is.get_along(
                    "time=axis_data",
                    "phase",
                    axis_data={"time": time},
                    is_squeeze=False,
                )[Is.symbol]
            )
            angle_elec = Time.normalizations["angle_elec"].normalize(
                time + _time_shift(Time, delta)
            )
            Idq = n2dqh(
                Is_n, angle_elec, is_dqh_rms=True, phase_dir=output.elec.phase_dir
            )
        Id, Iq = Idq[:, 0], Idq[:, 1]
        if np.allclose(Id, Id[0], atol=1e-6) and np.allclose(Iq, Iq[0], atol=1e-6):
            # Constant currents (no PWM): the simulation of the table at the same operating point
            index = LUT.get_index_OP(OPdq(Id_ref=float(Id[0]), Iq_ref=float(Iq[0])))
            if index is not None:
                return {index: np.ones(time.size)}
        return LUT.get_interp_weights(Id, Iq)
