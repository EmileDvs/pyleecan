"""Loss models by physical model.

Electrical, magnetic and mechanical (``get_loss_models`` of each), and the computation of the losses of a model
(``comp_losses`` of each, run by the simulation after its models).
"""

from __future__ import annotations

from collections.abc import Iterable
from logging import Logger
from typing import TYPE_CHECKING

from pyleecan._core.errors import FieldMissingError
from pyleecan.loss.loss_model import LossModel
from pyleecan.loss.loss_model_bertotti import LossModelBertotti
from pyleecan.loss.loss_model_joule import LossModelJoule
from pyleecan.loss.loss_model_magnet import LossModelMagnet
from pyleecan.loss.loss_model_proximity import LossModelProximity
from pyleecan.loss.loss_model_steinmetz import LossModelSteinmetz
from pyleecan.loss.loss_model_windage_pyrhonen import LossModelWindagePyrhonen
from pyleecan.loss.utils.axes import comp_loss_axes
from pyleecan.output.out_loss import LossName

if TYPE_CHECKING:
    from pyleecan.output.output import Output


def get_loss_models_elec(
    groups: Iterable[str], *, type_skin_effect: int = 1, is_time_domain: bool = False
) -> dict[LossName, LossModel]:
    """Loss models of the electrical model: the Joule losses of the stator winding ("stator joule"), if any.

    Parameters
    ----------
    groups : iterable of str
        Groups of the mesh or parts of the machine ("stator winding"...)
    type_skin_effect : int
        Skin effect of the resistance (0 to ignore it, 1 to consider it)
    is_time_domain : bool
        True to compute the losses over time (``comp_loss_time``, not validated yet), False in the frequency domain

    Returns
    -------
    loss_models : dict
        Loss models by name of the losses
    """
    if "stator winding" not in groups:
        return {}
    return {
        "stator joule": LossModelJoule(
            group="stator winding",
            type_skin_effect=type_skin_effect,
            is_time_domain=is_time_domain,
        )
    }


def get_loss_models_mag(
    groups: Iterable[str],
    *,
    type_loss_model_core: str = "Steinmetz",
    is_stacking_factor: bool = True,
    k_hy: float | None = None,
    k_ed: float | None = None,
    k_ex: float | None = None,
    alpha_B: float | None = None,
    alpha_f: float | None = None,
    k_p: float | None = None,
    is_time_domain: bool = False,
) -> dict[LossName, LossModel]:
    """Loss models of the magnetic model, computed from the magnetic fields, for the groups present.

    The cores ("stator core", "rotor core": Bertotti or Steinmetz), the proximity losses of the stator winding
    ("stator proximity") and the magnets ("rotor magnets").

    Parameters
    ----------
    groups : iterable of str
        Groups of the mesh ("stator core", "stator winding", "rotor core", "rotor magnets")
    type_loss_model_core : {"Bertotti", "Steinmetz"}
        Loss model of the cores
    is_stacking_factor : bool
        True to account for the stacking factor of the laminations in the core losses
    k_hy : float or None
        Hysteresis loss coefficient of the cores (None: fitted on the loss curves of the material) [W/(m3*T2*Hz)]
    k_ed : float or None
        Eddy-current loss coefficient of the cores [W/(m3*T2*Hz2)]
    k_ex : float or None
        Excess loss coefficient of the cores (Bertotti) [W/(m3*T2*Hz2)]
    alpha_B : float or None
        Exponent of the flux density of the core losses
    alpha_f : float or None
        Exponent of the frequency of the core losses (Steinmetz)
    k_p : float or None
        Proximity loss coefficient [W/(m3*T2*Hz2)]
    is_time_domain : bool
        True to compute the losses over time (``comp_loss_time``, not validated yet), False in the frequency domain

    Returns
    -------
    loss_models : dict
        Loss models by name of the losses
    """
    if type_loss_model_core not in ("Bertotti", "Steinmetz"):
        raise ValueError(
            f"Loss model of the cores: 'Bertotti' or 'Steinmetz', not {type_loss_model_core!r}"
        )
    groups = list(groups)

    def core(group: str) -> LossModel:
        """Loss model of a core."""
        if type_loss_model_core == "Bertotti":
            return LossModelBertotti(
                group=group,
                k_hy=k_hy,
                k_ed=k_ed,
                k_ex=k_ex,
                alpha_B=alpha_B,
                is_stacking_factor=is_stacking_factor,
                is_time_domain=is_time_domain,
            )
        return LossModelSteinmetz(
            group=group,
            k_hy=k_hy,
            k_ed=k_ed,
            alpha_f=alpha_f,
            alpha_B=alpha_B,
            is_stacking_factor=is_stacking_factor,
            is_time_domain=is_time_domain,
        )

    models: dict[LossName, LossModel] = {}
    if "stator core" in groups:
        models["stator core"] = core("stator core")
    if "stator winding" in groups:
        models["stator proximity"] = LossModelProximity(
            group="stator winding", k_p=k_p, is_time_domain=is_time_domain
        )
    if "rotor core" in groups:
        models["rotor core"] = core("rotor core")
    if "rotor magnets" in groups:
        models["rotor magnets"] = LossModelMagnet(
            group="rotor magnets", is_time_domain=is_time_domain
        )
    return models


