"""
Test recording what Julia compiles while our public functions run.
"""

# pylint: disable=missing-function-docstring

import json
import os
import subprocess
import sys
from textwrap import dedent

from somegraphspy.compile_tracing import SWITCH
from somegraphspy.compile_tracing import report

# A graph of ``int8`` values, which no workload makes, so Julia compiles to compile it. Building it is plain Python, so
# it calls nothing which is traced. The second, same graph compiles nothing.
SESSION = dedent("""
    import numpy as np
    import somegraphspy as sg

    values = np.array([1, 2, 3], dtype="int8")
    graph = sg.points_graph(x=sg.VectorTitledData(vector=values), y=sg.VectorTitledData(vector=values))
    graph.compile()
    sg.points_graph(x=sg.VectorTitledData(vector=values), y=sg.VectorTitledData(vector=values)).compile()
    """)


def test_compile_tracing(tmp_path) -> None:
    base_name = tmp_path / "traces" / "traced"
    subprocess.run([sys.executable, "-c", SESSION], env=dict(os.environ, **{SWITCH: str(base_name)}), check=True)

    names = os.listdir(base_name.parent)
    pids = {name.split(".")[1] for name in names}
    assert len(pids) == 1
    pid = pids.pop()
    assert sorted(names) == sorted(f"traced.{pid}.{suffix}" for suffix in ("jl", "jsonl", "py.txt", "txt"))

    records_path = base_name.parent / f"traced.{pid}.jsonl"
    with open(records_path, encoding="utf8") as file:
        entries = [json.loads(line) for line in file]
    assert entries
    assert all(entry["callable"].startswith("somegraphspy.") for entry in entries)
    assert not any(entry["call_site"] == "<string>:6" for entry in entries)
    assert any(
        entry["call_site"] == "<string>:7" and entry["callable"].endswith("Graph.compile") and entry["compiled"]
        for entry in entries
    )
    assert not any(entry["call_site"] == "<string>:8" for entry in entries)

    # The report written at exit, and the report of our Julia packages, which TanayLabUtilities writes when Julia exits.
    with open(base_name.parent / f"traced.{pid}.py.txt", encoding="utf8") as file:
        saved = file.read()
    assert entries[0]["callable"] in saved
    assert entries[0]["callable"] in report(str(records_path))
    assert saved.endswith(f"written when Julia exits: {base_name}.{pid}.txt\n")
    with open(base_name.parent / f"traced.{pid}.txt", encoding="utf8") as file:
        assert "SomeGraphs." in file.read()
