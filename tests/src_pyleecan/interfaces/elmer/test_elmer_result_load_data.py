from os.path import join

import pytest

from pyleecan.interfaces.elmer.elmer_results import ElmerResults
from tests.data import TEST_DATA_DIR

COLUMNS = [
    "Iteration step",
    "Boundary condition",
    "Node index",
    "coordinate 1",
    "coordinate 2",
    "coordinate 3",
    "displacement 1",
    "displacement 2",
    "principal stress 1",
    "principal stress 2",
    "vonmises",
]
"""Columns of LineValues.dat (LineValues.dat.names)"""


def test_load_data():
    """The columns of a SaveLine file of Elmer (145 nodes of a boundary), all or some, by their names; no file: False."""
    res = ElmerResults()
    res.file = join(TEST_DATA_DIR, "struct_elmer/LineValues.dat")
    res.columns = COLUMNS
    assert res.load_data()

    # Values of the first node
    assert list(res.data) == COLUMNS
    assert all(len(values) == 145 for values in res.data.values())
    assert res.data["Node index"][0] == 114
    assert res.data["displacement 1"][0] == pytest.approx(8.21582497338e-6)
    assert res.data["vonmises"][0] == pytest.approx(4.33833928989e7)

    # Some columns, numbered from 1 (the ones of the file before)
    res = ElmerResults(
        file=join(TEST_DATA_DIR, "struct_elmer/LineValues.dat"),
        usecols=[3, 11],
        columns=["Node index", "vonmises"],
    )
    assert res.load_data()
    assert res.data["Node index"][0] == 114
    assert res.data["vonmises"][0] == pytest.approx(4.33833928989e7)

    # Missing file
    res.file = join(TEST_DATA_DIR, "struct_elmer/missing.dat")
    assert not res.load_data()
