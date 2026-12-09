from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

import numpy as np
from pydantic import Field

from pyleecan._core.errors import FieldMissingError
from pyleecan._core.pyleecan_model import PyleecanModel
from pyleecan.loss.utils.axes import comp_loss_axes
from pyleecan.output.out_loss_model import OutLossModel
from pyleecan.scidatatool.data_1d import Data1D
from pyleecan.scidatatool.data_freq import DataFreq
from pyleecan.scidatatool.data_time import DataTime

if TYPE_CHECKING:
    from pyleecan.output.output import Output
    from pyleecan.scidatatool.data import Data


class LossModel(PyleecanModel):
    """Abstract Loss Model Class.

    Attributes
    ----------
    name : str, default ""
        Name of the loss simulation (has to be unique)
    group : str, default ""
        Group in which the loss will be computed
    coeff_dict : dict, default {}
        Dict of coefficients to compute losses with respect to frequency
    is_time_domain : bool, default False
        True to compute the losses over time (comp_loss_time, not validated yet), False in the frequency domain
    """

    name: str = ""
    group: str = ""
    coeff_dict: dict[str, Any] = Field(default_factory=dict)
    is_time_domain: bool = False

    _none_is_default: ClassVar[tuple[str, ...]] = ("coeff_dict",)
    """Fields whose None (files of v1) is their default"""

    if TYPE_CHECKING:
        # Members of the daughter classes, for the type checkers
        # (not defined at runtime: no field, no method)

        def comp_loss(
            self, *, Tsta: float, Trot: float, output: Output
        ) -> tuple[np.ndarray, dict[str, np.ndarray], np.ndarray]:
            """Loss density, losses by contribution and frequency, and frequencies.

            Loss density summed over the frequencies (1, elements of the group) [W/m3], losses by contribution and
            frequency ("<group> losses" the total) [W], frequencies [Hz]; ``coeff_dict`` set.
            """
            ...

        def comp_loss_time(
            self,
            axes_dict: dict[str, Data],
            is_mirror: bool,
            *,
            Tsta: float,
            Trot: float,
            output: Output,
        ) -> tuple[np.ndarray, dict[str, np.ndarray]]:
            """Loss density over time (time steps, elements of the group) [W/m3], losses by contribution over time [W]."""
            ...

    def comp_out_loss(
        self, name: str, *, Tsta: float, Trot: float, output: Output
    ) -> OutLossModel:
        """Losses of the model, as stored in ``OutLoss.loss_dict``.

        In the frequency domain (``comp_loss``), or over time (``comp_loss_time``, ``is_time_domain``: not validated
        yet; the losses averaged over time, no coefficients in the electrical frequency).

        Parameters
        ----------
        name : str
            Name of the losses ("stator core"...)
        Tsta : float
            Temperature of the stator [deg Celsius]
        Trot : float
            Temperature of the rotor [deg Celsius]
        output : Output
            Output of the simulation

        Returns
        -------
        out_loss_model : OutLossModel
            Losses: density on the elements of the group, contributions by frequency, or over time
            (``loss_data``), total (``scalar_value``), coefficients of the polynomial in the electrical frequency
            (``coeff_dict``, frequency domain)
        """
        # Compute the losses over time
        if self.is_time_domain:
            return self._comp_out_loss_time(name, Tsta=Tsta, Trot=Trot, output=output)

        # Compute the losses in the frequency domain
        loss_density, loss_val_dict, freqs = self.comp_loss(
            Tsta=Tsta, Trot=Trot, output=output
        )
        if not self.coeff_dict:
            raise FieldMissingError(
                f"The loss model {name!r} computed no coefficients (coeff_dict)"
            )
        scalar_value = 0.0
        for key, values in loss_val_dict.items():
            if (
                "losses" in key
            ):  # The other keys: contributions (hysteresis, eddy currents...)
                scalar_value = float(values.sum())
        Time = output.mag.axes_dict["time"] if output.mag.axes_dict else None
        loss_data = DataFreq(
            name=name,
            symbol="L",
            unit="W",
            values=np.hstack([values[:, None] for values in loss_val_dict.values()]),
            axes=[
                Data1D(
                    name="freqs",
                    unit="Hz",
                    values=freqs,
                    normalizations=dict(Time.normalizations) if Time else {},
                ),
                Data1D(
                    name="type",
                    unit=" ",
                    values=np.array(list(loss_val_dict.keys())),
                    is_components=True,
                    is_overlay=True,
                    filter={"type": []},
                ),
            ],
        )
        return OutLossModel(
            name=name,
            loss_density=loss_density,
            scalar_value=scalar_value,
            group=self.group,
            loss_model=type(self).__name__,
            loss_data=loss_data,
            coeff_dict=self.coeff_dict.copy(),
        )

    def _comp_out_loss_time(
        self, name: str, *, Tsta: float, Trot: float, output: Output
    ) -> OutLossModel:
        """Losses of the model computed over time (``comp_loss_time``), averaged over time.

        Parameters
        ----------
        name : str
            Name of the losses ("stator core"...)
        Tsta : float
            Temperature of the stator [deg Celsius]
        Trot : float
            Temperature of the rotor [deg Celsius]
        output : Output
            Output of the simulation

        Returns
        -------
        out_loss_model : OutLossModel
            Losses: density averaged over time on the elements of the group, contributions over time
            (``loss_data``), mean total (``scalar_value``)
        """
        # Check that the model computes over time
        if not hasattr(self, "comp_loss_time"):
            raise ValueError(
                f"{type(self).__name__} has no time domain model: set is_time_domain to False"
            )
        if output.mag.axes_dict is None:
            raise FieldMissingError(
                "OutMag.axes_dict is None: the losses over time need the axes of the magnetic model"
            )

        # Compute the losses on the time axis of the magnetic model
        axes_dict, is_mirror = comp_loss_axes(output.mag.axes_dict)
        loss_density, loss_val_dict = self.comp_loss_time(
            axes_dict, is_mirror, Tsta=Tsta, Trot=Trot, output=output
        )

        # Average the total losses and their density over time
        scalar_value = 0.0
        for key, values in loss_val_dict.items():
            if (
                "losses" in key
            ):  # The other keys: contributions (hysteresis, eddy currents...)
                scalar_value = float(np.mean(values))
        loss_data = DataTime(
            name=name,
            symbol="L",
            unit="W",
            values=np.hstack([values[:, None] for values in loss_val_dict.values()]),
            axes=[
                axes_dict["time"].model_copy(deep=True),
                Data1D(
                    name="type",
                    unit=" ",
                    values=np.array(list(loss_val_dict.keys())),
                    is_components=True,
                    is_overlay=True,
                    filter={"type": []},
                ),
            ],
        )
        return OutLossModel(
            name=name,
            loss_density=np.mean(loss_density, axis=0, keepdims=True),
            scalar_value=scalar_value,
            group=self.group,
            loss_model=type(self).__name__,
            loss_data=loss_data,
        )
