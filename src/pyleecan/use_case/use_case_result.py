from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Literal

import numpy as np
from pydantic import Field

from pyleecan._core.lazy_modules import plt
from pyleecan._core.pyleecan_model import PyleecanModel
from pyleecan.mesh.mesh_solution import MeshSolution
from pyleecan.output.output import Output
from pyleecan.output.xoutput import XOutput
from pyleecan.scidatatool.data_nd import DataND
from pyleecan.scidatatool.plot.figure import show_fig
from pyleecan.scidatatool.vector_field import VectorField
from pyleecan.use_case.reference import Reference, relative_error
from pyleecan.use_case.utils.paths import get_path


class UseCaseResult(PyleecanModel):
    """Result of a use case: the output of its simulation, the values asked, the comparison with the references.

    Attributes
    ----------
    name : str, default ""
        Name of the use case
    fidelity : {'full', 'fast'}, default "full"
        Fidelity of the run ("full", "fast")
    variants : [str], default []
        Labels of the variants compared, in the order of the outputs; [] without comparison
    output : Output or None, default None
        Output of the simulation (an XOutput for several operating points or variants, a LUTdq for a look-up table)
    values : dict, default {}
        Values asked, by name (numbers, arrays, objects)
    references : [Reference], default []
        Expected values of the fidelity of the run
    """

    name: str = ""
    fidelity: Literal["full", "fast"] = "full"
    variants: list[str] = Field(default_factory=list)
    output: Output | None = None
    values: dict[str, Any] = Field(default_factory=dict)
    references: list[Reference] = Field(default_factory=list)

    def check(self) -> None:
        """Raise an AssertionError listing the values which are not the expected ones."""
        failures = [
            f"{ref.name}: relative error {ref.error(get_path(self.values, ref.name)):.3g}"
            f" (rtol {ref.rtol:g}, atol {ref.atol:g}; {ref.source or 'no source'})"
            for ref in self.references
            if not ref.is_close(get_path(self.values, ref.name))
        ]
        if failures:
            raise AssertionError(
                f"{self.name} ({self.fidelity}): " + "; ".join(failures)
            )

    def check_variants(
        self, tolerances: dict[str, float], *, reference: str | None = None
    ) -> None:
        """Raise an AssertionError listing the quantities of the variants out of their tolerance.

        The quantities which differ from the ones of the reference variant by more than their tolerance
        (``compare_variants``).

        Parameters
        ----------
        tolerances : dict
            Largest relative difference allowed, by path of the quantity in the output of a variant ("mag.Tem_av",
            "mag.B")
        reference : str or None
            Label of the reference variant (None: the first one)
        """
        reference = self._get_reference(reference)
        errors = self.compare_variants(list(tolerances), reference=reference)
        failures = [
            f"{path} of {label}: relative error {error:.3g} (rtol {tolerances[path]:g})"
            for path, by_label in errors.items()
            for label, error in by_label.items()
            if not error <= tolerances[path]
        ]
        if failures:
            raise AssertionError(
                f"{self.name} ({self.fidelity}), variants against {reference}: "
                + "; ".join(failures)
            )

    def compare(self, other: UseCaseResult | None = None) -> dict[str, float]:
        """Largest relative differences with the references, or with the values of another result.

        Parameters
        ----------
        other : UseCaseResult or None
            Result compared (the numerical values of both); None: the references

        Returns
        -------
        errors : dict
            Largest relative difference by name of value
        """
        if other is None:
            return {
                ref.name: ref.error(get_path(self.values, ref.name))
                for ref in self.references
            }
        return {
            name: relative_error(value, other.values[name])
            for name, value in self.values.items()
            if name in other.values
            and _is_numeric(value)
            and _is_numeric(other.values[name])
            and np.shape(value) == np.shape(other.values[name])
        }

    def compare_variants(
        self, paths: Sequence[str], *, reference: str | None = None
    ) -> dict[str, dict[str, float]]:
        """Largest relative differences of the outputs of the variants with a reference variant.

        ``relative_error``: the largest difference over the largest reference value.

        A field (``DataND``; ``VectorField``: the largest difference of its components) is compared on the whole
        axes of the reference, its periodicities rebuilt; the time and angle axes of the variant interpolated at the
        values of the reference (the samplings may differ). A mesh solution is not compared (meshes may differ):
        compare the quantities computed on it.

        Parameters
        ----------
        paths : list of str
            Paths of the quantities in the output of a variant ("mag.Tem_av", "mag.B", "mag.Phi_wind_slice.Stator-0")
        reference : str or None
            Label of the reference variant (None: the first one)

        Returns
        -------
        errors : dict
            By path, the largest relative difference of each other variant by label
        """
        reference = self._get_reference(reference)
        expected_output = self.get_output(reference)
        errors: dict[str, dict[str, float]] = {}
        for path in paths:
            # Quantity of the reference variant compared with the one of each other variant
            expected = get_path(expected_output, path)
            errors[path] = {
                label: _difference(
                    get_path(self.get_output(label), path), expected, path
                )
                for label in self.variants
                if label != reference
            }
        return errors

    def get_output(self, variant: str | None = None) -> Output:
        """Output of a variant, or of the use case.

        Parameters
        ----------
        variant : str or None
            Label of the variant (``variants``); None: the output of the use case (an XOutput of the variants when
            there are several)

        Returns
        -------
        output : Output
            Output of the variant
        """
        if self.output is None:
            raise ValueError(f"{self.name}: the result has no output")
        if variant is None:
            return self.output
        if variant not in self.variants:
            raise ValueError(
                f"{self.name}: no variant {variant!r}, the variants: {', '.join(self.variants) or 'none'}"
            )
        assert isinstance(self.output, XOutput)  # Several variants: a parameter sweep
        return self.output.get_output(self.variants.index(variant))

    def plot_variants(
        self,
        path: str,
        *arg_list: str,
        reference: str | None = None,
        save_path: str | None = None,
        is_show_fig: bool | None = None,
        **kwargs: Any,
    ) -> None:
        """Plot a quantity of the outputs of the variants.

        A field overlaid (``plot_2D_Data`` of the reference variant with the ones of the others), a number by variant
        (bar chart).

        Parameters
        ----------
        path : str
            Path of the quantity in the output of a variant ("mag.Tem", "mag.B", "mag.Tem_av")
        *arg_list : str
            Axes of the plot of a field ("time", "angle{°}"...: ``plot_2D_Data``)
        reference : str or None
            Label of the reference variant, plotted first (None: the first one)
        save_path : str or None
            File of the figure (None: not saved)
        is_show_fig : bool or None
            True to show the figure (None: when it is not saved)
        **kwargs : Any
            Other options of ``plot_2D_Data`` for a field (component_list, unit...)
        """
        # Variants, the reference first
        reference = self._get_reference(reference)
        labels = [reference, *(label for label in self.variants if label != reference)]
        values = [get_path(self.get_output(label), path) for label in labels]

        # Show the figure by default when it is not saved
        if is_show_fig is None:
            is_show_fig = save_path is None

        # Fields: overlaid on the plot of the reference
        if isinstance(values[0], (DataND, VectorField)):
            values[0].plot_2D_Data(
                *arg_list,
                data_list=values[1:],
                legend_list=labels,
                save_path=save_path,
                is_show_fig=is_show_fig,
                **kwargs,
            )
            return

        # Numbers: a bar by variant
        fig, ax = plt.subplots()
        ax.bar(labels, [float(value) for value in values])
        ax.set_ylabel(path)
        ax.set_title(f"{self.name}: {path}")
        if save_path is not None:
            fig.savefig(save_path)
        if is_show_fig:
            show_fig(fig)

    def _get_reference(self, reference: str | None) -> str:
        """Label of the reference variant: the one given (checked), else the first one."""
        if not self.variants:
            raise ValueError(
                f"{self.name}: no variants to compare (UseCase.axes, several machines)"
            )
        if reference is None:
            return self.variants[0]
        if reference not in self.variants:
            raise ValueError(
                f"{self.name}: no variant {reference!r}, the variants: {', '.join(self.variants)}"
            )
        return reference


