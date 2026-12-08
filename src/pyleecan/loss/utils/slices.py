"""Slices of the mesh solution in the loss models: the losses of each slice, averaged along z.

The loss density is not linear in the flux density: the losses of a skewed machine are the mean along z of the losses
of its slices (``"z=mean"`` of the losses), not the losses of the flux density averaged along z.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING

import numpy as np

from pyleecan.scidatatool.data_1d import Data1D
from pyleecan.scidatatool.data_pattern import DataPattern
from pyleecan.scidatatool.data_time import DataTime
from pyleecan.scidatatool.vector_field import VectorField

if TYPE_CHECKING:
    from pyleecan.scidatatool.data import Data
    from pyleecan.scidatatool.data_nd import DataND


def get_slice_axis(field: DataND | VectorField) -> Data | None:
    """Slice axis ("z") of a field of a mesh solution, None without one.

    Parameters
    ----------
    field : DataND or VectorField
        Field of a solution of the mesh

    Returns
    -------
    axis : Data or None
        Slice axis of the field
    """
    # Axes of the field, of its first component for a vector field
    if isinstance(field, VectorField):
        axes = next(iter(field.components.values())).axes
    else:
        axes = field.axes
    return next((axis for axis in axes if axis.name == "z"), None)


def get_slice_request(axis: Data | None) -> str:
    """Slice axis asked to ``get_along``.

    The slices of different shifts of a pattern ("z[pattern]"), else every slice ("z", ignored without slice axis).

    Parameters
    ----------
    axis : Data or None
        Slice axis of the field (``get_slice_axis``)

    Returns
    -------
    request : str
        Slice axis asked, last of the axes of ``get_along``
    """
    return "z[pattern]" if isinstance(axis, DataPattern) else "z"


def get_slice_weights(axis: Data | None) -> np.ndarray:
    """Weights of the slices asked (``get_slice_request``) in the mean along z of the field.

    ``"z=mean"``: the mean of values v along z is the sum of the weights times v.

    Parameters
    ----------
    axis : Data or None
        Slice axis of the field (``get_slice_axis``), None without one

    Returns
    -------
    weights : ndarray
        Weight of each slice asked, summing to 1; [1] without slice axis
    """
    # No slice axis: a single slice
    if axis is None:
        return np.ones(1)

    # Number of slices asked: the slices of different shifts of a pattern
    if isinstance(axis, DataPattern):
        N = len(axis.values)
    else:
        N = len(axis.get_values())
    if N == 1:
        return np.ones(1)

    # Mean along z of a value of 1 on one slice only, for each slice
    data = DataTime(
        name="slice",
        symbol="w",
        unit="",
        axes=[Data1D(name="slice", values=np.arange(N)), axis],
        values=np.eye(N),
    )
    return np.asarray(data.get_along("slice", "z=mean")["w"])


def iter_slices(
    result: dict, keys: tuple[str, ...], axis: Data | None
) -> Iterator[tuple[float, dict[str, np.ndarray]]]:
    """Values and weight of each slice of a result of ``get_along``.

    Asked with the slice axis last (``get_slice_request``); the weight of the slice in the mean along z
    (``get_slice_weights``).

    Parameters
    ----------
    result : dict
        Result of ``get_along`` (or ``get_xyz_along``)
    keys : tuple
        Keys of the values in result
    axis : Data or None
        Slice axis of the field (``get_slice_axis``), None without one

    Yields
    ------
    weight : float
        Weight of the slice in the mean along z
    values : dict
        Values of the slice by key, without the slice axis
    """
    weights = get_slice_weights(axis)

    # Slice axis kept in the values (last axis), unless squeezed
    is_axis = axis is not None and np.size(result.get("z", ())) > 1

    for index, weight in enumerate(weights):
        if is_axis:
            values = {key: np.asarray(result[key])[..., index] for key in keys}
        else:
            values = {key: np.asarray(result[key]) for key in keys}
        yield float(weight), values
