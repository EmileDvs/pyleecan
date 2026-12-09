"""Force.comp_AGSF_transfer: the airgap surface force transferred from the middle of the airgap to the stator bore."""

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.force.force_mt import ForceMT
from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.op_dq import OPdq
from pyleecan.simulation.simu1 import Simu1


@pytest.mark.femm
def test_agsf_transfer_benchmark():
    """AGSF of the 12s10p benchmark machine at no load at the stator bore: transferred, or computed directly.

    Transferred from the middle of the airgap, or computed near the bore (99.8 % of the airgap). The transferred harmonics match the direct ones (within 7 % of the largest), unlike the ones of the middle of the
    airgap (25 % off). Machine from: DEVILLERS, Emile, HECQUET, Michel, CIMETIERE, Xavier, et al. Experimental
    benchmark for magnetic noise and vibrations analysis in electrical machines. ICEM 2018, p. 745-751.
    """
    # Define the simulation in the middle of the airgap, without periodicity
    machine = load_machine("Benchmark")
    simu = Simu1(name="test_agsf_transfer_benchmark", machine=machine)
    simu.input = InputCurrent(
        OP=OPdq(N0=1200, Id_ref=0, Iq_ref=0), Na_tot=5 * 2**9, Nt_tot=2
    )
    simu.elec = None
    simu.mag = MagFEMM(
        is_periodicity_a=False, is_periodicity_t=False, is_sliding_band=False
    )
    simu.force = ForceMT(is_periodicity_a=False, is_periodicity_t=False)

    # Transfer the AGSF to the stator bore
    simu_transfer = simu.model_copy(deep=True)
    simu_transfer.force.is_agsf_transfer = True
    simu_transfer.force.max_wavenumber_transfer = 100

    # Compute the AGSF directly near the stator bore
    Rsbo, Rrbo = machine.stator.Rint, machine.rotor.Rext
    simu_bore = simu.model_copy(deep=True)
    simu_bore.mag.Rag_enforced = Rrbo + 0.998 * (Rsbo - Rrbo)

    # Compare the main harmonics of the AGSF at the first time step (wavenumbers up to 30)
    outputs = {
        name: s.run()
        for name, s in (("mid", simu), ("transfer", simu_transfer), ("bore", simu_bore))
    }
    for comp in ("radial", "tangential"):
        spectrum = {
            name: np.abs(
                out.force.AGSF.get_rphiz_along("wavenumber=[0,30]", "time[0]")[comp]
            )
            for name, out in outputs.items()
        }
        main = np.argsort(spectrum["bore"])[::-1][:6]
        largest = spectrum["bore"][main[0]]
        error_transfer = (
            np.abs(spectrum["transfer"][main] - spectrum["bore"][main]).max() / largest
        )
        error_mid = (
            np.abs(spectrum["mid"][main] - spectrum["bore"][main]).max() / largest
        )
        assert error_transfer < 0.07, comp
        assert error_mid > 0.2, comp
