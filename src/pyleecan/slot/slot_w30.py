from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
from pydantic import Field

from pyleecan._core.errors import (
    ParentMissingError,
    S30_R1Error,
    S30_R2Error,
    S30_W0Error,
    S30_W3Error,
)
from pyleecan._core.lazy_modules import plt
from pyleecan.geometry.arc1 import Arc1
from pyleecan.geometry.segment import Segment
from pyleecan.geometry.surf_line import SurfLine
from pyleecan.geometry.utils.plane_geometry import (
    inter_line_circle,
    inter_line_line,
)
from pyleecan.machine.lam_slot import LamSlot
from pyleecan.machine.utils.labels import DRAW_PROP_LAB, SOP_LAB, WIND_LAB
from pyleecan.machine.utils.schematics import (
    ARROW_COLOR,
    ARROW_WIDTH,
    MAIN_LINE_COLOR,
    MAIN_LINE_STYLE,
    MAIN_LINE_WIDTH,
    P_FONT_SIZE,
    SC_FONT_SIZE,
    TEXT_BOX,
)
from pyleecan.scidatatool.plot.figure import remove_legend, show_fig
from pyleecan.slot.slot import Slot

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.figure import Figure

    from pyleecan.geometry.line import Line
    from pyleecan.geometry.surface import Surface
    from pyleecan.machine.lamination import Lamination


