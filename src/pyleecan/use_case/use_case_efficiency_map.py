from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, Literal

import numpy as np
from pydantic import Field

from pyleecan._core.lazy_modules import plt
from pyleecan._core.pyleecan_model import NDArray
from pyleecan.electrical.eec_pmsm import EEC_PMSM
from pyleecan.electrical.elec_lut_dq import ElecLUTdq
from pyleecan.magnetics.mag_lut_dq import MagLUTdq
from pyleecan.output.lut_dq import LUTdq
from pyleecan.output.utils.efficiency import comp_efficiency
from pyleecan.output.xoutput import XOutput
from pyleecan.scidatatool.plot.figure import show_fig
from pyleecan.scidatatool.plot.plot_3d import plot_3D
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.op_dq import OPdq
from pyleecan.simulation.simu1 import Simu1
from pyleecan.simulation.var_load_current import VarLoadCurrent
from pyleecan.use_case.use_case import UseCase
from pyleecan.use_case.use_case_lut_dq import UseCaseLUTdq
from pyleecan.use_case.use_case_mtpa import UseCaseMTPA
from pyleecan.use_case.utils.lut import (
    LossMode,
    get_loss_mag,
    get_loss_names,
    get_loss_options,
    get_lut,
    get_steps,
)

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

    from pyleecan.output.output import Output
    from pyleecan.simulation.op import OP


