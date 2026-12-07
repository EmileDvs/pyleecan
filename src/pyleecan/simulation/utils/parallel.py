"""Simulations of a multi-simulation run in processes (``VarSimu.nb_worker``).

The simulations are sent once to each process, with the objects they share (a look-up table) written once; each task
is then the index of a simulation. A process runs the simulation, its DataKeepers and post-processings, and sends
back their values and the output when it is kept; the outputs that the simulations share (the look-up tables of
``LUT_enforced``) travel as references, replaced by the objects of the main process.

The processes are started without importing the ``__main__`` module of the user (a script without
``if __name__ == "__main__":`` would run again in each process): the simulations, DataKeepers and post-processings
are objects of pyleecan, their functions given by their source.
"""

from __future__ import annotations

import io
import logging
import os
import pickle
import sys
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import contextmanager
from multiprocessing import get_context
from typing import TYPE_CHECKING, Any, NamedTuple

from pyleecan._core.base import PyleecanBase

if TYPE_CHECKING:
    from collections.abc import Generator, Iterator

    from pyleecan.simulation.data_keeper import DataKeeper
    from pyleecan.simulation.simulation import Simulation

_THREAD_VARIABLES = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
"""Variables of the number of threads of the numerical libraries, 1 in the processes"""

_CONTAINERS = (PyleecanBase, list, tuple, dict)
"""Values which can hold an output"""

_IN_WORKER = False
"""True in a process of a multi-simulation (its nested multi-simulations run one simulation after the other)"""

_WORKER_STATE: dict[str, Any] = {}
"""Simulations, DataKeepers and options of the process, sent once when it starts"""


class StepResult(NamedTuple):
    """Result of a simulation run in a process."""

    index: int
    """Index of the simulation in the list"""
    values: list[Any]
    """Value of each DataKeeper"""
    output: Any
    """Output of the simulation when kept (None otherwise, or when it failed)"""


class Payload(NamedTuple):
    """Data sent once to each process of a multi-simulation."""

    data: bytes
    """Pickle of the simulations, DataKeepers, options and shared objects"""
    shared: list[Any]
    """Objects shared by the simulations (the outputs of their look-up tables), sent back as references"""


class _SharedPickler(pickle.Pickler):
    """Pickler writing the shared objects as references (their key)."""

    def __init__(self, file: io.BytesIO, shared: dict[int, int]) -> None:
        super().__init__(file, protocol=pickle.HIGHEST_PROTOCOL)
        self.shared = shared

    def persistent_id(self, obj: Any) -> int | None:
        """Key of a shared object, None for the others (written)."""
        return self.shared.get(id(obj))


class _SharedUnpickler(pickle.Unpickler):
    """Unpickler replacing the references by the shared objects of the main process."""

    def __init__(self, file: io.BytesIO, shared: list[Any]) -> None:
        super().__init__(file)
        self.shared = shared

    def persistent_load(self, pid: Any) -> Any:
        """Shared object of a key."""
        return self.shared[pid]


def is_in_worker() -> bool:
    """True in a process of a multi-simulation.

    Returns
    -------
    is_worker : bool
        True in a process started by ``run_in_processes``
    """
    return _IN_WORKER


def pack_steps(
    simulation_list: list[Simulation],
    indices: list[int],
    keeper_list: list[DataKeeper],
    *,
    stop_if_error: bool,
    post_keeper_postproc_list: list | None,
    simu_type: str,
    is_keep_output: bool,
) -> Payload:
    """Data sent once to each process: the simulations to run, the DataKeepers, the options and the shared objects.

    Parameters
    ----------
    simulation_list : list
        Simulations of the multi-simulation
    indices : list
        Indices of the simulations to run in the processes
    keeper_list : list
        DataKeepers of the multi-simulation
    stop_if_error : bool
        True to stop at the first simulation which fails
    post_keeper_postproc_list : list or None
        Post-processings run on each output after its DataKeepers
    simu_type : str
        Kind of multi-simulation (in the messages)
    is_keep_output : bool
        True to send back the outputs

    Returns
    -------
    payload : Payload
        Pickle of the data (an object shared by the simulations written once) and the shared objects; raises a
        ``PicklingError`` (or ``TypeError``, ``AttributeError``) for an object which can not be sent
    """
    # Objects shared by the simulations, found once (sent with them: the same objects in the processes)
    simulations = {index: simulation_list[index] for index in indices}
    shared = find_shared(list(simulations.values()))
    state = {
        "simulations": simulations,
        "shared": shared,
        "keepers": keeper_list,
        "stop_if_error": stop_if_error,
        "post_keeper_postproc_list": post_keeper_postproc_list,
        "simu_type": simu_type,
        "is_keep_output": is_keep_output,
    }
    return Payload(pickle.dumps(state, protocol=pickle.HIGHEST_PROTOCOL), shared)


