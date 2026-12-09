from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, cast

import numpy as np
from pydantic import Field

from pyleecan._core.errors import FieldMissingError
from pyleecan._core.pyleecan_model import PyleecanModel
from pyleecan.loss.utils.slices import get_slice_axis, get_slice_request, iter_slices
from pyleecan.machine.utils.labels import STATOR_LAB
from pyleecan.mesh.mesh_solution import MeshSolution
from pyleecan.mesh.solution_data import SolutionData
from pyleecan.mesh.solution_mat import SolutionMat
from pyleecan.mesh.solution_vector import SolutionVector
from pyleecan.output.out_internal import OutInternal
from pyleecan.scidatatool.data import Data
from pyleecan.scidatatool.data_nd import DataND
from pyleecan.scidatatool.data_time import DataTime
from pyleecan.scidatatool.norm_ref import NormRef
from pyleecan.scidatatool.utils.derivation_integration import integrate
from pyleecan.scidatatool.vector_field import VectorField
from pyleecan.simulation.slice_model import SliceModel

if TYPE_CHECKING:
    from pyleecan.machine.machine import Machine
    from pyleecan.material.material import Material
    from pyleecan.mesh.solution import Solution
    from pyleecan.output.output import Output


class OutMag(PyleecanModel):
    """Gather the magnetic module outputs.

    Attributes
    ----------
    axes_dict : {Data} or None, default None
        Dict containing axes data used for Magnetics
    B : VectorField or None, default None
        Airgap flux density VectorField object [H]
    Tem : DataND or None, default None
        Electromagnetic torque DataTime object [N.m]
    Tem_av : float or None, default None
        Average Electromagnetic torque [N.m]
    Tem_rip_norm : float or None, default None
        Peak to Peak Torque ripple normalized according to average torque (None if average torque=0)
    Tem_rip_pp : float or None, default None
        Peak to Peak Torque ripple [N.m]
    Phi_wind_stator : DataND or None, default None
        Stator winding flux DataTime object [Wb]
    Phi_wind : {DataND}, default {}
        Dict of lamination winding fluxlinkage DataTime objects [Wb]
    emf : DataND or None, default None
        Electromotive force DataTime object [V]
    meshsolution : MeshSolution or None, default None
        FEA software mesh and solution
    logger_name : str, default "Pyleecan.Magnetics"
        Name of the logger to use
    internal : OutInternal or None, default None
        OutInternal object containing outputs related to a specific model
    Rag : float or None, default None
        Radius value for air-gap computation
    Pem_av : float or None, default None
        Average Electromagnetic power [W]
    Slice : SliceModel or None, default None
        Slice model to account for skew
    Tem_slice : DataND or None, default None
        Electromagnetic torque DataTime object including torque per slice [N]
    Phi_wind_slice : {DataND}, default {}
        Dict of lamination winding fluxlinkage DataTime objects per slice [Wb/m]
    Tem_norm : float, default 0.001
        Torque normalization [N.m]
    demag_area_ratio : float or None, default None
        Area of the magnets irreversibly demagnetized (field beyond the knee of their curve) over their area (``comp_demagnetization``)
    demag_Brm_loss : float or None, default None
        Relative fall of the mean remanent flux density of the magnets after the load (``comp_demagnetization``)
    """

    axes_dict: dict[str, Data] | None = None
    B: VectorField | None = None
    Tem: DataND | None = None
    Tem_av: float | None = None
    Tem_rip_norm: float | None = None
    Tem_rip_pp: float | None = None
    Phi_wind_stator: DataND | None = None
    Phi_wind: dict[str, DataND] = Field(default_factory=dict)
    emf: DataND | None = None
    meshsolution: MeshSolution | None = None
    logger_name: str = "Pyleecan.Magnetics"
    internal: OutInternal | None = None
    Rag: float | None = None
    Pem_av: float | None = None
    Slice: SliceModel | None = None
    Tem_slice: DataND | None = None
    Phi_wind_slice: dict[str, DataND] = Field(default_factory=dict)
    Tem_norm: float = 0.001
    demag_area_ratio: float | None = None
    demag_Brm_loss: float | None = None

    _none_is_default: ClassVar[tuple[str, ...]] = (
        "Tem_norm",
        "Phi_wind",
        "Phi_wind_slice",
    )
    """Fields whose None (files of v1) is their default"""

    def clean(self, clean_level: int = 1) -> None:
        """Clean Magnetics standard outputs depending on cleaning level.

        Parameters
        ----------
        clean_level : int
            Value to indicate which fields to clean in OutMag (default=1/min=0/max=4/5=LUT)

        """

        # if clean_level = 0:
        # keep all outputs

        if clean_level == 5:  # LUT
            # Keep B, Tem_slice, Phi_wind_slice
            self.meshsolution = None
            self.Tem = None
            self.Phi_wind = {}
            self.Phi_wind_stator = None
            self.emf = None
            self.internal = None
            self.axes_dict = None
            return

        if clean_level > 0:
            # clean meshsolution
            self.meshsolution = None

        if clean_level > 1:
            # clean airgap flux density
            self.B = None

        if clean_level > 2:
            # clean Tem/Phi_wind quantities
            self.Tem = None
            self.Tem_slice = None
            self.Phi_wind_slice = {}
            self.Phi_wind_stator = None
            self.Phi_wind = {}
            self.emf = None

        if clean_level > 3:
            # clean all internal outputs
            self.internal = None
            self.axes_dict = None

        else:
            # clean internal depending on log_level
            if self.internal is not None:
                getattr(self.internal, "clean")(clean_level)

    def comp_demagnetization(
        self,
        *,
        machine: Machine,
        T_mag: float = 20,
        group_name: str = "rotor magnets",
    ) -> MeshSolution:
        """Compute the irreversible demagnetization of the magnets from the mesh solution.

        The solver models a linear magnet, ``B = mu0 mur_lin H + Br m``: the magnetization direction ``m`` of each
        element is the one of ``B - mu0 mur_lin H``, and its demagnetizing field the field against it,
        ``H_demag = -H.m``. An element is demagnetized when its largest demagnetizing field over time exceeds the knee
        field of its material (``MatMagnetics.get_Hk``). After the load, each element recoils from its worst point with
        the slope ``mu0 mur_lin``: its remanent flux density falls by the polarization lost on the demagnetization
        curve, ``Br - Br' = J_lin - J`` at its largest demagnetizing field (``MatMagnetics.comp_polarization``).

        Stored: ``demag_area_ratio`` (area of the demagnetized elements over the area of the magnets) and
        ``demag_Brm_loss`` (relative fall of the remanent flux density, averaged over the area of the magnets).

        Parameters
        ----------
        machine : Machine
            Machine simulated, the material of its rotor magnets (``Hcj20``)
        T_mag : float
            Temperature of the magnets [degC]
        group_name : str
            Group of the magnets in the mesh solution

        Returns
        -------
        magnets : MeshSolution
            Mesh solution of the magnets, with their demagnetizing field "H_{demag}" (time, element) [A/m]
        """
        # Check the fields of the mesh solution
        if self.meshsolution is None:
            raise FieldMissingError(
                "No mesh solution stored (OutMag.meshsolution): run the magnetic model with"
                " is_get_meshsolution=True (or is_comp_demag=True)"
            )
        if not {"B_R", "H_R"} <= set(self.meshsolution.keys()):
            raise FieldMissingError(
                'The mesh solution has no flux density or field in the rotor frame: add "B" and "H" to the'
                " solution_list of MagFEMM"
            )
        material = _get_rotor_magnet_material(machine).mag
        if material.mur_lin is None:
            raise FieldMissingError(
                "MatMagnetics.mur_lin is None: give the relative permeability of the magnets"
            )

        # Read B and H on the magnets at every time step, in the rotor frame
        meshsol = self.meshsolution
        if group_name not in meshsol.group:
            raise ValueError(f"No group '{group_name}' in the mesh solution")
        indices = meshsol.group[group_name]
        B_field, H_field = meshsol["B_R"].field, meshsol["H_R"].field
        axis_z = get_slice_axis(H_field)
        request = (
            "time[oneperiod]",
            "indice=" + str(indices),
            get_slice_request(axis_z),
        )
        B_result = B_field.get_xyz_along(*request, is_squeeze=False)
        H_result = H_field.get_xyz_along(*request, is_squeeze=False)
        indices = np.asarray(
            H_result["indice"]
        )  # Elements of the magnets, in the order of the values
        shape = (len(H_result["time"]), len(indices))  # (time, element)
        B_slices = iter_slices(B_result, ("comp_x", "comp_y"), axis_z)
        H_slices = iter_slices(H_result, ("comp_x", "comp_y"), axis_z)

        # Calculate the demagnetizing field of each slice (time, element): against the magnetization direction of
        # the linear magnet of the solver
        mu0 = 4e-7 * np.pi  # Permeability of the vacuum [H/m]
        H_demag_slices = []
        for (_, B), (_, H) in zip(B_slices, H_slices, strict=True):
            Bx, By = B["comp_x"].reshape(shape), B["comp_y"].reshape(shape)
            Hx, Hy = H["comp_x"].reshape(shape), H["comp_y"].reshape(shape)
            Mx = Bx - mu0 * material.mur_lin * Hx
            My = By - mu0 * material.mur_lin * Hy
            H_demag_slices.append(-(Hx * Mx + Hy * My) / np.hypot(Mx, My))

        # Keep the worst slice, then the largest demagnetizing field over time [A/m]
        H_demag = np.max(H_demag_slices, axis=0)
        H_demag_max = np.clip(np.max(H_demag, axis=0), 0, None)

        # Calculate the area of the elements beyond the knee field
        area = meshsol.mesh.get_element_area()[indices]
        is_demag = H_demag_max > material.get_Hk(T_op=T_mag)
        self.demag_area_ratio = float(np.sum(area[is_demag]) / np.sum(area))

        # Calculate the remanent flux density after the load: the polarization lost at the worst point
        Br = material.get_Brm(T_op=T_mag)
        J_lin = Br - (material.mur_lin - 1) * mu0 * H_demag_max
        J = material.comp_polarization(-H_demag_max, T_op=T_mag)
        Br_after = Br - (J_lin - J)
        self.demag_Brm_loss = float(1 - np.sum(area * Br_after) / (Br * np.sum(area)))

        # Add the demagnetizing field to the mesh solution of the magnets (the solutions of the rotor frame)
        rotor_solutions = {
            label: solution
            for label, solution in meshsol.solution_dict.items()
            if label.endswith("_R")
        }
        magnets = meshsol.model_copy(
            update={"solution_dict": rotor_solutions}
        ).get_group(group_name)
        magnets.add_solution(
            SolutionMat(
                label="H_{demag}",
                type_element="triangle",
                field=H_demag,
                indice=indices,
                axis_name=["time", "indice"],
                axis_size=list(H_demag.shape),
                unit="A/m",
            )
        )
        return magnets

    def comp_emf(self, *, output: Output) -> None:
        """Compute the Electromotive force [V].

        Parameters
        ----------
        output : Output
            Output of the simulation holding the object

        """

        if not self.Phi_wind:
            raise ValueError(
                "The winding flux is not computed (OutMag.Phi_wind): run the magnetic model first"
            )
        # Get stator winding flux
        Phi_wind = self.Phi_wind[
            output.simu.machine.stator.get_label(machine=output.simu.machine)
        ]

        EMF = Phi_wind.get_data_along("time=derivate", "phase")

        EMF.name = "Stator Winding Electromotive Force"
        EMF.unit = "V"
        EMF.symbol = "EMF"

        self.emf = EMF

    def comp_power(self, output: Output | None = None) -> None:
        """Compute the Output power.

        Parameters
        ----------
        output : Output, optional
            Output of the simulation holding the object
        """

        if (
            output is not None
            and output.elec is not None
            and output.elec.OP is not None
            and output.elec.OP.get_N0() is not None
            and self.Tem_av is not None
        ):
            self.Pem_av = 2 * np.pi * output.elec.OP.get_N0() / 60 * self.Tem_av
        else:
            self.Pem_av = None

    def comp_torque_MT(self, *, output: Output) -> np.ndarray | None:
        """Compute the rotor electromagnetic torque from Maxwell Stress Tensor (inner or outer rotor).

        Parameters
        ----------
        output : Output
            Output of the simulation holding the object

        Returns
        -------
        Tem_slice : ndarray or None
            Rotor electromagnetic torque per slice [N] (None without radial and
            tangential flux density)

        """
        Tem_slice = None
        B = self.B

        if (
            B is not None
            and "radial" in B.components.keys()
            and "tangential" in B.components.keys()
        ):
            machine = output.simu.machine

            # Load airgap Maxwell Stress Tensor
            Brphiz = B.get_rphiz_along(
                "time[smallestperiod]",
                "angle[smallestperiod]",
                "z[smallestpattern]",
                is_squeeze=False,
            )

            Br = Brphiz["radial"]
            Bt = Brphiz["tangential"]

            if self.Rag is None:
                R = machine.comp_Rgap_mec()
            else:
                R = self.Rag

            # Magnetic void permeability
            mu_0 = 4 * np.pi * 1e-7

            # Integrate over angle to get the electromagnetic torque per slice
            Nper, _ = B.get_axes()[1].get_periodicity()
            Tem_slice = (
                R**2
                / mu_0
                * integrate(
                    values=Br * Bt,
                    ax_val=Brphiz["angle"],
                    index=1,
                    Nper=Nper,
                    is_aper=False,
                    is_phys=True,
                )[:, 0, :]
            )

            if Tem_slice.ndim == 1:
                Tem_slice = Tem_slice[:, None]

            # Torque of the rotor: the tensor gives the torque on the part inside the air gap (the stator for an
            # outer rotor, its torque opposite to the one of the rotor)
            if not machine.rotor.is_internal:
                Tem_slice = -Tem_slice

        return Tem_slice

    def get_meshsolution(self, Time: Data | None = None) -> MeshSolution:
        """Get magnetic meshsolution with solutions of stator and rotor frames merged on the same Time axis.

        OutMag.meshsolution stores solutions in stator frame (e.g. "B_S") and in rotor frame (e.g. "B_R"),
        each one defined on the elements of its frame with its own time axis.
        The returned meshsolution contains one solution per quantity (e.g. "B") defined on all elements.
        It is not stored in OutMag.

        Parameters
        ----------
        Time : Data1D
            Time axis on which to merge stator and rotor solutions (default: full time axis without periodicity)

        Returns
        -------
        meshsol : MeshSolution
            MeshSolution containing magnetic quantities for both stator and rotor elements
        """

        if self.meshsolution is None:
            raise FieldMissingError(
                "No mesh solution stored (OutMag.meshsolution): run the magnetic model with"
                " is_get_meshsolution=True"
            )

        # Pairs of stator / rotor frame solutions
        label_list = [
            key[:-2]
            for key in self.meshsolution
            if key.endswith("_S") and key[:-2] + "_R" in self.meshsolution
        ]

        if len(label_list) == 0:
            # Meshsolution is not split in stator and rotor frames
            return self.meshsolution

        axes_dict = self.axes_dict
        if axes_dict is None:
            raise ValueError(
                "The axes are not computed (OutMag.axes_dict): the stator and rotor solutions"
                " cannot be merged"
            )

        if Time is None:
            Time = axes_dict["time"].get_axis_periodic(Nper=1, is_aper=False)

        time_val = Time.get_values(is_smallestperiod=True)

        Indice_Element = axes_dict["indice_element"]
        indice_element_S = cast(Any, axes_dict["indice_element_S"]).values
        indice_element_R = cast(Any, axes_dict["indice_element_R"]).values
        Nelem = Indice_Element.get_length()

        Nt = time_val.size
        Nz = axes_dict["z"].get_length(is_pattern=True)

        # Rebuild solution dict containing both stator and rotor values
        solution_dict: dict[str, Solution] = {}
        for label in label_list:
            sol_S = self.meshsolution[label + "_S"]
            sol_R = self.meshsolution[label + "_R"]

            if sol_S.type_element == "node":
                if "indice_node" not in axes_dict:
                    raise ValueError(
                        f"The solution {label} is on the nodes, but OutMag.axes_dict has no indice_node axis"
                    )
                Indice = axes_dict["indice_node"]
                ind_S = cast(Any, axes_dict["indice_node_S"]).values
                ind_R = cast(Any, axes_dict["indice_node_R"]).values
                Nval = Indice.get_length()
            else:
                Nval = Nelem
                ind_S = indice_element_S
                ind_R = indice_element_R
                Indice = Indice_Element

            axis_list = [
                Time.model_copy(deep=True),
                Indice.model_copy(deep=True),
                axes_dict["z"].model_copy(deep=True),
            ]

            if isinstance(sol_S, SolutionVector):
                # Case for B, H

                # Calculate stator and rotor VectorField on time values
                vf_S = sol_S.field.get_vectorfield_along(
                    "time=axis_data",
                    "indice",
                    "z[smallestpattern]",
                    axis_data={"time": time_val},
                )
                vf_R = sol_R.field.get_vectorfield_along(
                    "time=axis_data",
                    "indice",
                    "z[smallestpattern]",
                    axis_data={"time": time_val},
                )

                # Rebuild values array in initial mesh format for each component
                sol_val = np.zeros((Nt, Nval, Nz, 2), dtype=float)
                for ii, (comp_S, comp_R) in enumerate(
                    zip(vf_S.components.values(), vf_R.components.values(), strict=True)
                ):
                    if comp_S.values.ndim == 2:  # No slices
                        sol_val[:, ind_S, :, ii] = comp_S.values.T[:, :, None]
                        sol_val[:, ind_R, :, ii] = comp_R.values.T[:, :, None]
                    else:
                        sol_val[:, ind_S, :, ii] = comp_S.values.swapaxes(0, 1)
                        sol_val[:, ind_R, :, ii] = comp_R.values.swapaxes(0, 1)

                solution_dict[label] = SolutionVector.build_solution_vector(
                    field=sol_val,
                    axis_list=axis_list,
                    name=vf_S.name,
                    symbol=sol_S.label,
                    unit=next(iter(vf_S.components.values())).unit,
                    type_element=sol_S.type_element,
                )

            elif isinstance(sol_S, SolutionData):
                # Case for Az_elem, Az_node, mu

                # Calculate stator and rotor DataTime on time values
                dt_S = sol_S.field.get_data_along(
                    "time=axis_data",
                    "indice",
                    "z[smallestpattern]",
                    axis_data={"time": time_val},
                )
                dt_R = sol_R.field.get_data_along(
                    "time=axis_data",
                    "indice",
                    "z[smallestpattern]",
                    axis_data={"time": time_val},
                )

                # Rebuild values array in initial mesh format
                sol_val = np.zeros((Nt, Nval, Nz), dtype=float)
                if dt_S.values.ndim == 2:  # No slices
                    sol_val[:, ind_S, :] = dt_S.values[:, :, None]
                    sol_val[:, ind_R, :] = dt_R.values[:, :, None]
                else:
                    sol_val[:, ind_S, :] = dt_S.values
                    sol_val[:, ind_R, :] = dt_R.values

                solution_dict[label] = SolutionData.build_solution_data(
                    field=sol_val,
                    axis_list=axis_list,
                    name=dt_S.name,
                    symbol=sol_S.label,
                    unit=dt_S.unit,
                    type_element=sol_S.type_element,
                )

            else:
                raise TypeError("Expecting SolutionVector or SolutionData as field")

        return MeshSolution(
            label=self.meshsolution.label,
            mesh=self.meshsolution.mesh,
            solution_dict=solution_dict,
            dimension=self.meshsolution.dimension,
            group=self.meshsolution.group,
        )

    def store(
        self, out_dict: dict, axes_dict: dict[str, Data], *, output: Output
    ) -> None:
        """Store the standard outputs of Magnetics that are temporarily in out_dict as arrays into OutMag as Data object.

        Parameters
        ----------
        out_dict : dict
            Dict containing all magnetic quantities that have been calculated in solve_slice
        axes_dict: {Data}
            Dict of axes used for magnetic calculation
        output : Output
            Output of the simulation holding the object

        """

        # Store axes dict
        self.axes_dict = axes_dict

        # Get time/frequency axis
        if "freqs" in axes_dict:
            ax1 = axes_dict["freqs"]
            if "freqs_Tem" in axes_dict:
                ax1_Tem = axes_dict["freqs_Tem"]
            else:
                ax1_Tem = None
        else:
            ax1 = axes_dict["time"]
            if "time_Tem" in axes_dict:
                ax1_Tem = axes_dict["time_Tem"]
            else:
                ax1_Tem = None

        # Get angle/wavenumber axis
        if "wavenumber" in axes_dict:
            ax2 = axes_dict["wavenumber"]
        else:
            ax2 = axes_dict["angle"]

        # Store airgap flux as VectorField object
        # Axes for each airgap flux component
        axis_list: list[Data] = [ax1, ax2, axes_dict["z"]]

        if "Rag" in out_dict:
            # Radius of the torque of the Maxwell stress tensor (comp_torque_MT, below)
            self.Rag = out_dict.pop("Rag")

        # Create VectorField with empty components
        if "B_{rad}" in out_dict or "B_{circ}" in out_dict or "B_{ax}" in out_dict:
            B = VectorField(
                name="Air gap flux density",
                symbol="B",
            )
            self.B = B

            # Radial flux component
            if "B_{rad}" in out_dict:
                B.components["radial"] = DataTime(
                    name="Air gap radial flux density",
                    unit="T",
                    symbol="B_{rad}",
                    axes=axis_list,
                    values=out_dict.pop("B_{rad}"),
                )
            # Tangential flux component
            if "B_{circ}" in out_dict:
                B.components["tangential"] = DataTime(
                    name="Air gap circumferential flux density",
                    unit="T",
                    symbol="B_{circ}",
                    axes=axis_list,
                    values=out_dict.pop("B_{circ}"),
                )
            # Axial flux component
            if "B_{ax}" in out_dict:
                B.components["axial"] = DataTime(
                    name="Air gap axial flux density",
                    unit="T",
                    symbol="B_{ax}",
                    axes=axis_list,
                    values=out_dict.pop("B_{ax}"),
                )

        # Store electromagnetic torque over time, and global values: average, peak to peak and ripple
        # (the one of the model, else the Maxwell stress tensor: None without the radial and tangential flux)
        Tem_slice = None
        if ax1_Tem is not None:
            if "Tem" in out_dict:
                Tem_slice = out_dict.pop("Tem")
            elif output is not None:
                Tem_slice = self.comp_torque_MT(output=output)
        if Tem_slice is not None and ax1_Tem is not None:
            # Store electromagnetic torque per slice (in Newton)
            self.Tem_slice = DataTime(
                name="Electromagnetic torque (axial density)",
                unit="N",
                symbol="T_{em}",
                axes=[ax1_Tem, axes_dict["z"]],
                values=Tem_slice,
                normalizations={"ref": NormRef(ref=self.Tem_norm)},
            )

            # Integrate over slice axis to get overall torque (in Newton meter)
            self.Tem = self.Tem_slice.get_data_along(
                "time[smallestperiod]", "z=integrate"
            )
            self.Tem.name = "Electromagnetic torque"

            # Calculate average torque in Nm
            self.Tem_av = np.mean(self.Tem.values)
            # self.Tem_av = float(self.Tem.get_along("time=mean")[self.Tem.symbol])

            # Calculate peak to peak torque in absolute value [N.m]
            self.Tem_rip_pp = abs(np.max(self.Tem.values) - np.min(self.Tem.values))

            # Calculate torque ripple in percentage [%]
            if self.Tem_av != 0:
                self.Tem_rip_norm = self.Tem_rip_pp / self.Tem_av
            else:
                self.Tem_rip_norm = None

        # Store list of winding flux linkage, stator winding fluxlinkage
        # and calculate electromotive force
        if "Phi_wind" in out_dict:
            machine = output.simu.machine
            elec_axes = output.elec.axes_dict
            if elec_axes is None:
                raise ValueError(
                    "The axes of the electrical output are not computed (OutElec.axes_dict)"
                )
            self.Phi_wind_slice = {}
            self.Phi_wind = {}
            for key, phi_wind in out_dict["Phi_wind"].items():
                # Store stator winding flux
                lam = machine.get_lam_by_label(key)

                Phase = elec_axes["phase_" + key]
                prefix = "Stator" if lam.is_stator else "Rotor"

                # Store winding flux linkage per phase and per slice (in Weber per meter)
                self.Phi_wind_slice[key] = DataTime(
                    name=prefix + " Winding Flux (axial density)",
                    unit="Wb/m",
                    symbol="Phi_{wind}",
                    axes=[ax1, Phase, axes_dict["z"]],
                    values=phi_wind,
                )
                # Integrate over slice axis to get overall winding flux linkage (in Weber)
                self.Phi_wind[key] = self.Phi_wind_slice[key].get_data_along(
                    "time[smallestperiod]", "phase", "z=integrate"
                )
                self.Phi_wind[key].name = prefix + " Winding Flux"

            # Particular case: Phi_wind for stator-0 has its own property
            if STATOR_LAB + "-0" in out_dict["Phi_wind"].keys():
                # TODO fix for multi stator/lamination
                self.Phi_wind_stator = self.Phi_wind[STATOR_LAB + "-0"]

            # Electromotive force computation
            # self.comp_emf()

        # Store MeshSolution object
        if "meshsolution" in out_dict:
            self.meshsolution = out_dict.pop("meshsolution")


def _get_rotor_magnet_material(machine: Machine) -> Material:
    """Material of the magnets of the rotor: of its slot, or of every magnet of its holes (one material)."""
    rotor = machine.rotor
    slot_magnet = getattr(rotor, "magnet", None)  # Magnet of the slots of a LamSlotMag
    magnets = [] if slot_magnet is None else [slot_magnet]
    for hole in getattr(rotor, "hole", []):
        magnets.extend(m for m in hole.get_magnet_dict().values() if m is not None)
    materials = {m.mat_type.name: m.mat_type for m in magnets if m.mat_type is not None}
    if len(materials) != 1:
        raise ValueError(
            "The demagnetization needs one material for the magnets of the rotor, found: "
            + (", ".join(sorted(materials)) or "none")
        )
    return next(iter(materials.values()))
