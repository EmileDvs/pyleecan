"""MatMagnetics: the B(H) curve given, or none for a linear material; the demagnetization curve of a magnet."""

import numpy as np
import pytest

from pyleecan import load_material
from pyleecan._core.errors import FieldMissingError
from pyleecan.import_data.import_matrix_val import ImportMatrixVal
from pyleecan.material.mat_magnetics import MatMagnetics


def test_get_BH_default():
    """The default material has no B(H) curve: linear (the abstract ImportMatrix was read, an error)."""
    mag = MatMagnetics(mur_lin=2500)
    assert mag.get_BH() is None


def test_get_BH_given():
    """The B(H) curve given is returned."""
    BH = np.array([[0, 0], [100, 1.0], [1000, 1.5]])
    mag = MatMagnetics(BH_curve=ImportMatrixVal(value=BH))
    np.testing.assert_array_equal(mag.get_BH(), BH)


def test_get_Hcj_temperature():
    """The intrinsic coercivity of N42SH falls by 0.55 %/K: 1592 kA/m at 20 degC, 716.4 kA/m at 120 degC."""
    mag = load_material("N42SH").mag
    assert mag.get_Hcj() == pytest.approx(1592e3)
    assert mag.get_Hcj(T_op=120) == pytest.approx(716.4e3)
    assert mag.get_Hk(T_op=120) == pytest.approx(0.9 * 716.4e3)


def test_comp_polarization_knee():
    """The polarization is linear without field, at 90 % of its linear value at the knee, at half at -Hcj."""
    mag = load_material("N42UH").mag
    T_op = 100
    Br = mag.get_Brm(T_op=T_op)
    H = -np.array([0, mag.get_Hk(T_op=T_op), mag.get_Hcj(T_op=T_op)])
    J_lin = Br + (mag.mur_lin - 1) * 4e-7 * np.pi * H
    np.testing.assert_allclose(
        mag.comp_polarization(H, T_op=T_op) / J_lin, [1, 0.9, 0.5], atol=1e-9
    )


def test_comp_polarization_no_Hcj():
    """A magnet without intrinsic coercivity has no demagnetization curve: the error says what to give."""
    mag = MatMagnetics(Brm20=1.2, mur_lin=1.05)
    with pytest.raises(FieldMissingError, match="Hcj20"):
        mag.comp_polarization(-1e5)
