from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from pyleecan._core.errors import FieldMissingError
from pyleecan.loss.loss_model import LossModel
from pyleecan.loss.utils.slices import get_slice_axis, get_slice_request, iter_slices

if TYPE_CHECKING:
    from pyleecan.output.output import Output
    from pyleecan.scidatatool.data import Data
    from pyleecan.simulation.simulation import Simulation


class LossModelProximity(LossModel):
    """Proximity Loss Model Class.

    Attributes
    ----------
    k_p : float or None, default None
        Proximity loss coefficient [W/kg]
    """

    k_p: float | None = None

    def comp_coeff(self, *, Tsta: float, simu: Simulation) -> float:
        """Compute the Proximity loss coefficient [W/kg].

        Parameters
        ----------
        Tsta : float
            Temperature of the stator [deg Celsius]
        simu : Simulation
            Simulation of the loss model

        Returns
        -------
        k_p : float
            Proximity loss coefficient [W/kg]
        """
        T_op = Tsta
        winding = simu.machine.stator.winding
        sigma = winding.conductor.cond_mat.elec.get_conductivity(T_op=T_op)
        d = winding.conductor.Wwire
        kf = simu.machine.stator.comp_fill_factor()

        # Proximity loss coefficient [W/kg]
        self.k_p = kf * np.pi**2 / 8 * sigma * d**2
        return self.k_p

    def comp_loss(
        self, *, Tsta: float, Trot: float, output: Output
    ) -> tuple[np.ndarray, dict[str, np.ndarray], np.ndarray]:
        """Calculate proximity loss density, depending on frequency.

        The loss density is given by an eddy-current loss model:

            P = k_p * f^2 * B^2

        Parameters
        ----------
        Tsta : float
            Temperature of the stator [deg Celsius]
        Trot : float
            Temperature of the rotor [deg Celsius]
        output : Output
            Output of the simulation

        Returns
        -------
        Pprox_density : ndarray
            Average proximity loss density (frequency=0Hz) for all elements [W/m3]
        Pprox_dict: {ndarray}
            Dict containing the array of proximity losses by contribution and for all frequencies in magnetic flux density [W]
        freqs: ndarray
            frequency vector of magnetic flux density harmonics [Hz]
        """

        OP = output.elec.OP
        if OP is None:
            raise FieldMissingError(
                "OutElec.OP is not set: generate the input first (gen_input)"
            )
        if output is None:
            raise ValueError(
                "Cannot calculate proximity losses if simu is not in an Output"
            )
        else:
            pass

        machine = output.simu.machine

        lamination = machine.stator if "stator" in self.group else machine.rotor
        Lst = lamination.L1

        # Compute the Proximity loss coefficient (if not enforced)
        k_p = self.k_p
        if k_p is None:
            k_p = self.comp_coeff(Tsta=Tsta, simu=output.simu)

        # Get fundamental frequency
        felec = OP.get_felec()

        # Get magnetic meshsolution and label suffix of the frame in which group quantities are calculated
        meshsol, suffix = output.get_frame_meshsolution(self.group, "proximity losses")

        if "B" + suffix in meshsol:
            Bvect = meshsol["B" + suffix].field
        else:
            raise ValueError(
                "Cannot calculate proximity losses if B is not in meshsolution"
            )

        # Get mesh spatial symmetries (including (anti)-periodicities)
        per_a = meshsol.mesh.sym

        # Get element indices associated to group
        Igrp = meshsol.group[self.group]

        # Get element surface associated to group
        Se = meshsol.mesh.get_element_area()[Igrp]

        # Compute magnetic flux density FFT of each slice
        axis_z = get_slice_axis(Bvect)
        Bfft = Bvect.get_xyz_along(
            "freqs", "indice=" + str(Igrp), get_slice_request(axis_z)
        )
        freqs = Bfft["freqs"]

        # Compute the loss density for each frequency and element, averaged over the slices
        Pprox_density = np.sum(
            [
                weight
                * k_p
                * freqs[:, None] ** 2
                * (np.abs(B["comp_x"]) ** 2 + np.abs(B["comp_y"]) ** 2)
                for weight, B in iter_slices(Bfft, ("comp_x", "comp_y"), axis_z)
            ],
            axis=0,
        )

        # Integrate volumic density over core volume to get loss value
        Pprox = Lst * per_a * np.matmul(Pprox_density, Se)

        # Sum over frequencies to get average loss density value per element
        Pprox_density = np.sum(Pprox_density, axis=0, keepdims=True)

        # Store losses contribution for each frequency in dict
        Pprox_dict = {self.group + " losses": Pprox}

        # Get eddy-current proximity loss polynomial coefficient
        A = np.sum(Pprox) / felec**2
        self.coeff_dict = {"2.0": A}

        return Pprox_density, Pprox_dict, freqs

    def comp_loss_time(
        self,
        axes_dict: dict[str, Data],
        is_mirror: bool,
        *,
        Tsta: float,
        Trot: float,
        output: Output,
    ) -> tuple[np.ndarray, dict[str, np.ndarray]]:
        """Calculate proximity loss density over time.

            Pprox_density = k_p * (dB/dt)^2

        Parameters
        ----------
        axes_dict: {Data}
            Dict containing Time (including (anti-)periodicties) and Indices axes used in any Loss module
        is_mirror : bool
            True to mirror magnetic mesh quantities calculate in stator and rotor frames to get the same Time axis
        Tsta : float
            Temperature of the stator [deg Celsius]
        Trot : float
            Temperature of the rotor [deg Celsius]
        output : Output
            Output of the simulation

        Returns
        -------
        Pprox_density : ndarray
            Proximity loss density function of time and elements [W/m3]
        Pprox_dict: {ndarray}
            Dict containing the array of proximity losses over time
        """

        OP = output.elec.OP
        if OP is None:
            raise FieldMissingError(
                "OutElec.OP is not set: generate the input first (gen_input)"
            )
        if output is None:
            raise ValueError(
                "Cannot calculate proximity losses if simu is not in an Output"
            )
        else:
            pass

        machine = output.simu.machine

        lamination = machine.stator if "stator" in self.group else machine.rotor
        Lst = lamination.L1

        # Compute the Proximity loss coefficient (if not enforced)
        k_p = self.k_p
        if k_p is None:
            k_p = self.comp_coeff(Tsta=Tsta, simu=output.simu)

        # Get magnetic meshsolution and label suffix of the frame in which group quantities are calculated
        meshsol, suffix = output.get_frame_meshsolution(self.group, "proximity losses")

        if "B" + suffix in meshsol:
            Bvect = meshsol["B" + suffix].field
        else:
            raise ValueError(
                "Cannot calculate proximity losses if B is not in meshsolution"
            )

        # Get mesh spatial symmetries (including (anti)-periodicities)
        per_a = meshsol.mesh.sym

        # Get surface and number of all elements
        Se_all = meshsol.mesh.get_element_area()

        # Get element indices associated to group
        Igrp = meshsol.group[self.group]

        # Get element surface associated to group
        Se = Se_all[Igrp]

        # Compute magnetic flux density derivative over time
        dB_dt_v = Bvect.get_vectorfield_along("time=derivate", "indice", "z")

        if is_mirror:
            # Rebuild mesh quantities on time steps given by axes_dict
            time_val = axes_dict["time"].get_values(is_smallestperiod=True)
            dB_dt = dB_dt_v.get_xyz_along(
                "time=axis_data",
                "indice=" + str(Igrp),
                "z=mean",
                axis_data={"time": time_val},
            )
        else:
            dB_dt = dB_dt_v.get_xyz_along(
                "time[smallestperiod]", "indice=" + str(Igrp), "z=mean"
            )

        # Compute the loss density for each element function of time
        Pprox_density = (
            k_p / (2 * np.pi**2) * (dB_dt["comp_x"] ** 2 + dB_dt["comp_y"] ** 2)
        )

        # Integrate volumic density over core volume
        Pprox = Lst * per_a * np.matmul(Pprox_density, Se)

        Pprox_dict = {self.group + " losses": Pprox}

        # Get fundamental frequency
        felec = OP.get_felec()

        # Save coefficients to rebuild losses for same (Id,Iq) but at a different speed
        A = Pprox.mean() / felec**2
        self.coeff_dict = {"2": A}

        return Pprox_density, Pprox_dict
