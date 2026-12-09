from multiprocessing import cpu_count

import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.electrical import Electrical
from pyleecan.loss.loss import Loss
from pyleecan.loss.loss_model_bertotti import LossModelBertotti
from pyleecan.loss.loss_model_joule import LossModelJoule
from pyleecan.loss.loss_model_magnet import LossModelMagnet
from pyleecan.loss.loss_model_proximity import LossModelProximity
from pyleecan.loss.loss_model_steinmetz import LossModelSteinmetz
from pyleecan.loss.loss_model_windage_pyrhonen import LossModelWindagePyrhonen
from pyleecan.machine.skew import Skew
from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.mechanics import Mechanics
from pyleecan.output.out_loss import OutLoss
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.op_dq import OPdq
from pyleecan.simulation.simu1 import Simu1

is_show_fig = False

OVERALL = "stator joule + stator core + stator proximity + rotor core + rotor magnets + windage"
"""Name of the overall losses: the losses of the electrical, magnetic and mechanical models"""


def elec_losses():
    """Loss models of the electrical model: the Joule losses of the stator winding."""
    return {"stator joule": LossModelJoule(group="stator winding", type_skin_effect=1)}


def mag_losses(type_core):
    """Loss models of the magnetic model: the cores (Steinmetz or Bertotti), proximity and magnets."""
    core = LossModelBertotti if type_core == "Bertotti" else LossModelSteinmetz
    return {
        "stator core": core(group="stator core", is_stacking_factor=True),
        "stator proximity": LossModelProximity(group="stator winding"),
        "rotor core": core(group="rotor core", is_stacking_factor=True),
        "rotor magnets": LossModelMagnet(group="rotor magnets"),
    }


def comp_losses_again(out, type_core):
    """The losses of an output computed again with other core loss models (its mesh solution kept)."""
    out_new = out.model_copy(deep=True)
    out_new.simu.mag.loss_dict = mag_losses(type_core)
    out_new.loss = OutLoss()
    for model in (out_new.simu.elec, out_new.simu.mag, out_new.simu.mech):
        model.comp_losses(output=out_new)
    out_new.loss.comp_power(output=out_new)
    return out_new


@pytest.mark.femm
@pytest.mark.slow
@pytest.mark.very_slow
@pytest.mark.skip(reason="work in progress")
def test_loss_time_domain_Prius():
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


