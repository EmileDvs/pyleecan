import pytest

from pyleecan import library_path
from pyleecan._core.io.load import load
from pyleecan.geometry.surf_line import SurfLine
from pyleecan.slot.hole_ud import HoleUD

mach_path = library_path("machine", "Toyota_Prius")
Toyota_Prius = load(mach_path)

surf_list = Toyota_Prius.rotor.hole[0].build_geometry(
    lam=Toyota_Prius.rotor,
    lam_label=Toyota_Prius.rotor.get_label(machine=Toyota_Prius),
)
magnet_dict = {
    "magnet_0": Toyota_Prius.rotor.hole[0].magnet_0,
    "magnet_1": Toyota_Prius.rotor.hole[0].magnet_1,
}

HUD = HoleUD(Zh=4, surf_list=surf_list, magnet_dict=magnet_dict)

IPMSM_B = Toyota_Prius.model_copy(deep=True)
IPMSM_B.rotor.hole[0] = HUD

surf_list = Toyota_Prius.rotor.hole[0].build_geometry(
    lam=Toyota_Prius.rotor,
    lam_label=Toyota_Prius.rotor.get_label(machine=Toyota_Prius),
)
magnet_dict = {
    "magnet_0": Toyota_Prius.rotor.hole[0].magnet_0,
    "magnet_1": Toyota_Prius.rotor.hole[0].magnet_1,
}
magnet_dict["magnet_0"].type_magnetization = 0
magnet_dict["magnet_1"].type_magnetization = 0
HUD2 = HoleUD(Zh=4, surf_list=surf_list, magnet_dict=magnet_dict)

IPMSM_C = Toyota_Prius.model_copy(deep=True)
IPMSM_C.rotor.hole[0] = HUD2
IPMSM_C.rotor.is_stator = True


class Test_HoleUD_meth:
    def test_comp_magnet_surface(self):
        """Check that the computation of the magnet surface."""
        exp = Toyota_Prius.rotor.hole[0].comp_surface_magnets(lam=Toyota_Prius.rotor)
        result = IPMSM_B.rotor.hole[0].comp_surface_magnets(lam=IPMSM_B.rotor)

        assert exp == pytest.approx(result, rel=0.01)

    def test_comp_surface(self):
        """Check that the computation of the slot surface is correct."""
        exp = Toyota_Prius.rotor.hole[0].comp_surface(lam=Toyota_Prius.rotor)
        result = IPMSM_B.rotor.hole[0].comp_surface(lam=IPMSM_B.rotor)

        assert exp == pytest.approx(result, rel=0.01)

    def test_build_geometry_mag(self):
        """Check that curve_list is correct and Parallel."""
        assert IPMSM_C.rotor.hole[0].magnet_dict["magnet_0"].type_magnetization == 0
        assert IPMSM_C.rotor.hole[0].magnet_dict["magnet_1"].type_magnetization == 0
        IPMSM_C.rotor.hole[0].magnet_dict["magnet_0"].type_magnetization = 1
        IPMSM_C.rotor.hole[0].magnet_dict["magnet_1"].type_magnetization = 1

        surf_list = IPMSM_C.rotor.hole[0].build_geometry(
            lam=IPMSM_C.rotor, lam_label=IPMSM_C.rotor.get_label(machine=IPMSM_C)
        )
        assert len(surf_list) == 5

        assert surf_list[0].label == "Stator-0_HoleVoid_R0-T0-S0"
        assert surf_list[1].label == "Stator-0_HoleMag_R0-T0-S0"
        assert surf_list[2].label == "Stator-0_HoleVoid_R0-T1-S0"
        assert surf_list[3].label == "Stator-0_HoleMag_R0-T1-S0"
        assert surf_list[4].label == "Stator-0_HoleVoid_R0-T2-S0"

        IPMSM_C.rotor.hole[0].magnet_dict["magnet_0"].type_magnetization = 0
        IPMSM_C.rotor.hole[0].magnet_dict["magnet_1"].type_magnetization = 0

    def test_build_geometry_no_mag(self):
        """Check that curve_list is correct (Remove magnet)."""
        assert IPMSM_B.rotor.hole[0].magnet_dict["magnet_0"] is not None
        assert IPMSM_B.rotor.hole[0].magnet_dict["magnet_1"] is not None
        IPMSM_B.rotor.hole[0].remove_magnet()
        assert IPMSM_B.rotor.hole[0].magnet_dict["magnet_0"] is None
        assert IPMSM_B.rotor.hole[0].magnet_dict["magnet_1"] is None

        surf_list = IPMSM_B.rotor.hole[0].build_geometry(
            lam=IPMSM_B.rotor, lam_label=IPMSM_B.rotor.get_label(machine=IPMSM_B)
        )

        assert len(surf_list) == 5
        for ii, surf in enumerate(surf_list):
            assert type(surf) is SurfLine
            assert surf.label == "Rotor-0_HoleVoid_R0-T" + str(ii) + "-S0"

        surf_list = IPMSM_C.rotor.hole[0].build_geometry(
            lam=IPMSM_C.rotor, lam_label=IPMSM_C.rotor.get_label(machine=IPMSM_C)
        )
        assert len(surf_list) == 5
        assert surf_list[0].label == "Stator-0_HoleVoid_R0-T0-S0"
        assert surf_list[1].label == "Stator-0_HoleMag_R0-T0-S0"
        assert surf_list[2].label == "Stator-0_HoleVoid_R0-T1-S0"
        assert surf_list[3].label == "Stator-0_HoleMag_R0-T1-S0"
        assert surf_list[4].label == "Stator-0_HoleVoid_R0-T2-S0"

    def test_comp_surface_magnet_id(self):
        """Check that ids are correct (Remove magnet)."""
        assert IPMSM_B.rotor.hole[0].comp_surface_magnet_id(0, lam=IPMSM_B.rotor) == 0
        surf_list = IPMSM_C.rotor.hole[0].surf_list
        for surf in surf_list:
            surf.label = ""
        assert IPMSM_C.rotor.hole[0].comp_surface_magnet_id(0, lam=IPMSM_C.rotor) == 0
