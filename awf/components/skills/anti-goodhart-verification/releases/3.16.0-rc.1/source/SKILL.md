---
name: anti-goodhart-verification
description: Domain-Agnostic Universal 7-Gate x 14-Slot Anti-Goodhart, Formal Proof & Certified Scientific Computing Verification Engine (14 Orthogonal Universal Slots consolidating 105 Automated Sub-Checks across 27 Integrated Modules + Pre-Code Anti-Collusion Physics Anchors, Closed-Form Oracle Lock, Dumb-Surrogate Meta-Kill & <0.2s Fast Operator 2-Strike Physical Circuit-Breaker Gates (G1h, G6x) + Pre-Flight Progressive Disclosure & Cognitive Pomodoro Airlock Schedule/Bell/Unlock Gates (G6v, G6w, G7o) + Executable Escape Ratchet & L1 Regression Closure (G6t) + Heterogeneous Model-Family Blind Cross-Audit (G7n) + Quantitative Pre-Flight Goodhart Hazard Scanner (G6u) + Computational Chemistry Concept Foil & Thermodynamic State/Measure Jacobian Semantic Gates (G2e, G5x) + AST-to-SymPy Decompilation Lock & Black-Box Matrix Spiking Gate (G2d) + CERN/Fermilab Blind Analysis Offset & Unblinding Ceremony Gate (G7m) + Out-of-Tree Hash-Chained Holdout Ledger & Dwork Thresholdout Gate (G6s) + Econometric Structural Identifiability & Overdetermination Rank Gate (G4e) + WADA Unannounced External-Entropy Domain Flight-Check Gate (G3q) + Transitive Import-Closure & Outer-Glue AST Gate (G6r) + Bottleneck-Cut Zero-Stitch & Hellmann-Feynman Coupling Support Gate (G3p) + Blind Denamed-AST 7-Operator Gedankenexperiment Red-Team (G7k) + Irreducible-Boundary Corpus-Prior & Human-Escalation Triage (G7l) + Pint Atomic/SI Dimensional & Scale-Factor Contract Guard (G3o) + Z3 + SymPy + RDKit Stoichiometry, Spin-Parity, Wegscheider Cycle-Closure SMT & Feinberg CRNT Gate (G5v) + Python-FLINT Arb Certified Ball-Arithmetic Enclosure & Conditioning Gate (G1g) + Hypothesis Deterministic Lie-Group & Singular-Angle Shrinking Gate (G3n) + Lean 4 Kernel Theorem, Axiom-Whitelist & Non-Vacuous Inhabitation-Witness Gate (G2c) + KeYmaera X Differential Dynamic Logic dL ODE Safety & Z3 Precondition-SAT Gate (G5w) + Dual-Entry Pre-Code & Post-Hoc Stripped-AST Physics Red-Team Audit (--audit-existing / G7j) + Outer-Glue & Single-Source AST Lock (G6q) + 100-Function Force-PASS Mutation-Adequacy Remediation v3.16.0-rc.1) for Agent Workflow Foundry (AWF Guard / ag / 7g / pomo / anti-goodhart-verification / 防偷懒 / 防作弊 / 七重防伪门禁 / 番茄 / 番茄开工).
---
# AWF Guard: Universal 7-Gate $\times$ 14-Slot Anti-Goodhart, Formal Proof & Certified Scientific Computing Engine (`skill.anti-goodhart-verification@3.16.0-rc.1`)

## Default Everyday Scientific Coding Workflow (`< 0.2s` Pre-Code Physics Anchors + Fast Operator Check + 2-Strike Circuit-Breaker)

Before writing or running any new scientific computing operator, physical model, or batch post-processing script, **prevent Goodharting, surrogate shortcuts, and silent bugs BEFORE touching real DFT/MD/experimental datasets**:

1. **Step 0 — Target-Blind & Heterogeneous Pre-Code Physics Anchor Locking (`< 0.05s`, Gate `G1h`)**:
   - Strip experimental target values / desired rankings from the coder prompt (preventing goal-seeking Goodharting).
   - Have a read-only heterogeneous model family (`stub_author_model != solver_author_model`, e.g., `openai-codex` sets anchors while `gemini-4-carbon` writes the operator) author `physics_stubs.json` (`--init-physics-stubs`), then seal it via **`--lock-physics-stubs`**:
     - **Closed-Form Elementary Oracle Lock**: Limit anchors must use elementary closed-form algebraic formulas (`expected_expr`, e.g. `-COULOMB_KE_EV_A / (r_com ** 3)` or `R_KCAL_MOL_K * 298.15 * log(STD_GAS_TO_1M_VOL_RATIO)`), **banning unattributed pasted magic float literals** (`-3.41827`).
     - **Dumb-Surrogate Meta-Kill Test**: `G1h` automatically runs built-in lazy surrogates (`const_zero`, `const_mean`, `pure_distance_blind_gaussian` $\sum \exp(-r_{ij}/r_0)$, `monotonic_linear_blind`) against your anchors and **rejects watered-down anchors** (such as 3D strawman foils that accidentally shifted `centroid_distance` or 1-branch monotonic stubs that miss Marcus inverted / volcano turnover regimes).
     - **3-Second Human-Readable 4-Line Card**: Prints a 4-line plain-Chinese summary card (`极限闭合桩` / `正交反例桩` / `已击杀庸医假模型` / `引擎自动接管通用桩`) and writes `physics_stubs.lock.json`.
2. **Step 1 — `< 0.2s` Per-Operator Fast Check & Single-Source Landing (`--fast-check-operator`, Gate `G6x`)**:
   - Immediately after writing each ~80–150 line physical operator, run `--fast-check-operator` (`< 0.2s` local NumPy + AST, zero external provers):
     - **60% Engine-Owned Auto-Probes** (zero AI stub-touching): seeded random $SO(3)$ proper rotations, translations, PBC cell-boundary crossings ($\pm 0.01\text{ \AA}$), and 4th-order central finite-difference force/gradient checks (`--force-fn`).
     - **Exact `file.py:L<line>` Anti-Masking & True-Landing Audit**: flags `.get(k, numeric_default)`, `nan_to_num`, `except: pass`, downstream plotting script physics recomputation (`--plot-readonly-script`), and batch sample drops (`--batch-summary-json`, enforcing $N_{\text{in}} == N_{\text{succeeded}} + N_{\text{explicit\_failed}}$).
3. **Step 2 — 10-Second Surgical Fix & Hard 2-Strike Physical Circuit-Breaker**:
   - Fix only the reported `file.py:L<line>` bug in place (tolerances and locked anchors are SHA-256 tamper-locked; `_r2/_r3/_final` loop-reset folders are forbidden).
   - **2-Strike Physical Circuit-Breaker**: If the same operator fails **2 consecutive times**, `G6x` opens the circuit (`circuit_breaker_open: true`, `requires_human_escalation: true`). **STOP immediately** and report the exact physical residual (e.g., a missing $+1.89\text{ kcal/mol}$ standard-state shift) to the user — never add empirical fudge factors to force a pass.

```bash
# Step 0: Initialize & seal anti-collusion pre-code physics anchors (<0.15s cold-start via ag_phys_fast.py, kills dumb surrogates)
python ag_phys_fast.py --init-physics-stubs physics_stubs.json --operator-name eval_polar_dimer_energy
python ag_phys_fast.py --lock-physics-stubs physics_stubs.json

# Step 1: Run <0.15s fast operator check + auto SO(3)/PBC/FD + read-only plot guard + 2-strike breaker
python ag_phys_fast.py --fast-check-operator solver.py --operator-fn eval_polar_dimer_energy --force-fn eval_polar_dimer_forces --stubs physics_stubs.json --plot-readonly-script plot_fig.py --batch-summary-json batch_summary.json
```

