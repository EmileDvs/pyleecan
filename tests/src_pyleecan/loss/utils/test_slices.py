"""Slices of the mesh solution in the loss models: weights of the mean along z, values of each slice."""

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.loss.utils.slices import (
    get_slice_axis,
    get_slice_request,
    get_slice_weights,
    iter_slices,
)
from pyleecan.machine import Skew
from pyleecan.magnetics import Magnetics
from pyleecan.scidatatool import Data1D, DataTime


def field(values, z=None):
    """Field on 3 elements, along z (the slices) if given."""
    axes = [Data1D(name="indice", values=np.arange(3))]
    if z is not None:
        axes.append(z)
    return DataTime(name="B", symbol="B", unit="T", axes=axes, values=values)


def test_weights_of_mean():
    """The mean along z of the field is the sum of the weights times the values of the slices asked.

    Slices of a step skew (a pattern, its slices of different shifts asked), slices of a continuous skew; one slice, no
    slice axis.
    """
    machine = load_machine("Toyota_Prius")
    for skew in (
        Skew(type_skew="linear", is_step=True, rate=1, Nstep=3),
        Skew(type_skew="linear", is_step=False, rate=1),
    ):
        machine.rotor.skew = skew
        z = Magnetics().get_slice_model(machine=machine).get_data()
        values = np.random.default_rng(0).random((3, len(z.values)))
        data = field(values, z)
        axis = get_slice_axis(data)
        result = data.get_along("indice", get_slice_request(axis))
        mean = data.get_along("indice", "z=mean")["B"]
        weights = get_slice_weights(axis)
        assert np.sum(weights) == pytest.approx(1)
        total = sum(weight * B["B"] for weight, B in iter_slices(result, ("B",), axis))
        np.testing.assert_allclose(total, mean)
    # No slice axis: the values as they are
    data = field(np.arange(3.0))
    assert get_slice_axis(data) is None
    result = data.get_along("indice", "z")
    assert [(w, B["B"].tolist()) for w, B in iter_slices(result, ("B",), None)] == [
        (1.0, [0.0, 1.0, 2.0])
    ]
