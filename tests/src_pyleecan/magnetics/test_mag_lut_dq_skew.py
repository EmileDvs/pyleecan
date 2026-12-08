"""MagLUTdq of a skewed machine from a table without skew (Toyota Prius, FEMM).

A slice whose rotor is shifted by delta is the machine without skew at the time shifted by the time the rotor takes to
turn by delta, at the dq currents of the same phase currents at that time (their angle shifted by p delta).
"""

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.errors import InputError
from pyleecan.loss import LossModelMagnet, LossModelSteinmetz
from pyleecan.machine import Skew
from pyleecan.magnetics import MagFEMM, MagLUT, MagLUTdq, Magnetics
from pyleecan.output import LUTdq
from pyleecan.simulation import InputCurrent, OPdq, Simu1, SliceModel, VarLoadCurrent

NT = 48
"""Time steps of one revolution: 7.5 degrees, the shifts of the slices are whole time steps"""


def simulation(Id, Iq, mag, *, skew=None, shifts=None):
    """Simulation of the Toyota Prius at 1000 rpm: a rotor skew, or slices of given rotor shifts [deg]."""
    machine = load_machine("Toyota_Prius")
    machine.rotor.skew = skew
    simu = Simu1(name="mag_lut_dq_skew", machine=machine)
    simu.input = InputCurrent(
        OP=OPdq(N0=1000, Id_ref=Id, Iq_ref=Iq), Nt_tot=NT, Na_tot=1024
    )
    if shifts is not None:
        L = machine.rotor.L1
        z_list = list(np.linspace(-L / 2, L / 2, 2 * len(shifts)))
        mag.Slice_enforced = SliceModel(
            Nslices=len(z_list),
            z_list=z_list,
            angle_rotor=np.radians(np.repeat(shifts, 2)),
            angle_stator=np.zeros(len(z_list)),
            L=L,
            is_step=True,
            is_skew=True,
        )
    simu.mag = mag
    return simu


def mag_femm():
    return MagFEMM(
        is_periodicity_a=True, is_periodicity_t=True, nb_worker=4, Kmesh_fineness=0.5
    )


@pytest.fixture(scope="module")
def LUT_fine():
    """Table without skew, 3 x 3 currents, 48 time steps a revolution."""
    simu = simulation(0, 0, mag_femm())
    Id, Iq = np.meshgrid([-100.0, -50.0, 0.0], [0.0, 100.0, 200.0], indexing="ij")
    OP = np.column_stack([np.full(Id.size, 1000.0), Id.ravel(), Iq.ravel()])
    simu.var_simu = VarLoadCurrent(is_keep_all_output=True)
    simu.var_simu.set_OP_array(
        OP, "N0", "Id", "Iq", is_update_input=True, input_index=0, simu=simu
    )
    LUT = LUTdq(simu=simu, angle_skew_max=np.radians(22.5))  # Shifts of the tests
    LUT.simu.run(output=LUT)
    return LUT


def mag_lut(LUT, **kwargs):
    return MagLUTdq(
        LUT_enforced=LUT, is_periodicity_a=True, is_periodicity_t=True, **kwargs
    )


@pytest.mark.femm
def test_slices_at_table_points(LUT_fine):
    """Slices on points of the table: the flux density, flux linkage and torque of FEMM.

    Slices whose dq currents are points of the table (Id = 0, Iq = 100 A turned by 90 electrical degrees: Id = -100 A,
    Iq = 0) and whose shifts are whole time steps.
    """
    shifts = [0, -22.5]  # 4 x 22.5 = 90 electrical degrees, 3 time steps
    femm = simulation(0, 100, mag_femm(), shifts=shifts).run()
    for type_torque in ("MST", "model"):
        lut = simulation(
            0, 100, mag_lut(LUT_fine, type_torque=type_torque), shifts=shifts
        ).run()
        assert lut.mag.Tem_av == pytest.approx(femm.mag.Tem_av, rel=1e-3), type_torque
        assert lut.mag.Tem_rip_pp == pytest.approx(
            femm.mag.Tem_rip_pp, rel=1e-2, abs=0.1
        )
    for get in (
        lambda out: out.mag.B.components["radial"].get_along("time", "angle", "z"),
        lambda out: out.mag.Phi_wind_slice["Stator-0"].get_along("time", "phase", "z"),
    ):
        values, ref = get(lut), get(femm)
        symbol = next(key for key in ref if key not in ("time", "angle", "phase", "z"))
        np.testing.assert_allclose(values[symbol], ref[symbol], atol=1e-6)


