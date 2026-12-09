from __future__ import annotations

from typing import TYPE_CHECKING

from pyleecan.output.xoutput import XOutput

if TYPE_CHECKING:
    import numpy as np

    from pyleecan.electrical.eec import EEC
    from pyleecan.simulation.op import OP
    from pyleecan.simulation.op_matrix import OPMatrix


class LUT(XOutput):
    """Abstract class for Look Up Table (LUT)."""

    def get_eec(self) -> EEC | None:
        """Get the Electrical Equivalent Circuit.

        Returns
        -------
        eec : EEC
            Electrical Equivalent Circuit
        """

        # The base Simulation (a table reduced to its grid) has no electrical model
        elec = getattr(self.simu, "elec", None)
        return None if elec is None else elec.eec

    def get_index_OP(self, OP: OP, *, is_speed: bool = False) -> int | None:
        """Index of the simulation of the table at an operating point (``OP.is_same_OP``).

        Parameters
        ----------
        OP : OP
            Operating point to find
        is_speed : bool
            True to compare the speeds too (the magnetic outputs of the table hold at any speed)

        Returns
        -------
        index : int or None
            Index of the simulation in the table (None: the operating point is not in the table)
        """
        OPM = self.get_OP_matrix_obj()
        if OPM is None:
            raise ValueError(
                "The look-up table has no operating points (VarLoad.OP_matrix of its simulation)"
            )
        for index in range(OPM.get_N_OP()):
            if OPM.get_OP(index).is_same_OP(OP, is_speed=is_speed):
                return index
        return None

    def get_OP_array(self, *arg_list: str) -> np.ndarray:
        """Get the Operating Point array.

        Parameters
        ----------
        *arg_list : list
            Names of the columns ("N0", "Id", "Iq"...)

        Returns
        -------
        OP_array : ndarray
            Operating Point Matrix object
        """

        OPM = self.get_OP_matrix_obj()
        if OPM is None:
            raise ValueError(
                "The look-up table has no operating points (VarLoad.OP_matrix of its simulation)"
            )
        return OPM.get_OP_array(*arg_list)

    def get_OP_matrix_obj(self) -> OPMatrix | None:
        """Get the Operating Point Matrix.

        Returns
        -------
        OP_matrix : OPMatrix
            Operating Point Matrix object
        """

        if self.simu is None:
            return None
        var_load = self.simu.get_var_load()
        if var_load is None:
            return None
        return var_load.OP_matrix

    def get_phase_dir(self) -> int | None:
        """Return the Rotation direction of the stator phases.

        Returns
        -------
        phase_dir : int
            Rotation direction of the stator phase
        """

        return self.get_output(0).elec.phase_dir

    def is_same_OP(self, OP: OP, *, is_speed: bool = False) -> bool:
        """Whether an operating point is one of the simulations of the table (``OP.is_same_OP``).

        Parameters
        ----------
        OP : OP
            Operating point to find
        is_speed : bool
            True to compare the speeds too (the magnetic outputs of the table hold at any speed)

        Returns
        -------
        is_same : bool
            True if the table has a simulation at the operating point
        """
        return self.get_index_OP(OP, is_speed=is_speed) is not None