def run_in_processes(
    payload: Payload,
    indices: list[int],
    *,
    nb_worker: int,
) -> Iterator[StepResult]:
    """Run simulations in processes, their results as they come.

    Parameters
    ----------
    payload : Payload
        Data of the processes (``pack_steps``)
    indices : list
        Indices of the simulations to run
    nb_worker : int
        Number of processes

    Yields
    ------
    result : StepResult
        Index, DataKeeper values and output of a simulation, in the order they end
    """
    context = get_context(
        "spawn"
    )  # The same on every system, no copy of the threads (FEMM handlers)
    with ProcessPoolExecutor(
        max_workers=nb_worker,
        mp_context=context,
        initializer=_init_worker,
        initargs=(payload.data,),
    ) as executor:
        # Start the processes without importing the __main__ module of the user
        with _main_not_imported():
            started = [executor.submit(_ping) for _ in range(nb_worker)]
            for future in started:
                future.result()

        # Run the simulations, their results as they end
        futures = [executor.submit(_run_step, index) for index in indices]
        try:
            for future in as_completed(futures):
                status, data = future.result()
                if status == "error":
                    raise RuntimeError(data)
                yield _loads(data, payload.shared)
        except BaseException:
            for future in futures:
                future.cancel()
            raise


@contextmanager
def _main_not_imported() -> Generator[None]:
    """Start processes without the module ``__main__`` (hidden: no ``__file__``, no ``__spec__``), with one thread of
    the numerical libraries each.
    """
    # One thread of the numerical libraries per process (the processes share the cores)
    saved_environ = {name: os.environ.get(name) for name in _THREAD_VARIABLES}
    os.environ.update(dict.fromkeys(_THREAD_VARIABLES, "1"))

    main = sys.modules.get("__main__")
    saved = {
        name: main.__dict__[name]
        for name in ("__file__", "__spec__")
        if main is not None and name in main.__dict__
    }
    try:
        if main is not None:
            main.__dict__.pop("__file__", None)
            main.__dict__["__spec__"] = None
        yield
    finally:
        if main is not None:
            main.__dict__.pop("__spec__", None)
            main.__dict__.update(saved)
        for name, value in saved_environ.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def find_shared(simulations: list[Simulation]) -> list[Any]:
    """Outputs held by simulations (the look-up tables of ``LUT_enforced``), each once, in the order of the
    simulations.

    Parameters
    ----------
    simulations : list
        Simulations

    Returns
    -------
    outputs : list
        Outputs held by the simulations
    """
    # Import cycle: the outputs import the simulations
    from pyleecan.output.output import Output

    found: dict[int, Any] = {}
    seen: set[int] = set()

    # Walk the objects, lists and dicts (the other values skipped without a call)
    stack: list[Any] = list(simulations)
    while stack:
        value = stack.pop()
        if isinstance(value, Output):
            found.setdefault(id(value), value)
        elif isinstance(value, PyleecanBase):
            if id(value) not in seen:
                seen.add(id(value))
                stack.extend(
                    item
                    for name in reversed(type(value).model_fields)
                    if isinstance(item := getattr(value, name), _CONTAINERS)
                )
        elif isinstance(value, (list, tuple)):
            stack.extend(
                item for item in reversed(value) if isinstance(item, _CONTAINERS)
            )
        elif isinstance(value, dict):
            stack.extend(
                item
                for item in reversed(value.values())
                if isinstance(item, _CONTAINERS)
            )
    return list(found.values())


def _init_worker(payload: bytes) -> None:
    """Set up a process: its simulations, DataKeepers and options, the shared objects; its messages above INFO."""
    global _IN_WORKER
    _IN_WORKER = True
    _WORKER_STATE.update(pickle.loads(payload))
    _WORKER_STATE["shared"] = {
        id(obj): key for key, obj in enumerate(_WORKER_STATE["shared"])
    }
    # Only the warnings and errors of the simulations (the main process logs the results)
    logging.disable(logging.INFO)


def _loads(data: bytes, shared: list[Any]) -> StepResult:
    """Result of a process, its shared objects replaced by the ones of the main process."""
    return _SharedUnpickler(io.BytesIO(data), shared).load()


def _ping() -> bool:
    """Task starting a process."""
    return True


def _run_step(index: int) -> tuple[str, Any]:
    """Run a simulation of the process with its DataKeepers: ("ok", pickled StepResult) or ("error", traceback)."""
    # Import cycle: the multi-simulations import this module
    from pyleecan.simulation.var_simu import VarSimu

    state = _WORKER_STATE
    simulation = state["simulations"][index]
    keepers = state["keepers"]
    try:
        # Run the simulation, its DataKeepers and post-processings
        output = VarSimu.run_multisim_step(
            simulation,
            keepers,
            state["stop_if_error"],
            post_keeper_postproc_list=state["post_keeper_postproc_list"],
            simu_type=state["simu_type"],
        )
        values = [keeper.result[index] for keeper in keepers]
        result = StepResult(index, values, output if state["is_keep_output"] else None)

        # Send it back, the shared objects as references
        buffer = io.BytesIO()
        _SharedPickler(buffer, state["shared"]).dump(result)
        return "ok", buffer.getvalue()
    except Exception:  # noqa: BLE001 (sent to the main process, which raises it)
        return (
            "error",
            f"Simulation {index} failed in its process:\n{traceback.format_exc()}",
        )
    finally:
        # Free the simulation (its output sent)
        state["simulations"].pop(index, None)
