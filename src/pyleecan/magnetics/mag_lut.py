from __future__ import annotations

from typing import TYPE_CHECKING, Literal

import numpy as np

from pyleecan._core.errors import InputError
from pyleecan.magnetics.magnetics import Magnetics
from pyleecan.mesh.solution_data import SolutionData
from pyleecan.mesh.solution_vector import SolutionVector
from pyleecan.output.lut import LUT
from pyleecan.output.out_loss_model import OutLossModel
from pyleecan.scidatatool.vector_field import VectorField

if TYPE_CHECKING:
    from pyleecan.mesh.mesh_solution import MeshSolution
    from pyleecan.output.output import Output
    from pyleecan.scidatatool.data import Data
    from pyleecan.scidatatool.data_nd import DataND
    from pyleecan.simulation.slice_model import SliceModel


class MagLUT(Magnetics):
    """Magnetic model reading its results in a look-up table.

    The outputs of the simulation of the table at the same operating point, on the time and angle axes of the
    simulation.

    The steps of ``Magnetics.run``; the quantities of the table (air gap flux density, winding flux linkage,
    torque, solutions of the mesh) are taken at the same electrical angles (``angle_elec`` normalization of the time
    axes: the speed can differ from the one of the table), on the smallest periods of the axes of the simulation,
    interpolated linearly when the discretization differs, slice by slice (``solve_slice``). The torque is
    computed from the air gap flux density (``type_torque="MST"``, Maxwell stress tensor, ``OutMag.store``) or
    taken in the table (``type_torque="model"``: the torque of its simulations, without the air gap flux density).

    The table is computed without skew (one slice); a skewed machine is interpolated by ``MagLUTdq`` (its slices
    are at other dq currents than the operating point).

    Attributes
    ----------
    LUT_enforced : LUT or None, default None
        Look-up table with the outputs of its simulations (computed with ``is_keep_all_output=True``)
    type_loss_interp : {'mesh', 'coeff'}, default "mesh"
        Losses of ``loss_dict``: "mesh" computed by its loss models on the mesh solution of the table interpolated (the most accurate), "coeff" the coefficients of the losses of the table (``OutLoss.loss_dict``, computed with the table) interpolated with the same weights
    is_comp_flux_airgap : bool, default True
        True to interpolate the air gap flux density (needed by the torque of the Maxwell stress tensor, ``type_torque="MST"``)
    is_comp_flux_linkage : bool, default True
        True to interpolate the winding flux linkage
    """

    LUT_enforced: LUT | None = None
    type_loss_interp: Literal["mesh", "coeff"] = "mesh"
    is_comp_flux_airgap: bool = True
    is_comp_flux_linkage: bool = True

    def comp_losses(self, *, output: Output) -> None:
        """Compute the losses of ``loss_dict``, stored in ``output.loss.loss_dict``: on the mesh solution
        interpolated (``comp_losses_interp_mesh``) or from the coefficients of the table
        (``comp_losses_interp_coeff``), by ``type_loss_interp``.

        Parameters
        ----------
        output : Output
            Output of the simulation
        """
        if self.type_loss_interp == "mesh":
            # Loss models on the mesh solution of the table interpolated
            self.comp_losses_interp_mesh(output=output)
        else:
            # Coefficients of the losses of the table interpolated
            self.comp_losses_interp_coeff(output=output)

    def comp_losses_interp_coeff(self, *, output: Output) -> None:
        """Losses of ``loss_dict`` from the ones of the simulations of the table (``OutLoss.loss_dict``): their
        coefficients (polynomial in the electrical frequency) weighted as the other quantities (``comp_weights``,
        mean over the time steps, and over the slices with ``MagLUTdq``); the losses of the table computed by the models of its simulations.

        Parameters
        ----------
        output : Output
            Output of the simulation (its operating point, the magnetic axes)
        """
        # No loss model
        if not self.loss_dict:
            return

        # Get the table, the operating point and the axes of the magnetic model
        LUT = self.get_LUT()
        OP = output.elec.OP
        axes_dict = output.mag.axes_dict
        if OP is None or axes_dict is None:
            raise InputError(
                "The losses of the table are interpolated after the magnetic model (OutElec.OP, OutMag.axes_dict)"
            )

        # Weights of the simulations of the table, averaged over the time steps (and the slices)
        weights = self._comp_mean_weights(output, Time=axes_dict["time"])

        # Electrical frequency of the operating point
        felec = OP.get_felec()

        for name in self.loss_dict:
            # Weighted sum of the loss coefficients of the simulations of the table
            coeff_dict: dict[str, float] = {}
            table = None
            for index, weight in weights.items():
                table = LUT.get_output(index).loss.loss_dict.get(name)
                if table is None or not table.coeff_dict:
                    raise InputError(
                        f"The simulation {index} of the look-up table has no {name} losses: compute the table with"
                        " them (loss_dict of its magnetic model)"
                    )
                for key, value in table.coeff_dict.items():
                    coeff_dict[key] = coeff_dict.get(key, 0) + weight * value
            assert table is not None  # At least one simulation of the table

            # Losses of the simulation from these coefficients
            out_loss = OutLossModel(
                name=name,
                coeff_dict=coeff_dict,
                group=table.group,
                loss_model=table.loss_model,
            )

            # Losses at the electrical frequency (stored in scalar_value)
            out_loss.get_loss_scalar(felec)
            output.loss.loss_dict[name] = out_loss

    def comp_losses_interp_mesh(self, *, output: Output) -> None:
        """Losses of ``loss_dict`` computed by its loss models on the mesh solution of the table interpolated
        (``Magnetics.comp_losses``; the mesh solution interpolated even without ``is_get_meshsolution``, removed
        then).

        Parameters
        ----------
        output : Output
            Output of the simulation
        """
        super().comp_losses(output=output)

    def comp_weights(self, output: Output, *, Time: Data) -> dict[int, np.ndarray]:
        """Weights of the simulations of the table at the time steps of the simulation: the simulation of the table
        at the operating point of the output (``LUT.get_index_OP``).

        Parameters
        ----------
        output : Output
            Output of the simulation (its operating point: ``output.elec.OP``)
        Time : Data
            Time axis of the simulation (its smallest period)

        Returns
        -------
        weights : dict
            Weights on the time steps (Nt,) by index of the simulation in the table
        """
        LUT = self.get_LUT()
        OP = output.elec.OP
        if OP is None:
            raise InputError(
                "OutElec.OP is not set: generate the input first (gen_input)"
            )

        # Find the operating point in the table
        index = LUT.get_index_OP(OP)
        if index is None:
            raise InputError(
                f"The operating point {OP.get_OP_array('Id', 'Iq')[0].tolist()} (Id, Iq) is not in the look-up"
                " table: interpolate it with MagLUTdq"
            )

        # Weight 1 at every time step
        return {index: np.ones(Time.get_length(is_smallestperiod=True))}

    def get_LUT(self) -> LUT:
        """Look-up table of the model, with the outputs of its simulations.

        Returns
        -------
        LUT : LUT
            Look-up table of the model
        """
        LUT = self.LUT_enforced
        if LUT is None:
            raise InputError(
                f"{type(self).__name__}.LUT_enforced is not set: give the look-up table"
            )

        # The outputs of the simulations are interpolated: they are needed
        if len(LUT.output_list) == 0:
            raise InputError(
                "The look-up table has no outputs of its simulations: compute it keeping them"
                " (is_keep_all_output=True)"
            )
        return LUT

    def interp_outputs(
        self,
        output: Output,
        *,
        axes_dict: dict[str, Data],
    ) -> dict:
        """Magnetic quantities of the slice being solved from the ones of the table, weighted (``comp_weights``).

        The slice of a machine without skew; a skewed one (``angle_rotor_shift``, ``angle_stator_shift`` set by
        ``Magnetics.run``) with ``MagLUTdq``: the table at shifted times and other dq currents.

        Parameters
        ----------
        output : Output
            Output of the simulation
        axes_dict : dict
            Axes of the simulation (``comp_axes``)

        Returns
        -------
        out_dict : dict
            Quantities of the slice for ``OutMag.store``: air gap flux density "B_{rad}", "B_{circ}", "B_{ax}" (Nt,
            Na) with ``is_comp_flux_airgap``, winding flux linkage "Phi_wind" by lamination (Nt, qs) with
            ``is_comp_flux_linkage``, torque "Tem" (Nt,) with ``type_torque="model"``, "Rag", "meshsolution" when the
            mesh solution is needed
        """
        LUT = self.get_LUT()
        Time, Angle = axes_dict["time"], axes_dict["angle"]

        # Weights of the simulations of the table for the slice, at each time step
        weights = self._comp_slice_weights(output, Time=Time)

        # Magnetic outputs of the simulations of nonzero weight
        outmags = {index: LUT.get_output(index).mag for index in weights}
        outmag_ref = next(iter(outmags.values()))
        if outmag_ref.axes_dict is None:
            raise ValueError(
                "The outputs of the look-up table have no axes (OutMag.axes_dict)"
            )
        _check_no_skew(outmag_ref.Slice)

        # Times of the table at the electrical angles of the simulation (the speeds may differ)
        ratio = _time_ratio(Time, outmag_ref.axes_dict["time"])

        # Shifts of the slice (skew with MagLUTdq): times of the table and angles of the air gap
        time_shift, angle_shift = self._get_slice_shift(Time)
        time = (Time.get_values(is_smallestperiod=True) + time_shift) * ratio
        angle = Angle.get_values(is_smallestperiod=True) - angle_shift

        # Air gap radius of the table (for the torque of the Maxwell stress tensor)
        out_dict: dict = {"Rag": outmag_ref.Rag}

        # Interpolate the air gap flux density, by component
        for component, key in (
            ("radial", "B_{rad}"),
            ("tangential", "B_{circ}"),
            ("axial", "B_{ax}"),
        ):
            if not self.is_comp_flux_airgap:
                break
            if outmag_ref.B is not None and component in outmag_ref.B.components:
                out_dict[key] = _weighted_sum(
                    [mag.B.components[component] for mag in outmags.values()],  # ty: ignore[unresolved-attribute]
                    list(weights.values()),
                    time=time,
                    angle=angle,
                    is_slice=True,
                    is_full_time=time_shift != 0,
                )

        # Interpolate the torque of the table (else computed from the flux density by OutMag.store)
        if self.type_torque == "model":
            out_dict["Tem"] = self._interp_torque(
                output, axes_dict=axes_dict, ratio=ratio
            )

        # Interpolate the winding flux linkage, by lamination
        if self.is_comp_flux_linkage and outmag_ref.Phi_wind_slice:
            out_dict["Phi_wind"] = {
                label: _weighted_sum(
                    [mag.Phi_wind_slice[label] for mag in outmags.values()],
                    list(weights.values()),
                    time=time,
                    is_slice=True,
                    is_full_time=time_shift != 0,
                )
                for label in outmag_ref.Phi_wind_slice
            }

        # Interpolate the mesh solution (asked, or needed by the loss models)
        if self._is_mesh_needed():
            if outmag_ref.meshsolution is None:
                raise InputError(
                    "The look-up table has no mesh solution: compute it with is_get_meshsolution=True"
                )
            out_dict["meshsolution"] = self._interp_meshsolution(
                output,
                outmag_ref.meshsolution,
                axes_dict=axes_dict,
                ratio=ratio,
                weights=weights,
            )
            # Axes of the elements and nodes of the mesh
            for key, axis in outmag_ref.axes_dict.items():
                if "indice" in key:
                    axes_dict[key] = axis.model_copy(deep=True)

        return out_dict

    def solve_slice(
        self,
        output: Output,
        axes_dict: dict[str, Data],
        Is_val: np.ndarray | None = None,
        Ir_val: np.ndarray | None = None,
    ) -> dict:
        """Magnetic quantities of a slice from the outputs of the look-up table (``interp_outputs``).

        Parameters
        ----------
        output : Output
            Output of the simulation
        axes_dict : dict
            Axes of the simulation (``comp_axes``); with the mesh solution and the time periodicity, the time axis
            is the one of the stator frame (as the outputs of ``Magnetics.run``)
        Is_val : ndarray or None
            Stator currents (not used: the table is weighted at the currents of the electrical output)
        Ir_val : ndarray or None
            Rotor currents (not used)

        Returns
        -------
        out_dict : dict
            Quantities of the slice for ``OutMag.store`` (``interp_outputs``)
        """
        # The torque of the Maxwell stress tensor needs the air gap flux density
        if self.type_torque == "MST" and not self.is_comp_flux_airgap:
            raise InputError(
                f'{type(self).__name__}: the torque of the Maxwell stress tensor (type_torque="MST") needs the air gap'
                ' flux density: is_comp_flux_airgap=True, or the torque of the table (type_torque="model")'
            )
        if self._is_mesh_needed() and self.is_periodicity_t and "time_S" in axes_dict:
            # Quantities of the air gap in the stator frame (Magnetics.run stores them on this axis)
            axes_dict["time"] = axes_dict["time_S"].model_copy(deep=True)

        # Interpolate the quantities of the table for the slice
        return self.interp_outputs(output, axes_dict=axes_dict)

    def _comp_mean_weights(self, output: Output, *, Time: Data) -> dict[int, float]:
        """Weights of the simulations of the table averaged over the time steps (``comp_weights``)."""
        return {
            index: float(np.mean(weight))
            for index, weight in self.comp_weights(output, Time=Time).items()
        }

    def _comp_slice_weights(
        self, output: Output, *, Time: Data
    ) -> dict[int, np.ndarray]:
        """Weights of the simulations of the table for the slice being solved (``comp_weights``): a slice without
        shift only (``MagLUTdq`` for a skew).
        """
        if self.angle_rotor_shift != self.angle_stator_shift:
            raise InputError(
                "A slice of a skewed machine is at other dq currents than the operating point: interpolate the table"
                " with MagLUTdq"
            )
        return self.comp_weights(output, Time=Time)

    def _get_slice_shift(self, Time: Data) -> tuple[float, float]:
        """Shifts of the times of the table [s] and of the angles of the air gap [rad] of the slice being solved:
        none (``MagLUTdq`` for a skew).
        """
        return 0.0, 0.0

    def _interp_meshsolution(
        self,
        output: Output,
        meshsolution: MeshSolution,
        *,
        axes_dict: dict[str, Data],
        ratio: float,
        weights: dict[int, np.ndarray],
    ) -> MeshSolution:
        """Mesh solution of the table weighted on the time axes of the simulation (stator frame: "_S", rotor
        frame: "_R": their weights computed on their axes); all the solutions of the table (the ``solution_list`` of
        the magnetic model which computed it).
        """
        LUT = self.get_LUT()

        # Copy of the mesh solution of the table, its fields replaced
        result = meshsolution.model_copy(deep=True)

        # Weights by frame of the time axis ("": the one of the slice)
        weights_frame = {"": weights}

        for key in list(result.solution_dict):
            # Frame of the solution: stator "_S", rotor "_R", or the time axis of the slice
            if key[-2:] in ("_S", "_R"):
                frame = key[-2:]
            else:
                frame = ""
            solution = result.solution_dict[key]
            if not isinstance(solution, (SolutionVector, SolutionData)):
                raise ValueError(
                    f"The solution {key} of the mesh of the look-up table is not a SolutionData or a SolutionVector:"
                    " it cannot be interpolated"
                )

            # Weights on the time axis of the frame (computed once by frame)
            Time = axes_dict.get("time" + frame, axes_dict["time"])
            if frame not in weights_frame:
                weights_frame[frame] = self.comp_weights(output, Time=Time)

            # Times of the table at the electrical angles of the simulation
            time = Time.get_values(is_smallestperiod=True) * ratio

            # Fields of the solution in the simulations of the table
            fields = []
            for index in weights_frame[frame]:
                mesh = LUT.get_output(index).mag.meshsolution
                if mesh is None or key not in mesh.solution_dict:
                    raise InputError(
                        f"The simulation {index} of the look-up table has no solution {key} of the mesh"
                    )
                fields.append(mesh.solution_dict[key].field)

            # Weighted sum of the fields
            solution.field = _weighted_field(
                fields, list(weights_frame[frame].values()), time=time, Time=Time
            )

        return result

    def _interp_torque(
        self, output: Output, *, axes_dict: dict[str, Data], ratio: float
    ) -> np.ndarray:
        """Torque of the simulations of the table weighted on the time axis of the torque of the simulation, for the
        slice being solved (Nt,).
        """
        LUT = self.get_LUT()

        # Weights of the simulations of the table on the time axis of the torque
        Time = axes_dict["time_Tem"]
        weights = self._comp_slice_weights(output, Time=Time)

        # Torque of each simulation of the table
        torques = []
        for index in weights:
            Tem_slice = LUT.get_output(index).mag.Tem_slice
            if Tem_slice is None:
                raise InputError(
                    f"The simulation {index} of the look-up table has no torque (OutMag.Tem_slice)"
                )
            torques.append(Tem_slice)

        # Times of the table at the electrical angles of the simulation, shifted for the slice
        time_shift = self._get_slice_shift(Time)[0]
        time = (Time.get_values(is_smallestperiod=True) + time_shift) * ratio

        # Weighted sum of the torques
        return _weighted_sum(torques, list(weights.values()), time=time, is_slice=True)

    def _is_mesh_needed(self) -> bool:
        """True if the mesh solution is interpolated: asked (``is_get_meshsolution``) or needed by the losses
        (``type_loss_interp="mesh"``).
        """
        return self.is_get_meshsolution or (
            bool(self.loss_dict) and self.type_loss_interp == "mesh"
        )


