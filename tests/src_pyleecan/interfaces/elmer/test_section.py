"""Section of an Elmer file: statements with or without a comment."""

from pyleecan.interfaces.elmer.section import Section


def test_section_comment():
    """A statement is a value and an optional comment."""
    section = Section(section="Body")
    section["a"] = (1, "comment")
    section["b"] = (2,)
    assert section._statements == {"a": 1, "b": 2}
    assert section._comments == {"a": "comment", "b": None}
