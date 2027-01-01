<p align="center">
  <img src="docs/logo.png" alt="orca-parse" width="300">
</p>

# orca-parse

orca-parse is a Python library for reading ORCA output as a calculation runs. You can access results as soon as ORCA prints them. Reading a completed log is also supported.

## FAQ

| Question | Where to look |
|---|---|
| Which ORCA versions are supported? | 6.1.1 and 7.0.0 |
| What does the library do? How do I install, use, and develop it? | This file |
| What do the terms mean? | [CONTEXT.md](CONTEXT.md) |
| How does the library work? | [docs/design.md](docs/design.md) |
| Which ORCA calculations does the parser support? | [docs/coverage.md](docs/coverage.md) |
| Where can I find the reference data? | [tests/fixtures/orca/](tests/fixtures/orca/) |

## Installation

orca-parse requires Python 3.13 or later and has no runtime dependencies.

```sh
python -m pip install orca-parse
```

To install from source, run `python -m pip install .` from the repository root.

## Usage

### Reading a log

Replace `run.out` with the path to your ORCA output file.

```python
from orca_parse import read
calc = read("run.out")
print(calc)
```

`read(source)` accepts a path, an open text file, or a sequence of lines. It is equivalent to `parse(lex(source))`. The parser treats a `str` as a path. If the output is already in memory, use `read(text.splitlines(keepends=True))`.

Read each ORCA run separately. If `read()` detects the start of a second run in the same log, it raises `ValueError` with the line number of that run's startup banner.

`print` displays a node and its descendants with key parameters. This NEB-TS example from [fixtures](tests/fixtures/orca/neb-ts.out) shows the path search followed by the transition-state optimization.


```text
Calculation [version=7.0.0, normal=True]
  NEB [method=neb-ci, iterations=2, images=5, converged=True]
  TSOptimization [converged=True]
    Cycle 1 [energy (Eh)=-55.43766477403]
      SCF
    Cycle 2 [energy (Eh)=-55.437665215602]
      SCF
    FinalEvaluation [energy (Eh)=-55.437665287576]
      SCF
```

The root `Calculation` node stores the ORCA version in `calc.version`, termination details in `calc.termination`, and the observed stages in `calc.children`. To access data stored in children node that is not displayed in `print` you must walk the tree to required node.

Use `from orca_parse import nodes` to access the node types in the examples below.

| Task | Call |
|---|---|
| Display a node and its descendants with key parameters | `print(node)` |
| Display a compact subtree | `print(node.format_tree(details=False))` |
| Traverse a node and all its descendants | `node.walk()` |
| Select top-level optimizations | `calc.children_of(nodes.Optimization)` |
| Find all optimizations, including nested ones | `calc.find_all(nodes.Optimization)` |
| Access geometry from second cycle of first optimization | `calc.children_of(nodes.Optimization)[0].cycles[1].geometry` |

### Tracing a result back to the log

Every node has `start` and `end` positions. Individual quantities can also have source spans, such as `evaluation.sources["energy"]`.

Line numbers (`line`) start at 1. The `offset` counts characters from the start of the text, beginning at 0.

```python
from pathlib import Path

from orca_parse import read
from orca_parse.nodes import Evaluation

path = Path("tests/fixtures/orca/sp.out")
(sp,) = read(path).children_of(Evaluation)
span = sp.sources["energy"]
text = path.read_text(encoding="utf-8", errors="replace", newline="")
print(span.start.line, text[span.start.offset:span.end.offset].strip())
```

### Streaming

Each `Parser` instance reads a single ORCA run. This example pauses as soon as the final SP energy appears and checks the calculation both before and after reading the remaining lines.

```python
from pathlib import Path

from orca_parse import Parser, check
from orca_parse.nodes import Evaluation

parser = Parser()
with Path("tests/fixtures/orca/sp.out").open(encoding="utf-8", newline="") as stream:
    for line in stream:
        calc = parser.feed(line)
        stages = calc.children_of(Evaluation)
        if stages and stages[0].energy is not None:
            print(stages[0].energy)    # -74.958498349527
            print(check(calc).status)  # unknown
            break
    parser.extend(stream)

calc = parser.finish()
print(check(calc).status)  # pass
```

