"""VarSimu: the default data keepers of a multi-simulation, the log of its steps."""

import logging

from pyleecan import load_machine
from pyleecan.electrical import Electrical
from pyleecan.loss import LossModelJoule, LossModelSteinmetz, LossModelWindagePyrhonen
from pyleecan.magnetics import MagFEMM
from pyleecan.mechanics import Mechanics
from pyleecan.simulation import (
    InputCurrent,
    OPdq,
    ParamExplorerSet,
    Simu1,
    VarLoadCurrent,
)


def simulation(**models):
    """Simulation of the Toyota Prius with the models given."""
    return Simu1(
        name="keepers",
        machine=load_machine("Toyota_Prius"),
        input=InputCurrent(OP=OPdq(N0=1000, Id_ref=-50, Iq_ref=100)),
        **models,
    )


def test_loss_datakeepers():
    """The loss models of the physical models give the keepers of the losses by name, the powers and efficiency."""
    simu = simulation(
        elec=Electrical(
            loss_dict={"stator joule": LossModelJoule(group="stator winding")}
        ),
        mag=MagFEMM(loss_dict={"stator core": LossModelSteinmetz(group="stator core")}),
        mech=Mechanics(loss_dict={"windage": LossModelWindagePyrhonen(group="airgap")}),
    )
    var_simu = VarLoadCurrent()
    var_simu.gen_datakeeper_list(simu)
    symbols = [keeper.symbol for keeper in var_simu.datakeeper_list]
    for symbol in (
        "P_{in}",
        "P_{out}",
        r"\eta",
        "L_{tot}",
        "L_{joule}",
        "L_{sta}",
        "L_{windage}",
        "Tmech_{av}",
    ):
        assert symbol in symbols, symbol
    assert "L_{mag}" not in symbols  # No magnet loss model


def test_no_loss_datakeepers():
    """Without loss model, no keeper of the losses."""
    var_simu = VarLoadCurrent()
    var_simu.gen_datakeeper_list(simulation(mag=MagFEMM()))
    assert "P_{in}" not in [keeper.symbol for keeper in var_simu.datakeeper_list]


def test_log_step_labels(caplog):
    """A variant of a use case is logged by its label, not by its changes (whole machines)."""
    machines = [load_machine("Toyota_Prius"), load_machine("BMW_i3")]
    explorer = ParamExplorerSet(
        name="machine",
        symbol="machine",
        value=[[{"machine": machine}] for machine in machines],
        value_labels=["Toyota_Prius", "BMW_i3"],
    )
    logger = logging.getLogger("test_log_step_labels")
    with caplog.at_level(logging.INFO, logger="test_log_step_labels"):
        VarLoadCurrent.log_step_simu(1, 2, [explorer], logger, layer=1)
    assert caplog.messages == ["Running simulation 2/2 with machine=BMW_i3"]

    # Without labels: the values themselves
    caplog.clear()
    explorer = ParamExplorerSet(name="Kmesh", symbol="Kmesh", value=[0.5, 2.0])
    with caplog.at_level(logging.INFO, logger="test_log_step_labels"):
        VarLoadCurrent.log_step_simu(0, 2, [explorer], logger, layer=1)
    assert caplog.messages == ["Running simulation 1/2 with Kmesh=0.5"]
