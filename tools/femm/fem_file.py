"""Read and check a FEMM model file (.fem) drawn by pyleecan: what FEMM was given, to troubleshoot a simulation.

The geometry (points, segments, arcs), the boundary condition and group of each line, the materials, the block
labels (material, magnetization direction, circuit, group), the circuits; the periodicity of the geometry and of the
boundary conditions, the lines on a circle and their boundary conditions, a plot. See troubleshooting.md.

    python tools/femm/fem_file.py <file.fem> [--sym 4] [--radius 0.014] [--plot geometry.png]
"""

import argparse
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

TOLERANCE = 1e-6
"""Distance under which two points are the same [m]"""


@dataclass
class Line:
    """Segment or arc of the model: its ends (indices of the points), boundary condition and group."""

    begin: int
    end: int
    boundary: str
    group: int
    angle: float = 0.0
    """Angle of an arc [deg] (0: a segment)"""


@dataclass
class Label:
    """Block label: its point, material, magnetization direction [deg], circuit, group and turns."""

    point: complex
    material: str
    magdir: float
    circuit: str
    group: int
    turns: int


@dataclass
class FemFile:
    """Content of a .fem file."""

    points: np.ndarray
    lines: list[Line]
    labels: list[Label]
    materials: dict[str, dict] = field(default_factory=dict)
    circuits: dict[str, float] = field(default_factory=dict)
    boundaries: list[str] = field(default_factory=list)

    def lines_on_circle(self, radius: float) -> list[Line]:
        """Lines with both ends on the circle of the radius."""
        on_circle = np.abs(np.abs(self.points) - radius) < TOLERANCE
        return [
            line for line in self.lines if on_circle[line.begin] and on_circle[line.end]
        ]

    def periodicity_errors(self, sym: int, is_antiper: bool = False) -> list[str]:
        """Points and lines without their image by the rotation of the periodicity.

        2 pi / sym, pi / sym when antiperiodic: an empty list when the model is periodic.

        Each error: the item, its angle [deg] and radius [mm]; for a line, the image with another boundary
        condition (the groups given: each magnet has its own). The labels are not compared (one label for a region, the windings named after their
        phase): see the summary. Only the items whose image is in the model are checked (the model of a symmetry: the
        ones of its first periods); the nodes of the sliding band on its cut have no image.
        """
        rotation = np.exp(1j * (np.pi if is_antiper else 2 * np.pi) / sym)
        errors = []

        # Find the angles drawn: the whole machine, or the sector of a symmetry
        angles = np.angle(self.points[np.abs(self.points) > TOLERANCE])
        # Largest angle without point: a few degrees on the whole machine, pi or more on a symmetry
        sorted_angles = np.sort(angles)
        gaps = np.diff(np.append(sorted_angles, sorted_angles[0] + 2 * np.pi))
        is_whole = gaps.max() < 0.9 * np.pi

        def is_drawn(point):
            """The point is in the model."""
            if is_whole:
                return True
            angle = np.angle(point)
            return angles.min() - 1e-9 <= angle <= angles.max() + 1e-9

        # Find the image of each point
        images = []
        for index, point in enumerate(self.points):
            distances = np.abs(self.points - point * rotation)
            image = int(np.argmin(distances))
            images.append(image if distances[image] < TOLERANCE else None)
            if images[-1] is None and is_drawn(point * rotation):
                errors.append(f"point {index} {_where(point)}: no image")

        # Compare each line with its image (same ends, same boundary condition and group)
        lines = {(line.begin, line.end): line for line in self.lines}
        lines |= {(line.end, line.begin): line for line in self.lines}
        for line in self.lines:
            begin, end = images[line.begin], images[line.end]
            begin_point, end_point = self.points[line.begin], self.points[line.end]
            middle = (
                _arc(begin_point, end_point, line.angle)[15]
                if line.angle
                else (begin_point + end_point) / 2
            )
            image = (
                lines.get((begin, end))
                if begin is not None and end is not None
                else None
            )
            if image is None:
                if is_drawn(middle * rotation):
                    errors.append(f"line {_where(middle)}: no image")
            elif image.boundary != line.boundary:
                errors.append(
                    f"line {_where(middle)} (boundary {line.boundary!r}, group {line.group}): image with boundary "
                    f"{image.boundary!r}, group {image.group}"
                )

        return errors

    def summary(self) -> str:
        """Counts, materials with their labels, magnets with their magnetization, circuits, boundary conditions."""
        rows = [
            f"{len(self.points)} points, {len(self.lines)} lines, {len(self.labels)} labels",
            f"boundary conditions: {', '.join(self.boundaries) or 'none'}",
        ]

        # List the materials, with their number of labels and properties
        for name, props in self.materials.items():
            count = sum(label.material == name for label in self.labels)
            rows.append(
                f"material {name!r}: {count} labels, mu {props.get('Mu_x')}, H_c {props.get('H_c')}, "
                f"{props.get('BHPoints', '0')} B(H) points"
            )

        # List the magnetized labels and the circuits
        for label in self.labels:
            if float(self.materials.get(label.material, {}).get("H_c", 0)) != 0:
                rows.append(
                    f"magnet {_where(label.point)}: magdir {label.magdir:g} deg"
                )
        rows += [
            f"circuit {name!r}: {current:g} A"
            for name, current in self.circuits.items()
        ]

        # Count the lines by boundary condition
        for name in ["", *self.boundaries]:
            count = sum(line.boundary == name for line in self.lines)
            rows.append(f"{count} lines with boundary {name or 'none'!r}")
        return "\n".join(rows)

    def plot(
        self, save_path: str, center: complex | None = None, width: float | None = None
    ):
        """Plot the lines (segments black, arcs blue, with a boundary condition thicker), zoomed on a point."""
        # Local import: matplotlib only for the plot
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(10, 10))
        for line in self.lines:
            begin, end = self.points[line.begin], self.points[line.end]
            path = (
                _arc(begin, end, line.angle) if line.angle else np.array([begin, end])
            )
            ax.plot(
                path.real,
                path.imag,
                color="b" if line.angle else "k",
                lw=1.5 if line.boundary else 0.4,
            )
        for label in self.labels:
            ax.plot(label.point.real, label.point.imag, "r+", ms=4)
        ax.set_aspect("equal")
        if center is not None and width is not None:
            ax.set_xlim(center.real - width, center.real + width)
            ax.set_ylim(center.imag - width, center.imag + width)
        fig.savefig(save_path, dpi=120)
        plt.close(fig)


