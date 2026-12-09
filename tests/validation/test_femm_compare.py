"""FEMM against the subdomain model of MANATEE for SIPMSM_001 (armature load), left to investigate (backlog)."""

from os.path import join

import matplotlib.pyplot as plt
import pytest
from numpy import array, pi

from pyleecan import load_machine
from pyleecan.definitions import dict_2D
from pyleecan.import_data.import_gen_vect_lin import ImportGenVectLin
from pyleecan.import_data.import_matlab import ImportMatlab
from pyleecan.import_data.import_matrix_val import ImportMatrixVal
from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.input_flux import InputFlux
from pyleecan.simulation.op_dq import OPdq
from pyleecan.simulation.simu1 import Simu1
from tests.data import TEST_DATA_DIR


@pytest.mark.slow
@pytest.mark.femm
def test_FEMM_compare_SIPMSM(tmp_path):
    """Validation of a polar SIPMSM with inset magnets.

    Armature load (magnet field canceled by is_mmfr=False).

    from publication
    A. Rahideh and T. Korakianitis,
    “Analytical Magnetic Field Calculation of Slotted Brushless Permanent-Magnet Machines With Surface Inset Magnets,”
    vol. 48, no. 10, pp. 2633–2649, 2012.
    Test compute the Flux in FEMM, with and without symmetry
    and with MANATEE semi-analytical subdomain model
    """
    SIPMSM_001 = load_machine("SIPMSM_001")
    simu = Simu1(name="test_FEMM_compare_SIPMSM", machine=SIPMSM_001)

    # Definition of the enforced output of the electrical module
    N0 = 150
    Is = ImportMatrixVal(
        value=array([[14.1421, -7.0711, -7.0711], [-14.1421, 7.0711, 7.0711]])
    )
    Nt_tot = 2
    time = ImportGenVectLin(start=0, stop=0.1, num=Nt_tot, endpoint=True)
    Na_tot = 1024

    simu.input = InputCurrent(
        Is=Is,
        Ir=None,  # No winding on the rotor
        OP=OPdq(N0=N0),
        time=time,
        Nt_tot=Nt_tot,
        Na_tot=Na_tot,
        angle_rotor_initial=0,
    )

    # Definition of the magnetic simulation (is_mmfr=False => no flux from the magnets)
    assert SIPMSM_001.comp_periodicity_spatial() == (1, False)
    simu.mag = MagFEMM(
        type_BH_stator=2,
        type_BH_rotor=2,
        is_periodicity_a=False,
        is_periodicity_t=False,
        is_mmfr=False,
        angle_stator_shift=-pi / 6,
        nb_worker=2,
    )
    simu.force = None
    simu.mech = None
    # Just load the Output and ends (we could also have directly filled the Output object)
    simu_load = Simu1.from_object(simu)
    simu_load.mag = None
    mat_file = join(TEST_DATA_DIR, "EM_SIPMSM_AL_001_MANATEE_SDM.mat")
    Br = ImportMatlab(file_path=mat_file, var_name="XBr")
    Bt = ImportMatlab(file_path=mat_file, var_name="XBt")
    simu_load.input = InputFlux(
        time=time,
        Na_tot=Na_tot,
        Nt_tot=Nt_tot,
        B_dict={"B_{rad}": Br, "B_{circ}": Bt},
        Is=Is,
        Ir=None,  # No winding on the rotor
        OP=OPdq(N0=simu.input.OP.N0),
    )

    out = simu.run()

    out3 = simu_load.run()

    # Plot the result by comparing the two simulation (no sym / MANATEE SDM)
    plt.close("all")

    out.mag.B.plot_2D_Data(
        "angle{°}",
        data_list=[out3.mag.B],
        legend_list=["No symmetry", "MANATEE SDM"],
        save_path=join(tmp_path, "test_FEMM_compare_SIPMSM.png"),
        is_show_fig=False,
        **dict_2D,
    )
