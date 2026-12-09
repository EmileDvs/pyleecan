"""MagFEMM: the airgap flux density against the whole machine, on its symmetry and by analytical models (MANATEE).

The models are the variants of a use case (``UseCaseSimu``, ``compare_variants``). The differences are the largest ones over the largest value of FEMM on the whole machine (``relative_error``), the
other variants interpolated at its angles. The tolerances are the differences measured on 2026-12-09 (FEMM 5.0) with a
margin: the meshes of the symmetry and of the whole machine differ, and the analytical model ignores the saturation and
the slotting effects it does not model.
"""

import pytest
from numpy import array, pi, zeros

from pyleecan import load_machine
from pyleecan.import_data.import_gen_vect_lin import ImportGenVectLin
from pyleecan.import_data.import_matlab import ImportMatlab
from pyleecan.import_data.import_matrix_val import ImportMatrixVal
from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.input_flux import InputFlux
from pyleecan.simulation.op_dq import OPdq
from pyleecan.use_case import UseCaseSimu
from tests.data import TEST_DATA_DIR

SYMMETRY = {"mag": {"is_periodicity_a": True}}
"""Variant of FEMM on the symmetry of the machine"""


def compare_models(name, machine, input_, mag, variants, components):
    """Largest relative differences of the airgap flux density of each variant with FEMM on the whole machine.

    Parameters
    ----------
    name : str
        Name of the use case
    machine : Machine
        Machine simulated
    input_ : Input
        Input of FEMM
    mag : MagFEMM
        Magnetic model on the whole machine
    variants : dict
        Other variants by label: their changes of the simulation
    components : list of str
        Components of the flux density compared ("radial", "tangential")

    Returns
    -------
    errors : dict
        By component, the largest relative difference of each variant
    """
    use_case = UseCaseSimu(
        name=name,
        machines=[machine],
        input=input_,
        mag=mag,
        axes={"model": {"FEMM": {}, **variants}},
    )
    errors = use_case().compare_variants(
        [f"mag.B.components.{component}" for component in components], reference="FEMM"
    )
    return {path.split(".")[-1]: by_label for path, by_label in errors.items()}


@pytest.mark.femm
def test_prius_symmetry():
    """Toyota Prius at 2504 rpm, one time step, nonlinear laminations: the symmetry (1/8) as the whole machine (5 %).

    Machine of Z. Yang, M. Krishnamurthy and I. P. Brown, "Electromagnetic and vibrational characteristic of IPM over
    full torque-speed range", IEMDC 2013 (measured: 3.6 %).
    """
    input_ = InputCurrent(
        Is=ImportMatrixVal(value=array([[0, 12.2474, -12.2474]])),
        OP=OPdq(N0=2504),
        Nt_tot=1,
        Na_tot=2048,
        angle_rotor_initial=0.86,
    )
    mag = MagFEMM(
        type_BH_stator=0, type_BH_rotor=0, is_periodicity_a=False, Kgeo_fineness=0.75
    )
    errors = compare_models(
        "Prius_symmetry",
        load_machine("Toyota_Prius"),
        input_,
        mag,
        {"FEMM symmetry": SYMMETRY},
        ["radial", "tangential"],
    )
    assert errors["radial"]["FEMM symmetry"] < 0.05
    assert errors["tangential"]["FEMM symmetry"] < 0.05


@pytest.mark.femm
def test_scim_mmf():
    """SCIM_006: the symmetry (1/2) as the whole machine (10 %), the MMF analytical model of MANATEE within 20 %.

    One time step, stator currents only, linear laminations; the radial flux density compared. Machine of K. Boughrara, "Analytical Analysis of Cage Rotor Induction Motors in Healthy, Defective and Broken Bars
    Conditions", IEEE Trans. Mag., 2014 (measured: 6.9 % and 15.2 %).
    """
    time = ImportGenVectLin(start=0, stop=0, num=1, endpoint=False)
    input_ = InputCurrent(
        Is=ImportMatrixVal(value=array([[20, -10, -10]])),
        Ir=ImportMatrixVal(value=zeros((1, 28))),
        OP=OPdq(N0=1500),
        time=time,
        Na_tot=4096,
    )
    mag = MagFEMM(
        type_BH_stator=2,
        type_BH_rotor=2,
        is_periodicity_a=False,
        is_periodicity_t=False,
    )

    # Radial flux density of MANATEE on half the circumference
    manatee = {
        "mag": None,
        "input": InputFlux(
            time=time,
            angle=ImportGenVectLin(start=0, stop=pi, num=4096 / 2, endpoint=False),
            B_dict={
                "B_{rad}": ImportMatlab(
                    file_path=f"{TEST_DATA_DIR}/EM_SCIM_NL_006_MANATEE_MMF.mat",
                    var_name="XBr",
                )
            },
            Is=input_.Is,
            Ir=input_.Ir,
            OP=OPdq(N0=1500),
        ),
    }
    errors = compare_models(
        "SCIM_MMF",
        load_machine("SCIM_006"),
        input_,
        mag,
        {"FEMM symmetry": SYMMETRY, "MANATEE MMF": manatee},
        ["radial"],
    )
    assert errors["radial"]["FEMM symmetry"] < 0.1
    assert errors["radial"]["MANATEE MMF"] < 0.2


