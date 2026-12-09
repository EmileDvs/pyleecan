"""MatMagnetics.get_BH: the B(H) curve given, or none for a linear material."""

import numpy as np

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
