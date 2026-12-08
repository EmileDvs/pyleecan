"""ElecLUTdq of a skewed machine from a table computed without skew (Toyota Prius, FEMM).

The grid of the skewed machine (MagLUTdq.get_skew_grid) in the search of the operating point and in the equivalent
circuit.
"""

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.electrical import EEC_PMSM, ElecLUTdq
from pyleecan.errors import InputError
from pyleecan.machine import Skew
from pyleecan.magnetics import MagLUTdq, Magnetics
from pyleecan.simulation import OPdq
from tests.src_pyleecan.magnetics.test_mag_lut_dq_skew import (  # noqa: F401 (fixture)
    LUT_fine,
    mag_lut,
    simulation,
)


@pytest.mark.femm
def test_skewed_machine(LUT_fine):  # noqa: F811 (fixture)
    """The largest torque at 100 A lowered by the skew, from the flux linkages of the skewed grid.

    The equivalent circuit of a simulation at these flux linkages; a table computed with the skew taken as it is; a skew
    larger than the table covers.
    """
    skew = Skew(type_skew="linear", is_step=True, rate=1, Nstep=3)
    machine = load_machine("Toyota_Prius")
    machine.rotor.skew = skew
    grid = MagLUTdq.get_skew_grid(
        LUT_fine, Magnetics().get_slice_model(machine=machine)
    )
    elec = ElecLUTdq(LUT_enforced=LUT_fine, Irms_max=100)
    point = elec.comp_OP(OPdq(N0=1000), machine=machine)
    unskewed = elec.comp_OP(OPdq(N0=1000), machine=load_machine("Toyota_Prius"))
    assert point["Phid"] == pytest.approx(grid.interp("phid", point["Id"], point["Iq"]))
    assert point["Phiq"] == pytest.approx(grid.interp("phiq", point["Id"], point["Iq"]))
    assert point["Tem_av"] < unskewed["Tem_av"]

    simu = simulation(-50, 100, mag_lut(LUT_fine, type_torque="model"), skew=skew)
    simu.elec = ElecLUTdq(LUT_enforced=LUT_fine, eec=EEC_PMSM())
    eec = simu.run().elec.eec
    assert eec.Phid == pytest.approx(grid.interp("phid", -50, 100))
    assert eec.Phiq == pytest.approx(grid.interp("phiq", -50, 100))
    assert eec.Phid_mag == pytest.approx(grid.phidm)

    # A table computed with the skew: the one of the skewed machine
    skewed = LUT_fine.model_copy()
    output = skewed.output_list[0].model_copy(deep=True)
    output.mag.Slice.angle_rotor = np.radians([1.0, 1.0])
    skewed.output_list = [output, *skewed.output_list[1:]]
    elec = ElecLUTdq(LUT_enforced=skewed, Irms_max=100)
    point = elec.comp_OP(OPdq(N0=1000), machine=machine)
    assert point["Tem_av"] == pytest.approx(unskewed["Tem_av"])

    small = LUT_fine.model_copy(update={"angle_skew_max": np.radians(1)})
    with pytest.raises(InputError, match="covers a rotor skew up to 1 deg"):
        ElecLUTdq(LUT_enforced=small).comp_OP(OPdq(N0=1000), machine=machine)
