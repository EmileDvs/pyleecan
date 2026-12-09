import sys

from PySide6 import QtWidgets

from pyleecan.gui.dialog.d_machine_setup.sm_hole_mag.p_hole_m50.p_hole_m50 import (
    PHoleM50,
)
from pyleecan.gui.dialog.d_mat_lib.d_mat_lib import LIB_KEY, MACH_KEY
from pyleecan.machine.lam_hole import LamHole
from pyleecan.material.material import Material
from pyleecan.slot.hole_m50 import HoleM50


class TestPHoleM50:
    """Test that the widget PHoleM50 behave like it should."""

    @classmethod
    def setup_class(cls):
        """Start the app for the test."""
        print("\nStart Test TestPHoleM50")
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

        self.test_obj = LamHole(Rint=0.1, Rext=0.2)
        self.test_obj.hole = list()
        self.test_obj.hole.append(
            HoleM50(
                H0=0.10,
                H1=0.11,
                H2=0.12,
                W0=0.13,
                W1=0.14,
                W2=0.15,
                H3=0.16,
                W3=0.17,
                H4=0.18,
                W4=0.19,
            )
        )
        self.test_obj.hole[0].magnet_0.mat_type.name = "Magnet3"
        self.test_obj.hole[0].magnet_1.mat_type.name = "Magnet2"

        self.material_dict = {LIB_KEY: list(), MACH_KEY: list()}
        self.material_dict[LIB_KEY] = [
            Material(name="Magnet1"),
            Material(name="Magnet2"),
            Material(name="Magnet3"),
        ]

        self.widget = PHoleM50(
            self.test_obj.hole[0], self.material_dict, lam=self.test_obj
        )

    def test_init(self):
        """Check that the Widget spinbox initialise to the lamination value."""

        assert self.widget.lf_H0.value() == 0.10
        assert self.widget.lf_H1.value() == 0.11
        assert self.widget.lf_H2.value() == 0.12
        assert self.widget.lf_W0.value() == 0.13
        assert self.widget.lf_W1.value() == 0.14
        assert self.widget.lf_W2.value() == 0.15
        assert self.widget.lf_H3.value() == 0.16
        assert self.widget.lf_W3.value() == 0.17
        assert self.widget.lf_H4.value() == 0.18
        assert self.widget.lf_W4.value() == 0.19
        # Check material
        assert not self.widget.w_mat_1.isHidden()
        assert self.widget.w_mat_1.c_mat_type.currentText() == "Magnet3"
        assert self.widget.w_mat_1.c_mat_type.currentIndex() == 2
        assert not self.widget.w_mat_2.isHidden()
        assert self.widget.w_mat_2.c_mat_type.currentText() == "Magnet2"
        assert self.widget.w_mat_2.c_mat_type.currentIndex() == 1

        self.test_obj.hole[0] = HoleM50(
            H0=0.20,
            H1=0.21,
            H2=0.22,
            W0=0.23,
            W1=0.24,
            W2=0.25,
            H3=0.26,
            W3=0.27,
            H4=0.28,
            W4=0.29,
        )
        self.widget = PHoleM50(
            self.test_obj.hole[0], self.material_dict, lam=self.test_obj
        )
        assert self.widget.lf_H0.value() == 0.20
        assert self.widget.lf_H1.value() == 0.21
        assert self.widget.lf_H2.value() == 0.22
        assert self.widget.lf_W0.value() == 0.23
        assert self.widget.lf_W1.value() == 0.24
        assert self.widget.lf_W2.value() == 0.25
        assert self.widget.lf_H3.value() == 0.26
        assert self.widget.lf_W3.value() == 0.27
        assert self.widget.lf_H4.value() == 0.28
        assert self.widget.lf_W4.value() == 0.29

    def test_set_material_0(self):
        """Check that you can change the material of magnet_0."""
        self.widget.w_mat_0.c_mat_type.setCurrentIndex(0)

        assert self.widget.w_mat_0.c_mat_type.currentText() == "Magnet1"
        self.widget.apply_draft()
        assert self.test_obj.hole[0].mat_void.name == "Magnet1"

        self.widget.w_mat_0.c_mat_type.setCurrentIndex(1)

        assert self.widget.w_mat_0.c_mat_type.currentText() == "Magnet2"
        self.widget.apply_draft()
        assert self.test_obj.hole[0].mat_void.name == "Magnet2"

    def test_set_material_1(self):
        """Check that you can change the material of magnet_1."""
        self.widget.w_mat_1.c_mat_type.setCurrentIndex(0)

        assert self.widget.w_mat_1.c_mat_type.currentText() == "Magnet1"
        self.widget.apply_draft()
        assert self.test_obj.hole[0].magnet_0.mat_type.name == "Magnet1"

    def test_set_material_2(self):
        """Check that you can change the material of magnet_2."""
        self.widget.w_mat_2.c_mat_type.setCurrentIndex(0)

        assert self.widget.w_mat_2.c_mat_type.currentText() == "Magnet1"
        self.widget.apply_draft()
        assert self.test_obj.hole[0].magnet_1.mat_type.name == "Magnet1"

    def test_comp_output(self):
        """Check that you can compute the output only if the hole is correctly set."""
        self.test_obj = LamHole(Rint=0.1, Rext=0.2)
        self.test_obj.hole = list()
        self.test_obj.hole.append(
            HoleM50(
                H0=0.20,
                H1=0.11,
                H2=0.12,
                W0=0.23,
                W1=0.14,
                W2=0.15,
                H3=0.16,
                W3=0.27,
                H4=0.18,
                W4=0.19,
            )
        )
        self.widget = PHoleM50(
            self.test_obj.hole[0], self.material_dict, lam=self.test_obj
        )

        # Not a valid hole
        assert self.widget.out_slot_surface.text() == "Hole surface: ?"
        assert self.widget.out_magnet_surface.text() == "Magnet surface: ?"
        assert self.widget.out_alpha.text() == "alpha: ?"
        assert self.widget.out_W5.text() == "Max magnet width: ?"