def _check_no_skew(Slice: SliceModel | None) -> None:
    """Error if the table was computed with a skew (the skew of the simulation is applied to a table without)."""
    if Slice is None:
        return

    # Rotor and stator shifts of the slices of the table
    shifts = [
        angle
        for angles in (Slice.angle_rotor, Slice.angle_stator)
        if angles is not None
        for angle in np.atleast_1d(angles)
    ]
    if np.any(np.abs(shifts) > 1e-12):
        raise InputError(
            "The look-up table was computed with a skew: compute it on the machine without skew (MagLUTdq applies the"
            " skew of the simulation)"
        )


def _interp_fourier(values: np.ndarray, position: np.ndarray, index: int) -> np.ndarray:
    """Values along an axis sampled uniformly on one period, at positions counted in samples: the real Fourier series
    of the samples (the term at half the sampling frequency as a cosine), equal to the samples at whole positions.
    """
    # Number of samples on the period
    N = values.shape[index]

    # Spectrum of the samples (positive orders), the axis put first
    spectrum = np.moveaxis(np.fft.rfft(values, axis=index), index, 0)
    orders = np.arange(spectrum.shape[0])

    # Factors of the real series: 1 for the mean value, 2 for the other orders (the negative ones)
    factors = np.full(orders.size, 2.0)
    factors[0] = 1
    if N % 2 == 0:
        # Term at half the sampling frequency: its cosine only (real part)
        factors[-1] = 1

    # Sum of the series at the positions
    phase = np.exp(2j * np.pi * np.outer(position, orders) / N) * factors / N
    result = np.real(np.tensordot(phase, spectrum, axes=(1, 0)))

    # The axis put back in its place
    return np.moveaxis(result, 0, index)


