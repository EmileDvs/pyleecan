"""Pyleecan methods on FEMM (without FEMM): air gap flux, boundary conditions, materials of the wedges."""

from unittest import mock

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.interfaces.femm import femm5_handler
from pyleecan.interfaces.femm.femm5_handler import _FEMM5Handler
from pyleecan.interfaces.femm.femm_pyleecan import femm_pyleecan
from pyleecan.machine.utils.labels import WEDGE_LAB, YSML_LAB, YSMR_LAB, decode_label


def test_airgap_flux():
    """More angles than in a command (FEMM 5.0)."""
    number = femm5_handler.BLOCK_SIZE + 3
    handler = _FEMM5Handler()
    sent = []

    def call_array(command, size):
        sent.append(command)
        rows = command.split("(", 2)[2].split(")")[0].count(",")
        return np.full((rows, size), len(sent))

    with mock.patch.object(handler, "call_array", call_array):
        femm_object = femm_pyleecan(handler)
        values = femm_object.read_airgap_flux("bc_ag2", np.linspace(0, 90, number), "")
    assert values.shape == (number, 2) and len(sent) == 2
    assert values[-1, 0] == 2 and 'mo_getgapb("bc_ag2",a)' in sent[0]


@pytest.mark.parametrize("sym", [1, 2])
def test_femm_boundary_magnet(sym):
    """Yoke side of the magnets: no condition without symmetry."""
    femm = femm_pyleecan(handler=mock.Mock())
    BC_dict = {"sym": sym, "is_antiper": True}
    label = "Rotor-0_" + YSMR_LAB + "-1"
    femm.create_boundary_conditions(label, BC_dict)
    expected = "None" if sym == 1 else "bc_ys_r0_M1"
    assert BC_dict[label] == BC_dict["Rotor-0_" + YSML_LAB + "-1"] == expected
    assert femm.handler.mi_addboundprop.called == (sym != 1)


def test_wedge_bh_curve():
    """The B(H) curve of the wedges is given to FEMM (never before: every curve taken for the abstract ImportMatrix)."""
    # Add steel wedges to the stator slots
    machine = load_machine("Toyota_Prius")
    wedge_mat = machine.stator.mat_type.model_copy(deep=True)
    wedge_mat.name = "Wedge steel"
    machine.stator.slot.wedge_mat = wedge_mat
    wedges = [
        surf
        for surf in machine.stator.build_geometry(sym=8)
        if WEDGE_LAB in decode_label(surf.label)["surf_type"]
    ]
    assert wedges

    # Create the materials of the wedges
    femm = femm_pyleecan(handler=mock.Mock())
    FEMM_dict = {"materials": [], "circuits": []}
    femm.create_materials(
        machine, wedges, FEMM_dict, None, None, False, False, 0, 0, False, 0
    )
    calls = femm.handler.mi_addbhpoint.call_args_list
    assert {call.args[0] for call in calls} == {"Wedge steel"}
    assert len(calls) == len(wedge_mat.mag.get_BH())