class SlotW30(Slot):
    """Semi-closed slot with constant tooth width (W3), flat tooth tips, and rounded top (R1) and bottom (R2) corners.

    Attributes
    ----------
    W0 : float, default 0.0122, minimum 0
        Slot isthmus width [m]
    W3 : float, default 0.0122, minimum 0
        Tooth width [m]
    H0 : float, default 0.001, minimum 0
        Slot isthmus height [m]
    H1 : float, default 0.006, minimum 0
        Slot active height [m]
    R1 : float, default 0.001, minimum 0
        Top radius [m]
    R2 : float, default 0.001, minimum 0
        Bottom radius [m]
    """

    W0: float = Field(default=0.0122, ge=0)
    W3: float = Field(default=0.0122, ge=0)
    H0: float = Field(default=0.001, ge=0)
    H1: float = Field(default=0.006, ge=0)
    R1: float = Field(default=0.001, ge=0)
    R2: float = Field(default=0.001, ge=0)

    def build_geometry(self, *, lam: Lamination) -> list:
        """Compute the curve (Line) needed to plot the Slot.

        The ending point of a curve is the starting point of the next curve in the list.

        Parameters
        ----------
        lam : Lamination
            Lamination holding the slot

        Returns
        -------
        curve_list: list
            A list of Segment and Arc

        """

        line_dict = self._comp_line_dict(lam=lam)
        curve_list = [
            line_dict["1-2"],
            *(line_dict[key] for key in self._side_keys()),
            line_dict["11-12"],
        ]

        return [line for line in curve_list if line is not None]

    def check(self, *, lam: Lamination) -> None:
        """Check that the SlotW30 object is correct.

        Parameters
        ----------
        lam : Lamination, optional
            Lamination holding the slot

        Returns
        -------
        None

        Raises
        ------
        S30_W0Error
            wrong definition of W0
        S30_W3Error
            wrong definition of W3
        S30_R1Error
            wrong definition of R1
        S30_R2Error
            wrong definition of R2
        """
        Rbo = self.get_Rbo(lam=lam)

        if self.W0 == 0:
            raise S30_W0Error("You must have W0 > 0")

        if self.W0 * 0.5 / Rbo >= 1:
            raise S30_W0Error("You must have W0/2 < Rbo")

        if self.is_outwards(lam=lam):
            R1 = Rbo + self.H0 + self.R1
        else:
            R1 = Rbo - self.H0 - self.R1

        if self.W3 * 0.5 / R1 >= 1:
            raise S30_W3Error(
                "W3 is too high comparing to the lamination bore radius (Rbo)"
            )

        if self.H1 < self.R1 + self.R2:
            raise S30_R1Error("You must have R1 + R2 < H1")

        R1 = self.R1
        R2 = self.R2

        self.R1 = 0
        self.R2 = 0
        point_dict = self._comp_point_coordinate(lam=lam)
        self.R1 = R1
        self.R2 = R2

        Z60 = point_dict["Z60"]
        Z80 = point_dict["Z80"]
        Z40 = point_dict["Z40"]
        Z100 = point_dict["Z100"]

        lr2 = abs(Z80 - Z60)
        lr1 = abs(Z100 - Z40) - self.W0

        if R2 >= lr2 / 2:
            raise S30_R2Error("R2 is too high")

        if R1 >= lr1 / 2:
            if self.R1 != 0:
                raise S30_R1Error("R1 is too high")
            else:
                raise S30_W3Error("W3 is too high")

    def comp_angle_opening(self, *, lam: Lamination) -> float:
        """Compute the average opening angle of the Slot.

        Parameters
        ----------
        lam : Lamination
            Lamination holding the slot

        Returns
        -------
        alpha: float
            Average opening angle of the slot [rad]

        """

        Rbo = self.get_Rbo(lam=lam)

        return float(2 * np.arcsin(self.W0 / (2 * Rbo)))

    def comp_height(self, Ndisc: int = 200, *, lam: Lamination) -> float:
        """Compute the height of the Slot.

        Caution, the bottom of the Slot is an Arc.

        Parameters
        ----------
        Ndisc : int
            Not used (analytical computation)
        lam : Lamination
            Lamination holding the slot

        Returns
        -------
        Htot: float
            Height of the slot [m]

        """
        point_dict = self._comp_point_coordinate(lam=lam)
        if self.R2 != 0:
            Z7 = point_dict["Z7"]
            Z6 = point_dict["Z6"]
        else:
            Z7 = point_dict["Z60"]
            Z6 = point_dict["Z80"]

        Rbo = self.get_Rbo(lam=lam)

        # The bottom is an arc

        if self.is_outwards(lam=lam):
            return abs(Z7) - Rbo

        else:
            return abs((Z7 + Z6) / 2 - Rbo)

    def comp_height_active(self, Ndisc: int = 200, *, lam: Lamination) -> float:
        """Compute the height of the winding area.

        Parameters
        ----------
        Ndisc : int
            Not used (analytical computation)
        lam : Lamination
            Lamination holding the slot

        Returns
        -------
        Hwind: float
            Height of the winding area [m]

        """
        return self.H1

    def comp_surface(self, Ndisc: int = 200, *, lam: Lamination) -> float:
        """Compute the Slot total surface (by analytical computation).

        Caution, the bottom of the Slot is an Arc.

        Parameters
        ----------
        Ndisc : int
            Not used (analytical computation)
        lam : Lamination
            Lamination holding the slot

        Returns
        -------
        S: float
            Slot total surface [m**2]

        """
        # comp_surface_active is an numerical computation (defined in Slot class)
        # comp_surface_opening is an analytical computation
        return self.comp_surface_active(lam=lam) + self.comp_surface_opening(lam=lam)

    def comp_surface_opening(self, Ndisc: int = 200, *, lam: Lamination) -> float:
        """Compute the Slot opening surface (by analytical computation).

        Caution, the bottom of the Slot is an Arc.

        Parameters
        ----------
        Ndisc : int
            Not used (analytical computation)
        lam : Lamination
            Lamination holding the slot

        Returns
        -------
        S: float
            Slot opening surface [m**2]

        """

        Rbo = self.get_Rbo(lam=lam)

        # The bottom is an arc
        alpha = self.comp_angle_opening(lam=lam)
        Sarc = (Rbo**2.0) / 2.0 * (alpha - np.sin(alpha))

        S1 = (self.H0) * self.W0

        # Because Slamination = S - Zs * Sslot
        if self.is_outwards(lam=lam):
            return S1 - Sarc
        else:
            return S1 + Sarc

    def get_surface_active(
        self,
        alpha: float = 0,
        delta: complex = 0,
        lam_label: str | None = None,
        *,
        lam: Lamination,
    ) -> Surface:
        """Return the full winding surface.

        Parameters
        ----------
        alpha : float
            float number for rotation (Default value = 0) [rad]
        delta : complex
            complex number for translation (Default value = 0)
        lam : Lamination
            Lamination holding the slot
        lam_label : str, optional
            Label of the lamination (default: lam.get_label(), which reads
            the machine holding the lamination)

        Returns
        -------
        surf_wind: Surface
            Surface corresponding to the Winding Area
        """

        # Create curve list
        line_dict = self._comp_line_dict(lam=lam)
        curve_list: list[Line] = [
            *(line_dict[key] for key in self._side_keys()),
            line_dict["11-2"],
        ]

        curve_list = [line for line in curve_list if line is not None]

        # Only the closing arc (12-2) needs to be drawn (in FEMM)
        for curve in curve_list[:-1]:
            if curve.prop_dict is None:
                curve.prop_dict = {}
            curve.prop_dict.update({DRAW_PROP_LAB: False})

        # Creating surface
        if lam_label is None:
            lam_label = lam.get_label()
        label = lam_label + "_" + WIND_LAB + "_R0-T0-S0"
        if self.is_outwards(lam=lam):
            Zmid = self.get_Rbo(lam=lam) + self.H0 + self.H1 / 2
        else:
            Zmid = self.get_Rbo(lam=lam) - self.H0 - self.H1 / 2
        surface = SurfLine(line_list=curve_list, label=label, point_ref=Zmid)

        # Apply transformation
        surface.rotate(alpha)
        surface.translate(delta)

        return surface

    def get_surface_opening(
        self,
        alpha: float = 0,
        delta: complex = 0,
        lam_label: str | None = None,
        *,
        lam: Lamination,
    ) -> list:
        """Return the list of surfaces defining the opening area of the Slot.

        Parameters
        ----------
        alpha : float
            float number for rotation (Default value = 0) [rad]
        delta : complex
            complex number for translation (Default value = 0)
        lam : Lamination
            Lamination holding the slot
        lam_label : str, optional
            Label of the lamination (default: lam.get_label(), which reads
            the machine holding the lamination)

        Returns
        -------
        surf_list : list
            list of surfaces objects
        """

        # H0=0 no opening
        if self.H0 == 0:
            return []

        # Create curve list
        line_dict = self._comp_line_dict(lam=lam)
        curve_list: list[Line] = [
            line_dict["1-2"],
            line_dict["2-11"],
            line_dict["11-12"],
            line_dict["12-1"],
        ]
        curve_list = [line for line in curve_list if line is not None]

        # Only the closing arc (13-1) needs to be drawn (in FEMM)
        for curve in curve_list[:-1]:
            if curve.prop_dict is None:
                curve.prop_dict = {}
            curve.prop_dict.update({DRAW_PROP_LAB: False})

        # Create surface
        if self.is_outwards(lam=lam):
            Zmid = self.get_Rbo(lam=lam) + self.H0 / 2
        else:
            Zmid = self.get_Rbo(lam=lam) - self.H0 / 2
        if lam_label is None:
            lam_label = lam.get_label()
        label = f"{lam_label}_{SOP_LAB}_R0-T0-S0"
        surface = SurfLine(line_list=curve_list, label=label, point_ref=Zmid)

        # Apply transformation
        surface.rotate(alpha)
        surface.translate(delta)

        return [surface]

    def plot_schematics(
        self,
        is_default: bool = False,
        is_return_default: bool = False,
        is_add_point_label: bool = False,
        is_add_schematics: bool = True,
        is_add_main_line: bool = True,
        type_add_active: int = 1,
        save_path: str | None = None,
        is_show_fig: bool = True,
        fig: Figure | None = None,
        ax: Axes | None = None,
        lam: Lamination | None = None,
    ) -> tuple[Figure, Axes] | Lamination:
        """Plot the schematics of the slot.

        Parameters
        ----------
        is_default : bool
            True: plot default schematics, else use current slot values
        is_return_default : bool
            True: return the default lamination used for the schematics (skip plot)
        is_add_point_label : bool
            True to display the name of the points (Z1, Z2....)
        is_add_schematics : bool
            True to display the schematics information (W0, H0...)
        is_add_main_line : bool
            True to display "main lines" (slot opening and 0x axis)
        type_add_active : int
            0: No active surface, 1: active surface as winding, 2: active surface as magnet, 3: active surface as winding + wedges
        save_path : str
            full path including folder, name and extension of the file to save if save_path is not None
        is_show_fig : bool
            To call show at the end of the method
        fig : Matplotlib.figure.Figure
            existing figure to use if None create a new one
        ax : Matplotlib.axes.Axes object
            Axis on which to plot the data
        lam : Lamination
            Lamination of the slot

        Returns
        -------
        fig : Matplotlib.figure.Figure
            Figure containing the schematics
        ax : Matplotlib.axes.Axes object
            Axis containing the schematics
        lam : LamSlot
            Default lamination used for the schematics
        """

        # Use some default parameter
        if is_default:
            slot = type(self)(
                Zs=12,
                W0=30e-3,
                W3=30e-3,
                H0=25e-3,
                H1=80e-3,
                R1=10e-3,
                R2=15e-3,
            )
            lam = LamSlot(
                Rint=0.135, Rext=0.3, is_internal=False, is_stator=True, slot=slot
            )
            if is_return_default:
                return lam
            else:
                return slot.plot_schematics(
                    is_default=False,
                    is_return_default=False,
                    is_add_point_label=is_add_point_label,
                    is_add_schematics=is_add_schematics,
                    is_add_main_line=is_add_main_line,
                    type_add_active=type_add_active,
                    save_path=save_path,
                    is_show_fig=is_show_fig,
                    fig=fig,
                    ax=ax,
                    lam=lam,
                )
        else:
            # Getting the main plot
            if lam is None:
                raise ParentMissingError("Error: The slot is not inside a Lamination")
            fig, ax = lam.plot(
                alpha=np.pi / self.Zs, is_show_fig=False, fig=fig, ax=ax
            )  # center slot on Ox axis
            point_dict = self._comp_point_coordinate(lam=lam)

            # Without fillet, its two ends are the corner (Z40, Z100 for R1; Z60, Z80 for R2)
            for corner, ends in (
                ("Z40", ("Z3", "Z4")),
                ("Z100", ("Z9", "Z10")),
                ("Z60", ("Z5", "Z6")),
                ("Z80", ("Z7", "Z8")),
            ):
                if corner in point_dict:
                    point_dict.update(dict.fromkeys(ends, point_dict[corner]))

            if self.is_outwards(lam=lam):
                pass
            else:
                pass
            Rbo = self.get_Rbo(lam=lam)
            sp = 2 * np.pi / self.Zs
            # Adding point label
            if is_add_point_label:
                for name, Z in point_dict.items():
                    ax.text(
                        Z.real,
                        Z.imag,
                        name,
                        fontsize=P_FONT_SIZE,
                        bbox=TEXT_BOX,
                    )

            # Adding schematics
            if is_add_schematics:
                # H0
                line = Segment(
                    begin=point_dict["Z1"] * np.exp(1j * sp),
                    end=point_dict["Z2"] * np.exp(1j * sp),
                )
                line.plot(
                    fig=fig,
                    ax=ax,
                    color=ARROW_COLOR,
                    linewidth=ARROW_WIDTH,
                    label="H0",
                    offset_label=self.W0 * 0.5,
                    is_arrow=True,
                    fontsize=SC_FONT_SIZE,
                )

                # H1
                line = Segment(
                    begin=(point_dict["Z11"] + point_dict["Z2"]) / 2,
                    end=(point_dict["Z6"] + point_dict["Z7"]) / 2,
                )
                line.plot(
                    fig=fig,
                    ax=ax,
                    color=ARROW_COLOR,
                    linewidth=ARROW_WIDTH,
                    label="H1",
                    offset_label=self.W0 * 0.5 + 1j * self.W0 * 0.4,
                    is_arrow=True,
                    fontsize=SC_FONT_SIZE,
                )

                # R1 (no fillet: no center)
                if self.R1 != 0:
                    line = Segment(begin=point_dict["Zc1"], end=point_dict["Z4"])
                    line.plot(
                        fig=fig,
                        ax=ax,
                        color=ARROW_COLOR,
                        linewidth=ARROW_WIDTH,
                        label="R1",
                        offset_label=self.W0 * 0.5,
                        is_arrow=True,
                        fontsize=SC_FONT_SIZE,
                    )
                # R2
                if self.R2 != 0:
                    line = Segment(begin=point_dict["Zc2"], end=point_dict["Z5"])
                    line.plot(
                        fig=fig,
                        ax=ax,
                        color=ARROW_COLOR,
                        linewidth=ARROW_WIDTH,
                        label="R2",
                        offset_label=self.W0 * 0.5,
                        is_arrow=True,
                        fontsize=SC_FONT_SIZE,
                    )

                # W3
                line = Segment(
                    begin=point_dict["Z8"], end=point_dict["Z5"] * np.exp(1j * sp)
                )
                line.plot(
                    fig=fig,
                    ax=ax,
                    color=ARROW_COLOR,
                    linewidth=ARROW_WIDTH,
                    label="W3",
                    offset_label=self.W0 * 0.4,
                    is_arrow=True,
                    fontsize=SC_FONT_SIZE,
                )
                # W0
                line = Segment(
                    begin=point_dict["Z12"] * np.exp(-1j * sp),
                    end=point_dict["Z1"] * np.exp(-1j * sp),
                )
                line.plot(
                    fig=fig,
                    ax=ax,
                    color=ARROW_COLOR,
                    linewidth=ARROW_WIDTH,
                    label="W0",
                    offset_label=self.W0 * 0.4 - self.W0 * 0.3 * 1j,
                    is_arrow=True,
                    fontsize=SC_FONT_SIZE,
                )

            if is_add_main_line:
                # Ox axis
                line = Segment(begin=0, end=lam.Rext * 1.5)
                line.plot(
                    fig=fig,
                    ax=ax,
                    color=MAIN_LINE_COLOR,
                    linestyle=MAIN_LINE_STYLE,
                    linewidth=MAIN_LINE_WIDTH,
                )
                # Tooth axis
                line = Segment(
                    begin=0, end=lam.Rext * 1.5 * np.exp(1j * np.pi / self.Zs)
                )
                line.plot(
                    fig=fig,
                    ax=ax,
                    color=MAIN_LINE_COLOR,
                    linestyle=MAIN_LINE_STYLE,
                    linewidth=MAIN_LINE_WIDTH,
                )
                # Top arc
                line = Arc1(
                    begin=Rbo * np.exp(-1j * np.pi / 2 * 0.9),
                    end=Rbo * np.exp(1j * np.pi / 2 * 0.9),
                    radius=Rbo,
                    is_trigo_direction=True,
                )
                line.plot(
                    fig=fig,
                    ax=ax,
                    color=MAIN_LINE_COLOR,
                    linestyle=MAIN_LINE_STYLE,
                    linewidth=MAIN_LINE_WIDTH,
                )
                # R1 lines
                if self.R1 != 0:
                    line = Segment(begin=point_dict["Zc1"], end=point_dict["Z3"])
                    line.plot(
                        fig=fig,
                        ax=ax,
                        color=MAIN_LINE_COLOR,
                        linestyle=MAIN_LINE_STYLE,
                        linewidth=MAIN_LINE_WIDTH,
                    )
                    line = Segment(begin=point_dict["Zc1"], end=point_dict["Z4"])
                    line.plot(
                        fig=fig,
                        ax=ax,
                        color=MAIN_LINE_COLOR,
                        linestyle=MAIN_LINE_STYLE,
                        linewidth=MAIN_LINE_WIDTH,
                    )

                # R2 lines
                if self.R2 != 0:
                    line = Segment(begin=point_dict["Z5"], end=point_dict["Zc2"])
                    line.plot(
                        fig=fig,
                        ax=ax,
                        color=MAIN_LINE_COLOR,
                        linestyle=MAIN_LINE_STYLE,
                        linewidth=MAIN_LINE_WIDTH,
                    )
                    line = Segment(begin=point_dict["Z6"], end=point_dict["Zc2"])
                    line.plot(
                        fig=fig,
                        ax=ax,
                        color=MAIN_LINE_COLOR,
                        linestyle=MAIN_LINE_STYLE,
                        linewidth=MAIN_LINE_WIDTH,
                    )

                # W3 line
                line = Segment(
                    begin=point_dict["Z8"], end=point_dict["Z5"] * np.exp(1j * sp)
                )
                line.plot(
                    fig=fig,
                    ax=ax,
                    color=MAIN_LINE_COLOR,
                    linestyle=MAIN_LINE_STYLE,
                    linewidth=MAIN_LINE_WIDTH,
                )
                line = Segment(
                    begin=point_dict["Z9"], end=point_dict["Z4"] * np.exp(1j * sp)
                )
                line.plot(
                    fig=fig,
                    ax=ax,
                    color=MAIN_LINE_COLOR,
                    linestyle=MAIN_LINE_STYLE,
                    linewidth=MAIN_LINE_WIDTH,
                )

            if type_add_active in [1, 3]:  # Wind and Wedge
                is_add_wedge = type_add_active == 3
                self.plot_active(
                    fig=fig,
                    ax=ax,
                    is_show_fig=False,
                    is_add_wedge=is_add_wedge,
                    lam=lam,
                    lam_label=None if lam is None else lam.get_label(is_add_id=False),
                )
            elif type_add_active == 2:  # Magnet
                self.plot_active(
                    fig=fig,
                    ax=ax,
                    is_show_fig=False,
                    enforced_default_color=self.MAGNET_COLOR,
                    lam=lam,
                    lam_label=None if lam is None else lam.get_label(is_add_id=False),
                )

            # Zooming and cleaning
            W = (point_dict["Z7"] * np.exp(1j * sp)).imag * 1
            Rint = min(point_dict["Z5"].real, point_dict["Z1"].real)
            Rext = max(point_dict["Z5"].real, point_dict["Z1"].real)

            ax.set_aspect("equal", adjustable="box")
            ax.set_xlim(Rint, Rext)
            ax.set_ylim(-W, W)
            manager = plt.get_current_fig_manager()
            if manager is not None:
                manager.set_window_title(type(self).__name__ + " Schematics")
            ax.set_title("")
            remove_legend(ax)
            ax.set_axis_off()
            fig.tight_layout()

            # Save / Show
            if save_path is not None:
                fig.savefig(save_path)
                plt.close(fig=fig)

            if is_show_fig:
                show_fig(fig)
            return fig, ax

    def _comp_line_dict(self, *, lam: Lamination) -> dict:
        """Define a dictionnary of the lines to draw the slot.

        If a line has begin==end, it is replaced by "None" (dict has always the same number of keys).

        Parameters
        ----------
        lam : Lamination
            Lamination holding the slot

        Returns
        -------
        line_dict: dict
            Dictionnary of the slot lines (key: line name, value: line object)
        """

        point_dict = self._comp_point_coordinate(lam=lam)
        Z1 = point_dict["Z1"]
        Z2 = point_dict["Z2"]
        Z11 = point_dict["Z11"]
        Z12 = point_dict["Z12"]

        # Creation of curve
        line_dict = {}

        # Closing Arc (Rbo)
        line_dict["12-1"] = Arc1(
            begin=Z12, end=Z1, radius=-self.get_Rbo(lam=lam), is_trigo_direction=False
        )

        # Closing Active part
        line_dict["2-11"] = Segment(begin=Z2, end=Z11)
        line_dict["11-2"] = Segment(begin=Z11, end=Z2)

        if self.H0 > 0:
            line_dict["1-2"] = Segment(begin=Z1, end=Z2)
            line_dict["11-12"] = Segment(begin=Z11, end=Z12)
        else:
            line_dict["1-2"] = None
            line_dict["11-12"] = None

        # Fillets turned away from the bore in an outward slot, towards it otherwise
        is_outwards = self.is_outwards(lam=lam)
        sign = 1 if is_outwards else -1

        # Draw the sides and the bottom of the slot, from Z2 to Z11 (fillets R1 and R2, or corners)
        radius_dict = {"3-4": self.R1, "9-10": self.R1, "5-6": self.R2, "7-8": self.R2}
        for key in self._side_keys():
            begin, end = (point_dict["Z" + name] for name in key.split("-"))
            if key in radius_dict:
                line_dict[key] = Arc1(
                    begin=begin,
                    end=end,
                    radius=sign * radius_dict[key],
                    is_trigo_direction=is_outwards,
                )
            else:
                line_dict[key] = Segment(begin=begin, end=end)

        return line_dict

    def _comp_point_coordinate(self, *, lam: Lamination) -> dict:
        """Compute the point coordinates needed to plot the Slot.

        Parameters
        ----------
        lam : Lamination
            Lamination holding the slot

        Returns
        -------
        point_dict: dict
            A dict of the slot point coordinates
        """
        Rbo = self.get_Rbo(lam=lam)

        # alpha is the angle to rotate Z0 so ||Z1,Z12|| = W0
        alpha = np.arcsin(self.W0 / (2 * Rbo))
        hsp = np.pi / self.Zs  # Half slot pitch

        Z0 = Rbo * np.exp(1j * 0)
        Z12 = Z0 * np.exp(1j * alpha)

        half = {}  # Points of the upper half (fillets or corners), mirrored below
        if self.is_outwards(lam=lam):
            Z11 = Z12 + self.H0

            Zp1 = Rbo * np.exp(1j * hsp)
            Zp2 = 2 * Rbo * np.exp(1j * hsp)
            Zp1 = Zp1 * np.exp(-1j * hsp) - (self.W3 / 2) * 1j
            Zp2 = Zp2 * np.exp(-1j * hsp) - (self.W3 / 2) * 1j

            Zp1 = Zp1 * np.exp(1j * hsp)
            Zp2 = Zp2 * np.exp(1j * hsp)

            Zp3 = Z12.real + self.H0 + self.H1
            Zp4 = Z12.real + self.H0 + self.H1 + 1j

            if self.R2 == 0:
                Zc1 = inter_line_line(Zp1, Zp2, Zp3, Zp4)
                Z80 = Zc1[0]
                half["Z80"] = Z80

            else:
                ZR1 = Rbo * np.exp(1j * hsp)
                ZR2 = 2 * Rbo * np.exp(1j * hsp)
                ZR1 = ZR1 * np.exp(-1j * hsp) - (self.W3 / 2) * 1j - self.R2 * 1j
                ZR2 = ZR2 * np.exp(-1j * hsp) - (self.W3 / 2) * 1j - self.R2 * 1j

                ZR1 = ZR1 * np.exp(1j * hsp)
                ZR2 = ZR2 * np.exp(1j * hsp)

                ZR3 = Z12.real + self.H0 + self.H1 - self.R2
                ZR4 = Z12.real + self.H0 + self.H1 - self.R2 + 1j

                ZcenterR2 = inter_line_line(ZR2, ZR1, ZR3, ZR4)

                Z8 = inter_line_circle(Zp1, Zp2, self.R2, ZcenterR2[0])
                Z7 = inter_line_circle(Zp3, Zp4 + 1j, self.R2, ZcenterR2[0])

                # we can have approximation, but we want a line tangent. So we can approximate coordinate center of cercle at 10e-6
                if len(Z8) == 0:
                    Z8 = inter_line_circle(Zp1, Zp2, self.R2, ZcenterR2[0] + 1e-6 * 1j)

                if len(Z7) == 0:
                    Z7 = inter_line_circle(Zp3, Zp4 + 1j, self.R2, ZcenterR2[0] + 1e-6)

                Z8 = Z8[0]
                Z7 = Z7[0]
                Zc3 = ZcenterR2[0]
                half.update(Z8=Z8, Z7=Z7, Zc3=Zc3)

            Zp5 = Z11
            Zp6 = Z11 + 1j

            if self.R1 == 0:
                Zc2 = inter_line_line(Zp5, Zp6, Zp1, Zp2)
                Z100 = Zc2[0]
                half["Z100"] = Z100

            else:
                Zt1 = Rbo * np.exp(1j * hsp)
                Zt2 = 2 * Rbo * np.exp(1j * hsp)
                Zt1 = Zt1 * np.exp(-1j * hsp) - (self.W3 / 2) * 1j - self.R1 * 1j
                Zt2 = Zt2 * np.exp(-1j * hsp) - (self.W3 / 2) * 1j - self.R1 * 1j

                Zt1 = Zt1 * np.exp(1j * hsp)
                Zt2 = Zt2 * np.exp(1j * hsp)

                Zt3 = Z12.real + self.H0 + self.R1
                Zt4 = Z12.real + self.H0 + self.R1 + 1j

                ZcenterR1 = inter_line_line(Zt2, Zt1, Zt3, Zt4)

                Z9 = inter_line_circle(Zp1, Zp2, self.R1, ZcenterR1[0])
                Z10 = inter_line_circle(Zp5, Zp6, self.R1, ZcenterR1[0])

                # we can have approximation, but we want a line tangent. So we can approximate coordinate center of cercle at 10e-6
                if len(Z9) == 0:
                    Z9 = inter_line_circle(Zp1, Zp2, self.R1, ZcenterR1[0] + 1e-6 * 1j)

                if len(Z10) == 0:
                    Z10 = inter_line_circle(Zp5, Zp6, self.R1, ZcenterR1[0] - 1e-6)

                Z9 = Z9[0]
                Z10 = Z10[0]
                Zc4 = ZcenterR1[0]
                half.update(Z10=Z10, Z9=Z9, Zc4=Zc4)

        # is internal
        else:
            Z11 = Z12 - self.H0

            Zp1 = Rbo * np.exp(1j * hsp)
            Zp2 = 2 * Rbo * np.exp(1j * hsp)
            Zp1 = Zp1 * np.exp(-1j * hsp) - (self.W3 / 2) * 1j
            Zp2 = Zp2 * np.exp(-1j * hsp) - (self.W3 / 2) * 1j

            Zp1 = Zp1 * np.exp(1j * hsp)
            Zp2 = Zp2 * np.exp(1j * hsp)

            Zp3 = Z12.real - self.H0 - self.H1
            Zp4 = Z12.real - self.H0 - self.H1 + 1j

            if self.R2 == 0:
                Zc1 = inter_line_line(Zp1, Zp2, Zp3, Zp4)
                Z80 = Zc1[0]
                half["Z80"] = Z80

            else:
                ZR1 = Rbo * np.exp(1j * hsp)
                ZR2 = 2 * Rbo * np.exp(1j * hsp)
                ZR1 = ZR1 * np.exp(-1j * hsp) - (self.W3 / 2) * 1j - self.R2 * 1j
                ZR2 = ZR2 * np.exp(-1j * hsp) - (self.W3 / 2) * 1j - self.R2 * 1j

                ZR1 = ZR1 * np.exp(1j * hsp)
                ZR2 = ZR2 * np.exp(1j * hsp)

                ZR3 = Z12.real - self.H0 - self.H1 + self.R2
                ZR4 = Z12.real - self.H0 - self.H1 + self.R2 + 1j

                ZcenterR2 = inter_line_line(ZR2, ZR1, ZR3, ZR4)

                Z8 = inter_line_circle(Zp1, Zp2, self.R2, ZcenterR2[0])
                Z7 = inter_line_circle(Zp3, Zp4 + 1j, self.R2, ZcenterR2[0])

                # we can have approximation, but we want a line tangent. So we can approximate coordinate center of cercle at 10e-6
                if len(Z8) == 0:
                    Z8 = inter_line_circle(Zp1, Zp2, self.R2, ZcenterR2[0] + 1e-6 * 1j)

                if len(Z7) == 0:
                    Z7 = inter_line_circle(Zp3, Zp4 + 1j, self.R2, ZcenterR2[0] - 1e-6)

                Z8 = Z8[0]
                Z7 = Z7[0]
                Zc3 = ZcenterR2[0]
                half.update(Z8=Z8, Z7=Z7, Zc3=Zc3)

            Zp5 = Z11
            Zp6 = Z11 + 1j

            if self.R1 == 0:
                Zc2 = inter_line_line(Zp5, Zp6, Zp1, Zp2)
                Z100 = Zc2[0]
                half["Z100"] = Z100

            else:
                Zt1 = Rbo * np.exp(1j * hsp)
                Zt2 = 2 * Rbo * np.exp(1j * hsp)
                Zt1 = Zt1 * np.exp(-1j * hsp) - (self.W3 / 2) * 1j - self.R1 * 1j
                Zt2 = Zt2 * np.exp(-1j * hsp) - (self.W3 / 2) * 1j - self.R1 * 1j

                Zt1 = Zt1 * np.exp(1j * hsp)
                Zt2 = Zt2 * np.exp(1j * hsp)

                Zt3 = Z12.real - self.H0 - self.R1
                Zt4 = Z12.real - self.H0 - self.R1 + 1j

                ZcenterR1 = inter_line_line(Zt2, Zt1, Zt3, Zt4)

                Z9 = inter_line_circle(Zp1, Zp2, self.R1, ZcenterR1[0])
                Z10 = inter_line_circle(Zp5, Zp6, self.R1, ZcenterR1[0])

                # we can have approximation, but we want a line tangent. So we can approximate coordinate center of cercle at 10e-6
                if len(Z9) == 0:
                    Z9 = inter_line_circle(Zp1, Zp2, self.R1, ZcenterR1[0] + 1e-6 * 1j)

                if len(Z10) == 0:
                    Z10 = inter_line_circle(Zp5, Zp6, self.R1, ZcenterR1[0] + 1e-6)

                Z9 = Z9[0]
                Z10 = Z10[0]
                Zc4 = ZcenterR1[0]
                half.update(Z10=Z10, Z9=Z9, Zc4=Zc4)

        point_dict = {}
        # symetry
        point_dict["Z12"] = Z12
        point_dict["Z11"] = Z11
        point_dict["Z2"] = Z11.conjugate()
        point_dict["Z1"] = Z12.conjugate()

        # Points of the fillets (or corners) and their images by symmetry
        mirror = {
            "Z10": "Z3",
            "Z9": "Z4",
            "Zc4": "Zc1",
            "Z100": "Z40",
            "Z8": "Z5",
            "Z7": "Z6",
            "Zc3": "Zc2",
            "Z80": "Z60",
        }
        for name, Z in half.items():
            point_dict[name] = Z
            point_dict[mirror[name]] = Z.conjugate()

        return point_dict

    def _side_keys(self) -> list[str]:
        """Keys of the lines from Z2 to Z11 (_comp_line_dict): the fillets R1 and R2, or the corners 40 to 100."""
        keys = ["2-3", "3-4"] if self.R1 != 0 else ["2-40"]
        last = "4" if self.R1 != 0 else "40"
        if self.R2 != 0:
            keys += [last + "-5", "5-6", "6-7", "7-8"]
            last = "8"
        else:
            keys += [last + "-60", "60-80"]
            last = "80"
        keys += (
            [last + "-9", "9-10", "10-11"]
            if self.R1 != 0
            else [last + "-100", "100-11"]
        )
        return keys
