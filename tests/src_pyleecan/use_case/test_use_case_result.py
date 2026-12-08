"""UseCaseResult.

The variants of a use case compared with a reference variant (numbers, fields on the axes of the reference) and plotted;
no FEMM (outputs written by hand, a linear look-up table).
"""

import numpy as np
import pytest

from pyleecan.mesh import MeshSolution
from pyleecan.output import Output
from pyleecan.output.xoutput import XOutput
from pyleecan.scidatatool import DataLinspace, DataTime, VectorField
from pyleecan.use_case import UseCaseResult
from tests.src_pyleecan.use_case.test_use_case import LD, use_case

VARIANTS = ["full", "periodic", "fine", "shifted"]
"""The variants written by hand: the reference, its time periodicity, a finer time axis, a torque 2 % above"""


def torque(number, *, period=1, scale=1.0):
    """Torque 10 + sin(4 pi t) on one second (number time steps), stored on its smallest period."""
    time = DataLinspace(
        name="time",
        unit="s",
        initial=0,
        final=1 / period,
        number=number // period,
        include_endpoint=False,
        symmetries={"period": period} if period > 1 else {},
    )
    values = scale * (10 + np.sin(4 * np.pi * time.get_values(is_smallestperiod=True)))
    return DataTime(name="Torque", unit="N.m", symbol="T", axes=[time], values=values)


def flux(scale=1.0):
    """Air gap flux density on 16 angles, radial and tangential."""
    angle = DataLinspace(
        name="angle",
        unit="rad",
        initial=0,
        final=2 * np.pi,
        number=16,
        include_endpoint=False,
    )
    radial = scale * np.cos(2 * angle.get_values())
    components = {
        name: DataTime(
            name="B", unit="T", symbol=f"B_{name}", axes=[angle], values=values
        )
        for name, values in (("radial", radial), ("tangential", 0.1 * radial))
    }
    return VectorField(name="Flux", symbol="B", components=components)


@pytest.fixture
def result():
    """Result of four variants written by hand."""
    outputs = []
    for number, period, scale in ((8, 1, 1.0), (8, 2, 1.0), (16, 1, 1.0), (8, 1, 1.02)):
        output = Output()
        output.mag.Tem = torque(number, period=period, scale=scale)
        output.mag.Tem_av = 10 * scale
        output.mag.B = flux(scale)
        output.mag.meshsolution = MeshSolution()
        outputs.append(output)
    return UseCaseResult(
        name="hand", variants=VARIANTS, output=XOutput(output_list=outputs)
    )


def test_compare_variants(result):
    """Numbers and fields of each variant against the reference.

    The time periodicity rebuilt, a finer time axis interpolated at the times of the reference, the largest difference
    of the components of a vector field.
    """
    errors = result.compare_variants(["mag.Tem_av", "mag.Tem", "mag.B"])
    assert errors["mag.Tem_av"] == pytest.approx(
        {"periodic": 0, "fine": 0, "shifted": 0.02}, abs=1e-12
    )
    assert errors["mag.Tem"] == pytest.approx(
        {"periodic": 0, "fine": 0, "shifted": 0.02}, abs=1e-9
    )
    assert errors["mag.B"]["shifted"] == pytest.approx(0.02)
    # Another reference variant
    errors = result.compare_variants(["mag.Tem_av"], reference="shifted")
    assert errors["mag.Tem_av"]["full"] == pytest.approx(0.02 / 1.02)


def test_check_variants(result):
    """Within the tolerances, or an error naming the quantities and variants out of them."""
    result.check_variants({"mag.Tem_av": 0.03, "mag.Tem": 0.03})
    with pytest.raises(
        AssertionError,
        match="hand \\(full\\), variants against full: mag.Tem of shifted: relative error 0.02 \\(rtol 0.01\\)$",
    ):
        result.check_variants({"mag.Tem_av": 0.03, "mag.Tem": 0.01})


def test_errors(result):
    """A variant unknown, a mesh solution, no variants."""
    with pytest.raises(ValueError, match="no variant 'coarse', the variants: full"):
        result.compare_variants(["mag.Tem_av"], reference="coarse")
    with pytest.raises(ValueError, match="no variant 'coarse'"):
        result.get_output("coarse")
    with pytest.raises(TypeError, match="mesh solutions are not compared"):
        result.compare_variants(["mag.meshsolution"])
    with pytest.raises(ValueError, match="no variants to compare"):
        UseCaseResult(name="single", output=Output()).compare_variants(["mag.Tem_av"])


def test_get_output(result):
    """The output of a variant, or the one of the use case."""
    assert result.get_output("fine").mag.Tem.axes[0].number == 16
    assert result.get_output() is result.output


def test_plot_variants(result, tmp_path):
    """A field overlaid, a number by variant (bar chart), saved."""
    result.plot_variants("mag.Tem", "time", save_path=str(tmp_path / "Tem.png"))
    result.plot_variants(
        "mag.B", "angle", component_list=["radial"], save_path=str(tmp_path / "B.png")
    )
    result.plot_variants("mag.Tem_av", save_path=str(tmp_path / "Tem_av.png"))
    assert {path.name for path in tmp_path.iterdir()} == {
        "Tem.png",
        "B.png",
        "Tem_av.png",
    }


def test_use_case_variants():
    """The variants of a use case (a linear look-up table): the flux linkage of each against the reference."""
    case = use_case(
        axes={"current": {"Id = -50 A": {}, "Id = 0": {"input": {"OP": {"Id_ref": 0}}}}}
    )
    result = case()
    errors = result.compare_variants(["elec.eec.Phid"])
    expected = 50 * LD / result.get_output("Id = -50 A").elec.eec.Phid
    assert errors["elec.eec.Phid"]["Id = 0"] == pytest.approx(expected)
