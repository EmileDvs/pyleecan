"""Materials and sources of FEMM (femm_pyleecan.create_materials): the B(H) curves of the laminations (type_BH),
the temperature of the magnets (T_mag), the sources switched off (is_mmfs, is_mmfr).
"""

import pytest

from pyleecan import load_machine
from pyleecan.simulation.op_dq import OPdq
from pyleecan.use_case.reference import relative_error
from tests.src_pyleecan.interfaces.femm.test_femm_pyleecan_draw import femm_case

LOAD = OPdq(N0=1000, Id_ref=0, Iq_ref=150)
"""Operating point with saturated teeth (SPMSM_001)"""

LINEAR = {"type_BH_stator": 1, "type_BH_rotor": 1}
"""Linear iron: the field proportional to the sources"""


@pytest.mark.femm
def test_type_bh():
    """At load, the B(H) curve saturates the iron (a torque about half); a linear permeability of a few thousands
    is close to an infinite one (surface magnets: no bridges short-circuiting the magnets in an unsaturated iron).
    """
    type_BH = {
        f"type_BH {value}": {"mag": {"type_BH_stator": value, "type_BH_rotor": value}}
        for value in (2, 1, 0)
    }
    result = femm_case("type_BH", "SPMSM_001", {"type_BH": type_BH}, op=LOAD)()
    errors = result.compare_variants(["mag.Tem_av"])["mag.Tem_av"]
    assert errors["type_BH 1"] < 0.02
    assert errors["type_BH 0"] > 0.3
    assert (
        result.get_output("type_BH 0").mag.Tem_av
        < result.get_output("type_BH 1").mag.Tem_av
    )


@pytest.mark.femm
def test_temperature_of_magnets():
    """At no load with a linear iron, the air gap flux density follows the remanent flux density of the magnets:
    1 + alpha_Br (T_mag - 20).
    """
    alpha_Br = load_machine("Benchmark").rotor.magnet.mat_type.mag.alpha_Br
    assert alpha_Br != 0
    temperature = {"20 °C": {}, "120 °C": {"mag": {"T_mag": 120}}}
    result = femm_case("T_mag", "Benchmark", {"temperature": temperature}, **LINEAR)()
    errors = result.compare_variants(["mag.B"])["mag.B"]
    assert errors["120 °C"] == pytest.approx(abs(alpha_Br) * 100, rel=1e-3)


@pytest.mark.femm
def test_sources():
    """With a linear iron, the field of the magnets and windings is the sum of the field of each (is_mmfs,
    is_mmfr: the windings or the magnets without current or magnetization).
    """
    sources = {
        "both": {},
        "stator": {"mag": {"is_mmfr": False}},
        "rotor": {"mag": {"is_mmfs": False}},
    }
    result = femm_case(
        "sources", "Benchmark", {"sources": sources}, op=LOAD, **LINEAR
    )()
    fields = {
        label: result.get_output(label).mag.B.components["radial"].values
        for label in sources
    }
    assert relative_error(fields["stator"] + fields["rotor"], fields["both"]) < 1e-3
    assert relative_error(fields["stator"], fields["both"]) > 0.1
