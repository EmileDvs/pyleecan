from __future__ import annotations

from importlib import import_module
from typing import TYPE_CHECKING, Any, Literal

import numpy as np

from pyleecan._core.errors import AxisError
from pyleecan._core.pyleecan_model import NDArray, PyleecanModel
from pyleecan.scidatatool.data_pattern import DataPattern
from pyleecan.scidatatool.utils.symmetries import rebuild_symmetries_axis

if TYPE_CHECKING:
    from pyleecan.scidatatool.data import Data


class RequestedAxis(PyleecanModel):
    """Class to handle requested axes during get_along methods.

    Attributes
    ----------
    name : str, default ""
        Name requested in get_along command
    corr_name : str, default ""
        Corresponding axis if a transform is required
    unit : str, default ""
        Unit requested in get_along command
    corr_unit : str, default ""
        Corresponding unit if a transform is required
    extension : str, default ""
        Extension of the requested axis (single or interval)
    values : ndarray or None, default None
        Values of the axis
    indices : list or None, default None
        Indices of the axis
    input_data : ndarray or None, default None
        Input data to interpolate on
    operation : str or None, default None
        Operation to perform on the axis (coordinate change, etc)
    index : int or None, default None
        Index of the axis in the axes list
    transform : str or None, default None
        Transform to perform on the axis (fft, ifft)
    is_pattern : bool, default False
        To indicate if the axis is a DataPattern
    rebuild_indices : ndarray or None, default None
        Indices to rebuild pattern
    is_step : bool, default False
        To indicate if the pattern axis is step (for interpolation)
    noct : int or None, default None
        To store 1/nth octave band
    corr_values : ndarray or None, default None
        To store original axis values (useful in case of non uniform fft)
    is_components : bool, default False
        To indicate if the values are strings
    is_periodic : bool, default False
        True when the values asked (axis_data) are taken modulo the length of the whole axis (time and angle axes)
    interp_method : {'linear', 'fourier'}, default "linear"
        Interpolation at the values asked: linear, or by the Fourier series of the samples (periodic axes)
    """

    name: str = ""
    corr_name: str = ""
    unit: str = ""
    corr_unit: str = ""
    extension: str = ""
    values: NDArray | None = None
    indices: list[Any] | None = None
    input_data: NDArray | None = None
    operation: str | None = None
    index: int | None = None
    transform: str | None = None
    is_pattern: bool = False
    rebuild_indices: NDArray | None = None
    is_step: bool = False
    noct: int | None = None
    corr_values: NDArray | None = None
    is_components: bool = False
    is_periodic: bool = False
    interp_method: Literal["linear", "fourier"] = "linear"

    def get_axis(
        self,
        axis: Data,
        is_real: bool,
        *,
        operation_list: list[str] | None = None,
    ) -> None:
        """Computes the vector 'axis' in the unit required, using conversions and symmetries if needed.

        Parameters
        ----------
        axis: Axis
            an Axis object
        is_real : bool
            True if the signal is real (positive frequencies only)
        operation_list : list of str
            Operations which can be asked on an axis
        """

        if operation_list is None:
            operation_list = [
                "max",
                "min",
                "sum",
                "rss",
                "mean",
                "rms",
                "integrate",
                "integrate_local",
                "derivate",
                "antiderivate",
            ]
        if self.operation is not None:
            module = import_module("pyleecan.scidatatool.utils.conversions")
            getattr(module, self.operation)  # Conversion function
        if isinstance(axis, DataPattern):
            self.is_pattern = True
            self.rebuild_indices = (
                None
                if axis.rebuild_indices is None
                else np.asarray(axis.rebuild_indices)
            )
            self.is_step = axis.is_step
        is_components = getattr(axis, "is_components", False)
        if (
            is_components
            and getattr(axis, "is_overlay", False)
            and self.extension == "whole"
        ):  # To overlay curves in plots
            self.extension = "list"
            self.indices = [":"]
        if is_components:
            values = axis.get_values(unit=self.unit)
            if self.indices is not None:
                if self.indices[0] == ":":
                    self.values = values
                    self.indices = list(range(len(values)))
                elif isinstance(self.indices[0], str):  # N largest
                    self.extension = "list"
                    N = int(self.indices[0])
                    # Sort values
                    if hasattr(axis, "sort_indices") and axis.sort_indices is not None:
                        self.indices = axis.sort_indices[:N]
                        self.values = values[self.indices]
                    else:
                        self.indices = np.argsort(values)[::-1][:N].tolist()
                        self.values = values[self.indices]
                else:
                    self.values = values[self.indices]
                    self.extension = "list"
            elif self.extension not in operation_list and self.extension != "list":
                self.values = values
                self.extension = "whole"
            else:
                self.values = values

        else:
            if self.extension == "pattern":
                if not self.is_pattern:
                    raise AxisError(
                        "[pattern] cannot be called with non DataPattern axis"
                    )
                else:
                    is_smallestperiod = True
                    is_oneperiod = False
                    is_antiperiod = False
                    self.extension = "smallestperiod"
            elif self.extension == "smallestperiod":
                # if isinstance(axis, DataPattern):
                #     raise AxisError(
                #         "[smallestperiod] cannot be called with DataPattern axis"
                #     )
                # else:
                is_smallestperiod = True
                is_oneperiod = False
                is_antiperiod = False
            elif self.extension == "antiperiod":
                if isinstance(axis, DataPattern):
                    raise AxisError(
                        "[antiperiod] cannot be called with DataPattern axis"
                    )
                else:
                    is_smallestperiod = False
                    is_oneperiod = False
                    is_antiperiod = True
            elif self.extension == "oneperiod" or self.transform == "fft":
                if isinstance(axis, DataPattern):
                    raise AxisError(
                        "[oneperiod] cannot be called with DataPattern axis"
                    )
                else:
                    is_smallestperiod = False
                    is_oneperiod = True
                    is_antiperiod = False
            elif self.extension in operation_list:
                # Remove periodicities in case of DataPattern otherwise operations can be applied on periodic signals
                is_smallestperiod = not self.is_pattern
                is_oneperiod = False
                is_antiperiod = False
            # Ignore symmetries if fft axis
            elif self.name == "freqs" or self.name == "wavenumber":
                is_smallestperiod = True
                is_oneperiod = False
                is_antiperiod = False
            elif self._is_periodic_request(axis, is_real):
                # Values asked on a periodic axis: the whole axis, the values taken modulo its length (the period of
                # the field; the symmetries of a time axis may hold only with a rotation of the angle)
                is_smallestperiod = False
                is_oneperiod = False
                is_antiperiod = False
                self.extension = "whole"
                self.is_periodic = True
            else:
                if self.input_data is not None and not self.is_step:
                    # Check if symmetries need to be reconstructed to match input_data
                    axis_values = axis.get_values(
                        is_smallestperiod=True,
                        operation=self.operation,
                        is_real=is_real,
                        unit=self.unit,
                        corr_unit=self.corr_unit,
                    )
                    if min(self.input_data) >= min(axis_values) and max(
                        self.input_data
                    ) <= max(axis_values):
                        is_smallestperiod = True
                        is_oneperiod = False
                        is_antiperiod = False
                    else:
                        axis_values = axis.get_values(
                            is_oneperiod=True,
                            operation=self.operation,
                            is_real=is_real,
                            unit=self.unit,
                            corr_unit=self.corr_unit,
                        )
                        if min(self.input_data) >= min(axis_values) and max(
                            self.input_data
                        ) <= max(axis_values):
                            is_smallestperiod = False
                            is_oneperiod = True
                            is_antiperiod = False
                            self.extension = "oneperiod"
                        else:
                            is_smallestperiod = False
                            is_oneperiod = False
                            is_antiperiod = False
                            if not self.is_pattern:
                                self.extension = "interval"
                elif self.transform == "ifft":  # Ignore symmetries in ifft case
                    is_smallestperiod = True
                    is_oneperiod = False
                    is_antiperiod = False
                else:
                    is_smallestperiod = False
                    is_oneperiod = False
                    is_antiperiod = False
            # Get original values of the axis including unit and normalizations
            # Store before normalization/operation
            if (
                self.unit != self.corr_unit
                and self.unit != "SI"
                or self.operation is not None
            ):
                self.corr_values = np.array(
                    axis.get_values(
                        is_oneperiod=is_oneperiod,
                        is_antiperiod=is_antiperiod,
                        is_smallestperiod=is_smallestperiod,
                    )
                )
            # Prepare unit
            # if self.corr_unit is None:
            #     self.corr_unit = self.unit
            values = axis.get_values(
                is_oneperiod=is_oneperiod,
                is_antiperiod=is_antiperiod,
                is_smallestperiod=is_smallestperiod,
                unit=self.unit,
                operation=self.operation,
                is_real=is_real,
                corr_unit=self.corr_unit,
            )

            # Rebuild symmetries in fft case
            if self.transform == "fft":
                if "period" in axis.symmetries:
                    if axis.name != "time":
                        values = values * axis.symmetries["period"]
                elif "antiperiod" in axis.symmetries:
                    if axis.name != "time":
                        values = values * axis.symmetries["antiperiod"] / 2
            # Rebuild symmetries in ifft case
            if self.transform == "ifft":
                if self.extension not in [
                    "smallestperiod",
                    "oneperiod",
                    "antiperiod",
                    "max",
                    "min",
                    "sum",
                    "mean",
                    "rms",
                    "rss",
                    "integrate",
                    "integrate_local",
                    "derivate",
                    "antiderivate",
                    "axis_data",
                ]:
                    values = rebuild_symmetries_axis(values, axis.symmetries)
            # Interpolate axis with input data
            if self.input_data is None:
                self.values = values
            else:
                if (
                    len(self.input_data) == 2
                    and self.extension != "axis_data"
                    and not self.is_periodic
                ):
                    indices = [
                        i
                        for i, x in enumerate(values)
                        if x >= self.input_data[0] and x <= self.input_data[-1]
                    ]
                    if self.indices is None:
                        self.indices = indices
                    else:
                        indices_new = []
                        for i in self.indices:
                            if i in indices:
                                indices_new.append(i)
                        self.indices = indices_new
                    self.input_data = None
                else:
                    self.values = values
            if self.indices is not None:
                if isinstance(self.indices[0], str):  # N largest
                    N = int(self.indices[0])
                    # Sort values
                    if hasattr(axis, "sort_indices") and axis.sort_indices is not None:
                        self.indices = axis.sort_indices[:N]
                    else:
                        self.indices = np.argsort(values)[::-1][:N].tolist()
                self.values = values[self.indices]
                if self.extension in operation_list:
                    self.indices = None

    def _is_periodic_request(self, axis, is_real: bool) -> bool:
        """True when values are asked (axis_data) on a periodic axis.

        Time or angle, sampled uniformly in the unit asked (a normalization included), its whole axis one period as in
        their Fourier transforms (N samples, the next period starting one step after the last one).
        """
        if (
            self.extension != "axis_data"
            or self.input_data is None
            or self.name not in PERIODIC_AXES
            or self.is_pattern
            or self.transform is not None
            or self.operation is not None
        ):
            return False

        # Uniform sampling of the whole axis
        values = np.asarray(
            axis.get_values(is_real=is_real, unit=self.unit, corr_unit=self.corr_unit),
            dtype=float,
        )
        if values.size < 2:
            return False
        step = values[1] - values[0]
        return step != 0 and bool(np.allclose(np.diff(values), step, rtol=1e-6))


PERIODIC_AXES = ("time", "angle")
"""Axes whose values asked (axis_data) are taken modulo their period"""
