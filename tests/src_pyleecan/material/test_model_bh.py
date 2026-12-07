"""Fit of a B(H) model on a curve and its extrapolation (ModelBH.fit_model), with the Langevin model."""

import numpy as np
import pytest

from pyleecan.material.model_bh_langevin import ModelBH_Langevin

H = np.array([50, 100, 200, 400, 800, 1600, 3200, 6400])
"""Magnetic field of the curve [A/m] (not 0: the Langevin function divides by H)"""

BH = np.column_stack((H, ModelBH_Langevin().BH_func(H, 1.8, 300)))
"""Curve of a Langevin model (Bs 1.8 T, a 300 A/m)"""


def test_fit_model_to_bmax():
    """Extrapolated by steps of 1 % of the last H until B reaches Bmax (the last H was repeated, the steps
    larger).
    """
    model = ModelBH_Langevin(Bmax=1.75, Hmax=None)
    new_BH = model.fit_model(BH)
    assert model.param1 == pytest.approx(1.8, rel=1e-4)
    assert model.param2 == pytest.approx(300, rel=1e-4)
    assert new_BH[-1, 1] >= 1.75 > new_BH[-2, 1]
    np.testing.assert_allclose(new_BH[: len(H), 0], H)
    np.testing.assert_allclose(np.diff(new_BH[len(H) - 1 :, 0]), 64, rtol=1e-9)


def test_fit_model_to_hmax():
    """Extrapolated up to Hmax by steps of 1 % of the last H; without Bmax nor Hmax, the curve smoothed."""
    model = ModelBH_Langevin(Bmax=None, Hmax=9600)
    new_BH = model.fit_model(BH)
    assert new_BH[-1, 0] == 9600
    assert len(new_BH) == len(H) + 50
    np.testing.assert_allclose(np.diff(new_BH[len(H) - 1 :, 0]), 64, rtol=1e-9)
    model = ModelBH_Langevin(Bmax=None, Hmax=None)
    np.testing.assert_allclose(model.fit_model(BH), BH, atol=1e-6)
