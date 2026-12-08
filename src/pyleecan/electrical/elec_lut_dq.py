from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, Literal, NamedTuple

import numpy as np
from pydantic import Field

from pyleecan._core.errors import FieldMissingError, InputError
from pyleecan._core.lazy_modules import scipy_optimize
from pyleecan._core.logger_context import get_logger
from pyleecan.electrical.eec_pmsm import EEC_PMSM
from pyleecan.electrical.electrical import Electrical
from pyleecan.magnetics.mag_lut_dq import MagLUTdq
from pyleecan.magnetics.magnetics import Magnetics
from pyleecan.output.lut_dq import LUTdq
from pyleecan.output.utils.efficiency import comp_efficiency
from pyleecan.simulation.op_dq import OPdq

if TYPE_CHECKING:
    from collections.abc import Callable
    from logging import Logger

    from pyleecan.electrical.eec import EEC
    from pyleecan.machine.machine import Machine
    from pyleecan.output.out_loss import LossName
    from pyleecan.output.output import Output
    from pyleecan.simulation.op import OP


class ElecLUTdq(Electrical):
    """Electrical model of a PMSM from a look-up table on a grid of dq currents.

    The outputs of Electrical, with the parameters of the equivalent circuit (flux linkages, secant and
    incremental inductances) interpolated on the grid of the table at the operating point; the resistance is the
    one given, else computed (not in the table).

    An operating point without currents (``Id_ref`` or ``Iq_ref`` None) is solved first (``solve``): the currents
    of the largest torque, or of the torque or power asked, within the current and voltage limits, at the lowest
    current or losses (``objective``); then the equivalent circuit at these currents.

    The table is computed apart (``UseCaseLUTdq``). A machine with a rotor skew and a table computed without: the
    grid of the skewed machine (``MagLUTdq.get_skew_grid``: the mean over the slices of the table at the dq currents
    of each slice, the slices of ``Magnetics`` by default), the magnetic losses of the search averaged over the
    slices too; a table computed with the skew is the one of the skewed machine.

    Attributes
    ----------
    LUT_enforced : LUTdq or None, default None
        Look-up table of the machine on a grid of dq currents (UseCaseLUTdq)
    interp_method : {'linear', 'spline'}, default "linear"
        Interpolation on the grid of the table, of the parameters of the equivalent circuit and in the search of the operating point (LUTdq.get_interpolant)
    Urms_max : float or None, default None
        Maximum RMS phase voltage of the search of the operating point (None: no limit) [Vrms]
    Irms_max : float or None, default None
        Maximum RMS phase current of the search of the operating point (None: the currents of the table) [Arms]
    objective : {'torque', 'efficiency'}, default "torque"
        Operating point of a torque or power asked: "torque" the lowest current (MTPA), "efficiency" the lowest losses (Joule and magnetic losses)
    Tem_rip_max : float or None, default None, minimum 0
        Maximum peak-to-peak torque ripple of the search of the operating point, interpolated in the ripples of the table (None: no limit) [N.m]
    n_interp : int, default 100, minimum 2
        Number of points of the grid of currents starting the search of the operating point, shared between d and q in proportion to the table
    """

    LUT_enforced: LUTdq | None = None
    interp_method: Literal["linear", "spline"] = "linear"
    Urms_max: float | None = Field(default=None, gt=0)
    Irms_max: float | None = Field(default=None, gt=0)
    objective: Literal["torque", "efficiency"] = "torque"
    Tem_rip_max: float | None = Field(default=None, ge=0)
    n_interp: int = Field(default=100, ge=2)

    SOLVES_OP: ClassVar[bool] = True
    """An operating point without currents is solved (``solve``)"""

    HAS_EEC_PARAMETERS: ClassVar[bool] = True
    """The parameters of the equivalent circuit are interpolated in the table"""

    def comp_dq_values(
        self,
        Id: np.ndarray,
        Iq: np.ndarray,
        *,
        N0: float,
        machine: Machine,
        mag: Magnetics | None = None,
    ) -> dict[str, Any]:
        """Quantities of the table at dq currents and a speed, without search.

        The ones ``comp_OP`` evaluates (the grid of the skewed machine for a rotor skew), for the maps in the dq plane.

        Parameters
        ----------
        Id : ndarray
            d-axis RMS currents [Arms]
        Iq : ndarray
            q-axis RMS currents, of the shape of Id [Arms]
        N0 : float
            Speed [rpm]
        machine : Machine
            Machine of the simulation
        mag : Magnetics or None
            Magnetic model, for its magnetic losses (``loss_dict``) interpolated in the losses of the simulations of
            the table (none without it)

        Returns
        -------
        values : dict
            Arrays of the shape of Id (NaN out of the grid of the table): "Id", "Iq", "Ud", "Uq", "U", "I" [Arms,
            Vrms], "Phid", "Phiq" [Wbrms], "Tem", "Tem_rip_pp" (NaN when the table has no torque ripple) [N.m],
            "Pem" (Tem times the speed), "Pj", "Pmag", "Ploss" (Joule and magnetic losses), "P_in" [W], "efficiency"
            (``comp_efficiency``: Pem / P_in for a motor, P_in / Pem for a generator), "is_feasible" (within
            Urms_max, Irms_max and Tem_rip_max); "Pmag_dict": the magnetic losses by name
        """
        Id, Iq = np.broadcast_arrays(np.asarray(Id, float), np.asarray(Iq, float))
        shape = Id.shape

        # Quantities of the table at the currents (NaN out of its grid)
        model = self._get_dq_model(N0, machine=machine, mag=mag)
        values = model.values(Id.ravel(), Iq.ravel(), is_strict=False)

        # Output power and efficiency (of a motor or a generator)
        Pem = values["Tem"] * model.Omega
        P_in = values["P_in"]
        efficiency = comp_efficiency(P_in, Pem)

        # Points within the voltage and current limits
        is_feasible = ~np.isnan(P_in)
        if self.Urms_max is not None:
            is_feasible &= values["U"] <= self.Urms_max
        if self.Irms_max is not None:
            is_feasible &= values["I"] <= self.Irms_max
        if self.Tem_rip_max is not None:
            is_feasible &= values["Tem_rip_pp"] <= self.Tem_rip_max

        # Arrays of the shape of the currents, the magnetic losses by name
        result: dict[str, Any] = {
            name: np.reshape(value, shape)
            for name, value in values.items()
            if name != "Pmag_dict"
        }
        result |= {
            "Pem": Pem.reshape(shape),
            "efficiency": efficiency.reshape(shape),
            "is_feasible": is_feasible.reshape(shape),
            "Pmag_dict": {
                name: values["Pmag_dict"][:, k].reshape(shape)
                for k, name in enumerate(model.names)
            },
        }
        return result

    def comp_OP(
        self,
        OP: OP,
        *,
        machine: Machine,
        mag: Magnetics | None = None,
        loss_factors: dict[str, float] | None = None,
    ) -> dict:
        """Operating point searched in the table.

        The currents of the largest torque, or of the torque or power asked, within the limits (the interpolations of
        the table only, no simulation).

        An optimization (``scipy.optimize.minimize``, SLSQP) started from the best point of a grid of currents
        (``n_interp``), on the quantities of the table interpolated (``interp_method``): the largest torque within
        the current, voltage and torque ripple limits (``Irms_max``, ``Urms_max``, ``Tem_rip_max``: the peak-to-peak
        ripple interpolated in the ripples of the points of the table, the ones of the grid of the skewed machine
        for a rotor skew), then, when a torque or a power is asked, the
        point giving it at the lowest current or losses (``objective``). Asked (fields of the operating point): an
        input power ``Pem_av_in``, else an output power ``Pem_av_ref`` (the torque of this power at the speed),
        else a torque ``Tem_av_ref``; with a power, a torque given too limits the torque. Nothing asked, or more
        than the largest torque or power within the limits: the largest one (with a warning when more was asked).

        The losses: the Joule losses of the resistance (at ``Tsta``) and, with a magnetic model, the losses of its
        ``loss_dict`` interpolated in the losses of the simulations of the table (``LUTdq.get_loss_interpolant``:
        the ones the table has).

        Parameters
        ----------
        OP : OP
            Operating point: its speed and what is asked (its currents are not used)
        machine : Machine
            Machine of the simulation
        mag : Magnetics or None
            Magnetic model of the simulation, for its magnetic losses (``loss_dict``)
        loss_factors : dict or None
            Factors of the magnetic losses of the table by name (the corrections of ``solve``; 1 by default)

        Returns
        -------
        point : dict
            "Id", "Iq", "Ud", "Uq" [Arms, Vrms], "Phid", "Phiq" [Wbrms], "Tem_av", "Tem_rip_pp" (NaN when the
            table has no torque ripple) [N.m], "Pem_av" (Tem_av times the speed), "P_in" (electrical power and
            magnetic losses), "Pj_losses", "Pmag_losses" [W], "Pmag_losses_dict" (magnetic losses by name) and
            "efficiency" (Pem_av / P_in for a motor, P_in / Pem_av for a generator)
        """
        logger = get_logger(self)

        # Quantities of the table at dq currents (interpolated) at the speed, and the bounds of the search
        model = self._get_dq_model(
            OP.get_N0(), machine=machine, mag=mag, loss_factors=loss_factors
        )
        values, names, Omega = model.values, model.names, model.Omega
        Id_min, Id_max, Iq_min, Iq_max = model.bounds
        Nd, Nq = model.Nd, model.Nq

        # Get the quantity asked (torque or input power), its value and the torque limit
        quantity, target, Tem_limit = _get_target(OP, Omega, logger)

        # Quantities of the last point evaluated by the optimizer
        cache: dict = {}

        def value(name: str) -> Callable[[np.ndarray], float]:
            """Function of the currents [Id, Iq] giving one quantity (for the optimizer, the last point kept)."""

            def function(x: np.ndarray) -> float:
                # Calculate the quantities only for a new point
                key = (float(x[0]), float(x[1]))
                if cache.get("key") != key:
                    cache["key"], cache["values"] = key, values(x[0], x[1])
                return float(cache["values"][name][0])

            return function

        # Calculate the quantities on the grid of the search
        Id_vect = np.linspace(Id_min, Id_max, Nd)
        Iq_vect = np.linspace(Iq_min, Iq_max, Nq)
        Id_grid, Iq_grid = np.meshgrid(Id_vect, Iq_vect)
        grid = values(Id_grid.ravel(), Iq_grid.ravel())

        # Set the constraints of the optimizer and the feasible points of the grid
        constraints = []
        feasible = np.ones(grid["I"].size, dtype=bool)
        if self.Urms_max is not None:
            # Maximum voltage condition
            Urms_max = self.Urms_max
            constraints.append(
                {
                    "type": "ineq",
                    "fun": lambda x: 1 - _MARGIN - value("U")(x) / Urms_max,
                }
            )
            feasible &= grid["U"] <= Urms_max
        if self.Irms_max is not None:
            # Maximum current condition
            Irms_max = self.Irms_max
            constraints.append(
                {
                    "type": "ineq",
                    "fun": lambda x: 1 - _MARGIN - value("I")(x) / Irms_max,
                }
            )
            feasible &= grid["I"] <= Irms_max
        if self.Tem_rip_max is not None:
            # Maximum torque ripple condition (scaled by the largest torque of the grid)
            Tem_rip_max = self.Tem_rip_max
            scale = max(Tem_rip_max, np.max(np.abs(grid["Tem"]), initial=0.0), 1e-12)
            constraints.append(
                {
                    "type": "ineq",
                    "fun": lambda x: (Tem_rip_max - value("Tem_rip_pp")(x)) / scale,
                }
            )
            feasible &= grid["Tem_rip_pp"] <= Tem_rip_max
        if Tem_limit is not None and Tem_limit != 0:
            # Torque limit condition (a power asked with a torque given)
            limit = Tem_limit
            constraints.append(
                {"type": "ineq", "fun": lambda x: 1 - value("Tem")(x) / limit}
            )
            feasible &= grid["Tem"] / limit <= 1
        # Currents within the table
        bounds = [(Id_min, Id_max), (Iq_min, Iq_max)]

        # Sign of the quantity asked (negative for a generator)
        if target is not None and target < 0:
            sign = -1
        else:
            sign = 1

        # Check that the table gives the sign asked (a generator needs negative q-axis currents)
        largest_grid = np.max(np.abs(grid[quantity]), initial=0.0)
        if sign < 0 and not np.any(grid[quantity] < -_TOLERANCE * largest_grid):
            raise InputError(
                f"{quantity} = {target:g} asked (generator): the look-up table gives no negative {quantity}, compute"
                " it with negative q-axis currents (UseCaseLUTdq: Iq_min < 0)"
            )

        # Largest torque (or input power) within the limits
        x = _optimize(
            lambda x: -sign * value(quantity)(x),
            grid,
            score=-sign * grid[quantity],
            feasible=feasible,
            constraints=constraints,
            bounds=bounds,
            logger=logger,
        )
        if target is not None:
            largest = value(quantity)(x)
            if sign * target > sign * largest * (1 + _TOLERANCE):
                # More than the largest torque or power asked: take the largest one
                logger.warning(
                    f"{quantity} = {target:g} asked cannot be reached within the limits: {largest:g}, the largest"
                )
            elif sign * target < sign * largest * (1 - _TOLERANCE):
                # Minimize the current (MTPA) or the losses at the quantity asked
                if self.objective == "torque":
                    cost = "I"
                else:
                    cost = "Ploss"
                if target == 0:
                    # Zero asked: equality constraint (scaled by the largest value)
                    scale = max(1.0, abs(largest))
                    asked = {"type": "eq", "fun": lambda x: value(quantity)(x) / scale}
                    is_asked = np.abs(grid[quantity]) <= np.min(
                        np.abs(grid[quantity][feasible]), initial=np.inf
                    )
                else:
                    # At least the quantity asked
                    asked = {
                        "type": "ineq",
                        "fun": lambda x: value(quantity)(x) / target - 1,
                    }
                    is_asked = grid[quantity] / target >= 1
                x = _optimize(
                    value(cost),
                    grid,
                    score=grid[cost],
                    feasible=feasible & is_asked,
                    constraints=[*constraints, asked],
                    bounds=bounds,
                    logger=logger,
                    start=x,
                )
        # Calculate the quantities at the point found
        point = values(x[0], x[1])

        # Launch warnings
        if self.Urms_max is not None and point["U"][0] > self.Urms_max * (
            1 + _TOLERANCE
        ):
            logger.warning("Voltage constraint cannot be reached")
        if self.Irms_max is not None and point["I"][0] > self.Irms_max * (
            1 + _TOLERANCE
        ):
            logger.warning("Current constraint cannot be reached")
        if self.Tem_rip_max is not None and point["Tem_rip_pp"][
            0
        ] > self.Tem_rip_max * (1 + _TOLERANCE):
            logger.warning("Torque ripple constraint cannot be reached")
        # Output power and input power
        Pem_av = float(point["Tem"][0]) * Omega
        P_in = float(point["P_in"][0])

        # Efficiency of a motor or a generator
        efficiency = float(comp_efficiency(P_in, Pem_av))

        return {
            **{
                name: float(point[name][0])
                for name in ("Id", "Iq", "Ud", "Uq", "Phid", "Phiq")
            },
            "Tem_av": float(point["Tem"][0]),
            "Tem_rip_pp": float(point["Tem_rip_pp"][0]),
            "Pem_av": Pem_av,
            "P_in": P_in,
            "Pj_losses": float(point["Pj"][0]),
            "Pmag_losses": float(point["Pmag"][0]),
            "Pmag_losses_dict": {
                name: float(point["Pmag_dict"][0, k]) for k, name in enumerate(names)
            },
            "efficiency": efficiency,
        }

    def get_LUT(self) -> LUTdq:
        """Look-up table of the model.

        Returns
        -------
        LUT : LUTdq
            Look-up table of the model
        """
        if self.LUT_enforced is None:
            raise FieldMissingError(
                "ElecLUTdq.LUT_enforced is not set: compute the look-up table with UseCaseLUTdq and give it"
            )
        return self.LUT_enforced

    def run(self, *, output: Output) -> None:
        """Run the electrical model.

        The currents of an operating point without them solved first (``solve``), then the equivalent circuit
        (``Electrical.run``).

        Parameters
        ----------
        output : Output
            Output of the simulation
        """
        OP = output.elec.OP
        if OP is not None and None in OP.get_Id_Iq().values():
            # Solve the currents of the operating point in the table
            solved = self.solve(output=output)
            # The voltages from the equivalent circuit at these currents (Electrical.run)
            OP.set_Id_Iq(**solved.get_Id_Iq())

        # Run the equivalent circuit (Electrical.run)
        super().run(output=output)

    def set_eec_parameters(self, eec: EEC, *, machine: Machine) -> None:
        """Set the parameters of the equivalent circuit at its operating point.

        Interpolated in the look-up table (the grid of the skewed machine for a rotor skew).

        Parameters
        ----------
        eec : EEC
            Equivalent circuit of the output (EEC_PMSM), at the operating point and temperatures of the model
        machine : Machine
            Machine of the simulation
        """
        if not isinstance(eec, EEC_PMSM):
            raise ValueError(
                f"The equivalent circuit of ElecLUTdq is an EEC_PMSM, not {type(eec).__name__}"
            )
        # Interpolate the parameters in the grid of the machine
        grid = self._get_grid(machine)[0]
        eec.update_from_ref(grid, machine=machine, method=self.interp_method)

    def solve(self, *, output: Output) -> OPdq:
        """Operating point of the output with its currents and voltages.

        The one searched in the table (``comp_OP``), checked by a simulation with the objective "efficiency".

        With the objective "efficiency" and the magnetic losses of a ``MagLUT`` computed on the mesh solution
        (``type_loss_interp="mesh"``), the losses of the search (interpolated in the losses of the simulations of the
        table) are checked by a simulation at the point found (this model and the magnetic model of the
        simulation, without the air gap flux density and the winding flux linkage, the torque of the table): the
        search is done again with the losses corrected (their ratio), until the currents change by less than 0.1 %
        (3 simulations at most).

        Parameters
        ----------
        output : Output
            Output of the simulation (its operating point, ``output.elec.OP``: the speed and what is asked)

        Returns
        -------
        OP : OPdq
            Operating point of the output with the currents, voltages and efficiency found
        """
        OP = output.elec.OP
        if not isinstance(OP, OPdq):
            raise InputError(
                f"ElecLUTdq solves an operating point OPdq (output.elec.OP), not {type(OP).__name__}"
            )
        # Get machine and magnetic model
        machine = output.simu.machine
        mag = getattr(output.simu, "mag", None)
        logger = get_logger(self)

        # Search the operating point in the table
        point = self.comp_OP(OP, machine=machine, mag=mag)

        if self._is_check_needed(mag, point):
            assert mag is not None  # Checked by _is_check_needed
            # Correct the magnetic losses of the table by simulations at the point found
            factors: dict[str, float] = {}
            n_check = 0
            while n_check < _N_CHECK:
                n_check += 1

                # Magnetic losses of a simulation at the point found
                checked = self._run_check(output, point, mag=mag)

                # Correction factors: losses of the simulation / losses of the search
                for name, estimate in point["Pmag_losses_dict"].items():
                    value = checked.get(name)
                    if estimate > 0 and value is not None:
                        factors[name] = factors.get(name, 1.0) * value / estimate

                # Search again with the corrected losses
                new = self.comp_OP(OP, machine=machine, mag=mag, loss_factors=factors)

                # Stop when the currents do not change any more
                change = np.hypot(new["Id"] - point["Id"], new["Iq"] - point["Iq"])
                point = new
                if change <= _CHECK_TOLERANCE * max(
                    1.0, np.hypot(point["Id"], point["Iq"])
                ):
                    break

            logger.info(
                f"Magnetic losses of the table corrected by {n_check} simulation(s): factors "
                + ", ".join(f"{name} {factor:.4g}" for name, factor in factors.items())
            )
        logger.info(
            f"Operating point at {OP.get_N0():g} rpm: Id = {point['Id']:.4g} Arms, Iq = {point['Iq']:.4g} Arms,"
            f" Tem = {point['Tem_av']:.4g} N.m"
        )

        # Operating point with the currents, voltages and efficiency found
        solved = OP.model_copy(deep=True)
        solved.set_Id_Iq(point["Id"], point["Iq"])
        solved.set_Ud_Uq(point["Ud"], point["Uq"])
        solved.efficiency = point["efficiency"]
        return solved

    def _comp_Rs(self, *, machine: Machine, N0: float) -> float:
        """Stator phase resistance at the temperature of the model and the frequency of the speed.

        With the skin effect: the one given (``eec.R1``), else computed, as in the equivalent circuit.
        """
        # Copy of the equivalent circuit of the model (not modified)
        if self.eec is not None:
            eec = self.eec.model_copy(deep=True)
        else:
            eec = EEC_PMSM()

        # Resistance given
        if eec.R1 is not None:
            return eec.R1

        # Temperatures and electrical frequency of the operating point
        eec.Tsta, eec.Trot = self.Tsta, self.Trot
        eec.OP = OPdq(N0=N0, felec=N0 / 60 * machine.get_pole_pair_number())

        # Update skin effect
        if eec.type_skin_effect:
            eec.comp_skin_effect(machine=machine)

        return eec.comp_R1(machine=machine)

    def _get_dq_model(
        self,
        N0: float,
        *,
        machine: Machine,
        mag: Magnetics | None = None,
        loss_factors: dict[str, float] | None = None,
    ) -> _DQModel:
        """Function of the dq currents giving the quantities of the table at a speed.

        Interpolated: flux linkages, voltages, torque, Joule and magnetic losses, input power; with the bounds of the
        currents and the size of the grid of the search (``comp_OP``, ``comp_dq_values``).
        """
        LUT = self.get_LUT()
        logger = get_logger(self)

        # Stator winding number of phases
        qs = machine.stator.winding.qs
        # Number of pole pairs
        p = machine.get_pole_pair_number()
        # Mechanical speed [rad/s]
        Omega = 2 * np.pi * N0 / 60
        # Electrical pulsation [rad/s]
        ws = Omega * p
        # Stator phase resistance at the temperature and frequency of the operating point
        Rs = self._comp_Rs(machine=machine, N0=N0)

        # Get the grid of the machine (the grid of the skewed machine for a rotor skew)
        grid, rotations = self._get_grid(machine)

        # Bounds of the currents of the table and size of the grid of the search
        Id_min, Id_max, Iq_min, Iq_max, Nd, Nq = _search_grid(grid, self.n_interp)

        # Interpolants of the dq flux linkages
        flux_d = grid.get_interpolant("phid", self.interp_method)
        flux_q = grid.get_interpolant("phiq", self.interp_method)

        # Interpolant of the peak-to-peak torque ripple (needed by its limit; NaN without ripple in the table)
        if grid.Tem_rip_pp is not None:
            ripple = grid.get_interpolant("Tem_rip_pp", self.interp_method)
        elif self.Tem_rip_max is not None:
            raise InputError(
                "ElecLUTdq.Tem_rip_max: the look-up table has no torque ripple (LUTdq.Tem_rip_pp), compute it with"
                " the torque of its simulations"
            )
        else:
            ripple = None

        # Interpolant of the magnetic losses of the table (averaged over the slices for a rotor skew)
        names = _get_loss_names(LUT, mag, logger)
        if names:
            losses = LUT.get_loss_interpolant(names, N0=N0)
        else:
            losses = None
        if losses is not None and rotations is not None:
            losses = _skew_interpolant(
                losses,
                rotations,
                Id_bounds=(Id_min, Id_max),
                Iq_bounds=(Iq_min, Iq_max),
            )

        # Correction factors of the magnetic losses (1 by default)
        if loss_factors is None:
            loss_factors = dict()
        factors = np.array([loss_factors.get(name, 1.0) for name in names])

        def values(Id, Iq, is_strict: bool = True) -> dict[str, np.ndarray]:
            """Quantities at the currents (arrays); out of the grid: an error, or NaN without is_strict."""
            Id = np.atleast_1d(np.asarray(Id, float))
            Iq = np.atleast_1d(np.asarray(Iq, float))

            # Interpolate Phid/Phiq at the currents
            Phid = np.atleast_1d(flux_d(Id, Iq))
            Phiq = np.atleast_1d(flux_q(Id, Iq))
            if is_strict and (np.any(np.isnan(Phid)) or np.any(np.isnan(Phiq))):
                raise ValueError(
                    f"Currents out of the grid of the look-up table: Id in [{Id_min}, {Id_max}], Iq in"
                    f" [{Iq_min}, {Iq_max}]"
                )

            # Calculate voltage (Ud/Uq)
            Ud = Rs * Id - ws * Phiq
            Uq = Rs * Iq + ws * Phid

            # Calculate electromagnetic torque from the flux linkages
            Tem = qs * p * (Phid * Iq - Phiq * Id)

            # Interpolate the peak-to-peak torque ripple of the table
            if ripple is not None:
                Tem_rip_pp = np.atleast_1d(ripple(Id, Iq))
            else:
                Tem_rip_pp = np.full(Id.shape, np.nan)

            # Stator Joule losses
            Pj = qs * Rs * (Id**2 + Iq**2)

            # Magnetic losses of the table (corrected), by name
            if losses is not None:
                Pmag_dict = losses(Id, Iq) * factors
            else:
                Pmag_dict = np.zeros((Id.size, 0))
            Pmag = np.sum(Pmag_dict, axis=1)

            # The input power must cover electrical power + magnetic losses
            P_in = qs * (Ud * Id + Uq * Iq) + Pmag

            return {
                "Id": Id,
                "Iq": Iq,
                "Phid": Phid,
                "Phiq": Phiq,
                "Ud": Ud,
                "Uq": Uq,
                "U": np.hypot(Ud, Uq),
                "I": np.hypot(Id, Iq),
                "Tem": Tem,
                "Tem_rip_pp": Tem_rip_pp,
                "Pj": Pj,
                "Pmag": Pmag,
                "Pmag_dict": Pmag_dict,
                "Ploss": Pj + Pmag,
                "P_in": P_in,
            }

        return _DQModel(
            values=values,
            names=names,
            Omega=Omega,
            bounds=(Id_min, Id_max, Iq_min, Iq_max),
            Nd=Nd,
            Nq=Nq,
        )

    def _get_grid(
        self, machine: Machine
    ) -> tuple[LUTdq, list[tuple[float, np.ndarray]] | None]:
        """Grid of the machine.

        The table, or for a rotor skew and a table computed without, the grid of the skewed machine with the rotations
        of the dq currents of its slices (``MagLUTdq.get_skew_grid``, ``get_skew_rotations``; the slices of
        ``Magnetics``).
        """
        LUT = self.get_LUT()

        # Machine without rotor skew: the table
        if machine.rotor.skew is None:
            return LUT, None

        # Table without the outputs of its simulations: taken as the one of the skewed machine
        if len(LUT.output_list) == 0:
            get_logger(self).warning(
                "The look-up table has no outputs of its simulations: its grid is taken as the one of the skewed"
                " machine (computed with its skew)"
            )
            return LUT, None
        # Table computed with the skew: the one of the skewed machine
        Slice = LUT.get_output(0).mag.Slice
        if Slice is not None and Slice.angle_rotor is not None:
            shifts = np.asarray(Slice.angle_rotor) - np.asarray(
                Slice.angle_stator if Slice.angle_stator is not None else 0
            )
            if np.any(np.abs(shifts) > 1e-12):
                return LUT, None

        # Table computed without skew: grid of the skewed machine from the slices of Magnetics
        Slice = Magnetics().get_slice_model(machine=machine)
        return (
            MagLUTdq.get_skew_grid(LUT, Slice),
            MagLUTdq.get_skew_rotations(LUT, Slice),
        )

    def _is_check_needed(self, mag: Magnetics | None, point: dict) -> bool:
        """True if the losses of the search are checked by a simulation (``solve``)."""
        return (
            self.objective == "efficiency"
            and mag is not None
            and getattr(mag, "type_loss_interp", None) == "mesh"
            and bool(point["Pmag_losses_dict"])
        )

    def _run_check(
        self, output: Output, point: dict, *, mag: Magnetics
    ) -> dict[str, float | None]:
        """Magnetic losses by name of a simulation at the currents of the point.

        This model and the magnetic model without the air gap flux density and the winding flux linkage (the torque of
        the table).
        """
        # Imported here: the simulation imports the electrical models
        from pyleecan.simulation.simu1 import Simu1

        # Copy of the input at the currents of the point
        simu = output.simu
        simu_input = simu.input.model_copy(deep=True)
        OP = output.elec.OP
        assert OP is not None  # Checked by solve
        simu_input.OP = OPdq(N0=OP.get_N0(), Id_ref=point["Id"], Iq_ref=point["Iq"])
        # Simulation of the point: this model and the magnetic model without the air gap flux density and the
        # winding flux linkage
        check = Simu1(
            name=f"{simu.name} (check of the operating point)",
            machine=simu.machine,
            input=simu_input,
            elec=self.model_copy(),
            mag=mag.model_copy(
                update={
                    "is_comp_flux_airgap": False,
                    "is_comp_flux_linkage": False,
                    "type_torque": "model",
                    "is_get_meshsolution": False,
                }
            ),
            layer=simu.layer + 1,
        )
        check_output = check.run()

        # Magnetic losses of the simulation at its electrical frequency
        if check_output.elec.OP is not None:
            felec = check_output.elec.OP.get_felec()
        else:
            felec = None
        return {
            name: check_output.loss.loss_dict[name].get_loss_scalar(felec)
            for name in point["Pmag_losses_dict"]
            if name in check_output.loss.loss_dict
        }


