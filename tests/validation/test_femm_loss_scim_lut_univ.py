import numpy as np
import pytest

from pyleecan import load_machine
from pyleecan.definitions import dict_2D
from pyleecan.electrical.eec_scim import EEC_SCIM
from pyleecan.electrical.elec_lut_slip import ElecLUTslip
from pyleecan.electrical.electrical import Electrical
from pyleecan.loss.loss_model_joule import LossModelJoule
from pyleecan.loss.loss_model_proximity import LossModelProximity
from pyleecan.loss.loss_model_steinmetz import LossModelSteinmetz
from pyleecan.magnetics.mag_femm import MagFEMM
from pyleecan.output.lut_slip import LUTslip
from pyleecan.simulation.input_current import InputCurrent
from pyleecan.simulation.input_voltage import InputVoltage
from pyleecan.simulation.op_slip import OPslip
from pyleecan.simulation.simu1 import Simu1

is_show_fig = False


@pytest.mark.slow
@pytest.mark.femm
def test_FEMM_loss_SCIM():
    """Losses of the SCIM_5kw_Zaheer at 50 Hz, slip 0, 6.6 Arms (FEMM).

    No torque; the losses of a v2 run (FEMM 5.0, 2026-12-08) for the non-regression.
    """

    machine = load_machine("SCIM_5kw_Zaheer")

    simu = Simu1(name="test_FEMM_Loss_SCIM_5kw_Zaheer", machine=machine)

    simu.input = InputCurrent(
        Nt_tot=4 * 40,
        Na_tot=200 * 8,
        OP=OPslip(felec=50, slip_ref=0, I0_ref=6.6, IPhi0_ref=140 * np.pi / 180),
        is_periodicity_t=True,
        is_periodicity_a=True,
    )

    simu.mag = MagFEMM(
        is_periodicity_a=True,
        is_periodicity_t=True,
        nb_worker=4,
        is_get_meshsolution=True,
        is_fast_draw=True,
    )

    # Joule losses in the electrical model (at the stator temperature), the other ones in the magnetic model
    simu.elec = Electrical(
        Tsta=100,
        loss_dict={
            "stator joule": LossModelJoule(group="stator winding", type_skin_effect=1)
        },
    )
    simu.mag.loss_dict = {
        "stator core": LossModelSteinmetz(group="stator core"),
        "rotor core": LossModelSteinmetz(group="rotor core"),
        "stator proximity": LossModelProximity(group="stator winding"),
    }

    out = simu.run()

    # No torque at the synchronous speed
    assert out.mag.Tem_av == pytest.approx(0, abs=0.05)

    # Losses [W]: stator core, rotor core, Joule (6.6 Arms), proximity. The machine is skewed (5 slices): the mean of
    # the losses of the slices since 2026-12-07 (190.3, 2.70, 33.61 and 0.102 W from the flux density averaged
    # along z before). The rotor core loss at slip 0 comes from the harmonics of each slice, weighted by the
    # Steinmetz exponents fitted on the material (alpha_f 0.13, alpha_B 0.98: backlog)
    power = out.loss.get_power_dict(output=out)
    expected = {
        "stator core": 205.76,
        "rotor core": 175.52,
        "stator joule": 33.61,
        "stator proximity": 0.200,
    }
    for name, value in expected.items():
        assert power[name] == pytest.approx(value, rel=0.02), name

    # def calc_loss(coeff, B):
    #     f=80
    #     if len(coeff)==4:
    #         return coeff[0] * 80 ** coeff[2] *B**coeff[3]+coeff[1]*(f*B)**2
    #     else:
    #         return coeff[0]*80*B**coeff[1]+coeff[2]*(80*B)**coeff[3]+coeff[4]*(80*B)**coeff[5]

    # B_list=np.linspace(0,3.5,100)
    # loss=simu.loss.model_dict["stator core"]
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
        # group_names = [
        #     "stator core",
        #     "rotor core",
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

        out.loss.plot_losses(output=out)

        # Plot the flux
        out.mag.B.plot_2D_Data("angle", **dict_2D)
        # Plot the torque
        out.mag.Tem.plot_2D_Data("time", **dict_2D)
        # Plot the current
        out.elec.get_Is(output=out).plot_2D_Data("time", "phase[]", **dict_2D)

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
    reason="Slip table given by hand (ElecLUTslip): 142 Arms and 15.6 kW of stator Joule losses at the first point,"
    " against 9 A and 50 W in its parameters; its equivalent circuit to check (docs/v2/backlog.md)"
)
def test_FEMM_loss_SCIM_with_param():
    """Test to calculate losses in Toyota_Prius using Loss model based on motoranalysis validation."""

    machine = load_machine("SCIM_5kw_Zaheer")
    machine.rotor.skew = None

    simu = Simu1(name="test_FEMM_Loss_SCIM_5kW", machine=machine)

    param_list = [
        {
            "U0_ref": 202.5,
            "N0": 728.7,
            "slip_ref": 0.284,
            "Tem_av": 24.6,
            "I1_abs": 9,
            "Pjoule_s": 50,
            "Pjoule_r": 40,
        },
        {
            "U0_ref": 200,
            "N0": 9664,
            "slip_ref": 0.018,
            "Tem_av": 107,
            "I1_abs": 181,
            "Pjoule_s": 1869,
            "Pjoule_r": 1979,
        },
    ]
    param_dict = param_list[0]

    param_dict["Lm"] = np.array(
        [
            0.00364256,
            0.00364256,
            0.00295137,
            0.00213818,
            0.00160483,
            0.00128478,
            0.00107101,
            0.00091922,
            0.00080651,
            0.00071975,
            0.00065101,
        ]
    )

    param_dict["Im"] = np.array(
        [
            0,
            1.00000000e-01,
            3.34222222e01,
            6.67444444e01,
            1.00066667e02,
            1.33388889e02,
            1.66711111e02,
            2.00033333e02,
            2.33355556e02,
            2.66677778e02,
            3.00000000e02,
        ]
    )

    Lm_table = param_dict["Lm"] * 10
    Im_table = param_dict["Im"] * 1e-1

    # simu.input = InputCurrent(
    #     Nt_tot=4 * 40 ,
    #     Na_tot=200 * 8,
    #     OP=OPslip(N0 = 4832, slip_ref = 0.03, I0_ref=333),
    #     is_periodicity_t=True,
    #     is_periodicity_a=True,
    # )

    simu.input = InputVoltage(
        OP=OPslip(
            U0_ref=param_dict["U0_ref"],
            N0=param_dict["N0"],
            slip_ref=param_dict["slip_ref"],
        ),
        Na_tot=100 * 2,
        Nt_tot=100 * 2,
        is_periodicity_a=True,
        is_periodicity_t=False,
        # Nrev=1,
        angle_rotor_initial=0 * 0.02,
    )

    ELUT_Audi_eTron = LUTslip()
    ELUT_Audi_eTron.simu = Simu1(machine=machine)
    ELUT_Audi_eTron.simu.elec = Electrical(
        eec=EEC_SCIM(
            R1=0.582,
            L1=6e-3,
            Tsta=60,
            R2=1.4e-6,
            L2=44e-9,
            Trot=60,
            Lm_table=Lm_table,
            Im_table=Im_table,
            type_skin_effect=0,
            Lm=0.627,
            Im=1 * np.exp(1j * 80 * np.pi / 180),
        )
        # eec=EEC_SCIM(
        #     R1=1 / (3 * 6.6**2 / 50),  # From the Joule losses, at 135 degC
        #     L1=0.975 * 1.0899e-04,
        #     Tsta=135,
        #     R2=0.0108,
        #     L2=8.4080e-04,
        #     Trot=20,
        #     Lm_table=Lm_table,
        #     Im_table=Im_table,
        #     type_skin_effect=0,
        # )
    )

    # Configure simulation
    simu.elec = ElecLUTslip(
        Tsta=80,
        Trot=80,
        LUT_enforced=ELUT_Audi_eTron,
    )

    simu.mag = MagFEMM(
        is_periodicity_a=True,
        is_periodicity_t=True,
        nb_worker=4,
        is_get_meshsolution=True,
        is_fast_draw=True,
    )

    # Joule losses in the electrical model, the other ones in the magnetic model
    simu.elec.loss_dict = {
        "stator joule": LossModelJoule(group="stator winding", type_skin_effect=1),
        "rotor joule": LossModelJoule(group="rotor winding", type_skin_effect=1),
    }
    simu.mag.loss_dict = {
        "stator core": LossModelSteinmetz(group="stator core"),
        "rotor core": LossModelSteinmetz(group="rotor core"),
        "stator proximity": LossModelProximity(group="stator winding"),
    }

    out = simu.run()

    print(out.loss.get_power_dict(output=out))

    # def calc_loss(coeff, B):
    #     f=80
    #     if len(coeff)==4:
    #         return coeff[0] * 80 ** coeff[2] *B**coeff[3]+coeff[1]*(f*B)**2
    #     else:
    #         return coeff[0]*80*B**coeff[1]+coeff[2]*(80*B)**coeff[3]+coeff[4]*(80*B)**coeff[5]

    # B_list=np.linspace(0,3.5,100)
    # loss=simu.loss.model_dict["stator core"]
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
        # group_names = [
        #     "stator core",
        #     "rotor core",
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

        out.loss.plot_losses(output=out)

        # Plot the flux
        out.mag.B.plot_2D_Data("angle", **dict_2D)
        # Plot the torque
        out.mag.Tem.plot_2D_Data("time", **dict_2D)
        # Plot the current
        out.elec.get_Is(output=out).plot_2D_Data("time", "phase[]", **dict_2D)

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