def _difference(value: Any, expected: Any, path: str) -> float:
    """Largest relative difference of a quantity of a variant with the one of the reference variant.

    Numbers, arrays, fields on the axes of the reference (``UseCaseResult.compare_variants``).
    """
    # Vector field: the largest difference of its components
    if isinstance(expected, VectorField):
        if not isinstance(value, VectorField):
            raise TypeError(
                f"{path}: a VectorField in the reference, {type(value).__name__} in the variant"
            )
        return max(
            _difference(value.components[name], component, f"{path}.{name}")
            for name, component in expected.components.items()
        )

    # Field: on the whole axes of the reference, time and angle interpolated
    if isinstance(expected, DataND):
        if not isinstance(value, DataND):
            raise TypeError(
                f"{path}: a DataND in the reference, {type(value).__name__} in the variant"
            )
        names = [axis.name for axis in expected.axes]
        result = expected.get_along(*names)
        axis_data = {name: result[name] for name in names if name in _INTERPOLATED_AXES}
        requests = [
            f"{name}=axis_data" if name in axis_data else name for name in names
        ]
        values = value.get_along(*requests, axis_data=axis_data)[value.symbol]
        return relative_error(values, result[expected.symbol])

    # Mesh solution: not compared element by element
    if isinstance(expected, MeshSolution):
        raise TypeError(
            f"{path}: mesh solutions are not compared (their meshes may differ): compare the quantities computed on"
            " them (losses...)"
        )

    # Numbers and arrays
    if np.shape(value) != np.shape(expected):
        raise ValueError(
            f"{path}: shape {np.shape(value)} in the variant, {np.shape(expected)} in the reference"
        )
    return relative_error(value, expected)


def _is_numeric(value) -> bool:
    """True for a number or an array of numbers."""
    return np.asarray(value).dtype.kind in "biuf"


_INTERPOLATED_AXES = ("time", "angle")
"""Axes of a field of a variant interpolated at the values of the reference (``compare_variants``)"""
