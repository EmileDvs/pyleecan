from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from pydantic import Field

from pyleecan._core.logger_context import get_logger
from pyleecan._core.pyleecan_model import PyleecanModel
from pyleecan.loss.loss_model import LossModel
from pyleecan.loss.utils.models import comp_out_losses
from pyleecan.output.out_loss import LossName

if TYPE_CHECKING:
    from pyleecan.output.output import Output


class Loss(PyleecanModel):
    """Loss model of a simulation: loss models given by the user, computed after the ones of the physical models.

    The physical models compute their losses (``loss_dict`` of ``Electrical``, ``Magnetics``, ``Mechanics``); this
    model adds others, at its temperatures.

    Attributes
    ----------
    logger_name : str, default "Pyleecan.Loss"
        Name of the logger to use
    model_dict : {LossModel}, default {}
        Loss models by the name of their losses ("stator core", "stator joule"...: ``LossName``)
    Tsta : float, default 20
        Average stator temperature for Loss calculation [deg Celsius]
    Trot : float, default 20
        Average rotor temperature for Loss calculation [deg Celsius]
    """

    logger_name: str = "Pyleecan.Loss"
    model_dict: dict[LossName, LossModel] = Field(default_factory=dict)
    Tsta: float = 20
    Trot: float = 20

    _none_is_default: ClassVar[tuple[str, ...]] = ("model_dict",)
    """Fields whose None (files of v1) is their default"""

    def comp_all_losses(self, *, output: Output) -> None:
        """Compute the losses of the models of ``model_dict`` on the magnetic mesh solution.

        Stored by name in ``output.loss.loss_dict`` (``LossModel.comp_out_loss``, as the losses of the physical models).

        Parameters
        ----------
        output : Output
            Output of the simulation
        """
        comp_out_losses(
            self.model_dict,
            Tsta=self.Tsta,
            Trot=self.Trot,
            output=output,
            logger=get_logger(self),
        )

    def run(self, *, output: Output) -> None:
        """Run the Loss module: the losses of its models, after the ones of the physical models.

        Parameters
        ----------
        output : Output
            Output of the simulation
        """
        get_logger(self).info("Running Loss module")
        self.comp_all_losses(output=output)