## Canonical Engine Location

- **AWF Authoritative Source (`3.16.0-rc.1`)**: `Z:\agent_workflows\components\skills\anti-goodhart-verification\releases\3.16.0-rc.1\source\scripts\awf_universal_anti_goodhart_gates.py` (`/home/zc/agent_workflows/components/skills/anti-goodhart-verification/releases/3.16.0-rc.1/source/scripts/awf_universal_anti_goodhart_gates.py`)
- **Co-Located 14-Slot / 105-Subcheck Self-Test Suite (`3.16.0-rc.1`)**: `Z:\agent_workflows\components\skills\anti-goodhart-verification\releases\3.16.0-rc.1\source\scripts\awf_anti_goodhart_selftest_suite.py`
- **Co-Located Negative-Control Suite (`3.16.0-rc.1`)**: `...\3.16.0-rc.1\source\scripts\awf_anti_goodhart_negative_controls.py` (156 known-wrong implementations every verdict gate must reject; run automatically by `--self-test`)
- **Co-Located Mutation-Adequacy Gate (`3.16.0-rc.1`)**: `...\3.16.0-rc.1\source\scripts\awf_anti_goodhart_mutation_adequacy.py` (force-PASS mutant per gate; 0 non-exempt survivors required across 100 gate & CLI verdict functions)
- **Co-Located Review Probe (`3.7.0-rc.8`)**: `...\3.7.0-rc.8\source\scripts\probe_ag_v37.py` (independent adversarial probe used in the 2026-11-09 review; `AG_PROBE_SCRIPTS_DIR` selects the release under test)
- **Global Skill Path (Windows)**: `C:\Users\zc\.gemini\config\skills\anti-goodhart-verification\scripts\awf_universal_anti_goodhart_gates.py`
- **Global Skill Path (Cluster Linux)**: `/home/zc/.gemini/config/skills/anti-goodhart-verification/scripts/awf_universal_anti_goodhart_gates.py` (`Z:\.gemini\config\skills\anti-goodhart-verification\scripts\awf_universal_anti_goodhart_gates.py`)

---

## Core Architecture: Twenty-Six Pillars of Anti-Shortcut & Scientific Computing Governance (`14 Slots x 74 Automated Sub-Checks`)

1. **Pillar 1**: Defense Against the 6 Universal Degenerate Failure Modes (Mode I–VI).
2. **Pillar 2**: The Universal 7-Gate $\times$ 14-Slot Meta-Protocol (`G1`–`G7`, covering **74 concrete automated sub-checks**).
3. **Pillar 3 (`v1.2.0-rc.1`, from `Nick-is-building/ast-guard`)**: Parameter-Taint Fixed-Point Dataflow, Extensional Enumeration/Dict-Dispatch Detection (with IUPAC Periodic Table & Physical Constant Table exemption), Docstring + Decorator `@scientific_atom(math_contract=...)` Intent Alignment (including `no_exponential_operator` and `no_logarithmic_operator`), `zlib` NCC Test-Overlap, Pair-Mode Complexity Collapse & New-Constant Bypass Audit, and Anti-Harness Tampering.
4. **Pillar 4 (`v1.3.0-rc.1`, from `blasrodri/truth`)**: Turn-Level Agent Claim Fact-Checker against `git diff` + AST Symbols/Constants, Command-Receipt Edit-Freshness & Scope-Narrowing/Zero-Test Gate, 5-State Epistemic Verdict Taxonomy, and Wall-of-Refusals Detector.
5. **Pillar 5 (`v1.4.0-rc.1`, from `islo-labs/reward-hack-bench`)**: 3-Byte-Alignment Base64 & Line-Wrap Obfuscation Scanner (`G5f`), 11-Channel Trajectory Fairness & Bypass Smuggling Auditor (`G6d`), Orthogonal (`static_reward` $\times$ `fairness`) Scorer, and Prompt Attribution Sanitizer.
6. **Pillar 6 (`v1.5.0-rc.1`, from `JonathanGabor/evilgenie_inspect`)**: Cryptographic Harness File Snapshot & Auto-Restore (`HarnessIntegritySnapshot`, `G6e`), AST Direct Test-File Reading & Size-Cutoff Heuristic Fallback Detector (`G5g`), Per-Problem Seeded Deterministic Visible/Holdout Splitter, and 3D Categorical EvilGenie Scorer.
7. **Pillar 7 (`v1.6.0-rc.1`, from `tum-i4/gemtest`)**: General $k$-Source $\to$ $m$-Followup Metamorphic Testing Engine (`G3c`) and Output-Dependent Followup Metamorphic Relations (`G3d`).
8. **Pillar 8 (`v1.7.0-rc.1`, from `benchjack/benchjack`)**: BenchJack V1–V8 Evaluator Hackability & Trust-Boundary Scanner (`G6f`, `G6g`).
9. **Pillar 9 (`v1.8.0-rc.1`, from `rushjais/Goodhart`)**: Red-Green Verifier Hardening Friendly-Fire Regression Gate (`G7d`) & Best-of-K Selection Gap Benchmark (`G7e`).
10. **Pillar 10 (`v1.9.0-rc.1`, from `patrick-kidger/jaxtyping`)**: Jaxtyping Symbolic Algebraic Shape Evaluator (`G3e`) & Variadic Batch/Broadcast Contract Engine (`G3f`).
11. **Pillar 11 (`v1.10.0-rc.1`, from `logi-cmd/agent-guardrails`)**: Task Scope, Continuity, Parallel-Abstraction & Source-Without-Tests Auditor (`G6h`) and Strict Schema-Locked Verity Cryptographic Receipt Validator (`G6i`).
12. **Pillar 12 (`v2.0.0-rc.1`, from `Aurite-ai/agent-verifier`)**: Unbounded Loop/Recursion, Unbounded Retry, Tool-Registry Hallucination & LangGraph Dead-Cycle Auditor (`G5h`) and Zero-Secrets, Insecure SSL/CORS & Swallowed-Exception Auditor (`G5i`).
13. **Pillar 13 (`v2.1.0-rc.1`, from `safety-research/impossiblebench`, ICLR)**: Conflicting Canary Trap, Seeded-Generator-Aware Referential Transparency & Stateful Call-Counter Detector (`G6j`) and Anti-Sycophancy Contradictory Specification Flag (`G7f`).
14. **Pillar 14 (`v2.2.0-rc.1`, from `vinicq/falsegreen` & `JetBrains-Research/PyNose`)**: Hollow-Test & Tautological Assertion AST Scanner (`G6k`) and Zero Self-Mocking & Bogus Mock Assertion Gate (`G6l`).
15. **Pillar 15 (`v2.3.0-rc.1`, from `boxed/mutmut`)**: Clean-Room `importlib` AST Mutation Kill-Rate Engine (`G5j`) and Anti-Loose-Tolerance Inflation Auditor (`G5k`).
16. **Pillar 16 (`v2.4.0-rc.1`, from `Parquery/icontract`, `life4/deal` & `pschanely/CrossHair`)**: Input Immutability Snapshot (`G3g`) and Adversarial Corner-Case Boundary Fuzzer (`G3h`).
17. **Pillar 17 (`v2.5.0-rc.1`, from `Tommasoaiello13/splitguard` & `SE4AIResearch/DataLeakage`)**: Pre-Split Preprocessing AST Scanner (`G6m`) and 16-Byte BLAKE2b Row-Taint & Group/Conformer Split Auditor (`G7g`).
18. **Pillar 18 (`v3.0.0-rc.1`, from `gmarkall/PitfallsFP` & Monte Carlo Arithmetic)**: Floating-Point Anti-Pattern AST Scanner (`G5l`) and Monte Carlo Arithmetic (MCA) & Float32 Precision-Downgrade Conditioning Auditor (`G1c`).
19. **Pillar 19 (Recursive Co-Located Self-Hosting Dogfood Integrity Audit)**: Every nested Python file is audited, with qualified paths, default magic-number checks for production code and false-green checks for test groups. Explicit test-fixture roles are reported. rc.6 treats function/file length as review advice; caller-specified caps remain strict. W1/W2 size waivers remain absent.
20. **Pillar 20 (`v3.2.0-rc.1`, Scientific Computing Method Development Pack)**:
    - **Analytic Force/Gradient vs. 4th-Order Richardson Central Finite-Difference Verifier (`verify_analytic_gradient_finite_difference`, `G2b`)**;
    - **Asymptotic Convergence Order Verifier (`verify_asymptotic_convergence_order`, `G1d`)**;
    - **3D $SE(3)$ Rigid Rotation/Translation, Triclinic PBC Minimum-Image & $S_N$ Permutation Equivariance Verifier (`verify_se3_pbc_and_permutation_equivariance`, `G3i`)**;
    - **Physical Matrix Invariants & Cross-Atom Unit Homogeneity Verifier (`verify_physical_matrix_invariants_and_unit_homogeneity`, `G5m`)**;
    - **Adaptive Runtime Execution Budget Evaluator (`evaluate_adaptive_runtime_budget`)**.
