from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from pyleecan._core.errors import InputError
from pyleecan._core.lazy_modules import scipy_interpolate
from pyleecan.magnetics.mag_lut import MagLUT
from pyleecan.output.lut_dq import LUTdq
from pyleecan.scidatatool.data_time import DataTime
from pyleecan.scidatatool.norm_affine import NormAffine
from pyleecan.scidatatool.utils.dqh_transformation import dqh2n, n2dqh
from pyleecan.scidatatool.utils.interpolations import get_interpolation_periodic
from pyleecan.simulation.op_dq import OPdq

if TYPE_CHECKING:
    from pyleecan.output.output import Output
    from pyleecan.scidatatool.data import Data
    from pyleecan.simulation.slice_model import SliceModel


class MagLUTdq(MagLUT):
    """Magnetic model of a PMSM from a look-up table on a grid of dq currents.

    The quantities of the table (air gap flux density, winding flux linkage, torque, solutions of the mesh) are
    interpolated linearly on the grid at the dq currents of each time step (PWM currents included), the torque
    computed from the flux density (Maxwell stress tensor) or interpolated (``type_torque="model"``).

    A skewed machine from a table without skew: each slice, whose rotor is shifted by delta relative to the stator,
    is the machine without skew at the time shifted by the time the rotor takes to turn by delta, with the same
    phase currents: the dq currents of the slice are the ones of these phase currents at the electrical angle of the
    shifted time (their angle shifted by p delta, ``get_skew_rotations``); the times of the table are interpolated
    by their Fourier series. The mesh solution of a slice: the one of the table at these times and dq currents, on the
    mesh of the table; the losses of the machine are the mean of the losses of its slices (``type_loss_interp="mesh"``:
    the loss models on the mesh solution of each slice; "coeff": the losses of the table at the dq currents of each
    slice).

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
        """Weights of the simulations of the table at the time steps of the simulation.

        Bilinear on the grid at the dq currents of each time step (``LUTdq.get_interp_weights``); constant currents at
        an operating point of the table: its simulation.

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

        # Time steps of the simulation (smallest period)
        time = Time.get_values(is_smallestperiod=True)

        if delta == 0:
            # dq currents of the electrical output at the time steps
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

        # Bilinear weights on the grid at the dq currents of each time step
        return LUT.get_interp_weights(Id, Iq)

    @staticmethod
    def get_skew_grid(LUT: LUTdq, Slice: SliceModel) -> LUTdq:
        """Grid of a skewed machine from a table computed without skew.

        At each dq current of the grid, the mean over the slices (their fractions of the length of the machine) of the
        flux linkages and torques of the table at the dq currents of the slice (``get_skew_rotations``: the flux
        linkages turned back to the dq frame of the machine), as the winding flux linkage and the torque of ``MagLUTdq``
        integrated along z.

        The table is interpolated linearly (extrapolated just out of its grid, the dq currents of the slices of its
        edges). The peak-to-peak torque ripple: the one of the sum in time of the torques of the slices (the ripples
        of the slices do not add), each the torque of the table interpolated at the dq currents of the slice and
        shifted in time by its Fourier series (``_comp_skew_ripple``); None when the outputs of the table have no
        torque. Computed once for the table and the slices (``LUTdq._cached``: shared, not to be modified).

        Parameters
        ----------
        LUT : LUTdq
            Look-up table computed without skew, with the outputs of its simulations
        Slice : SliceModel
            Slices of the skewed machine (``Magnetics.get_slice_model``)

        Returns
        -------
        grid : LUTdq
            Grid of the skewed machine on the dq currents of the table (``LUTdq.get_grid``), without the outputs of
            the simulations
        """
        # Compute the grid of the table if needed
        if LUT.Id is None:
            LUT.comp_grid()

        # Build the grid of the skewed machine once for the table and these slices (again if the table changes)
        sources = (
            LUT.output_list,
            len(LUT.output_list),
            LUT.Id,
            LUT.Iq,
            LUT.phid,
            LUT.phiq,
        )
        return LUT._cached(
            ("skew grid", tuple(_get_slice_fractions(Slice))),
            sources,
            lambda: _comp_skew_grid(LUT, Slice),
        )

    @staticmethod
    def get_skew_rotations(
        LUT: LUTdq, Slice: SliceModel
    ) -> list[tuple[float, np.ndarray]]:
        """Slices of a skewed machine as rotations of the dq frame of a table computed without skew.

        The slice whose rotor is shifted by delta relative to the stator is the machine without skew at the time
        shifted by the time the rotor takes to turn by delta (``angle_rotor`` normalization of the time axis of the
        table), with the same phase currents: its dq currents are the ones of the machine turned by the electrical
        angle of this time (``angle_elec`` normalization), M @ [Id, Iq]; its dq flux linkages are the ones of the
        table at these currents turned back, M.T @ [Phid, Phiq], its torque the one of the table at these currents.

        Parameters
        ----------
        LUT : LUTdq
            Look-up table computed without skew, with the outputs of its simulations (their time axes)
        Slice : SliceModel
            Slices of the skewed machine (``Magnetics.get_slice_model``)

        Returns
        -------
        rotations : list
            By slice of a different shift: its fraction of the length of the machine (integration along z) and the
            matrix M (2, 2) turning the dq currents of the machine into the ones of the table
        """
        # Check the table: its outputs needed, the skew covered by its grid
        if len(LUT.output_list) == 0:
            raise InputError(
                "The look-up table has no outputs of its simulations: compute it keeping them"
                " (is_keep_all_output=True)"
            )
        _check_skew_covered(LUT, Slice)

        # Get the phase direction and the time axis of the table
        output = LUT.get_output(0)
        phase_dir = output.elec.phase_dir
        axes_dict = output.mag.axes_dict
        if axes_dict is None or phase_dir is None:
            raise ValueError(
                "The outputs of the look-up table have no time axis (OutMag.axes_dict) or no phase direction"
                " (OutElec.phase_dir)"
            )
        Time = axes_dict["time"]
        norm = Time.normalizations.get("angle_elec")
        if norm is None:
            raise ValueError(
                "The time axis of the look-up table needs the angle_elec normalization"
            )
        # Phase currents of Id = 1, then Iq = 1, at the electrical angle 0
        phases = dqh2n(
            np.array([[1.0, 0, 0], [0, 1.0, 0]]),
            np.zeros(2),
            n=LUT.simu.machine.stator.winding.qs,
            phase_dir=phase_dir,
        )
        rotations = []
        for delta, fraction in _get_slice_fractions(Slice):
            # Electrical angle of the time the rotor takes to turn by the shift of the slice
            angle = float(norm.normalize(_time_shift(Time, delta)))

            # dq currents of Id = 1 and Iq = 1 at this angle: the columns of M
            turned = n2dqh(phases, np.full(2, angle), phase_dir=phase_dir)
            rotations.append((fraction, turned[:, :2].T))

        return rotations

    def solve_slice(
        self,
        output: Output,
        axes_dict: dict[str, Data],
        Is_val: np.ndarray | None = None,
        Ir_val: np.ndarray | None = None,
    ) -> dict:
        """Magnetic quantities of a slice from the outputs of the look-up table (``MagLUT.solve_slice``).

        A skew covered by the table (``LUTdq.angle_skew_max``).

        Parameters
        ----------
        output : Output
            Output of the simulation
        axes_dict : dict
            Axes of the simulation (``comp_axes``)
        Is_val : ndarray or None
            Stator currents (not used: the table is weighted at the currents of the electrical output)
        Ir_val : ndarray or None
            Rotor currents (not used)

        Returns
        -------
        out_dict : dict
            Quantities of the slice for ``OutMag.store`` (``interp_outputs``)
        """
        # Check that the table covers the skew of the slices
        LUT = self.get_LUT()
        if isinstance(LUT, LUTdq):
            _check_skew_covered(LUT, output.mag.Slice)

        # Interpolate the table for the slice (MagLUT.solve_slice)
        return super().solve_slice(output, axes_dict, Is_val=Is_val, Ir_val=Ir_val)

    def _comp_mean_weights(self, output: Output, *, Time: Data) -> dict[int, float]:
        """Weights of the simulations of the table averaged over the time steps and the slices.

        The slices weighted by their fractions of the length of the machine.
        """
        weights: dict[int, float] = {}
        for delta, fraction in _get_slice_fractions(output.mag.Slice):
            # Mean weight over the time steps of the slice, times its fraction of the length
            for index, weight in self.comp_weights(
                output, Time=Time, delta=delta
            ).items():
                weights[index] = weights.get(index, 0) + fraction * float(
                    np.mean(weight)
                )
        return weights

    def _comp_slice_weights(
        self, output: Output, *, Time: Data
    ) -> dict[int, np.ndarray]:
        """Weights of the simulations of the table for the slice being solved, at its dq currents.

        ``comp_weights`` with its shift.
        """
        return self.comp_weights(
            output, Time=Time, delta=self.angle_rotor_shift - self.angle_stator_shift
        )

    def _get_slice_shift(self, Time: Data) -> tuple[float, float]:
        """Shifts of the slice being solved.

        Of the times of the table, the time the rotor takes to turn by its shift relative to the stator [s]; of the
        angles of the air gap, its stator shift [rad] (as ``MagFEMM``).
        """
        # Shift of the rotor relative to the stator
        delta = self.angle_rotor_shift - self.angle_stator_shift

        return _time_shift(Time, delta), self.angle_stator_shift


