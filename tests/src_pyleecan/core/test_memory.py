"""Memory size of the objects (getsizeof, size_of)."""

from sys import getsizeof

import numpy as np

from pyleecan._core.memory import size_of
from pyleecan.output.out_loss_model import OutLossModel
from pyleecan.output.output import Output
from pyleecan.simulation.simu1 import Simu1


def test_size():
    """With the fields and their items."""
    empty = OutLossModel(coeff_dict={})
    full = OutLossModel(loss_density=np.ones((100, 1000)), coeff_dict={})
    assert getsizeof(full) - getsizeof(empty) > 100 * 1000 * 8 - 200
    view = np.ones((100, 1000))[:, :500]
    assert size_of(view) >= view.nbytes
    out = Output(simu=Simu1())
    assert getsizeof(out) > getsizeof(out.simu) > 1000