class UseCaseEfficiencyMap(UseCase):
    """Efficiency and loss maps of a PMSM from its look-up table, in the torque-speed plane and in the dq plane.

    The operating points of the map are a grid of loads (rows) and speeds (columns), in one of two forms:

    - the ones of an MTPA (``mtpa_case``, a ``UseCaseMTPA`` run first at the same fidelity): its table, limits and
      temperature; its outputs are the ones of the map when they have the magnetic losses asked (the MTPA with
      ``type_loss``; the other losses of the MTPA not counted), else the map simulates its currents again with the
      losses asked;
    - points of the user on a table (``lut_case``, ``lut_path`` or ``lut_dq``): the speeds ``N0`` and, by load and
      speed, the torques asked ``Tem_av_ref`` (solved by ``ElecLUTdq`` within the limits, as the MTPA) or the
      currents ``Id`` and ``Iq``.

    One simulation per point (one ``VarLoadCurrent``), the outputs reshaped by load and speed. With ``type_loss``, the
    magnetic model of the table (``MagLUTdq``) computes the magnetic losses of each point on the mesh solutions of
    the table interpolated; the Joule losses are the ones of the equivalent circuit. Values, by load and speed: the
    currents, voltages, torque, the losses by name, the output and input powers and the efficiency (``plot_map``,
    speed on x, torque on y).

    In the dq plane, at the speeds ``N0_dq``: the quantities of the table on a grid of currents (``n_dq`` x
    ``n_dq``) without search (``ElecLUTdq.comp_dq_values``: the grid of the skewed machine for a rotor skew), the
    magnetic losses interpolated in the losses of the simulations of the table (``UseCaseLUTdq.is_loss``), the
    points out of the limits marked (``plot_dq_map``).

    Attributes
    ----------
    mtpa_case : UseCaseMTPA | XOutput or None, default None
        Use case of the MTPA giving the operating points, run first (replaced by its output while the use case runs); None: the points of the user
    lut_case : UseCaseLUTdq | LUTdq or None, default None
        Use case of the look-up table of the points of the user, run first (replaced by its table while the use case runs)
    lut_path : str, default ""
        File of the look-up table of the points of the user (JSON of a LUTdq, as saved by UseCaseLUTdq)
    lut_dq : LUTdq or None, default None
        Look-up table of the points of the user
    N0 : ndarray, default array([], dtype=float64)
        Speeds of the points of the user (columns of the map) [rpm]
    Tem_av_ref : ndarray or None, default None
        Torques asked by load and speed (n_load, n_N0), or by load (n_load,) at every speed; None: the currents given [N.m]
    Id : ndarray or None, default None
        D-axis RMS currents by load and speed (n_load, n_N0), or by load (n_load,) at every speed; None: the torques given [Arms]
    Iq : ndarray or None, default None
        Q-axis RMS currents by load and speed (n_load, n_N0), or by load (n_load,) at every speed [Arms]
    Urms_max : float or None, default None
        Maximum RMS phase voltage of the points of the user (None: no limit) [Vrms]
    Irms_max : float or None, default None
        Maximum RMS phase current of the points of the user (None: no limit) [Arms]
    Tem_rip_max : float or None, default None, minimum 0
        Maximum peak-to-peak torque ripple of the points of the user, interpolated in the ripples of the table (None: no limit) [N.m]
    Tsta : float, default 20
        Average stator temperature of the points of the user, for the resistance of the winding [degC]
    n_interp : int, default 100, minimum 2
        Number of points of the search grid of the torques asked (ElecLUTdq.n_interp)
    interp_method : {'linear', 'spline'}, default "linear"
        Interpolation on the grid of the table of the points of the user (ElecLUTdq.interp_method)
    objective : {'torque', 'efficiency'}, default "torque"
        Currents of a torque asked: the lowest current or the lowest losses (ElecLUTdq.objective)
    type_loss : {'joule', 'joule+stator core', 'all'}, default "all"
        Losses of the operating points: the Joule losses of the equivalent circuit only (no magnetic model), with the stator core losses, or with all the magnetic losses (MagLUTdq: the table needs its mesh solutions, UseCaseLUTdq.is_get_meshsolution)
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
    N0_dq : ndarray, default array([], dtype=float64)
        Speeds of the maps in the dq plane (none by default) [rpm]
    n_dq : int, default 50, minimum 2
        Number of currents of each axis of the maps in the dq plane, over the currents of the table
    """

    mtpa_case: UseCaseMTPA | XOutput | None = None
    lut_case: UseCaseLUTdq | LUTdq | None = None
    lut_path: str = ""
    lut_dq: LUTdq | None = None
    N0: NDArray = Field(default_factory=lambda: np.zeros(0))
    Tem_av_ref: NDArray | None = None
    Id: NDArray | None = None
    Iq: NDArray | None = None
    Urms_max: float | None = Field(default=None, gt=0)
    Irms_max: float | None = Field(default=None, gt=0)
    Tem_rip_max: float | None = Field(default=None, ge=0)
    Tsta: float = 20
    n_interp: int = Field(default=100, ge=2)
    interp_method: Literal["linear", "spline"] = "linear"
    objective: Literal["torque", "efficiency"] = "torque"
    type_loss: LossMode = "all"
    type_loss_model_core: Literal["Bertotti", "Steinmetz"] = "Steinmetz"
    is_stacking_factor: bool = True
    k_hy: float | None = None
    k_ed: float | None = None
    k_ex: float | None = None
    alpha_B: float | None = None
    alpha_f: float | None = None
    k_p: float | None = None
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

    def get_lut(self) -> LUTdq:
        """Look-up table of the map.

        The one of the MTPA, or the one of lut_case, lut_path and lut_dq which is given (the use cases already run by
        the call of the use case).

        Returns
        -------
        lut : LUTdq
            Look-up table with its grid
        """
        mtpa = self._get_mtpa_output()
        if mtpa is None:
            # Table of the points of the user
            return get_lut(
                self.name,
                lut_case=self.lut_case,
                lut_path=self.lut_path,
                lut_dq=self.lut_dq,
            )

        # Table of the MTPA (the one of its electrical model)
        return _get_elec(mtpa, self.name).get_LUT()

    def get_simu(self) -> Simu1:
        """Simulation of the map.

        One simulation per operating point, by load then speed (all outputs kept), with the magnetic losses of the table
        asked (``type_loss``).

        Returns
        -------
        simu : Simu1
            Simulation of the map
        """
        # Table, electrical model, machine and operating points
        lut = self.get_lut()
        mtpa = self._get_mtpa_output()
        if mtpa is None:
            machine = lut.simu.machine.model_copy(deep=True)
            elec = ElecLUTdq(
                eec=EEC_PMSM(Tsta=self.Tsta),
                LUT_enforced=lut,
                Tsta=self.Tsta,
                Urms_max=self.Urms_max,
                Irms_max=self.Irms_max,
                Tem_rip_max=self.Tem_rip_max,
                n_interp=self.n_interp,
                interp_method=self.interp_method,
                objective=self.objective,
            )
            points, columns = self._get_user_points()
        else:
            # The currents found by the MTPA, with its electrical model (no search: the currents given)
            assert mtpa.simu is not None  # Checked by _get_elec
            machine = mtpa.simu.machine.model_copy(deep=True)
            elec = _get_elec(mtpa, self.name).model_copy(update={"LUT_enforced": lut})
            points = np.array(
                [
                    [op.get_N0(), *op.get_Id_Iq().values()]
                    for op in _get_ops(mtpa, self.name)
                ]
            )
            columns = ("N0", "Id", "Iq")

        # Magnetic model of the table for the magnetic losses asked (on its mesh solutions), none for the Joule
        # losses only
        names = get_loss_names(self.type_loss)
        mag = (
            get_loss_mag(lut, machine=machine, names=names, **get_loss_options(self))
            if names != ()
            else None
        )

        # Simulation of the operating points
        simu = Simu1(name=self.name, machine=machine, elec=elec, mag=mag)
        n_time, n_angle = get_steps(lut, is_loss=names != ())
        simu.input = InputCurrent(
            OP=OPdq(N0=float(points[0, 0])), Nt_tot=n_time, Na_tot=n_angle
        )

        # One simulation per operating point, all outputs kept
        simu.var_simu = VarLoadCurrent(is_keep_all_output=True)
        simu.var_simu.set_OP_array(
            points, *columns, is_update_input=True, input_index=0, simu=simu
        )
        return simu

    def get_values(self, *, output: Output) -> dict[str, Any]:
        """Values of the map by load and speed (n_load, n_N0).

        "N0", "Id", "Iq", "Ud", "Uq" [Arms, Vrms], "I0", "U0" (RMS magnitudes), "Tem_av" [N.m], "Pem_av", "Pj_losses"
        [W], "losses" (by name: "stator joule" and the magnetic losses of ``MagLUTdq``) [W], "Pmag_losses", "P_loss"
        (Joule and magnetic), "P_out" (torque times speed), "P_in" (P_out + P_loss) [W], "efficiency" (P_out / P_in for
        a motor, P_in / P_out for a generator); "dq_maps": by speed of ``N0_dq``, the quantities of the dq plane
        (``ElecLUTdq.comp_dq_values``, with "N0", "Urms_max", "Irms_max" and "Tem_rip_max"); and the values asked
        (``results``).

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

        # Values of each operating point, in the order of the simulations
        columns: dict[str, list[float]] = {
            name: []
            for name in ("N0", "Id", "Iq", "Ud", "Uq", "Tem_av", "Pem_av", "Pj_losses")
        }
        magnetic: dict[str, list[float]] = {}
        names = get_loss_names(self.type_loss)
        for index in range(len(output)):
            out = output.get_output(index)
            elec = out.elec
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
            columns["N0"].append(op.get_N0())
            for name, value in (op.get_Id_Iq() | op.get_Ud_Uq()).items():
                columns[name].append(value)
            columns["Tem_av"].append(tem_av)
            columns["Pem_av"].append(pem_av)
            columns["Pj_losses"].append(pj_losses)

            # Magnetic losses asked by name (MagLUTdq)
            for name, loss in out.loss.loss_dict.items():
                if names is not None and name not in names:
                    continue
                if loss.scalar_value is None:
                    raise ValueError(
                        f"{self.name}: the {name} losses of the operating point {index} are not computed"
                    )
                magnetic.setdefault(name, []).append(loss.scalar_value)

        # Reshape by load (rows) and speed (columns)
        shape = self._get_shape(np.array(columns["N0"]))
        values: dict[str, Any] = {
            name: np.array(column, dtype=float).reshape(shape)
            for name, column in columns.items()
        }
        losses = {"stator joule": values["Pj_losses"]} | {
            name: np.array(column, dtype=float).reshape(shape)
            for name, column in magnetic.items()
        }
        values["losses"] = losses

        # RMS current and voltage
        values["I0"] = np.hypot(values["Id"], values["Iq"])
        values["U0"] = np.hypot(values["Ud"], values["Uq"])

        # Magnetic losses, total losses
        values["Pmag_losses"] = sum(
            (losses[name] for name in magnetic), start=np.zeros(shape)
        )
        values["P_loss"] = values["Pj_losses"] + values["Pmag_losses"]

        # Output power (motor) and input power [W]
        omega = 2 * np.pi * values["N0"] / 60  # Mechanical speed [rad/s]
        values["P_out"] = values["Tem_av"] * omega
        values["P_in"] = values["P_out"] + values["P_loss"]

        # Efficiency (of a motor or a generator)
        values["efficiency"] = comp_efficiency(values["P_in"], values["P_out"])

        # Maps in the dq plane at the speeds asked
        values["dq_maps"] = [
            self._comp_dq_map(float(speed), output=output)
            for speed in np.atleast_1d(self.N0_dq)
        ]
        return values | super().get_values(output=output)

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
        **kwargs: Any,
    ) -> tuple[Figure, Axes]:
        """Map of a quantity in the dq plane at a speed of ``N0_dq``.

        SciDataTool ``plot_3D``, "pcolormesh" with its contours.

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

        # Draw the voltage, current and torque ripple limits (dashed)
        for quantity, limit in (
            ("U", dq_map["Urms_max"]),
            ("I", dq_map["Irms_max"]),
            ("Tem_rip_pp", dq_map.get("Tem_rip_max")),
        ):
            if limit is None:
                continue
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
        **kwargs: Any,
    ) -> tuple[Figure, Axes]:
        """Map of a quantity in the torque-speed plane.

        Speed on x, torque on y (SciDataTool ``plot_3D``, "pcolormesh" with its contours, on the grid of the load rates
        and speeds).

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

    def run_simu(self) -> Output:
        """Run the simulation of the map; with ``mtpa_case``, its output when it has the magnetic losses asked.

        Returns
        -------
        output : Output
            Output of the map (XOutput, one output by operating point)
        """
        mtpa = self._get_mtpa_output()
        if mtpa is not None and not self.get_axes():
            # Magnetic losses asked, and the ones the MTPA computed
            assert mtpa.simu is not None  # Run by the MTPA
            mag = mtpa.simu.mag
            computed = set(mag.loss_dict) if mag is not None else set()
            names = get_loss_names(self.type_loss)
            if names is None:
                # All the magnetic losses of the machine
                names = tuple(MagLUTdq().get_loss_models(machine=mtpa.simu.machine))

            # The outputs of the MTPA when they have them (the others not counted, get_values)
            if computed.issuperset(names):
                return mtpa
        return super().run_simu()

    def _comp_dq_map(self, speed: float, *, output: XOutput) -> dict[str, Any]:
        """Quantities of the table on the grid of currents of the dq maps at a speed.

        ``ElecLUTdq.comp_dq_values``, the magnetic losses of the magnetic model of the simulation.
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
        dq_map["Urms_max"] = simu.elec.Urms_max
        dq_map["Irms_max"] = simu.elec.Irms_max
        dq_map["Tem_rip_max"] = simu.elec.Tem_rip_max
        return dq_map

    def _get_mtpa_output(self) -> XOutput | None:
        """Output of the MTPA, None for the points of the user.

        ``mtpa_case`` already run by the call of the use case; the points given in a single form.
        """
        if self.mtpa_case is None:
            return None

        # Fields of the points of the user given too
        user_fields = [
            name
            for name, is_given in (
                ("N0", np.atleast_1d(self.N0).size > 0),
                ("lut_case", self.lut_case is not None),
                ("lut_path", bool(self.lut_path)),
                ("lut_dq", self.lut_dq is not None),
                ("Tem_av_ref", self.Tem_av_ref is not None),
                ("Id", self.Id is not None),
                ("Iq", self.Iq is not None),
            )
            if is_given
        ]

        # The MTPA only, already run
        if user_fields:
            raise ValueError(
                f"{self.name}: the operating points are the ones of mtpa_case, or the ones of the user (N0, the"
                f" torques or currents and the table): not both ({', '.join(user_fields)} given)"
            )
        if not isinstance(self.mtpa_case, XOutput):
            raise TypeError(
                f"{self.name}: the operating points of mtpa_case are computed by calling the use case (use_case() or"
                f' use_case(fidelity="fast")), not by get_simu'
            )
        return self.mtpa_case

    def _get_shape(self, speeds: np.ndarray) -> tuple[int, int]:
        """Shape of the map (n_load, n_N0) from the speeds of the operating points, by load then speed."""
        # Number of speeds: the ones of the user, or the different speeds of the MTPA
        n_speed = (
            np.unique(speeds).size
            if self.mtpa_case is not None
            else np.atleast_1d(self.N0).size
        )

        # Check that the points are the same speeds at each load
        n_load = speeds.size // n_speed
        if n_load * n_speed != speeds.size or not np.allclose(
            speeds, np.tile(speeds[:n_speed], n_load)
        ):
            raise ValueError(
                f"{self.name}: the operating points are not a grid of loads and speeds (the same speeds at each load)"
            )
        return n_load, n_speed

    def _get_user_points(self) -> tuple[np.ndarray, tuple[str, ...]]:
        """Operating points of the user by load then speed.

        (N0, Tem_av_ref) or (N0, Id, Iq), and the names of the columns.
        """
        # Speeds of the map
        speeds = np.atleast_1d(np.asarray(self.N0, dtype=float))
        if speeds.size == 0:
            raise ValueError(
                f"{self.name}: give the operating points: mtpa_case, or the speeds N0 with the torques Tem_av_ref or"
                " the currents Id and Iq"
            )

        # Torques asked, or currents
        if self.Tem_av_ref is not None and self.Id is None and self.Iq is None:
            columns, names = [self.Tem_av_ref], ("N0", "Tem_av_ref")
        elif self.Tem_av_ref is None and self.Id is not None and self.Iq is not None:
            columns, names = [self.Id, self.Iq], ("N0", "Id", "Iq")
        else:
            raise ValueError(
                f"{self.name}: give the operating points by their torques Tem_av_ref, or by their currents Id and Iq"
            )

        # Values by load and speed (n_load, n_N0)
        grids = [
            _get_load_speed_grid(column, speeds.size, self.name) for column in columns
        ]
        if any(grid.shape != grids[0].shape for grid in grids):
            raise ValueError(
                f"{self.name}: Id and Iq have different shapes ({grids[0].shape}, {grids[1].shape})"
            )
        shape = grids[0].shape
        points = np.column_stack(
            [np.broadcast_to(speeds, shape).ravel(), *(grid.ravel() for grid in grids)]
        )
        return points, names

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


