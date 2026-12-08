"""Core losses of the Bertotti model on a mesh solution of FEMM, against the Steinmetz model."""

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.loss import LossModelBertotti, LossModelSteinmetz
from pyleecan.magnetics import MagFEMM
from pyleecan.simulation import InputCurrent, OPdq, Simu1

CORE = {"k_hy": 0.02, "k_ed": 5e-5, "alpha_B": 1.8}
"""Coefficients common to both models [W/kg]"""


@pytest.fixture(scope="module")
def output():
    """Toyota Prius under load, 16 time steps, coarse mesh, with its mesh solution (FEMM)."""
    machine = load_machine("Toyota_Prius")
    simu = Simu1(name="test_loss_model_bertotti", machine=machine)
    simu.input = InputCurrent(
        OP=OPdq(N0=1000, Id_ref=-50, Iq_ref=100), Nt_tot=16, Na_tot=1024
    )
    simu.mag = MagFEMM(
        is_periodicity_a=True,
        is_periodicity_t=True,
        Kmesh_fineness=0.5,
        is_get_meshsolution=True,
    )
    return simu.run()


def total(model, output):
    """Core losses of a model on the output [W]."""
    _, loss_dict, _ = model.comp_loss(Tsta=20, Trot=20, output=output)
    return float(np.sum(loss_dict[model.group + " losses"]))


@pytest.mark.femm
@pytest.mark.parametrize("group", ["stator core", "rotor core"])
def test_bertotti_without_excess(output, group):
    """Without excess losses, the Bertotti model is the Steinmetz model of exponent 1 in frequency."""
    bertotti = LossModelBertotti(group=group, k_ex=0, **CORE)
    steinmetz = LossModelSteinmetz(group=group, alpha_f=1, **CORE)
    assert total(bertotti, output) > 0
    assert total(bertotti, output) == pytest.approx(total(steinmetz, output), rel=1e-9)


@pytest.mark.femm
def test_bertotti_excess(output):
    """The excess losses are proportional to their coefficient, and in the coefficients of the frequency powers."""
    losses = [
        total(LossModelBertotti(group="stator core", k_ex=k_ex, **CORE), output)
        for k_ex in (0, 1e-3, 2e-3)
    ]
    assert losses[1] > losses[0]
    assert losses[2] - losses[0] == pytest.approx(2 * (losses[1] - losses[0]))

    model = LossModelBertotti(group="stator core", k_ex=1e-3, **CORE)
    model.comp_loss(Tsta=20, Trot=20, output=output)
    assert sorted(model.coeff_dict) == ["1.0", "1.5", "2.0"]
