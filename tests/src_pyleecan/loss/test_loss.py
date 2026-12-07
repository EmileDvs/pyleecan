"""Loss: the loss models given by the user, computed after the ones of the physical models."""

import pytest

from pyleecan.errors import CheckTypeError
from pyleecan.loss import Loss
from pyleecan.magnetics import MagFEMM
from tests.src_pyleecan.magnetics.test_magnetics_losses import (
    FELEC,
    LossModelFixed,
    output,
)


def test_run():
    """The losses of its models at its temperatures, added to the ones of the physical models."""
    out = output({"stator core": LossModelFixed(group="stator core")})
    out.simu.mag.comp_losses(output=out)
    loss = Loss(
        model_dict={"rotor core": LossModelFixed(group="rotor core")}, Tsta=90, Trot=70
    )
    loss.run(output=out)
    assert list(out.loss.loss_dict) == ["stator core", "rotor core"]
    assert loss.model_dict["rotor core"].temperatures == (90, 70)
    assert out.loss.loss_dict["rotor core"].get_loss_scalar(FELEC) == pytest.approx(40)


def test_names():
    """Only the names of the losses (LossName) are accepted."""
    with pytest.raises(CheckTypeError, match="rotor magnets"):
        Loss(model_dict={"magnets": LossModelFixed()})
    with pytest.raises(CheckTypeError, match="stator joule"):
        MagFEMM(loss_dict={"joule": LossModelFixed()})
