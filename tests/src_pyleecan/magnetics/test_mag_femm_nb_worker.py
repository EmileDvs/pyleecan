"""MagFEMM.get_nb_worker: the workers given, else the logical cores (no FEMM needed)."""

import os

from pyleecan.magnetics.mag_femm import MagFEMM


def test_nb_worker():
    """None by default: the logical cores (FEMM gains from hyper-threading); a number given kept."""
    assert MagFEMM().nb_worker is None
    assert MagFEMM().get_nb_worker() == (os.cpu_count() or 1)
    assert MagFEMM(nb_worker=3).get_nb_worker() == 3
