# ORCA calculation coverage

The parser supports output from ORCA 6.1.1 and 7.0. The calculation and keyword references in this guide point to the [ORCA 7.0 manual](https://www.faccts.de/docs/orca/7.0/manual/).

[Target coverage](#target-coverage) describes the data we plan to extract from ORCA output. [Current coverage](#current-coverage) lists the results the parser already extracts from the ORCA test logs.

## Target coverage

### Calculation types

| Calculation | Data to extract |
|---|---|
| [SP][run-types] | Geometry, SCF iterations and convergence, SCF energy, final energy, and dipole moment |
| [EnGrad][run-types] | SP results, Cartesian gradient, gradient norm, and RMS and maximum gradient components |
| [Opt][opt] | Geometry, energy, gradient, and convergence criteria for each cycle. Specified geometry constraints and a separate final evaluation |
| [Freq][freq], [NumFreq][numfreq] | Vibrational frequencies and mode shapes, imaginary modes, IR intensities and Raman activities for each mode, and [thermochemistry][thermo] at different temperatures and pressures |
| [OptTS][optts] | Transition state (TS) search cycles, convergence, auxiliary Hessians, and results from a separate Freq stage if requested |
| [Relaxed Scan][relaxed-scan], [Rigid Scan][rigid-scan] | Scan axes, coordinates, geometries and energies at each point, and the scan profile. For relaxed scans, also the optimization history at each point |
| [ScanTS][scants] | Where the scan stopped, which point ORCA selected, how it refined that point, and the subsequent TS search |
| [NEB][neb], [NEB-CI][neb-ci], [NEB-TS][neb-ts] | Iterations, forces, barriers, and image energies along the path. For NEB-TS, also the progress of the TS search |
| [IRC][irc] | Direction and convergence of each branch, with energies, gradients, and geometries for each step |
| [Counterpoise (BSSE)][bsse] | Complex energy, fragment energies in each fragment's own basis and in the full complex basis, BSSE correction, and interaction energy |
| [Compound][compound] | Job order, results, and the outcome of each attempt, including reruns |
| [GOAT][goat] | Conformer geometries, relative energies, and ensemble composition |
| [MD][md] | Time, temperature, and energies at each trajectory step |
| [NMR][nmr] | Shielding tensors and isotropic shielding values for each nucleus, and spin–spin coupling constants for pairs of nuclei |
| [EPR][epr] | The g-tensor and the hyperfine coupling tensor for each nucleus |
| [EDA, EDA-NOCV][eda] | Interaction energy components and contributions from individual NOCV channels |
| [TD-DFT, TDA][tddft] | Excitation energies, multiplicities, orbital transition contributions, and oscillator strengths for each state. For [excited-state optimization][excited-opt], the selected state and its energy in each cycle |

### Electronic structure and properties

These results can describe a standalone SP calculation or a particular geometry or state within a more complex calculation.

| Analysis | Data to extract |
|---|---|
| [Molecular orbitals][orbitals] | Orbital numbers, energies, and occupations by spin channel, plus the HOMO and LUMO |
| [Population analysis][population] | Mulliken, Löwdin, and Hirshfeld charges, atomic spin populations, and Mayer bond orders |

### Methods and models

Even for a single calculation type, the output structure depends on the method. For example, an MP2 single-point calculation requires extracting the correlation energy after SCF. For CCSD(T), the parser also needs to read the CCSD iterations and determine whether they converged.

| Method, model, or correction | Output details |
|---|---|
| [RHF, RKS (DFT)][hf] | In the closed-shell examples, HF and DFT use the same SCF iteration table format. ORCA prints the SCF energy and final energy separately |
| [UHF, UKS (DFT)][hf] | Separate α and β orbital tables, spin populations, and ⟨S²⟩ |
| [CPCM][cpcm], [SMD][smd] | The SCF energy already includes the CPCM and SMD CDS contributions |
| [D3BJ, D4][dispersion] | ORCA adds the dispersion correction to the final energy after SCF |
| [GFN2-xTB][xtb] | The [native implementation][native-xtb] uses ORCA's standard SCF procedure. The parser does not support output from the external xTB program |
| [3c methods][3c] | The corrections depend on the method. For r²SCAN-3c, ORCA prints the D4 dispersion correction and the geometrical counterpoise correction (gCP) separately |
| [MP2][mp2] | ORCA reports the SCF energy, MP2 correlation energy, and total MP2 energy separately |
| [CCSD(T)][ccsd], [DLPNO-CCSD(T)][dlpno] | CCSD iterations follow SCF and have their own convergence criteria. ORCA then computes the triples correction (T) |
| [CASSCF][casscf] | Active space, orbital optimization macroiterations, and individual state energies. For SA-CASSCF, also the weighted average of those energies |
| [NEVPT2][nevpt2] | The parser needs to match the correction and final energy to the CASSCF state by multiplicity and root number |

## Current coverage

Each row describes the results the parser extracts from the [test logs](../tests/fixtures/orca/).

### Basic calculations

For a successful calculation, the [Evaluation](../src/orca_parse/calculations/evaluation/model.py) node contains the geometry, SCF iteration history, convergence information, SCF energy, final energy, and dipole moment. The parser does not yet extract the orbital, atomic charge, or bond order tables from `sp.out`.

The parser reads the SCF energy from the `TOTAL SCF ENERGY` block and the final energy from the `FINAL SINGLE POINT ENERGY` line. For each contribution in `Evaluation.energy_terms`, the `included_in_scf` flag indicates whether the SCF energy includes it. For example, in the PBE0 calculation with SMD and D4, the flag is `True` for CPCM and SMD CDS and `False` for D4.

| Calculation | Sample output | Parsed results |
|---|---|---|
| [SP][run-types], HF | [Converged](../tests/fixtures/orca/sp.out), [SCF iteration limit](../tests/fixtures/orca/sp-maxiter.out) | The switch from DIIS to SOSCF occurs within a single SCF procedure. On a LEANSCF error, the parser retains the iterations and records that SCF failed to converge. No final energy is available in this case |
| [EnGrad][run-types], HF | [Gradient](../tests/fixtures/orca/engrad.out) | Per-atom gradient vectors, gradient norm, and RMS and maximum gradient components |
| [SP][run-types], DFT with solvation | [B3LYP + D3BJ + CPCM](../tests/fixtures/orca/b3lyp-d3bj-cpcm.out), [PBE0 + D4 + SMD](../tests/fixtures/orca/pbe0-d4-smd.out) | `energy_terms` contains CPCM and D3BJ for B3LYP, and CPCM, SMD CDS, and D4 for PBE0 |
| [SP][run-types], r²SCAN-3c | [Water](../tests/fixtures/orca/r2scan-3c.out) | D4 and gCP contributions in `energy_terms` |
| [SP][run-types], MP2 | [Water](../tests/fixtures/orca/mp2.out) | MP2 correlation energy in `energy_terms` |

### Optimization and frequencies

For each optimization cycle, the parser records the geometry, SCF results, energy, gradient, and convergence criteria as they appear in the output. The final evaluation is available separately in `final_evaluation`.

Each vibrational mode has a number, a frequency, and a flag indicating whether it is imaginary. When ORCA prints an IR intensity, the parser matches it to the mode by number. The parser does not yet extract atomic displacement vectors or Raman activities.

For each combination of temperature and pressure, the parser provides the zero-point energy, enthalpy, T·S, entropy, and Gibbs free energy.

| Calculation | Sample output | Parsed results |
|---|---|---|
| [Opt][opt], HF | [Converged](../tests/fixtures/orca/opt-converged.out), [Opt cycle limit](../tests/fixtures/orca/opt-maxiter.out), [SCF iteration limit](../tests/fixtures/orca/opt-scf-maxiter.out) | `converged` is `False` if Opt reaches its cycle limit and `None` if the calculation stops because SCF failed to converge. Neither case has a final evaluation |
| [Opt][opt], r²SCAN-3c | [Five cycles](../tests/fixtures/orca/opt-r2scan-3c.out) | D4 and gCP contributions in every cycle and in the final evaluation |
| [Freq][freq], HF | [Planar ammonia](../tests/fixtures/orca/freq.out) | One imaginary mode and thermochemistry at three temperatures (250 K, 298.15 K, and 350 K) |
| [NumFreq][numfreq], HF | [Water](../tests/fixtures/orca/numfreq.out) | EnGrad and a separate numerical frequency stage |
| [Opt][opt] + [Freq][freq] | [HF](../tests/fixtures/orca/opt-freq.out), [B3LYP + D3BJ](../tests/fixtures/orca/opt-freq-dft.out) | Optimization, final evaluation, and a separate frequency stage |
| [OptTS][optts] + [Freq][freq], HF | [Converged](../tests/fixtures/orca/optts-freq.out), [OptTS cycle limit](../tests/fixtures/orca/optts-maxiter.out) | The first cycle of `TSOptimization` contains an initial Hessian. After convergence, Freq reports one imaginary mode. In the example that reached the OptTS cycle limit, Freq never started |

### Scans and reaction paths

All calculations in this section used HF.

| Calculation | Sample output | Parsed results |
|---|---|---|
| [Relaxed Scan][relaxed-scan] | [One bond](../tests/fixtures/orca/relaxed-scan.out), [two bonds varied simultaneously](../tests/fixtures/orca/relaxed-scan-simultaneous.out), [angles](../tests/fixtures/orca/relaxed-scan-angles.out), [grid scan](../tests/fixtures/orca/relaxed-scan-grid.out), [Opt cycle limit](../tests/fixtures/orca/relaxed-scan-maxiter.out) | Scan axes and constrained optimization at each point. The point energy comes from the final evaluation. In the example that reached the Opt cycle limit, the first point's energy is `None` and ORCA reports a PROPERTIES error |
| [Generalized internal coordinates](https://www.faccts.de/docs/orca/7.0/manual/contents/structurereactivity/optimizations.html) | [Difference of two bond lengths](../tests/fixtures/orca/gic-scan.out) | `GRedundant` axes and point values use the zero-based `Add_GIC` index. The parser does not infer units or evaluate the expression. |
| [Rigid Scan][rigid-scan] | [One axis](../tests/fixtures/orca/rigid-scan.out), [2×3 grid](../tests/fixtures/orca/rigid-scan-grid.out), [2×2×2 grid](../tests/fixtures/orca/rigid-scan-3d.out) | Named scan axes, parameter values, geometries, and energies at each point |
| [ScanTS][scants] | [Early stop after 4 of 5 points](../tests/fixtures/orca/scants.out), [all 3 points](../tests/fixtures/orca/scants-full.out), [maximum at an endpoint](../tests/fixtures/orca/scants-edge.out) | After the scan, the parser identifies point refinement (`TSRefinement`) and the TS search (`TSOptimization`). It uses ORCA's message to link the TS search to the selected point. When the maximum was at an endpoint, the calculation stopped with a ScanTSRun error before the TS search began |
| [NEB][neb], [NEB-CI][neb-ci] | [NEB](../tests/fixtures/orca/neb.out), [NEB-CI](../tests/fixtures/orca/neb-ci.out), [NEB iteration limit](../tests/fixtures/orca/neb-maxiter.out) | [NEB](../src/orca_parse/calculations/neb/model.py) stores LBFGS iterations, barriers, forces, the path profile, and convergence information. For NEB-CI, it also records the switch from HEI to CI |
| [NEB-TS][neb-ts] | [With endpoint optimization](../tests/fixtures/orca/neb-ts-preopt.out), [without endpoint optimization](../tests/fixtures/orca/neb-ts.out) | NEB followed by a TS search. With `PreOpt_Ends true`, `ReactantOptimization` and `ProductOptimization` precede NEB |
| [IRC][irc] | [Both branches](../tests/fixtures/orca/irc-both.out), [numerical Hessian](../tests/fixtures/orca/irc-num.out), [displaced N atom](../tests/fixtures/orca/irc-offset.out), [forward branch only](../tests/fixtures/orca/irc-forward.out), [downhill](../tests/fixtures/orca/irc-down.out) | [IRC](../src/orca_parse/calculations/irc/model.py) stores the direction and convergence status of each branch. Each step includes energies, gradient statistics, and any internal coordinates printed by ORCA |

**IRC step geometries** are loaded separately. For each branch, pass its node and the path to the corresponding XYZ file to [`attach_irc_trajectory(branch, path)`](../README.md#scans-and-reaction-paths).

[run-types]: https://www.faccts.de/docs/orca/7.0/manual/contents/essentials/basics.html
[opt]: https://www.faccts.de/docs/orca/7.0/manual/contents/structurereactivity/optimizations.html
[freq]: https://www.faccts.de/docs/orca/7.0/manual/contents/structurereactivity/frequencies.html
[numfreq]: https://www.faccts.de/docs/orca/7.0/manual/contents/structurereactivity/frequencies.html#keywords
[thermo]: https://www.faccts.de/docs/orca/7.0/manual/contents/structurereactivity/thermochemistry.html
[optts]: https://www.faccts.de/docs/orca/7.0/manual/contents/structurereactivity/optimizations_TS.html#introduction-to-transition-state-searches
[relaxed-scan]: https://www.faccts.de/docs/orca/7.0/manual/contents/structurereactivity/optimizations_scans.html
[rigid-scan]: https://www.faccts.de/docs/orca/7.0/manual/contents/essentials/coordinates.html#defining-geometry-parameters-and-scanning-potential-energy-surfaces
[scants]: https://www.faccts.de/docs/orca/7.0/manual/contents/structurereactivity/optimizations_TS.html#scants-option
[neb]: https://www.faccts.de/docs/orca/7.0/manual/contents/structurereactivity/neb.html
[neb-ci]: https://www.faccts.de/docs/orca/7.0/manual/contents/structurereactivity/neb.html#climbing-image-neb-ci-neb
[neb-ts]: https://www.faccts.de/docs/orca/7.0/manual/contents/structurereactivity/neb.html#neb-ts
[irc]: https://www.faccts.de/docs/orca/7.0/manual/contents/structurereactivity/irc.html
[bsse]: https://www.faccts.de/docs/orca/7.0/manual/contents/essentials/counterpoise.html#boys-bernardi-counterpoise-correction-bb-cp
[compound]: https://www.faccts.de/docs/orca/7.0/manual/contents/workflowsautomation/compound.html
[goat]: https://www.faccts.de/docs/orca/7.0/manual/contents/structurereactivity/goat.html
[md]: https://www.faccts.de/docs/orca/7.0/manual/contents/moleculardynamics/moldyn.html
[nmr]: https://www.faccts.de/docs/orca/7.0/manual/contents/spectroscopyproperties/nmr.html
[epr]: https://www.faccts.de/docs/orca/7.0/manual/contents/spectroscopyproperties/epr.html
[eda]: https://www.faccts.de/docs/orca/7.0/manual/contents/spectroscopyproperties/nocv.html
[tddft]: https://www.faccts.de/docs/orca/7.0/manual/contents/spectroscopyproperties/tddft.html#non-hybrid-and-hybrid-dft
[excited-opt]: https://www.faccts.de/docs/orca/7.0/manual/contents/spectroscopyproperties/tddft.html#excited-state-geometry-optimization
[orbitals]: https://www.faccts.de/docs/orca/7.0/manual/contents/essentials/output.html#print-options
[population]: https://www.faccts.de/docs/orca/7.0/manual/contents/spectroscopyproperties/population.html
[hf]: https://www.faccts.de/docs/orca/7.0/manual/contents/modelchemistries/hftype.html
[xtb]: https://www.faccts.de/docs/orca/7.0/manual/contents/modelchemistries/semiempirical.html#extended-tight-binding-gfn0-xtb-gfn1-xtb-gfn2-xtb
[native-xtb]: https://www.faccts.de/docs/orca/7.0/manual/contents/modelchemistries/semiempirical.html#native-gfn-xtb-and-gfn2-xtb
[3c]: https://www.faccts.de/docs/orca/7.0/manual/contents/modelchemistries/3cmethods.html
[mp2]: https://www.faccts.de/docs/orca/7.0/manual/contents/modelchemistries/MP2.html
[ccsd]: https://www.faccts.de/docs/orca/7.0/manual/contents/modelchemistries/mdci.html
[dlpno]: https://www.faccts.de/docs/orca/7.0/manual/contents/modelchemistries/mdci.html#local-correlation-dlpno
[casscf]: https://www.faccts.de/docs/orca/7.0/manual/contents/modelchemistries/CASSCF.html
[nevpt2]: https://www.faccts.de/docs/orca/7.0/manual/contents/modelchemistries/NEVPT2.html
[cpcm]: https://www.faccts.de/docs/orca/7.0/manual/contents/essentials/solvationmodels.html#the-conductor-like-polarizable-continuum-model-c-pcm
[smd]: https://www.faccts.de/docs/orca/7.0/manual/contents/essentials/solvationmodels.html#the-smd-solvation-model
[dispersion]: https://www.faccts.de/docs/orca/7.0/manual/contents/modelchemistries/dispersioncorrections.html#grimme-s-dft-d3-and-dft-d4
