"""Reading and checks of a FEMM model file (tools/femm/fem_file.py), on a file written by hand."""

import sys

import numpy as np

from tests.data import REPO_DIR

sys.path.insert(0, str(REPO_DIR / "tools" / "femm"))

from fem_file import main, read_fem

FEM = """[Format]      =  4.0
[BdryProps]  = 1
  <BeginBdry>
    <BdryName> = "bc_A0"
    <BdryType> = 0
  <EndBdry>
[BlockProps]  = 2
  <BeginBlock>
    <BlockName> = "Iron"
    <Mu_x> = 2500
    <H_c> = 0
    <BHPoints> = 0
  <EndBlock>
  <BeginBlock>
    <BlockName> = "Magnet"
    <Mu_x> = 1.05
    <H_c> = 900000
    <BHPoints> = 0
  <EndBlock>
[CircuitProps]  = 1
  <BeginCircuit>
    <CircuitName> = "Circs0"
    <TotalAmps_re> = 5
    <CircuitType> = 1
  <EndCircuit>
[NumPoints] = 8
1\t0\t0\t0
0\t1\t0\t0
-1\t0\t0\t0
0\t-1\t0\t0
2\t0\t0\t0
0\t2\t0\t0
-2\t0\t0\t0
0\t-2\t0\t0
[NumSegments] = 4
0\t4\t0.1\t0\t0\t1
1\t5\t0.1\t0\t0\t1
2\t6\t0.1\t0\t0\t1
3\t7\t0.1\t0\t0\t1
[NumArcSegments] = 4
0\t1\t90\t5\t0\t0\t0\t0
1\t2\t90\t5\t1\t0\t20\t0
2\t3\t90\t5\t1\t0\t20\t0
3\t0\t90\t5\t1\t0\t20\t0
[NumHoles] = 0
[NumBlockLabels] = 2
1.5\t0.5\t1\t0.1\t0\t0\t20\t1\t0
-1.5\t0.5\t2\t0.1\t1\t45\t21\t1\t0
"""
"""Ring of radius 1 to 2 cut in four: the inner circle with its boundary condition except on its first quarter"""


def test_read_fem(tmp_path):
    """Points, lines with their boundary conditions and groups, labels, materials and circuits."""
    path = tmp_path / "model.fem"
    path.write_text(FEM, encoding="latin-1")
    fem = read_fem(path)
    assert len(fem.points) == 8 and len(fem.lines) == 8
    assert fem.points[1] == 1j
    arcs = fem.lines_on_circle(1)
    assert [line.boundary for line in arcs] == ["", "bc_A0", "bc_A0", "bc_A0"]
    assert [line.group for line in arcs] == [0, 20, 20, 20]
    assert [label.material for label in fem.labels] == ["Iron", "Magnet"]
    assert fem.labels[1].magdir == 45 and fem.labels[1].circuit == "Circs0"
    assert fem.circuits == {"Circs0": 5}
    assert "magnet at 161.57 deg" in fem.summary()
    assert "1 lines with boundary 'none'" not in fem.summary()


def test_periodicity_errors(tmp_path):
    """The quarter without boundary condition and the one before: their images differ; the half turn too."""
    path = tmp_path / "model.fem"
    path.write_text(FEM, encoding="latin-1")
    fem = read_fem(path)
    errors = fem.periodicity_errors(4)
    assert len(errors) == 2
    assert all("image with boundary" in error for error in errors)
    assert "at 45.00 deg, r = 1000.000 mm (boundary '', group 0)" in errors[0]
    # Without the missing boundary condition: periodic
    fem.lines[4].boundary = "bc_A0"
    assert fem.periodicity_errors(4) == []
    assert fem.periodicity_errors(2) == []
    # A rotation which maps no point to a point
    assert len(fem.periodicity_errors(8)) == 8 + 8
    assert np.isclose(abs(fem.points[0]), 1)


def test_main(tmp_path, capsys):
    """Summary, periodicity, lines of a circle, figure."""
    path = tmp_path / "model.fem"
    path.write_text(FEM, encoding="latin-1")
    figure = tmp_path / "geometry.png"
    main([str(path), "--sym", "4", "--radius", "1", "--plot", str(figure)])
    printed = capsys.readouterr().out
    assert "periodicity 4: 2 errors" in printed
    assert "r = 1000 mm: 0.00 -> 90.00 deg, boundary 'none', group 0" in printed
    assert figure.exists()
