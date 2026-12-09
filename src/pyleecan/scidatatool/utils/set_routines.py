"""Union and intersection of axes, with a tolerance."""

from __future__ import annotations

from typing import Any

import numpy as np


def union1d_tol(
    ar1: np.ndarray,
    ar2: np.ndarray,
    tol: float = 1e-6,
    is_abs_tol: bool = False,
    return_indices: bool = False,
) -> Any:
    """Return the intersect1d values of the input array a given tolerance tol.

    Parameters
    ----------
    ar1 : ndarray
        First array to union values
    ar2 : ndarray
        Second array to union values
    tol : Float
        the tolerance value
    is_abs_tol : bool
        True to apply absolute tolerance regarding maximum absolute value in (ar1, ar2)
    return_indices : bool
        True to return indices

    Returns
    -------
    b : ndarray
        array containing unioned values
    Ia : ndarray
        index array such as ar1 = b[Ia]
    Ib : ndarray
        index array such as ar2 = b[Ib]
    """

    # Get union values as unique values in both arrays
    b = unique_tol(
        np.concatenate((ar1, ar2)),
        tol=tol,
        is_abs_tol=is_abs_tol,
        return_index=False,
        return_inverse=False,
    )

    if return_indices:
        # Map union values with values in 1st array
        Ia = np.argmin(np.abs(b[:, None] - ar1[None, :]), axis=0)
        # Map union values with values in 2nd array
        Ib = np.argmin(np.abs(b[:, None] - ar2[None, :]), axis=0)

        return b, Ia, Ib

    else:
        return b


def unique_tol(
    a: np.ndarray,
    tol: float = 1e-6,
    is_abs_tol: bool = False,
    return_index: bool = False,
    return_inverse: bool = False,
    return_counts: bool = False,
    is_stable: bool = False,
    axis: int = 0,
) -> Any:
    """Return the unique values of the input array a given tolerance tol.

    Parameters
    ----------
    a : ndarray
        the array to calculate unique values
    tol : Float
        the tolerance value
    is_abs_tol : bool
        True to apply absolute tolerance regarding maximum absolute value in a
    return_index : bool
        to return direct index
    return_inverse : bool
        to return inverse index
    return_counts : bool
        to return occurrences count
    is_stable: bool
        to return unique array with stable order (not sorted)
    axis : int
        Axis index on which to calculate unique values

    Returns
    -------
    b : ndarray
        array containing unique values
    Ia : ndarray
        direct index array such as b=a[Ia] if is stable, else b=sort(a[Ia])
    Ib: ndarray
        inverse index array such as a=b[Ib]
    count0: ndarray
        array counting occurrences for each unique value
    """

    if not is_abs_tol:
        tol = get_relative_tolerance(a, tol)

    # Find the unique values (sorted), their first index, the inverse index and the counts
    res_tuple: Any = np.unique(
        np.round(a / tol),
        return_index=True,
        return_inverse=True,
        return_counts=True,
        axis=axis,
    )
    Ia, Ib, count0 = res_tuple[1], res_tuple[2].ravel(), res_tuple[3]

    # Order the unique values by their first occurrence
    if is_stable:
        order = np.argsort(Ia)
        Ia, count0 = Ia[order], count0[order]
        Ib = np.argsort(order)[Ib]

    b = a[Ia]

    # Return the arrays asked, in this order
    outputs = [b]
    if return_index:
        outputs.append(Ia)
    if return_inverse:
        outputs.append(Ib)
    if return_counts:
        outputs.append(count0)
    return tuple(outputs) if len(outputs) > 1 else b


def intersect1d_tol(
    ar1: np.ndarray,
    ar2: np.ndarray,
    tol: float = 1e-6,
    is_abs_tol: bool = False,
    return_indices: bool = False,
    assume_unique: bool = False,
) -> Any:
    """Return the intersect1d values of the input array a given tolerance tol.

    Parameters
    ----------
    ar1 : ndarray
        First array to intersect values
    ar2 : ndarray
        Second array to intersect values
    tol : Float
        the tolerance value
    is_abs_tol : bool
        True to consider absolute tolerance, False to consider relative tolerance
    return_indices : bool
        True to return original indices for both input arrays
    assume_unique : bool
        True to assume values are unique in both input arrays

    Returns
    -------
    b : ndarray
        array containing common values
    Ia : ndarray
        array of indices such as b = ar1[Ia]
    Ib : ndarray
        array of indices such as b = ar2[Ib]
    """

    if not is_abs_tol:
        tol = get_relative_tolerance(ar1, tol)

    _, Ia, Ib = np.intersect1d(
        np.floor(ar1 / tol),
        np.floor(ar2 / tol),
        assume_unique=assume_unique,
        return_indices=True,
    )

    b = ar1[Ia]

    if return_indices:
        return b, Ia, Ib
    else:
        return b


def get_relative_tolerance(a: np.ndarray, atol: float) -> float:
    """Calculate relative tolerance given an array a and an absolute tolerance.

    Parameters
    ----------
    a : ndarray
        array for which to calculate relative tolerance
    atol : float
        absolute tolerance

    Returns
    -------
    rtol : float
        relative tolerance
    """

    rtol = atol * np.max(np.abs(a))

    if rtol > 1 or rtol == 0:
        # threshold tol to 1
        rtol = 1

    return rtol
