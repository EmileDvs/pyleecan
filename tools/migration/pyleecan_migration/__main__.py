"""Command line of the migration tool.

pyleecan-migrate my_scripts/            # what would change, nothing is written
pyleecan-migrate my_scripts/ --write    # converts the files
pyleecan-migrate classes MySlot.csv --methods Methods/ --output my_package/
                                        # classes (CSV files) -> pydantic classes
pyleecan-migrate my_scripts/ --classes MySlot.csv --package my_package
                                        # scripts using these classes
pyleecan-migrate files my_results/      # .h5 files -> .json
pyleecan-migrate marimo my_notebooks/   # Jupyter notebooks -> marimo notebooks of v2 (needs marimo)
pyleecan-migrate --guide                # guide for the rest (people, AI agents)
pyleecan-migrate --lookup pyleecan.Functions.load
"""

import argparse
import difflib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from pyleecan_migration import files
from pyleecan_migration.classes import ClassConverter, convert_classes
from pyleecan_migration.convert import MigrationMap, convert_file
from pyleecan_migration.to_marimo import convert_to_marimo

GUIDE = Path(__file__).with_name("GUIDE.md")
SKIPPED = {".git", ".venv", "venv", "__pycache__", ".ipynb_checkpoints", "node_modules"}


def find_files(paths):
    """Python files and notebooks of files and folders."""
    for path in map(Path, paths):
        if path.is_file():
            yield path
            continue
        for file in sorted(path.rglob("*")):
            if file.suffix in (".py", ".ipynb") and not SKIPPED & set(file.parts):
                yield file


def lookup(migration_map, module):
    """Print what becomes of a v1 module, name or class."""
    found = {
        key: value
        for key, value in migration_map.imports.items()
        if key == module or key.startswith(module + ".")
    }
    if module in migration_map.modules:
        found[module] = {"module": migration_map.modules[module]}
    parent, _, name = module.rpartition(".")
    if not found and name in migration_map.imports.get(parent, {}):
        found = {parent: {name: migration_map.imports[parent][name]}}
    if not found and module in migration_map.classes:
        found = {
            module: {
                **migration_map.classes[module],
                "methods": migration_map.methods.get(module, {}),
            }
        }
    print(
        json.dumps(found, indent=1) if found else f"{module}: not in the migration map"
    )
    return 0 if found else 1


def classes(argv):
    """Convert the classes of a user (CSV files and methods)."""
    parser = argparse.ArgumentParser(
        prog="pyleecan-migrate classes",
        description="Convert classes of pyleecan v1 (CSV files and methods) to v2.",
    )
    parser.add_argument("csv", nargs="+", help="CSV files or folders of CSV files")
    parser.add_argument(
        "--methods", nargs="*", default=[], help="folders of the methods (Methods)"
    )
    parser.add_argument("--output", help="folder of the package to write")
    parser.add_argument("--package", help="import name (default: the output folder)")
    parser.add_argument(
        "--prefix", default="My", help="of the subclasses of the modified classes (My)"
    )
    parser.add_argument("--report", help="write what is left to do in a JSON file")
    args = parser.parse_args(argv)
    files, converter = convert_classes(
        args.csv, args.methods, args.output, args.package, args.prefix
    )
    for name, report in converter.reports.items():
        if name in converter.unchanged:
            continue
        print(f"{name} -> {converter.names[name]}: {len(report.todo)} to check")
        for item in report.todo:
            print(f"  [{item['kind']}] {item['message']}")
    if converter.unchanged:
        print(f"{len(converter.unchanged)} classes as in pyleecan v1: not written")
    print(f"{len(files)} files{'' if args.output else ' (not written: --output)'}")
    if args.report:
        data = [{"class": n, "todo": r.todo} for n, r in converter.reports.items()]
        Path(args.report).write_text(
            json.dumps(data, indent=1) + "\n", encoding="utf-8"
        )
    return 0


def convert_files(argv):
    """Convert the .h5 files of a user."""
    parser = argparse.ArgumentParser(
        prog="pyleecan-migrate files",
        description="Convert .h5 files of pyleecan v1 to .json (needs h5py).",
    )
    parser.add_argument("paths", nargs="+", help=".h5 files, or folders")
    args = parser.parse_args(argv)
    failed = 0
    for path in map(Path, args.paths):
        for file in sorted(path.rglob("*.h5")) if path.is_dir() else [path]:
            try:
                print(f"{file} -> {files.convert_file(file)}")
            except ImportError:
                print("h5py is needed: uvx --with h5py ...")
                return 2
            except (OSError, ValueError) as error:
                failed += 1
                print(f"{file}: not converted, {error}")
    return 1 if failed else 0