def _interp_periodic(
    values: np.ndarray,
    axis_values: np.ndarray,
    new_values: np.ndarray,
    index: int,
    *,
    is_fourier: bool = False,
) -> np.ndarray:
    """Values along an axis sampled uniformly on one period, interpolated at new values of the axis (taken modulo the
    period): linearly, or by the Fourier series of the samples with is_fourier (exact for a quantity without
    harmonics above half the sampling frequency); no interpolation at the values of the axis.
    """
    # Single value: the same at every new value
    N = axis_values.size
    if N == 1:
        return np.take(values, np.zeros(new_values.size, dtype=int), axis=index)

    # Check that the axis is uniform
    step = axis_values[1] - axis_values[0]
    if not np.allclose(np.diff(axis_values), step):
        raise ValueError(
            "The axis of the look-up table is not uniform: it cannot be interpolated periodically"
        )
    # Position of the new values counted in samples (rounded when close to a sample)
    position = (new_values - axis_values[0]) / step
    rounded = np.round(position)
    position = np.where(np.isclose(position, rounded, atol=1e-6), rounded, position)

    # Sample below each new value (modulo the period) and position between it and the next one
    i0 = np.floor(position).astype(int)
    fraction = position - i0
    i0 = np.mod(i0, N)

    if np.all(fraction == 0):
        # New values on the samples: no interpolation
        if i0.size == N and np.all(i0 == np.arange(N)):
            # Same axis
            return values
        return np.take(values, i0, axis=index)

    if is_fourier:
        # Fourier series of the samples
        return _interp_fourier(values, position, index)

    # Linear interpolation between the sample below and the next one (periodic)
    shape = [1] * values.ndim
    shape[index] = -1
    v0 = np.take(values, i0, axis=index)
    v1 = np.take(values, np.mod(i0 + 1, N), axis=index)
    return v0 + fraction.reshape(shape) * (v1 - v0)


