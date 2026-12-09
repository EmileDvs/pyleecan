from __future__ import annotations

import weakref
from collections.abc import Callable, Hashable, Sequence
from typing import Any, ClassVar, Literal, cast

import numpy as np
from numpy.typing import ArrayLike
from pydantic import Field

from pyleecan._core.lazy_modules import scipy_interpolate
from pyleecan._core.pyleecan_model import NDArray
from pyleecan.electrical.eec_pmsm import EEC_PMSM
from pyleecan.electrical.electrical import Electrical
from pyleecan.output.lut import LUT
from pyleecan.output.out_loss import LossName
from pyleecan.scidatatool.data_nd import DataND
from pyleecan.scidatatool.data_time import DataTime

_CACHES: dict[int, dict] = {}
"""Values computed once by table (``LUTdq._cached``), by id of the table (removed with it)"""


class LUTdq(LUT):
    """Look-up table on a grid of dq currents: the simulations of its operating points and their grid.

    The grid is reduced from the simulations (flux linkages, inductances, torque); the values are interpolated
    on it. The interpolants, the loss coefficients on the grid and the grid of a skewed machine are computed once
    by table (shared by the simulations which hold it), again when the fields they come from are replaced.

    The operating points are a rectangular grid of (Id, Iq) (``UseCaseLUTdq``). The grid is computed from the
    simulations when it is first needed (``comp_grid``); a table may hold the grid only, without the outputs of its
    simulations.

    Attributes
    ----------
    Phi_dqh_mean : ndarray or None, default None
        RMS stator winding flux table in dqh frame (including magnets and currents given by I_dqh) [Wbrms]
    Phi_dqh_mag : DataND or None, default None
        RMS stator winding flux linkage spectrum in dqh frame including harmonics (only magnets) [Wbrms]
    Id : ndarray or None, default None
        D-axis RMS currents of the grid, increasing (Nd,) [Arms]
    Iq : ndarray or None, default None
        Q-axis RMS currents of the grid, increasing (Nq,) [Arms]
    phid : ndarray or None, default None
        D-axis flux linkage, magnets included (Nd, Nq) [Wbrms]
    phiq : ndarray or None, default None
        Q-axis flux linkage (Nd, Nq) [Wbrms]
    phidm : float or None, default None
        D-axis flux linkage of the magnets (open circuit) [Wbrms]
    Lds : ndarray or None, default None
        D-axis secant inductance, (phid - phidm) / Id (Nd, Nq) [H]
    Lqs : ndarray or None, default None
        Q-axis secant inductance, phiq / Iq (Nd, Nq) [H]
    Ldi : ndarray or None, default None
        D-axis incremental inductance, d(phid) / d(Id) (Nd, Nq) [H]
    Lqi : ndarray or None, default None
        Q-axis incremental inductance, d(phiq) / d(Iq) (Nd, Nq) [H]
    Tem_av : ndarray or None, default None
        Average electromagnetic torque (Nd, Nq) [N.m]
    Tem_rip_pp : ndarray or None, default None
        Peak to peak torque ripple (Nd, Nq) [N.m]
    angle_skew_max : float, default 0, minimum 0
        Largest rotor shift relative to the stator of a skewed machine that the grid covers, computed without skew: the dq currents of its slices turned by up to p times it stay in the grid (UseCaseLUTdq widens it) [rad]
    """

    GRID_QUANTITIES: ClassVar[tuple[str, ...]] = (
        "phid",
        "phiq",
        "Lds",
        "Lqs",
        "Ldi",
        "Lqi",
        "Tem_av",
        "Tem_rip_pp",
    )
    """Quantities given on the grid (``interp``)"""

    Phi_dqh_mean: NDArray | None = None
    Phi_dqh_mag: DataND | None = None
    Id: NDArray | None = None
    Iq: NDArray | None = None
    phid: NDArray | None = None
    phiq: NDArray | None = None
    phidm: float | None = None
    Lds: NDArray | None = None
    Lqs: NDArray | None = None
    Ldi: NDArray | None = None
    Lqi: NDArray | None = None
    Tem_av: NDArray | None = None
    Tem_rip_pp: NDArray | None = None
    angle_skew_max: float = Field(default=0, ge=0)

    def comp_grid(self) -> None:
        """Compute the grid from the simulations of the table.

        Flux linkages, secant and incremental inductances, torque.
        """
        # Check that there is something to reduce to a grid
        if len(self.output_list) == 0 and self.Phi_dqh_mean is None:
            raise ValueError(
                "The look-up table has no grid and no simulation output: run its simulation first (keep the"
                " outputs: is_keep_all_output)"
            )

        # Get the rectangular grid of the operating points (Id, Iq)
        OP_matrix = self.get_OP_array("N0", "Id", "Iq")
        grid = _Grid(OP_matrix[:, 1], OP_matrix[:, 2])

        # Get the flux linkage of the magnets from the open circuit simulation
        Phi_dqh_mag_mean = self.get_Phi_dqh_mag_mean()
        if Phi_dqh_mag_mean is None:
            raise ValueError(
                "The look-up table has no open-circuit simulation (Id=Iq=0): the flux of the"
                " magnets is not known"
            )
        phidm = float(Phi_dqh_mag_mean[0])

        # Put the mean dq flux linkages of the operating points on the grid
        Phi_dqh_mean = self.get_Phi_dqh_mean()
        phid = grid.values(Phi_dqh_mean[:, 0])
        phiq = grid.values(Phi_dqh_mean[:, 1])

        # Put the average torque and the torque ripple on the grid (when the simulations computed them)
        values = self._get_OP_values("Tem_av")
        Tem_av = None if values is None else grid.values(values)
        values = self._get_OP_values("Tem_rip_pp")
        Tem_rip_pp = None if values is None else grid.values(values)

        # Store the grid and compute the inductances
        self.set_grid(
            grid.Id,
            grid.Iq,
            phidm=phidm,
            phid=phid,
            phiq=phiq,
            Tem_av=Tem_av,
            Tem_rip_pp=Tem_rip_pp,
        )

    def get_grid(self) -> LUTdq:
        """The table reduced to its grid, without the outputs of its simulations (computed first if needed).

        Returns
        -------
        grid : LUTdq
            Look-up table with the simulation and the grid only
        """
        if self.Id is None:
            self.comp_grid()

        # Copy the simulation and the quantities of the grid only (not the outputs of the simulations)
        names = ("Id", "Iq", "phidm", "angle_skew_max") + self.GRID_QUANTITIES
        return LUTdq(
            simu=self.simu.model_copy(deep=True),
            **{name: getattr(self, name) for name in names},
        )

    def get_grid_values(self, values_OP: np.ndarray) -> np.ndarray:
        """Values of the operating points of the table put on its grid.

        To interpolate them as the quantities of the grid.

        Parameters
        ----------
        values_OP : ndarray
            Values of the operating points, in the order of the simulations (N_OP, ...)

        Returns
        -------
        values : ndarray
            Values on the grid (Nd, Nq, ...), on the currents ``Id`` and ``Iq`` of the grid
        """
        OP_matrix = self.get_OP_array("N0", "Id", "Iq")
        return _Grid(OP_matrix[:, 1], OP_matrix[:, 2]).values(values_OP)

    def get_index_open_circuit(self) -> int | None:
        """Get index of open circuit point in output list.

        Returns
        -------
        index : int or None
            Index of open circuit point in output list (None: no Id=Iq=0 point)

        """

        # Find Id=Iq=0
        OP_list = self.get_OP_array("Id", "Iq").tolist()
        if [0, 0] in OP_list:
            index = OP_list.index([0, 0])
        else:
            index = None

        return index

    def get_interp_weights(
        self, Id: float | np.ndarray, Iq: float | np.ndarray
    ) -> dict[int, np.ndarray]:
        """Weights of the simulations of the table interpolating the operating points (Id, Iq).

        Linearly on the grid: the (at most) 4 corners of the cell of each point.

        A quantity of the outputs at (Id[i], Iq[i]) is the sum of the weights[index][i] * quantity of the simulation
        ``index``.

        Parameters
        ----------
        Id : float or ndarray
            d-axis RMS current(s) [Arms] (N,)
        Iq : float or ndarray
            q-axis RMS current(s) [Arms] (N,)

        Returns
        -------
        weights : dict
            Weights (N,) by index of the simulation in the table, for the simulations of nonzero weight
        """
        # Get the grid of the operating points
        OP_matrix = self.get_OP_array("Id", "Iq")
        grid = _Grid(OP_matrix[:, 0], OP_matrix[:, 1])

        # Index of the simulation at each point of the grid
        index_grid = np.zeros((grid.Id.size, grid.Iq.size), dtype=int)
        index_grid[grid.jd, grid.jq] = np.arange(OP_matrix.shape[0])

        # Find the cell of each current and its position in the cell along d and q
        Id, Iq = np.broadcast_arrays(np.atleast_1d(Id), np.atleast_1d(Iq))
        d0, d1, td = _cell(grid.Id, Id, "Id")
        q0, q1, tq = _cell(grid.Iq, Iq, "Iq")

        # Bilinear weights of the 4 corners of the cells, summed by simulation
        weights_OP = np.zeros((OP_matrix.shape[0], Id.size))
        points = np.arange(Id.size)
        for jd, jq, weight in (
            (d0, q0, (1 - td) * (1 - tq)),
            (d0, q1, (1 - td) * tq),
            (d1, q0, td * (1 - tq)),
            (d1, q1, td * tq),
        ):
            np.add.at(weights_OP, (index_grid[jd, jq], points), weight)

        # Keep the simulations of nonzero weight only
        weights = dict()
        for index in np.flatnonzero(np.any(weights_OP != 0, axis=1)):
            weights[int(index)] = weights_OP[index]

        return weights

    def get_interpolant(
        self, name: str, method: Literal["linear", "spline"] = "linear"
    ) -> Callable[[ArrayLike, ArrayLike], np.ndarray]:
        """Interpolant of a quantity of the grid: a function of (Id, Iq) giving its values (NaN out of the grid).

        Built once for the evaluations of a search (vectorized). The grid is computed from the simulations of the
        table when it is not set (``comp_grid``).

        Parameters
        ----------
        name : str
            Quantity of the grid (``GRID_QUANTITIES``: "phid", "Lds", "Tem_av"...)
        method : {"linear", "spline"}
            "linear": bilinear in each cell of the grid; "spline": cubic spline (of the degree the number of currents
            allows: smooth, but it may overshoot between the points of the table)

        Returns
        -------
        interpolant : callable
            Function of the d- and q-axis RMS currents [Arms] (floats or arrays) giving the values, of their shape
        """
        if name not in self.GRID_QUANTITIES:
            raise ValueError(
                f"{name} is not a quantity of the grid: {', '.join(self.GRID_QUANTITIES)}"
            )

        if self.Id is None or self.Iq is None:
            self.comp_grid()
        Id_grid, Iq_grid, values = self.Id, self.Iq, getattr(self, name)
        assert Id_grid is not None and Iq_grid is not None  # Set by comp_grid

        # Check that the simulations computed the quantity
        if values is None:
            raise ValueError(
                f"The grid has no {name} values: the simulations of the table did not compute it"
            )

        # Build the interpolant once (again if the grid is replaced)
        return self._cached(
            ("interpolant", name, method),
            (Id_grid, Iq_grid, values),
            lambda: _interpolant(Id_grid, Iq_grid, values, method),
        )

    def get_loss_interpolant(
        self, names: Sequence[LossName], *, N0: float
    ) -> Callable[[ArrayLike, ArrayLike], np.ndarray]:
        """Interpolant of the losses of the simulations of the table at a speed.

        A function of (Id, Iq) giving them, linear on the grid (NaN out of it).

        The losses of each simulation (``OutLoss.loss_dict``, computed by the loss models of its magnetic model) at
        the electrical frequency of the speed (``OutLossModel.get_loss_scalar``).

        Parameters
        ----------
        names : list of str
            Names of the losses ("stator core", "rotor magnets"...: ``get_loss_names``)
        N0 : float
            Speed [rpm]

        Returns
        -------
        interpolant : callable
            Function of the d- and q-axis RMS currents [Arms] (arrays of N values) giving the losses (N, len(names))
            [W]
        """
        # Check that every simulation computed the losses asked
        missing = [name for name in names if name not in self.get_loss_names()]
        if missing:
            raise ValueError(
                f"The losses {', '.join(missing)} are not computed by the simulations of the look-up table: compute"
                " the table with their loss models (UseCaseLUTdq.is_loss)"
            )

        # Compute the grid if needed
        if self.Id is None or self.Iq is None:
            self.comp_grid()
        assert self.Id is not None and self.Iq is not None  # Set by comp_grid

        # Loss coefficients of the simulations on the grid, by name (computed once)
        coefficients = self._cached(
            ("loss coefficients", tuple(names)),
            (self.output_list, len(self.output_list), self.Id, self.Iq),
            lambda: self._get_loss_coefficients(names),
        )

        # Electrical frequency of the speed
        felec = N0 / 60 * self.simu.machine.get_pole_pair_number()

        # Losses on the grid at this frequency: the coefficients times the frequency to their exponents
        Ploss = np.stack(
            [
                sum(
                    (
                        values * felec**exponent
                        for exponent, values in by_exponent.items()
                    ),
                    start=np.zeros((self.Id.size, self.Iq.size)),
                )
                for by_exponent in coefficients
            ],
            axis=-1,
        )

        # Linear interpolant of the losses (the one of the coefficients at the frequency: linear in them)
        interpolant = _interpolant(self.Id, self.Iq, Ploss, "linear")
        return lambda Id, Iq: np.atleast_2d(interpolant(Id, Iq))

    def get_loss_names(self) -> list[LossName]:
        """Names of the losses computed by every simulation of the table (``OutLoss.loss_dict``).

        Returns
        -------
        names : list of str
            Names of the losses, in the order of the first simulation (none without the outputs of the simulations)
        """
        # No losses without the outputs of the simulations
        if len(self.output_list) == 0:
            return []

        # Keep the losses of the first simulation that every simulation computed
        loss_dicts = [
            self.get_output(ii).loss.loss_dict for ii in range(len(self.output_list))
        ]
        names = list()
        for name in loss_dicts[0]:
            if all(name in loss_dict for loss_dict in loss_dicts):
                names.append(name)

        return names

    def get_Phi_dqh_mag(self) -> DataND | None:
        """Get magnet flux linkage over time in DQH frame.

        Returns
        -------
        Phi_dqh_mag : DataND
            magnets flux linkage in dqh frame (Nt_tot, 3)
        """

        if self.Phi_dqh_mag is None:
            # Find Id=Iq=0
            ii = self.get_index_open_circuit()

            if ii is not None:
                stator_label = self.simu.machine.stator.get_label(
                    machine=self.simu.machine
                )

                phase_dir = self.get_output(ii).elec.phase_dir

                # Integrate stator winding flux contained in LUT over z
                Phi_wind_slice = self.get_output(ii).mag.Phi_wind_slice
                if not Phi_wind_slice:
                    raise ValueError(
                        f"The simulation {ii} of the look-up table has no winding flux"
                        " (OutMag.Phi_wind_slice)"
                    )
                Phi_wind0 = cast(
                    DataTime,  # Along time
                    Phi_wind_slice[stator_label].get_data_along(
                        "time", "phase", "z=integrate"
                    ),
                )

                # dqh transform
                Phi_dqh_mag = Phi_wind0.n2dqh(
                    is_dqh_rms=True,
                    phase_dir=phase_dir,
                )

                # Store for next call
                self.Phi_dqh_mag = Phi_dqh_mag

        return self.Phi_dqh_mag

    def get_Phi_dqh_mag_mean(self) -> np.ndarray | None:
        """Get the mean magnets flux linkage in DQH frame.

        Returns
        -------
        Phi_dqh_mag_mean : ndarray
            mean magnets flux linkage in dqh frame (3,)
        """

        if self.phidm is not None and len(self.output_list) == 0:
            # Table reduced to its grid
            return np.array([self.phidm, 0, 0])

        eec = self.get_eec()

        if eec is not None and eec.Phid_mag is not None and eec.Phiq_mag is not None:
            # Get values from eec
            Phi_dqh_mag_mean = np.array([eec.Phid_mag, eec.Phiq_mag, 0])
        else:
            # Get stator winding flux due to magnets
            Phi_dqh_mag = self.get_Phi_dqh_mag()

            if Phi_dqh_mag is not None:
                # Get mean value
                Phi_dqh_mag_mean = Phi_dqh_mag.get_along("time=mean", "phase")[
                    Phi_dqh_mag.symbol
                ]
                # Store in eec for further use
                if eec is None:
                    eec = EEC_PMSM()
                    elec = self.simu.elec
                    if elec is None:
                        elec = Electrical()
                        self.simu.elec = elec
                    elec.eec = eec
                eec.Phid_mag = float(Phi_dqh_mag_mean[0])
                eec.Phiq_mag = float(Phi_dqh_mag_mean[1])

            else:
                # No open circuit simulation in the table
                Phi_dqh_mag_mean = None

        return Phi_dqh_mag_mean

    def get_Phi_dqh_mean(self) -> np.ndarray:
        """Get the mean value of stator flux along dqh axes.

        Returns
        -------
        Phi_dqh_mean : ndarray
            mean flux linkage in dqh frame (N_dq, 3)
        """

        if self.Phi_dqh_mean is None:
            N_OP = len(self.output_list)

            Phi_dqh_mean = np.zeros((N_OP, 3))

            stator_label = self.simu.machine.stator.get_label(machine=self.simu.machine)

            phase_dir = self.get_output(0).elec.phase_dir

            for ii in range(N_OP):
                eec_i = self.get_output(ii).elec.eec

                if (
                    eec_i is not None
                    and eec_i.Phid is not None
                    and eec_i.Phiq is not None
                ):
                    # Get values from eec
                    Phi_dqh_mean[ii, :] = np.array([eec_i.Phid, eec_i.Phiq, 0])

                else:
                    # Integrate stator winding flux contained in LUT over z
                    Phi_wind_slice = self.get_output(ii).mag.Phi_wind_slice
                    if not Phi_wind_slice:
                        raise ValueError(
                            f"The simulation {ii} of the look-up table has no winding flux"
                            " (OutMag.Phi_wind_slice)"
                        )
                    Phi_wind = cast(
                        DataTime,  # Along time
                        Phi_wind_slice[stator_label].get_data_along(
                            "time", "phase", "z=integrate"
                        ),
                    )

                    # dqh transform
                    Phi_dqh = Phi_wind.n2dqh(
                        is_dqh_rms=True,
                        phase_dir=phase_dir,
                    )
                    # mean over time axis
                    Phi_dqh_mean[ii, :] = Phi_dqh.get_along("time=mean", "phase")[
                        Phi_dqh.symbol
                    ]

                    # Store values in eec for further use
                    if eec_i is None:
                        eec_i = EEC_PMSM()
                        self.get_output(ii).elec.eec = eec_i
                    eec_i.Phid = float(Phi_dqh_mean[ii, 0])
                    eec_i.Phiq = float(Phi_dqh_mean[ii, 1])

            # Store for next call
            self.Phi_dqh_mean = Phi_dqh_mean

        return self.Phi_dqh_mean

    def interp(
        self,
        name: str,
        Id: float | np.ndarray,
        Iq: float | np.ndarray,
        method: Literal["linear", "spline"] = "linear",
    ) -> float | np.ndarray:
        """Value of a quantity of the grid at (Id, Iq), interpolated (NaN out of the grid).

        The grid is computed from the simulations of the table when it is not set (``comp_grid``); for many
        evaluations, build the interpolant once (``get_interpolant``).

        Parameters
        ----------
        name : str
            Quantity of the grid (``GRID_QUANTITIES``: "phid", "Lds", "Tem_av"...)
        Id : float or ndarray
            d-axis RMS current(s) [Arms]
        Iq : float or ndarray
            q-axis RMS current(s) [Arms]
        method : {"linear", "spline"}
            Interpolation on the grid (``get_interpolant``)

        Returns
        -------
        value : float or ndarray
            Interpolated value(s), of the shape of Id and Iq
        """
        value = self.get_interpolant(name, method)(Id, Iq)

        # Return a float for a single current
        if np.ndim(value) == 0:
            return float(value)
        else:
            return value

    def set_grid(
        self,
        Id: np.ndarray,
        Iq: np.ndarray,
        *,
        phidm: float,
        phid: np.ndarray,
        phiq: np.ndarray,
        Tem_av: np.ndarray | None = None,
        Tem_rip_pp: np.ndarray | None = None,
    ) -> None:
        """Set the grid from its flux linkages: the secant and incremental inductances computed from them.

        Parameters
        ----------
        Id : ndarray
            d-axis RMS currents of the grid, increasing (Nd,) [Arms]
        Iq : ndarray
            q-axis RMS currents of the grid, increasing (Nq,) [Arms]
        phidm : float
            d-axis flux linkage of the magnets (open circuit) [Wbrms]
        phid : ndarray
            d-axis flux linkages (Nd, Nq) [Wbrms]
        phiq : ndarray
            q-axis flux linkages (Nd, Nq) [Wbrms]
        Tem_av : ndarray or None
            Average torques (Nd, Nq) [N.m]
        Tem_rip_pp : ndarray or None
            Peak to peak torque ripples (Nd, Nq) [N.m]
        """
        self.Id, self.Iq, self.phidm = Id, Iq, phidm
        self.phid, self.phiq = phid, phiq
        self.Tem_av, self.Tem_rip_pp = Tem_av, Tem_rip_pp

        # Secant inductances (at a zero current: the value of the neighbouring currents)
        self.Lds = _secant(phid - phidm, Id, axis=0)
        self.Lqs = _secant(phiq, Iq, axis=1)

        # Incremental inductances, by finite differences (a single current: the secant one)
        self.Ldi = _gradient(phid - phidm, Id, axis=0, secant=self.Lds)
        self.Lqi = _gradient(phiq, Iq, axis=1, secant=self.Lqs)

    def _cached(self, key: Hashable, sources: tuple, build: Callable[[], Any]) -> Any:
        """Value computed once for the table (``_CACHES``).

        Built again when one of its sources (fields of the table, their lengths) is replaced.
        """
        # Cache of the table, removed with it
        cache = _CACHES.get(id(self))
        if cache is None:
            cache = _CACHES[id(self)] = {}
            weakref.finalize(self, _CACHES.pop, id(self), None)

        # Build the value when it is not cached, or its sources changed
        entry = cache.get(key)
        if entry is None or not all(
            _is_same(old, new) for old, new in zip(entry[0], sources, strict=True)
        ):
            entry = cache[key] = (sources, build())
        return entry[1]

    def _get_loss_coefficients(
        self, names: Sequence[LossName]
    ) -> list[dict[float, np.ndarray]]:
        """Coefficients of the losses of the simulations on the grid, by name and exponent (Nd, Nq).

        ``OutLossModel.coeff_dict``: the losses the sum of the coefficients times the electrical frequency to their
        exponents; the losses without coefficients constant.
        """
        N_OP = len(self.output_list)
        coefficients = []
        for name in names:
            # Coefficients of each simulation by exponent (N_OP,)
            by_exponent: dict[float, np.ndarray] = {}
            for ii in range(N_OP):
                loss = self.get_output(ii).loss.loss_dict[name]
                if loss.coeff_dict:
                    items = [
                        (float(key), value) for key, value in loss.coeff_dict.items()
                    ]
                else:
                    items = [(0.0, loss.scalar_value or 0.0)]
                for exponent, value in items:
                    by_exponent.setdefault(exponent, np.zeros(N_OP))[ii] += value

            # Put them on the grid
            coefficients.append(
                {
                    exponent: self.get_grid_values(values)
                    for exponent, values in by_exponent.items()
                }
            )
        return coefficients

    def _get_OP_values(self, name: str) -> np.ndarray | None:
        """Values of a quantity of the magnetic outputs for each operating point.

        Its data keeper, or the outputs of the simulations (None when they do not have it).
        """
        N_OP = self.get_OP_array("Id").shape[0]

        # Get the values from the data keeper of the quantity
        keeper = self.xoutput_dict.get(name)
        if keeper is not None and len(keeper.result) == N_OP:
            return np.array(keeper.result, dtype=float)

        # Else get them from the outputs of the simulations (all of them needed)
        if len(self.output_list) != N_OP:
            return None
        values = [getattr(self.get_output(ii).mag, name) for ii in range(N_OP)]
        if any(value is None for value in values):
            return None

        return np.array(values, dtype=float)


