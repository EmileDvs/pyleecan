"""Electrical: the loss models of the electrical model, its run without equivalent circuit."""

import pytest

from pyleecan import load_machine
from pyleecan.electrical import Electrical
from pyleecan.import_data.import_gen_pwm import ImportGenPWM
from pyleecan.loss import LossModelJoule
from pyleecan.machine import LamSlot
from pyleecan.simulation import InputCurrent, InputVoltage, OPdq, Simu1


def test_get_loss_models():
    """The Joule losses of the stator winding; none without winding."""
    machine = load_machine("Toyota_Prius")
    loss_dict = Electrical().get_loss_models(machine=machine, type_skin_effect=0)
    assert list(loss_dict) == ["stator joule"]
    assert isinstance(loss_dict["stator joule"], LossModelJoule)
    assert loss_dict["stator joule"].type_skin_effect == 0
    machine.stator = LamSlot(is_stator=True)  # A lamination without winding
    assert Electrical().get_loss_models(machine=machine) == {}


def test_run_without_eec():
    """Electrical model without equivalent circuit.

    Without equivalent circuit: the currents imposed, the circuit not solved (its parameters would need simulations not
    asked); with a PWM voltage, an error saying to give it.
    """
    simu = Simu1(name="no_eec", machine=load_machine("Toyota_Prius"))
    simu.input = InputCurrent(
        OP=OPdq(N0=1000, Id_ref=-50, Iq_ref=100), Nt_tot=8, Na_tot=64
    )
    simu.elec = Electrical()
    out = simu.run()
    assert out.elec.eec is None and out.elec.Tem_av is None
    assert out.elec.get_Is(output=out) is not None  # The currents of the input

    simu.input = InputVoltage(
        OP=OPdq(N0=1000, Ud_ref=100, Uq_ref=0),
        Nt_tot=8,
        Na_tot=64,
        PWM=ImportGenPWM(fmax=20000, fswi=5000, Vdc1=500, U0=100),
    )
    with pytest.raises(ValueError, match="needs the equivalent circuit"):
        simu.run()