def _interp_values(
    data: DataND,
    *,
    time: np.ndarray,
    angle: np.ndarray | None = None,
    is_slice: bool = False,
    is_full_time: bool = False,
) -> np.ndarray:
    """Values of a quantity of the table at times (and angles) of the table: its time and angle axes on one period,
    interpolated periodically; the other axes as stored (smallest period), but the slice axis "z" with is_slice (its
    first slice: the table has no skew).

    With is_full_time, the whole time axis (times out of the first period: the air gap flux density and the phase
    quantities repeat after a period of the time axis only turned or with the phases permuted).
    """
    # Axes to get: time and angle on one period (time whole with is_full_time), the others as stored
    names = [axis.name for axis in data.axes]
    args = list()
    for name in names:
        if name == "time" and is_full_time:
            args.append("time")
        elif name in ("time", "angle"):
            args.append(f"{name}[oneperiod]")
        else:
            args.append(f"{name}[smallestperiod]")

    # Values of the table on these axes
    result = data.get_along(*args, is_squeeze=False)
    values = np.asarray(result[data.symbol])

    # Interpolate periodically: the time by Fourier series, the angle linearly
    for index, name in enumerate(names):
        if name == "time":
            values = _interp_periodic(
                values, np.asarray(result["time"]), time, index, is_fourier=True
            )
        elif name == "angle" and angle is not None:
            values = _interp_periodic(values, np.asarray(result["angle"]), angle, index)

    # First slice only (the table has no skew)
    if is_slice and "z" in names:
        values = np.take(values, 0, axis=names.index("z"))

    return values


