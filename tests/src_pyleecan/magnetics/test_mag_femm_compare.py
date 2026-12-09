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
