"""Loss curves of the materials and the fit of the core loss coefficients."""

import pytest

from pyleecan import load_machine
from pyleecan.errors import FieldMissingError
from pyleecan.loss import LossModelBertotti, LossModelSteinmetz
from pyleecan.loss.utils.fitting import get_loss_data
from pyleecan.material import Material


def test_material_without_loss_curves():
    """A material without loss curves names what is missing (it failed on the empty ImportMatrix)."""
    material = Material(name="no curves")
    with pytest.raises(FieldMissingError, match="'no curves' has no loss curves"):
        get_loss_data(material)
    with pytest.raises(FieldMissingError, match="no loss curves"):
        LossModelSteinmetz().comp_coeff(material)

    # The coefficients given: no fit, no curves needed
    model = LossModelBertotti(k_hy=0.01, k_ed=1e-5, k_ex=1e-4, alpha_B=2)
    assert model.comp_coeff(material)[0] == 0.01


@pytest.mark.parametrize(
    "name",
    [
        "Toyota_Prius",
        "Jaguar_I_Pace",
        "Tesla_model_3",
        "BMW_i3",
        "Stellantis_IPMSM_test",
    ],
)
def test_ev_machines_loss_curves(name):
    """The laminations of the traction machines of the library have loss curves: the Steinmetz fit runs."""
    machine = load_machine(name)
    for lamination in (machine.stator, machine.rotor):
        assert get_loss_data(lamination.mat_type).shape[0] == 3
        k_hy, k_ed, _alpha_f, _alpha_B = LossModelSteinmetz().comp_coeff(
            lamination.mat_type
        )
        assert k_hy > 0 and k_ed > 0