def _time_ratio(Time: Data, Time_LUT: Data) -> float:
    """Ratio of the times of the table to the times of the simulation at the same electrical angles (``angle_elec``
    normalization: the inverse ratio of the electrical frequencies).
    """
    # Electrical angle normalizations of the simulation and of the table
    norm = Time.normalizations.get("angle_elec")
    norm_LUT = Time_LUT.normalizations.get("angle_elec")
    if norm is None or norm_LUT is None:
        raise ValueError(
            "The time axes of the simulation and of the look-up table need the angle_elec normalization"
        )

    # Check that the rotors turn in the same direction from the same initial angle
    rotor = Time.normalizations.get("angle_rotor")
    rotor_LUT = Time_LUT.normalizations.get("angle_rotor")
    if rotor is not None and rotor_LUT is not None:
        if np.sign(rotor.slope) != np.sign(rotor_LUT.slope) or not np.isclose(  # ty: ignore[unresolved-attribute]
            rotor.offset,  # ty: ignore[unresolved-attribute]
            rotor_LUT.offset,  # ty: ignore[unresolved-attribute]
        ):
            raise ValueError(
                "The rotor of the simulation does not start or turn as the one of the look-up table"
                " (Input.rot_dir, Input.angle_rotor_initial)"
            )

    # Ratio of the electrical periods, negative if the currents turn the other way
    ratio = norm_LUT.ref / norm.ref
    if ratio <= 0:
        raise ValueError(
            "The currents of the simulation do not turn as the ones of the look-up table (Input.current_dir)"
        )
    return float(ratio)


