"""find_binary: an Elmer binary not found."""

import pytest

from pyleecan.interfaces.elmer.utils.find_binary import find_binary


def test_find_binary_elmer():
    """A binary not found raises an error naming it."""
    with pytest.raises(FileNotFoundError, match="ElmerNothing"):
        find_binary("ElmerNothing")