@pytest.mark.slow
@pytest.mark.femm
@pytest.mark.skip(
    reason="FEMM: unfinished in v1, to run with FEMM 5.0 (docs/v2, Step 11)"
)
def test_FEMM_Loss_Prius():
    """Test to calculate losses in Toyota_Prius using LossFEA model based on motoranalysis validation."""

    machine = load_machine("Toyota_Prius")

    simu = Simu1(name="test_FEMM_Loss_Prius", machine=machine)

    # Current for MTPA
    Ic = 230 * np.exp(1j * 140 * np.pi / 180)
    SPEED = 1200

    simu.input = InputCurrent(
        Nt_tot=4 * 10 * 15,
        Na_tot=200 * 8,
        OP=OPdq(N0=SPEED, Id_ref=Ic.real, Iq_ref=Ic.imag),
        is_periodicity_t=True,
        is_periodicity_a=True,
    )

    simu.mag = MagFEMM(
        is_periodicity_a=True,
        is_periodicity_t=True,
        nb_worker=4,
        is_get_meshsolution=True,
        solution_list=[
            "B",
            "A_z^{element}",
            "A_z",
        ],  # A_z at the nodes: field lines of plot_B_mesh
        is_fast_draw=True,
    )

    simu.loss = Loss(
        is_get_meshsolution=True,
        Tsta=100,
        model_dict={
            "stator core": LossModelSteinmetz(group="stator core"),
            "rotor core": LossModelSteinmetz(group="rotor core"),
            "stator joule": LossModelJoule(group="stator winding"),
            "stator proximity": LossModelProximity(group="stator winding"),
            "rotor magnets": LossModelMagnet(group="rotor magnets"),
            "windage": LossModelWindagePyrhonen(group="rotor core"),
        },
    )

    out = simu.run()

    out.loss.overall = sum(out.loss.loss_dict.values())

    print(out.loss.get_power_dict(output=out))

    # def calc_loss(coeff, B):
    #     f=80
    #     if len(coeff)==4:
    #         return coeff[0] * 80 ** coeff[2] *B**coeff[3]+coeff[1]*(f*B)**2
    #     else:
    #         return coeff[0]*80*B**coeff[1]+coeff[2]*(80*B)**coeff[3]+coeff[4]*(80*B)**coeff[5]

    # B_list=np.linspace(0,3.5,100)
    # loss=simu.loss.model_dict["stator core Steinmetz"]
    # coeffs = loss.k_hy, loss.k_ed, loss.alpha_f, loss.alpha_B
    # plot_loss_S=np.array([calc_loss(coeffs, B) for B in B_list])
    # loss=simu.loss.model_dict["stator core Bertotti"]
    # coeffs = loss.k_hy, loss.alpha_hy, loss.k_ed, loss.alpha_ed, loss.k_ex, loss.alpha_ex
    # plot_loss_B=np.array([calc_loss(coeffs, B) for B in B_list])
    # import matplotlib.pyplot as plt

    # plt.plot(B_list, plot_loss_S, color='red')
    # plt.plot(B_list, plot_loss_B, color='blue')
    # plt.show()

    out.plot_B_mesh()

    if is_show_fig:
        group_names = ["stator core", "rotor core", "rotor magnets"]
        for loss in out.loss.loss_dict.values():
            if "joule" in loss.name or "proximity" in loss.name:
                loss.plot_mesh(group_names=group_names + ["stator winding"])
            else:
                loss.plot_mesh(group_names=group_names)
        out.loss.plot_losses(output=out)

    # out.loss.meshsol_list[0].plot_contour(
    #     "freqs=sum",
    #     label="Loss",
    #     group_names=["stator core", "stator winding"],
    #     # clim=[2e4, 2e7],
    # )

    # out.loss.meshsol_list[0].plot_contour(
    #     "freqs=sum",
    #     label="Loss",
    #     group_names=["rotor core", "rotor magnets"],
    #     # clim=[2e4, 2e7],
    # )
    # txt = f"total_power: {out.mag.Pem_av}\n"
    # txt += F"speed = {SPEED} rpm\n"
    # txt += "\n".join([f"{o.name}: {o.get_loss_scalar(out.elec.OP.felec)}" for o in out.loss.loss_dict.values()])
    # txt += F"speed = {SPEED/3} rpm\n"
    # txt += "\n".join([f"{o.name}: {o.get_loss_scalar(SPEED /3/60 * p)}" for o in out.loss.loss_dict.values()])

    # with open(F"{SPEED} rpm.txt", "w") as f:
    #     f.write(txt)


