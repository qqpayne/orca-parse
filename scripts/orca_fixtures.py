#!/usr/bin/env python3
"""Package the ORCA fixture inputs and regenerate their reference artifacts."""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile


SCRIPT = Path(__file__).resolve()
FIXTURES = SCRIPT.parent.parent / "tests" / "fixtures" / "orca"
BUNDLED_INPUTS = SCRIPT.parent / "inputs"
PRODUCT = "product.xyz"
IRC_BRANCHES = ("F", "B", "D")
LOG_FIELDS = (
    (re.compile(rb"^(\s*\*\s+Host name:[ \t]*)[^\r\n]*"), b"fixture-host"),
    (re.compile(rb"^(\s*\*\s+Working dir\.:[ \t]*)[^\r\n]*"), b"/tmp/orca-fixture"),
)


def pack(archive):
    inputs = sorted(FIXTURES.glob("*.inp"))
    if not inputs:
        raise ValueError(f"No fixture inputs found in {FIXTURES}")
    archive.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive, "x", compression=ZIP_DEFLATED) as bundle:
        bundle.write(SCRIPT, SCRIPT.name)
        bundle.write(FIXTURES / "README.md", "README.md")
        for path in (*inputs, FIXTURES / PRODUCT):
            bundle.write(path, f"inputs/{path.name}")
    print(f"Packed {len(inputs)} jobs into {archive}")


def copy_log(source, destination):
    terminated_normally = False
    with source.open("rb") as raw, destination.open("wb") as exported:
        for line in raw:
            if line.strip().strip(b"*").strip() == b"ORCA TERMINATED NORMALLY":
                terminated_normally = True
            for pattern, replacement in LOG_FIELDS:
                line = pattern.sub(rb"\g<1>" + replacement, line)
            exported.write(line)
    return terminated_normally


def run(orca, inputs, output, names):
    executable = shutil.which(orca)
    if executable is None:
        raise ValueError(f"ORCA executable not found: {orca}")
    # Keep the executable path valid when subprocess changes directory.
    executable = os.path.abspath(executable)
    jobs = {path.stem: path for path in sorted(inputs.glob("*.inp"))}
    if not jobs:
        raise ValueError(f"No .inp files found in {inputs}")
    unknown = set(names) - jobs.keys()
    if unknown:
        raise ValueError(f"Unknown jobs: {', '.join(sorted(unknown))}")
    selected = [jobs[name] for name in dict.fromkeys(names)] if names else list(jobs.values())
    product_reference = f'"{PRODUCT}"'.encode("ascii")
    uses_product = {path for path in selected if product_reference in path.read_bytes()}
    product = inputs / PRODUCT
    if uses_product and not product.is_file():
        raise ValueError(f"Missing NEB input dependency: {product}")
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise ValueError(f"Output directory must be empty: {output}")
    if uses_product:
        shutil.copyfile(product, output / PRODUCT)

    failures = []
    for path in selected:
        name = path.stem
        print(f"Running {name}", flush=True)
        with tempfile.TemporaryDirectory(prefix="orca-fixture-") as scratch:
            work = Path(scratch)
            shutil.copyfile(path, work / path.name)
            if path in uses_product:
                shutil.copyfile(product, work / PRODUCT)
            log = work / f"{name}.out"
            with log.open("wb") as stream:
                result = subprocess.run(
                    [executable, path.name], cwd=work, stdout=stream, check=False
                )
            terminated_normally = copy_log(log, output / log.name)
            shutil.copyfile(path, output / path.name)
            for branch in IRC_BRANCHES:
                trajectory = work / f"{name}_IRC_{branch}_trj.xyz"
                if trajectory.is_file():
                    shutil.copyfile(trajectory, output / trajectory.name)
            if result.returncode:
                failures.append(f"{name} (exit code {result.returncode})")
            elif not terminated_normally:
                failures.append(f"{name} (no normal termination in log)")

    print(f"Exported {len(selected)} jobs to {output}")
    if failures:
        print(f"Jobs without normal ORCA termination: {', '.join(failures)}")
    return int(bool(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    pack_parser = commands.add_parser("pack", help="create an input bundle from the checkout")
    pack_parser.add_argument("archive", type=Path)

    run_parser = commands.add_parser("run", help="run jobs and export fixture artifacts")
    run_parser.add_argument("--orca", default="orca", help="ORCA executable or name on PATH")
    default_inputs = BUNDLED_INPUTS if BUNDLED_INPUTS.is_dir() else FIXTURES
    run_parser.add_argument("--inputs", type=Path, default=default_inputs)
    run_parser.add_argument(
        "--output", required=True, type=Path, help="new or empty result directory"
    )
    run_parser.add_argument("jobs", nargs="*", help="input stems to run, default: all")
    args = parser.parse_args()
    try:
        if args.command == "pack":
            pack(args.archive)
            return 0
        return run(args.orca, args.inputs, args.output, args.jobs)
    except (OSError, ValueError) as error:
        parser.exit(2, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