class _Grid:
    """Rectangular grid of the operating points of a table."""

    def __init__(self, Id_OP: np.ndarray, Iq_OP: np.ndarray):
        self.Id, self.jd = np.unique(Id_OP, return_inverse=True)
        """Currents of the grid, increasing, and the position of each operating point on them"""
        self.Iq, self.jq = np.unique(Iq_OP, return_inverse=True)
        """Currents of the grid, increasing, and the position of each operating point on them"""

        # Check that each (Id, Iq) of the grid is given once
        N = Id_OP.size
        points = np.unique(np.column_stack([self.jd, self.jq]), axis=0)
        if self.Id.size * self.Iq.size != N or points.shape[0] != N:
            raise ValueError(
                f"The {N} operating points are not a grid of their {self.Id.size} Id and {self.Iq.size} Iq values"
                " (each (Id, Iq) once)"
            )

    def values(self, values_OP: np.ndarray) -> np.ndarray:
        """Values on the grid (Nd, Nq, ...) from the values of the operating points (N_OP, ...)."""
        values_OP = np.asarray(values_OP)
        values = np.zeros((self.Id.size, self.Iq.size) + values_OP.shape[1:])
        values[self.jd, self.jq] = values_OP
        return values


def _secant(flux: np.ndarray, current: np.ndarray, axis: int) -> np.ndarray:
    """Flux / current along an axis.

    At a zero current, the mean of the values at the neighbouring currents (NaN for a single current of 0).
    """
    # Shape of the currents along the axis
    shape = [1, 1]
    shape[axis] = -1

    # Flux / current (NaN at a zero current)
    is_zero = current == 0
    with np.errstate(divide="ignore", invalid="ignore"):
        L = flux / np.where(is_zero, np.nan, current).reshape(shape)

    # At a zero current: mean of the values at the neighbouring currents
    for index in np.flatnonzero(is_zero).tolist():
        neighbours = [ii for ii in (index - 1, index + 1) if 0 <= ii < current.size]
        if neighbours:
            L[_along(axis, index)] = np.mean(
                [L[_along(axis, ii)] for ii in neighbours], axis=0
            )

    return L


