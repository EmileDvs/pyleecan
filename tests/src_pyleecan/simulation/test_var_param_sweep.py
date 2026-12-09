"""VarParamSweep: the parameter sweeps of a simulation."""

from pyleecan import load_machine
from pyleecan.simulation.param_explorer_set import ParamExplorerSet
from pyleecan.simulation.simu1 import Simu1
from pyleecan.simulation.var_param_sweep import VarParamSweep


def test_check_param_of_daughter_class():
    """A class derived from VarParamSweep checks its parameters (infinite recursion before: super(type(self), self))."""

    class MySweep(VarParamSweep):
        pass

    # Sweep the slot opening of a simulation without models
    simu = Simu1(name="test_daughter_sweep", machine=load_machine("Toyota_Prius"))
    simu.var_simu = MySweep(
        paramexplorer_list=[
            ParamExplorerSet(
                value=[1, 2], setter="simu.machine.stator.slot.W0", symbol="W0"
            )
        ]
    )
    simu.var_simu.check_param(simu=simu)
