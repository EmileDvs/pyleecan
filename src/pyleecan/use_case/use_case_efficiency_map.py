from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

import numpy as np
from pydantic import Field

from pyleecan._core.lazy_modules import plt
from pyleecan._core.pyleecan_model import NDArray
from pyleecan.electrical.elec_lut_dq import ElecLUTdq
from pyleecan.output.xoutput import XOutput
from pyleecan.scidatatool.plot.figure import show_fig
from pyleecan.scidatatool.plot.plot_3d import plot_3D
from pyleecan.use_case.use_case_mtpa import UseCaseMTPA

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

    from pyleecan.output.output import Output


class UseCaseEfficiencyMap(UseCaseMTPA):
    """Efficiency and loss maps of a PMSM from its look-up table, in the torque-speed plane and in the dq plane.

    The operating points are the ones of the MTPA (``UseCaseMTPA``: at each speed and load rate, a fraction of the
    largest torque within the voltage and current limits, solved by ``ElecLUTdq``), with the magnetic losses of
    each point computed on the mesh solutions of the table interpolated (``is_loss``, ``MagLUTdq``); the Joule
    losses of the equivalent circuit. Values, by load rate and speed: the values of ``UseCaseMTPA``, the losses by
    name, the output and input powers and the efficiency (``plot_map``, speed on x, torque on y).

    In the dq plane, at the speeds ``N0_dq``: the quantities of the table on a grid of currents (``n_dq`` x
    ``n_dq``) without search (``ElecLUTdq.comp_dq_values``: the grid of the skewed machine for a rotor skew), the
    magnetic losses interpolated in the losses of the simulations of the table (``UseCaseLUTdq.is_loss``), the
    points out of the limits marked (``plot_dq_map``).

    Attributes
    ----------
    load_rate : ndarray, default ndarray
        Torques of the map, as fractions of the maximum torque at each speed
    N0_dq : ndarray, default array([], dtype=float64)
        Speeds of the maps in the dq plane (none by default) [rpm]
    n_dq : int, default 50, minimum 2
        Number of currents of each axis of the maps in the dq plane, over the currents of the table
    """

    load_rate: NDArray = Field(default_factory=lambda: np.linspace(0.1, 1, 10))
    N0_dq: NDArray = Field(default_factory=lambda: np.zeros(0))
    n_dq: int = Field(default=50, ge=2)

    MAP_LABELS: ClassVar[dict[str, str]] = {
        "efficiency": "Efficiency [-]",
        "P_loss": "Losses [W]",
        "Pj_losses": "Joule losses [W]",
        "Pmag_losses": "Magnetic losses [W]",
        "P_out": "Output power [W]",
        "P_in": "Input power [W]",
        "Tem_av": "Torque [N.m]",
        "I0": "RMS current [Arms]",
        "U0": "RMS voltage [Vrms]",
        "Id": "d-axis current [Arms]",
        "Iq": "q-axis current [Arms]",
    }
    """Labels of the maps of the torque-speed plane by name (a loss by name: "<name> losses [W]")"""

    DQ_LABELS: ClassVar[dict[str, str]] = {
        "efficiency": "Efficiency [-]",
        "Ploss": "Losses [W]",
        "Pj": "Joule losses [W]",
        "Pmag": "Magnetic losses [W]",
        "Pem": "Output power [W]",
        "P_in": "Input power [W]",
        "Tem": "Torque [N.m]",
        "U": "RMS voltage [Vrms]",
        "I": "RMS current [Arms]",
        "Phid": "d-axis flux linkage [Wbrms]",
        "Phiq": "q-axis flux linkage [Wbrms]",
    }
    """Labels of the maps of the dq plane by name (a magnetic loss by name: "<name> losses [W]")"""

    def get_values(self, *, output: Output) -> dict[str, Any]:
        """Values of the map by load rate and speed (n_load_rate, n_N0): the ones of ``UseCaseMTPA``, "losses"
        (by name: "stator joule" and the magnetic losses of ``MagLUTdq``) [W], "Pmag_losses", "P_loss" (Joule and
        magnetic), "P_out" (torque times speed), "P_in" (P_out + P_loss) [W], "efficiency" (P_out / P_in, 0
        without input power); "dq_maps": by speed of ``N0_dq``, the quantities of the dq plane
        (``ElecLUTdq.comp_dq_values``, with "N0").

        Parameters
        ----------
        output : Output
            Output of the simulation of the map (XOutput, one output by operating point)

        Returns
        -------
        values : dict
            Values by name
        """
        if not isinstance(output, XOutput):
            raise TypeError(
                f"The output of a UseCaseEfficiencyMap is an XOutput, not {type(output).__name__}"
            )
        values = super().get_values(output=output)
        shape = values["Tem_av"].shape

        # Magnetic losses of each operating point by name (MagLUTdq, without the total "overall")
        magnetic: dict[str, list[float]] = {}
        for index in range(len(output)):
            loss_dict = output.get_output(index).loss.loss_dict
            for name, loss in loss_dict.items():
                if name != "overall":
                    value = loss.scalar_value
                    if value is None:
                        raise ValueError(
                            f"{self.name}: the {name} losses of the operating point {index} are not computed"
                        )
                    magnetic.setdefault(name, []).append(value)
        losses = {"stator joule": values["Pj_losses"]} | {
            name: np.array(column, dtype=float).reshape(shape)
            for name, column in magnetic.items()
        }
        values["losses"] = losses

        # Magnetic losses, total losses
        values["Pmag_losses"] = sum(
            (losses[name] for name in magnetic), start=np.zeros(shape)
        )
        values["P_loss"] = values["Pj_losses"] + values["Pmag_losses"]

        # Output power (motor) and input power [W]
        omega = 2 * np.pi * values["N0"] / 60  # Mechanical speed [rad/s]
        values["P_out"] = values["Tem_av"] * omega
        values["P_in"] = values["P_out"] + values["P_loss"]

        # Efficiency (0 without input power)
        with np.errstate(divide="ignore", invalid="ignore"):
            values["efficiency"] = np.where(
                values["P_in"] > 0, np.maximum(values["P_out"] / values["P_in"], 0), 0.0
            )

        # Maps in the dq plane at the speeds asked
        values["dq_maps"] = [
            self._comp_dq_map(float(speed), output=output)
            for speed in np.atleast_1d(self.N0_dq)
        ]
        return values

    def plot_dq_map(
        self,
        values: dict[str, Any],
        name: str = "efficiency",
        *,
        index: int = 0,
        is_feasible_only: bool = True,
        fig: Figure | None = None,
        ax: Axes | None = None,
        is_show_fig: bool | None = None,
        **kwargs,
    ) -> tuple[Figure, Axes]:
        """Map of a quantity in the dq plane at a speed of ``N0_dq`` (SciDataTool ``plot_3D``, "pcolormesh" with its
        contours).

        Parameters
        ----------
        values : dict
            Values of the use case (``UseCaseResult.values``)
        name : str
            Quantity: a key of ``DQ_LABELS`` ("efficiency", "Ploss", "Tem"...), or a magnetic loss by name
        index : int
            Index of the speed in ``N0_dq``
        is_feasible_only : bool
            True to hide the currents out of the voltage and current limits
        fig : Figure or None
            Figure to plot in (None: a new one)
        ax : Axes or None
            Axes to plot in (None: the ones of a new figure)
        is_show_fig : bool or None
            True to show the figure (None: when the figure is new)
        **kwargs : Any
            Options of ``plot_3D`` (levels, gamma, colormap, save_path...)

        Returns
        -------
        fig : Figure
            Figure of the map
        ax : Axes
            Axes of the map
        """
        maps = values["dq_maps"]
        if not maps:
            raise ValueError(
                f"{self.name}: no map in the dq plane: give the speeds N0_dq"
            )
        dq_map = maps[index]

        # Quantity and its label
        if name in dq_map and name != "Pmag_dict":
            z = np.asarray(dq_map[name], dtype=float)
            zlabel = self.DQ_LABELS.get(name, name)
        elif name in dq_map["Pmag_dict"]:
            z = np.asarray(dq_map["Pmag_dict"][name], dtype=float)
            zlabel = f"{name} losses [W]"
        else:
            raise KeyError(
                f"{self.name}: no quantity {name!r} in the dq maps:"
                f" {', '.join([*self.DQ_LABELS, *dq_map['Pmag_dict']])}"
            )

        # Hide the currents out of the limits
        if is_feasible_only:
            z = np.where(dq_map["is_feasible"], z, np.nan)

        # Map of the quantity
        is_new = fig is None and ax is None
        fig, ax = self._plot(
            dq_map["Id"],
            dq_map["Iq"],
            z,
            labels=("d-axis current [Arms]", "q-axis current [Arms]", zlabel),
            title=f"{zlabel.split(' [')[0]} at {dq_map['N0']:g} rpm",
            fig=fig,
            ax=ax,
            is_show_fig=False,
            **kwargs,
        )

        # Draw the voltage and current limits (dashed)
        for quantity, limit in (("U", self.Urms_max), ("I", self.Irms_max)):
            ax.contour(
                dq_map["Id"],
                dq_map["Iq"],
                dq_map[quantity],
                levels=[limit],
                colors="black",
                linestyles="dashed",
                linewidths=1.2,
            )

        # Show the figure (by default when it is new)
        if is_show_fig if is_show_fig is not None else is_new:
            show_fig(fig)
        return fig, ax

    def plot_map(
        self,
        values: dict[str, Any],
        name: str = "efficiency",
        *,
        fig: Figure | None = None,
        ax: Axes | None = None,
        is_show_fig: bool | None = None,
        **kwargs,
    ) -> tuple[Figure, Axes]:
        """Map of a quantity in the torque-speed plane: speed on x, torque on y (SciDataTool ``plot_3D``,
        "pcolormesh" with its contours, on the grid of the load rates and speeds).

        Parameters
        ----------
        values : dict
            Values of the use case (``UseCaseResult.values``)
        name : str
            Quantity: a key of ``MAP_LABELS`` ("efficiency", "P_loss"...), or a loss by name ("stator core")
        fig : Figure or None
            Figure to plot in (None: a new one)
        ax : Axes or None
            Axes to plot in (None: the ones of a new figure)
        is_show_fig : bool or None
            True to show the figure (None: when the figure is new)
        **kwargs : Any
            Options of ``plot_3D`` (levels, gamma, colormap, save_path...)

        Returns
        -------
        fig : Figure
            Figure of the map
        ax : Axes
            Axes of the map
        """
        # Quantity and its label
        if name in values["losses"]:
            z = values["losses"][name]
            zlabel = f"{name} losses [W]"
        elif name in self.MAP_LABELS:
            z = values[name]
            zlabel = self.MAP_LABELS[name]
        else:
            raise KeyError(
                f"{self.name}: no map {name!r}: {', '.join([*self.MAP_LABELS, *values['losses']])}"
            )

        return self._plot(
            values["N0"],
            values["Tem_av"],
            np.asarray(z, dtype=float),
            labels=("Speed [rpm]", "Torque [N.m]", zlabel),
            title=f"{zlabel.split(' [')[0]} map",
            fig=fig,
            ax=ax,
            is_show_fig=is_show_fig,
            **kwargs,
        )

    def _comp_dq_map(self, speed: float, *, output: XOutput) -> dict[str, Any]:
        """Quantities of the table on the grid of currents of the dq maps at a speed (``ElecLUTdq.comp_dq_values``,
        the magnetic losses of the magnetic model of the simulation).
        """
        simu = output.simu
        if simu is None or not isinstance(simu.elec, ElecLUTdq):
            raise ValueError(
                f"{self.name}: the output has no simulation with ElecLUTdq"
            )

        # Grid of currents over the currents of the table
        lut = simu.elec.get_LUT()
        if lut.Id is None or lut.Iq is None:
            lut.comp_grid()
        assert lut.Id is not None and lut.Iq is not None  # Set by comp_grid
        i_d, i_q = np.meshgrid(
            np.linspace(lut.Id.min(), lut.Id.max(), self.n_dq),
            np.linspace(lut.Iq.min(), lut.Iq.max(), self.n_dq),
        )

        # Quantities of the table at these currents and the speed
        dq_map = simu.elec.comp_dq_values(
            i_d, i_q, N0=speed, machine=simu.machine, mag=simu.mag
        )
        dq_map["N0"] = speed
        return dq_map

    def _plot(
        self,
        x: np.ndarray,
        y: np.ndarray,
        z: np.ndarray,
        *,
        labels: tuple[str, str, str],
        title: str,
        fig: Figure | None,
        ax: Axes | None,
        is_show_fig: bool | None,
        **kwargs,
    ) -> tuple[Figure, Axes]:
        """Map of z on the grid (x, y): plot_3D "pcolormesh" with its contours, in a new figure if none given."""
        # Figure and axes
        is_new = fig is None and ax is None
        if ax is None:
            fig, ax = plt.subplots()
        elif fig is None:
            fig = ax.get_figure(root=True)
        assert fig is not None and ax is not None  # Created or given

        # Map with its contours
        options: dict[str, Any] = {"type_plot": "pcolormesh", "is_contour": True}
        plot_3D(
            Xdata=np.asarray(x, dtype=float),
            Ydata=np.asarray(y, dtype=float),
            Zdata=z,
            xlabel=labels[0],
            ylabel=labels[1],
            zlabel=labels[2],
            title=title,
            fig=fig,
            ax=ax,
            is_show_fig=False,
            **(options | kwargs),
        )

        # Show the figure (by default when it is new)
        if is_show_fig if is_show_fig is not None else is_new:
            show_fig(fig)
        return fig, ax