def _cell(values: np.ndarray, x: np.ndarray, name: str):
    """Cell of increasing grid values holding each x.

    Indices of its bounds and position in it (0 to 1); a single value is a cell of its own.
    """
    # Check that x is in the grid (with a tolerance)
    tol = 1e-9 * max(1.0, float(np.max(np.abs(values))))
    if np.any(x < values[0] - tol) or np.any(x > values[-1] + tol):
        raise ValueError(
            f"{name} = {x.min():g} to {x.max():g} A out of the grid of the look-up table ({values[0]:g} to"
            f" {values[-1]:g} A)"
        )

    if values.size == 1:
        # Single value: a cell of its own
        zero = np.zeros(x.size, dtype=int)
        return zero, zero, np.zeros(x.size)
    else:
        # Lower bound of the cell of each x and position in the cell
        i0 = np.clip(np.searchsorted(values, x, side="right") - 1, 0, values.size - 2)
        position = (x - values[i0]) / (values[i0 + 1] - values[i0])
        return i0, i0 + 1, np.clip(position, 0, 1)


def _gradient(
    flux: np.ndarray, current: np.ndarray, axis: int, secant: np.ndarray
) -> np.ndarray:
    """d(flux) / d(current) along an axis, by finite differences (a single current: the secant inductance)."""
    if current.size == 1:
        # Single current: the secant inductance
        return secant.copy()
    else:
        # Finite differences along the axis
        return np.asarray(np.gradient(flux, current, axis=axis))