@pytest.mark.slow
@pytest.mark.femm
@pytest.mark.skip(
    reason="FEMM: unfinished in v1, to run with FEMM 5.0 (docs/v2, Step 11)"
)
def test_FEMM_Loss_diff():
    """Test to calculate losses in Toyota_Prius using LossFEA model based on motoranalysis validation."""

    machine = load_machine("Toyota_Prius_loss")

    simu = Simu1(name="test_FEMM_Loss_Prius", machine=machine)

    # Current for MTPA
    Ic = 230 * np.exp(1j * 140 * np.pi / 180)
    SPEED = 1200

    simu.input = InputCurrent(
        Nt_tot=4 * 40 * 8,
        Na_tot=200 * 8,
        OP=OPdq(N0=SPEED, Id_ref=Ic.real, Iq_ref=Ic.imag),
        is_periodicity_t=True,
        is_periodicity_a=True,
    )

    simu.mag = MagFEMM(
        is_periodicity_a=True,
        is_periodicity_t=True,
        nb_worker=4,
        is_get_meshsolution=True,
        solution_list=[
            "B",
            "A_z^{element}",
            "A_z",
        ],  # A_z at the nodes: field lines of plot_B_mesh
        is_fast_draw=True,
    )

    simu.loss = Loss(
        is_get_meshsolution=True,
        Tsta=100,
        model_dict={
            "Stator core Bertotti": LossModelBertotti(group="stator core"),
            "Stator core Steinmetz": LossModelSteinmetz(group="stator core"),
        },
    )

    out = simu.run()

    simu.loss.model["Stator core Bertotti"].plot_fitting(is_show_fig=True)

    simu.loss.model["Stator core Steinmetz"].plot_fitting(is_show_fig=True)

    out.loss.loss_dict["Difference"] = (
        out.loss.loss_dict.values()[0] - out.loss.loss_dict.values()[1]
    )

    print(out.loss.get_power_dict(output=out))

    if is_show_fig:
        group_names = ["stator core", "rotor core", "rotor magnets"]
        for loss in out.loss.loss_dict.values():
            if "joule" in loss.name or "proximity" in loss.name:
                loss.plot_mesh(group_names=group_names + ["stator winding"])
            else:
                loss.plot_mesh(group_names=group_names)
        out.loss.plot_losses(output=out)

    # out.loss.meshsol_list[0].plot_contour(
    #     "freqs=sum",
    #     label="Loss",
    #     group_names=["stator core", "stator winding"],
    #     # clim=[2e4, 2e7],
    # )

    # out.loss.meshsol_list[0].plot_contour(
    #     "freqs=sum",
    #     label="Loss",
    #     group_names=["rotor core", "rotor magnets"],
    #     # clim=[2e4, 2e7],
    # )
    # txt = f"total_power: {out.mag.Pem_av}\n"
    # txt += F"speed = {SPEED} rpm\n"
    # txt += "\n".join([f"{o.name}: {o.get_loss_scalar(out.elec.OP.felec)}" for o in out.loss.loss_dict.values()])
    # txt += F"speed = {SPEED/3} rpm\n"
    # txt += "\n".join([f"{o.name}: {o.get_loss_scalar(SPEED /3/60 * p)}" for o in out.loss.loss_dict.values()])

    # with open(F"{SPEED} rpm.txt", "w") as f:
    #     f.write(txt)


