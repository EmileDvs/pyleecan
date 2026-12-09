from __future__ import annotations

from typing import TYPE_CHECKING

from pyleecan.post.post import Post

if TYPE_CHECKING:
    from pyleecan.output.output import Output


class PostMethod(Post):
    """Abstract class for post-processing defined in the method run."""

    def run(self, output: Output) -> None:
        """Method to raise an NotImplementedError."""
        raise NotImplementedError