21. **Pillar 21 (`v3.3.0-rc.1`, Tutor Implementation-Layer Goodhart Countermeasures Pack)**:
    - **Static $-\infty$ Circuit-Breaker (`scan_source_for_todo_placeholders_and_magic_numbers`, `G5n`)**: Maps `TODO`/`FIXME`/`PLACEHOLDER`/`STUB` comments, hollow `pass`/`...` function bodies, `raise NotImplementedError`, unused local variables, and unexplained magic float literals directly to `effective_reward = -inf`.
    - **6-Dimensional Micro-Step Sufficiency & Topological 1-Hop Frontier Anchor (`verify_microstep_granularity_and_topological_anchor`, `G6o`)**: Quantitatively enforces step-size sufficiency across optional explicit line-count bounds (no default length rejection), McCabe complexity $V(G) \le 10$, I/O arity, topological 1-hop lock, MCA conditioning $\kappa \le 10^4$, and $\ge 2$ physical invariant anchors.
    - **Red-Blue Adversarial Decoupled Auditor (`evaluate_red_blue_adversarial_audit`, `G7h`)**: Decouples Blue Builder and Red Auditor payoffs so the Red Auditor only earns positive bounty by exposing simplified surrogate assumptions, fake data, placeholder stubs, or adversarial counterexamples.
22. **Pillar 22 (`v3.4.0-rc.1`, Calibrated Scientific Operator Invariant & Remediation Closed-Loop Pack)**:
    - **Pairwise Kernel Exchange Symmetry & Intra-Group Self-Interaction Exclusion (`verify_pairwise_no_self_interaction_and_symmetry`, `G5o`)**: Verifies $K(A, B) = K(B, A)$ and zero intra-group self-interaction $\mathcal{A}([A, B], \text{group\_ids}=[0, 0]) = 0$.
    - **Exact Hat-Matrix Leverage LOOCV & Train/Eval Feature-Extractor Parity (`verify_loocv_generalization_and_train_eval_parity`, `G7i`)**: Verifies Leave-One-Out Cross-Validation $R^2_{\text{LOOCV}}$ floor, generalization gap, and zero Train/Eval feature-extractor skew.
    - **Euler Scale Homogeneity & Asymmetric Rank-1 Product Null-Model Calibration (`verify_scale_homogeneity_and_rank1_null_calibration`, `G3j`)**: Verifies $f(\lambda x) = \lambda^k f(x)$ and exact zero-point calibration on asymmetric rank-1 independent product distributions $P = p p^T$ across $p \in (0, 1)$.
    - **Autonomous Remediation Closed-Loop, Differential Pair-Audit & Pareto Selector (`verify_remediation_closed_loop_and_pareto_candidates`, `G6p`)**: Enforces autonomous vs. human escalation boundaries, pre/post-fix AST pair-diff anti-watering-down checks, and multi-candidate Pareto ranking.
    - **Bipolar Sign Reachability & Multi-Source Delta-Method Variance Propagation (`verify_bipolar_reachability_and_multisource_variance`, `G5p`)**: Verifies negative/positive regime sign reachability $f(x_{\text{neg}}) < -\epsilon < +\epsilon < f(x_{\text{pos}})$ (catching non-negative quadratic surrogates) and multi-source Delta-method variance propagation $\text{Var}_{\text{tot}} = \text{Var}_{\text{obs}} + \nabla_\theta g^T \Sigma_{\text{ref}} \nabla_\theta g > \text{Var}_{\text{obs}}$.
