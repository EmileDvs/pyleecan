"""DataND.compare_along, compare_magnitude_along, compare_phase_along: fields of different samplings on common axes."""

import numpy as np
import pytest
from numpy.testing import assert_array_almost_equal

from pyleecan.scidatatool.data_linspace import DataLinspace
from pyleecan.scidatatool.data_time import DataTime


def make_field(number, symbol):
    """Two harmonics (3 Hz, 0.4 rad, 2 T; 5 Hz, 0.5 T) sampled on number points over 1 s."""
    Time = DataLinspace(
        name="time", unit="s", initial=0, final=1, number=number, include_endpoint=False
    )
    time = Time.get_values()
    values = 2 * np.cos(2 * np.pi * 3 * time + 0.4) + 0.5 * np.cos(2 * np.pi * 5 * time)
    return DataTime(name="field", symbol=symbol, unit="T", axes=[Time], values=values)


@pytest.fixture
def fields():
    """The same field on 40 and on 20 points."""
    return make_field(40, "A"), make_field(20, "B")


def test_compare_along(fields):
    """The time axes taken on their overlap; the field of 20 points interpolated on the 40 points."""
    fine, coarse = fields
    result = fine.compare_along("time", data_list=[coarse])
    assert_array_almost_equal(result["time"], np.arange(39) / 40)
    assert_array_almost_equal(result["A"], fine.values[:39])
    assert_array_almost_equal(result["B_0"][::2], coarse.values)


def test_compare_magnitude_phase_along(fields):
    """The spectra on the frequencies common to both (up to 10 Hz, half the coarse sampling): the same harmonics."""
    fine, coarse = fields
    magnitude = fine.compare_magnitude_along("freqs", data_list=[coarse])
    expected = np.zeros(11)
    expected[[3, 5]] = [2, 0.5]
    assert_array_almost_equal(magnitude["freqs"], np.arange(11))
    assert_array_almost_equal(magnitude["A"], expected)
    assert_array_almost_equal(magnitude["B_0"], expected)

    phase = fine.compare_phase_along("freqs", data_list=[coarse])
    assert phase["A"][3] == pytest.approx(0.4) and phase["B_0"][3] == pytest.approx(0.4)
    assert phase["A"][5] == pytest.approx(0) and phase["B_0"][5] == pytest.approx(0)


def test_compare_alone(fields):
    """Without data_list: the values of the field alone, as its getter."""
    fine, _ = fields
    result = fine.compare_magnitude_along("freqs")
    assert set(result) == {"freqs", "A", "axes_list", "axes_dict_other"}
    assert_array_almost_equal(result["A"], fine.get_magnitude_along("freqs")["A"])