def _check_skew_covered(LUT: LUTdq, Slice: SliceModel | None) -> None:
    """Error if a slice is shifted more than the table covers.

    ``LUTdq.angle_skew_max``: the dq currents of the slice may leave its grid.
    """
    # Largest shift of the rotor relative to the stator of the slices
    largest = max(abs(delta) for delta, _ in _get_slice_fractions(Slice))

    if largest > LUT.angle_skew_max * (1 + 1e-9) + 1e-12:
        raise InputError(
            f"The look-up table covers a rotor skew up to {np.degrees(LUT.angle_skew_max):g} deg (LUTdq.angle_skew_max),"
            f" a slice is shifted by {np.degrees(largest):g} deg: compute the table with UseCaseLUTdq on the skewed"
            " machine (its grid widened for the skew), or set angle_skew_max if its grid covers the dq currents of"
            " the slices"
        )


def _comp_skew_grid(LUT: LUTdq, Slice: SliceModel) -> LUTdq:
    """Grid of a skewed machine from a table computed without skew (``MagLUTdq.get_skew_grid``)."""
    # Grid of the table without skew
    grid = LUT.get_grid()
    assert grid.Id is not None and grid.Iq is not None and grid.phidm is not None

    # dq currents of the grid (2, Nd, Nq)
    Id, Iq = np.meshgrid(grid.Id, grid.Iq, indexing="ij")
    currents = np.stack([Id, Iq])

    # Linear interpolants of the dq flux linkages and of the torque (extrapolated out of the grid)
    flux = np.stack([grid.phid, grid.phiq])
    interpolants = [
        scipy_interpolate.RegularGridInterpolator(
            (grid.Id, grid.Iq), values, bounds_error=False, fill_value=None
        )
        for values in (*flux, grid.Tem_av)
        if values is not None
    ]
    # Init the quantities of the skewed machine
    phid, phiq = np.zeros(Id.shape), np.zeros(Id.shape)
    if grid.Tem_av is None:
        Tem_av = None
    else:
        Tem_av = np.zeros(Id.shape)
    phidm = 0.0

    # Mean over the slices weighted by their fractions of the length of the machine
    rotations = MagLUTdq.get_skew_rotations(LUT, Slice)
    for fraction, M in rotations:
        # dq currents of the slice: M @ [Id, Iq]
        turned = np.einsum("ij,jkl->ikl", M, currents)
        points = (turned[0], turned[1])

        # Flux linkages of the table at these currents, turned back: M.T @ [Phid, Phiq]
        flux_slice = np.einsum(
            "ji,jkl->ikl",
            M,
            np.stack([interpolants[0](points), interpolants[1](points)]),
        )
        phid += fraction * flux_slice[0]
        phiq += fraction * flux_slice[1]

        # Flux linkage of the magnets: M.T @ [phidm, 0] along d
        phidm += fraction * float(M[0, 0]) * grid.phidm

        # Torque of the table at the dq currents of the slice
        if Tem_av is not None:
            Tem_av += fraction * interpolants[2](points)

    # Calculate the torque ripple of the skewed machine (the torques of the slices summed in time)
    shifts = [delta for delta, _ in _get_slice_fractions(Slice)]
    Tem_rip_pp = _comp_skew_ripple(LUT, grid, currents, rotations, shifts)

    # Store the grid of the skewed machine and compute its inductances
    grid.set_grid(
        grid.Id,
        grid.Iq,
        phidm=phidm,
        phid=phid,
        phiq=phiq,
        Tem_av=Tem_av,
        Tem_rip_pp=Tem_rip_pp,
    )
    return grid