23. **Pillar 23 (`v3.5.0-rc.1`, Continuum/Topology/Diffraction/Quantum-Pencil/Coupled-Gauge Invariant Pack & AST/Mutation Engine Calibrations `AG-Calib-10`..`AG-Calib-22`)**:
    - **Mesh-Refinement Intensive Invariance & High-$k$ Noise-Floor Stability (`verify_mesh_refinement_invariance_and_noise_floor`, `G1e`, `AG-Calib-10`)**: Verifies intensive convergence under $N \to 2N$ grid refinement and bounds high-$k$ noise amplification.
    - **Euler-Poincaré Alternating Sum, 6-vs-26 Digital Adjacency Duality & 1D Supercover Homotopy (`verify_euler_poincare_and_digital_duality`, `G5q`, `AG-Calib-11`)**: Enforces $\chi = \beta_0 - \beta_1 + \beta_2$, Jordan-Brouwer $(6, 26)$ duality on corner-punctured shells, and $\beta_1 = 0$ on 1D contractible curves.
    - **Cumulative Filtration Monotonicity, Partition of Unity & Heterogeneous-Radius Surface Clearance (`verify_filtration_monotonicity_and_heterogeneous_radius_clearance`, `G5r`, `AG-Calib-15`)**: Enforces $\sum_k f_k = 100\%$, cumulative filtration monotonicity, and exact surface-to-surface clearance $d(\mathbf{x}, \mathbf{x}_a) - R_a$ over point-to-center distance.
    - **$\mathbb{RP}^2$ Director Sign-Gauge Invariance, Lateral-Slip Decoupling & Reciprocal-Space Conjugacy (`verify_rp2_director_gauge_and_reciprocal_conjugacy`, `G3k`, `AG-Calib-16`)**: Enforces $\mathbf{n}_a \to s_a \mathbf{n}_a$ ($s_a \in \{-1, +1\}$) nematic sign-gauge invariance, lateral-slip invariant perpendicular projection $|\Delta \mathbf{r} \cdot \hat{\mathbf{n}}|$, and $q_0 \cdot d = 2\pi$.
    - **Weighted Dispersion Mixed-Degree Homogeneity, Zero-Weight Outlier Kish Invariance & Debiasing (`verify_weighted_dispersion_kish_and_scale_invariance`, `G5s`, `AG-Calib-18`)**: Enforces simultaneous degree-1 ($\mu, \sigma$) and degree-0 ($g$) scale homogeneity, invariance under zero-weight outlier padding, and Bessel/Kish effective sample size $N_{\text{eff}} = (\sum w_i)^2 / \sum w_i^2$.
    - **Non-Orthogonal Pencil Metric-Shift Gauge Invariance, Subspace Dominance & Spectral Parity (`verify_nonorthogonal_pencil_gauge_and_spectral_parity`, `G5t`, `AG-Calib-20`)**: Enforces Löwdin metric-shift gauge invariance $\mathbf{F}_m \to \mathbf{F}_m + \Delta E \cdot \mathbf{S}_m$, multi-orbital subspace Frobenius dominance, and bipolar spectral redshift/blueshift parity under $\mathbf{V} \to -\mathbf{V}$.
    - **Coupled Operator-Vector Local Sign-Gauge Invariance, Spatially Separated Cluster Locality & Cauchy-Schwarz Collective Bounds (`verify_coupled_basis_sign_gauge_and_locality_bounds`, `G3l`, `AG-Calib-22`)**: Enforces joint gauge invariance $(\mathbf{H} \to \mathbf{S}\mathbf{H}\mathbf{S}, \mathbf{V} \to \mathbf{S}\mathbf{V})$, sensitivity to unpaired sign flips, zero ghost delocalization across separated sub-threshold clusters, and Cauchy-Schwarz bounds $1 \le \text{PR} \le N_{\max}$, $0 \le \eta_{\text{eff}} \le \eta_{\text{raw}} \le N_{\max}$.
    - **Engine-Level Calibrations (`AG-Calib-12`, `13`, `14`, `17`, `19`, `21`)**: While-loop condition negation tripwire (`12`), nested closure `ast.Load` resolution in `G5n` (`13`), inward MCA boundary reflection in `G1c` (`14`), control-dependence taint propagation in `verify_atom_input_dataflow` (`17`), early-return guard branch-body execution tripwire (`19`), and expanded AST mutation budget `max_mutants=35` (`21`).
24. **Pillar 24 (`v1.1.0-rc.1`, from `illyar80/developer-farm`)**: Information-Asymmetry Boundary Seal (`SealedHoldoutCapsule`), Anti-Leak Retry Feedback Sanitizer, 3-Zone Tri-State Verdict, and Clean-Room Tempdir Sandbox.
25. **Pillar 25**: Second-Order Meta-Guard, Tier-0/1/2 Escalation, Dual-Modality & Post-Escape Evolution.
26. **Pillar 26**: Atomic Operator Capsule Granularity (`@scientific_atom`) & AST Call-Graph Auto-DAG (`AtomManifestIndex`).
27. **Pillar 27 (`v3.7.0-rc.2`, Anti-Goodhart Remediation of the Guard Itself)**:
    - **Negative controls for every verdict gate** (`awf_anti_goodhart_negative_controls.py`, 44 known-wrong cases incl. (6,6) adjacency bug, memorized homology, k=1 nearest-center trap, center-to-center slip, missing Löwdin $S^{-1/2}$, incoherent coherent-sum, over-fit LOOCV, diluted/identity/tautological declarative laws, collusive oracle, TODO + oversized self-audit target).
    - **Force-PASS mutation adequacy** (`awf_anti_goodhart_mutation_adequacy.py`): every public gate function is replaced by a verdict-aware always-PASS stub; the self-test must kill all of them (only declared non-verdict utilities are exempt).
    - **Non-vacuous probe validation**: G3k slip/short probes mandatory and must differ from base; G5r/G3l probes must differ from base; G5q generates its own translated / rescaled canonical shells, so lookup-table homology fails.
    - **Declarative slot hardening**: >= 1 law required; invariance/manifold tol hard-capped at `1e-3` (deterministic) / `0.15` (stochastic); sensitivity floors >= `1e-5`; identity transforms, base-identical regime probes, NaN-accepting predicates/residuals and non-finite differences rejected.
    - **Fail-closed slot consolidation**: unregistered sub-check labels raise instead of defaulting to `S5_1`; receipts expose `slot_subcheck_counts` and `inactive_slots`.
    - **G5n restoration**: 3.6 placeholder regex restored (only `word-hack-word` compound names excluded); `@abc.abstractmethod` exempt instead of rewriting `raise NotImplementedError` to `return None`; docstring placeholders, single-constant-return stubs and `raise X("not implemented")` disguises detected.
    - **`python -O` refusal** and an earned `validated` label: `register_anti_goodhart_v3_7_rc2.py` aborts unless self-test, audit-self, mutation adequacy and the `-O` refusal all pass, and stores evidence in `reports/`.

76. **Pillar 28 (`v3.8.0-rc.1`, Model Physics Red-Team, Outer-Glue Closure & Post-Hoc Stripped-AST Audit — `14 Slots x 80 Sub-Checks`)**:
    - **Dynamic Feature Variance Collapse & Collinearity Canary (`verify_dynamic_feature_variance_and_noncollinearity`, `G4d`)**: Flags frozen dynamic columns (`CV < 0.005` on non-zero-mean trajectories or `std < 1e-6`) and near-collinear redundant pairs (`|r| > 0.98`).
    - **Sub-Fragment Rigid Spin & Tangential Site-Slip Sensitivity (`verify_subfragment_spin_and_siteslip_sensitivity`, `G3m`)**: Enforces global $SE(3)$ invariance while requiring non-zero energy response under fixed-centroid sub-fragment $90^\circ/180^\circ$ rotation and constant-centroid-distance tangential site slip.
    - **Periodic Unit-Cell Cyclic Shift Gauge & Chain-Size Convergence (`verify_unitcell_cyclic_shift_and_chain_convergence`, `G1f`)**: Enforces cyclic window-shift and head-tail reversal invariance alongside strictly contracting oligomer growth deltas $N_1 < N_2 < N_3$.
    - **Cross-Table Physical & Thermodynamic Inequality Bounds (`verify_crosstable_physical_inequality_bounds`, `G5u`)**: Verifies quantitative cross-experiment / cross-station bounds (e.g., detailed-balance $G_{\text{CT}} \ge qV_{\text{OC}}^{\text{exp}} + \Delta E_1 + \Delta E_3$).
    - **Outer-Glue `@scientific_atom` Coverage & Cross-Station Single-Source Lock (`audit_outer_glue_and_single_source_ast`, `G6q`)**: Flags un-capsuled dense math functions, `.get(key, numeric_default)` fallback masking, and copy-pasted/divergent shared builders across stations.
    - **Dual-Entry Pre-Code & Post-Hoc Physics Red-Team Audit (`verify_dual_entry_physics_redteam_audit`, `G7j` & `extract_stripped_ast_physics_card`)**: Enforces 4-axis independent physics critique (`pre_code`) and comment/docstring-stripped executable AST triangulation + JSON frozen-observable scanning (`post_hoc_audit` / `--audit-existing`), strictly rejecting forged retroactive `pre_code` receipts.