_TOLERANCE = 1e-6
"""Relative tolerance of the constraints of the search (voltage, current, torque)"""
_MARGIN = 1e-9
"""Relative margin of the optimizer inside the voltage and current limits: a point on a limit stays below it"""
_N_CHECK = 3
"""Largest number of simulations checking the losses of the search (``solve``)"""
_CHECK_TOLERANCE = 1e-3
"""Relative change of the currents ending the checks of the losses of the search"""


def _get_loss_names(
    LUT: LUTdq, mag: Magnetics | None, logger: Logger
) -> list[LossName]:
    """Magnetic losses of the search: the ones of the magnetic model which the table has (a warning for the others)."""
    # No magnetic model or no loss model
    if mag is None or not mag.loss_dict:
        return []

    # Warn for the losses of the magnetic model missing in the table
    in_table = LUT.get_loss_names()
    missing = [name for name in mag.loss_dict if name not in in_table]
    if missing:
        logger.warning(
            f"The losses {', '.join(missing)} are not in the look-up table (UseCaseLUTdq.is_loss): not counted in the"
            " search of the operating point"
        )
    return [name for name in mag.loss_dict if name in in_table]


def _get_target(
    OP: OP, Omega: float, logger: Logger
) -> tuple[str, float | None, float | None]:
    """Quantity asked ("Tem" or "P_in"), its value (None: the largest torque) and the limit of the torque."""
    if OP.Pem_av_in is not None:
        # Input power asked, the torque given as a limit
        return "P_in", OP.Pem_av_in, OP.Tem_av_ref

    if OP.Pem_av_ref is not None:
        # Output power asked: the torque of this power at the speed
        if Omega == 0:
            raise InputError(
                "An output power asked (OP.Pem_av_ref) needs a speed (OP.N0)"
            )
        Tem = OP.Pem_av_ref / Omega
        # Limited by the torque given
        if OP.Tem_av_ref is not None and abs(Tem) > abs(OP.Tem_av_ref):
            logger.warning(
                f"The torque of the power asked ({Tem:g} N.m) is above the torque limit (OP.Tem_av_ref ="
                f" {OP.Tem_av_ref:g} N.m): the limit"
            )
            Tem = OP.Tem_av_ref
        return "Tem", Tem, None

    # Torque asked (None: the largest torque)
    return "Tem", OP.Tem_av_ref, None


