"""Losses of the magnetic model: loss_dict computed after the models of the simulation, power balance."""

from multiprocessing import cpu_count

import numpy as np
import pytest

from pyleecan import load, load_machine
from pyleecan.electrical import Electrical
from pyleecan.errors import FieldMissingError
from pyleecan.loss import (
    LossModel,
    LossModelBertotti,
    LossModelJoule,
    LossModelMagnet,
    LossModelSteinmetz,
    LossModelWindagePyrhonen,
)
from pyleecan.loss.utils.axes import comp_loss_axes
from pyleecan.magnetics import MagFEMM
from pyleecan.mechanics import Mechanics
from pyleecan.mesh import MeshSolution
from pyleecan.output import OutLoss, Output
from pyleecan.scidatatool import Data1D, DataLinspace
from pyleecan.simulation import InputCurrent, OPdq, Simu1

FELEC = 100.0
"""Electrical frequency [Hz]"""


class LossModelFixed(LossModel):
    """Loss model giving fixed losses, recording the temperatures."""

    temperatures: tuple[float, float] | None = None
    """Temperatures of the last computation (Tsta, Trot)"""

    def comp_loss(self, *, Tsta, Trot, output):
        self.temperatures = (Tsta, Trot)
        self.coeff_dict = {"1": 0.3, "2": 0.001}  # 30 + 10 W at 100 Hz
        values = np.array([30.0, 10.0])
        return np.zeros((1, 2)), {self.group + " losses": values}, np.array([0, 200])


class LossModelFixedTime(LossModelFixed):
    """Loss model giving fixed losses over time (4 time steps, 2 elements)."""

    def comp_loss_time(self, axes_dict, is_mirror, *, Tsta, Trot, output):
        self.temperatures = (Tsta, Trot)
        density = np.array([[1.0, 2], [3, 4], [5, 6], [7, 8]])
        values = np.array([10.0, 30, 50, 30])  # Mean 30 W
        return density, {self.group + " losses": values, "hysteresis": values / 2}


def output(loss_dict, **kwargs):
    """Output of a simulation after its magnetic model (mesh solution, electromagnetic power)."""
    simu = Simu1(
        name="losses",
        elec=Electrical(Tsta=80),
        mag=MagFEMM(loss_dict=loss_dict, T_mag=60, **kwargs),
    )
    out = Output(simu=simu)
    out.elec.OP = OPdq(N0=1500, felec=FELEC, Id_ref=-50, Iq_ref=100)
    out.mag.meshsolution = MeshSolution()
    out.mag.Pem_av = 1000.0
    return out


def test_comp_losses():
    """Losses by name in OutLoss, temperatures of the windings and magnets.

    The mesh solution kept (removed by the simulation after the losses of every model, unless asked).
    """
    out = output({"stator core": LossModelFixed(group="stator core")})
    out.simu.mag.comp_losses(output=out)
    loss = out.loss.loss_dict["stator core"]
    assert loss.scalar_value == 40
    assert loss.get_loss_scalar(FELEC) == pytest.approx(40)
    assert loss.loss_model == "LossModelFixed"
    assert out.simu.mag.loss_dict["stator core"].temperatures == (80, 60)
    assert out.mag.meshsolution is not None


def test_mesh_needed():
    """The mesh solution is computed when the losses need it."""
    assert not MagFEMM()._is_mesh_needed()
    assert MagFEMM(is_get_meshsolution=True)._is_mesh_needed()
    assert MagFEMM(loss_dict={"rotor core": LossModelFixed()})._is_mesh_needed()


def test_comp_losses_without_mesh():
    out = output({"stator core": LossModelFixed()})
    out.mag.meshsolution = None
    with pytest.raises(FieldMissingError, match="mesh solution"):
        out.simu.mag.comp_losses(output=out)


