from __future__ import annotations

from typing import TYPE_CHECKING

from pyleecan.mesh.gauss_point import GaussPoint

if TYPE_CHECKING:
    import numpy as np


class FPGNTri(GaussPoint):
    """Store gauss point for triangle elements.

    Attributes
    ----------
    nb_gauss_point : int, default 3
        Nb of gauss point to be used
    """

    nb_gauss_point: int = 3

    def get_gauss_points(self) -> tuple[np.ndarray, np.ndarray, int]:
        """Return the gauss points and weights for Triangle3 element."""

        raise NotImplementedError(
            "Quadpy is not possible to use anymore, need to rewrite this method"
        )
