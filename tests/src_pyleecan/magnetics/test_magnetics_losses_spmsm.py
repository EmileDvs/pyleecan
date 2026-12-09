"""Losses of an SPMSM (SPMSM_18s16p_loss) against the example of the FEMM wiki, by a use case and its references."""

from multiprocessing import cpu_count

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.electrical import Electrical
from pyleecan.loss import (
    LossModelJoule,
    LossModelMagnet,
    LossModelProximity,
    LossModelSteinmetz,
)
from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.op_dq import OPdq
from pyleecan.use_case import Reference, UseCaseSimu

OVERALL = "stator joule + stator core + stator proximity + rotor core + rotor magnets"
"""Name of the overall losses (sum of the losses of the electrical and magnetic models)"""

LOSSES = [
    "stator core",
    "stator joule",
    "stator proximity",
    "rotor core",
    "rotor magnets",
]
"""Losses compared, by name"""

WIKI = {
    "total_power": 62.30,
    "stator core": 3.41,
    "stator proximity": 0.06,
    "stator joule": 4.37,
    "rotor magnets": 1.38,
    OVERALL: 9.27,
}
"""Power and losses of https://www.femm.info/wiki/SPMLoss [W]"""

V2_RUN = {
    "stator core": 3.3278595306143064,
    "stator joule": 4.385847766901312,
    "stator proximity": 0.05525019341272971,
    "rotor core": 0.04261303524174484,
    "rotor magnets": 1.2951002420384434,
    OVERALL: 9.108130960938993,
    "total_power": 61.900931327124255,
}
"""Power and losses of a v2 run (FEMM 5.0; rotor core 0.04407 W with FEMM 4.2) for the non-regression [W]"""


@pytest.mark.femm
@pytest.mark.slow
def test_losses_spmsm_femm_wiki():
    """SPMSM at 4000 rpm, 1.41 Arms on the q axis: losses of the electrical and magnetic models against the FEMM wiki.

    Within 10 % of the wiki (the rotor core loss, 0.06 W of 9.3 W, within 0.02 W), within 1 % of a v2 run.
    """
    # Core loss coefficients of the wiki [W/(m3*T2*Hz), W/(m3*T2*Hz2)], proximity coefficient (sigma_w * Hwire * Wwire)
    core = {
        "k_hy": 143 / 7700,
        "k_ed": 0.530 / 7700,
        "alpha_f": 1,
        "alpha_B": 2,
        "is_stacking_factor": True,
    }
    k_p = 4.1018

    # Define the simulation: Joule losses in the electrical model (120 degC), the other ones in the magnetic model
    results = {name: f"loss.loss_dict.{name}.scalar_value" for name in LOSSES}
    results |= {OVERALL: "loss.overall.scalar_value", "total_power": "mag.Pem_av"}
    references = [
        Reference(name=name, value=value, rtol=0.1, source="femm.info/wiki/SPMLoss")
        for name, value in WIKI.items()
    ]
    references.append(
        Reference(
            name="rotor core",
            value=0.057,
            rtol=0,
            atol=0.02,
            source="femm.info/wiki/SPMLoss",
        )
    )
    references += [
        Reference(name=name, value=value, rtol=0.01, source="v2 run, FEMM 5.0")
        for name, value in V2_RUN.items()
    ]
    use_case = UseCaseSimu(
        name="SPMSM_losses_FEMM_wiki",
        machines=[load_machine("SPMSM_18s16p_loss")],
        input=InputCurrent(
            Nt_tot=16 * 10 * 2,
            Na_tot=1000 * 2,
            OP=OPdq(N0=4000, Id_ref=0, Iq_ref=np.sqrt(2)),
            is_periodicity_t=True,
            is_periodicity_a=True,
        ),
        elec=Electrical(
            Tsta=120,
            type_skin_effect=0,
            loss_dict={
                "stator joule": LossModelJoule(
                    group="stator winding", type_skin_effect=0
                )
            },
        ),
        mag=MagFEMM(
            is_periodicity_a=True,
            is_periodicity_t=True,
            nb_worker=cpu_count(),
            is_get_meshsolution=True,
            FEMM_dict_enforced={
                "mesh": {
                    "meshsize_airgap": 0.00014,
                    "elementsize_airgap": 0.00014,
                    "smart_mesh": 0,
                }
            },
            loss_dict={
                "stator core": LossModelSteinmetz(group="stator core", **core),
                "stator proximity": LossModelProximity(group="stator winding", k_p=k_p),
                "rotor core": LossModelSteinmetz(group="rotor core", **core),
                "rotor magnets": LossModelMagnet(group="rotor magnets"),
            },
        ),
        results=results,
        references=references,
    )

    # Run the use case and compare with the references
    use_case().check()
