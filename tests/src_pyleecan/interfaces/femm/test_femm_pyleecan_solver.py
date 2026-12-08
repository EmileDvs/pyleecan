"""Mesh and solver of FEMM (femm_pyleecan.comp_FEMM_dict, get_sliding_band, MagFEMM.solve_FEMM).

The mesh fineness (Kmesh_fineness, Kgeo_fineness), a sliding band or the air gap meshed (is_sliding_band), each time
step starting from the solution of the previous one (is_set_previous).
"""

import pytest

from pyleecan.errors import InputError
from pyleecan.simulation.op_dq import OPdq
from tests.src_pyleecan.interfaces.femm.test_femm_pyleecan_draw import femm_case

LOAD = OPdq(N0=2000, Id_ref=-100, Iq_ref=200)
"""Operating point of the Toyota Prius with saturated teeth"""


@pytest.mark.femm
def test_mesh_fineness():
    """The finer the mesh, the more elements and the closer to the finest mesh; the geometry finer too."""
    mesh = {
        "fine": {"mag": {"Kmesh_fineness": 2}},
        "default": {},
        "coarse": {"mag": {"Kmesh_fineness": 0.5}},
        "fine geometry": {"mag": {"Kgeo_fineness": 2}},
    }
    case = femm_case(
        "mesh",
        "Toyota_Prius",
        {"mesh": mesh},
        op=LOAD,
        type_BH_stator=0,
        type_BH_rotor=0,
        is_get_meshsolution=True,
    )
    result = case()

    # Number of elements of each mesh
    elements = {
        label: result.get_output(label).mag.meshsolution.mesh.get_element_nb()
        for label in mesh
    }
    assert elements["coarse"] < elements["default"] < elements["fine"]
    assert elements["default"] < elements["fine geometry"]

    # Torque and flux density closer to the finest mesh
    errors = result.compare_variants(["mag.Tem_av", "mag.B"])
    assert errors["mag.Tem_av"]["default"] < 0.02
    assert errors["mag.Tem_av"]["coarse"] < 0.05
    assert errors["mag.B"]["default"] < errors["mag.B"]["coarse"]


@pytest.mark.femm
@pytest.mark.parametrize(
    "machine, rtol",
    [
        ("Toyota_Prius", {"mag.Tem": 0.03, "mag.B.components.radial": 0.03}),
        ("Slotless_CEFC", {"mag.B.components.radial": 0.1}),
    ],
)
def test_sliding_band(machine, rtol):
    """A sliding band, or the air gap meshed and the rotor turned (the whole machine).

    The same torque and radial air gap flux density at each time step, within the accuracy of the mesh of the air gap
    (the field of its elements piecewise constant, the one of the sliding band smooth; the tangential component, small,
    differs more, in the large air gap of the slotless machine more: its small torque, 0.13 N.m, by 5 to 16 % with the
    mesh, not compared).
    """
    band = {"sliding band": {}, "air gap meshed": {"mag": {"is_sliding_band": False}}}
    case = femm_case(
        machine,
        machine,
        {"air gap": band},
        op=LOAD,
        Nt_tot=2,
        Na_tot=256,
        is_periodicity_a=False,
    )
    case().check_variants(rtol)


def test_sliding_band_symmetry():
    """The rotor turned without sliding band leaves the symmetry lines of the stator: refused."""
    case = femm_case("symmetry", "Toyota_Prius", {}, is_sliding_band=False)
    with pytest.raises(InputError, match="needs the whole machine"):
        case()


@pytest.mark.femm
def test_set_previous():
    """Each time step started from the solution of the previous one: the same results."""
    previous = {"previous": {}, "not previous": {"mag": {"is_set_previous": False}}}
    case = femm_case(
        "set previous",
        "Toyota_Prius",
        {"previous": previous},
        op=LOAD,
        Nt_tot=8,
        type_BH_stator=0,
        type_BH_rotor=0,
        nb_worker=2,
    )
    case().check_variants({"mag.Tem": 1e-5, "mag.B": 1e-5})