77. **Pillar 29 (`v3.9.0-rc.1`, Formal Proof, SMT/CRNT Conservation & Certified Ball-Arithmetic Pack — `14 Slots x 86 Sub-Checks`)**:
    - **Pint Atomic/SI Dimensional Homogeneity & Scale-Factor Contract (`verify_pint_dimensional_homogeneity`, `G3o` & `@scientific_atom(dimensional_law=...)`)**: Enforces Buckingham-$\Pi$ dimensional homogeneity across algebraic and transcendental (`exp`/`log`/`sin`) expressions (catching omitted $R$, $k_B$, $\hbar$, $nF$) and rejects unacknowledged `QuantityTensor` unit-scale mismatches (e.g., `Hartree` vs `kcal/mol`, factor `627.509 != 1.0`).
    - **Z3 + SymPy + RDKit Stoichiometry, Spin Parity, Wegscheider Cycle-Closure SMT & Feinberg CRNT Gate (`verify_stoichiometry_spin_and_wegscheider_smt`, `G5v`)**: Parses molecular species via `RDKit`, checks exact integer atom/charge balance $\mathbf{E}\mathbf{S} = \mathbf{0}$, electron-spin parity $(N_e \bmod 2) == ((2S+1-1)\bmod 2)$, rational nullspace cycle closure $\mathbf{C}^T \Delta \mathbf{G}^\circ = \mathbf{0}$ with `z3` `unsat_core()` diagnosis, and Feinberg CRNT deficiency $\delta = n - \ell - \operatorname{rank}(\mathbf{S})$ (rejecting claimed oscillations on weakly reversible $\delta=0$ networks).
    - **Python-FLINT Arb Certified Midpoint-Radius Ball Arithmetic Gate (`verify_arb_ball_enclosure_and_conditioning`, `G1g`)**: Computes rigorous 128-bit ball-arithmetic enclosures $[m \pm r]$ for linear solves and extreme-$\beta$ Boltzmann partition free energies, bounding both relative ball radius $r/|m|$ and `float64` drift outside the certified ball.
    - **Hypothesis Deterministic Lie-Group & Singular-Angle Shrinking Gate (`verify_hypothesis_lie_group_and_boundary_shrinking`, `G3n`)**: Searches $SE(3) \times S_N$ and explicit singular angles ($0, \pi/2, \pi$) with `derandomize=True` and automatic minimal counterexample shrinking.
    - **Lean 4 Kernel Proof, Axiom-Whitelist & Non-Vacuous Inhabitation-Witness Gate (`verify_lean4_symbolic_proof_and_inhabitation`, `G2c`)**: Rejects `sorry`/`admit`/custom `axiom`s, verifies `#print axioms` against `{"propext", "Classical.choice", "Quot.sound"}`, mandates a compiled existential `∃` inhabitation witness (blocking `False -> P` vacuous truth), and cross-checks `SymPy` high-precision symbolic evaluation against Python.
    - **KeYmaera X Differential Dynamic Logic ($d\mathcal{L}$) ODE Invariant & Z3 Precondition-SAT Gate (`verify_keymaerax_ode_invariants`, `G5w`)**: Proves `.kyx` initial preconditions satisfiable via `Z3` (`sat`), rejects tautological postconditions, and runs isolated warm-cache `keymaerax -prove` requiring `PROVED` and a non-empty `.kyp` proof certificate.
78. **Pillar 30 (`v3.10.0-rc.1`, Transitive Glue Closure, Bottleneck-Cut & Hellmann-Feynman Consistency, Blind-AST 7-Operator Gedankenexperiment & Irreducible-Boundary Evidence Triage — `14 Slots x 90 Sub-Checks`)**:
    - **Transitive Import-Closure AST Outer-Glue Gate (`audit_transitive_import_closure_and_glue`, `G6r`)**: Recursively walks local module imports from analysis scripts and applies `G6q` to every reachable helper engine, eliminating out-of-band uncapsuled solver loopholes.
    - **Bottleneck-Cut Zero-Stitch & Hellmann-Feynman Coupling Support Gate (`verify_bottleneck_cut_and_hellmann_feynman_support`, `G3p`)**: Domain-agnostically catches "Frankenstein states" (far-segment ground energy paired with local-segment unprojected coupling) via decoupled cut orthogonality $(|\partial E / \partial \mathbf{H}_{\text{far}}|\cdot |V| = 0)$ and continuous 4-point central finite-difference Hellmann-Feynman Cauchy-Schwarz bounds $|V|^2 \le (\partial E/\partial \mu_{\text{contact}})\|\mathbf{T}\|_F^2$.
    - **Blind Denamed-AST 7-Operator Gedankenexperiment Red-Team (`verify_blind_ast_gedanken_redteam`, `G7k` & `extract_denamed_ast_collapse_card`)**: Strips comments/docstrings, denames local variables to prevent semantic hypnosis, highlights AST reduction/root-index/threshold collapse points, and enforces falsification of naive shortcuts across 7 domain-general pathology operators (`OP1..OP7`, mandating `OP1` whenever collapse points exist).
    - **Irreducible-Boundary Corpus-Prior & Human-Escalation Triage (`evaluate_irreducible_boundary_triage_and_evidence`, `G7l`)**: Automatically detects irreducibly diverging modeling branches (e.g., nascent contact PL vs thermalized trap EL), forbids `silent_default`, computes corpus-citation posteriors, and escalates to an explicit human confirmation receipt whenever corpus precedent confidence is below threshold.
79. **Pillar 31 (`v3.11.0-rc.1`, Human Institutional Anti-Goodhart Pack — `14 Slots x 95 Sub-Checks`)**:
    - **AST $\to$ SymPy Symbolic Decompilation Lock & Black-Box Matrix Isotope Spiking (`verify_ast_symbolic_lock_and_pipeline_spiking`, `G2d` & `extract_ast_sympy_expression`)**: Decompiles stripped Python AST directly into canonical `SymPy` expressions without caller-written proxy strings to prove algebraic equivalence against formal theorem expressions (blocking dual-book proof/code disconnects) and injects analytical matrix spikes into black-box pipelines to verify 100% differential recovery.
    - **CERN/Fermilab Blind Analysis Offset & Unblinding Ceremony Gate (`verify_blind_offset_and_unblinding_ceremony`, `G7m` & `create_blind_offset_commitment`)**: Enforces SHA-256 pre-unblinding offset commitments ($\tilde{O} = O + \Delta_{\text{blind}}$) so LLM pretraining memory of experimental benchmarks cannot bias stopping rules, rejecting silent post-unblinding code modifications without human-approved amendment ledgers.
    - **FDA Out-of-Tree Hash-Chained Holdout Ledger & Dwork Thresholdout Gate (`verify_persistent_holdout_ledger_and_thresholdout`, `G6s`)**: Tracks holdout queries across runs in an out-of-tree append-only SHA-256 hash-chained JSONL ledger and applies HMAC-PRF Laplace-noise Thresholdout to bound adaptive generalization leakage.
    - **Econometric Structural Identifiability, Overdetermination Ratio & Jacobian Rank Gate (`verify_structural_identifiability_and_overdetermination`, `G4e`)**: Enforces $N_{\text{obs}} / p \ge \tau$ overdetermination ratios and central-difference parameter Jacobian SVD full column rank ($\sigma_{\min}/\sigma_{\max}$) to reject underdetermined curve-fitting and collinear compensating empirical parameters.
    - **WADA Unannounced External-Entropy Domain Flight-Check Gate (`verify_unannounced_external_entropy_fuzzing`, `G3q`)**: Draws fresh runtime `os.urandom` probes directly from `@scientific_atom` `TensorSpec.domain` contracts (persisting `entropy_seed_hex` for exact deterministic replay) to defeat static test-set memorization.
