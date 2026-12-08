"""Drawing of the machines in FEMM (femm_pyleecan.draw_machine).

The topologies drawn (closed slots, air gap winding, north and south poles, notches with keys, bores, ring magnets,
wound rotor...), each simulated on its symmetry and on the whole machine (the same air gap flux density), the
laminations copied (fast draw) or drawn whole, a rotor read from a DXF file, a FEMM model imported.
"""

import sys
from os.path import join

import numpy as np
import pytest

from pyleecan import load_machine, load_material
from pyleecan.geometry.segment import Segment
from pyleecan.machine.bore_flower import BoreFlower
from pyleecan.machine.bore_ud import BoreUD
from pyleecan.machine.cond_type11 import CondType11
from pyleecan.machine.dxf_import import DXFImport
from pyleecan.machine.lam_hole_ns import LamHoleNS
from pyleecan.machine.lam_slot_mag_ns import LamSlotMagNS
from pyleecan.machine.lam_slot_wind import LamSlotWind
from pyleecan.machine.machine import Machine
from pyleecan.machine.machine_dfim import MachineDFIM
from pyleecan.machine.notch_even_dist import NotchEvenDist
from pyleecan.machine.winding import Winding
from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.op_dq import OPdq
from pyleecan.simulation.op_dqf import OPdqf
from pyleecan.slot.slot_circ import SlotCirc
from pyleecan.slot.slot_m10 import SlotM10
from pyleecan.slot.slot_m11 import SlotM11
from pyleecan.slot.slot_m18 import SlotM18
from pyleecan.slot.slot_m18_2 import SlotM18_2
from pyleecan.slot.slot_w11 import SlotW11
from pyleecan.slot.slot_w14 import SlotW14
from pyleecan.slot.slot_w21 import SlotW21
from pyleecan.slot.slot_w22 import SlotW22
from pyleecan.slot.slot_w23 import SlotW23
from pyleecan.slot.slot_w25 import SlotW25
from pyleecan.slot.slot_w29 import SlotW29
from pyleecan.slot.ventilation_circ import VentilationCirc
from pyleecan.slot.ventilation_polar import VentilationPolar
from pyleecan.use_case import UseCaseSimu
from pyleecan.use_case.reference import relative_error
from tests.data import REPO_DIR, TEST_DATA_DIR

sys.path.insert(0, str(REPO_DIR / "tools" / "femm"))

from fem_file import read_fem

SYMMETRY = {"full": {"mag": {"is_periodicity_a": False}}, "periodic": {}}
"""Variants of the symmetry: the whole machine (the reference), its angular periodicity"""

RADIAL = "mag.B.components.radial"
"""Radial air gap flux density, compared within the accuracy of the meshes (each mesh of its own: a few percent
where the field varies fast; the tangential component, small, more)"""


def femm_case(name, machine, axes, *, op=None, Nt_tot=1, Na_tot=1024, **mag):
    """FEMM simulation of a machine and its variants.

    No load by default, B(H) curves of the laminations, angular periodicity, one time step.

    The keyword arguments replace the fields of MagFEMM given here.
    """
    mag = {
        "type_BH_stator": 0,
        "type_BH_rotor": 0,
        "is_periodicity_a": True,
        "is_periodicity_t": False,
    } | mag
    return UseCaseSimu(
        name=name,
        machines=[machine],
        input=InputCurrent(
            OP=op or OPdq(N0=1000, Id_ref=0, Iq_ref=0), Nt_tot=Nt_tot, Na_tot=Na_tot
        ),
        mag=MagFEMM(**mag),
        axes=axes,
    )


def closed_slot() -> Machine:
    """Toyota Prius with its slots closed by wedges of M400-50A."""
    machine = load_machine("Toyota_Prius")
    machine.stator.slot.wedge_mat = load_material("M400-50A")
    return machine