def test_comp_power():
    """Overall losses and power balance: the input power without Joule losses is the electromagnetic one."""
    out = output(
        {
            "stator core": LossModelFixed(group="stator core"),
            "rotor magnets": LossModelFixed(group="rotor magnets"),
        }
    )
    out.simu.mag.comp_losses(output=out)
    out.loss.comp_power(output=out)
    overall = out.loss.overall
    assert list(out.loss.loss_dict) == [
        "stator core",
        "rotor magnets",
    ]  # Apart from the losses by name
    assert overall is not None
    assert overall.name == "stator core + rotor magnets"
    assert overall.coeff_dict == {"1": 0.6, "2": 0.002}
    assert out.loss.P_in == 1000
    assert out.loss.P_out == pytest.approx(920)
    assert out.loss.efficiency == pytest.approx(0.92)
    assert out.loss.Tmech_av == pytest.approx(920 / (2 * np.pi * 1500 / 60))
    out.loss.comp_power(output=out)  # Again: the overall losses replaced
    assert out.loss.P_out == pytest.approx(920)


def test_get_loss_models():
    """Loss models of the magnetic losses of a machine, as LossFEA: no magnets, no magnet losses."""
    mag = MagFEMM()
    loss_dict = mag.get_loss_models(machine=load_machine("Toyota_Prius"))
    assert list(loss_dict) == [
        "stator core",
        "stator proximity",
        "rotor core",
        "rotor magnets",
    ]
    assert isinstance(loss_dict["stator core"], LossModelSteinmetz)
    assert loss_dict["stator proximity"].group == "stator winding"
    loss_dict = mag.get_loss_models(
        machine=load_machine("SCIM_006"), type_loss_model_core="Bertotti"
    )
    assert list(loss_dict) == ["stator core", "stator proximity", "rotor core"]
    assert isinstance(loss_dict["rotor core"], LossModelBertotti)
    MagFEMM(loss_dict=loss_dict)  # Accepted by the magnetic model


def test_loss_axes():
    """The axes of the losses stored with them (OutLoss.get_meshsolution): those of Magnetics.comp_axes."""
    out = output({"stator core": LossModelFixed(group="stator core")})
    time = DataLinspace(
        name="time", unit="s", initial=0, final=0.01, number=8, include_endpoint=False
    )
    indices = Data1D(name="indice", values=np.arange(2), is_components=True)
    loss_axes, _ = comp_loss_axes({"time": time})
    out.mag.axes_dict = {
        "time": time,
        "time_loss": loss_axes["time"],
        "freqs_loss": loss_axes["freqs"],
        "indice_element": indices,
    }
    out.simu.mag.comp_losses(output=out)
    assert set(out.loss.axes_dict) == {"time", "freqs", "indice_element"}
    np.testing.assert_array_equal(out.loss.axes_dict["freqs"].get_values(), [0.0])
    out.loss.axes_dict = None
    out.mag.axes_dict = {"time": time, "indice_element": indices}  # Another model
    out.simu.mag.comp_losses(output=out)
    assert set(out.loss.axes_dict) == {"time", "freqs", "indice_element"}


def test_save_load(tmp_path):
    """The loss models of the magnetic model are saved."""
    mag = MagFEMM(loss_dict={"stator core": LossModelSteinmetz(group="stator core")})
    mag.save(tmp_path / "mag.json")
    assert load(tmp_path / "mag.json") == mag