def _weighted_field(
    fields: list, weights: list[np.ndarray], *, time: np.ndarray, Time: Data
):
    """Field of a mesh solution (DataND, or VectorField of DataND) weighted, on the time axis of the simulation."""
    if isinstance(fields[0], VectorField):
        # Vector field: each component weighted
        result = fields[0].model_copy(deep=True)
        result.components = {
            key: _weighted_field(
                [field.components[key] for field in fields],
                weights,
                time=time,
                Time=Time,
            )
            for key in fields[0].components
        }
        return result
    # Weighted sum of the values of the fields
    field: DataND = fields[0]
    values = _weighted_sum(fields, weights, time=time)

    # Time axis of the simulation, the other axes as stored (the values on their smallest period)
    axes = [
        (Time if axis.name == "time" else axis).model_copy(deep=True)
        for axis in field.axes
    ]
    return field.model_copy(update={"axes": axes, "values": values})


def _weighted_sum(
    data_list: list[DataND],
    weights: list[np.ndarray],
    *,
    time: np.ndarray,
    angle: np.ndarray | None = None,
    is_slice: bool = False,
    is_full_time: bool = False,
) -> np.ndarray:
    """Sum of quantities of the simulations of the table, each at the times (and angles) of the table, multiplied by
    their weights on the time steps (the mean weight for a quantity without time axis); one slice with is_slice, the
    whole time axis with is_full_time (``_interp_values``).
    """
    total = None
    for data, weight in zip(data_list, weights, strict=True):
        # Values of the simulation at the times (and angles) asked
        values = _interp_values(
            data, time=time, angle=angle, is_slice=is_slice, is_full_time=is_full_time
        )

        # Multiply by the weights: on each time step, or their mean without time axis
        names = [axis.name for axis in data.axes if not (is_slice and axis.name == "z")]
        if "time" in names:
            shape = [1] * values.ndim
            shape[names.index("time")] = -1
            term = weight.reshape(shape) * values
        else:
            term = float(np.mean(weight)) * values

        # Check that the simulations give the same size (same mesh)
        if total is not None and term.shape != total.shape:
            raise ValueError(
                f"The quantity {data.symbol} of the simulations of the look-up table differs in size: {term.shape}"
                f" and {total.shape} (meshes of different sizes: compute the table reusing the FEMM file)"
            )

        # Sum over the simulations
        if total is None:
            total = term
        else:
            total = total + term

    assert total is not None  # At least one simulation of the table
    return total
