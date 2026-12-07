# Compiled from p_bore_lsrpm.ui by tools/gui/compile_ui.py: edit the .ui file instead

from PySide6.QtCore import QCoreApplication, QMetaObject, QRect, QSize, Qt
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QSpacerItem,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from pyleecan.gui.dialog.d_machine_setup.d_bore.w_bore_out.w_bore_out import WBoreOut
from pyleecan.gui.widgets.float_edit import FloatEdit


class Ui_PBoreLSRPM(object):
    def setupUi(self, PBoreLSRPM):
        if not PBoreLSRPM.objectName():
            PBoreLSRPM.setObjectName("PBoreLSRPM")
        PBoreLSRPM.resize(800, 470)
        PBoreLSRPM.setMinimumSize(QSize(800, 470))
        PBoreLSRPM.setMaximumSize(QSize(16777215, 16777215))
        self.horizontalLayout = QHBoxLayout(PBoreLSRPM)
        self.horizontalLayout.setObjectName("horizontalLayout")
        self.verticalLayout_2 = QVBoxLayout()
        self.verticalLayout_2.setObjectName("verticalLayout_2")
        self.img_bore = QLabel(PBoreLSRPM)
        self.img_bore.setObjectName("img_bore")
        sizePolicy = QSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(self.img_bore.sizePolicy().hasHeightForWidth())
        self.img_bore.setSizePolicy(sizePolicy)
        self.img_bore.setMinimumSize(QSize(400, 0))
        self.img_bore.setMaximumSize(QSize(16777215, 16777215))
        self.img_bore.setScaledContents(False)
        self.img_bore.setAlignment(Qt.AlignCenter)

        self.verticalLayout_2.addWidget(self.img_bore)

        self.horizontalLayout.addLayout(self.verticalLayout_2)

        self.scrollArea = QScrollArea(PBoreLSRPM)
        self.scrollArea.setObjectName("scrollArea")
        self.scrollArea.setMinimumSize(QSize(270, 200))
        self.scrollArea.setMaximumSize(QSize(270, 16777215))
        self.scrollArea.setWidgetResizable(True)
        self.scrollAreaWidgetContents = QWidget()
        self.scrollAreaWidgetContents.setObjectName("scrollAreaWidgetContents")
        self.scrollAreaWidgetContents.setGeometry(QRect(0, 0, 268, 446))
        self.verticalLayout = QVBoxLayout(self.scrollAreaWidgetContents)
        self.verticalLayout.setObjectName("verticalLayout")
        self.gridLayout = QGridLayout()
        self.gridLayout.setObjectName("gridLayout")
        self.in_N = QLabel(self.scrollAreaWidgetContents)
        self.in_N.setObjectName("in_N")

        self.gridLayout.addWidget(self.in_N, 0, 0, 1, 1)

        self.si_N = QSpinBox(self.scrollAreaWidgetContents)
        self.si_N.setObjectName("si_N")

        self.gridLayout.addWidget(self.si_N, 0, 1, 1, 1)

        self.in_Rarc = QLabel(self.scrollAreaWidgetContents)
        self.in_Rarc.setObjectName("in_Rarc")

        self.gridLayout.addWidget(self.in_Rarc, 1, 0, 1, 1)

        self.lf_Rarc = FloatEdit(self.scrollAreaWidgetContents)
        self.lf_Rarc.setObjectName("lf_Rarc")

        self.gridLayout.addWidget(self.lf_Rarc, 1, 1, 1, 1)

        self.unit_Rarc = QLabel(self.scrollAreaWidgetContents)
        self.unit_Rarc.setObjectName("unit_Rarc")

        self.gridLayout.addWidget(self.unit_Rarc, 1, 2, 1, 1)

        self.in_W1 = QLabel(self.scrollAreaWidgetContents)
        self.in_W1.setObjectName("in_W1")

        self.gridLayout.addWidget(self.in_W1, 2, 0, 1, 1)

        self.lf_W1 = FloatEdit(self.scrollAreaWidgetContents)
        self.lf_W1.setObjectName("lf_W1")

        self.gridLayout.addWidget(self.lf_W1, 2, 1, 1, 1)

        self.unit_W1 = QLabel(self.scrollAreaWidgetContents)
        self.unit_W1.setObjectName("unit_W1")

        self.gridLayout.addWidget(self.unit_W1, 2, 2, 1, 1)

        self.verticalLayout.addLayout(self.gridLayout)

        self.verticalSpacer = QSpacerItem(
            20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding
        )

        self.verticalLayout.addItem(self.verticalSpacer)

        self.w_out = WBoreOut(self.scrollAreaWidgetContents)
        self.w_out.setObjectName("w_out")

        self.verticalLayout.addWidget(self.w_out)

        self.scrollArea.setWidget(self.scrollAreaWidgetContents)

        self.horizontalLayout.addWidget(self.scrollArea)

        QWidget.setTabOrder(self.lf_Rarc, self.lf_W1)

        self.retranslateUi(PBoreLSRPM)

        QMetaObject.connectSlotsByName(PBoreLSRPM)

    # setupUi

    def retranslateUi(self, PBoreLSRPM):
        PBoreLSRPM.setWindowTitle(
            QCoreApplication.translate("PBoreLSRPM", "Form", None)
        )
        self.img_bore.setText(
            QCoreApplication.translate(
                "PBoreLSRPM",
                "Bore of the LSRPM: on each of the N poles, two arcs of radius Rarc\n"
                "centered on the limits of the pole, joined by a flat of length 2 W1",
                None,
            )
        )
        self.in_N.setText(QCoreApplication.translate("PBoreLSRPM", "N", None))
        self.in_Rarc.setText(QCoreApplication.translate("PBoreLSRPM", "Rarc", None))
        self.unit_Rarc.setText(QCoreApplication.translate("PBoreLSRPM", "m", None))
        self.in_W1.setText(QCoreApplication.translate("PBoreLSRPM", "W1", None))
        self.unit_W1.setText(QCoreApplication.translate("PBoreLSRPM", "m", None))

    # retranslateUi
