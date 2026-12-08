"""DataPattern."""

import numpy as np

from pyleecan.scidatatool.data_pattern import DataPattern
from pyleecan.scidatatool.data_time import DataTime


def test_pattern_without_rebuild_indices():
    """No indices: nothing to rebuild (the axis had two dimensions)."""
    axis = DataPattern(
        name="z", unit="m", values=np.array([0.0, 0.5]), unique_indices=[0, 1]
    )
    assert axis.get_values().tolist() == [0, 0.5]


def test_field_indices():
    """The indices of a request on a pattern axis are the ones of the whole axis.

    As its values, the pattern stored rebuilt: a step skew of two slices, z of the first slice twice, then of the second
    slice twice.
    """
    z = DataPattern(
        name="z",
        unit="m",
        values=np.array([0.0, -0.5]),
        values_whole=np.array([-0.5, 0.0, 0.0, 0.5]),
        unique_indices=[2, 0],
        rebuild_indices=[1, 1, 0, 0],
        is_step=True,
    )
    field = DataTime(
        name="B", unit="T", symbol="B", axes=[z], values=np.array([2.0, 1.0])
    )
    assert [field.get_along(f"z[{index}]")["B"].item() for index in range(4)] == [
        1,
        1,
        2,
        2,
    ]
    assert field.get_along("z")["B"].tolist() == [1, 1, 2, 2]
    assert field.get_along("z[pattern]")["B"].tolist() == [2, 1]
