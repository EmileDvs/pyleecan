"""Common checks on the minimum list of machines: the most used machine of each type, and an external rotor.

The list is the one of docs/developer/v2/coverage.md. Each machine: valid, its masses the sum of its parts, its symmetric
geometry a part of the whole one, saved and loaded unchanged; with FEMM, the air gap flux density of its angular
periodicity the one of the whole machine.
"""

import pytest

from pyleecan import load, load_machine
from pyleecan.errors import CondCheckError
from pyleecan.simulation import OPdq
from tests.src_pyleecan.interfaces.femm.test_femm_pyleecan_draw import (
    RADIAL,
    SYMMETRY,
    femm_case,
)

MINIMUM_LIST = {
    "Toyota_Prius": "MachineIPMSM",
    "Benchmark": "MachineSIPMSM",
    "SPMSM_015": "MachineSIPMSM",  # External rotor
    "Railway_Traction": "MachineSCIM",
    "SynRM_001": "MachineSyRM",
    "Renault_Zoe": "MachineWRSM",
    "LSPM_001": "MachineLSPM",
}
"""Machines of the minimum list and their class"""

NO_CONDUCTOR = {"LSPM_001"}
"""Machines whose stator winding has no conductor (backlog): no mass of the winding"""


@pytest.mark.parametrize("name", MINIMUM_LIST)
def test_machine(name):
    """Type, check and masses (the sum of the parts)."""
    machine = load_machine(name)
    assert type(machine).__name__ == MINIMUM_LIST[name]

    # Check of the machine
    if name in NO_CONDUCTOR:
        with pytest.raises(CondCheckError):
            machine.check()
        return
    machine.check()

    # Masses: the machine the sum of its frame, shaft and laminations, each lamination the sum of its parts
    masses = machine.comp_masses()
    parts = [value for value in masses.values() if isinstance(value, dict)]
    assert len(parts) == len(machine.get_lam_list())
    assert masses["All"] == pytest.approx(
        masses["Frame"] + masses["Shaft"] + sum(part["Mtot"] for part in parts)
    )
    # The mass of the windings of a cage includes its rings (Mring)
    for part in parts:
        assert part["Mtot"] == pytest.approx(
            sum(
                value
                for key, value in part.items()
                if key not in ("Mtot", "Myoke", "Mteeth", "Mring")
            )
        )
        assert part["Mlam"] == pytest.approx(part["Myoke"] + part["Mteeth"])


@pytest.mark.parametrize("name", MINIMUM_LIST)
def test_geometry_symmetry(name, tmp_path):
    """The surfaces of the symmetric geometry are a part of the whole machine; saved and loaded unchanged."""
    machine = load_machine(name)

    # Surfaces of the symmetry of the machine (angular periodicity, and anti-periodicity)
    per_a, is_antiper_a = machine.comp_periodicity_spatial()
    sym = per_a * (1 + is_antiper_a)
    whole = sum(surface.comp_surface() for surface in machine.build_geometry(sym=1))
    part = sum(surface.comp_surface() for surface in machine.build_geometry(sym=sym))
    assert part * sym == pytest.approx(whole, rel=1e-4)

    # Saved and loaded
    path = tmp_path / f"{name}.json"
    machine.save(str(path))
    assert load(str(path)) == machine


@pytest.mark.femm
@pytest.mark.slow
@pytest.mark.parametrize("name", sorted(set(MINIMUM_LIST) - NO_CONDUCTOR))
def test_femm_symmetry(name):
    """The air gap flux density of the angular periodicity is the one of the whole machine (stator currents, FEMM)."""
    op = OPdq(N0=1000, Id_ref=-20, Iq_ref=40)
    result = femm_case(name, load_machine(name), {"symmetry": SYMMETRY}, op=op)()
    result.check_variants({RADIAL: 0.06})
    assert result.get_output("full").mag.B.components["radial"].values.std() > 0.1
