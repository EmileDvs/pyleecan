from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import Field

from pyleecan._core.pyleecan_model import PyleecanModel
from pyleecan.optimization.opti_problem import OptiProblem
from pyleecan.output.xoutput import XOutput

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap


class OptiSolver(PyleecanModel):
    """Optimization solver class.

    Attributes
    ----------
    problem : OptiProblem, default OptiProblem()
        Problem to solve
    xoutput : XOutput, default XOutput()
        Optimization results containing every output
    logger_name : str, default "Pyleecan.OptiSolver"
        Name of the logger to use
    is_keep_all_output : bool, default False
        Boolean to keep every output
    """

    problem: OptiProblem = Field(default_factory=lambda: OptiProblem())
    xoutput: XOutput = Field(default_factory=lambda: XOutput())
    logger_name: str = "Pyleecan.OptiSolver"
    is_keep_all_output: bool = False

    def check_optimization_input(self) -> None:
        """Check the problem before solving it (in the daughter classes)."""
        raise NotImplementedError(f"{type(self).__name__} has no check of its problem")

    def plot_pareto(
        self,
        x_symbol: str,
        y_symbol: str,
        c_symbol: str | None = None,
        cmap: str | Colormap | None = None,
        ax: Axes | None = None,
        title: str | None = None,
        grid: bool = False,
        is_show_fig: bool = True,
        save_path: str | None = None,
    ) -> Axes | None:
        """Plot the pareto front for 2 objective functions (in the daughter classes)."""
        raise NotImplementedError(f"{type(self).__name__} does not plot a pareto front")

    def solve(self, xoutput: XOutput | None = None) -> XOutput:
        """Solve the optimization problem (in the daughter classes).

        Parameters
        ----------
        xoutput : XOutput, optional
            Output of the optimization (a new one when None)

        Returns
        -------
        xoutput : XOutput
            Results of the optimization
        """
        raise NotImplementedError(f"{type(self).__name__} cannot solve a problem")
