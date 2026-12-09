import numpy as np
from numpy.testing import assert_array_almost_equal

from pyleecan._core.equality import differences
from pyleecan.scidatatool.data_1d import Data1D
from pyleecan.scidatatool.data_linspace import DataLinspace
from pyleecan.scidatatool.data_pattern import DataPattern
from pyleecan.scidatatool.data_time import DataTime
from pyleecan.scidatatool.norm_ref import NormRef as Norm_ref
from pyleecan.scidatatool.vector_field import VectorField


def test_one_comp():
    x = np.array(
        [
            6,
            6 * np.sqrt(2) / 2,
            0,
            -6 * np.sqrt(2) / 2,
            -6,
            -6 * np.sqrt(2) / 2,
            0,
            6 * np.sqrt(2) / 2,
        ]
    )
    y = np.array(
        [
            0,
            6 * np.sqrt(2) / 2,
            6,
            6 * np.sqrt(2) / 2,
            0,
            -6 * np.sqrt(2) / 2,
            -6,
            -6 * np.sqrt(2) / 2,
        ]
    )
    X = Data1D(
        name="x",
        unit="m",
        values=x,
    )
    Y = Data1D(
        name="y",
        unit="m",
        values=y,
    )
    field = np.ones((8, 8))
    comp_x = DataTime(
        name="field",
        symbol="X_x",
        axes=[X, Y],
        values=field,
    )
    Field = VectorField(name="field", symbol="X_r", components={"comp_x": comp_x})
    result = Field.get_xyz_along("x", "y")
    assert_array_almost_equal(field, result["comp_x"])
    assert_array_almost_equal(np.zeros((8, 8)), result["comp_y"])
    assert_array_almost_equal(np.zeros((8, 8)), result["comp_z"])


def test_xyz_integration():
    f = 50
    Time = DataLinspace(
        name="time",
        unit="s",
        initial=0,
        final=1 / f,
        number=10,
        include_endpoint=False,
    )
    Angle = DataLinspace(
        name="angle",
        unit="rad",
        initial=0,
        final=2 * np.pi,
        number=20,
        include_endpoint=False,
    )
    ta, at = np.meshgrid(Time.get_values(), Angle.get_values())
    field = 5 * np.cos(2 * np.pi * f * ta + 3 * at)
    Field_r = DataTime(
        name="Radial field",
        symbol="X_r",
        unit="m",
        normalizations={"ref": Norm_ref(ref=2e-5)},
        axes=[Time, Angle],
        values=field.T,
    )
    Field_t = DataTime(
        name="Tangential field",
        symbol="X_t",
        unit="m",
        normalizations={"ref": Norm_ref(ref=2e-5)},
        axes=[Time, Angle],
        values=-field.T,
    )
    VecField = VectorField(
        name="Example field",
        symbol="X",
        components={"radial": Field_r, "tangential": Field_t},
    )
    result = VecField.get_xyz_along("time", "angle=sum")
    assert result["comp_x"].shape == (10,)

    VecField_ft = VecField.time_to_freq()
    result = VecField_ft.get_xyz_along("time", "angle")
    assert result["comp_x"].shape == (10, 20)

    VecField_ft = VecField.time_to_freq()
    result = VecField_ft.get_xyz_along("time", "angle=sum")
    assert result["comp_x"].shape == (10,)


def test_xyz_rphiz():
    f = 50
    Time = DataLinspace(
        name="time",
        unit="s",
        initial=0,
        final=1 / f,
        number=10,
        include_endpoint=False,
    )
    Angle = DataLinspace(
        name="angle",
        unit="rad",
        initial=0,
        final=2 * np.pi,
        number=20,
        include_endpoint=False,
    )
    ta, at = np.meshgrid(Time.get_values(), Angle.get_values())
    field = 5 * np.cos(2 * np.pi * f * ta + 3 * at)
    Field_r = DataTime(
        name="Radial field",
        symbol="X_r",
        unit="m",
        normalizations={"ref": Norm_ref(ref=2e-5)},
        axes=[Time, Angle],
        values=field.T,
    )
    Field_t = DataTime(
        name="Tangential field",
        symbol="X_t",
        unit="m",
        normalizations={"ref": Norm_ref(ref=2e-5)},
        axes=[Time, Angle],
        values=-field.T,
    )
    VecField = VectorField(
        name="Example field",
        symbol="X",
        components={"radial": Field_r, "tangential": Field_t},
    )
    VecField_xyz = VecField.to_xyz()
    assert_array_almost_equal(
        VecField_xyz.components["comp_x"].values.T,
        field * np.cos(at) + field * np.sin(at),
    )
    assert_array_almost_equal(
        VecField_xyz.components["comp_y"].values.T,
        field * np.sin(at) - field * np.cos(at),
    )

    VecField_rphiz = VecField.to_rphiz()
    assert_array_almost_equal(
        VecField_rphiz.components["radial"].values.T,
        field,
    )
    assert_array_almost_equal(
        VecField_rphiz.components["tangential"].values.T,
        -field,
    )