@pytest.mark.femm
@pytest.mark.slow
@pytest.mark.very_slow
def test_LossFEMM_Prius():
    """Losses of the Toyota Prius computed by the electrical, magnetic and mechanical models."""

    machine = load_machine("Toyota_Prius")

    material = machine.stator.mat_type

    lm_steinmetz = LossModelSteinmetz()
    lm_steinmetz.comp_coeff(material)
    # lm_steinmetz.plot_fitting(material, is_show_fig=True)

    lm_bertotti = LossModelBertotti()
    lm_bertotti.comp_coeff(material)
    # lm_bertotti.plot_fitting(material, is_show_fig=True)

    simu = Simu1(name="test_FEMM_Loss_Prius", machine=machine)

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

    # Joule losses in the electrical model, the magnetic ones in the magnetic model, windage in the mechanical one
    simu.elec = Electrical(Tsta=100, type_skin_effect=1, loss_dict=elec_losses())
    simu.mag.loss_dict = mag_losses("Steinmetz")
    simu.mech = Mechanics(
        loss_dict={"windage": LossModelWindagePyrhonen(group="airgap")}
    )

    out = simu.run()

    # Check Power Dict
    power_dict = out.loss.get_power_dict(output=out)
    exp_power_dict = {
        "stator core": np.float64(292.6424838992634),
        "stator joule": np.float64(7579.031160511535),
        "stator proximity": np.float64(16.826278591731466),
        "rotor core": np.float64(14.808168474489523),
        "rotor magnets": np.float64(12.178779821075157),
        "windage": 0.1650942739887786,
        OVERALL: np.float64(7915.651965572084),
        "total_power": np.float64(54596.16438835998),
    }

    assert len(power_dict.keys()) == len(exp_power_dict.keys())
    for key in power_dict:
        assert power_dict[key] == pytest.approx(exp_power_dict[key], rel=1e-2)

    # Same with Bertotti
    out1 = comp_losses_again(out, "Bertotti")

    # Check Power Dict
    power_dict1 = out1.loss.get_power_dict(output=out1)
    exp_power_dict1 = {
        "stator core": np.float64(2140.899349547698),
        "stator joule": np.float64(7579.031160511535),
        "stator proximity": np.float64(16.826278591731466),
        "rotor core": np.float64(21.211897758961086),
        "rotor magnets": np.float64(12.178779821075157),
        "windage": 0.1650942739887786,
        OVERALL: np.float64(9770.31256050499),
        "total_power": np.float64(54596.16438835998),
    }

    assert len(power_dict1.keys()) == len(exp_power_dict1.keys())
    for key in power_dict1:
        assert power_dict1[key] == pytest.approx(exp_power_dict1[key], rel=1e-2)

    # Same with linear skew
    simu_skew = simu.model_copy(deep=True)
    simu_skew.mag.Slice_enforced = None
    simu_skew.name = simu_skew.name + "_Skew"
    simu_skew.machine.rotor.skew = Skew(rate=1, type_skew="linear", Nstep=3)
    # simu_skew.machine.rotor.skew.plot()
    # plt.show()

    out_skew = simu_skew.run()
    # Check Power Dict
    power_dict_skew = out_skew.loss.get_power_dict(output=out_skew)
    exp_power_dict_skew = {
        "stator core": np.float64(262.142979262978),
        "stator joule": np.float64(7579.031160511535),
        "stator proximity": np.float64(10.177251957104662),
        "rotor core": np.float64(2.0164223726197745),
        "rotor magnets": np.float64(6.810951828576413),
        "windage": 0.1650942739887786,
        OVERALL: np.float64(7860.343860206803),
        "total_power": np.float64(51908.33966357775),
    }
    assert len(power_dict_skew.keys()) == len(exp_power_dict_skew.keys())
    for key in power_dict_skew:
        assert power_dict_skew[key] == pytest.approx(exp_power_dict_skew[key], rel=1e-2)

    # Same with Bertotti skew
    out_skew1 = comp_losses_again(out_skew, "Bertotti")
    # Check Power Dict
    power_dict_skew1 = out_skew1.loss.get_power_dict(output=out_skew1)
    exp_power_dict_skew1 = {
        "stator core": np.float64(1931.819672394848),
        "stator joule": np.float64(7579.031160511535),
        "stator proximity": np.float64(10.177251957104662),
        "rotor core": np.float64(3.876323021249712),
        "rotor magnets": np.float64(6.810951828576413),
        "windage": 0.1650942739887786,
        OVERALL: np.float64(9531.880453987304),
        "total_power": np.float64(51908.33966357775),
    }
    assert len(power_dict_skew1.keys()) == len(exp_power_dict_skew1.keys())
    for key in power_dict_skew1:
        assert power_dict_skew1[key] == pytest.approx(
            exp_power_dict_skew1[key], rel=1e-2
        )

    # Check Plot
    if is_show_fig:
        out.loss.plot_losses(output=out)
        out_skew.loss.plot_losses(output=out_skew)
        group_names = ["stator core", "rotor core", "rotor magnets"]
        for loss in out.loss.loss_dict.values():
            if "joule" in loss.name or "proximity" in loss.name:
                loss.plot_mesh(group_names=group_names + ["stator winding"])
            else:
                loss.plot_mesh(group_names=group_names)
        for loss in out_skew.loss.loss_dict.values():
            if "joule" in loss.name or "proximity" in loss.name:
                loss.plot_mesh(group_names=group_names + ["stator winding"])
            else:
                loss.plot_mesh(group_names=group_names)