def _along(axis: int, index: int) -> tuple:
    """Index of the row (axis 0) or column (axis 1) of a matrix."""
    return (index, slice(None)) if axis == 0 else (slice(None), index)


def _is_same(old: Any, new: Any) -> bool:
    """True if a source of a cached value is the same: the same object, or an equal length."""
    return old is new or (type(old) is int and type(new) is int and old == new)


def _interpolant(
    Id: np.ndarray, Iq: np.ndarray, values: np.ndarray, method: str
) -> Callable[[ArrayLike, ArrayLike], np.ndarray]:
    """Function of (Id, Iq) interpolating values on the grid (Nd, Nq, ...).

    Linear, or spline (2D values only); NaN out of the grid.
    """
    if method == "linear":
        # Bilinear interpolation on the regular grid (NaN out of it)
        linear = scipy_interpolate.RegularGridInterpolator(
            (Id, Iq), values, method="linear", bounds_error=False
        )
        return lambda i_d, i_q: linear((i_d, i_q))

    # Check the method and the number of currents of the spline
    if method != "spline":
        raise ValueError(f"Interpolation method: 'linear' or 'spline', not {method!r}")
    if Id.size < 2 or Iq.size < 2:
        raise ValueError(
            "The spline interpolation needs at least two currents along d and q in the table: use 'linear'"
        )

    # Spline of the degree allowed by the number of currents (cubic at most)
    spline = scipy_interpolate.RectBivariateSpline(
        Id, Iq, values, kx=min(3, Id.size - 1), ky=min(3, Iq.size - 1)
    )

    def interpolant(i_d: ArrayLike, i_q: ArrayLike) -> np.ndarray:
        # Evaluate the spline in the grid, NaN out of it
        i_d, i_q = np.broadcast_arrays(np.asarray(i_d, float), np.asarray(i_q, float))
        inside = (i_d >= Id[0]) & (i_d <= Id[-1]) & (i_q >= Iq[0]) & (i_q <= Iq[-1])
        return np.where(inside, spline.ev(i_d, i_q), np.nan)

    return interpolant
