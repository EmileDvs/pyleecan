from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

import numpy as np
from pydantic import Field

from pyleecan._core.errors import OPMatrixException
from pyleecan._core.pyleecan_model import NDArray, PyleecanModel
from pyleecan.simulation.op_dq import OPdq
from pyleecan.simulation.op_dqf import OPdqf
from pyleecan.simulation.op_slip import OPslip

if TYPE_CHECKING:
    from pyleecan.simulation.op import OP


class OPMatrix(PyleecanModel):
    """Define the Operating Point of a variable speed simulation.

    Attributes
    ----------
    N0 : ndarray or None, default None
        Rotor speed [rpm]
    Id_ref : ndarray or None, default None
        D-axis current rms value [Arms]
    Iq_ref : ndarray or None, default None
        Q-axis current rms value [Arms]
    Ud_ref : ndarray or None, default None
        D-axis voltage rms value [Vrms]
    Uq_ref : ndarray or None, default None
        Q-axis voltage rms value [Vrms]
    Tem_av_ref : ndarray or None, default None
        Output average electromagnetic torque [N.m]
    Pem_av_ref : ndarray or None, default None
        Output/Input average Electromagnetic Power [W]
    slip_ref : ndarray or None, default None
        Rotor mechanical slip
    is_output_power : bool, default True
        True if power given in OP_matrix is the output power, False if it is the input power
    If_ref : ndarray or None, default None
        DC rotor current [Arms]
    col_names : list, default []
        Name of the columns from set_OP_matrix
    """

    N0: NDArray | None = None
    Id_ref: NDArray | None = None
    Iq_ref: NDArray | None = None
    Ud_ref: NDArray | None = None
    Uq_ref: NDArray | None = None
    Tem_av_ref: NDArray | None = None
    Pem_av_ref: NDArray | None = None
    slip_ref: NDArray | None = None
    is_output_power: bool = True
    If_ref: NDArray | None = None
    col_names: list[Any] = Field(default_factory=list)

    _none_is_default: ClassVar[tuple[str, ...]] = ("is_output_power", "col_names")
    """Fields whose None (files of v1) is their default"""

    def get_N_OP(self) -> int:
        """Return the number of Operating point in the matrix.

        Returns
        -------
        N_OP : int
            Number of operating point in the OP_matrix
        """

        if self.N0 is not None:
            return len(self.N0)
        elif self.Id_ref is not None:
            return len(self.Id_ref)
        elif self.Ud_ref is not None:
            return len(self.Ud_ref)
        else:
            raise OPMatrixException(
                "Unable to get the size of the Operating Matrix (call set_OP_matrix first)"
            )

    def get_OP(self, index: int) -> OP:
        """Return the OP at the corresponding index.

        Parameters
        ----------
        index : int
            Index of the OP to extract

        Returns
        -------
        OP : OP
            OP object
        """

        if self.has_slip():
            OP = OPslip()
        elif self.If_ref is not None:
            OP = OPdqf()
        else:
            OP = OPdq()

        if self.N0 is not None:
            OP.N0 = self.N0[index]
        if self.Id_ref is not None and self.Iq_ref is not None:
            OP.set_Id_Iq(Id=self.Id_ref[index], Iq=self.Iq_ref[index])
        if self.Ud_ref is not None and self.Uq_ref is not None:
            OP.set_Ud_Uq(Ud=self.Ud_ref[index], Uq=self.Uq_ref[index])
        if self.Tem_av_ref is not None:
            OP.Tem_av_ref = self.Tem_av_ref[index]
        if self.Pem_av_ref is not None:
            if self.is_output_power:
                OP.Pem_av_ref = self.Pem_av_ref[index]
            else:
                OP.Pem_av_in = self.Pem_av_ref[index]
        if self.slip_ref is not None:
            OP.slip_ref = self.slip_ref[index]
        if self.If_ref is not None:
            OP.If_ref = self.If_ref[index]

        return OP

    def get_OP_array(self, *arg_list: str | tuple[str, ...]) -> np.ndarray:
        """Get the OP_matrix by identifying the columns.

        Ex: get_OP_array("N0", "Iq", "Iq", "Tem")
        get_OP_array() calls get_OP_array("N0", "Id", "Iq", "Tem", "Pem")

        Parameters
        ----------
        *arg_list : list of str
            arguments to select the OP_matrix columns name

        Returns
        -------
        OP_matrix : ndarray
            Operating point matrix with the selected columns (Array (N_OP, len(arg_list)))
        """

        # Unpack the names given as one tuple (get_OP_array(("N0", "Id")))
        names: list[str] = []
        for arg in arg_list:
            names.extend(arg if isinstance(arg, tuple) else [arg])

        # "all" returns all the columns set by the latest set_OP_array
        if len(names) == 1 and names[0].lower() in ["all", "al", "a"]:
            if self.col_names:
                names = self.col_names
            else:
                names = []
                if self.N0 is not None:
                    names.append("N0")
                if self.Id_ref is not None:
                    names.append("Id")
                if self.Iq_ref is not None:
                    names.append("Iq_ref")
                if self.Tem_av_ref is not None:
                    names.append("Tem")
                if self.Pem_av_ref is not None:
                    names.append("Pem")

        # Setup default argument (N0, Id, Iq, Tem, Pem)
        if len(names) == 0:
            if self.N0 is not None:
                names.append("N0")
            if self.Id_ref is not None:
                names.append("Id")
            if self.Iq_ref is not None:
                names.append("Iq")
            if self.Tem_av_ref is not None:
                names.append("Tem")
            if self.Pem_av_ref is not None:
                names.append("Pem")

        # Init OP_matrix
        N_OP = self.get_N_OP()
        OP_matrix = np.zeros((N_OP, len(names)))

        arg_list_lower = [arg.lower() for arg in names]
        # Conversion I0/Phi0 to Id/Iq will be done later (their columns)
        I_columns = None
        if "i0" in arg_list_lower and (
            "phi0" in arg_list_lower or "iphi0" in arg_list_lower
        ):
            I0_index = arg_list_lower.index("i0")
            if "phi0" in arg_list_lower:
                Phi0_index = arg_list_lower.index("phi0")
            else:
                Phi0_index = arg_list_lower.index("iphi0")
            I_columns = (I0_index, Phi0_index)
            names[I0_index] = "Id"
            names[Phi0_index] = "Iq"
        # Conversion U0/UPhi0 to Ud/Uq (their columns)
        U_columns = None
        if "u0" in arg_list_lower and "uphi0" in arg_list_lower:
            U0_index, UPhi0_index = (
                arg_list_lower.index("u0"),
                arg_list_lower.index("uphi0"),
            )
            U_columns = (U0_index, UPhi0_index)
            names[U0_index] = "Ud"
            names[UPhi0_index] = "Uq"

        # Set column by column according to names
        for ii in range(len(names)):
            name = _COLUMNS.get(names[ii].lower())
            if name is None:
                raise OPMatrixException(
                    "Error in OP_matrix.get_OP_array, unknown column name for index "
                    + str(ii)
                    + " in "
                    + str(names)
                )
            column = getattr(self, name)
            if column is None:
                raise OPMatrixException(
                    f"OPMatrix.{name} is not set: column {names[ii]} cannot be returned"
                )
            OP_matrix[:, ii] = column[:]

        # Conversion
        for columns in (I_columns, U_columns):
            if columns is not None:
                amplitude, phase = columns
                Z = OP_matrix[:, amplitude] + 1j * OP_matrix[:, phase]
                OP_matrix[:, amplitude] = abs(Z)
                OP_matrix[:, phase] = np.angle(Z)
        return OP_matrix

    def get_OP_list(self) -> list[OP]:
        """Return the list of Operating Point defined by the matrix.

        Returns
        -------
        OP_list : [OP]
            List of OP objects
        """

        N_OP = self.get_N_OP()

        OP_list = []
        for ii in range(N_OP):
            OP_list.append(self.get_OP(ii))

        return OP_list

    def has_Pem(self) -> bool:
        """Check if the Power column is set.

        Returns
        -------
        has_Pem : bool
            True if the Power column is set
        """

        return self.Pem_av_ref is not None

    def has_slip(self) -> bool:
        """Check if the slip column is set.

        Returns
        -------
        has_slip : bool
            True if the slip_ref column is set
        """

        return self.slip_ref is not None

    def has_Tem(self) -> bool:
        """Check if the Torque column is set.

        Returns
        -------
        has_Tem : bool
            True if the Torque column is set
        """

        return self.Tem_av_ref is not None

    def set_OP_array(
        self, OP_matrix: np.ndarray, *arg_list: str | tuple[str, ...]
    ) -> None:
        """Set the OP_matrix by identifying the columns.

        Ex: set_OP_array(OP_matrix, "N0", "Iq", "Iq", "Tem")
        set_OP_array(OP_matrix) calls set_OP_array(OP_matrix, "N0", "Id", "Iq", "Tem", "Pem")
        I0/Phi0 are converted to Id, Iq, U0/UPhi0 are converted to Ud, Uq.

        Parameters
        ----------
        OP_matrix : ndarray
            OP_matrix to set in the object
        *arg_list : list of str
            arguments to specify the OP_matrix columns name
        """

        # Work on a copy: the conversions of the columns (I0/Phi0, U0/UPhi0) must not change the array of the user
        OP_matrix = np.array(OP_matrix, dtype=float)

        # Clean previous data (keep is_output_power)
        for name, info in type(self).model_fields.items():
            if name != "is_output_power":
                setattr(self, name, info.get_default(call_default_factory=True))

        # Unpack the names given as one tuple (get_OP_array(("N0", "Id")))
        names: list[str] = []
        for arg in arg_list:
            names.extend(arg if isinstance(arg, tuple) else [arg])

        # Setup default argument (N0, Id, Iq, Tem, Pem)
        if len(names) == 0:
            N = OP_matrix.shape[1]
            if N > 0:
                names.append("N0")
            if N > 1:
                names.append("Id")
            if N > 2:
                names.append("Iq")
            if N > 3:
                names.append("Tem")
            if N > 4:
                names.append("Pem")
        if len(names) == 3 and OP_matrix.shape[1] >= 4:
            names.append("Tem")
        if len(names) == 4 and OP_matrix.shape[1] == 5:
            names.append("Pem")
        if len(names) != OP_matrix.shape[1]:
            raise OPMatrixException(
                "Error missing column name for OP_matrix.set_OP_array, "
                + str(OP_matrix.shape[1])
                + " expected "
                + str(names)
            )

        arg_list_lower = [arg.lower() for arg in names]
        # Conversion I0/Phi0 to Id/Iq
        if "i0" in arg_list_lower and (
            "phi0" in arg_list_lower or "iphi0" in arg_list_lower
        ):
            I0_index = arg_list_lower.index("i0")
            if "phi0" in arg_list_lower:
                Phi0_index = arg_list_lower.index("phi0")
            else:
                Phi0_index = arg_list_lower.index("iphi0")
            I0 = OP_matrix[:, I0_index]
            Phi0 = OP_matrix[:, Phi0_index]
            Z = I0 * np.exp(1j * Phi0)
            OP_matrix[:, I0_index] = Z.real
            OP_matrix[:, Phi0_index] = Z.imag
            names[I0_index] = "Id"
            names[Phi0_index] = "Iq"
        # Conversion I0 to Id (assume Phi0=0)
        elif "i0" in arg_list_lower and "phi0" not in arg_list_lower:
            OP_matrix = np.hstack((OP_matrix, np.zeros((OP_matrix.shape[0], 1))))
            names[arg_list_lower.index("i0")] = "Id"
            names.append("Iq")

        # Conversion U0/UPhi0 to Ud/Uq
        if "u0" in arg_list_lower and "uphi0" in arg_list_lower:
            U0_index, UPhi0_index = (
                arg_list_lower.index("u0"),
                arg_list_lower.index("uphi0"),
            )
            U0 = OP_matrix[:, U0_index]
            UPhi0 = OP_matrix[:, UPhi0_index]
            Z = U0 * np.exp(1j * UPhi0)
            OP_matrix[:, U0_index] = Z.real
            OP_matrix[:, UPhi0_index] = Z.imag
            names[U0_index] = "Ud"
            names[UPhi0_index] = "Uq"
        # Conversion U0 to Ud (assume UPhi0=0)
        elif "u0" in arg_list_lower and "uphi0" not in arg_list_lower:
            OP_matrix = np.hstack((OP_matrix, np.zeros((OP_matrix.shape[0], 1))))
            names[arg_list_lower.index("u0")] = "Ud"
            names.append("Uq")

        # Set column by column according to names
        for ii in range(OP_matrix.shape[1]):
            if names[ii].lower() in ["n0", "no", "0n", "on"]:
                self.N0 = OP_matrix[:, ii]
            elif names[ii].lower() in ["id", "di", "id_ref"]:
                self.Id_ref = OP_matrix[:, ii]
            elif names[ii].lower() in ["iq", "qi", "iq_ref"]:
                self.Iq_ref = OP_matrix[:, ii]
            elif names[ii].lower() in ["tem", "t", "tem_av", "tem_av_ref", "torque"]:
                self.Tem_av_ref = OP_matrix[:, ii]
            elif names[ii].lower() in ["pem", "p", "pem_av", "pem_av_ref", "power"]:
                self.Pem_av_ref = OP_matrix[:, ii]
            elif names[ii].lower() in ["ud", "du", "ud_ref"]:
                self.Ud_ref = OP_matrix[:, ii]
            elif names[ii].lower() in ["uq", "qu", "uq_ref"]:
                self.Uq_ref = OP_matrix[:, ii]
            elif names[ii].lower() in ["slip", "slip_ref"]:
                self.slip_ref = OP_matrix[:, ii]
            elif names[ii].lower() in ["if", "fi"]:
                self.If_ref = OP_matrix[:, ii]
            else:
                raise OPMatrixException(
                    "Error in OP_matrix.set_OP_array, unknown column name for index "
                    + str(ii)
                    + " in "
                    + str(names)
                )

        # Store column names for get_OP_array("all")
        self.col_names = names


_COLUMNS = {
    **dict.fromkeys(["n0", "no", "0n", "on"], "N0"),
    **dict.fromkeys(["id", "di", "id_ref"], "Id_ref"),
    **dict.fromkeys(["iq", "qi", "iq_ref"], "Iq_ref"),
    **dict.fromkeys(["tem", "t", "tem_av", "tem_av_ref"], "Tem_av_ref"),
    **dict.fromkeys(["pem", "p", "pem_av", "pem_av_ref"], "Pem_av_ref"),
    **dict.fromkeys(["ud", "du", "ud_ref"], "Ud_ref"),
    **dict.fromkeys(["uq", "qu", "uq_ref"], "Uq_ref"),
    **dict.fromkeys(["if", "fi"], "If_ref"),
}
"""Field of each name of column of get_OP_array"""