- `feed()` accepts one line or token. `extend()` accepts a batch of lines or tokens. Both return the same `parser.calculation` object. 
- An `Optimization` can become a `TSOptimization` and a `RelaxedScan` can become a `ScanTS` as ORCA reports more information. References and node IDs stay valid.
- For open nodes, `end` is `None`. If the file is still growing, buffer any incomplete trailing line until the next read.
- Call `finish()` when the stream ends. It closes all remaining nodes even if the log ends abruptly. Subsequent calls to `feed()` raise `ValueError`.
- When feeding tokens, supply them in source order and use a single source.

### Checkpoints

`parser.checkpoint()` saves the parser state as `bytes`. Call it between lines, before `finish()`. The `Parser.restore(data)` method creates an independent parser. Feed it the next line to resume parsing.

**Only load trusted checkpoints from the same build of the library.** The format uses `pickle`, so loading an untrusted checkpoint can execute arbitrary code.

The caller tracks the read position. This example assumes a single process that periodically reads a growing UTF-8 file. If ORCA starts a new calculation or overwrites the log, start with a new parser and a new checkpoint file.

```python
from pathlib import Path
from tempfile import NamedTemporaryFile

from orca_parse import Parser

def read_updates(log: Path, state: Path, *, finished: bool = False):
    parser = Parser()
    offset = 0
    if state.exists():
        data = state.read_bytes()
        offset = int.from_bytes(data[:8], "big")
        parser = Parser.restore(data[8:])

    with log.open("rb") as stream:
        stream.seek(offset)
        while line := stream.readline():
            if not finished and not line.endswith(b"\n"):
                break
            parser.feed(line.decode("utf-8", errors="replace"))
            offset = stream.tell()

    if finished:
        return parser.finish()

    with NamedTemporaryFile(dir=state.parent, delete=False) as tmp:
        tmp.write(offset.to_bytes(8, "big"))
        tmp.write(parser.checkpoint())
    Path(tmp.name).replace(state)
    return parser.calculation
```

Call `read_updates(Path("run.out"), Path("run.checkpoint"))` as data arrives. In this example, the first eight bytes of the checkpoint file store the **byte offset** immediately after the last complete line. The next call rereads any incomplete line. Once you know that writing has finished, pass `finished=True` to process the last line even if it has no trailing newline.

### Checks

`check(calc)` checks ORCA termination and the convergence of SCF procedures, optimizations, NEB calculations, and IRC branches. It also checks stage-specific results, such as the presence of an SP energy or an EnGrad gradient and the completeness of the frequency table. Each call returns a new report, so you can repeat the checks as data arrives.

`check(calc, plan)` also verifies that the planned stages occurred in the expected order. It takes into account the requested number of scan points, the IRC directions, and the expected number of imaginary modes after a TS search.

`parse_input()` accepts a path, the input text, or a sequence of lines. It recognizes a subset of ORCA directives. For example, temperatures from `%freq` are available in `plan.temperatures`, but the checks do not automatically compare them with the thermochemistry results.

| Scenario | `calc.termination.normal` | `opt.converged` | `check(calc).status` |
|---|---|---|---|
| Parsing paused during the first cycle with no errors | `None` | `None` | `unknown` |
| Optimization reached its cycle limit (`opt-maxiter.out`) | `True` | `False` | `fail` |
| SCF failed to converge (`opt-scf-maxiter.out`) | `False` | `None` | `fail` |
| Optimization converged and ORCA terminated normally (`opt-converged.out`) | `True` | `True` | `pass` |

If the log contains no ORCA termination message, the `orca.termination` check remains `unknown` even after `finish()`. Any `fail` takes precedence over `unknown`. The value of `report.ok` is `True` only if every check that ran passed.

```python
from pathlib import Path

from orca_parse import check, parse_input, read

logs = Path("tests/fixtures/orca")
calc = read(logs / "optts-maxiter.out")
report = check(calc, parse_input(logs / "optts-maxiter.inp"))
for result in report.failures:
    print(result.code, result.message)
# stage.present Expected freq
# optimization.convergence Optimization convergence
```

