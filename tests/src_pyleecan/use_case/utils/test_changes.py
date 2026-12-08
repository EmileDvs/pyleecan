"""Changes of the use cases.

Applied by field, nested for the objects held; the values set back between the variants of a comparison.
"""

from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.magnetics.mag_lut import MagLUT
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.simu1 import Simu1
from pyleecan.use_case.utils.changes import apply_changes, get_initial_values


def test_get_initial_values():
    """The fields changed by some variants only, nested; the fields replaced by every variant left out."""
    simu = Simu1(input=InputCurrent(Nt_tot=8), mag=MagFEMM(Kmesh_fineness=1))
    variants = [
        {"input": {"Nt_tot": 4}, "mag": {"Kmesh_fineness": 2}, "name": "a"},
        {"mag": {"Kgeo_fineness": 2}, "name": "b"},
    ]
    assert get_initial_values(simu, variants) == {
        "input": {"Nt_tot": 8},
        "mag": {"Kmesh_fineness": 1, "Kgeo_fineness": 1},
    }

    # An object replaced by a variant, changed by another: the object
    initial = get_initial_values(
        simu, [{"mag": MagLUT()}, {"mag": {"Kmesh_fineness": 2}}]
    )
    assert initial == {"mag": simu.mag} and initial["mag"] is not simu.mag


def test_variants_from_initial_values():
    """A variant changing nothing after one changing a field: the field of the object, not of the variant before."""
    simu = Simu1(mag=MagFEMM(Kmesh_fineness=1))
    variants = [{"mag": {"Kmesh_fineness": 2}}, {}]
    initial = get_initial_values(simu, variants)
    apply_changes(simu, [initial, variants[0]])
    assert simu.mag.Kmesh_fineness == 2
    apply_changes(simu, [initial, variants[1]])
    assert simu.mag.Kmesh_fineness == 1
