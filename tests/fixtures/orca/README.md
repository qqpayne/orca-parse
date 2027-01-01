# Reference calculations

Each `.out` log has a matching `.inp` input file with the same base name.

The `Host name` and `Working dir.` values were replaced when preparing the reference logs.

To reproduce a calculation, copy the corresponding `.inp` file into a working directory. For any NEB variant, also copy `product.xyz` into the same directory. Run ORCA from that directory. The following command reproduces `opt-converged`.

```sh
orca opt-converged.inp > opt-converged.out
```

## Run the suite on another machine

To prepare the bundle from the repository root, run:

```sh
python3 scripts/orca_fixtures.py pack <destination>.zip
```

Extract the input bundle on another machine and run this command from the extracted directory with Python 3.9 or newer and ORCA 7.0.0 installed.

```sh
python3 orca_fixtures.py run --orca /path/to/orca --output results
```

Add input stems such as `irc-both gic-scan` at the end of the command to run a subset.

The result directory contains the `.inp` files, their `.out` logs, the NEB `product.xyz` dependency when used, and any IRC branch trajectories (`_IRC_F_trj.xyz`, `_IRC_B_trj.xyz`, and `_IRC_D_trj.xyz`). ORCA writes intermediate files to per-job temporary directories, which the script removes after export.

Some inputs intentionally trigger ORCA errors. The script exports their logs and continues running the suite. It reports jobs with a nonzero ORCA exit code or a missing normal termination message and exits with status 1 if any occurred.