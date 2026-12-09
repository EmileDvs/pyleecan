"""MagFEMM against Maxwell for two induction machines, the rotor bar currents enforced from Maxwell.

Linear lamination materials (``type_BH_stator=2``, ``type_BH_rotor=2``) on both sides; the references are the results
of a Maxwell linear transient simulation (``tests/data/Maxwell_<machine>.mat``): the torque and the airgap flux
density at the time steps compared, by a use case (``UseCaseSimu``, ``Reference``). The tolerances are the ones of
the v1 cases.
"""

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.import_data.import_matlab import ImportMatlab
from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.op_slip import OPslip
from pyleecan.use_case import Reference, UseCaseSimu
from tests.data import TEST_DATA_DIR

RESULTS = {
    "Tem": "mag.Tem.values",
    "B_radial": "mag.B.components.radial.values",
    "B_tangential": "mag.B.components.tangential.values",
}
"""Values compared: torque and airgap flux density over time (and angle)"""


def load_maxwell(name):
    """Results of the Maxwell simulation of a machine, by name (a number for a single value)."""
    results = {}
    for var_name in ["Ibar_m_alpha", "jt0_m", "Tem_m", "XBr_m_alpha", "XBt_m_alpha"]:
        value = ImportMatlab(
            file_path=f"{TEST_DATA_DIR}/Maxwell_{name}.mat", var_name=var_name
        ).get_data()
        results[var_name] = float(value) if value.size == 1 else value
    return results


def get_use_case(machine, maxwell, OP, time, Na_tot, references):
    """Simulation of the machine at the time steps of Maxwell, the rotor bar currents of Maxwell enforced."""
    return UseCaseSimu(
        name=f"{machine.name}_Maxwell",
        machines=[machine],
        input=InputCurrent(
            OP=OP,
            Na_tot=Na_tot,
            Nt_tot=time.size,
            is_periodicity_a=True,
            is_periodicity_t=False,
            rot_dir=1,
            phase_dir=1,
            time=time,
            Ir=maxwell["Ibar_m_alpha"],
        ),
        # Linear lamination materials, as in Maxwell
        mag=MagFEMM(
            is_periodicity_a=True,
            is_periodicity_t=False,
            type_BH_rotor=2,
            type_BH_stator=2,
        ),
        results=RESULTS,
        references=references,
    )


@pytest.mark.femm
def test_scim_006():
    """SCIM_006 at 1350 rpm, slip 0.1, 20 A peak, at two times: torque (1.5 N.m) and flux density (0.15 T)."""
    maxwell = load_maxwell("SCIM_006")
    source = "Maxwell linear transient (Maxwell_SCIM_006.mat)"

    # Define the references: torque at the time steps of Maxwell (Matlab indices), flux density (last angle dropped)
    jt0 = np.asarray(maxwell["jt0_m"], dtype=int) - 1
    references = [
        Reference(
            name="Tem", value=maxwell["Tem_m"][jt0], rtol=0, atol=1.5, source=source
        ),
        Reference(
            name="B_radial",
            value=maxwell["XBr_m_alpha"][:, :-1, None],
            rtol=0,
            atol=0.15,
            source=source,
        ),
        Reference(
            name="B_tangential",
            value=maxwell["XBt_m_alpha"][:, :-1, None],
            rtol=0,
            atol=0.15,
            source=source,
        ),
    ]

    # Run the use case and compare with Maxwell
    use_case = get_use_case(
        load_machine("SCIM_006"),
        maxwell,
        OPslip(I0_ref=20 / np.sqrt(2), IPhi0_ref=0, N0=1350, slip_ref=0.1),
        time=np.array([1e-4, 19e-4]),
        Na_tot=4000,
        references=references,
    )
    use_case().check()


@pytest.mark.femm
def test_railway_traction():
    """Railway_Traction (21 turns per coil) at 1080 rpm, slip 0.1, 40 Arms, at one time step.

    The torque of FEMM is 2 N.m below the one of Maxwell (within 1.5 N.m); the radial flux density within 1.5 T, the
    tangential one within 0.15 T.
    """
    maxwell = load_maxwell("Railway_Traction")
    source = "Maxwell linear transient (Maxwell_Railway_Traction.mat)"
    machine = load_machine("Railway_Traction")
    machine.stator.winding.Ntcoil = 21

    # Define the references: torque at the time step of Maxwell (Matlab index), flux density (last angle dropped)
    jt0 = [int(maxwell["jt0_m"]) - 1]
    references = [
        Reference(
            name="Tem",
            value=maxwell["Tem_m"][jt0] - 2,
            rtol=0,
            atol=1.5,
            source=source + ", FEMM 2 N.m below",
        ),
        Reference(
            name="B_radial",
            value=maxwell["XBr_m_alpha"][None, :-1, None],
            rtol=0,
            atol=1.5,
            source=source,
        ),
        Reference(
            name="B_tangential",
            value=maxwell["XBt_m_alpha"][None, :-1, None],
            rtol=0,
            atol=0.15,
            source=source,
        ),
    ]

    # Run the use case and compare with Maxwell
    use_case = get_use_case(
        machine,
        maxwell,
        OPslip(I0_ref=40, IPhi0_ref=0, N0=1080, slip_ref=0.1),
        time=np.array([9.9980e-05]),
        Na_tot=2000,
        references=references,
    )
    use_case().check()
