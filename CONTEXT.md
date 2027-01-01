# Analyzing ORCA calculations

The input file describes what the user asked ORCA to do. The output shows which stages started, what results they produced, and what ORCA reported about convergence.

## Calculation workflow

**Calculation** — A single ORCA run. The calculation tree represents the portion of the output read so far.

**Calculation plan (`CalculationPlan`)** — The sequence of stages and their requirements as specified in the input. The plan can include the number of scan points, IRC directions, temperatures, and the expected number of imaginary modes.

**Stage** — A distinct part of a calculation, such as a geometry optimization or a subsequent frequency calculation. A planned stage (`PlannedStage`) may never start.

**Stage method** — The way ORCA carries out a stage, such as `freq` or `numfreq` for frequencies, or `relaxed` or `rigid` for scans. The electronic structure method (HF, DFT, MP2) describes the evaluation itself.

**Node** — A section of output with its own boundaries in the calculation tree. Stages are direct children of the root. Nested nodes describe how each stage proceeds.

**Open node** — A node whose end position is still unknown. Even a closed node can contain incomplete data, for example if the log ends abruptly.

**Source span (`Span`)** — The range of text where ORCA printed a value or reported an outcome. Different quantities in the same node can have different source spans.

## Evaluations and results

**Geometry** — The atoms in the system and their Cartesian coordinates in the order ORCA printed them.

**Internal coordinate** — A bond length, angle, or dihedral identified by its kind and ordered atom indices.

**Geometry parameter** — A named variable in the geometry definition. A rigid scan varies one or more such parameters.

**Coordinate value** — A value assigned to an internal coordinate or a geometry parameter. During a constrained optimization, a fixed coordinate retains its assigned value while other coordinates relax.

**Evaluation** — A single computation of the energy and other properties at a given geometry. An evaluation can be a stage in its own right or part of a more complex calculation, such as an optimization cycle.

**Single point (SP)** — A request to compute the energy at a fixed geometry.

**EnGrad** — A request to compute the energy and its Cartesian gradient at a fixed geometry.

**Gradient** — The derivatives of the energy with respect to the Cartesian coordinates of the atoms. In addition to the per-atom vectors, ORCA may print the gradient norm and the root mean square (RMS) and maximum values of the components.

**Dipole moment (`Dipole`)** — The electric dipole moment vector of the system and its magnitude.

**SCF** — A single self-consistent field procedure for determining the electronic structure.

**SCF iteration** — One step in an SCF procedure, numbered within that procedure.

**SCF energy** — The `Total Energy` value in the `TOTAL SCF ENERGY` section. It can differ from the energy of the last SCF iteration.

**Energy contribution (`EnergyTerm`)** — An energy term printed by ORCA, with a flag indicating whether the SCF energy includes it. For example, in the PBE0 test calculation with SMD and D4, the SCF energy already includes the solvent contribution. ORCA adds the D4 dispersion correction separately.

**Final energy of an evaluation** — The `FINAL SINGLE POINT ENERGY` value for that evaluation. A single calculation can contain many such values.

## Optimization and frequencies

**Geometry optimization** — A search for a geometry that satisfies the optimizer's convergence conditions.

**Optimization role** — The purpose of a particular optimization within the calculation. Examples include preparing a reactant or product, optimizing a scan point, refining a selected point, and searching for a transition state.

**Optimization cycle** — One optimization step, including an evaluation at the current geometry and the optimizer's update.

**Optimization criterion** — A row in the `Geometry convergence` table for a particular cycle. It contains the value, the threshold, and ORCA's assessment of whether the criterion was met.

**Final evaluation** — A separate evaluation at the stationary point that ORCA announces after the optimization converges. Its geometry and energy can differ from those of the last cycle.

**OptTS** — An optimization that searches for a transition state (TS). The parser checks optimization convergence and the number of imaginary modes in the subsequent frequency calculation separately.

**Auxiliary Hessian** — A matrix of second derivatives of the energy that ORCA computes as part of another stage, for example during the first OptTS cycle or an IRC calculation. Any frequencies printed along with it belong to that stage.

**Frequency stage** — A standalone calculation of normal modes using an analytical (Freq) or numerical (NumFreq) Hessian.

**Mode** — A normal vibration with a frequency and a number local to its table. The mode number identifies the corresponding IR intensity.

**Imaginary mode** — A mode that ORCA prints with a negative frequency or explicitly labels as an `imaginary mode`.

**Thermochemistry section** — Results for one combination of temperature and pressure. These include the zero-point energy (ZPE), enthalpy, entropy term T·S, and Gibbs free energy.

## Scans and reaction paths

**Scan** — A series of calculations at specified values of one or more coordinates. A simultaneous scan varies the coordinates in lockstep. A grid scan visits all combinations of values.

**Scan axis** — A coordinate that varies over a specified range with a given number of values. A relaxed scan identifies the axis by the internal coordinate type and atom indices or by the index of a generalized internal coordinate (GIC) in `Add_GIC`. A rigid scan uses a parameter name.

**Scan point** — A calculation at one combination of coordinate values. A relaxed scan point is a geometry optimization with the scanned coordinates held fixed. A rigid scan point is an evaluation at the specified geometry.

**Scan profile** — A snapshot of the point numbers, coordinates, and energies observed so far. For a relaxed scan, the profile uses the energy from the final evaluation at each point.

**ScanTS** — A transition state search that starts with a relaxed scan. ORCA can stop the scan once it passes a maximum and use a structure near that maximum to start the search.

**Selected ScanTS point** — The point on the scan grid that ORCA selects as the basis for the initial TS geometry. ORCA reports its number when it starts the TS optimization.

**TS guess refinement** — A constrained geometry optimization near the scan maximum. ORCA fixes the scanned coordinate at an updated value and relaxes the free coordinates to prepare the initial TS geometry.

**NEB (nudged elastic band)** — Optimization of a reaction path represented by a series of geometries called images.

**NEB iteration** — One optimization step for the entire path, with estimates of the barrier, forces, and path length.

**NEB image** — One position along the reaction path. HEI denotes the highest-energy image. In NEB-CI, CI denotes the climbing image that refines the saddle point location.

**NEB profile** — The `PATH SUMMARY` table of distances, energies, and forces for each image, including the endpoints.

**NEB-TS** — A transition state search that uses an NEB path. Separate reactant and product optimizations may precede the NEB stage.

**IRC** — A calculation that traces a path along the intrinsic reaction coordinate.

**IRC branch** — A path segment in one direction with its own sequence of steps and convergence status. Possible directions are forward, backward, and downhill.

**IRC step** — A row in a branch's iteration table with a step number local to the branch, energy, gradient statistics, and any available internal coordinates.

**IRC trajectory** — A sequence of XYZ frames containing the step geometries for one branch. The frame comment may give the energy to higher precision than the step table.

## Termination and checks

**ORCA termination** — An output message indicating normal termination or an error. If the log ends before this message appears, the outcome of the run remains unknown.

**Convergence** — ORCA's assessment of an individual iterative process, such as an SCF procedure, an optimization, an NEB calculation, or an IRC branch. ORCA can terminate normally even if an optimization reaches its cycle limit.

**Check result** — The answer to one question about a calculation. For example, ORCA may report that an optimization converged even though the final cycle met only four of the five criteria.

**Evidence** — An observation supporting a check result, with a reference to its source when available.

**Check status** — The condition was met (`pass`), the condition was unmet (`fail`), or there was insufficient information to decide (`unknown`).

**Report** — The collection of check results at the time the checks ran. In the overall status, `fail` takes precedence over `unknown`, and `unknown` takes precedence over `pass`.