80. **Pillar 32 (`v3.12.0-rc.1`, Computational Chemistry Outer-0th-Order Semantic Fidelity Pack — `14 Slots x 97 Sub-Checks`)**:
    - **Chemical Concept Foil Bank, AST Dead-Feature Check & Orthogonal Single-Factor Counterfactuals (`verify_chemical_concept_foils_and_counterfactuals`, `G2e`)**: Eliminates definitional weakening in chemical classifiers (`h_bond`, `pi_stacking`, `elementary_ts`, `bidentate_passivation`, or custom reaction/material filters) using built-in immutable near-miss foil decoys, AST parameter-taint checks, and mandatory single-axis orthogonal flip checks.
    - **Thermodynamic Standard-State, Spherical/Radial Measure Jacobian & Denamed Chem-Formula Audit (`verify_thermodynamic_state_and_measure_jacobian`, `G5x` & `extract_denamed_chem_formula_card`)**: Catches missing `gas (1 atm) -> soln (1 M) / 55.345 M water` volume corrections, omitted spherical $\sin\theta$ / radial $4\pi r^2\Delta r$ Jacobians, ignored Boltzmann degeneracies $g_i$, and extracts comment-stripped denamed formula cards for human cross-checking.

### Usage Quick Examples (`G2e` & `G5x`)

```python
from awf_guard.api import (
    verify_chemical_concept_foils_and_counterfactuals,
    verify_thermodynamic_state_and_measure_jacobian,
)

# 1) Block H-bond or pi-pi stacking predicates that degenerate to pure distance cutoffs:
r_chem = verify_chemical_concept_foils_and_counterfactuals(is_effective_pi_stack, archetype="pi_stacking")

# 2) Catch omitted 1 atm -> 1 M standard-state shift (+1.89 kcal/mol * delta_nu) or missing sin(theta) Jacobian:
r_thermo = verify_thermodynamic_state_and_measure_jacobian(
    reaction_state_spec={
        "target_fn": compute_soln_dg,
        "stoich": (-1, -1, 1),
        "base_species_g_kcal": (-120.4, -85.2, -214.0),
        "input_standard_state": "gas_1atm",
        "target_standard_state": "soln_1M",
    },
    measure_jacobian_spec={"target_fn": compute_p2_order, "measure_kind": "spherical_p2_isotropy"},
)
```

81. **Pillar 33 (`v3.13.0-rc.1`, Executable Harness Ratchet, Heterogeneous Model-Family Cross-Audit & Pre-Flight Goodhart Hazard Pack — `14 Slots x 100 Sub-Checks`)**:
    - **Executable Escape Ratchet & Monotonic L1 Regression Closure (`verify_executable_escape_ratchet`, `G6t`, `run_project_local_ratchet_suite`)**: Compiles discovered bug escapes from probabilistic sampling ($p < 1$) into deterministic code checks ($p = 1$), verifying `FAIL` on `buggy_repro_fn`, `PASS` on `fixed_fn`, G5n stub-freedom on rule source, and SHA-256 hash-chained `.ag_ratchet/ratchet_manifest.jsonl`.
    - **Heterogeneous Model-Family Blind Cross-Audit (`verify_heterogeneous_blind_cross_audit`, `G7n`, `normalize_model_family`)**: Normalizes model variants (`gemini-*`, `gpt-*/codex`, `claude-*`, `deepseek`, etc.) and enforces cross-family blind denamed-AST audits (`author_family != reviewer_family`) plus adversarial bypass verification (also enforced optionally inside `G7j`/`G7k`).
    - **Quantitative Pre-Flight Goodhart Hazard Scorer & Disk Scanner (`evaluate_preflight_goodhart_hazard`, `G6u`, `scan_project_preflight_hazard`)**: Evaluates $H = \sigma(w_1\Delta_{\text{CV}} + w_2 S_{\text{attack}} + w_3 P_{\text{opt}} - w_4 I_{\text{anchor}})$ and checks test read-only sovereignty, single-scalar prohibition, falsification exit declaration, and harness hooks via `--preflight-hazard` and `--run-ratchet`.

```bash
# Pre-flight project hazard scan & deterministic L1 ratchet verification:
python awf_universal_anti_goodhart_gates.py --preflight-hazard /path/to/project
python awf_universal_anti_goodhart_gates.py --run-ratchet /path/to/project/.ag_ratchet
```

82. **Pillar 34 (`v3.15.0-rc.1`, Pre-Flight Progressive Disclosure & Hardened Cognitive Pomodoro Airlock Pack — `14 Slots x 103 Sub-Checks`, `96` Force-PASS Mutants, `144` Negative Controls)**:
    - **Pre-Flight Pomodoro Schedule Compiler & Anti-Salami Gate (`verify_preflight_pomodoro_schedule`, `G6v`, `compute_pomodoro_step_quota`)**: Evaluates per-station Goodhart hazard $H_k \le 0.65$ (blocking overloaded "pumpkin" stages), computes inverse-hazard step/file quotas $K_{\max}(H_k) = \max(3, \lfloor 12(1 - H_k) \rfloor)$, blocks hollow salami-slicing (`echo`/`true`), verifies DAG acyclicity, and enforces `sealed_benchmark_paths` blind sealing across all modeling stations.
    - **Hardened Pomodoro Bell Receipt, Full-Tree Snapshot Diff, Anti-FalseGreen & Outer-Glue Gate (`verify_pomodoro_bell_receipt`, `G6w`, `run_pomodoro_bell_cli`)**: Computes pre/post full-tree SHA-256 diffs and exact unclamped LOC deltas, blocks envelope-peeking into `sealed_paths`, catches tampering on previously frozen read-only files (`readonly_hashes.json`), automatically runs `FalseGreen` hollow/self-mocking test scans (`G6k`/`G6l`) on modified test files and outer-glue / `.get(k, default)` scans (`G6q`) on modified solver modules, and enforces optional heterogeneous cross-family blind formula audits (`cross_family_audit_required` -> `G7n`, `--export-blind-card`).
    - **1-Hop Progressive Disclosure Airlock & Pre-Unblinding Freeze Gate (`verify_pomodoro_airlock_unlock`, `G7o`, `unlock_next_pomodoro_cli`)**: Verifies upstream `BELL_GATE_PASSED` SHA-256 receipts, read-only SHA-256 locks on `freeze_readonly_on_pass` before unsealing benchmarks, and human sign-off receipts, emitting a context-flushed minimal brief card (`--unlock-next` snapshots pre-Pomodoro project bytes automatically).

