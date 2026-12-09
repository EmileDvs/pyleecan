from copy import copy
from os.path import join

import pytest
from numpy import sqrt

from pyleecan import load_machine
from pyleecan.post.post_function import PostFunction
from pyleecan.post.post_method import PostMethod
from pyleecan.simulation.data_keeper import DataKeeper
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.op_dq import OPdq
from pyleecan.simulation.param_explorer_set import ParamExplorerSet
from pyleecan.simulation.simu1 import Simu1
from pyleecan.simulation.var_param_sweep import VarParamSweep
from pyleecan.slot.hole_m51 import HoleM51
from pyleecan.slot.hole_m52 import HoleM52
from pyleecan.slot.hole_m53 import HoleM53
from tests.data import TEST_DATA_DIR


class ExamplePostMethod(PostMethod):
    def __init__(self):
        PostMethod.__init__(self)

    def run(self, output):
        output.simu.machine.stator.slot.W0 += 10

    def copy(self, **kwargs):
        return copy(self)


def test_post_var_simu():
    """Test the simulation.var_simu.post_list."""

    Toyota_Prius = load_machine("Toyota_Prius")

    # simu1, simu without postprocessing
    simu1 = Simu1(name="test_post_simu", machine=Toyota_Prius)
    # Definition of the input
    simu1.input = InputCurrent(
        OP=OPdq(N0=2000, Id_ref=-100, Iq_ref=200), Nt_tot=10, Na_tot=2048, rot_dir=1
    )

    # Vary Stator slot H0
    pe1 = ParamExplorerSet(
        value=[1, 2, 3],
        setter="simu.machine.stator.slot.W0",
        name="Stator slot width",
        unit="m",
        symbol="S_s_w",
    )

    # Save in a datakeeper Stator slot H0
    dk1 = DataKeeper(
        name="Stator slot width",
        unit="m",
        symbol="D_S_s_w",
        keeper="lambda output: np.sqrt(output.simu.machine.stator.slot.W0)",
    )

    simu1.var_simu = VarParamSweep(
        paramexplorer_list=[pe1],
        datakeeper_list=[dk1],
        stop_if_error=True,
    )

    # simu2, postprocessing 1 PostFunction, 1 PostMethod
    simu2 = simu1.model_copy(deep=True)
    simu2.name = "test_post_simu2"

    # Create the postprocessings and add it
    # xoutput.simu.machine.stator.slot.H0 += 1
    post1 = PostFunction(run=join(TEST_DATA_DIR, "example_post.py"))

    # xoutput.simu.machine.stator.slot.W0 += 2
    post2 = PostFunction(run=join(TEST_DATA_DIR, "example_post2.py"))

    post3 = PostFunction(run=join(TEST_DATA_DIR, "example_post3.py"))
    post4 = ExamplePostMethod()

    simu2.postproc_list = [post2, post3, post4]
    simu2.var_simu.postproc_list = [post1]
    simu2.var_simu.is_keep_all_output = True

    # First simulation without postprocessings
    out1 = simu1.run()

    # Second simulation with postprocessing
    out2 = simu2.run()
    # Check ref simu
    assert out1["D_S_s_w"].result == [1, sqrt(2), sqrt(3)]
    # Check post 2 + 4
    assert [output.simu.machine.stator.slot.W0 for output in out2] == [13, 14, 15]
    # Check post 1
    assert out1.simu.machine.stator.slot.H0 + 1 == pytest.approx(
        out2.simu.machine.stator.slot.H0, 0.001
    )
    # Check post 3 with import + using result of post2
    assert type(out2[0].simu.machine.rotor.hole[0]) is HoleM51
    assert type(out2[1].simu.machine.rotor.hole[0]) is HoleM52
    assert type(out2[2].simu.machine.rotor.hole[0]) is HoleM53


class AddToW0(PostMethod):
    """Post-processing adding a width to the stator slot opening of the output."""

    def __init__(self, dW0):
        PostMethod.__init__(self)
        self._dW0 = dW0

    def run(self, output):
        output.simu.machine.stator.slot.W0 += self._dW0

    def copy(self, **kwargs):
        return copy(self)


def test_keeper_postproc_lists():
    """The post-processings of the generated simulations, before and after the data keepers."""

    # Sweep the slot opening of a simulation without models
    simu = Simu1(name="test_keeper_postproc", machine=load_machine("Toyota_Prius"))
    simu.input = InputCurrent(
        OP=OPdq(N0=2000, Id_ref=-100, Iq_ref=200), Nt_tot=10, Na_tot=2048
    )
    W0_ref = simu.machine.stator.slot.W0
    simu.postproc_list = [AddToW0(2)]
    simu.var_simu = VarParamSweep(
        paramexplorer_list=[
            ParamExplorerSet(
                value=[1, 2, 3], setter="simu.machine.stator.slot.W0", symbol="W0_set"
            )
        ],
        datakeeper_list=[
            DataKeeper(
                name="Slot opening",
                symbol="W0",
                keeper="lambda output: output.simu.machine.stator.slot.W0",
            )
        ],
        pre_keeper_postproc_list=[AddToW0(10)],
        post_keeper_postproc_list=[AddToW0(100)],
        is_keep_all_output=True,
        stop_if_error=True,
        nb_worker=1,
    )
    out = simu.run()

    # Check the generated simulations: the pre-keeper list replaces their own, the keeper runs before the post-keeper list
    assert out["W0"].result == [11, 12, 13]
    assert [output.simu.machine.stator.slot.W0 for output in out] == [111, 112, 113]

    # Check the reference simulation: its own post-processings only (no post-keeper list for it)
    assert out["W0"].result_ref == pytest.approx(W0_ref + 2)
