"""DriveWave: a voltage or current given by its waveform."""

import numpy as np

from pyleecan.electrical.drive_wave import DriveWave
from pyleecan.import_data.import_matrix_val import ImportMatrixVal
from pyleecan.output.output import Output
from pyleecan.scidatatool.data_1d import Data1D
from pyleecan.simulation.simu1 import Simu1


def test_drive_wave():
    """OutElec.time does not exist."""
    drive = DriveWave(wave=ImportMatrixVal(value=np.ones((3, 4))), is_current=True)
    assert drive.get_wave().axes[1].get_length() == 4
    output = Output(simu=Simu1())
    times = np.array([0.0, 0.1, 0.2, 0.3])
    output.elec.axes_dict = {"time": Data1D(name="time", unit="s", values=times)}
    wave = drive.get_wave(output=output)
    assert wave.symbol == "I" and wave.axes[1].get_values().tolist() == times.tolist()