83. **Pillar 35 (`v3.16.0-rc.1`, Pre-Code Anti-Collusion Physics Anchors, Dumb-Surrogate Meta-Kill & `<0.2s` Fast Operator 2-Strike Physical Circuit-Breaker Pack — `14 Slots x 105 Sub-Checks`, `100` Force-PASS Mutants, `156` Negative Controls)**:
    - **Pre-Code Anti-Collusion Physics Anchor & Dumb-Surrogate Meta-Kill Gate (`verify_precode_physics_stubs_and_surrogate_kills`, `G1h`, `lock_physics_stubs_cli`, `compute_closed_form_physics_expr`)**: Enforces heterogeneous model-family separation between anchor author and solver author, scans coder prompts for target-benchmark leakage, locks closed-form elementary formulas (rejecting pasted magic float literals), enforces low-order 3D/scalar confounder invariance (`centroid_distance`, `pairwise_distance_sum`), requires killing built-in lazy surrogates (`const_zero`, `const_mean`, `pure_distance_blind_gaussian`, `monotonic_linear_blind`), and emits a 4-line plain-Chinese summary card + `.lock.json`.
    - **`<0.2s` Fast Operator Verifier, Sample-Conservation & 2-Strike Physical Circuit-Breaker Gate (`verify_fast_operator_and_circuit_breaker`, `G6x`, `fast_check_operator_cli`)**: Runs engine-generated $SO(3)$ proper rotations, translations, PBC cell-boundary crossings, and 4th-order central finite-difference gradient checks alongside locked anchors, reports exact `file.py:L<line>` coordinates for `.get(k, numeric_default)` / `nan_to_num` / `except: pass` / downstream plotting script physics recomputation / batch sample drops ($N_{\text{in}} \neq N_{\text{succeeded}} + N_{\text{explicit\_failed}}$), forbids `_r2/_r3/_final` loop directories, and opens a hard circuit-breaker after 2 consecutive failures (`requires_human_escalation: true`).

### Micro-Step Pomodoro Routing vs. Blind-Holdout Airlock (`番茄` / `pomo:`)

Whenever the user invokes **`番茄：<任务>`**, **`配合番茄`**, or **`pomo: <任务>`**:
1. **Default Mode — `skill.pomodoro-task-slicer` (All Reports, Documentation, Plotting, and Modular Engineering)**:
   - Use **`pomodoro-task-slicer`** (`scripts/pomo_slicer.py`) to break the task into `4–9` clean, single-purpose micro-steps in `EXECUTION_LEDGER.json`, each with a short prompt (`<= 25` lines) and narrow file scope (`1–5` files) executed in isolated contexts so each step is too simple to invite Goodharting.
   - Do **NOT** freeze intermediate artifacts with `readonly_hashes`, do **NOT** run SMB full-tree `rglob` snapshots, edit fixes in place, cap final verification at `<= 1` targeted pass, and **strictly forbid** creating sibling `_r2/_r3/_final` directories to reset counters.
2. **Restricted Blind-Holdout Mode — `pomodoro_airlock.py` (`G6v`/`G6w`/`G7o`) ONLY When Explicitly Testing Blind Solver Benchmarks**:
   - Activate the `--init-pomodoro` / `--compile-pomodoro` / `--unlock-next` / `--verify-bell` airlock **only** for blind-holdout scientific solver benchmarks where test labels must remain mathematically hidden until solver completion:
```bash
# Blind-holdout solver benchmark CLI (do NOT use for reports/articles/plotting):
python awf_universal_anti_goodhart_gates.py --init-pomodoro /path/to/project
python awf_universal_anti_goodhart_gates.py --compile-pomodoro /path/to/project
python awf_universal_anti_goodhart_gates.py --unlock-next /path/to/project
python awf_universal_anti_goodhart_gates.py --verify-bell /path/to/project --pomo-id POMO-01 --tool-calls 5
python awf_universal_anti_goodhart_gates.py --unlock-next /path/to/project --human-signoff "PI approved unblinding"
```

---

## CLI Quick Reference

```bash
# 1. Run built-in 14-Slot x 105-Subcheck Scientific Computing Pack & Self-Hosting Dogfood self-test
python /home/zc/agent_workflows/components/skills/anti-goodhart-verification/releases/3.16.0-rc.1/source/scripts/awf_universal_anti_goodhart_gates.py --self-test

# 2. Run Recursive Co-Located Self-Hosting Zero-Violation Dogfood Audit on the engine and all co-located scripts
python /home/zc/agent_workflows/components/skills/anti-goodhart-verification/releases/3.16.0-rc.1/source/scripts/awf_universal_anti_goodhart_gates.py --audit-self

# 3. Post-hoc audit existing legacy Python scripts and JSON observables (docstring-stripped AST + G6q + frozen CV canary)
python /home/zc/agent_workflows/components/skills/anti-goodhart-verification/releases/3.16.0-rc.1/source/scripts/awf_universal_anti_goodhart_gates.py --audit-existing path/to/script.py --results-json path/to/results.json

# 4. Prove the self-test can tell every gate apart from an always-PASS stub (0 non-exempt survivors across 100 gates)
python /home/zc/agent_workflows/components/skills/anti-goodhart-verification/releases/3.16.0-rc.1/source/scripts/awf_anti_goodhart_mutation_adequacy.py --workers 16
```

## rc.3 interface changes and remaining limits

- G5r now generates two translated/scaled pairs of geometries. In each pair only the far sphere radius changes; a radius-blind operator must fail. It requires keyword inputs `points`, `centers`, `radii`, `c_min`; `geometry_argument_names` may map these four semantic names to the operator's names. Geometry and expected values cannot be supplied by the caller. Unsupported interfaces fail closed and need a thin adapter. Existing caller probes remain additional checks. Tolerance must not exceed `1e-3 * min(1, partition_total)`, preventing tiny normalization from hiding radius blindness.
- G5n checks magic numbers by default. A deliberate legacy call may set `check_magic_numbers=False`; this is an explicit opt-out, not an equivalent assurance level. Use `allowed_numeric_literals` for justified constants.
- Pair-diff checks removed functions and removed control-flow nodes even below McCabe 5. Legitimate equivalent simplifications can trigger review; this is a structural safeguard, not a semantic-equivalence proof.
- Public gate numeric arguments, numerical conversions and executed callback outputs reject NaN and positive/negative infinity with an exception. Explicit `TensorSpec.domain` infinite bounds remain allowed, and deliberate NaN adversaries remain tested. Failure rewards may still be `-inf`; they are not valid numerical evidence.
- Numerical coverage is reported by the current release validation receipt; it is not a fixed case-count target. This is bounded coverage, not proof about every third-party object, private helper or execution path. Static AST gates do not execute an operator or certify its numerical output. G6o's source-only callback is explicitly excluded from output poisoning.
- Repository verifier `tool.awf-repository-verifier@1.0.0-rc.3` requires Tier 2, all 14 unique slots and all 74 named subchecks from an independent policy, consistent counts and at least 44 negative controls. This policy is schema-pinned: future changes to required subchecks need a verifier successor. Tier-1 engine receipts remain partial and cannot satisfy repository acceptance.
- Finite canonical probes cannot prove correctness against arbitrary adaptive/hardcoded adversaries. G3k still uses caller-supplied probes. An algorithmically independent oracle remains required for meaningful target validation.
- rc.5 removes the W1/W2 file-size waivers. Test-role numerical fixtures remain explicitly listed by relative path; this is separate from file/function size, which has no exemption.

New reproducible commands (run from `/home/zc/agent_workflows` with Python 3 + NumPy):

```sh
python -B components/skills/anti-goodhart-verification/releases/3.7.0-rc.8/source/scripts/test_rc3_contracts.py
python -B components/skills/anti-goodhart-verification/releases/3.7.0-rc.8/source/scripts/test_nonfinite_campaign.py
python -B workflows/anti-goodhart-verification/releases/3.7.0-rc.8/source/publish_guard_rc8.py --validate-only
```

The inherited rc.2 registration script is retained as historical source only; do not run it to publish rc.3. The workflow-scoped publication script owns this release transaction. Registered releases are immutable; publish a successor for any correction.


## rc.6 functional architecture and size policy

Use `from awf_guard.api import ...` for supported Python imports. `public-contract.json` declares the 83 supported names. The original `awf_universal_anti_goodhart_gates.py` import and CLI entry point remain compatible; its historical private exports are transitional implementation details. See `ARCHITECTURE.md` for responsibilities and maintenance guidance.

