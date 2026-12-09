from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
from pydantic import Field

from pyleecan._core.errors import BHShapeError, FieldMissingError
from pyleecan._core.pyleecan_model import PyleecanModel
from pyleecan.import_data.import_matrix import ImportMatrix
from pyleecan.material.model_bh import ModelBH as _field_type_ModelBH
from pyleecan.scidatatool.plot.figure import init_fig, show_fig

if TYPE_CHECKING:
    from matplotlib.figure import Figure


class MatMagnetics(PyleecanModel):
    """Magnetic material properties.

    Attributes
    ----------
    mur_lin : float or None, default 1, minimum 0
        Relative magnetic permeability
    Brm20 : float or None, default 0
        Magnet remanence induction at 20degC [T]
    alpha_Br : float or None, default 0
        Temperature coefficient for remanent flux density
    Wlam : float or None, default 0, minimum 0
        Lamination sheet width without insulation (0 == not laminated) [m]
    BH_curve : ImportMatrix or None, default ImportMatrix()
        Nonlinear B(H) curve (two columns matrix, H and B(H))
    LossData : ImportMatrix, default ImportMatrix()
        Specific loss data value triplets, i.e. B, f, P [W/kg]
    ModelBH : ModelBH, default ModelBH()
        A model of BH curve with an analytical expression
    is_BH_extrapolate : bool, default False
        True to use ModelBH to fit input data and extrapolate BH curve
    Hcj20 : float or None, default None, minimum 0
        Intrinsic coercivity of the magnet at 20degC, field cancelling its polarization (None: not given, no demagnetization computed) [A/m]
    alpha_Hcj : float, default 0
        Temperature coefficient of the intrinsic coercivity [1/K]
    Hk_ratio : float, default 0.9
        Squareness of the demagnetization curve: knee field Hk (the polarization at 90 % of its linear value) over the intrinsic coercivity
    """

    mur_lin: float | None = Field(default=1, ge=0)
    Brm20: float | None = 0
    alpha_Br: float | None = 0
    Wlam: float | None = Field(default=0, ge=0)
    BH_curve: ImportMatrix | None = Field(default_factory=lambda: ImportMatrix())
    LossData: ImportMatrix = Field(default_factory=lambda: ImportMatrix())
    ModelBH: _field_type_ModelBH = Field(default_factory=lambda: _field_type_ModelBH())
    is_BH_extrapolate: bool = False
    Hcj20: float | None = Field(default=None, ge=0)
    alpha_Hcj: float = 0
    Hk_ratio: float = Field(default=0.9, gt=0, lt=1)

    def comp_polarization(
        self, H: np.typing.ArrayLike, T_op: float | None = None
    ) -> np.ndarray:
        """Compute the polarization of the magnet on its demagnetization curve.

        The linear polarization ``Br + (mur_lin - 1) mu0 H`` falls at the knee: divided by
        ``1 + exp((-H - Hcj) / delta)``, ``delta`` placing the polarization at 90 % of its linear value at the knee field
        ``-Hk`` (``get_Hk``). The curve of the magnet when it is first loaded; the polarization lost beyond the knee is
        not recovered when the field falls (``OutMag.comp_demagnetization``).

        Parameters
        ----------
        H : array_like
            Magnetic field along the magnetization, negative when it demagnetizes the magnet [A/m]
        T_op : float
            Temperature of the magnet [degC] (20 by default)

        Returns
        -------
        J : numpy.ndarray
            Polarization of the magnet [T]
        """
        H = np.asarray(H, dtype=float)

        # Calculate the linear polarization at the temperature of the magnet
        Br = self.get_Brm(T_op=T_op)
        if self.mur_lin is None:
            raise FieldMissingError(
                "MatMagnetics.mur_lin is None: give the relative permeability of the magnet"
            )
        J_lin = Br + (self.mur_lin - 1) * 4e-7 * np.pi * H

        # Width of the knee: the polarization at 90 % of its linear value at -Hk [A/m]
        Hcj = self.get_Hcj(T_op=T_op)
        delta = (Hcj - self.get_Hk(T_op=T_op)) / np.log(9)

        # Calculate the fall of the polarization at the knee
        return J_lin / (1 + np.exp(np.clip((-H - Hcj) / delta, None, 700)))

    def get_BH(self) -> np.ndarray | None:
        """Return the B(H) curve of the material according to the Import object.

        If there is no B(H) curve linear data are computed from mur_lin.

        Returns
        -------
        BH: numpy.ndarray
            B(H) values (two columns matrix: H and B(H))

        """

        # Read the B(H) curve given (the abstract ImportMatrix, default, is no curve)
        if self.BH_curve is not None and type(self.BH_curve) is not ImportMatrix:
            BH = self.BH_curve.get_data()

            if len(BH.shape) != 2:
                raise BHShapeError(
                    "BH must be a two columns matrix: H and B(H). Return shape: "
                    + str(BH.shape)
                )
            if BH.shape[1] != 2:
                raise BHShapeError(
                    "BH must be a two columns matrix: H and B(H). Return shape: "
                    + str(BH.shape)
                )

            if self.is_BH_extrapolate:
                BH = self.ModelBH.fit_model(BH=BH)

        else:
            BH = self.ModelBH.get_BH()

        if self.mur_lin is None and BH is None:
            raise BHShapeError("There are no BH data available. Check input data.")

        return BH

    def get_Brm(self, T_op: float | None = None, T_ref: float = 20) -> float:
        """Get magnetic remanent flux density.

        Parameters
        ----------
        T_op: float
            Material operational temperature [degC]
        T_ref: float
            Material reference temperature [degC]

        Returns
        -------
        Brm: float
            Magnetic remanent flux density

        """

        if T_op is None:
            T_op = T_ref

        # Get magnetic remanent flux density at 20 degC from excitation coercitivity
        if self.Brm20 is None:
            raise FieldMissingError("Cannot calculate Brm20 if Hc or mur_lin is None")
        else:
            Brm20 = self.Brm20

        if self.alpha_Br is None:
            raise ValueError("Cannot calculate Brm if alpha_Br is None")

        # Update magnetic remanent flux density
        Brm = Brm20 * (1 + self.alpha_Br * (T_op - T_ref))

        return Brm

    def get_Hc(self, T_op: float | None = None, T_ref: float = 20) -> float:
        """Get magnetic excitation coercitivity.

        Parameters
        ----------
        T_op: float
            Material operational temperature [degC]
        T_ref: float
            Material reference temperature [degC]

        Returns
        -------
        Hc: float
            Magnetic excitation coercitivity

        """

        if T_op is None:
            T_op = T_ref

        # Calculate magnetic coercitivity at 20 degC from remanent flux density
        if self.Brm20 is None or self.mur_lin is None:
            raise FieldMissingError("Cannot calculate Hc if Brm20 or mur_lin is None")
        if self.alpha_Br is None:
            raise ValueError("Cannot calculate Hc if alpha_Br is None")

        # Magnet coercitivity
        Hc20 = self.Brm20 / (4 * np.pi * 1e-7 * self.mur_lin)

        # Update magnetic coercitivity
        Hc = Hc20 * (1 + self.alpha_Br * (T_op - T_ref))

        return Hc

    def get_Hcj(self, T_op: float | None = None, T_ref: float = 20) -> float:
        """Get the intrinsic coercivity of the magnet: the field cancelling its polarization.

        Parameters
        ----------
        T_op: float
            Material operational temperature [degC]
        T_ref: float
            Material reference temperature [degC]

        Returns
        -------
        Hcj: float
            Intrinsic coercivity [A/m]
        """
        if T_op is None:
            T_op = T_ref
        if self.Hcj20 is None:
            raise FieldMissingError(
                "MatMagnetics.Hcj20 is None: give the intrinsic coercivity of the magnet at 20 degC"
                " (datasheet of its grade)"
            )

        # Update the intrinsic coercivity at the temperature of the magnet
        return self.Hcj20 * (1 + self.alpha_Hcj * (T_op - T_ref))

    def get_Hk(self, T_op: float | None = None, T_ref: float = 20) -> float:
        """Get the knee field of the demagnetization curve: beyond it the magnet is irreversibly demagnetized.

        Parameters
        ----------
        T_op: float
            Material operational temperature [degC]
        T_ref: float
            Material reference temperature [degC]

        Returns
        -------
        Hk: float
            Knee field, its amplitude [A/m]
        """
        return self.Hk_ratio * self.get_Hcj(T_op=T_op, T_ref=T_ref)

    def plot_BH(
        self,
        fig: Figure | None = None,
        grid: bool = True,
        color: str = "r",
        is_show_fig: bool = True,
    ) -> Figure:
        """Plot the curve B(H) at the specified frequency.

        Parameters
        ----------
        fig : Figure, optional
            if None, open a new fig and plot, else add to the gcf (Default value = None)
        grid : bool
            True to show the grid
        color : str
            Color of the curve
        is_show_fig : bool
            True to call show at the end of the method

        Returns
        -------
        None
        """
        (fig, axes, _patch_leg, _label_leg) = init_fig(fig)

        BH = self.get_BH()

        if BH is not None:
            axes.plot(BH[:, 0], BH[:, 1], color=color)
            axes.grid(visible=True)  # param "b" of grid was removed in MPL 3.7
            axes.set_xlabel("H [A/m]")
            axes.set_ylabel("B [T]")
            axes.set_title("B(H) curve")
            if is_show_fig:
                show_fig(fig)

        return fig
