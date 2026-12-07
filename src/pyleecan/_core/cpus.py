"""Number of cores of the computer: the logical ones (hyper-threading included), the physical ones.

The workers of FEMM (one FEMM process each) use the logical cores; the multi-simulations of pyleecan in processes,
numerical work on arrays, the physical ones (two processes on the logical cores of a physical core share its
arithmetic units and its memory bandwidth).
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
from functools import cache
from pathlib import Path


def get_nb_cores(*, logical: bool) -> int:
    """Number of cores of the computer.

    Parameters
    ----------
    logical : bool
        True for the logical cores (``os.cpu_count``), False for the physical ones (the logical ones when they can
        not be read)

    Returns
    -------
    nb_core : int
        Number of cores, at least 1
    """
    nb_logical = os.cpu_count() or 1
    if logical:
        return nb_logical
    nb_physical = _nb_physical_cores()
    return min(nb_physical, nb_logical) if nb_physical else nb_logical


@cache
def _nb_physical_cores() -> int | None:
    """Number of physical cores read from the system, None when it can not be read."""
    try:
        if sys.platform == "win32":
            return _nb_physical_cores_windows()
        if sys.platform == "darwin":
            # Number of physical cores given by the system
            text = subprocess.run(
                ["sysctl", "-n", "hw.physicalcpu"],
                capture_output=True,
                text=True,
                check=True,
                timeout=5,
            ).stdout
            return int(text.strip())
        return _nb_physical_cores_linux()
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def _nb_physical_cores_linux() -> int | None:
    """Physical cores of Linux: the distinct (package, core) pairs of the topology of the logical cores."""
    cores = set()
    for topology in Path("/sys/devices/system/cpu").glob("cpu[0-9]*/topology"):
        package = (topology / "physical_package_id").read_text().strip()
        core = (topology / "core_id").read_text().strip()
        cores.add((package, core))
    return len(cores) or None


def _nb_physical_cores_windows() -> int | None:
    """Physical cores of Windows: the processor cores of GetLogicalProcessorInformation."""

    class _Information(ctypes.Structure):
        """SYSTEM_LOGICAL_PROCESSOR_INFORMATION: mask, relationship, then a union of 16 bytes."""

        _fields_ = [
            ("ProcessorMask", ctypes.c_size_t),
            ("Relationship", ctypes.c_int),
            ("Union", ctypes.c_byte * 16),
        ]

    kernel32 = ctypes.windll.kernel32  # ty: ignore[unresolved-attribute] (Windows)
    size = ctypes.c_ulong(0)
    kernel32.GetLogicalProcessorInformation(None, ctypes.byref(size))
    count = size.value // ctypes.sizeof(_Information)
    if count == 0:
        return None
    buffer = (_Information * count)()
    if not kernel32.GetLogicalProcessorInformation(buffer, ctypes.byref(size)):
        return None

    # Count the processor cores (RelationProcessorCore: 0)
    return sum(1 for information in buffer if information.Relationship == 0) or None
