"""
Test the files vendored from somegraphsts.
"""

from importlib.resources import files
from pathlib import Path

from somegraphspy.julia_import import jl


def test_vendored_commit() -> None:
    """
    The vendored files come from the somegraphsts commit whose schema ``SomeGraphs.jl`` writes the wire messages with.
    The first line of each ``SOURCE`` is the repository's name and the commit. Only the commits are compared, since
    each package writes the repository's name as it was when it fetched.
    """
    source_lines = (files("somegraphspy") / "vendored" / "SOURCE").read_text(encoding="utf8").splitlines()
    julia_package = Path(str(jl.pathof(jl.SomeGraphs))).parent.parent
    julia_source = (julia_package / "vendored" / "SOURCE").read_text(encoding="utf8").strip()
    assert source_lines[0].split()[1] == julia_source.split()[1]