def _optimize(
    fun: Callable[[np.ndarray], float],
    grid: dict[str, np.ndarray],
    *,
    score: np.ndarray,
    feasible: np.ndarray,
    constraints: list[dict],
    bounds: list[tuple[float, float]],
    logger: Logger,
    start: np.ndarray | None = None,
) -> np.ndarray:
    """Currents [Id, Iq] minimizing fun within the constraints, by SLSQP.

    Started from the feasible point of the grid of lowest score (else from start, or the point of the grid nearest
    the constraints); the starting point kept when the result of SLSQP does not meet the constraints or is not
    better.
    """

    def violation(x: np.ndarray) -> float:
        """Sum of the violations of the constraints (relative)."""
        return sum(
            abs(c["fun"](x)) if c["type"] == "eq" else max(0.0, -c["fun"](x))
            for c in constraints
        )

    # Starting point
    points = np.column_stack([grid["Id"], grid["Iq"]])
    if np.any(feasible):
        # Feasible point of the grid of lowest score
        x0 = points[np.flatnonzero(feasible)[np.argmin(score[feasible])]]
    elif start is not None:
        # Starting point given
        x0 = np.asarray(start, dtype=float)
    else:
        # Point of the grid nearest the constraints
        x0 = points[np.argmin([violation(point) for point in points])]

    # Optimization by SLSQP, the result kept in the bounds
    result = scipy_optimize.minimize(
        fun,
        x0,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"ftol": 1e-10, "maxiter": 200},
    )
    x = np.clip(result.x, [b[0] for b in bounds], [b[1] for b in bounds])

    # Keep the result if it meets the constraints and improves the starting point
    if violation(x) <= _TOLERANCE and (violation(x0) > _TOLERANCE or fun(x) <= fun(x0)):
        return x

    # Else keep the point that violates the constraints the least
    if violation(x0) <= violation(x):
        logger.debug(
            f"Search of the operating point: SLSQP did not improve the starting point ({result.message})"
        )
        return x0
    return x