@pytest.mark.femm
def test_step_skew(LUT_fine):
    """A step skew of one slot pitch: the torque of FEMM and of the table.

    3 steps, rotor shifts of half a time step: the table interpolated in time by its Fourier series. The torque of FEMM
    (its average lowered by the skew, its ripple too), and the mean of the torques of the table at the currents turned
    by p delta.
    """
    skew = Skew(type_skew="linear", is_step=True, rate=1, Nstep=3)
    femm = simulation(-50, 100, mag_femm(), skew=skew).run()
    lut = simulation(-50, 100, mag_lut(LUT_fine), skew=skew).run()
    unskewed = simulation(-50, 100, mag_lut(LUT_fine)).run()
    assert lut.mag.Tem_av == pytest.approx(femm.mag.Tem_av, rel=0.02)
    assert lut.mag.Tem_av < unskewed.mag.Tem_av
    assert lut.mag.Tem_rip_pp < unskewed.mag.Tem_rip_pp
    # Torque of the table: the average of a slice is the one of the table at its dq currents
    model = simulation(-50, 100, mag_lut(LUT_fine, type_torque="model"), skew=skew)
    model = model.run().mag.Tem_av
    angles = np.radians([-15, 0, 15])  # p delta: 4 pole pairs, shifts of 3.75 degrees
    currents = (-50 + 100j) * np.exp(1j * angles)
    slices = [
        simulation(z.real, z.imag, mag_lut(LUT_fine, type_torque="model")).run()
        for z in currents
    ]
    assert model == pytest.approx(np.mean([out.mag.Tem_av for out in slices]), rel=1e-9)


@pytest.mark.femm
@pytest.mark.parametrize("is_step", [True, False])
def test_skew_grid(LUT_fine, is_step):
    """The grid of the skewed machine (get_skew_grid) at a dq current of the table.

    The winding flux linkage of MagLUTdq integrated along z, its dq components averaged over time, its torque and torque
    ripple (type_torque="model"); the slices as rotations of the dq currents by p delta (get_skew_rotations).
    """
    skew = Skew(type_skew="linear", is_step=is_step, rate=1, Nstep=3)
    out = simulation(-50, 100, mag_lut(LUT_fine, type_torque="model"), skew=skew).run()
    label = next(iter(out.mag.Phi_wind_slice))
    Phi = out.mag.Phi_wind_slice[label].get_data_along("time", "phase", "z=integrate")
    Phi_dqh = Phi.n2dqh(is_dqh_rms=True, phase_dir=out.elec.phase_dir)
    expected = Phi_dqh.get_along("time=mean", "phase")[Phi_dqh.symbol]
    Slice = Magnetics().get_slice_model(machine=out.simu.machine)
    grid = MagLUTdq.get_skew_grid(LUT_fine, Slice)
    assert grid.interp("phid", -50, 100) == pytest.approx(expected[0], rel=1e-9)
    assert grid.interp("phiq", -50, 100) == pytest.approx(expected[1], rel=1e-9)
    assert grid.interp("Tem_av", -50, 100) == pytest.approx(out.mag.Tem_av, rel=1e-9)
    # Torque ripple: the one of the torques of the slices summed in time, lower than without skew
    assert grid.interp("Tem_rip_pp", -50, 100) == pytest.approx(
        out.mag.Tem_rip_pp, rel=1e-6
    )
    assert grid.interp("Tem_rip_pp", -50, 100) < LUT_fine.interp("Tem_rip_pp", -50, 100)
    rotations = MagLUTdq.get_skew_rotations(LUT_fine, Slice)
    assert sum(fraction for fraction, _ in rotations) == pytest.approx(1)
    angles = sorted(np.degrees(np.arctan2(M[1, 0], M[0, 0])) for _, M in rotations)
    p_delta = [4 * np.degrees(delta) for delta in sorted(Slice.angle_rotor)]
    np.testing.assert_allclose(angles, sorted(set(np.round(p_delta, 9))), atol=1e-9)
    for _, M in rotations:
        np.testing.assert_allclose(M @ M.T, np.eye(2), atol=1e-12)
    # Flux linkage of the magnets: the mean of its d components turned by p delta
    cos_mean = sum(fraction * M[0, 0] for fraction, M in rotations)
    assert grid.phidm == pytest.approx(LUT_fine.phidm * cos_mean, rel=1e-12)
    assert cos_mean < 1


