import sys

from PySide6 import QtWidgets

from pyleecan.gui.dialog.d_machine_setup.sm_hole_mag.p_hole_m53.p_hole_m53 import (
    PHoleM53,
)
from pyleecan.gui.dialog.d_mat_lib.d_mat_lib import LIB_KEY, MACH_KEY
from pyleecan.machine.lam_hole import LamHole
from pyleecan.material.material import Material
from pyleecan.slot.hole_m53 import HoleM53


class TestPHoleM53:
    """Test that the widget PHoleM53 behave like it should."""

    @classmethod
    def setup_class(cls):
        """Start the app for the test."""
        print("\nStart Test TestPHoleM53")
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
        test_obj = LamHole(Rint=0.1, Rext=0.2)
        test_obj.hole = list()
        test_obj.hole.append(
            HoleM53(
                H0=0.10, H1=0.11, H2=0.12, H3=0.13, W1=0.14, W2=0.15, W3=0.16, W4=0.17
            )
        )
        test_obj.hole[0].magnet_0.mat_type.name = "Magnet3"
        test_obj.hole[0].magnet_1.mat_type.name = "Magnet2"

        material_dict = {LIB_KEY: list(), MACH_KEY: list()}
        material_dict[LIB_KEY] = [
            Material(name="Magnet1"),
            Material(name="Magnet2"),
            Material(name="Magnet3"),
        ]
        self.widget = PHoleM53(test_obj.hole[0], material_dict, lam=test_obj)
        self.test_obj = test_obj
        self.material_dict = material_dict

    def test_init(self):
        """Check that the Widget spinbox initialise to the lamination value."""

        assert self.widget.lf_H0.value() == 0.10
        assert self.widget.lf_H1.value() == 0.11
        assert self.widget.lf_H2.value() == 0.12
        assert self.widget.lf_H3.value() == 0.13
        assert self.widget.lf_W1.value() == 0.14
        assert self.widget.lf_W2.value() == 0.15
        assert self.widget.lf_W3.value() == 0.16
        assert self.widget.lf_W4.value() == 0.17
        # Check material
        assert not self.widget.w_mat_1.isHidden()
        assert self.widget.w_mat_1.c_mat_type.currentText() == "Magnet3"
        assert self.widget.w_mat_1.c_mat_type.currentIndex() == 2
        assert not self.widget.w_mat_2.isHidden()
        assert self.widget.w_mat_2.c_mat_type.currentText() == "Magnet2"
        assert self.widget.w_mat_2.c_mat_type.currentIndex() == 1

    def test_set_material_0(self):
        """Check that you can change the material of mat_void."""
        self.widget.w_mat_0.c_mat_type.setCurrentIndex(0)

        assert self.widget.w_mat_0.c_mat_type.currentText() == "Magnet1"
        self.widget.apply_draft()
        assert self.test_obj.hole[0].mat_void.name == "Magnet1"

    def test_set_material_1(self):
        """Check that you can change the material of magnet_0."""
        self.widget.w_mat_1.c_mat_type.setCurrentIndex(0)

        assert self.widget.w_mat_1.c_mat_type.currentText() == "Magnet1"
        self.widget.apply_draft()
        assert self.test_obj.hole[0].magnet_0.mat_type.name == "Magnet1"

    def test_set_material_2(self):
        """Check that you can change the material of magnet_1."""
        self.widget.w_mat_2.c_mat_type.setCurrentIndex(0)

        assert self.widget.w_mat_2.c_mat_type.currentText() == "Magnet1"
        self.widget.apply_draft()
        assert self.test_obj.hole[0].magnet_1.mat_type.name == "Magnet1"

    def test_comp_output(self):
        """Check that comp_output is correctly working."""
        self.test_obj.hole[0] = HoleM53(
            H0=0.10,
            H1=0.0000000000011,
            H2=0.12,
            H3=0.0000000000015,
            W4=0.99,
            W1=0.14,
            W2=0.0000015,
            W3=0.0000017,
        )
        self.widget = PHoleM53(
            self.test_obj.hole[0], self.material_dict, lam=self.test_obj
        )

        assert self.widget.out_slot_surface.text() == "Hole surface: 0.01033 [m²]"
        assert self.widget.out_magnet_surface.text() == "Magnet surface: 4.08e-07 [m²]"
        assert self.widget.out_W5.text() == "W5: 0.01565 [m]"

    def test_PHoleM53_None_Magnet(self):
        """Check that you can create PHoleM53 with None for magnet_0."""
        self.test_obj.hole.append(
            HoleM53(
                H0=0.10,
                H1=0.11,
                H2=0.12,
                W4=0.13,
                W1=0.14,
                W2=0.15,
                W3=0.17,
                magnet_0=None,
            )
        )

        self.widget = PHoleM53(
            self.test_obj.hole[1], self.material_dict, lam=self.test_obj
        )

        assert self.widget.w_mat_1.isHidden()
        assert self.widget.w_mat_2.isHidden()
