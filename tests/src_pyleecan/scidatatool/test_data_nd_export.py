from os.path import isfile, join

import numpy as np

from pyleecan.scidatatool.data_1d import Data1D
from pyleecan.scidatatool.data_linspace import DataLinspace
from pyleecan.scidatatool.data_time import DataTime


def test_export_2D(tmp_path):
    """Test export."""
    X = DataLinspace(name="time", unit="s", initial=0, final=10, number=11)
    Y = DataLinspace(name="angle", unit="rad", initial=0, final=2 * np.pi, number=21)
    y, x = np.meshgrid(Y.get_values(), X.get_values())
    field = x + y
    Field = DataTime(
        name="Airgap flux density", symbol="B_r", unit="T", axes=[X, Y], values=field
    )

    Field.export_along("time", "angle{°}", save_path=tmp_path)
    assert isfile(join(tmp_path, "B_r_Data.csv"))
    Field.export_along(
        "angle{°}",
        "time=1",
        save_path=tmp_path,
        file_name="B_r_Data_sliced",
    )
    assert isfile(join(tmp_path, "B_r_Data_sliced.csv"))


def test_export_3D(tmp_path):
    """Test export."""
    X = DataLinspace(name="time", unit="s", initial=0, final=10, number=11)
    Y = DataLinspace(name="angle", unit="rad", initial=0, final=2 * np.pi, number=21)
    Z = DataLinspace(name="z", unit="m", initial=-1, final=1, number=3)
    y, x = np.meshgrid(Y.get_values(), X.get_values())
    field = x + y
    field_3d = np.zeros((11, 21, 3))
    for i in range(3):
        field_3d[:, :, i] = (i + 1) * field
    Field = DataTime(
        name="Airgap flux density",
        symbol="B_r",
        unit="T",
        axes=[X, Y, Z],
        values=field_3d,
    )

    Field.export_along(
        "angle{°}",
        "time=1",
        save_path=tmp_path,
        file_name="B_r_Data3D_sliced",
    )
    assert isfile(join(tmp_path, "B_r_Data3D_sliced.csv"))
    Field.export_along(
        "time",
        "angle{°}",
        "z",
        save_path=tmp_path,
        is_multiple_files=True,
        is_2D=False,
    )
    assert isfile(join(tmp_path, "B_r_Data_z0.0.csv"))
    assert isfile(join(tmp_path, "B_r_Data_z1.0.csv"))
    assert isfile(join(tmp_path, "B_r_Data_z-1.0.csv"))
    Field.export_along(
        save_path=tmp_path,
        is_multiple_files=True,
        file_name="B_r_withoutargs",
        is_2D=False,
    )
    assert isfile(join(tmp_path, "B_r_withoutargs_z0.0.csv"))
    assert isfile(join(tmp_path, "B_r_withoutargs_z1.0.csv"))
    assert isfile(join(tmp_path, "B_r_withoutargs_z-1.0.csv"))


def test_export_latex(tmp_path):
    """Orders labelled in LaTeX: the CSV names them without $, { and }, a column each."""
    X = DataLinspace(name="time", unit="s", initial=0, final=10, number=11)
    Y = Data1D(
        name="order",
        unit="",
        values=["H24 ($3f_{e}$)", "H48 ($6f_{e}$)"],
        is_components=True,
    )
    Field = DataTime(
        name="Airgap flux density",
        symbol="B_r",
        unit="T",
        axes=[X, Y],
        values=np.arange(22.0).reshape(11, 2),
    )
    Field.export_along(
        "time",
        "order[0,1]",
        save_path=tmp_path,
        file_name="B_r_Data3D_latex",
    )
    lines = (tmp_path / "B_r_Data3D_latex.csv").read_text().splitlines()
    assert lines[0] == "B_r,Airgap flux density,[T],"
    assert [cell.strip() for cell in lines[1].split(",")] == [
        "Time [s]/ order",
        "order=H24 (3f_e)",
        "order=H48 (6f_e)",
    ]
    assert lines[2:4] == ["0.0,0.0,1.0", "1.0,2.0,3.0"]
    assert len(lines) == 2 + 11
