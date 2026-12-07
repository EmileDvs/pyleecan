"""Speed of MagFEMM with its number of workers (v2 only): the Toyota Prius, its time steps solved by FEMM in parallel.

    python tools/benchmark/benchmark_femm_workers.py                        # 1, 6, 8 and 12 workers
    python tools/benchmark/benchmark_femm_workers.py --workers 4 8 --runs 3 --Nt 384 --mesh

Each FEMM worker is a FEMM process (driven by a thread of Python): the meshing and the sparse solves of FEMM use the
logical cores (hyper-threading), unlike the multi-simulations of pyleecan in processes (``VarSimu.nb_worker``),
limited by the physical cores (``tools/benchmark/benchmark_processes.py``).

Measured on 2026-12-07 (Windows 11, FEMM 5.0, 6 physical and 12 logical cores, 96 time steps solved with the mesh
solution): 8.47 s with 1 worker, 2.97 s with 4, 2.64 s with 6, 2.51 s with 8, 2.41 s with 10, 2.39 s with 12 (x3.55):
``MagFEMM.nb_worker`` None, the logical cores. The multi-simulation of ``benchmark_processes.py``: 6.7 s with 6
processes, 7.4 s with 12: ``VarSimu.nb_worker`` None, the physical cores.
"""

import argparse
import logging
import os
import time

os.environ.setdefault("MPLBACKEND", "Agg")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def simulation(nb_worker, Nt_tot, is_mesh):
    """Magnetic simulation of the Toyota Prius at a load point, Nt_tot time steps (with periodicity)."""
    from pyleecan import load_machine
    from pyleecan.magnetics import MagFEMM
    from pyleecan.simulation import InputCurrent, OPdq, Simu1

    simu = Simu1(name=f"FEMM_{nb_worker}", machine=load_machine("Toyota_Prius"))
    simu.input = InputCurrent(
        OP=OPdq(N0=2000, Id_ref=-100, Iq_ref=200), Nt_tot=Nt_tot, Na_tot=2048
    )
    simu.elec = None
    simu.mag = MagFEMM(
        is_periodicity_a=True,
        is_periodicity_t=True,
        nb_worker=nb_worker,
        is_get_meshsolution=is_mesh,
    )
    return simu


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--workers", type=int, nargs="+", default=[1, 6, 8, 12])
    parser.add_argument(
        "--Nt",
        type=int,
        default=768,
        help="number of time steps (Nt_tot; 96 solved with the periodicity)",
    )
    parser.add_argument(
        "--runs", type=int, default=2, help="runs of each (the fastest kept)"
    )
    parser.add_argument("--mesh", action="store_true", help="keep the mesh solution")
    args = parser.parse_args()
    logging.disable(logging.INFO)  # The results only

    from pyleecan._core.cpus import get_nb_cores

    print(
        f"{get_nb_cores(logical=False)} physical cores, {get_nb_cores(logical=True)} logical cores; "
        f"Nt_tot={args.Nt}, mesh solution: {args.mesh}",
        flush=True,
    )
    # Time each number of workers (the fastest run), the speed-up of the first one
    base = None
    for nb_worker in args.workers:
        durations = []
        for _ in range(args.runs):
            simu = simulation(nb_worker, args.Nt, args.mesh)
            start = time.perf_counter()
            output = simu.run()
            durations.append(time.perf_counter() - start)
        duration = min(durations)
        base = base or duration
        print(
            f"{nb_worker:3d} workers: {duration:6.2f} s (x{base / duration:.2f}), "
            f"Tem_av {output.mag.Tem_av:.3f} N.m",
            flush=True,
        )


if __name__ == "__main__":
    main()
