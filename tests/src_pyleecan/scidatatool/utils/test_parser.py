"""read_input_strings: the axes asked as strings, a list of values read as numbers or evaluated."""

import numpy as np

from pyleecan.scidatatool.utils.parser import read_input_strings


def test_list_of_values():
    """A list of indices read as integers, of values as floats, an expression evaluated."""
    indices, values = read_input_strings(
        ["indice=[3, 1, 2]", "angle=[0.5, pi, 2*pi]"], None
    )
    np.testing.assert_array_equal(indices.input_data, [3, 1, 2])
    assert indices.input_data.dtype.kind == "i"
    np.testing.assert_allclose(values.input_data, [0.5, np.pi, 2 * np.pi])