In this calculation, ORCA reached the OptTS cycle limit and terminated normally. The requested Freq stage never started. Use `report.results` to see all results or `report.by_code("scf.convergence")` to filter by code. When a result refers to a node, `result.node_id` identifies it. The `result.evidence` field contains observations and any available source references.

#### Custom checks

Use `checks=` to supplement the default checks with functions that accept a `Calculation` and return a sequence of `CheckResult` objects. This example uses two checks provided by the library.

```python
from pathlib import Path

from orca_parse import check, read
from orca_parse.calculations.optimization.checks import all_criteria
from orca_parse.calculations.vibrations.checks import require_imaginary_modes

logs = Path("tests/fixtures/orca")
calc = read(logs / "optts-freq.out")
print(check(calc).status)  # pass
strict = check(calc, checks=[all_criteria])
print([r.code for r in strict.failures])  # ['optimization.criteria']

ammonia = read(logs / "freq.out")
assert check(ammonia, checks=[require_imaginary_modes(1)]).ok
```

`all_criteria` requires the last cycle of every optimization to meet all five criteria. In this example, ORCA reported convergence even though the energy change criterion was unmet. `require_imaginary_modes(1)` checks every `Frequencies` stage it finds. Pass a plan to check that the stage occurred as well.

### Calculation results

#### Energies and properties

A single `Evaluation` can contain three distinct energy values in hartrees (Eh).

| Field | Source |
|---|---|
| `evaluation.scf.iterations[-1].energy` | Last row of the SCF iteration table |
| `evaluation.scf.energy` | `Total Energy` in the `TOTAL SCF ENERGY` section |
| `evaluation.energy` | `FINAL SINGLE POINT ENERGY` |

`evaluation.scf` refers to the last SCF procedure. `evaluation.scfs` contains all of them. For partial output, first check that the SCF procedure and its iterations are available. For each contribution in `evaluation.energy_terms`, the `included_in_scf` flag indicates whether the SCF energy includes it.

Coordinates in `evaluation.geometry.coordinates` are in Å. Gradient vectors in `evaluation.gradient.vectors` are in Eh/bohr. The dipole moment magnitude is available in atomic units (`evaluation.dipole.magnitude_au`) and debyes (`evaluation.dipole.magnitude_debye`).

#### Optimization criteria

`opt.cycles[-1].criteria["rms_gradient"]` contains `value`, `tolerance`, and `converged`. The method `opt.criterion_series("energy_change")` returns one entry per cycle, with `None` for cycles where the criterion is missing. Other available criteria are `max_gradient`, `rms_step`, and `max_step`.

#### Frequencies and thermochemistry

```python
from orca_parse import read
from orca_parse.nodes import Frequencies

(freq,) = read("tests/fixtures/orca/freq.out").children_of(Frequencies)
print([m.frequency for m in freq.imaginary_modes])  # [-1117.83]
print(freq.mode(7).ir_intensity)                    # 9.97
print([t.temperature for t in freq.thermochemistry])  # [250.0, 298.15, 350.0]
```

Mode numbers are local to each table. Frequencies are in cm⁻¹ and IR intensities in km/mol. The `freq.modes_complete` flag indicates whether the frequency table is complete. An auxiliary Hessian within OptTS or IRC has its own `Hessian` node.

Each `Thermochemistry` section contains results for a specific temperature (K) and pressure (atm). The values of `zpe`, `enthalpy`, `entropy_term` (T·S), and `gibbs_free_energy` are in Eh. The `entropy` property returns the entropy in Eh/K by dividing `entropy_term` by the temperature.

#### Scans and reaction paths

