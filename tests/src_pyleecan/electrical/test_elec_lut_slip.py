"""ElecLUTslip.

The parameters of the equivalent circuit of a SCIM taken from its look-up table; the operating points of two machines
compared with their references by use cases (``UseCaseSimu``, ``Reference``).
"""

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan._core.errors import FieldMissingError
from pyleecan.electrical import EEC_PMSM, EEC_SCIM, ElecLUTslip, Electrical
from pyleecan.import_data.import_matlab import ImportMatlab
from pyleecan.output import LUTslip
from pyleecan.simulation import InputVoltage, OPslip, Simu1
from pyleecan.use_case import Reference, UseCaseSimu
from tests.data import TEST_DATA_DIR

ETRON_POINTS = [
    {
        "U0_ref": 144,
        "N0": 4832,
        "slip_ref": 0.047,
        "Tem_av": 247,
        "I1_abs": 333,
        "Pjoule_s": 6304,
        "Pjoule_r": 6160,
    },
    {
        "U0_ref": 200,
        "N0": 9664,
        "slip_ref": 0.018,
        "Tem_av": 107,
        "I1_abs": 181,
        "Pjoule_s": 1869,
        "Pjoule_r": 1979,
    },
]
"""Operating points of the AUDI_eTron: voltage [Vrms], speed [rpm], slip, and the torque [N.m], current [Arms], stator
and rotor Joule losses [W] expected (the values of the v1 validation case)"""

ETRON_LM_TABLE = np.array(
    [
        0.00364256,
        0.00364256,
        0.00295137,
        0.00213818,
        0.00160483,
        0.00128478,
        0.00107101,
        0.00091922,
        0.00080651,
        0.00071975,
        0.00065101,
    ]
)
"""Magnetizing inductance of the AUDI_eTron against its magnetizing current [H]"""

ETRON_IM_TABLE = np.array(
    [
        0,
        1.00000000e-01,
        3.34222222e01,
        6.67444444e01,
        1.00066667e02,
        1.33388889e02,
        1.66711111e02,
        2.00033333e02,
        2.33355556e02,
        2.66677778e02,
        3.00000000e02,
    ]
)
"""Magnetizing currents of the inductance table [A]"""


def test_LUT_required():
    """No table: the model says what to give."""
    with pytest.raises(FieldMissingError, match="ElecLUTslip.LUT_enforced"):
        ElecLUTslip().set_eec_parameters(EEC_SCIM(), machine=load_machine("SCIM_006"))


def test_eec_class():
    with pytest.raises(ValueError, match="EEC_SCIM, not EEC_PMSM"):
        ElecLUTslip(LUT_enforced=LUTslip()).set_eec_parameters(
            EEC_PMSM(), machine=load_machine("SCIM_006")
        )


def get_lut(machine, **eec):
    """Look-up table of a SCIM: its equivalent circuit (the parameters given, no skin effect)."""
    lut = LUTslip()
    lut.simu = Simu1(machine=machine)
    lut.simu.elec = Electrical(eec=EEC_SCIM(type_skin_effect=0, **eec))
    return lut