@pytest.mark.femm
def test_errors(LUT_fine):
    """MagLUT reads an operating point of the table.

    Not the slices of a skewed machine; a table computed with a skew; a skew larger than the table covers
    (angle_skew_max).
    """
    shifts = [0, -22.5]
    with pytest.raises(InputError, match="interpolate the table with MagLUTdq"):
        mag = MagLUT(
            LUT_enforced=LUT_fine, is_periodicity_a=True, is_periodicity_t=True
        )
        simulation(0, 100, mag, shifts=shifts).run()
    skewed = LUT_fine.model_copy()
    output = skewed.output_list[0].model_copy(deep=True)
    output.mag.Slice.angle_rotor = np.radians([1.0, 1.0])
    skewed.output_list = [output, *skewed.output_list[1:]]
    with pytest.raises(InputError, match="computed with a skew"):
        simulation(-100, 0, mag_lut(skewed)).run()
    small = LUT_fine.model_copy(update={"angle_skew_max": np.radians(10)})
    with pytest.raises(InputError, match="covers a rotor skew up to 10 deg"):
        simulation(0, 100, mag_lut(small), shifts=shifts).run()


def loss_dict():
    """Loss models: core losses of the stator and rotor, magnet losses."""
    return {
        "stator core": LossModelSteinmetz(group="stator core"),
        "rotor core": LossModelSteinmetz(group="rotor core"),
        "rotor magnets": LossModelMagnet(group="rotor magnets"),
    }


@pytest.fixture(scope="module")
def LUT_mesh():
    """Table without skew with its mesh solutions, 2 x 2 currents."""
    mag = mag_femm()
    mag.is_get_meshsolution = True
    simu = simulation(0, 0, mag)
    Id, Iq = np.meshgrid([-100.0, 0.0], [0.0, 100.0], indexing="ij")
    OP = np.column_stack([np.full(Id.size, 1000.0), Id.ravel(), Iq.ravel()])
    simu.var_simu = VarLoadCurrent(is_keep_all_output=True)
    simu.var_simu.set_OP_array(
        OP, "N0", "Id", "Iq", is_update_input=True, input_index=0, simu=simu
    )
    LUT = LUTdq(simu=simu, angle_skew_max=np.radians(22.5))
    LUT.simu.run(output=LUT)
    return LUT


@pytest.mark.femm
def test_losses_of_slices(LUT_mesh):
    """The losses of a skewed machine are the mean of the losses of its slices.

    Not the losses of the flux density averaged along z: FEMM with two slices, and with each slice alone. MagLUTdq at
    slices on points of the table (as test_slices_at_table_points): the losses of FEMM, from the mesh solution of each
    slice.
    """
    shifts = [0, -22.5]
    mag = mag_femm()
    mag.loss_dict = loss_dict()
    femm = simulation(0, 100, mag, shifts=shifts).run().loss.loss_dict
    slices = []
    for shift in shifts:
        mag = mag_femm()
        mag.loss_dict = loss_dict()
        slices.append(simulation(0, 100, mag, shifts=[shift]).run().loss.loss_dict)
    lut = simulation(
        0,
        100,
        mag_lut(LUT_mesh, loss_dict=loss_dict(), is_get_meshsolution=True),
        shifts=shifts,
    ).run()
    for name in loss_dict():
        mean = np.mean([loss[name].scalar_value for loss in slices])
        assert femm[name].scalar_value == pytest.approx(mean, rel=1e-9), name
        assert lut.loss.loss_dict[name].scalar_value == pytest.approx(mean, rel=1e-3), (
            name
        )
    # The slices differ: the losses of the mean flux density would be lower
    rotor = [loss["rotor core"].scalar_value for loss in slices]
    assert rotor[0] != pytest.approx(rotor[1], rel=1e-2)
    # The mesh solution of the slices along z
    B = lut.mag.meshsolution.solution_dict["B_S"].field.components["comp_x"]
    assert [axis.name for axis in B.axes][-1] == "z"
