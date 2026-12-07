from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from pyleecan.machine.bore_ud import BoreUD


class PBoreUD(QWidget):
    """Page of a BoreUD: its lines are set in Python or read from a file, not edited here."""

    # Information for bore combobox
    bore_name = "Bore UD (lines, read only)"
    """Name of the bore shape in the combobox"""
    bore_type = BoreUD
    """Bore class of the page"""
    fields = ()
    """Fields set by the page: none"""

    # Signal to DMachineSetup to know that the save popup is needed
    saveNeeded = Signal()
    """Signal: the machine changed (to save)"""

    def __init__(self, lamination):
        """Initialize the page with the bore of the lamination.

        Parameters
        ----------
        lamination : Lamination
            current lamination to edit
        """
        QWidget.__init__(self)
        self.lamination = lamination

        # Describe the bore (no field to edit)
        bore = lamination.bore
        name = f' "{bore.name}"' if bore.name else ""
        text = QLabel(
            f"Bore{name} defined by {len(bore.line_list)} lines (symmetry {bore.sym}):\n"
            "set in Python or loaded from a file, it is not edited here.\n"
            "Its angle alpha can be changed; Plot shows the lamination."
        )
        text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout = QVBoxLayout(self)
        layout.addWidget(text)

    def apply_draft(self):
        """Nothing to apply: the bore is not edited."""

    def draft_changed(self):
        """Nothing to update: no output computed."""

    def problem(self):
        """Message of what is wrong in the bore (None: valid)."""
        try:
            self.lamination.bore.get_bore_line(lam=self.lamination)
        except Exception as error:  # The error of any user line shown
            return str(error)
        return None