def _comp_skew_ripple(
    LUT: LUTdq,
    grid: LUTdq,
    currents: np.ndarray,
    rotations: list[tuple[float, np.ndarray]],
    shifts: list[float],
) -> np.ndarray | None:
    """Peak-to-peak torque ripple of a skewed machine at the dq currents of the grid (2, Nd, Nq) [N.m].

    The sum in time of the torques of its slices (fractions of the length), each the torque of the table interpolated
    linearly at the dq currents of the slice (M @ [Id, Iq]) at the time shifted by the time the rotor takes to turn by
    its shift; None when the outputs of the table have no torque.
    """
    # Torques of the simulations of the table on their time axis (whole), None without
    outmags = [LUT.get_output(index).mag for index in range(len(LUT.output_list))]
    if any(mag.Tem is None for mag in outmags):
        return None
    Tem_ref = outmags[0].Tem
    assert Tem_ref is not None  # Checked above
    Time = next(axis for axis in Tem_ref.axes if axis.name == "time")
    time = np.asarray(Tem_ref.get_along("time")["time"], dtype=float)
    waveforms = np.array(
        [mag.Tem.get_along("time")[mag.Tem.symbol] for mag in outmags]  # ty: ignore[unresolved-attribute]
    )

    # Linear interpolant of the torques on the grid (extrapolated out of it), time last
    interpolant = scipy_interpolate.RegularGridInterpolator(
        (grid.Id, grid.Iq),
        LUT.get_grid_values(waveforms),
        bounds_error=False,
        fill_value=None,
    )

    # Sum the torques of the slices, weighted by their fractions of the length
    Tem = np.zeros((*currents.shape[1:], time.size))
    for (fraction, M), delta in zip(rotations, shifts, strict=True):
        # Torque of the table at the dq currents of the slice (Nd, Nq, Nt)
        turned = np.einsum("ij,jkl->ikl", M, currents)
        Tem_slice = interpolant((turned[0], turned[1]))

        # Shift it in time by the time the rotor takes to turn by delta (Fourier series of the samples)
        if delta != 0:
            Tem_slice = get_interpolation_periodic(
                Tem_slice,
                time,
                time + _time_shift(Time, delta),
                index=2,
                method="fourier",
            )
        Tem += fraction * Tem_slice

    # Peak-to-peak ripple of the torque of the machine
    return np.ptp(Tem, axis=2)