def _get_elec(output: XOutput, name: str) -> ElecLUTdq:
    """Electrical model of the simulation of an output of the MTPA."""
    simu = output.simu
    if simu is None or not isinstance(simu.elec, ElecLUTdq):
        raise ValueError(
            f"{name}: the output of mtpa_case has no simulation with ElecLUTdq"
        )
    return simu.elec


def _get_load_speed_grid(values: np.ndarray, n_speed: int, name: str) -> np.ndarray:
    """Values by load and speed (n_load, n_speed): given so, or by load (n_load,) at every speed."""
    values = np.asarray(values, dtype=float)
    if values.ndim == 1:
        return np.broadcast_to(values[:, None], (values.size, n_speed))
    if values.ndim == 2 and values.shape[1] == n_speed:
        return values
    raise ValueError(
        f"{name}: the torques or currents are given by load and speed (n_load, {n_speed}), or by load (n_load,);"
        f" not with the shape {values.shape}"
    )


def _get_ops(output: XOutput, name: str) -> list[OP]:
    """Operating points of the outputs of the MTPA, in the order of the simulations."""
    ops = []
    for index in range(len(output)):
        op = output.get_output(index).elec.OP
        if op is None:
            raise ValueError(
                f"{name}: the operating point {index} of mtpa_case has no electrical output"
            )
        ops.append(op)
    return ops