def test_xyz_sym():
    f = 50
    Time = DataLinspace(
        name="time",
        unit="s",
        initial=0,
        final=1 / f,
        number=10,
        include_endpoint=False,
        symmetries={"period": 5},
    )
    Angle = DataLinspace(
        name="angle",
        unit="rad",
        initial=0,
        final=2 * np.pi / 4,
        number=20,
        include_endpoint=False,
        symmetries={"antiperiod": 4},
    )
    Slice = DataPattern(
        name="z",
        unit="m",
        values=[-0.5],
        values_whole=[-0.5, 0.5],
        rebuild_indices=[0, 0],
    )
    field = np.zeros((10, 20, 1))
    at, ta = np.meshgrid(
        Angle.get_values(is_smallestperiod=True),
        Time.get_values(is_smallestperiod=True),
    )
    field[:, :, 0] = 5 * np.cos(2 * np.pi * f * ta + 3 * at)
    Field_r = DataTime(
        name="Radial field",
        symbol="X_r",
        unit="m",
        normalizations={"ref": Norm_ref(ref=2e-5)},
        axes=[Time, Angle, Slice],
        values=field,
    )
    VecField = VectorField(
        name="Example field",
        symbol="X",
        components={"radial": Field_r},
    )

    VecField_xyz = VecField.to_xyz()
    assert VecField_xyz.components["comp_x"].values.shape == (10, 20, 1)

    VecField_rphiz = VecField_xyz.to_rphiz()
    assert differences(VecField_rphiz, VecField) == [
        "len(self.components)"
    ]  # Now contains tangential comp
    assert differences(
        VecField_rphiz.components["radial"], VecField.components["radial"]
    )


def test_get_vectorfield():
    f = 50
    Time = DataLinspace(
        name="time",
        unit="s",
        initial=0,
        final=1 / f,
        number=10,
        include_endpoint=False,
    )
    Angle = DataLinspace(
        name="angle",
        unit="rad",
        initial=0,
        final=2 * np.pi,
        number=20,
        include_endpoint=False,
    )
    ta, at = np.meshgrid(Time.get_values(), Angle.get_values())
    field = 5 * np.cos(2 * np.pi * f * ta + 3 * at)
    Field_r = DataTime(
        name="Radial field",
        symbol="X_r",
        unit="m",
        normalizations={"ref": Norm_ref(ref=2e-5)},
        axes=[Time, Angle],
        values=field.T,
    )
    Field_t = DataTime(
        name="Tangential field",
        symbol="X_t",
        unit="m",
        normalizations={"ref": Norm_ref(ref=2e-5)},
        axes=[Time, Angle],
        values=-field.T,
    )
    VecField = VectorField(
        name="Example field",
        symbol="X",
        components={"radial": Field_r, "tangential": Field_t},
    )
    VecField_sliced = VecField.get_vectorfield_along("time", "angle[0]")
    assert_array_almost_equal(
        VecField_sliced.components["radial"].values[:, 0],
        VecField.components["radial"].values[:, 0],
    )


