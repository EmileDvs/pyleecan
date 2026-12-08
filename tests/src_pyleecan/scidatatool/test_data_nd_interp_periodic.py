"""DataND.get_along at values of a time or angle axis (axis_data).

In SI or in a normalization, taken modulo the period of the whole axis (no extrapolation), interpolated linearly or by
the Fourier series of the samples.
"""

import numpy as np
import pytest

from pyleecan.scidatatool.data_1d import Data1D
from pyleecan.scidatatool.data_linspace import DataLinspace
from pyleecan.scidatatool.data_time import DataTime
from pyleecan.scidatatool.norm_ref import NormRef

FELEC = 50.0
"""Electrical frequency [Hz]"""
ANGLES = np.array([0.1, 1.0, 2 * np.pi - 0.1, 2 * np.pi + 0.3, 7.5, -0.4, 20.0])
"""Electrical angles asked, out of the first period too [rad]"""


def field(*, per=1, current_dir=1, order=1):
    """cos(order * electrical angle) on one electrical period of 12 samples, stored on 1/per of it."""
    N = 12 // per
    Time = DataLinspace(
        name="time",
        unit="s",
        initial=0,
        final=1 / FELEC / per,
        number=N,
        include_endpoint=False,
        symmetries={"period": per} if per > 1 else {},
        normalizations={"angle_elec": NormRef(ref=current_dir / (2 * np.pi * FELEC))},
    )
    angle = Time.get_values(is_smallestperiod=True) * 2 * np.pi * FELEC * current_dir
    return DataTime(
        name="f", symbol="f", unit="", axes=[Time], values=np.cos(order * angle)
    )


@pytest.mark.parametrize("per", [1, 3])
@pytest.mark.parametrize("current_dir", [1, -1])
def test_fourier_normalization(per, current_dir):
    """Electrical angles anywhere, by the Fourier series of the samples.

    Electrical angles anywhere: the Fourier series of the samples, exact for a harmonic below half the sampling
    frequency (with the time symmetry, the currents turning either way).
    """
    order = per  # A harmonic with the period of the symmetry
    result = field(per=per, current_dir=current_dir, order=order).get_along(
        "time->angle_elec=axis_data",
        axis_data={"time": ANGLES},
        interp_method="fourier",
    )
    np.testing.assert_allclose(result["f"], np.cos(order * ANGLES), atol=1e-12)
    np.testing.assert_allclose(result["time"], ANGLES)


def test_linear_wraps():
    """Linear interpolation, the values out of the samples taken modulo the period.

    After the last sample comes the first one (not an extrapolation), the same value one period later.
    """
    data = field()
    step = 2 * np.pi / 12
    last = 11 * step
    result = data.get_along(
        "time->angle_elec=axis_data",
        axis_data={
            "time": np.array([last + step / 2, 0.3, 0.3 + 2 * np.pi, 0.3 - 4 * np.pi])
        },
    )["f"]
    assert result[0] == pytest.approx(
        (np.cos(last) + 1) / 2
    )  # Between the last sample and the first one
    assert result[1] == pytest.approx(result[2]) and result[1] == pytest.approx(
        result[3]
    )

    # The same in SI: the times of the angles
    times = np.array([last + step / 2, 0.3]) / (2 * np.pi * FELEC)
    np.testing.assert_allclose(
        data.get_along("time=axis_data", axis_data={"time": times})["f"], result[:2]
    )


def test_angle_axis():
    """An angle axis is periodic too: the angles of the next turn give the values of the first one."""
    Angle = Data1D(
        name="angle", unit="rad", values=np.linspace(0, 2 * np.pi, 16, endpoint=False)
    )
    data = DataTime(
        name="g", symbol="g", unit="", axes=[Angle], values=np.sin(2 * Angle.values)
    )
    angles = np.array([0.2, 3.0, 6.1])
    first = data.get_along(
        "angle=axis_data", axis_data={"angle": angles}, interp_method="fourier"
    )["g"]
    np.testing.assert_allclose(first, np.sin(2 * angles), atol=1e-12)
    next_turn = data.get_along(
        "angle=axis_data", axis_data={"angle": angles + 2 * np.pi}
    )["g"]
    linear = data.get_along("angle=axis_data", axis_data={"angle": angles})["g"]
    np.testing.assert_allclose(next_turn, linear)


def test_other_axis_not_periodic():
    """An axis other than time and angle: interpolated as before (the values in its range)."""
    X = Data1D(
        name="x",
        unit="m",
        values=np.linspace(0, 1, 5),
        normalizations={"mm": NormRef(ref=1e-3)},
    )
    data = DataTime(name="h", symbol="h", unit="", axes=[X], values=2 * X.values)
    result = data.get_along(
        "x->mm=axis_data", axis_data={"x": np.array([100.0, 650.0])}
    )
    np.testing.assert_allclose(result["h"], [0.2, 1.3])
    assert not result["axes_list"][0].is_periodic
