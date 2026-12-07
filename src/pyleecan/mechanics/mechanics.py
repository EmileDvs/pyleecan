from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import Field

from pyleecan._core.logger_context import get_logger
from pyleecan._core.pyleecan_model import PyleecanModel
from pyleecan.loss.loss_model import LossModel
from pyleecan.loss.utils.models import comp_out_losses, get_loss_models_mech
from pyleecan.mechanics.stress import Stress
from pyleecan.output.out_loss import LossName

if TYPE_CHECKING:
    from pyleecan.output.output import Output


class Mechanics(PyleecanModel):
    """Mechanical model: its sub-models (stress, later the modal analysis, vibrations and noise) and its losses.

    Attributes
    ----------
    logger_name : str, default "Pyleecan.Mechanics"
        Name of the logger to use
    stress : Stress or None, default None
        Stress model (StressElmer...): deformations and stresses of the machine; None: not computed
    loss_dict : {LossModel}, default {}
        Loss models of the mechanical losses ("windage") by name, computed after the models of the simulation (``comp_losses``, in ``OutLoss.loss_dict``) on the mesh solution of the magnetic model
    """

    logger_name: str = "Pyleecan.Mechanics"
    stress: Stress | None = None
    loss_dict: dict[LossName, LossModel] = Field(default_factory=dict)

    def comp_losses(self, *, output: Output) -> None:
        """Compute the losses of ``loss_dict`` on the magnetic mesh solution (``LossModel.comp_out_loss``), stored in
        ``output.loss.loss_dict``; run by the simulation after its models.

        The temperatures: of the windings of the electrical model for the stator, of the magnets of the magnetic
        model for the rotor (20 degrees Celsius without them).

        Parameters
        ----------
        output : Output
            Output of the simulation
        """
        # No loss model
        if not self.loss_dict:
            return

        # Calculate the losses at the temperatures of the electrical and magnetic models
        elec, mag = output.simu.elec, output.simu.mag
        comp_out_losses(
            self.loss_dict,
            Tsta=elec.Tsta if elec is not None else 20,
            Trot=mag.T_mag if mag is not None else 20,
            output=output,
            logger=get_logger(self),
        )

    def get_loss_models(self) -> dict[LossName, LossModel]:
        """Loss models of the losses of the mechanical model: the windage losses of the air gap.

        For ``loss_dict`` (``pyleecan.loss.utils.models.get_loss_models_mech``); the bearing losses later.

        Returns
        -------
        loss_dict : dict
            Loss models by name of the losses ("windage")
        """
        return get_loss_models_mech(["airgap"])

    def run(self, *, output: Output) -> None:
        """Run the sub-models of the mechanical model.

        Parameters
        ----------
        output : Output
            Output of the simulation
        """
        if self.stress is not None:
            self.stress.run(output=output)
