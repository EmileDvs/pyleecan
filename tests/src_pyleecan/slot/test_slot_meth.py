import pytest

from pyleecan import load_machine
from pyleecan.machine.lam_slot_wind import LamSlotWind
from pyleecan.slot.slot_w10 import SlotW10


class TestSlot:
    """Test that the methods of Slot behave like it should."""

    @pytest.fixture
    def setup(self):
        """Run at the beginning of every test to setup the gui."""

        return SlotW10(H0=0.10, H1=5.3, H2=0.12, W0=0.10, W1=0.14, W2=0.15)

    def test_is_outwards(self, setup):
        """Check that the is_outwards function can raise an error."""

        with pytest.raises(TypeError, match="'lam'"):
            setup.is_outwards()

        test_obj = LamSlotWind(Rint=0.1, Rext=0.2)
        test_obj.slot = setup
        assert not test_obj.slot.is_outwards(lam=test_obj)
        setup.check(lam=test_obj)

    def test_get_is_stator(self, setup):
        """Check that the get_is_stator function can raise an error."""

        with pytest.raises(TypeError, match="'lam'"):
            setup.get_is_stator()

        test_obj = LamSlotWind(Rint=0.1, Rext=0.2)
        test_obj.slot = setup
        assert test_obj.slot.get_is_stator(lam=test_obj)

    def test_get_Rbo(self, setup):
        """Check that the get_rbo function can raise an error."""

        with pytest.raises(TypeError, match="'lam'"):
            setup.get_Rbo()

        test_obj = LamSlotWind(Rint=0.1, Rext=0.2)
        test_obj.slot = setup
        assert test_obj.slot.get_Rbo(lam=test_obj) == 0.2


def test_comp_height_opening():
    """The opening of the Prius stator slot (SlotW11, no wedge) is its isthmus H0, measured radially."""
    stator = load_machine("Toyota_Prius").stator
    slot = stator.slot
    H_opening = slot.comp_height_opening(lam=stator)
    assert H_opening == pytest.approx(
        slot.comp_height(lam=stator) - slot.comp_height_active(lam=stator)
    )
    assert H_opening == pytest.approx(slot.H0, rel=0.01)
