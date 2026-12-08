"""EEC_PMSM.comp_torque.

The average torque of a PMSM from its dq currents and flux linkages, its synchronous and reluctant parts, equal to the
power balance of the circuit (current or voltage driven).
"""

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.electrical import EEC_PMSM, ElecLUTdq
from pyleecan.simulation import InputCurrent, OPdq, Simu1
from tests.src_pyleecan.electrical.test_eec_pmsm_grid import LD, PHIM, linear_grid

N0 = 1000
"""Speed [rpm]"""


def power_balance_torque(out_dict, machine, N0):
    """Torque of the power balance: (qs (Ud Id + Uq Iq) - Pj) / Omega."""
    qs = machine.stator.winding.qs
    Pem = qs * (out_dict["Ud"] * out_dict["Id"] + out_dict["Uq"] * out_dict["Iq"])
    return (Pem - out_dict["Pj_losses"]) / (2 * np.pi * N0 / 60)


def test_current_driven():
    """ElecLUTdq at Id = -50 A, Iq = 150 A: qs p (Phid Iq - Phiq Id), the magnets' part and the saliency's."""
    machine = load_machine("Toyota_Prius")
    simu = Simu1(name="torque", machine=machine)
    simu.input = InputCurrent(
        OP=OPdq(N0=N0, Id_ref=-50, Iq_ref=150), Nt_tot=4, Na_tot=64
    )
    simu.elec = ElecLUTdq(LUT_enforced=linear_grid())
    simu.mag = None
    out = simu.run().elec
    eec = out.eec

    qs, p = 3, 4
    assert out.Tem_av == pytest.approx(qs * p * (eec.Phid * 150 - eec.Phiq * -50))
    assert out.Tem_av_sync == pytest.approx(qs * p * PHIM * 150)
    assert out.Tem_av_rel == pytest.approx(qs * p * (-50 * LD * 150 + 50 * eec.Phiq))
    assert out.Tem_av_sync + out.Tem_av_rel == pytest.approx(out.Tem_av)
    assert eec.comp_torque_sync_rel(machine=machine) == pytest.approx(
        (out.Tem_av_sync, out.Tem_av_rel)
    )

    # The power balance of the circuit gives the same torque
    out_dict = {
        "Id": -50,
        "Iq": 150,
        "Ud": out.OP.Ud_ref,
        "Uq": out.OP.Uq_ref,
        "Pj_losses": out.Pj_losses,
    }
    assert out.Tem_av == pytest.approx(power_balance_torque(out_dict, machine, N0))


def test_voltage_driven():
    """Voltages given: the flux linkages of the linear model at the currents solved, the torque of the balance."""
    machine = load_machine("Toyota_Prius")
    eec = EEC_PMSM(
        R1=0.05,
        Ld=LD,
        Lq=2e-3,
        Phid_mag=PHIM,
        Phiq_mag=0,
        OP=OPdq(N0=N0, felec=N0 * 4 / 60, Ud_ref=-60, Uq_ref=50),
    )
    out_dict = eec.solve()
    assert out_dict["Phid"] == pytest.approx(PHIM + LD * out_dict["Id"])
    assert out_dict["Phiq"] == pytest.approx(2e-3 * out_dict["Iq"])
    out_dict = eec.comp_joule_losses(out_dict, machine)
    out_dict = eec.comp_torque(out_dict, machine=machine)
    assert out_dict["Tem_av"] == pytest.approx(
        power_balance_torque(out_dict, machine, N0)
    )
    assert out_dict["Tem_av_sync"] + out_dict["Tem_av_rel"] == pytest.approx(
        out_dict["Tem_av"]
    )


def test_no_magnet_flux():
    """Without the flux of the magnets: the torque of the flux linkages, not split."""
    out_dict = EEC_PMSM(Phid=0.05, Phiq=0.2).comp_torque(
        {"Id": -50.0, "Iq": 150.0}, machine=load_machine("Toyota_Prius")
    )
    assert out_dict["Tem_av"] == pytest.approx(3 * 4 * (0.05 * 150 + 0.2 * 50))
    assert out_dict["Tem_av_sync"] is None and out_dict["Tem_av_rel"] is None
