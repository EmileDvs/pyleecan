"""OutMag: the torque of the rotor by the Maxwell stress tensor in the air gap (comp_torque_MT), the mesh solution."""

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.output.out_mag import OutMag
from pyleecan.output.output import Output
from pyleecan.scidatatool.data_1d import Data1D
from pyleecan.scidatatool.data_pattern import DataPattern
from pyleecan.scidatatool.data_time import DataTime
from pyleecan.scidatatool.vector_field import VectorField
from pyleecan.simulation.simu1 import Simu1

BR, BT = 0.8, 0.1
"""Uniform radial and tangential air gap flux densities [T]"""
RAG = 0.1
"""Radius of the air gap [m]"""


def air_gap_torque(is_internal):
    """Torque of the stress tensor of a uniform air gap flux density, the rotor inside or outside the air gap."""
    machine = load_machine("Toyota_Prius")
    machine.rotor.is_internal = is_internal
    output = Output(simu=Simu1(name="mst", machine=machine))

    # Uniform flux density on the air gap circle, 2 time steps, 1 slice
    axes = [
        Data1D(name="time", unit="s", values=np.array([0.0, 1e-3])),
        Data1D(
            name="angle",
            unit="rad",
            values=np.linspace(0, 2 * np.pi, 64, endpoint=False),
        ),
        DataPattern(
            name="z",
            unit="m",
            values=np.array([0.0]),
            rebuild_indices=[0, 0],
            unique_indices=[0],
            values_whole=np.array([-0.05, 0.05]),
        ),
    ]
    components = {
        name: DataTime(
            name=name,
            unit="T",
            symbol=name,
            axes=axes,
            values=np.full((2, 64, 1), value),
        )
        for name, value in (("radial", BR), ("tangential", BT))
    }
    mag = OutMag(B=VectorField(name="B", symbol="B", components=components), Rag=RAG)
    return mag.comp_torque_MT(output=output)


def test_torque_inner_outer_rotor():
    """R^2 / mu0 * integral of Br Bt over the circle; opposite for an outer rotor (the stator inside the circle)."""
    expected = (
        RAG**2 / (4e-7 * np.pi) * 2 * np.pi * BR * BT
    )  # Torque by unit length [N]
    np.testing.assert_allclose(air_gap_torque(is_internal=True), expected, rtol=1e-9)
    np.testing.assert_allclose(air_gap_torque(is_internal=False), -expected, rtol=1e-9)
    assert expected == pytest.approx(4000.0)


def test_mag_meshsolution_not_stored():
    """OutMag.get_meshsolution without mesh solution: what to run."""
    from pyleecan._core.errors import FieldMissingError

    with pytest.raises(FieldMissingError, match="is_get_meshsolution=True"):
        Output().mag.get_meshsolution()