def read_fem(path: str | Path) -> FemFile:
    """Read a .fem file (FEMM 4.2 and 5.0 write the same format)."""
    text = Path(path).read_text(encoding="latin-1")

    # Read the properties: boundary conditions, materials, circuits
    boundaries = re.findall(r'<BdryName>\s*=\s*"([^"]*)"', text)
    materials = {}
    for block in re.findall(r"<BeginBlock>(.*?)<EndBlock>", text, re.S):
        props = dict(re.findall(r'<(\w+)>\s*=\s*"?([^"\n]*)"?', block))
        materials[props["BlockName"]] = props
    circuits = {}
    for circuit in re.findall(r"<BeginCircuit>(.*?)<EndCircuit>", text, re.S):
        props = dict(re.findall(r'<(\w+)>\s*=\s*"?([^"\n]*)"?', circuit))
        circuits[props["CircuitName"]] = float(props.get("TotalAmps_re", 0))
    names = list(materials)
    circuit_names = list(circuits)

    # Read the points
    points = np.array(
        [float(row[0]) + 1j * float(row[1]) for row in _section(text, "NumPoints")]
    )

    # Read the segments (begin, end, mesh size, boundary, hidden, group) and arcs (begin, end, angle, max segment,
    # boundary, hidden, group); the boundary is an index from 1 (0: none)
    def boundary(index):
        return boundaries[int(index) - 1] if int(index) > 0 else ""

    lines = [
        Line(int(row[0]), int(row[1]), boundary(row[3]), int(row[5]))
        for row in _section(text, "NumSegments")
    ]
    lines += [
        Line(int(row[0]), int(row[1]), boundary(row[4]), int(row[6]), float(row[2]))
        for row in _section(text, "NumArcSegments")
    ]

    # Read the block labels (x, y, material from 1, mesh size, circuit from 1, magdir, group, turns...)
    labels = [
        Label(
            point=float(row[0]) + 1j * float(row[1]),
            material=names[int(row[2]) - 1] if int(row[2]) > 0 else "<No Mesh>",
            magdir=float(row[5]) if _is_number(row[5]) else float("nan"),
            circuit=circuit_names[int(row[4]) - 1] if int(row[4]) > 0 else "",
            group=int(row[6]),
            turns=int(row[7]),
        )
        for row in _section(text, "NumBlockLabels")
    ]
    return FemFile(points, lines, labels, materials, circuits, boundaries)


def main(argv=None):
    """Print the summary of a .fem file, its periodicity errors, the lines on a circle; plot it."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", help="FEMM model file (.fem)")
    parser.add_argument(
        "--sym", type=int, default=0, help="number of periods to check (0: none)"
    )
    parser.add_argument(
        "--antiper",
        action="store_true",
        help="antiperiodic: check the rotation of pi / sym",
    )
    parser.add_argument(
        "--radius",
        type=float,
        action="append",
        default=[],
        help="radius of a circle [m]",
    )
    parser.add_argument("--plot", help="path of the figure of the geometry")
    args = parser.parse_args(argv)

    fem = read_fem(args.path)
    print(fem.summary())

    # Check the periodicity
    if args.sym:
        errors = fem.periodicity_errors(args.sym, args.antiper)
        print(
            f"periodicity {args.sym}{' (antiperiodic)' if args.antiper else ''}: {len(errors)} errors"
        )
        print("\n".join(errors))

    # List the lines of each circle with their boundary condition
    for radius in args.radius:
        for line in fem.lines_on_circle(radius):
            begin, end = fem.points[line.begin], fem.points[line.end]
            print(
                f"r = {radius * 1e3:g} mm: {np.degrees(np.angle(begin)):.2f} -> {np.degrees(np.angle(end)):.2f} deg, "
                f"boundary {line.boundary or 'none'!r}, group {line.group}"
            )
    if args.plot:
        fem.plot(args.plot)


def _arc(begin: complex, end: complex, angle: float) -> np.ndarray:
    """Points of the arc from begin to end, counterclockwise, of the angle [deg]."""
    angle = np.radians(angle)
    chord = end - begin
    radius = abs(chord) / 2 / np.sin(angle / 2)
    center = (begin + end) / 2 + 1j * chord / abs(chord) * radius * np.cos(angle / 2)
    return center + (begin - center) * np.exp(1j * np.linspace(0, angle, 31))


def _is_number(text: str) -> bool:
    """The text is a number (magdir may be an expression)."""
    try:
        float(text)
    except ValueError:
        return False
    return True


def _section(text: str, name: str) -> list[list[str]]:
    """Rows of a section of the file ([NumPoints] = n, then n rows), split on white space."""
    rows = text.split(f"[{name}]")[1].splitlines()
    number = int(rows[0].split("=")[1])
    return [row.split() for row in rows[1 : number + 1]]


def _where(point: complex) -> str:
    """Angle [deg] and radius [mm] of a point."""
    return f"at {np.degrees(np.angle(point)):.2f} deg, r = {abs(point) * 1e3:.3f} mm"


if __name__ == "__main__":
    main()
