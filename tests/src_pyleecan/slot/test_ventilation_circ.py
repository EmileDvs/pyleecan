import pytest

from pyleecan._core.errors import CircleBuildGeometryError
from pyleecan.machine.lamination import Lamination
from pyleecan.slot.ventilation_circ import VentilationCirc

"""unittest for VentilationCirc"""


class Test_VentilationCirc:
    @pytest.fixture
    def lam(self):
        """Run at the beginning of every test to setup the VentilationCirc."""
        test_obj = VentilationCirc(Zh=8, Alpha0=0, D0=5e-3, H0=40e-3)
        return Lamination(is_stator=True, axial_vent=[test_obj])

    @pytest.fixture
    def vent(self, lam):
        return lam.axial_vent[0]

    def test_build_geometry_errors(self, vent, lam):
        """Test that build_geometry can raise some errors."""
        with pytest.raises(CircleBuildGeometryError):
            vent.build_geometry(alpha="dz", lam=lam)
        with pytest.raises(CircleBuildGeometryError):
            vent.build_geometry(alpha=1, delta="dz", lam=lam)

    def test_build_geometry(self, vent, lam):
        """Test that build_geometry works."""
        result = vent.build_geometry(lam=lam)

        assert len(result) == 1