def test_change_periodicity_stator_to_rotor():
    """Airgap flux density changed from the stator side to the rotor side, at the rotor speed.

    The field of the rotor, B0*cos(p*(alpha - Omega*t)), turns at the rotor speed: constant on the rotor side,
    B0*cos(p*alpha_r). The slotting of the stator, B1*cos(Zs*alpha), is fixed on the stator side and turns on the
    rotor side: B1*cos(Zs*(alpha_r + Omega*t)). Fractional slots (Zs = 24, p = 10, angle period pi): the field is
    stored on 1/p revolution, a time the rotor turns of 2*pi/p, not an angle period; the time axis is extended to
    half a revolution (rotor turned of pi) before the change of referential.
    """
    # Define the axes on the stator side: 1/p revolution, half the circumference
    Zs, p, N0 = 24, 10, 600  # slots, pole pairs, rotor speed [rpm]
    Omega = 2 * np.pi * N0 / 60  # rotor speed [rad/s]
    T_rev = 60 / N0  # time of one revolution [s]
    Time = DataLinspace(
        name="time",
        unit="s",
        initial=0,
        final=T_rev / p,
        number=40,
        include_endpoint=False,
        symmetries={"period": p},
    )
    # Angle step: the rotor turns of a whole number of steps in one time step (exact change of referential)
    Angle = DataLinspace(
        name="angle",
        unit="rad",
        initial=0,
        final=np.pi,
        number=200,
        include_endpoint=False,
        symmetries={"period": 2},
    )
    z = DataPattern(name="z", unit="m", values=np.array([0.0]))

    # Compute the field of the rotor and the slotting of the stator, radial and tangential
    xangle, xtime = np.meshgrid(
        Angle.get_values(is_smallestperiod=True),
        Time.get_values(is_smallestperiod=True),
    )
    B0, B1, Bt0 = 1.0, 0.2, 0.1  # amplitudes [T]
    B_rad = B0 * np.cos(p * (xangle - Omega * xtime)) + B1 * np.cos(Zs * xangle)
    B_tan = Bt0 * np.sin(p * (xangle - Omega * xtime))
    B = VectorField(
        name="airgap flux density",
        symbol="B",
        components={
            "radial": DataTime(
                name="B_r",
                symbol="B_r",
                unit="T",
                axes=[Time, Angle, z],
                values=B_rad[:, :, None],
            ),
            "tangential": DataTime(
                name="B_t",
                symbol="B_t",
                unit="T",
                axes=[Time, Angle, z],
                values=B_tan[:, :, None],
            ),
        },
    )

    # Extend the time axis to half a revolution: the same field, the same axes for the two components
    B_ext = B.change_periodicity(per_a_new=2, per_t_new=2)
    radial, tangential = B_ext.components["radial"], B_ext.components["tangential"]
    assert (
        radial.axes[0].symmetries == {"period": 2}
        and radial.axes[0].get_length() == 400
    )
    assert radial.axes[1].symmetries == {"period": 2}
    assert radial.axes == tangential.axes
    for comp in ("radial", "tangential"):
        assert_array_almost_equal(
            B_ext.get_rphiz_along("time", "angle")[comp],
            B.get_rphiz_along("time", "angle")[comp],
        )

    # Change to the referential of the rotor (speed of the new referential)
    B_rot = B_ext.change_referential(N0, is_waveform=True, sym_t_new={"period": 2})
    result = B_rot.get_rphiz_along("time[smallestperiod]", "angle[smallestperiod]")
    xangle_r, xtime_r = np.meshgrid(result["angle"], result["time"])

    # Check the field of the rotor constant, the slotting turning at Zs times the rotor speed
    expected_rad = B0 * np.cos(p * xangle_r) + B1 * np.cos(
        Zs * (xangle_r + Omega * xtime_r)
    )
    assert_array_almost_equal(result["radial"].squeeze(), expected_rad)
    assert_array_almost_equal(
        result["tangential"].squeeze(), Bt0 * np.sin(p * xangle_r)
    )

    # Without the extension of the time axis, the slotting is wrong on the rotor side
    B_rot = B.change_referential(N0, is_waveform=True, sym_t_new={"period": p})
    result = B_rot.get_rphiz_along("time", "angle[smallestperiod]")
    xangle_r, xtime_r = np.meshgrid(result["angle"], result["time"])
    expected_rad = B0 * np.cos(p * xangle_r) + B1 * np.cos(
        Zs * (xangle_r + Omega * xtime_r)
    )
    assert np.abs(result["radial"].squeeze() - expected_rad).max() > B1
