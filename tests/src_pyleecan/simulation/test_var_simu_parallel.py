"""Multi-simulations run in processes (VarSimu.nb_worker).

Same results as one after the other, the look-up table shared by the copies and by the outputs sent back, the fallbacks
(MagFEMM, objects which can not be sent), the errors of a process, and a script without ``if __name__ == "__main__":``
not run again by the processes.
"""

import os
import subprocess
import sys
import textwrap

import numpy as np
import pytest

from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.simulation import var_simu
from pyleecan.simulation.data_keeper import DataKeeper
from pyleecan.simulation.utils.parallel import find_shared, run_in_processes
from pyleecan.simulation.var_load_current import VarLoadCurrent
from pyleecan.use_case import UseCaseMTPA
from tests.data import REPO_DIR
from tests.data.lut import prius_lut


def mtpa_simu(nb_worker=1):
    """Multi-simulation of the MTPA of the Toyota Prius on its stored table, 12 operating points.

    Joule losses only: no magnetic model.
    """
    case = UseCaseMTPA(
        name="MTPA_parallel",
        lut_dq=prius_lut(),
        N0=np.array([500.0, 2000, 4000, 6000]),
        load_rate=np.array([0.25, 0.5, 1.0]),
        Urms_max=400,
        Irms_max=200,
        type_loss="joule",
    )
    simu = case.get_simu()
    simu.var_simu.nb_worker = nb_worker
    simu.var_simu.is_keep_all_output = True
    return simu


def keeper_results(simu):
    """Values of the DataKeepers of a multi-simulation run, and its output."""
    xoutput = simu.run()
    return {
        keeper.name: keeper.result for keeper in simu.var_simu.datakeeper_list
    }, xoutput


@pytest.fixture
def steps(monkeypatch):
    """Indices of the simulations run in processes."""
    indices = []

    def counted(*args, **kwargs):
        for step in run_in_processes(*args, **kwargs):
            indices.append(step.index)
            yield step

    monkeypatch.setattr(var_simu, "run_in_processes", counted)
    return indices


def test_copy_simu_shares_lut():
    """The copies of the simulations share the table with is_reuse_LUT, a copy of it otherwise."""
    simu = mtpa_simu()
    lut = simu.elec.LUT_enforced
    assert find_shared([simu]) == [lut]

    simu.var_simu.is_reuse_LUT = True
    assert simu.var_simu.copy_simu(simu).elec.LUT_enforced is lut

    simu.var_simu.is_reuse_LUT = False
    copy = simu.var_simu.copy_simu(simu)
    assert copy.elec.LUT_enforced is not lut
    assert copy.elec.LUT_enforced == lut


@pytest.mark.slow
def test_processes_same_results(steps):
    """Two processes give the values of one after the other; the outputs hold the table of the main process."""
    reference, _ = keeper_results(mtpa_simu())
    assert steps == []

    simu = mtpa_simu(nb_worker=2)
    lut = simu.elec.LUT_enforced
    results, xoutput = keeper_results(simu)
    assert sorted(steps) == [index for index in range(12) if index != 0]
    assert results.keys() == reference.keys()
    for name, values in reference.items():
        np.testing.assert_allclose(
            np.array(results[name], dtype=float),
            np.array(values, dtype=float),
            err_msg=name,
        )

    # The outputs sent back reference the table, not a copy each
    assert all(output.simu.elec.LUT_enforced is lut for output in xoutput.output_list)


def test_auto_short(steps):
    """nb_worker None: simulations short one after the other (less than AUTO_PROCESS_DURATION) not in processes."""
    simu = mtpa_simu(nb_worker=None)
    assert VarLoadCurrent().nb_worker is None
    simu.run()
    assert steps == []


@pytest.mark.slow
def test_auto_long(steps, monkeypatch):
    """nb_worker None: simulations long one after the other in processes, one per physical core."""
    monkeypatch.setattr(var_simu, "AUTO_PROCESS_DURATION", 0.0)
    monkeypatch.setattr(var_simu, "get_nb_cores", lambda *, logical: 2)
    mtpa_simu(nb_worker=None).run()
    assert sorted(steps) == list(range(1, 12))


def test_femm_one_after_the_other(caplog):
    """MagFEMM has its own workers: the simulations run one after the other (the processes not started)."""
    simu = mtpa_simu(nb_worker=2)
    simu.mag = MagFEMM()
    is_parallel, progress = simu.var_simu._run_in_processes(
        [simu, simu.model_copy(), simu.model_copy()],
        [1, 2],
        [],
        xoutput=None,
        ref_simu=simu,
        progress=0,
        nb_simu=3,
        ref_duration=10.0,
    )
    assert not is_parallel and progress == 0
    assert "MagFEMM has its own workers" in caplog.text


@pytest.mark.slow
def test_process_error():
    """A simulation failing in its process (stop_if_error) stops the multi-simulation with its traceback."""
    simu = mtpa_simu(nb_worker=2)
    simu.var_simu.stop_if_error = True
    simu.var_simu.datakeeper_list.append(
        DataKeeper(name="Failing", keeper="lambda out: 1 / (out.simu.index != 3)")
    )
    with pytest.raises(RuntimeError, match="Simulation 3 failed in its process"):
        simu.run()


@pytest.mark.slow
def test_main_not_run_again(tmp_path):
    """A script without ``if __name__ == "__main__":`` runs once: the processes do not import it."""
    marker = tmp_path / "runs.txt"
    script = tmp_path / "script.py"
    script.write_text(
        textwrap.dedent(
            f"""
            from tests.src_pyleecan.simulation.test_var_simu_parallel import mtpa_simu

            with open({str(marker)!r}, "a") as file:
                file.write("run\\n")
            simu = mtpa_simu(nb_worker=2)
            simu.run()
            """
        )
    )
    environ = os.environ | {"PYTHONPATH": str(REPO_DIR)}
    subprocess.run([sys.executable, str(script)], check=True, env=environ, timeout=300)
    assert marker.read_text().splitlines() == ["run"]
