from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

import numpy as np
from pydantic import Field

from pyleecan._core.config.plot_value import PlotValue
from pyleecan._core.errors import PlotError, XOutputError
from pyleecan._core.lazy_modules import mpl_colors, plt
from pyleecan._core.memory import size_of
from pyleecan.optimization.opti_objective import OptiObjective
from pyleecan.output.output import Output
from pyleecan.scidatatool.plot.figure import init_fig, show_fig
from pyleecan.scidatatool.plot.plot_2d import plot_2D
from pyleecan.simulation.data_keeper import DataKeeper
from pyleecan.simulation.param_explorer import ParamExplorer
from pyleecan.simulation.simulation import Simulation

if TYPE_CHECKING:
    from collections.abc import ItemsView, KeysView

    from matplotlib.axes import Axes
    from matplotlib.colors import Colormap
    from matplotlib.figure import Figure

    from pyleecan.optimization.opti_solver import OptiSolver


class XOutput(Output):
    """XOutput object: gather all the outputs of all the modules for multiple simulations.

    Attributes
    ----------
    paramexplorer_list : [ParamExplorer], default []
        List containing ParamExplorer
    output_list : [Output], default []
        List containing Output (or Xoutput) for each simulation
    xoutput_dict : {DataKeeper}, default {}
        Dictionary containing DataKeeper
    nb_simu : int, default 0, minimum 0
        Number of simulations excluding reference simulation
    xoutput_ref : Output or None, default None
        Xoutput (or Output) of the reference simulation (only if is_keep_all_output is True and not included in output_list)
    xoutput_ref_index : int or None, default None
        Index of the Xoutput (or Output) of the reference simulation in the output_list (only if is_keep_all_output is True)
    """

    COLORS: ClassVar = PlotValue("COLOR_DICT", "COLOR_LIST")
    """Colors of the curves of the plots"""
    COLORMAP: ClassVar = PlotValue("COLOR_DICT", "COLOR_MAP")
    """Colormap of the plots"""
    FONT_NAME: ClassVar = PlotValue("FONT_NAME")
    """Font of the plots"""
    FONT_SIZE_TITLE: ClassVar = PlotValue("FONT_SIZE_TITLE")
    """Font size of the titles"""
    FONT_SIZE_LABEL: ClassVar = PlotValue("FONT_SIZE_LABEL")
    """Font size of the axis labels"""
    FONT_SIZE_LEGEND: ClassVar = PlotValue("FONT_SIZE_LEGEND")
    """Font size of the legends"""

    paramexplorer_list: list[ParamExplorer] = Field(default_factory=list)
    output_list: list[Output | None] = Field(default_factory=list)
    xoutput_dict: dict[str, DataKeeper] = Field(default_factory=dict)
    nb_simu: int = Field(default=0, ge=0)
    xoutput_ref: Output | None = None
    xoutput_ref_index: int | None = None

    def __delitem__(self, key):
        """Called to implement deletion of self[key]."""
        return self.xoutput_dict.__delitem__(key)

    def __getitem__(self, idx):
        """Method to behave like a list or a dict and iterate in the object."""
        if isinstance(idx, int) or isinstance(idx, slice):
            return self.output_list.__getitem__(idx)
        else:
            return self.xoutput_dict.__getitem__(idx)

    def __iter__(self):
        """Method to behave like a list and iterate in the object."""
        return iter(self.output_list)

    def __len__(self) -> int:
        """Method to behave like a list and iterate in the object."""
        if self.nb_simu is not None:
            return self.nb_simu
        else:
            return len(self.output_list)

    def __reversed__(self):
        """Built-in to implement reverse iteration."""
        return reversed(self.output_list)

    def __setitem__(self, key, value):
        """Called to implement assignment to self[key]."""
        if isinstance(key, int) or isinstance(key, slice):
            return self.output_list.__setitem__(key, value)
        else:
            return self.xoutput_dict.__setitem__(key, value)

    def append(self, elem: Output) -> None:
        """Method to behave like a list and access quickly to output_list."""
        return self.output_list.append(elem)

    def count(self, x: Output) -> int:
        """
        Return the number of times x appears in the list.
        """

        return self.output_list.count(x)

    def get_output(self, index: int) -> Output:
        """Output of a simulation of the list (kept with is_keep_all_output).

        Parameters
        ----------
        index : int
            Index of the simulation

        Returns
        -------
        output : Output
            Its output
        """
        output = self.output_list[index]
        if output is None:
            raise ValueError(
                f"The simulation {index} failed (stop_if_error=False): it has no output"
            )
        return output

    def get_param_simu(self, idx: int) -> list:
        """
        Return the list of parameter values for a specific simulation.
        """
        # Create a list to store values
        param_value = []
        for pe in self.paramexplorer_list:
            param_value.append(getattr(pe, "value")[idx])

        return param_value

    def get_paramexplorer(self, symbol: str) -> ParamExplorer:
        """Get the ParamExplorer with symbol.

        Parameters
        ----------
        symbol: str
            ParamExplorer symbol

        Returns
        -------
        paramexplorer : ParamExplorer
            ParamExplorer of the symbol
        """
        for paramexplorer in self.paramexplorer_list:
            if paramexplorer.symbol == symbol:
                return paramexplorer

        raise XOutputError(f"Unknown symbol {symbol}")

    def get_pareto_index(self) -> list:
        """Return index of individuals in the pareto.

        Returns
        -------
        idx_non_dom: list
            list of index of non dominated individuals
        """

        # Gather the fitness of the valid individuals (objectives in columns)
        data = [
            val.result
            for _, val in self.xoutput_dict.items()
            if isinstance(val, OptiObjective)
        ]
        fitness = np.array(data, dtype=float).T
        # Valid individuals (all of them without the keeper "is_valid": Bayesian optimization)
        if "is_valid" in self.keys():
            valid = np.flatnonzero(np.array(self["is_valid"].result, dtype=bool))
        else:
            valid = np.arange(fitness.shape[0])

        # Keep the individuals dominated by no other valid one (indices in the output)
        idx_non_dom = []
        for i in valid:
            is_dominated = any(
                np.all(fitness[j] <= fitness[i]) and np.any(fitness[j] < fitness[i])
                for j in valid
            )
            if not is_dominated:
                idx_non_dom.append(int(i))
        return idx_non_dom

    def get_simu(self, index: int) -> Simulation:
        """
        Generate a simulation according to index.

        Parameters
        ----------
        index: int
            simulation index

        Returns
        -------
        simu : Simulation
            simulation generated
        """

        # Get reference simulation
        ref_simu = self.simu

        # Construct the simulation
        simu = ref_simu.model_copy(deep=True)
        simu.var_simu = None

        # Run setters
        for paramexplorer in self.paramexplorer_list:
            setter = paramexplorer.setter
            if setter is None:
                raise ValueError(
                    f"The parameter {paramexplorer.symbol!r} has no setter"
                )
            setter(simu, getattr(paramexplorer, "value")[index])

        return simu

    def get_symbol_list(self) -> list[str]:
        """
        Return the list of the symbol of the DataKeeper and ParamExplorer.
        """
        symbol_list = list(self.keys())  # DataKeeper or OptiObjective
        symbol_list.extend([pe.symbol for pe in self.paramexplorer_list])

        return symbol_list

    def get_xoutput_ref(self) -> Output | None:
        """Return the reference XOutput (or Output) either from xoutput_ref or output_list.

        Returns
        -------
        xoutput_ref: XOutput
            reference XOutput (or Output) (if defined)
        """

        if self.xoutput_ref_index is not None:
            return self.output_list[self.xoutput_ref_index]
        else:
            return self.xoutput_ref

    def insert(self, i: int, x: Output) -> None:
        """
        Insert an item at a given position.

        The first argument is the index of the element before which to insert, so a.insert(0, x) inserts at the front of
        the list, and a.insert(len(a), x) is equivalent to a.append(x).
        """
        return self.output_list.insert(i, x)

    def items(self) -> ItemsView[str, DataKeeper]:
        """Returns self.xoutput_dict.items to behave like a dict."""

        return self.xoutput_dict.items()

    def keys(self) -> KeysView[str] | list:
        """Return xoutput_dict keys to behave like a dict."""
        if self.xoutput_dict is None:
            return []
        else:
            return self.xoutput_dict.keys()

    def plot_compare(
        self,
        xout_list: list[XOutput],
        x_symbol: str,
        y_symbol: str,
        plot_type: str = "curve",
        idx: slice | None = None,
        fig: Figure | None = None,
        ax: Axes | None = None,
        title: str | None = None,
        is_show_fig: bool = True,
        save_path: str | None = None,
        win_title: str | None = None,
        is_return_name: bool = False,
        xlabel: str | None = None,
        ylabel: str | None = None,
        legends: list[str] | None = None,
    ) -> tuple[Figure, Axes]:
        """2D plot of a DataKeeper / OptiObjective / ParamExplorer against another one, for several XOutputs.

        One curve per XOutput: this one, then the ones of ``xout_list`` (the multi-simulations of several machines,
        on the same operating points...).

        Parameters
        ----------
        xout_list : [XOutput]
            XOutputs compared with this one
        x_symbol : str
            ParamExplorer or DataKeeper symbol of the x axis
        y_symbol : str
            ParamExplorer or DataKeeper symbol of the y axis
        plot_type : str
            "curve" or "point"
        idx : slice
            To plot only some data (the same in every XOutput)
        fig : Matplotlib.figure.Figure
            existing figure to use if None create a new one
        ax : Matplotlib.axes.Axes object
            ax on which to plot the data
        title : str
            Figure or subfigure title according to ax
        is_show_fig : bool
            True to show figure after plot
        save_path : str
            full path of the png file where the figure is saved if save_path is not None
        win_title : str
            Title of the plot window
        is_return_name : bool
            True to label the axes with the names of the data instead of their symbols
        xlabel : str
            label of the x axis (None: the one of the data)
        ylabel : str
            label of the y axis (None: the one of the data)
        legends : [str]
            legend of each XOutput (None: the names of their simulations)

        Returns
        -------
        fig : Matplotlib.figure.Figure
            Figure containing the plot
        ax : Matplotlib.axes.Axes object
            Axis containing the plot

        Raises
        ------
        PlotError
        """
        if idx is None:
            idx = slice(None)
        if plot_type not in ["point", "curve"]:
            raise PlotError(f"Unknown plot_type {plot_type}.")

        # Get the values of each XOutput, and the labels of this one
        xoutputs = [self, *xout_list]
        x_values, x_label = self._get_symbol_data_(x_symbol, idx, is_return_name)
        y_values, y_label = self._get_symbol_data_(y_symbol, idx, is_return_name)
        Xdatas = [x_values] + [
            xout._get_symbol_data_(x_symbol, idx)[0] for xout in xout_list
        ]
        Ydatas = [y_values] + [
            xout._get_symbol_data_(y_symbol, idx)[0] for xout in xout_list
        ]

        # Name each curve (the simulation of each XOutput by default), in a color of its own
        if legends is None:
            legends = [
                xout.simu.name if xout.simu is not None else "" for xout in xoutputs
            ]
        elif len(legends) != len(xoutputs):
            raise PlotError(f"{len(legends)} legends for {len(xoutputs)} XOutputs")
        color_list = [self.COLORS[ii % len(self.COLORS)] for ii in range(len(xoutputs))]

        (fig, ax, _, _) = init_fig(fig=fig, ax=ax, shape="rectangle")
        plot_2D(
            Xdatas=Xdatas,
            Ydatas=Ydatas,
            xlabel=xlabel or x_label,
            ylabel=ylabel or y_label,
            color_list=color_list,
            legend_list=legends,
            title=title or "",
            type_plot=plot_type,
            save_path=save_path,
            is_show_fig=is_show_fig,
            win_title=win_title,
            fig=fig,
            ax=ax,
            font_name=self.FONT_NAME,
            font_size_title=self.FONT_SIZE_TITLE,
            font_size_label=self.FONT_SIZE_LABEL,
            font_size_legend=self.FONT_SIZE_LEGEND,
        )
        return fig, ax

    def plot_generation(
        self, x_symbol: str, y_symbol: str, ax: Axes | None = None
    ) -> Axes | None:
        """Plot every fitness values according to the two fitness.

        Parameters
        ----------
        x_symbol : str
            symbol of the ParamExplorer, the OptiObjective or the DataKeeper
        y_symbol : str
            symbol of the ParamExplorer, the OptiObjective or the DataKeeper
        ax : Axes, optional
            Axes on which to plot (None for the ones of the figure)

        Returns
        -------
        ax : Axes
            Axes of the plot
        """

        # TODO define the colormap according to Pyleecan graphical chart
        # Colormap definition
        cm = mpl_colors.LinearSegmentedColormap.from_list(
            "colormap",
            [(35 / 255, 89 / 255, 133 / 255), (250 / 255, 202 / 255, 56 / 255)],
            N=max(self["ngen"].result) + 1,
        )

        # Get fitness and ngen
        is_valid = np.array(self["is_valid"].result)
        ngen = np.array(self["ngen"].result)

        # Keep only valid values
        indx = np.where(is_valid)[0]

        ngen = ngen[indx]

        # get data and labels
        x_values, x_label = self._get_symbol_data_(x_symbol, indx)
        y_values, y_label = self._get_symbol_data_(y_symbol, indx)

        if ax is None:
            fig, ax = plt.subplots()

            # Plot fitness values
            scatter = ax.scatter(x_values, y_values, s=8, c=ngen, cmap=cm)

            # Add legend
            legend1 = ax.legend(
                *scatter.legend_elements(), loc="upper right", title="Generation"
            )
            ax.add_artist(legend1)

            # Extend xlim to give some space to the legend
            left, right = ax.get_xlim()
            ax.set_xlim(left, right + 0.2 * abs(right - left))

            ax.set_xlabel(x_label)
            ax.set_ylabel(y_label)
            ax.set_title("Fitness values for each individual")
            show_fig(fig)

        else:
            # Plot fitness values
            scatter = ax.scatter(x_values, y_values, s=8, c=ngen, cmap=cm)

            # Add legend
            legend1 = ax.legend(
                *scatter.legend_elements(), loc="upper right", title="Generation"
            )
            ax.add_artist(legend1)

            # Extend xlim to give some space to the legend
            left, right = ax.get_xlim()
            ax.set_xlim(left, right + 0.2 * abs(right - left))

            ax.set_xlabel(x_label)
            ax.set_ylabel(y_label)
            ax.set_title("Fitness values for each individual")

            return ax

    def plot_multi(
        self,
        x_symbol: str,
        y_symbol: str,
        c_symbol: str | None = None,
        cmap: str | Colormap | None = None,
        plot_type: str = "point",
        idx: slice | None = None,
        fig: Figure | None = None,
        ax: Axes | None = None,
        title: str | None = None,
        is_show_fig: bool = True,
        save_path: str | None = None,
        win_title: str | None = None,
    ) -> tuple[Figure, Axes]:
        """2D plot of a DataKeeper / OptiObjective / ParamExplorer against another one.

        Parameters
        ----------
        x_symbol: str
            ParamExplorer or DataKeeper symbol
        y_symbol: str
            ParamExplorer or DataKeeper symbol
        c_symbol: str
            optional symbol to set the plot colors
        cmap: colormap
            optional colormap
        plot_type: str
            scatter or plot to chose plot type
        idx: slice
            To plot only some data
        fig : Matplotlib.figure.Figure
            existing figure to use if None create a new one
        ax : Matplotlib.axes.Axes object
            ax on which to plot the data
        title: str
            Figure or subfigure title according to ax
        is_show_fig : bool
            True to show figure after plot
        save_path : str
            full path of the png file where the figure is saved if save_path is not None
        win_title : str
            Title of the plot window

        Returns
        -------
        fig : Matplotlib.figure.Figure
            Figure containing the plot
        ax : Matplotlib.axes.Axes object
            Axis containing the plot

        Raises
        ------
        PlotError
        """

        if idx is None:
            idx = slice(None)

        if plot_type not in ["point", "curve"]:
            raise PlotError(f"Unknown plot_type {plot_type}.")

        # get data and labels
        x_values, x_label = self._get_symbol_data_(x_symbol, idx)
        y_values, y_label = self._get_symbol_data_(y_symbol, idx)

        if c_symbol is None:
            colors = self.COLORS[0]
        else:
            # get the color data
            c_values, _ = self._get_symbol_data_(c_symbol, idx)
            colors = c_values[:, np.newaxis]

        # add legend
        if c_symbol is not None:
            legends = [c_symbol]
        else:
            legends = []

        if cmap is None:
            cmap = self.COLORMAP

        (fig, ax, _, _) = init_fig(fig=fig, ax=ax, shape="rectangle")

        # call plot_2D function
        plot_2D(
            Xdatas=[x_values],
            Ydatas=[y_values],
            xlabel=x_label,
            ylabel=y_label,
            color_list=[colors],
            legend_list=legends,
            title=title or "",
            type_plot=plot_type,
            save_path=save_path,
            is_show_fig=is_show_fig,
            win_title=win_title,
            fig=fig,
            ax=ax,
            font_name=self.FONT_NAME,
            font_size_title=self.FONT_SIZE_TITLE,
            font_size_label=self.FONT_SIZE_LABEL,
            font_size_legend=self.FONT_SIZE_LEGEND,
        )
        return fig, ax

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
        *,
        solver: OptiSolver,
    ) -> Axes | None:
        """Plot the pareto front for 2 objective functions (computed by the solver).

        Parameters
        ----------
        x_symbol : str
            symbol of the first objective function
        y_symbol: str
            symbol of the second objective function
        c_symbol: str
            optional symbol to set the plot colors
        cmap: colormap
            optional colormap
        ax : Axes, optional
            Axes on which to plot (None for the ones of the figure)
        title : str, optional
            Title of the plot
        grid : bool
            True to show the grid
        is_show_fig : bool
            True to show figure after plot
        save_path : str
            full path of the png file where the figure is saved if save_path is not None
        solver : OptiSolver
            Solver which gave the XOutput

        Returns
        -------
        ax : Axes
            Axes of the plot
        """

        # This XOutput, not the one of the solver (VarOpti: the result is another object)
        return solver.model_copy(update={"xoutput": self}).plot_pareto(
            x_symbol,
            y_symbol,
            c_symbol,
            cmap,
            ax,
            title,
            grid,
            is_show_fig,
            save_path,
        )

    def pop(self, i: int) -> Output | None:
        """
        Remove the item at the given position in the list, and return it.

        If no index is specified, a.pop() removes and returns the last item in the list.
        """
        return self.output_list.pop(i)

    def print_memory(
        self, tab_level: int = 0, detail_level: int = 1, is_print: bool = True
    ) -> str | None:
        """Print an estimation of the memory usage for each property of the object.

        Parameters
        ----------
        tab_level : int
            Number of tab ("    ") to add before each line
        detail_level : int
            Select how many data to display (0: only object size, 1: object + properties, 2:object + detailed properties)
        is_print: bool
            True print, else return str

        Returns
        -------
        mem_str: str
            if is_print == False, return the string that describe the memory usage of the object
        """

        tab = ""
        for _ in range(tab_level):
            tab += "    "

        mem_str = tab + "Total XOutput size: " + str(size_of(self)) + " o\n"
        if detail_level == 0:
            print(mem_str)  # noqa: T201 (asked by is_print)
            return

        mem_str += tab + "Reference simulation:\n"
        mem_str += str(
            super().print_memory(
                tab_level=tab_level + 1, detail_level=detail_level, is_print=False
            )
        )

        mem_str += "\nXOutput Data:\n"
        # Paramexplorer_list
        S1 = 0
        if self.paramexplorer_list is not None:
            for obj in self.paramexplorer_list:
                S1 += size_of(obj)
        mem_str += tab + "    paramexplorer_list: " + str(S1) + " o\n"
        # output_list
        S2 = 0
        out_list_str = ""
        if self.output_list is not None:
            for ii, obj in enumerate(self.output_list):
                S = size_of(obj)
                S2 += S
                out_list_str += (
                    tab + "        output_list[" + str(ii) + "]: " + str(S) + " o\n"
                )
                if detail_level > 2 and obj is not None:  # None: failed simulation
                    out_list_str += str(
                        obj.print_memory(
                            tab_level=3, detail_level=detail_level - 2, is_print=False
                        )
                    )
        mem_str += tab + "    output_list: " + str(S2) + " o\n"
        mem_str += out_list_str
        # xoutput_dict
        S3 = 0
        if self.xoutput_dict is not None:
            for key, value in self.xoutput_dict.items():
                S3 += size_of(key) + size_of(value)
        mem_str += tab + "    xoutput_dict: " + str(S3) + " o\n"
        mem_str += tab + "    nb_simu: " + str(size_of(self.nb_simu)) + " o\n"

        if is_print:
            print(mem_str)  # noqa: T201 (asked by is_print)
        else:
            return mem_str

    def remove(self, x: Output) -> None:
        """
        Remove the first item from the list whose value is equal to x.

        It raises a ValueError if there is no such item.
        """
        return self.output_list.remove(x)

    def _get_symbol_data_(self, symbol, index, is_return_name=False):
        """Values and axis label of a DataKeeper, OptiObjective or ParamExplorer by symbol (the name for the label)."""
        if symbol in self.keys():
            data = self[symbol]
            values = np.array(data.result)[index]
        elif symbol in [pe.symbol for pe in self.paramexplorer_list]:
            data = self.get_paramexplorer(symbol)
            values = np.array(getattr(data, "value"))[index]  # ParamExplorerSet (sweep)
        else:
            symbols = list(self.keys()) + [pe.symbol for pe in self.paramexplorer_list]
            raise PlotError(
                f"XOutput: no data of symbol {symbol!r}, the symbols are {symbols}"
            )
        label = data.name if is_return_name else symbol
        if data.unit not in ["", None]:
            label += f" [{data.unit}]"
        return (values, label)
