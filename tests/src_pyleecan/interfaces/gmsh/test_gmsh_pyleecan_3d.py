from os.path import join

import pytest

try:
    from pyleecan.interfaces.gmsh.gmsh_pyleecan import gmsh_pyleecan
except ImportError:
    gmsh_pyleecan = ImportError

from numpy import linspace, pi

from pyleecan.machine.lam_slot_multi import LamSlotMulti
from pyleecan.machine.lam_slot_wind import LamSlotWind
from pyleecan.machine.notch_even_dist import NotchEvenDist
from pyleecan.slot.slot_w10 import SlotW10
from pyleecan.slot.slot_w22 import SlotW22


@pytest.mark.gmsh
def test_slot_10(tmp_path):
    """Check generation of the 3D mesh of Slot 10 with gmsh."""
    if isinstance(gmsh_pyleecan, ImportError):
        raise ImportError("Fail to import gen_3D_mesh (gmsh package missing)")

    # SetUp
    stator = LamSlotWind(
        Rint=0.1325,
        Rext=0.2,
        Nrvd=0,
        L1=0.35,
        Kf1=0.95,
        is_internal=False,
        is_stator=True,
    )

    stator.slot = SlotW10(
        Zs=36, H0=1e-3, H1=1.5e-3, H2=30e-3, W0=12e-3, W1=14e-3, W2=12e-3
    )
    gmsh_pyleecan.gen_3D_mesh(
        lamination=stator,
        save_path=join(tmp_path, "Lamination.msh"),
        mesh_size=5e-3,
        Nlayer=20,
        display=False,
        # Not the sizes of the gmsh options of the user (~/.gmsh-options)
        options={"Mesh.MeshSizeMin": 5e-3, "Mesh.MeshSizeMax": 5e-3},
    )

    # Check the mesh file: its nodes and elements
    text = (tmp_path / "Lamination.msh").read_text()
    assert "$Nodes" in text and "$Elements" in text


def z_extent(path):
    """Extent of the nodes of a mesh file along z (the extrusion) [m]."""
    # Local import: meshio of the extra "mesh"
    import meshio

    points = meshio.read(path).points
    return points[:, 2].max() - points[:, 2].min()


@pytest.mark.gmsh
def test_user_mesh_dict(tmp_path):
    """3D mesh of a lamination with the number of elements of each line given (user_mesh_dict): extruded along L1.

    Figure 10 of the ICEM 2020 paper of pyleecan.
    """
    if isinstance(gmsh_pyleecan, ImportError):
        raise ImportError("Fail to import gen_3D_mesh (gmsh package missing)")
    stator = LamSlotWind(
        Rint=0.1325,
        Rext=0.2,
        Nrvd=0,
        L1=0.35,
        Kf1=0.95,
        is_internal=False,
        is_stator=True,
    )
    stator.slot = SlotW10(
        Zs=36, H0=1e-3, H1=1.5e-3, H2=30e-3, W0=12e-3, W1=14e-3, W2=12e-3
    )

    # Number of elements on each line of the lamination
    mesh_dict = {
        "0": 5,
        "1": 5,
        "2": 5,
        "3": 2,
        "4": 8,
        "5": 1,
        "6": 1,
        "7": 1,
        "8": 2,
        "9": 2,
        "10": 1,
        "11": 1,
    }
    mesh_dict |= {"12": 1, "13": 8, "14": 2}
    path = tmp_path / "mesh_dict.msh"
    gmsh_pyleecan.gen_3D_mesh(
        lamination=stator,
        save_path=str(path),
        mesh_size=7e-3,
        user_mesh_dict=mesh_dict,
        is_rect=True,
        Nlayer=18,
        display=False,
    )
    assert z_extent(path) == pytest.approx(stator.L1, rel=1e-6)


@pytest.mark.gmsh
def test_slot_multi_symmetry(tmp_path):
    """3D mesh of a quarter of a LamSlotMulti rotor (two slot shapes alternating, notches): extruded along L1.

    Figure 11 of the ICEM 2020 paper of pyleecan.
    """
    if isinstance(gmsh_pyleecan, ImportError):
        raise ImportError("Fail to import gen_3D_mesh (gmsh package missing)")
    rotor = LamSlotMulti(
        Rint=0.2, Rext=0.7, is_internal=True, is_stator=False, L1=0.9, Nrvd=2, Wrvd=0.05
    )

    # Alternate 4 SlotW10 and 4 SlotW22, evenly spread, with 4 notches
    Zs = 8
    slot_10 = SlotW10(
        Zs=Zs, W0=50e-3, H0=30e-3, W1=100e-3, H1=30e-3, H2=100e-3, W2=120e-3
    )
    slot_22 = SlotW22(Zs=Zs, W0=pi / 12, H0=50e-3, W2=pi / 6, H2=125e-3)
    rotor.slot_list = [
        slot.model_copy(deep=True)
        for _ in range(Zs // 2)
        for slot in (slot_10, slot_22)
    ]
    rotor.alpha = linspace(0, 2 * pi, 8, endpoint=False) + pi / Zs
    notch_shape = SlotW10(
        Zs=Zs // 2, W0=40e-3, W1=40e-3, W2=40e-3, H0=0, H1=0, H2=25e-3
    )
    rotor.notch = [NotchEvenDist(notch_shape=notch_shape, alpha=2 * pi / Zs)]

    path = tmp_path / "slot_multi.msh"
    gmsh_pyleecan.gen_3D_mesh(
        lamination=rotor,
        save_path=str(path),
        sym=4,
        mesh_size=20e-3,
        Nlayer=20,
        display=False,
    )
    assert z_extent(path) == pytest.approx(rotor.L1, rel=1e-6)