@pytest.mark.femm
def test_femm_losses_of_models():
    """Losses of the electrical, magnetic and mechanical models after a FEMM simulation.

    The mesh solution computed for them and removed after, the Joule losses in the input power; the same losses with the
    mesh solution kept.
    """
    simu = Simu1(name="losses", machine=load_machine("Toyota_Prius"))
    simu.input = InputCurrent(
        OP=OPdq(N0=1200, Id_ref=-100, Iq_ref=150), Nt_tot=16, Na_tot=1024
    )
    simu.elec = Electrical(
        Tsta=100,
        loss_dict={"stator joule": LossModelJoule(group="stator winding")},
    )
    simu.mag = MagFEMM(
        is_periodicity_a=True,
        is_periodicity_t=True,
        Kmesh_fineness=0.5,
        loss_dict={
            "stator core": LossModelSteinmetz(group="stator core"),
            "rotor magnets": LossModelMagnet(group="rotor magnets"),
        },
    )
    simu.mech = Mechanics(
        loss_dict={"windage": LossModelWindagePyrhonen(group="airgap")}
    )
    out = simu.run()

    # Losses of each model, the mesh solution removed (not asked)
    assert list(out.loss.loss_dict) == [
        "stator joule",
        "stator core",
        "rotor magnets",
        "windage",
    ]
    assert out.mag.meshsolution is None
    assert out.elec.eec is None  # No equivalent circuit given: not solved
    joule = out.loss.loss_dict["stator joule"].scalar_value
    assert out.loss.P_in == pytest.approx(out.mag.Pem_av + joule)
    assert out.loss.overall is not None
    assert out.loss.P_out == pytest.approx(
        out.loss.P_in - out.loss.overall.get_loss_scalar(output=out)
    )

    # Same losses with the mesh solution kept, the overall loss density on it
    simu.mag.is_get_meshsolution = True
    out_mesh = simu.run()
    assert out_mesh.mag.meshsolution is not None
    for name, loss in out.loss.loss_dict.items():
        assert out_mesh.loss.loss_dict[name].scalar_value == pytest.approx(
            loss.scalar_value, rel=1e-9
        ), name
    assert out_mesh.loss.overall.loss_density is not None


def test_comp_power_generator():
    """Generator (negative electromagnetic power): the electrical power given over the mechanical power taken."""
    out = output({"stator core": LossModelFixed(group="stator core")})
    out.mag.Pem_av = -1000.0
    out.simu.mag.comp_losses(output=out)
    out.loss.comp_power(output=out)
    assert out.loss.P_in == -1000
    assert out.loss.P_out == pytest.approx(-1040)
    assert out.loss.efficiency == pytest.approx(1000 / 1040)


def test_comp_losses_time_domain():
    """Losses computed over time (is_time_domain): averaged over time, kept over time; power balance without coefficients."""
    out = output(
        {
            "stator core": LossModelFixedTime(group="stator core", is_time_domain=True),
            "rotor magnets": LossModelFixed(group="rotor magnets"),
        }
    )
    time = DataLinspace(
        name="time", unit="s", initial=0, final=0.01, number=4, include_endpoint=False
    )
    out.mag.axes_dict = {"time": time}
    out.simu.mag.comp_losses(output=out)

    # Check the losses averaged over time, their density and their values over time
    loss = out.loss.loss_dict["stator core"]
    assert loss.scalar_value == pytest.approx(30)
    assert loss.coeff_dict == {}
    np.testing.assert_allclose(loss.loss_density, [[4, 5]])
    result = loss.loss_data.get_along("time", "type[0]")
    np.testing.assert_allclose(result["L"], [10, 30, 50, 30])
    assert out.simu.mag.loss_dict["stator core"].temperatures == (80, 60)

    # Sum the losses at the operating point for the power balance (30 W over time, 40 W from the frequencies)
    out.loss.comp_power(output=out)
    assert out.loss.overall.get_loss_scalar(FELEC) == pytest.approx(70)
    assert out.loss.P_out == pytest.approx(1000 - 70)


def test_time_domain_refused():
    """A loss model without time domain model (windage) refuses is_time_domain."""
    model = LossModelWindagePyrhonen(group="airgap", is_time_domain=True)
    with pytest.raises(ValueError, match="no time domain model"):
        model.comp_out_loss("windage", Tsta=20, Trot=20, output=output({}))


def test_get_loss_models_time_domain():
    """The loss models of the electrical and magnetic models computed over time, on demand."""
    machine = load_machine("Toyota_Prius")
    mag_models = MagFEMM().get_loss_models(machine=machine, is_time_domain=True)
    elec_models = Electrical().get_loss_models(machine=machine, is_time_domain=True)
    assert all(
        model.is_time_domain for model in [*mag_models.values(), *elec_models.values()]
    )
    assert not any(
        model.is_time_domain
        for model in MagFEMM().get_loss_models(machine=machine).values()
    )


