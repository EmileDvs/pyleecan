from pyleecan.gui.dialog.d_machine_setup.d_bore.bore_page import BorePage
from pyleecan.gui.dialog.d_machine_setup.d_bore.p_bore_lsrpm.ui_p_bore_lsrpm import (
    Ui_PBoreLSRPM,
)
from pyleecan.machine.bore_lsrpm import BoreLSRPM


class PBoreLSRPM(Ui_PBoreLSRPM, BorePage):
    """Page to set the BoreLSRPM."""

    # Information for bore combobox
    bore_name = "Bore LSRPM"
    """Name of the bore shape in the combobox"""
    bore_type = BoreLSRPM
    """Bore class of the page"""
    fields = ("Rarc", "W1")
    """Fields set by the page (widgets lf_X, in_X, unit_X of the .ui file)"""
