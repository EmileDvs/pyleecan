"""MagFEMM.transform_list: surfaces moved in the FEMM model (a rotor eccentricity), as the variants of a use case."""

import numpy as np
import pytest
from numpy import array

from pyleecan import load_machine
from pyleecan.import_data.import_matrix_val import ImportMatrixVal
from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.op_dq import OPdq
from pyleecan.use_case import UseCaseSimu


def field_ratio(output):
    """Mean radial airgap flux density within 20 degrees of the angle 0 over the one within 20 degrees of pi."""
    result = output.mag.B.get_rphiz_along("angle", "time[0]")
    angle = result["angle"]
    B_radial = np.abs(result["radial"].squeeze())
    cos_20 = np.cos(np.radians(20))
    return (
        B_radial[np.cos(angle) > cos_20].mean()
        / B_radial[np.cos(angle) < -cos_20].mean()
    )


@pytest.mark.femm
def test_eccentricity():
    """SPMSM_015 at no load, its rotor translated by 75 % of the airgap: the airgap flux density loses its symmetry.

    Centered, the flux densities around 0 and pi are equal (within 1 %); eccentric, their ratio is 0.57 (2026-12-09,
    FEMM 5.0). The flux density is the one on the circle of the centered airgap: where the airgap is smaller than half
    its width, the circle is in the rotor (the direction of the asymmetry to study: backlog). Figure 19 of the ICEM 2020
    paper of pyleecan.
    """
    machine = load_machine("SPMSM_015")
    gap = machine.comp_width_airgap_mec()

    # Define the variants: the rotor centered, and translated by 75 % of the airgap (no sliding band)
    use_case = UseCaseSimu(
        name="SPMSM_eccentricity",
        machines=[machine],
        input=InputCurrent(
            Is=ImportMatrixVal(value=array([[0, 0, 0]])),
            OP=OPdq(N0=3000),
            Nt_tot=1,
            Na_tot=2048,
            angle_rotor_initial=0,
        ),
        mag=MagFEMM(
            type_BH_stator=0,
            type_BH_rotor=0,
            is_sliding_band=False,
            is_periodicity_a=False,
            is_periodicity_t=False,
            is_mmfs=False,
        ),
        axes={
            "rotor": {
                "centered": {},
                "eccentric": {
                    "mag": {
                        "transform_list": [
                            {"type": "translate", "value": 0.75 * gap, "label": "Rotor"}
                        ]
                    }
                },
            }
        },
    )
    result = use_case()

    # Check the symmetry of the centered rotor and its loss with the eccentricity
    assert field_ratio(result.get_output("centered")) == pytest.approx(1, abs=0.01)
    assert field_ratio(result.get_output("eccentric")) < 0.8