@pytest.mark.femm
def test_femm_losses_time_domain():
    """Losses of the Toyota Prius computed over time (is_time_domain, not validated yet).

    Every model gives its losses over time on the time axis of the magnetic model; the Joule losses match the ones of
    the frequency domain (within 2 %: the current sampled on 16 time steps). The validation of the others:
    tests/validation/test_femm_loss_pmsm_prius.py (work in progress).
    """
    machine = load_machine("Toyota_Prius")
    simu = Simu1(name="losses_time", machine=machine)
    simu.input = InputCurrent(
        OP=OPdq(N0=1200, Id_ref=-100, Iq_ref=150), Nt_tot=16 * 8, Na_tot=1024
    )
    simu.elec = Electrical(Tsta=100)
    simu.elec.loss_dict = simu.elec.get_loss_models(machine=machine)
    # The magnetic field H for the core losses over time
    simu.mag = MagFEMM(
        is_periodicity_a=True,
        is_periodicity_t=True,
        Kmesh_fineness=0.5,
        solution_list=["B", "H", "A_z^{element}"],
    )
    simu.mag.loss_dict = simu.mag.get_loss_models(machine=machine)
    out_freq = simu.run()

    # Compute the same losses over time
    simu_time = simu.model_copy(deep=True)
    simu_time.elec.loss_dict = simu.elec.get_loss_models(
        machine=machine, is_time_domain=True
    )
    simu_time.mag.loss_dict = simu.mag.get_loss_models(
        machine=machine, is_time_domain=True
    )
    out_time = simu_time.run()
    for name, loss in out_time.loss.loss_dict.items():
        assert (
            loss.loss_data.get_along("time[smallestperiod]", "type[0]")["L"].size == 16
        ), name
        assert loss.scalar_value > 0, name
    joule_freq = out_freq.loss.loss_dict["stator joule"].scalar_value
    assert out_time.loss.loss_dict["stator joule"].scalar_value == pytest.approx(
        joule_freq, rel=0.02
    )
    assert out_time.loss.P_out is not None


@pytest.mark.femm
@pytest.mark.slow
@pytest.mark.very_slow
@pytest.mark.skip(reason="work in progress")
def test_femm_losses_time_domain_validation():
    """Losses of the Toyota Prius computed over time (``is_time_domain``) against the frequency domain.

    The time domain models (``comp_loss_time``) are not validated yet: with Steinmetz, the core losses over time are
    far above the ones of the frequency domain (the losses of the cores, the magnets and the proximity losses to check);
    the Joule losses match.
    """
    machine = load_machine("Toyota_Prius")
    simu = Simu1(name="test_loss_time_domain_Prius", machine=machine)
    Ic = 230 * np.exp(1j * 140 * np.pi / 180)
    simu.input = InputCurrent(
        Nt_tot=40 * 8,
        Na_tot=200 * 8,
        OP=OPdq(N0=1200, Id_ref=Ic.real, Iq_ref=Ic.imag),
        is_periodicity_t=True,
        is_periodicity_a=True,
    )
    simu.mag = MagFEMM(
        is_periodicity_a=True,
        is_periodicity_t=True,
        nb_worker=cpu_count(),
        is_get_meshsolution=True,
        is_fast_draw=True,
        solution_list=["B", "H", "\\mu", "A_z^{element}", "A_z"],
    )

    # Compute the losses in the frequency domain
    simu.elec = Electrical(Tsta=100, type_skin_effect=1)
    simu.elec.loss_dict = simu.elec.get_loss_models(machine=machine)
    simu.mag.loss_dict = simu.mag.get_loss_models(machine=machine)
    out = simu.run()

    # Compute the same losses over time on the same magnetic solution
    out_time = out.model_copy(deep=True)
    out_time.simu.elec.loss_dict = simu.elec.get_loss_models(
        machine=machine, is_time_domain=True
    )
    out_time.simu.mag.loss_dict = simu.mag.get_loss_models(
        machine=machine, is_time_domain=True
    )
    out_time.loss = OutLoss()
    for model in (out_time.simu.elec, out_time.simu.mag):
        model.comp_losses(output=out_time)

    # Compare the losses of both domains
    for name, loss in out.loss.loss_dict.items():
        assert out_time.loss.loss_dict[name].scalar_value == pytest.approx(
            loss.scalar_value, rel=0.05
        ), name