```python
from pathlib import Path

from orca_parse import read
from orca_parse.calculations.irc.trajectory import attach_irc_trajectory
from orca_parse.nodes import IRC, NEB, Scan, ScanTS

logs = Path("tests/fixtures/orca")
(scan,) = read(logs / "relaxed-scan.out").children_of(Scan)
profile = scan.profile()
print(profile.coordinates)  # ((0.95,), (1.0,), (1.05,))
print(profile.energies[1])  # -74.965774051713

point = scan.points[1]
(target,) = point.fixed_coordinates
print(target.coordinate)  # bond(1, 0)
print(target.value, target.coordinate.unit)  # 1.0 angstrom
print(len(point.cycles))  # 3

(scan,) = read(logs / "scants.out").children_of(ScanTS)
print(scan.selected_point.number)  # 3
print(scan.selected_point.coordinates)  # (-180.0,)
print(scan.refinement.fixed_coordinates[0].value)  # -179.9999

(neb,) = read(logs / "neb-ci.out").children_of(NEB)
print(neb.iterations[-1].barrier)  # 0.016527

(irc,) = read(logs / "irc-forward.out").children_of(IRC)
(forward,) = irc.branches
attach_irc_trajectory(forward, logs / "irc-forward_IRC_F_trj.xyz")
print(forward.steps[0].geometry.symbols)  # ('N', 'H', 'H', 'H')
```

- Each `axis.coordinate` is an `InternalCoordinate` (kind and atom indices) or a named `Parameter`. In axis order, `point.values` holds each printed `CoordinateValue` with its source span and `point.coordinates` gives the numbers alone. Both use `None` for missing values.
- A `RelaxedScanPoint` is an `Optimization`. Its `fixed_coordinates` hold the constraints in print order. Its energy comes from `point.final_evaluation` and stays `None` until that energy is available. A `RigidScanPoint` is an `Evaluation` with named `parameters`.
- `scan.profile()` returns a snapshot of the point numbers, coordinates, and energies observed so far.
- For ScanTS, `scan.refinement` and `scan.ts_optimization` link to subsequent stages in the calculation tree. Each stays `None` until ORCA reports the corresponding stage and its connection to the scan.
- `scan.passed_maximum` records the maximum message even if the scan reached the last planned point. `scan.selected_point_number` preserves the number ORCA printed. `scan.selected_point` is the matching point or `None` if the selection or point is missing.
- In `neb.iterations`, barriers are in Eh and path lengths in bohr. In `neb.profile`, distances are in Å and relative energies in kcal/mol.
- Each IRC branch has its own steps and convergence status. Geometries load only on request for the selected branch. After verifying that the frames match the steps, `attach_irc_trajectory` adds the geometries and stores the XYZ energy in `step.xyz_energy`. The value in `step.energy` still comes from the log.

## How it works

The lexer emits one token per line. The [grammar](docs/grammar.ebnf) defines the order and nesting of recognized blocks. The cursor emits rule entry events, accepted tokens, and rule exit events. The builder uses these events to populate the calculation tree (AST). The parser skips tokens that do not fit the current context. If a required line is missing from a block, the parser may miss some subsequent results. See the [design document](docs/design.md) for details.

## Development

To add a new module, follow these steps.

1. Prepare new ORCA calculation fixtures.
2. Create a directory for the module under `calculations`.
3. Define the result format in `model.py`. Re-export any new `Node` subclasses in public API [`orca_parse.nodes`](src/orca_parse/nodes.py) for convenience.
4. Define token types in `tokens.py` and their regular expressions in `lexicon.py`. Add the module's rules to the shared lexicon.
5. Define nesting and order in `grammar.py`. For a top-level module, add its rule to `Stage`. If a conflict arises, first check the rule boundaries and look for a common prefix among the alternatives.
6. Regenerate the EBNF with `python scripts/generate_grammar.py > docs/grammar.ebnf`.
7. Define rule entry hooks in `builder.py`. Register the module's `ENTER_HOOKS` with the shared builder.
8. If needed, add input directive handling in `input.py` and checks in `checks.py`.
9. Write tests using the fixtures and expected results.
10. List the reference logs and the results the tests verify in [Current coverage](docs/coverage.md#current-coverage).

### Tests

The tests use [ORCA logs](tests/fixtures/orca/) to verify the results listed in [Current coverage](docs/coverage.md#current-coverage).

```sh
python -m pip install -e '.[test]'
python -m pytest -q
```

## License

[MIT](LICENSE)