def test_railway_traction_reference():
    """Railway_Traction at its operating point against another code: torque, parameters at temperature, Joule losses.

    The equivalent circuit at 20 degC, the operating point and the results of ``tests/data/ELUT_Railway_Traction.mat``
    (torque ``Cem``, resistances and inductances at the temperatures of the windings, Joule losses).
    """
    # Read the parameters and results of the other code
    ref = {
        name: ImportMatlab(
            file_path=f"{TEST_DATA_DIR}/ELUT_Railway_Traction.mat", var_name=name
        ).get_data()
        for name in [
            "slip",
            "N0",
            "Im",
            "Lm",
            "R10",
            "R20",
            "R1_20",
            "R2_20",
            "L10",
            "L20",
            "U0",
            "Tswind",
            "Trwind",
            "Cem",
            "Pjr0",
            "Pjs0",
        ]
    }
    ref = {
        name: float(value) if value.size == 1 else value for name, value in ref.items()
    }
    source = "ELUT_Railway_Traction.mat (other code)"

    # Define the use case: the table at 20 degC, the operating point at the temperatures of the windings
    machine = load_machine("Railway_Traction")
    lut = get_lut(
        machine,
        R1=ref["R1_20"],
        L1=ref["L10"],
        Tsta=20,
        R2=ref["R2_20"],
        L2=ref["L20"],
        Trot=20,
        Lm_table=ref["Lm"],
        Im_table=ref["Im"],
    )
    use_case = UseCaseSimu(
        name="Railway_Traction_ELUT",
        machines=[machine],
        input=InputVoltage(
            OP=OPslip(U0_ref=ref["U0"], N0=ref["N0"], slip_ref=ref["slip"]),
            Na_tot=2016,
            Nt_tot=2016,
        ),
        elec=ElecLUTslip(Tsta=ref["Tswind"], Trot=ref["Trwind"], LUT_enforced=lut),
        results={
            "Tem_av": "elec.Tem_av",
            "R1": "elec.eec.R1",
            "R2": "elec.eec.R2",
            "L1": "elec.eec.L1",
            "L2": "elec.eec.L2",
            "Pj_losses": "elec.Pj_losses",
        },
        # Tolerances of the v1 case (assert_almost_equal: 0.15 N.m, 1.5e-4 Ohm or H, 150 W)
        references=[
            Reference(
                name="Tem_av", value=ref["Cem"], rtol=0, atol=0.15, source=source
            ),
            Reference(name="R1", value=ref["R10"], rtol=0, atol=1.5e-4, source=source),
            Reference(name="R2", value=ref["R20"], rtol=0, atol=1.5e-4, source=source),
            Reference(name="L1", value=ref["L10"], rtol=0, atol=1.5e-4, source=source),
            Reference(name="L2", value=ref["L20"], rtol=0, atol=1.5e-4, source=source),
            Reference(
                name="Pj_losses",
                value=ref["Pjs0"] + ref["Pjr0"],
                rtol=0,
                atol=150,
                source=source,
            ),
        ],
    )

    # Run the use case and compare with the references
    use_case().check()


@pytest.mark.parametrize("point", ETRON_POINTS)
def test_audi_etron_reference(point):
    """AUDI_eTron at two operating points: torque, stator current and Joule losses against the values expected.

    The stator resistance is the one giving the stator Joule losses expected at the first point. The Joule losses
    checked are the sum of the stator and rotor ones (the output holds their sum), within the tolerances of the v1
    case for each (1500 W and 150 W).
    """
    machine = load_machine("AUDI_eTron")
    machine.stator.winding.Lewout = 0.05
    machine.rotor.slot.wedge_mat = machine.rotor.mat_type
    source = "AUDI_eTron operating points of the v1 validation case"

    # Define the use case: the table (stator at 135 degC, from the Joule losses of the first point), the operating point
    lut = get_lut(
        machine,
        R1=1 / (3 * 333**2 / 6304),
        L1=0.975 * 1.0899e-04,
        Tsta=135,
        R2=0.0108,
        L2=8.4080e-07,
        Trot=20,
        Lm_table=ETRON_LM_TABLE,
        Im_table=ETRON_IM_TABLE,
    )
    use_case = UseCaseSimu(
        name="AUDI_eTron_ELUT",
        machines=[machine],
        input=InputVoltage(
            OP=OPslip(
                U0_ref=point["U0_ref"], N0=point["N0"], slip_ref=point["slip_ref"]
            ),
            Na_tot=2000,
            Nt_tot=800,
            is_periodicity_a=True,
            is_periodicity_t=False,
        ),
        elec=ElecLUTslip(Tsta=135, Trot=175, LUT_enforced=lut),
        results={
            "Tem_av": "elec.Tem_av",
            "I0": "elec.OP.I0_ref",
            "Pj_losses": "elec.Pj_losses",
        },
        # Tolerances of the v1 case (assert_almost_equal on the values / 10, / 1000, / 100)
        references=[
            Reference(
                name="Tem_av", value=point["Tem_av"], rtol=0, atol=15, source=source
            ),
            Reference(name="I0", value=point["I1_abs"], rtol=0, atol=15, source=source),
            Reference(
                name="Pj_losses",
                value=point["Pjoule_s"] + point["Pjoule_r"],
                rtol=0,
                atol=1500 + 150,
                source=source,
            ),
        ],
    )

    # Run the use case and compare with the references
    use_case().check()