@pytest.mark.femm
def test_spmsm_load():
    """SPMSM_003 under load: the symmetry (1/2) as the whole machine (3 %), the subdomain model of MANATEE within 5 %.

    Four time steps, linear laminations, infinite permeability. Machine of T. Lubin, S. Mezani and A. Rezzoug, "2-D
    Exact Analytical Model for Surface-Mounted Permanent-Magnet Motors with Semi-Closed Slots", IEEE Trans. Magn.,
    vol. 47, no. 2, 2011 (measured: 0.8 % and 1.7 %; MANATEE 2.9 % radial, 6.9 % tangential). The currents of MANATEE
    are in the phase order A, C, B of the winding of pyleecan: phases B and C swapped (the time steps of a current
    across the axis of A were the mirror image of MANATEE).
    """
    Is = ImportMatrixVal(
        value=array(
            [
                [6.97244193e-06, -2.25353060e02, 2.25353053e02],
                [-2.60215295e02, 1.30107642e02, 1.30107654e02],
                [-6.97244208e-06, 2.25353060e02, -2.25353053e02],
                [2.60215295e02, -1.30107642e02, -1.30107654e02],
            ]
        )
    )
    time = ImportGenVectLin(start=0, stop=0.015, num=4, endpoint=True)
    input_ = InputCurrent(
        Is=Is,
        Ir=None,
        OP=OPdq(N0=3000),
        time=time,
        Na_tot=1024,
        angle_rotor_initial=0.5216 + pi,
    )
    mag = MagFEMM(
        type_BH_stator=2,
        type_BH_rotor=2,
        is_periodicity_a=False,
        is_periodicity_t=False,
    )

    # Airgap flux density of MANATEE on the circumference
    mat_file = f"{TEST_DATA_DIR}/EM_SPMSM_FL_001_MANATEE_SDM.mat"
    manatee = {
        "mag": None,
        "input": InputFlux(
            time=time,
            Na_tot=1024,
            B_dict={
                "B_{rad}": ImportMatlab(file_path=mat_file, var_name="XBr"),
                "B_{circ}": ImportMatlab(file_path=mat_file, var_name="XBt"),
            },
            Is=Is,
            Ir=None,
            OP=OPdq(N0=3000),
        ),
    }
    errors = compare_models(
        "SPMSM_load",
        load_machine("SPMSM_003"),
        input_,
        mag,
        {"FEMM symmetry": SYMMETRY, "MANATEE SDM": manatee},
        ["radial", "tangential"],
    )
    assert errors["radial"]["FEMM symmetry"] < 0.03
    assert errors["tangential"]["FEMM symmetry"] < 0.03
    assert errors["radial"]["MANATEE SDM"] < 0.05
    assert errors["tangential"]["MANATEE SDM"] < 0.1


@pytest.mark.femm
def test_spmsm_noload():
    """SPMSM_015 at no load (external rotor): the subdomain model of MANATEE within 10 %, FEMM on its symmetry (1/9).

    One time step, nonlinear laminations. Machine B of Vu Xuan Hung, "Modeling of exterior rotor permanent magnet
    machines with concentrated windings", thesis, Hanoi university of science and technology, 2012 (measured: 7.7 %
    radial, 5.9 % tangential). MANATEE gives one period (2 pi / 9) at the step of 2048 points on the circumference,
    with the rotor at 0: given as one period (2 pi / 9), as 0 is the default of ``angle_rotor_initial`` (the angle
    of the machine, ``comp_angle_rotor_initial``).
    """
    Is = ImportMatrixVal(value=array([[0, 0, 0]]))
    time = ImportGenVectLin(start=0, stop=0, num=1, endpoint=True)
    input_ = InputCurrent(
        Is=Is,
        Ir=None,
        OP=OPdq(N0=3000),
        time=time,
        Na_tot=2048,
        angle_rotor_initial=2 * pi / 9,
    )
    mag = MagFEMM(
        type_BH_stator=0,
        type_BH_rotor=0,
        is_periodicity_t=False,
        is_periodicity_a=True,
        is_mmfs=False,
    )

    # Airgap flux density of MANATEE on one period
    mat_file = f"{TEST_DATA_DIR}/EM_SPMSM_NL_001_MANATEE_SDM.mat"
    manatee = {
        "mag": None,
        "input": InputFlux(
            time=time,
            angle=ImportGenVectLin(start=0, stop=2 * pi / 9, num=227, endpoint=False),
            B_dict={
                "B_{rad}": ImportMatlab(file_path=mat_file, var_name="Br"),
                "B_{circ}": ImportMatlab(file_path=mat_file, var_name="Bt"),
            },
            Is=Is,
            Ir=None,
            OP=OPdq(N0=3000),
        ),
    }
    errors = compare_models(
        "SPMSM_noload",
        load_machine("SPMSM_015"),
        input_,
        mag,
        {"MANATEE SDM": manatee},
        ["radial", "tangential"],
    )
    assert errors["radial"]["MANATEE SDM"] < 0.1
    assert errors["tangential"]["MANATEE SDM"] < 0.08