def _get_slice_fractions(Slice: SliceModel | None) -> list[tuple[float, float]]:
    """Shift of the rotor [rad] and fraction of the length of the machine of each slice.

    The shift relative to the stator, the fraction from the integration along z of the slice axis, for each slice of a
    different shift; a single slice without shift for no slices.
    """
    # No slices: a single slice without shift
    if Slice is None or Slice.angle_rotor is None:
        return [(0.0, 1.0)]

    # Slice axis: the slices of different shifts (unique_indices)
    axis = Slice.get_data()
    assert axis.unique_indices is not None  # Set by SliceModel.get_data

    # Rotor and stator shifts of the slices
    angle_rotor = np.asarray(Slice.angle_rotor)
    if Slice.angle_stator is None:
        angle_stator = np.zeros(angle_rotor.size)
    else:
        angle_stator = np.asarray(Slice.angle_stator)

    # Length of each slice: integrate along z a value of 1 on this slice only
    N = len(axis.unique_indices)
    lengths = list()
    for row in np.eye(N):
        data = DataTime(name="slice", symbol="w", unit="", axes=[axis], values=row)
        lengths.append(float(data.get_along("z=integrate")["w"]))
    total = sum(lengths)

    # Shift and fraction of the length of each slice
    fractions = list()
    for index, length in zip(axis.unique_indices, lengths, strict=True):
        delta = float(angle_rotor[index] - angle_stator[index])
        fractions.append((delta, length / total))

    return fractions


def _time_shift(Time: Data, delta: float) -> float:
    """Time the rotor takes to turn by delta [rad] [s].

    Signed: the direction of rotation (``angle_rotor`` normalization of the time axis, in degrees).
    """
    if delta == 0:
        return 0.0

    # Affine normalization of the rotor angle [deg]: its slope is the speed [deg/s]
    norm = Time.normalizations.get("angle_rotor")
    if not isinstance(norm, NormAffine) or norm.slope == 0:
        raise ValueError(
            "The time axis needs the angle_rotor normalization, at a speed, for a slice whose rotor is shifted (skew)"
        )
    return float(np.degrees(delta) / norm.slope)
