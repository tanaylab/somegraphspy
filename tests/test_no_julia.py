"""
Test that somegraphspy is pure Python.
"""

import subprocess
import sys


def test_import_starts_no_julia() -> None:
    """
    Importing ``somegraphspy`` never imports ``juliacall``, so it never starts Julia. This runs in a fresh process,
    since the process of the tests may have imported ``juliacall`` for another reason.
    """
    code = "import sys\nimport somegraphspy\nprint('juliacall' in sys.modules)\n"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "False", result.stderr