def get_loss_models_mech(groups: Iterable[str]) -> dict[LossName, LossModel]:
    """Loss models of the mechanical model: the windage losses of the air gap ("windage"), if any.

    Parameters
    ----------
    groups : iterable of str
        Groups of the mesh or parts of the machine ("airgap"...)

    Returns
    -------
    loss_models : dict
        Loss models by name of the losses
    """
    if "airgap" not in groups:
        return {}
    return {"windage": LossModelWindagePyrhonen(group="airgap")}


def comp_out_losses(
    loss_dict: dict[LossName, LossModel],
    *,
    Tsta: float,
    Trot: float,
    output: Output,
    logger: Logger,
) -> None:
    """Compute the losses of loss models on the magnetic mesh solution.

    Stored by name in ``output.loss.loss_dict`` with their axes (``OutLoss.axes_dict``, for
    ``OutLoss.get_meshsolution``).

    Parameters
    ----------
    loss_dict : dict
        Loss models by name of the losses
    Tsta : float
        Temperature of the stator [deg Celsius]
    Trot : float
        Temperature of the rotor [deg Celsius]
    output : Output
        Output of the simulation (its magnetic mesh solution)
    logger : Logger
        Logger of the model computing the losses
    """
    # Check the mesh solution of the magnetic model
    if output.mag.meshsolution is None:
        raise FieldMissingError(
            "OutMag.meshsolution is None: the losses need the mesh solution of the magnetic model (run a magnetic"
            " model computing it, MagFEMM...)"
        )

    # Compute the losses of each model
    for name, model in loss_dict.items():
        logger.info(f"Computing the {name} losses")
        output.loss.loss_dict[name] = model.comp_out_loss(
            name, Tsta=Tsta, Trot=Trot, output=output
        )

    # Store the axes of the losses: the ones of the magnetic model (Magnetics.comp_axes)
    axes_mag = output.mag.axes_dict
    if axes_mag is not None:
        if "time_loss" in axes_mag and "freqs_loss" in axes_mag:
            loss_axes = {"time": axes_mag["time_loss"], "freqs": axes_mag["freqs_loss"]}
        else:  # Magnetic axes computed by another model (input flux...)
            loss_axes, _ = comp_loss_axes(axes_mag)
        if "indice_element" in axes_mag:
            loss_axes["indice_element"] = axes_mag["indice_element"]
        output.loss.axes_dict = {
            key: axis.model_copy(deep=True) for key, axis in loss_axes.items()
        }