def _skew_interpolant(
    interpolant: Callable[[np.ndarray, np.ndarray], np.ndarray],
    rotations: list[tuple[float, np.ndarray]],
    *,
    Id_bounds: tuple[float, float],
    Iq_bounds: tuple[float, float],
) -> Callable[[np.ndarray, np.ndarray], np.ndarray]:
    """Interpolant of the table for a skewed machine.

    The mean over the slices (their fractions of the length) of its values at the dq currents of each slice
    (``MagLUTdq.get_skew_rotations``), these currents kept in the grid of the table (its edges).
    """

    def skewed(Id: np.ndarray, Iq: np.ndarray) -> np.ndarray:
        # Sum of the values of the slices weighted by their fractions of the length
        total: np.ndarray | float = 0.0
        for fraction, M in rotations:
            # dq currents of the slice, kept in the grid of the table
            Id_slice = np.clip(M[0, 0] * Id + M[0, 1] * Iq, *Id_bounds)
            Iq_slice = np.clip(M[1, 0] * Id + M[1, 1] * Iq, *Iq_bounds)
            total = total + fraction * interpolant(Id_slice, Iq_slice)
        return np.asarray(total)

    return skewed


def _search_grid(
    LUT: LUTdq, n_interp: int
) -> tuple[float, float, float, float, int, int]:
    """Bounds of the currents of the table and sizes of the search grid along d and q.

    n_interp is shared in proportion to the currents of the table, the grid computed if needed.
    """
    if LUT.Id is None or LUT.Iq is None:
        LUT.comp_grid()
    assert LUT.Id is not None and LUT.Iq is not None  # Set by comp_grid

    # Share n_interp between d and q in proportion to the currents of the table
    n_Id, n_Iq = LUT.Id.size, LUT.Iq.size
    Nd = n_Id if n_Id == 1 else max(2, int(n_Id * n_interp / (n_Id + n_Iq)))
    Nq = n_Iq if n_Iq == 1 else max(2, int(n_Iq * n_interp / (n_Id + n_Iq)))
    return (
        float(LUT.Id.min()),
        float(LUT.Id.max()),
        float(LUT.Iq.min()),
        float(LUT.Iq.max()),
        Nd,
        Nq,
    )


class _DQModel(NamedTuple):
    """Quantities of the table at a speed as a function of the dq currents (``ElecLUTdq._get_dq_model``)."""

    values: Callable[..., dict[str, np.ndarray]]
    """Quantities at the currents (Id, Iq, is_strict=True): arrays ("Pmag_dict": the magnetic losses, a column by name)"""
    names: list[LossName]
    """Names of the magnetic losses (columns of "Pmag_dict")"""
    Omega: float
    """Mechanical speed [rad/s]"""
    bounds: tuple[float, float, float, float]
    """Bounds of the currents of the grid: Id_min, Id_max, Iq_min, Iq_max [Arms]"""
    Nd: int
    """Number of d-axis currents of the grid of the search"""
    Nq: int
    """Number of q-axis currents of the grid of the search"""