@pytest.mark.slow
@pytest.mark.femm
@pytest.mark.skip(
    reason="FEMM: unfinished in v1, to run with FEMM 5.0 (docs/v2, Step 11)"
)
def test_FEMM_Id_Iq():
    """Test to calculate losses in Toyota_Prius using LossFEA model based on motoranalysis validation."""

    machine = load_machine("Toyota_Prius")

    simu = Simu1(name="test_FEMM_Loss_Prius", machine=machine)

    # Current for MTPA
    SPEED = 1200

    simu.input = InputCurrent(
        Nt_tot=4 * 40 * 8,
        Na_tot=200 * 8,
        OP=OPdq(N0=SPEED, Id_ref=-50, Iq_ref=200),
        is_periodicity_t=True,
        is_periodicity_a=True,
    )

    simu.mag = MagFEMM(
        is_periodicity_a=True,
        is_periodicity_t=True,
        nb_worker=4,
        is_get_meshsolution=True,
        solution_list=[
            "B",
            "A_z^{element}",
            "A_z",
        ],  # A_z at the nodes: field lines of plot_B_mesh
        is_fast_draw=True,
    )

    simu.loss = Loss(
        is_get_meshsolution=True,
        Tsta=100,
        model_dict={
            "stator core": LossModelSteinmetz(group="stator core"),
            "rotor core": LossModelSteinmetz(group="rotor core"),
            "stator joule": LossModelJoule(group="stator winding"),
            "stator proximity": LossModelProximity(group="stator winding"),
            "rotor magnets": LossModelMagnet(group="rotor magnets"),
            "windage": LossModelWindagePyrhonen(group="rotor core"),
        },
    )

    out = simu.run()

    out.loss.overall = sum(out.loss.loss_dict.values())

    print(out.loss.get_power_dict(output=out))
    # def calc_loss(coeff, B):
    #     f=80
    #     if len(coeff)==4:
    #         return coeff[0] * 80 ** coeff[2] *B**coeff[3]+coeff[1]*(f*B)**2
    #     else:
    #         return coeff[0]*80*B**coeff[1]+coeff[2]*(80*B)**coeff[3]+coeff[4]*(80*B)**coeff[5]

    # B_list=np.linspace(0,3.5,100)
    # loss=simu.loss.model_dict["stator core Steinmetz"]
    # coeffs = loss.k_hy, loss.k_ed, loss.alpha_f, loss.alpha_B
    # plot_loss_S=np.array([calc_loss(coeffs, B) for B in B_list])
    # loss=simu.loss.model_dict["stator core Bertotti"]
    # coeffs = loss.k_hy, loss.alpha_hy, loss.k_ed, loss.alpha_ed, loss.k_ex, loss.alpha_ex
    # plot_loss_B=np.array([calc_loss(coeffs, B) for B in B_list])
    # import matplotlib.pyplot as plt

    # plt.plot(B_list, plot_loss_S, color='red')
    # plt.plot(B_list, plot_loss_B, color='blue')
    # plt.show()

    if is_show_fig:
        out.plot_B_mesh()
    # group_names = [
    #     "stator core",
    #     "rotor core",
    #     "rotor magnets"
    # ]
    # for loss in out.loss.loss_dict.values():
    #     if "joule" in loss.name or "proximity" in loss.name :
    #         group_names.append("stator winding")
    #         loss.get_mesh_solution().plot_contour(
    #             "freqs=sum",
    #             label=f"{loss.name} Loss",
    #             group_names = group_names
    #         )
    #         group_names.pop()
    #     else:

    #         loss.get_mesh_solution().plot_contour(
    #             "freqs=sum",
    #             label=f"{loss.name} Loss",
    #             group_names = group_names
    #         )

    # plot_2D(
    #     [speed_array],
    #     array_list,
    #     xlabel="Speed [rpm]",
    #     ylabel="Losses [W]",
    #     legend_list=[o.name for o in out.loss.loss_dict.values()],
    # )

    # out.loss.meshsol_list[0].plot_contour(
    #     "freqs=sum",
    #     label="Loss",
    #     group_names=["stator core", "stator winding"],
    #     # clim=[2e4, 2e7],
    # )

    # out.loss.meshsol_list[0].plot_contour(
    #     "freqs=sum",
    #     label="Loss",
    #     group_names=["rotor core", "rotor magnets"],
    #     # clim=[2e4, 2e7],
    # )
    # txt = f"total_power: {out.mag.Pem_av}\n"
    # txt += F"speed = {SPEED} rpm\n"
    # txt += "\n".join([f"{o.name}: {o.get_loss_scalar(out.elec.OP.felec)}" for o in out.loss.loss_dict.values()])
    # txt += F"speed = {SPEED/3} rpm\n"
    # txt += "\n".join([f"{o.name}: {o.get_loss_scalar(SPEED /3/60 * p)}" for o in out.loss.loss_dict.values()])

    # with open(F"{SPEED} rpm.txt", "w") as f:
    #     f.write(txt)


# To run it without pytest
