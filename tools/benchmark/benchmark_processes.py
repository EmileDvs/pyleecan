"""Speed of a multi-simulation on a look-up table, one simulation after the other and in processes (v2 only).

The MTPA of the Toyota Prius with all its magnetic losses (``UseCaseMTPA``, ``type_loss="all"``) on the table of the
efficiency map tutorial (``docs/use_cases/efficiency_map.py``, which computes it with FEMM into
``<USER_DIR>/use_cases/LUT_Prius_losses.json``), 7 load rates by speed:

    python tools/benchmark/benchmark_processes.py                       # 350 points, 1, 4, 6 and 8 processes
    python tools/benchmark/benchmark_processes.py --speeds 10 --workers 1 4
    python tools/benchmark/benchmark_processes.py --phases --workers 6  # times of the steps of the run
    python tools/benchmark/benchmark_processes.py --profile             # profile of 4 points, one process
    python tools/benchmark/benchmark_processes.py --lut path/to/LUT.json

Measured on 2026-12-07 (Windows 11, 6 physical cores, 350 points): 15.5 s one after the other, 7.0 s with 4
processes, 6.6 s with 8 (79.5 s, 24.1 s and 17.9 s before the copies of the simulations shared the table, the node
coordinates were vectorized, the core loss coefficients cached and the indices of an axis read as numbers).
"""

import argparse
import cProfile
import io
import logging
import os
import pstats
import time
from copy import deepcopy
from pathlib import Path

import numpy as np

os.environ.setdefault("MPLBACKEND", "Agg")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

N_LOAD = 7
"""Number of load rates of each speed"""
URMS_MAX = 153
"""Largest phase voltage of the MTPA of the tutorial [Vrms]"""
IRMS_MAX = 229.29
"""Largest phase current of the MTPA of the tutorial [Arms]"""


def default_lut():
    """Table of the efficiency map tutorial, in the folder of the user."""
    from pyleecan import USER_DIR

    return Path(USER_DIR) / "use_cases" / "LUT_Prius_losses.json"


def mtpa_case(lut, n_speed, nb_worker):
    """MTPA with all the losses: n_speed speeds from 500 to 6000 rpm, 7 load rates each."""
    from pyleecan.use_case import UseCaseMTPA

    return UseCaseMTPA(
        name=f"MTPA_{nb_worker}",
        lut_path=str(lut),
        N0=np.linspace(500, 6000, n_speed),
        load_rate=np.linspace(1 / N_LOAD, 1, N_LOAD),
        Urms_max=URMS_MAX,
        Irms_max=IRMS_MAX,
        Tsta=120,
        type_loss="all",
        nb_worker=nb_worker,
    )


def run_workers(lut, n_speed, workers):
    """Time the MTPA with each number of processes, its values compared with the first run."""
    reference = None
    for nb_worker in workers:
        start = time.perf_counter()
        values = mtpa_case(lut, n_speed, nb_worker)().values
        duration = time.perf_counter() - start
        same = ""
        if reference is not None:
            is_same = all(
                np.allclose(values[name], reference[name])
                for name in ("Tem_av", "Pj_losses")
            )
            same = f", same values: {is_same}"
        print(
            f"{nb_worker} process(es): {duration:.1f} s for {N_LOAD * n_speed} points{same}",
            flush=True,
        )
        reference = reference or values


def run_phases(lut, n_speed, nb_worker):
    """Times of the steps of a run: simulation built, reference simulation, data sent, processes, results."""
    import pyleecan.simulation.utils.parallel as parallel
    import pyleecan.simulation.var_simu as var_simu_module

    start = time.perf_counter()

    def stamp(message):
        print(f"{time.perf_counter() - start:6.2f} s  {message}", flush=True)

    # Wrap the steps of the run
    pack_steps, run_in_processes = parallel.pack_steps, parallel.run_in_processes

    def pack(*args, **kwargs):
        stamp("data of the processes")
        payload = pack_steps(*args, **kwargs)
        stamp(f"data packed ({len(payload.data) / 1e6:.1f} MB)")
        return payload

    def run(*args, **kwargs):
        stamp("processes started")
        is_first = True
        for step in run_in_processes(*args, **kwargs):
            if is_first:
                stamp("first result")
                is_first = False
            yield step
        stamp("last result")

    var_simu_module.pack_steps = pack
    var_simu_module.run_in_processes = run

    case = mtpa_case(lut, n_speed, nb_worker)
    stamp("simulation built")
    simu = case.get_simu()
    simu.var_simu.nb_worker = nb_worker
    stamp("simulation run")
    simu.run()
    stamp("end")


def run_profile(lut):
    """Profile of 4 points of the map, one after the other (the table shared, as in a multi-simulation)."""
    from pyleecan.simulation import OPdq
    from pyleecan.use_case import UseCaseEfficiencyMap

    case = UseCaseEfficiencyMap(
        name="profile",
        lut_path=str(lut),
        N0=np.array([3000.0]),
        Id=np.array([-100.0]),
        Iq=np.array([150.0]),
    )
    simu = case.get_simu()
    simu.var_simu = None
    table = simu.mag.LUT_enforced

    def run_point(N0, Id, Iq):
        """Simulation of a point, the table shared."""
        point = deepcopy(simu, {id(table): table})
        point.input.OP = OPdq(N0=N0, Id_ref=Id, Iq_ref=Iq)
        return point.run()

    # Warm up (imports, caches), then profile
    run_point(3000.0, -100.0, 150.0)
    profile = cProfile.Profile()
    profile.enable()
    for N0, Id, Iq in [
        (1000.0, -50.0, 80.0),
        (3000.0, -120.0, 150.0),
        (5000.0, -150.0, 60.0),
        (6000.0, -180.0, 30.0),
    ]:
        run_point(N0, Id, Iq)
    profile.disable()
    stream = io.StringIO()
    pstats.Stats(profile, stream=stream).sort_stats("cumulative").print_stats(40)
    print(stream.getvalue())


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--lut", type=Path, default=None, help="file of the table")
    parser.add_argument("--speeds", type=int, default=50, help="number of speeds")
    parser.add_argument("--workers", type=int, nargs="+", default=[1, 4, 6, 8])
    parser.add_argument("--phases", action="store_true", help="times of the steps")
    parser.add_argument("--profile", action="store_true", help="profile of 4 points")
    args = parser.parse_args()

    lut = args.lut or default_lut()
    if not lut.is_file():
        parser.error(f"{lut}: run docs/use_cases/efficiency_map.py first (or --lut)")
    logging.disable(logging.INFO)  # The results only

    if args.profile:
        run_profile(lut)
    elif args.phases:
        run_phases(lut, args.speeds, args.workers[0])
    else:
        run_workers(lut, args.speeds, args.workers)


if __name__ == "__main__":
    main()
