import sys

from PySide6 import QtWidgets

from pyleecan.gui.dialog.d_machine_setup.sw_pole.pw_slot61.pw_slot61 import PWSlot61
from pyleecan.machine.lam_slot_wind import LamSlotWind
from pyleecan.slot.slot_w61 import SlotW61
from tests.src_pyleecan.gui import incomplete  # Set unit as [m]


class TestPWSlot61:
    """Test that the widget PWSlot61 behave like it should."""

    @classmethod
    def setup_class(cls):
        """Start the app for the test."""
        print("\nStart Test TestPWSlot61")
        if not QtWidgets.QApplication.instance():
            cls.app = QtWidgets.QApplication(sys.argv)
        else:
            cls.app = QtWidgets.QApplication.instance()

    @classmethod
    def teardown_class(cls):
        """Exit the app after the test."""
        cls.app.quit()

    def setup_method(self):
        """Run at the beginning of every test to setup the gui."""

        self.test_obj = LamSlotWind(Rint=0.1, Rext=0.2)
        self.test_obj.slot = SlotW61(
            H0=0.10,
            H1=0.11,
            H2=0.12,
            W0=0.13,
            W1=0.14,
            W2=0.15,
            H3=0.16,
            H4=0.17,
            W3=0.18,
        )
        self.widget = PWSlot61(self.test_obj)

    def test_init(self):
        """Check that the Widget spinbox initialise to the lamination value."""

        assert self.widget.lf_H0.value() == 0.10
        assert self.widget.lf_H1.value() == 0.11
        assert self.widget.lf_H2.value() == 0.12
        assert self.widget.lf_W0.value() == 0.13
        assert self.widget.lf_W1.value() == 0.14
        assert self.widget.lf_W2.value() == 0.15
        assert self.widget.lf_H3.value() == 0.16
        assert self.widget.lf_H4.value() == 0.17
        assert self.widget.lf_W3.value() == 0.18

    def test_out(self):
        """Checking output."""
        self.test_obj = LamSlotWind(
            Rint=0, Rext=0.1325, is_internal=True, is_stator=False, L1=0.9
        )
        self.test_obj.slot = SlotW61(
            Zs=12,
            W0=15e-3,
            W1=35e-3,
            W2=12.5e-3,
            H0=15e-3,
            H1=20e-3,
            H2=25e-3,
            H3=1e-3,
            H4=2e-3,
            W3=3e-3,
        )
        self.widget = PWSlot61(self.test_obj)
        assert self.widget.out_slot_height.text() == "Slot height: 0.05994 [m]"
        assert self.widget.out_tooth_width.isHidden()

    def test_check(self):
        """Check that the check is working correctly."""

        self.test_obj = LamSlotWind(Rint=0.7, Rext=0.5)
        self.test_obj.slot = incomplete(
            SlotW61,
            H0=None,
            H1=0.11,
            H2=0.12,
            W0=0.13,
            W1=0.14,
            W2=0.15,
            H3=0.16,
            H4=0.17,
            W3=0.18,
        )
        self.widget = PWSlot61(self.test_obj)
        assert self.widget.check(self.test_obj) == "You must set H0 !"
        self.test_obj.slot = incomplete(
            SlotW61,
            H0=0.10,
            H1=None,
            H2=0.12,
            W0=0.13,
            W1=0.14,
            W2=0.15,
            H3=0.16,
            H4=0.17,
            W3=0.18,
        )
        assert self.widget.check(self.test_obj) == "You must set H1 !"
        self.test_obj.slot = incomplete(
            SlotW61,
            H0=0.10,
            H1=0.11,
            H2=None,
            W0=0.13,
            W1=0.14,
            W2=0.15,
            H3=0.16,
            H4=0.17,
            W3=0.18,
        )
        assert self.widget.check(self.test_obj) == "You must set H2 !"
        self.test_obj.slot = incomplete(
            SlotW61,
            H0=0.10,
            H1=0.11,
            H2=0.12,
            W0=None,
            W1=0.14,
            W2=0.15,
            H3=0.16,
            H4=0.17,
            W3=0.18,
        )
        assert self.widget.check(self.test_obj) == "You must set W0 !"
        self.test_obj.slot = incomplete(
            SlotW61,
            H0=0.10,
            H1=0.11,
            H2=0.12,
            W0=0.13,
            W1=None,
            W2=0.15,
            H3=0.16,
            H4=0.17,
            W3=0.18,
        )
        assert self.widget.check(self.test_obj) == "You must set W1 !"
        self.test_obj.slot = incomplete(
            SlotW61,
            H0=0.10,
            H1=0.11,
            H2=0.12,
            W0=0.13,
            W1=0.14,
            W2=None,
            H3=0.16,
            H4=0.17,
            W3=0.18,
        )
        assert self.widget.check(self.test_obj) == "You must set W2 !"
        self.test_obj.slot = incomplete(
            SlotW61,
            H0=0.10,
            H1=0.11,
            H2=0.12,
            W0=0.13,
            W1=0.14,
            W2=0.15,
            H3=None,
            H4=0.17,
            W3=0.18,
        )
        assert self.widget.check(self.test_obj) == "You must set H3 !"
        self.test_obj.slot = incomplete(
            SlotW61,
            H0=0.10,
            H1=0.11,
            H2=0.12,
            W0=0.13,
            W1=0.14,
            W2=0.15,
            H3=0.16,
            H4=None,
            W3=0.18,
        )
        assert self.widget.check(self.test_obj) == "You must set H4 !"
        self.test_obj.slot = incomplete(
            SlotW61,
            H0=0.10,
            H1=0.11,
            H2=0.12,
            W0=0.13,
            W1=0.14,
            W2=0.15,
            H3=0.16,
            H4=0.17,
            W3=None,
        )
        assert self.widget.check(self.test_obj) == "You must set W3 !"

        self.test_obj.slot = SlotW61(
            H0=0.10,
            H1=0.11,
            H2=0.912,
            W0=0.13,
            W1=0.14,
            W2=0.12,
            H3=0.16,
            H4=0.17,
            W3=0.00000158,
        )
        assert (
            self.widget.check(self.test_obj)
            == "The slot height is greater than the lamination !"
        )
