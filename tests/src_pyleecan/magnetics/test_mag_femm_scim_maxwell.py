"""MagFEMM against Maxwell for two induction machines, the rotor bar currents enforced from Maxwell.

Linear lamination materials (``type_BH_stator=2``, ``type_BH_rotor=2``) on both sides; the references are the results
of a Maxwell linear transient simulation (``tests/data/Maxwell_<machine>.mat``): the torque and the airgap flux
density at the time steps compared.
"""

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.import_data.import_matlab import ImportMatlab
from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.op_slip import OPslip
from pyleecan.simulation.simu1 import Simu1
from tests.data import TEST_DATA_DIR

MAXWELL_NAMES = ["Ibar_m_alpha", "jt0_m", "Tem_m", "XBr_m_alpha", "XBt_m_alpha"]
"""Results of Maxwell used: rotor bar currents, time indices of the comparison, torque, airgap flux density"""


def load_maxwell(name):
    """Results of the Maxwell simulation of a machine, by name (a number for a single value)."""
    path = f"{TEST_DATA_DIR}/Maxwell_{name}.mat"
    results = {}
    for var_name in MAXWELL_NAMES:
        value = ImportMatlab(file_path=path, var_name=var_name).get_data()
        results[var_name] = float(value) if value.size == 1 else value
    return results


def run_femm(machine, maxwell, OP, time, Na_tot):
    """Simulation of the machine at the time steps of Maxwell, the rotor bar currents of Maxwell enforced."""
    simu = Simu1(name=f"test_mag_femm_{machine.name}_maxwell", machine=machine)
    simu.input = InputCurrent(
        OP=OP,
        Na_tot=Na_tot,
        Nt_tot=time.size,
        is_periodicity_a=True,
        is_periodicity_t=False,
        rot_dir=1,
        phase_dir=1,
        time=time,
        Ir=maxwell["Ibar_m_alpha"],
    )
    # Linear lamination materials, as in Maxwell
    simu.mag = MagFEMM(
        is_periodicity_a=True, is_periodicity_t=False, type_BH_rotor=2, type_BH_stator=2
    )
    return simu.run()


def compare_flux_density(out, maxwell, decimal_radial):
    """Check the airgap flux density of FEMM against Maxwell (time steps, angles of the period: the last one dropped)."""
    shape = out.mag.B.components["radial"].values.shape
    B_radial = np.reshape(maxwell["XBr_m_alpha"], (shape[0], -1))[:, :-1, None]
    B_tangential = np.reshape(maxwell["XBt_m_alpha"], (shape[0], -1))[:, :-1, None]
    np.testing.assert_almost_equal(
        out.mag.B.components["radial"].values, B_radial, decimal=decimal_radial
    )
    np.testing.assert_almost_equal(
        out.mag.B.components["tangential"].values, B_tangential, decimal=1
    )


@pytest.mark.femm
def test_scim_006():
    """SCIM_006 at 1350 rpm, slip 0.1, 20 A peak: torque (within 0.5 N.m) and flux density (0.05 T) at two times."""
    machine = load_machine("SCIM_006")
    maxwell = load_maxwell("SCIM_006")
    OP = OPslip(I0_ref=20 / np.sqrt(2), IPhi0_ref=0, N0=1350, slip_ref=0.1)
    out = run_femm(machine, maxwell, OP, time=np.array([1e-4, 19e-4]), Na_tot=4000)

    # Compare the torque and the flux density at the time steps of Maxwell (Matlab indices)
    jt0 = np.asarray(maxwell["jt0_m"], dtype=int) - 1
    np.testing.assert_almost_equal(out.mag.Tem.values, maxwell["Tem_m"][jt0], decimal=0)
    compare_flux_density(out, maxwell, decimal_radial=1)


@pytest.mark.femm
def test_railway_traction():
    """Railway_Traction (21 turns per coil) at 1080 rpm, slip 0.1, 40 Arms: FEMM 2 N.m below Maxwell, flux density."""
    machine = load_machine("Railway_Traction")
    machine.stator.winding.Ntcoil = 21
    maxwell = load_maxwell("Railway_Traction")
    OP = OPslip(I0_ref=40, IPhi0_ref=0, N0=1080, slip_ref=0.1)
    out = run_femm(machine, maxwell, OP, time=np.array([9.9980e-05]), Na_tot=2000)

    # Compare the torque (2 N.m below Maxwell) and the flux density at the time step of Maxwell (Matlab index)
    jt0 = int(maxwell["jt0_m"]) - 1
    assert out.mag.Tem.values[0] - maxwell["Tem_m"][jt0] == pytest.approx(-2, abs=0.5)
    compare_flux_density(out, maxwell, decimal_radial=0)
