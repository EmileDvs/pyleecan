"""ImportGenVectLin: the step of the linspace."""

import pytest

from pyleecan.import_data.import_gen_vect_lin import ImportGenVectLin


@pytest.mark.parametrize("endpoint, step", [(True, 0.1), (False, 1 / 11)])
def test_comp_step(endpoint, step):
    """The step depends on whether the last point is included."""
    vect = ImportGenVectLin(start=0, stop=1, num=11, endpoint=endpoint)
    assert vect.comp_step() == pytest.approx(step)
