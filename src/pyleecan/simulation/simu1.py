from __future__ import annotations

from typing import TYPE_CHECKING

from pyleecan._core.logger_context import get_logger
from pyleecan.electrical.electrical import Electrical
from pyleecan.force.force import Force
from pyleecan.loss.loss import Loss
from pyleecan.magnetics.magnetics import Magnetics
from pyleecan.mechanics.mechanics import Mechanics
from pyleecan.simulation.simulation import Simulation

if TYPE_CHECKING:
    from pyleecan.output.output import Output


class Simu1(Simulation):
    """Five sequential weak coupling multi physics simulation.

    Attributes
    ----------
    elec : Electrical or None, default None
        Electrical module
    mag : Magnetics or None, default None
        Magnetic module
    mech : Mechanics or None, default None
        Mechanical model
    force : Force or None, default None
        Force moduale
    loss : Loss or None, default None
        Loss moduale
    """

    elec: Electrical | None = None
    mag: Magnetics | None = None
    mech: Mechanics | None = None
    force: Force | None = None
    loss: Loss | None = None

    def run_single(self, *, output: Output) -> None:
        """Run the simulation.

        Parameters
        ----------
        output : Output
            Output of the simulation

        """
        logger = get_logger(self)

        output.geo = self.machine.comp_output_geo()

        # Init the input of the first module
        self.input.gen_input(simu=self, output=output)

        # Run the modules
        if self.elec is not None:
            self.elec.run(output=output)
        if self.mag is not None:
            # The mesh solution of the magnetic model, also when the losses of the other models need it
            mag = self.mag
            if self._is_mesh_needed_by_losses() and not mag.is_get_meshsolution:
                mag = mag.model_copy(update={"is_get_meshsolution": True})
            mag.run(output=output)

        if self.force is not None:
            self.force.run(output=output)
        if self.mech is not None:
            self.mech.run(output=output)
        # if self.ac is not None:
        #     self.ac.run()

        # Calculate the losses of each model, on the mesh solution of the magnetic model
        for model in (self.elec, self.mag, self.mech):
            if model is not None:
                model.comp_losses(output=output)

        if self.loss is not None:
            # Calculate the losses of the loss model (models given by the user)
            self.loss.run(output=output)
        if output.loss.loss_dict:
            # Calculate the power balance from the losses of the models
            output.loss.comp_power(output=output)

        # Remove the mesh solution of the magnetic model unless asked
        if self.mag is not None and not self.mag.is_get_meshsolution:
            output.mag.meshsolution = None
        # if self.HT is not None:
        #     self.HT.run()

        # Running postprocessings
        if self.postproc_list:
            logger.info("Running simulation postprocessings...")
            for postproc in self.postproc_list:
                postproc.run(output)

    def _is_mesh_needed_by_losses(self) -> bool:
        """True if the losses of the electrical or mechanical model need the mesh solution of the magnetic model."""
        return any(
            model is not None and bool(model.loss_dict)
            for model in (self.elec, self.mech)
        )
