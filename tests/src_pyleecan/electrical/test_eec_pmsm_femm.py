"""EEC_PMSM with its flux linkages computed by FEMM: the torque of the Toyota Prius against Yang et al. 2013.

Z. Yang, M. Krishnamurthy and I. P. Brown, "Electromagnetic and vibrational characteristic of IPM over full
torque-speed range", IEMDC 2013: the torque against the current angle at 250 A peak, 2000 rpm. A use case
(``UseCaseSimu``) runs the operating points (``VarLoadCurrent``), the torque of the equivalent circuit and the one of
FEMM compared with the publication (``Reference``).
"""

from multiprocessing import cpu_count

import numpy as np
import pytest

from pyleecan.electrical.eec_pmsm import EEC_PMSM
from pyleecan.electrical.electrical import Electrical
from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.simulation import DataKeeper, InputCurrent, OPdq, OPMatrix, VarLoadCurrent
from pyleecan.use_case import Reference, UseCaseSimu

YANG_TORQUE = np.array([79, 125, 160, 192, 237, 281, 319, 343, 353, 332, 266, 164, 22])
"""Torque of the Prius at 250 A peak and 2000 rpm, for current angles from 60 to 180 degrees (Yang et al. 2013) [N.m]"""


@pytest.mark.femm
@pytest.mark.slow
def test_torque_yang():
    """The torque of the equivalent circuit and of FEMM within 25 N.m of Yang et al. (7 % of the peak torque).

    The largest differences of FEMM (2026-12-09, FEMM 5.0): +21.5 N.m at 90 degrees, -22 N.m at 180 degrees (no
    torque in FEMM, 22 N.m in the publication).
    """
    # Define the operating points: 250 A peak at the current angles of the publication, 2000 rpm
    Phi0 = np.linspace(60, 180, YANG_TORQUE.size) * np.pi / 180  # Current angles [rad]
    op_matrix = OPMatrix()
    op_matrix.set_OP_array(
        np.column_stack(
            [np.full(Phi0.size, 2000.0), np.full(Phi0.size, 250 / np.sqrt(2)), Phi0]
        ),
        "N0",
        "I0",
        "Phi0",
    )

    # Define the use case: the equivalent circuit (flux linkages of FEMM, magnets at 60 degC) and FEMM
    source = "Yang et al., IEMDC 2013"
    use_case = UseCaseSimu(
        name="Prius_EEC_Yang",
        machines=["Toyota_Prius"],
        input=InputCurrent(
            OP=OPdq(N0=2000, Id_ref=0, Iq_ref=250 / np.sqrt(2)),
            Nt_tot=8 * 16,
            Na_tot=2048,
        ),
        elec=Electrical(
            eec=EEC_PMSM(
                fluxlink=MagFEMM(
                    is_periodicity_t=True, is_periodicity_a=True, T_mag=60
                ),
                type_skin_effect=0,
            )
        ),
        mag=MagFEMM(is_periodicity_a=True, is_periodicity_t=True, T_mag=60),
        var_simu=VarLoadCurrent(
            OP_matrix=op_matrix,
            datakeeper_list=[
                DataKeeper(
                    name="Torque of the equivalent circuit",
                    symbol="Tem_av_eec",
                    unit="N.m",
                    keeper="lambda output: output.elec.Tem_av",
                )
            ],
        ),
        nb_worker=cpu_count(),
        results={
            "Tem_eec": "xoutput_dict.Tem_av_eec.result",
            "Tem_femm": "xoutput_dict.Tem_av.result",
        },
        references=[
            Reference(
                name="Tem_eec", value=YANG_TORQUE, rtol=0, atol=25, source=source
            ),
            Reference(
                name="Tem_femm", value=YANG_TORQUE, rtol=0, atol=25, source=source
            ),
        ],
    )

    # Run the use case and compare with the publication
    use_case().check()