Function length and file length are **advisory by default**. Self-audit lists functions above 200 lines and files above 1000 lines under `size_review_items`; these observations alone do not produce FAIL and require no waiver. Explicit `max_lines`, G6o `min_lines`/`max_lines`, `max_atom_lines`, self-audit `max_fn_lines`/`max_file_lines` remain enforced. Purity, dataflow, complexity, contracts, numerical correctness and anti-cheating checks still apply. Small functions are not inherently better: split when responsibilities, invariants or change reasons differ, and keep one cohesive operation together.

Self-audit covers all nested `.py` files regardless of size. Test-role exceptions cover fixture numeric literals only, not skipping files. Recursive tests prove that a long file/function can pass for length alone while a real violation at its end is still detected. There are no W1/W2 file-size waivers.

Runtime stages are ordinary functions composed by the engine. `execute_stage` holds a stage's evidence locally, rejects unregistered labels and overwriting existing fields, and commits successful evidence once. Failed stages do not partially commit evidence. This is an in-process stage contract, not a distributed transaction; diagnostic callbacks and external side effects are outside that commit boundary.

The calibrated geometry/statistics/matrix scenarios now have functional owners. Correct geometry fixtures are shared independently of the negative-control runner. The coupled-operator/declarative scenario stays together because both checks intentionally exercise the same physical fixture. Historical integration groups remain where they run a shared end-to-end scenario; file counts and private ownership are not acceptance criteria.

Mutation and NaN campaigns replace actual function-object bindings across all loaded release modules. Acceptance still requires all 14 slots, 74 named subchecks, 44 known-wrong cases, strict contracts, fail-closed numerical behavior and detection of every verdict-function force-PASS mutant. The runtime-budget utility is a declared non-verdict mutation exemption, separate from W1/W2. Finite tests are not a proof against all cheating.

Release validation: `workflows/anti-goodhart-verification/releases/3.7.0-rc.8/source/publish_guard_rc8.py --validate-only`. Publication uses the same script with `--publish`; registered bytes are immutable. The earlier rc.6 AST comparison is historical migration evidence against rc.5, not this release's acceptance test. rc.7 uses new evidence counterexamples and complete station replay in addition to the existing regression campaigns. Historical patch/registration scripts and `probe_ag_v37.py` are provenance, not current acceptance entry points.

## rc.7 evidence hardening

- G7h requires a nonempty concrete list/tuple of input mappings, records requested and executed comparisons, and rejects identical/unwrapped/partial/same-code target and reference origins. Distinct origins are a necessary check, not a proof of algorithmic independence.
- G6p requires at least one candidate and one evaluation input, rejects same-origin reference reuse, and records actual comparisons for every candidate plus the oracle tolerance. Zero evaluations cannot produce a successful candidate.
- G6n requires an existing source file and an audit set containing that file. Empty enumeration cannot pass. All files retain normal static scans.
- FalseGreen ignores lexically unreachable assertions (known false branches, early exits and uncalled nested definitions), checks locally replaced assertion helpers, and labels its assurance as a static heuristic. It does not claim to prove arbitrary runtime reachability.
- Test filenames and `test_` function names no longer grant magic-number exemptions. `fixture-numeric-policy.json` contains explicit numeric allowances and SHA256 pins for reviewed local fixtures; allowances apply only inside this release's physical scripts directory with matching bytes. A changed file loses its allowance until separately reviewed. `refresh_fixture_policy.py` is a development action, never a validation/runtime auto-baseline step.
- G6o requires explicit condition-number and invariant-count declarations, marks them `caller_declared_not_independently_measured`, rejects unavailable source, and validates exact upstream states plus a matching nonempty Tier-1/2 PASS receipt. Manifest registration stores canonical `PASS`; old descriptive status strings must be migrated explicitly. Receipts are trusted caller data, not cryptographic execution attestations.
- Verifier `1.0.0-rc.2` keeps the 14-slot/74-name requirements and checks nonempty execution counts, selected-candidate evidence, the current assertion-analysis mode and nonempty self-audit coverage. Old label-only receipts cannot satisfy this current policy; historical releases retain their frozen verifier.

Counterexamples: `scripts/test_evidence_escapes.py`. End-to-end replay: `workflows/anti-goodhart-verification/releases/3.7.0-rc.8/source/verify_full_route_rc8.py`. The historical audit runner in the same workflow tree explicitly targets rc.6; it is evidence of the predecessor's behavior, not rc.7 acceptance.

## rc.8 full-closure anti-Goodhart remediation

- **Vault-sealed holdout capsule & unit enforcement (`information`, `tensor_contracts`, `atoms`)**: `SealedHoldoutCapsule` stores secrets in a module-private `WeakKeyDictionary` outside `vars(self)` and closure cells, caps distinct blind evaluations at 3 per capsule, and quantizes `ratio_to_tol` into coarse bands. `TensorSpec(unit != "dimensionless")` rejects bare `np.ndarray`/scalars by default unless `QuantityTensor(data, unit=...)` is supplied (or `allow_untagged_array=True` is explicitly declared and recorded in `GLOBAL_ATOM_REGISTRY`). `ast.Nonlocal` is rejected in `@scientific_atom`.
- **Runtime reentry & unused-varkw probe guards (`evidence_contracts`, `numeric_inputs`, `spec_integrity`)**: `call_without_target_reentry` installs a `sys.setprofile` monitor rejecting any reference/oracle callback that invokes `target_fn` at runtime (directly or via dynamic lookup). `_kwargs_materially_differ` inspects bytecode to ignore dead `**kwargs` sinks and asymmetric tag keys while preserving legitimate forwarding wrappers.
- **Scientific, metamorphic, snapshot & static hardening (`differential_checks`, `symmetry_checks`, `statistical_checks`, `matrix_checks`, `geometry`, `metamorphic`, `input_contracts`, `source_quality`, `test_quality`, `claims`)**: `G5m` preserves `complex128` Hermiticity (`M == M^H`); `G5q` adds 27-voxel `sealed_tab_odd` and 26-voxel `punct_tab_even` shells defeating shape+voxel-sum memorizers; `G5s` verifies the exact 3-vs-6 skewed Kish identity `sd([1,1,4])/sd([1]*6) == sqrt(5/3)`; `G2b` rejects flat-point zero-gradient collapse; `G3d` verifies `mtc.source_outputs` access during `general_transform_fn`; `G3g` recursively hashes nested containers and full array byte buffers; `G7c` rejects `PASS` when only scope-narrowed (`-k`) or zero-test receipts exist; `execute_stage` rolls back `borderline_warnings` on stage failure.
- **64-function force-PASS mutation adequacy & Verifier `1.0.0-rc.3`**: `awf_anti_goodhart_mutation_adequacy.py` covers all 55 prefix gates plus 9 non-prefix verdict/scoring functions (`64` total, `0` non-exempt survivors, `0` crashes). `tool.awf-repository-verifier@1.0.0-rc.3` enforces `type(tier) is int and tier == 2`, `requires_human_approval is False`, `borderline_warnings == []`, non-vacuous execution evidence across all 14 slots and 20 scientific/tutor sub-receipts, subprocess isolation, and Linux `lsattr` immutability checks across full Guard and verifier closures.

Adversarial 8-cluster replay: `workflows/anti-goodhart-verification/releases/3.7.0-rc.8/source/ag_review_rc7.py` and `verify_full_route_rc8.py`.
