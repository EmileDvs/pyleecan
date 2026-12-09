"""Lagrange polynomials on the nodes of a reference element (1D, and their tensor product for quadrangles)."""

import numpy as np


def lagrange_1d(nodes: np.ndarray, x: float) -> tuple[np.ndarray, np.ndarray]:
    """Return the Lagrange polynomials of the 1D nodes, and their derivatives, at x.

    Parameters
    ----------
    nodes : ndarray
        Distinct coordinates of the nodes
    x : float
        Coordinate where the polynomials are evaluated

    Returns
    -------
    values : ndarray
        Value of the polynomial of each node (1 at its node, 0 at the others)
    derivatives : ndarray
        Derivative of the polynomial of each node
    """
    nodes = np.asarray(nodes, dtype=float)
    values = np.ones(nodes.size)
    derivatives = np.zeros(nodes.size)
    for i, node_i in enumerate(nodes):
        others = np.delete(nodes, i)
        denominator = np.prod(node_i - others)

        # Compute the product of (x - other nodes), and its derivative (sum of the products without one factor)
        factors = x - others
        values[i] = np.prod(factors) / denominator
        derivatives[i] = (
            sum(np.prod(np.delete(factors, k)) for k in range(factors.size))
            / denominator
        )

    return values, derivatives


def lagrange_tensor(
    nodes: np.ndarray, point: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Return the tensor-product Lagrange shape functions of quadrangle nodes, and their gradient, at a point.

    Parameters
    ----------
    nodes : ndarray
        Reference coordinates of the nodes (Nnode, 2), on a grid of 1D coordinates in each direction
    point : ndarray
        Reference coordinates of the point (xi, eta)

    Returns
    -------
    values : ndarray
        Value of the shape function of each node (Nnode)
    gradient : ndarray
        Gradient of the shape functions (2, Nnode): derivatives along xi, then eta
    """
    # Evaluate the 1D polynomials of each direction on its distinct coordinates
    grid_xi = np.unique(nodes[:, 0])
    grid_eta = np.unique(nodes[:, 1])
    L_xi, dL_xi = lagrange_1d(grid_xi, point[0])
    L_eta, dL_eta = lagrange_1d(grid_eta, point[1])

    # Combine the polynomials of the coordinates of each node
    i_xi = np.searchsorted(grid_xi, nodes[:, 0])
    i_eta = np.searchsorted(grid_eta, nodes[:, 1])
    values = L_xi[i_xi] * L_eta[i_eta]
    gradient = np.array([dL_xi[i_xi] * L_eta[i_eta], L_xi[i_xi] * dL_eta[i_eta]])

    return values, gradient