def lam_hole_ns() -> Machine:
    """Toyota Prius with a larger south hole, its first magnet of another material (LamHoleNS)."""
    prius = load_machine("Toyota_Prius")
    machine = prius.model_copy(deep=True)
    machine.rotor = LamHoleNS.from_object(prius.rotor)
    machine.rotor.hole_north = prius.rotor.hole
    machine.rotor.hole_south = [prius.rotor.hole[0].model_copy(deep=True)]
    machine.rotor.hole_south[0].H3 *= 2
    machine.rotor.hole_south[0].H2 *= 8
    magnet = machine.rotor.hole_south[0].magnet_0
    magnet.mat_type.name += "_2"
    magnet.mat_type.mag.mur_lin = 2
    return machine


def lam_slot_mag_ns() -> Machine:
    """Benchmark with a smaller south magnet of another material (LamSlotMagNS): no symmetry."""
    benchmark = load_machine("Benchmark")
    machine = benchmark.model_copy(deep=True)
    machine.rotor = LamSlotMagNS.from_object(benchmark.rotor)
    machine.rotor.magnet_north = benchmark.rotor.magnet.model_copy(deep=True)
    machine.rotor.magnet_south = benchmark.rotor.magnet.model_copy(deep=True)
    machine.rotor.slot_south = benchmark.rotor.slot.model_copy(deep=True)
    machine.rotor.slot_south.H1 /= 2
    machine.rotor.slot_south.W1 /= 2
    machine.rotor.magnet_south.mat_type.name += "_2"
    machine.rotor.magnet_south.mat_type.mag.mur_lin = 2
    return machine