def convert_marimo(argv):
    """Convert Jupyter notebooks of a user to marimo notebooks of v2."""
    parser = argparse.ArgumentParser(
        prog="pyleecan-migrate marimo",
        description="Convert Jupyter notebooks (.ipynb) using pyleecan v1 to marimo notebooks (.py) of v2"
        " (needs marimo), and report what is left to do.",
    )
    parser.add_argument("paths", nargs="+", help=".ipynb files, or folders")
    parser.add_argument(
        "--output",
        help="folder of the marimo notebooks (default: next to each notebook)",
    )
    args = parser.parse_args(argv)
    notebooks = [
        file
        for path in map(Path, args.paths)
        for file in (sorted(path.rglob("*.ipynb")) if path.is_dir() else [path])
        if not SKIPPED & set(file.parts)
    ]
    failed = 0
    for notebook in notebooks:
        output = None
        if args.output:
            output = Path(args.output) / notebook.with_suffix(".py").name
        try:
            written, report = convert_to_marimo(notebook, output)
        except RuntimeError as error:  # marimo missing
            print(error)
            return 2
        except (subprocess.CalledProcessError, SyntaxError, ValueError) as error:
            failed += 1
            print(f"{notebook}: not converted, {error}")
            continue
        print(
            f"{notebook} -> {written}: {report.changes} changes, {len(report.todo)} to check"
        )
        for item in report.todo:
            where = "marimo line" if item["kind"] == "marimo" else "line"
            print(f"  {where} {item['line']} [{item['kind']}] {item['message']}")
    return 1 if failed else 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["classes"]:
        return classes(argv[1:])
    if argv[:1] == ["files"]:
        return convert_files(argv[1:])
    if argv[:1] == ["marimo"]:
        return convert_marimo(argv[1:])
    parser = argparse.ArgumentParser(
        prog="pyleecan-migrate", description="Convert code using pyleecan v1 to v2."
    )
    parser.add_argument("paths", nargs="*", help="files or folders (.py, .ipynb)")
    parser.add_argument(
        "--write", action="store_true", help="write the converted files"
    )
    parser.add_argument("--diff", action="store_true", help="print the changes")
    parser.add_argument("--report", help="write what is left to do in a JSON file")
    parser.add_argument(
        "--guide", action="store_true", help="print the migration guide"
    )
    parser.add_argument("--lookup", help="what becomes of a v1 module, name or class")
    parser.add_argument(
        "--classes",
        nargs="+",
        default=[],
        help="CSV files of your classes, converted with --package: their imports too",
    )
    parser.add_argument(
        "--methods", nargs="*", default=[], help="folders of their methods (Methods)"
    )
    parser.add_argument("--package", help="import name of your converted classes")
    parser.add_argument(
        "--prefix", default="My", help="as given to pyleecan-migrate classes (My)"
    )
    args = parser.parse_args(argv)
    if args.guide:
        print(GUIDE.read_text(encoding="utf-8"))
        return 0
    if args.classes and not args.package:
        parser.error("--classes needs --package (the one of pyleecan-migrate classes)")
    migration_map = MigrationMap()
    if args.classes:  # The converter adds the user classes to the map
        migration_map = ClassConverter(
            args.classes, args.methods, args.package, args.prefix, migration_map
        ).map
    if args.lookup:
        return lookup(migration_map, args.lookup)
    if not args.paths:
        parser.print_help()
        return 2
    reports, failed = [], 0
    for path in find_files(args.paths):
        try:
            before = path.read_bytes().decode("utf-8-sig")
            converted, report = convert_file(path, migration_map, write=args.write)
        except (SyntaxError, UnicodeDecodeError, ValueError) as error:
            failed += 1
            print(f"{path}: not converted, {error}")
            continue
        if args.diff and report.changes:
            for line in difflib.unified_diff(  # Lines without their ends (\r\n too)
                before.splitlines(),
                converted.splitlines(),
                str(path),
                f"{path} (v2)",
                lineterm="",
            ):
                print(line)
        if report.changes or report.todo:
            reports.append(report)
    for report in reports:
        print(f"{report.path}: {report.changes} changes, {len(report.todo)} to check")
        for item in report.todo:
            print(f"  line {item['line']} [{item['kind']}] {item['message']}")
    kinds = Counter(item["kind"] for report in reports for item in report.todo)
    print(
        f"\n{len(reports)} files, {sum(r.changes for r in reports)} changes"
        f"{'' if args.write else ' (not written: --write)'}, to check: {dict(kinds)}"
    )
    if args.report:
        data = [{"path": r.path, "changes": r.changes, "todo": r.todo} for r in reports]
        Path(args.report).write_text(
            json.dumps(data, indent=1) + "\n", encoding="utf-8"
        )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
