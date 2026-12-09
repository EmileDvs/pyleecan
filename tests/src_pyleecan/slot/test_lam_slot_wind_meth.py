import pytest

from pyleecan.machine.cond_type12 import CondType12
from pyleecan.machine.lam_slot import LamSlot
from pyleecan.machine.lam_slot_wind import LamSlotWind
from pyleecan.machine.winding import Winding
from pyleecan.slot.slot_w22 import SlotW22


class TestLamSlotWind:
    """Test that the methods of LamSlotWind behave like it should."""

    @pytest.fixture
    def setup(self):
        """Run at the beginning of every test to setup the gui."""

        return LamSlotWind(
            Rint=0.2,
            Rext=0.5,
            is_internal=True,
            is_stator=False,
            L1=0.95,
            Nrvd=1,
            Wrvd=0.05,
        )

    def test_get_name_phase(self, setup):
        """Check that the get_name_phase function can raise an error."""
        assert LamSlot.from_object(setup).get_name_phase() == []  # No winding

        setup.winding = Winding(Npcp=10, Ntcoil=11)

        assert setup.get_name_phase() == ["A", "B", "C"]

    def test_comp_output_geo(self, setup):
        """The surfaces of the slot and of its winding area."""
        setup.slot = SlotW22(Zs=12, H0=0.001, H2=0.01, W0=0.1, W2=0.2)
        setup.winding = Winding(
            qs=3, p=2, Nlayer=1, Npcp=1, Ntcoil=10, conductor=CondType12(Wwire=1e-3)
        )
        result = setup.comp_output_geo()
        assert result.S_slot == pytest.approx(setup.slot.comp_surface(lam=setup))
        assert result.S_slot_wind == pytest.approx(
            setup.slot.comp_surface_active(lam=setup)
        )
        assert 0 < result.S_slot_wind < result.S_slot