def notch_key(kind) -> Machine:
    """Benchmark with thinner magnets and notches filled by keys.

    In the air gap, inside the rotor, two kinds of keys (no symmetry), no key on the axis Ox.
    """
    machine = load_machine("Benchmark")
    slot = machine.rotor.slot
    slot.W1 /= 2
    slot.W0 /= 2
    steel = load_material("Steel1")
    M400 = load_material("M400-50A")

    # Keys of the rotor (between the magnets) and of the stator (in the teeth)
    if kind == "air gap":
        steel_2 = steel.model_copy(deep=True)
        steel_2.name = "Steel2"
        steel_2.mag.mur_lin /= 2
        rotor = [
            (
                0,
                steel,
                SlotM11(H1=slot.H1 * 1.2, H0=0, W1=slot.W1, W0=slot.W0, Zs=slot.Zs),
            )
        ]
        stator = [
            (
                0,
                steel_2,
                SlotM10(H1=4e-3, H0=3e-3, W1=5e-3, W0=5e-3, Zs=machine.stator.slot.Zs),
            )
        ]
    elif kind == "inner":
        rotor = [
            (
                0,
                steel,
                SlotM11(
                    H1=slot.H1 * 0.8, H0=slot.H1, W1=slot.W1, W0=slot.W0, Zs=slot.Zs
                ),
            )
        ]
        stator = [
            (
                0,
                steel,
                SlotM10(H1=2e-3, H0=3e-3, W1=5e-3, W0=5e-3, Zs=machine.stator.slot.Zs),
            )
        ]
    elif kind == "two keys":
        rotor = [
            (
                0,
                load_material("M270-35A"),
                SlotM11(
                    H1=slot.H1 * 0.8, H0=0, W1=slot.W1, W0=slot.W0, Zs=slot.Zs // 2
                ),
            ),
            (
                2 * np.pi / slot.Zs,
                M400,
                SlotM11(
                    H1=slot.H1 * 1.2, H0=0, W1=slot.W1, W0=slot.W0, Zs=slot.Zs // 2
                ),
            ),
        ]
        stator = []
    else:  # No key on the axis Ox, a notch only
        rotor = [
            (0, None, SlotM11(H1=0, H0=slot.H1 * 0.5, W1=0, W0=slot.W0, Zs=2)),
            (
                2 * np.pi / slot.Zs,
                M400,
                SlotM11(H1=slot.H1 * 1.2, H0=0, W1=slot.W1, W0=slot.W0, Zs=2),
            ),
        ]
        Zs = machine.stator.slot.Zs
        stator = [
            (
                2 * np.pi / Zs,
                M400,
                SlotM10(H1=4e-3, H0=3e-3, W1=5e-3, W0=5e-3, Zs=Zs // 2),
            )
        ]
    for lam, notches in ((machine.rotor, rotor), (machine.stator, stator)):
        for *_, shape in notches:
            shape.is_bore = True
        lam.notch = [
            NotchEvenDist(alpha=alpha, key_mat=key_mat, notch_shape=shape)
            for alpha, key_mat, shape in notches
        ]
    return machine


def bore(is_notch_on_axis=False) -> Machine:
    """Toyota Prius with a flower rotor bore and a hexagonal stator bore.

    The rotor bore with its notches (intersected), the stator bore hexagonal (connected); is_notch_on_axis: another
    notch on the symmetry line.
    """
    machine = load_machine("Toyota_Prius")
    machine.stator.slot.H0 *= 4
    machine.stator.Rint *= 1.1
    machine.stator.Rext *= 1.05
    machine.rotor.hole[0].H1 *= 3

    # Rotor bore: flower, merged with the notches by intersection
    machine.rotor.bore = BoreFlower(
        N=8, Rarc=machine.rotor.Rext * 0.55, alpha=np.pi / 8, type_merge_slot=1
    )
    Zr, W0, H0 = (
        machine.rotor.hole[0].Zh,
        machine.stator.slot.W0,
        machine.stator.slot.H0 / 4,
    )
    machine.rotor.notch = [
        NotchEvenDist(
            alpha=np.pi / 8, notch_shape=SlotCirc(Zs=Zr, W0=W0 * 5, H0=H0 * 5)
        )
    ]
    if is_notch_on_axis:
        machine.rotor.notch.append(
            NotchEvenDist(alpha=0, notch_shape=SlotM10(Zs=Zr, W0=W0 * 5, H0=H0 * 7.5))
        )

    # Stator bore: hexagonal sides by group of 6 slots, merged with the slots by connection
    Rbo, Zs = machine.stator.Rint, machine.stator.slot.Zs
    step = 2 * np.pi / (Zs / 6)
    corners = [
        Rbo * np.exp(1j * angle)
        for angle in np.arange(0, 2 * np.pi + step / 4, step / 2)
    ]
    lines = [
        Segment(begin=begin, end=end)
        for begin, end in zip(corners[:-1], corners[1:], strict=True)
    ]
    machine.stator.bore = BoreUD(line_list=lines, sym=8, type_merge_slot=0)
    return machine


def vents_and_notches() -> Machine:
    """SPMSM_015 (9 symmetries) with ventilation ducts and notches on the symmetry lines of its laminations."""
    machine = load_machine("SPMSM_015")
    stator, rotor = machine.stator, machine.rotor

    # Ducts of each lamination: one row on the symmetry lines, one just before them
    for lam, cls, diameter in (
        (stator, VentilationCirc, 4),
        (rotor, VentilationPolar, 6),
    ):
        Hy, Rmid = lam.comp_height_yoke(), lam.comp_radius_mid_yoke()
        Zh = lam.slot.Zs * 2
        width = {"W1": np.pi / Zh * 0.5} if cls is VentilationPolar else {}
        lam.axial_vent = [
            cls(Zh=Zh, Alpha0=0, D0=Hy / diameter, H0=Rmid - Hy / 4, **width),
            cls(
                Zh=Zh,
                Alpha0=2 * np.pi / Zh * 0.9,
                D0=Hy / diameter,
                H0=Rmid + Hy / 4,
                **width,
            ),
        ]

    # Notches of the bores: on the symmetry line (stator), just after it (rotor)
    W0, H0 = stator.slot.W0, stator.slot.H0
    stator.notch = [
        NotchEvenDist(
            alpha=0, notch_shape=SlotCirc(Zs=stator.slot.Zs, W0=W0 * 0.7, H0=H0 * 0.8)
        )
    ]
    notch = SlotCirc(Zs=rotor.slot.Zs, W0=W0 * 0.1, H0=rotor.comp_height_yoke() * 0.05)
    rotor.notch = [NotchEvenDist(alpha=0.001, notch_shape=notch)]
    return machine


def hole_ud() -> Machine:
    """Toyota Prius with its holes converted to user-defined holes (HoleUD: surfaces and magnetization angles)."""
    machine = load_machine("Toyota_Prius")
    rotor = machine.rotor
    rotor.hole[0] = rotor.hole[0].convert_to_UD(
        lam=rotor, lam_label=rotor.get_label(machine=machine)
    )
    return machine


def ring_magnet() -> Machine:
    """SPMSM_001 with a ring magnet (SlotM18)."""
    machine = load_machine("SPMSM_001")
    machine.rotor.slot = SlotM18.from_object(machine.rotor.slot)
    return machine


def ring_magnet_2() -> Machine:
    """SPMSM_001 with two ring magnets (SlotM18_2).

    The bore one with half the permeability and a quarter of the remanent flux density.
    """
    machine = load_machine("SPMSM_001")
    H0 = machine.rotor.slot.H0
    machine.rotor.slot = SlotM18_2.from_object(machine.rotor.slot)
    machine.rotor.slot.H0_bore = machine.rotor.Rext - machine.rotor.Rint - H0
    machine.rotor.slot.H0_gap = H0
    machine.rotor.Rext = machine.rotor.Rint
    mag = machine.rotor.magnet.mat_type.mag
    machine.rotor.mur_lin_matrix = np.ones((2, 1, 8)) * mag.mur_lin
    machine.rotor.mur_lin_matrix[0, 0, :] = mag.mur_lin / 2
    machine.rotor.Brm20_matrix = np.ones((2, 1, 8)) * mag.Brm20
    machine.rotor.Brm20_matrix[0, 0, :] = mag.Brm20 / 4
    return machine


def dfim(slot) -> Machine:
    """DFIM with the same slot at the stator and the rotor, double layer windings."""
    M400 = load_material("M400-50A")
    machine = MachineDFIM(name=type(slot).__name__, shaft=None, frame=None)
    machine.stator = LamSlotWind(
        L1=0.85, Rint=0.2, Rext=0.3, is_stator=True, is_internal=False, mat_type=M400
    )
    machine.rotor = LamSlotWind(
        L1=0.85, Rint=0.1, Rext=0.195, is_stator=False, is_internal=True, mat_type=M400
    )
    winding = Winding(
        qs=3, Nlayer=2, p=2, conductor=CondType11(cond_mat=load_material("Copper1"))
    )
    for lam in (machine.stator, machine.rotor):
        lam.slot = slot.model_copy(deep=True)
        lam.winding = winding.model_copy(deep=True)
    return machine


TOPOLOGIES = {
    "closed slot": (closed_slot, None, {}),
    "air gap winding": (
        lambda: load_machine("slotless_M18"),
        OPdq(N0=1200, Id_ref=-80, Iq_ref=-80),
        {},
    ),
    "multiple windings": (
        lambda: load_machine("SPMSM_LamSlotMultiWind"),
        None,
        {"is_fast_draw": False},
    ),
    "north and south holes": (lam_hole_ns, None, {}),
    "user-defined holes": (hole_ud, OPdq(N0=2000, Id_ref=-100, Iq_ref=200), {}),
    "wound rotor": (
        lambda: load_machine("Renault_Zoe"),
        OPdqf(N0=3000, Id_ref=0, Iq_ref=70, If_ref=10),
        {},
    ),
    "keys in the air gap": (lambda: notch_key("air gap"), None, {}),
    "keys inside the rotor": (lambda: notch_key("inner"), None, {}),
    "no key on Ox": (lambda: notch_key("no cut"), None, {}),
    "bores": (bore, None, {}),
    "bores, notch on the symmetry line": (
        lambda: bore(is_notch_on_axis=True),
        None,
        {},
    ),
    "vents and notches on the symmetry lines": (
        vents_and_notches,
        OPdq(N0=1000, Id_ref=-135, Iq_ref=114),
        {},
    ),
    "ring magnet": (ring_magnet, OPdq(N0=1000, Id_ref=-135, Iq_ref=114), {}),
    "two ring magnets": (ring_magnet_2, OPdq(N0=1000, Id_ref=-135, Iq_ref=114), {}),
    "spoke magnets (LSRPM)": (lambda: load_machine("LSRPM_001"), None, {}),
    "IPMSM_xxx": (
        lambda: load_machine("IPMSM_xxx"),
        OPdq(N0=3000, Id_ref=-100, Iq_ref=150),
        {},
    ),
}
"""Topologies drawn on their symmetry and whole: machine, operating point (no load: None), MagFEMM fields"""


@pytest.mark.femm
@pytest.mark.parametrize("topology", TOPOLOGIES)
def test_symmetry(topology):
    """The air gap flux density of the symmetry of the machine is the one of the whole machine."""
    build, op, mag = TOPOLOGIES[topology]
    result = femm_case(topology, build(), {"symmetry": SYMMETRY}, op=op, **mag)()
    result.check_variants({RADIAL: 0.06})
    assert result.get_output("full").mag.B.components["radial"].values.std() > 0.1


@pytest.mark.femm
def test_whole_machine_bore():
    """The whole machine: the bore of the rotor keeps its boundary condition (A = 0) on all its arcs.

    The shaft (not meshed) was drawn as a circle over the bore of the lamination: two of its eight arcs replaced
    the ones of the lamination without boundary condition, the field of the spoke magnets of LSRPM_001 then not
    periodic (0.2 T between its quarters).
    """
    case = femm_case("bore", "LSRPM_001", {}, is_periodicity_a=False)
    output = case().output
    fem = read_fem(output.simu.mag.get_path_save_fem(output))
    arcs = fem.lines_on_circle(output.simu.machine.rotor.Rint)
    assert len(arcs) == 8
    assert {line.boundary for line in arcs} == {"bc_A0"}
    # Periodic but the cut of the sliding band (its nodes at 0 and 180 deg)
    errors = fem.periodicity_errors(4)
    assert all("r = 50.2" in error or "r = 50.4" in error for error in errors)


@pytest.mark.femm
@pytest.mark.parametrize("topology", ["two keys", "north and south magnets"])
def test_no_symmetry(topology):
    """A machine without symmetry, angular periodicity asked: the whole machine drawn."""
    machine = notch_key("two keys") if topology == "two keys" else lam_slot_mag_ns()
    assert machine.comp_periodicity_spatial() == (1, False)
    result = femm_case(topology, machine, {})()
    assert result.output.mag.B.components["radial"].values.std() > 0.1


SLOTS = [
    SlotW22(Zs=12, W0=np.pi / 24, W2=np.pi / 12, H0=10e-3, H2=50e-3),
    SlotW11(Zs=12, W0=10e-3, H0=20e-3, H1=0, W1=40e-3, W2=40e-3, R1=4e-3, H2=50e-3),
    SlotW14(Zs=12, W0=10e-3, H0=20e-3, H1=0, W3=20e-3, H3=50e-3),
    SlotW21(Zs=12, W0=10e-3, H0=20e-3, H1=0, W1=40e-3, W2=40e-3, H2=50e-3),
    SlotW22(
        Zs=12, W0=np.pi / 12, W2=np.pi / 12, H0=0, H2=50e-3
    ),  # Winding lines on the slot opening
    SlotW23(Zs=12, W0=10e-3, H0=20e-3, H1=0, W1=40e-3, W2=40e-3, H2=50e-3),
    SlotW25(Zs=12, W4=80e-3, H1=20e-3, W3=20e-3, H2=50e-3),
    SlotW29(Zs=12, W0=5e-3, W1=5e-3, W2=30e-3, H0=10e-3, H1=10e-3, H2=50e-3),
    SlotW29(
        Zs=12, W0=5e-3, W1=30e-3, W2=30e-3, H0=10e-3, H1=0, H2=50e-3
    ),  # H1 = 0, W1 = W2
]
"""Slots of the fast draw: double layer tangential windings, a winding line on a slot line"""


@pytest.mark.femm
@pytest.mark.parametrize("slot", SLOTS, ids=lambda slot: type(slot).__name__)
def test_fast_draw(slot):
    """A lamination drawn once and copied (is_fast_draw) gives the field of the one drawn whole.

    Meshed differently.

    A winding line on a slot line (SlotW22 with W0 < 0.75 W2) used to leave the copied winding surfaces open:
    FEMM selects the lines of a surface to copy by their middle, and selected only the longer slot line.
    """
    draw = {"whole": {"mag": {"is_fast_draw": False}}, "copied": {}}
    case = femm_case(
        "fast draw",
        dfim(slot),
        {"draw": draw},
        op=OPdq(N0=1200, Id_ref=0, Iq_ref=10),
        Na_tot=256,
        Kmesh_fineness=0.5,
    )
    result = case()
    result.check_variants({RADIAL: 0.05})
    assert result.get_output("whole").mag.B.components["radial"].values.std() > 0


@pytest.mark.femm
def test_import_dxf():
    """A rotor read from a DXF file gives the torque of the rotor of pyleecan.

    Its surfaces named, its boundary conditions; its lines differ a little next to the holes: the peaks of the air gap
    flux density by 10 %.
    """
    rotor_dxf = DXFImport(
        file_path=join(TEST_DATA_DIR, "prius_test.dxf").replace("\\", "/"),
        surf_dict={
            0.0546 + 0.0224j: "Rotor-0_Lamination",
            0.0763 + 0.00867j: "Rotor-0_HoleVoid_R0-T0-S0",
            0.0669 + 0.01668j: "Rotor-0_HoleMag_R0-T0-S0",
            0.0614 + 0.0254j: "Rotor-0_HoleVoid_R0-T1-S0",
            0.0591 + 0.03555j: "Rotor-0_HoleMag_R0-T1-S0",
            0.06009 + 0.0478j: "Rotor-0_HoleVoid_R0-T2-S0",
        },
        BC_list=[
            (0.0489 + 0.0489j, False, "bc_r1"),
            (0, True, "bc_A0"),
            (0.067, False, "bc_r1"),
        ],
    )
    rotor = {"pyleecan": {}, "DXF": {"mag": {"rotor_dxf": rotor_dxf}}}
    case = femm_case(
        "DXF",
        "Toyota_Prius",
        {"rotor": rotor},
        op=OPdq(N0=2000, Id_ref=-100, Iq_ref=200),
        Kgeo_fineness=0.75,
        is_fast_draw=False,
    )
    case().check_variants({"mag.Tem_av": 1e-3, RADIAL: 0.12})


@pytest.mark.femm
def test_hole_ud():
    """The holes of the Toyota Prius as user-defined holes give the same field at load.

    The same lines drawn, so the same mesh; their magnetization turned by 0.3 rad, another one.
    """
    machine = hole_ud()
    hole = machine.rotor.hole[0]
    assert type(hole).__name__ == "HoleUD"
    assert hole.Zh == 8 and set(hole.magnet_dict) == {"magnet_0", "magnet_1"}
    turned = hole.model_copy(deep=True)
    turned.magnetization_dict_offset = {
        name: offset + 0.3 for name, offset in hole.magnetization_dict_offset.items()
    }
    holes = {
        "HoleM50": {},
        "HoleUD": {"machine": {"rotor": {"hole": [hole]}}},
        "turned": {"machine": {"rotor": {"hole": [turned]}}},
    }
    case = femm_case(
        "HoleUD",
        "Toyota_Prius",
        {"hole": holes},
        op=OPdq(N0=2000, Id_ref=-100, Iq_ref=200),
    )
    errors = case().compare_variants(["mag.Tem_av", RADIAL])
    assert errors["mag.Tem_av"]["HoleUD"] < 1e-9
    assert errors[RADIAL]["HoleUD"] < 1e-9
    assert errors[RADIAL]["turned"] > 0.03


@pytest.mark.femm
def test_import_model():
    """A FEMM model saved by a simulation, imported with its FEMM_dict, gives the same results (nothing drawn)."""
    case = femm_case(
        "import",
        "IPMSM_xxx",
        {},
        op=OPdq(N0=3000, Id_ref=-100, Iq_ref=150),
        Nt_tot=2,
        type_BH_stator=2,
        type_BH_rotor=2,
    )
    output = case().output
    case.mag.import_file = output.simu.mag.get_path_save_fem(output)
    case.mag.FEMM_dict_enforced = output.mag.internal.FEMM_dict
    imported = case().output
    for name in ("Tem", "B"):
        expected, value = getattr(output.mag, name), getattr(imported.mag, name)
        if name == "B":
            expected, value = expected.components["radial"], value.components["radial"]
        assert relative_error(value.values, expected.values) < 1e-3
