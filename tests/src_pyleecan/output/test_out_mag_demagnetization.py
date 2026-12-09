"""OutMag.comp_demagnetization: the magnets of the Toyota Prius under a defluxing current, computed by FEMM.

The magnets of the Prius are given the grades N42SH or N42UH (intrinsic coercivity 1592 and 1990 kA/m at 20 degC,
falling by 0.55 %/K). The largest demagnetizing field of the magnets under 250 A (peak) on the d axis is about 715 kA/m
whatever the temperature (linear magnets in FEMM): beyond the knee field of N42SH at 120 degC (645 kA/m), below the
one of N42UH at 120 degC (806 kA/m) and of N42SH at 60 degC (1118 kA/m).
"""

import numpy as np
import pytest

from pyleecan import load_machine, load_material
from pyleecan._core.errors import FieldMissingError
from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.output.output import Output
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.op_dq import OPdq
from pyleecan.simulation.simu1 import Simu1

ID_DEFLUX = -250 / np.sqrt(2)
"""Current on the d axis at the peak current of the Prius, defluxing [Arms]"""


def run_demagnetization(grade, T_mag, Id_ref):
    """Output of FEMM on the Prius with magnets of a grade, its demagnetization computed after the run."""
    machine = load_machine("Toyota_Prius")
    material = load_material(grade)
    for hole in machine.rotor.hole:
        hole.magnet_0.mat_type = material
        hole.magnet_1.mat_type = material

    # 1/8 of the machine, 2 time steps per period of the rotor frame, B and H kept for the demagnetization
    simu = Simu1(name=f"Prius_demag_{grade}_{T_mag}", machine=machine)
    simu.input = InputCurrent(
        OP=OPdq(N0=1000, Id_ref=Id_ref, Iq_ref=0), Nt_tot=16, Na_tot=2048
    )
    simu.mag = MagFEMM(
        is_periodicity_a=True,
        is_periodicity_t=True,
        T_mag=T_mag,
        solution_list=["B", "H"],
        is_comp_demag=True,
        is_get_meshsolution=True,
    )
    return simu.run()


@pytest.mark.femm
def test_comp_demagnetization_open_circuit():
    """Without current the magnets keep their remanence: the field of their load line, below the knee."""
    output = run_demagnetization("N42SH", T_mag=120, Id_ref=0)
    assert output.mag.demag_area_ratio == 0
    assert output.mag.demag_Brm_loss == pytest.approx(0, abs=1e-6)

    # The demagnetizing field of the load line: positive, far from the knee field of N42SH at 120 degC
    magnets = output.mag.comp_demagnetization(machine=output.simu.machine, T_mag=120)
    H_demag = magnets["H_{demag}"].field
    assert H_demag.shape == (2, len(output.mag.meshsolution.group["rotor magnets"]))
    assert 0 < H_demag.min() and H_demag.max() < 200e3


@pytest.mark.femm
@pytest.mark.parametrize(
    "grade, T_mag, is_demag",
    [("N42SH", 120, True), ("N42UH", 120, False), ("N42SH", 60, False)],
)
def test_comp_demagnetization_deflux(grade, T_mag, is_demag):
    """Under the defluxing current, only N42SH at 120 degC is demagnetized: a part of its magnets."""
    output = run_demagnetization(grade, T_mag=T_mag, Id_ref=ID_DEFLUX)
    if is_demag:
        assert 0 < output.mag.demag_area_ratio < 0.2
        assert 0 < output.mag.demag_Brm_loss < output.mag.demag_area_ratio
    else:
        # Below the knee, the polarization lost on the bend of the curve before it (0.14 % for N42UH at 120 degC)
        assert output.mag.demag_area_ratio == 0
        assert output.mag.demag_Brm_loss < 0.005


def test_comp_demagnetization_no_mesh():
    """Without mesh solution the error says how to get one."""
    output = Output(simu=Simu1(name="no_mesh", machine=load_machine("Toyota_Prius")))
    with pytest.raises(FieldMissingError, match="is_get_meshsolution"):
        output.mag.comp_demagnetization(machine=output.simu.machine)
