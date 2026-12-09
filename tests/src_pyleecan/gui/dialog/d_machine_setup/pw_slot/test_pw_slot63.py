import sys

from PySide6 import QtWidgets

from pyleecan.gui.dialog.d_machine_setup.sw_pole.pw_slot63.pw_slot63 import PWSlot63
from pyleecan.machine.lam_slot_wind import LamSlotWind
from pyleecan.slot.slot_w63 import SlotW63
from tests.src_pyleecan.gui import incomplete  # Set unit as [m]


class TestPWSlot63:
    """Test that the widget PWSlot63 behave like it should."""

    @classmethod
    def setup_class(cls):
        """Start the app for the test."""
        print("\nStart Test TestPWSlot63")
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
        self.test_obj.slot = SlotW63(
            H0=0.10,
            H1=0.11,
            H2=0.12,
            W0=0.13,
            W1=0.14,
            W2=0.15,
        )
        self.widget = PWSlot63(self.test_obj)

    def test_init(self):
        """Check that the Widget spinbox initialise to the lamination value."""

        assert self.widget.lf_H0.value() == 0.10
        assert self.widget.lf_H1.value() == 0.11
        assert self.widget.lf_H2.value() == 0.12
        assert self.widget.lf_W0.value() == 0.13
        assert self.widget.lf_W1.value() == 0.14
        assert self.widget.lf_W2.value() == 0.15

    def test_out(self):
        """Checking output."""
        self.test_obj = LamSlotWind(
            Rint=0, Rext=0.135, is_internal=True, is_stator=False, L1=0.9
        )
        self.test_obj.slot = SlotW63(
            Zs=12,
            H0=30e-3,
            W0=30e-3,
            H1=0.78539,
            W1=80e-3,
            H2=40e-3,
            W2=15e-3,
        )

        self.widget = PWSlot63(self.test_obj)
        assert self.widget.out_slot_height.text() == "Slot height: 0.09126 [m]"
        assert self.widget.out_tooth_width.isHidden()

    def test_check(self):
        """Check that the check is working correctly."""

        self.test_obj = LamSlotWind(Rint=0.7, Rext=0.5)
        self.test_obj.slot = incomplete(
            SlotW63,
            H0=None,
            H1=0.11,
            H2=0.12,
            W0=0.13,
            W1=0.14,
            W2=0.15,
        )
        self.widget = PWSlot63(self.test_obj)
        assert self.widget.check(self.test_obj) == "You must set H0 !"
        self.test_obj.slot = incomplete(
            SlotW63,
            H0=0.10,
            H1=None,
            H2=0.12,
            W0=0.13,
            W1=0.14,
            W2=0.15,
        )
        assert self.widget.check(self.test_obj) == "You must set H1 !"
        self.test_obj.slot = incomplete(
            SlotW63,
            H0=0.10,
            H1=0.11,
            H2=None,
            W0=0.13,
            W1=0.14,
            W2=0.15,
        )
        assert self.widget.check(self.test_obj) == "You must set H2 !"
        self.test_obj.slot = incomplete(
            SlotW63,
            H0=0.10,
            H1=0.11,
            H2=0.12,
            W0=None,
            W1=0.14,
            W2=0.15,
        )
        assert self.widget.check(self.test_obj) == "You must set W0 !"
        self.test_obj.slot = incomplete(
            SlotW63,
            H0=0.10,
            H1=0.11,
            H2=0.12,
            W0=0.13,
            W1=None,
            W2=0.15,
        )
        assert self.widget.check(self.test_obj) == "You must set W1 !"
        self.test_obj.slot = incomplete(
            SlotW63,
            H0=0.10,
            H1=0.11,
            H2=0.12,
            W0=0.13,
            W1=0.14,
            W2=None,
        )
        assert self.widget.check(self.test_obj) == "You must set W2 !"

        self.test_obj.slot = SlotW63(
            H0=0.50,
            H1=0.11,
            H2=0.12,
            W0=0.13,
            W1=0.14,
            W2=0.12,
        )
        assert (
            self.widget.check(self.test_obj)
            == "The slot height is greater than the lamination !"
        )

        self.test_obj.slot = SlotW63(
            H0=70e-3,
            W0=50e-3,
            H1=30e-3,
            W1=20e-3,
            W2=15e-3,
            H2=60e-3,
        )
        assert self.widget.check(self.test_obj) == "You must have W1 > W0"
