# Reference calculations

Each `.out` log has a matching `.inp` input file with the same base name.

The `Host name` and `Working dir.` values were replaced when preparing the reference logs.

To reproduce a calculation, copy the corresponding `.inp` file into a working directory. For any NEB variant, also copy `product.xyz` into the same directory. Run ORCA from that directory. The following command reproduces `opt-converged`.

```sh
orca opt-converged.inp > opt-converged.out
```
