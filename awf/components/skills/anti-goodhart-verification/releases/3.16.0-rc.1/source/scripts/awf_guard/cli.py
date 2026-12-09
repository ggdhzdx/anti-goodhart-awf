"""AWF Guard: cli."""
from __future__ import annotations

from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from pathlib import Path
from typing import Sequence
import argparse
import json
import sys
from .atoms import AtomManifestIndex
from .command_receipts import CommandReceipt
from .ast_structure import audit_ast_pair_diff
from .static_audit import audit_ast_path
from .benchmark import audit_benchmark_directory
from .self_audit import audit_engine_self_hosting_integrity
from .post_hoc_redteam import run_audit_existing_cli
from .pomodoro_airlock import (
    compile_project_pomodoro_cli,
    export_pomodoro_blind_card_cli,
    init_project_pomodoro_ledger,
    run_pomodoro_bell_cli,
    unlock_next_pomodoro_cli,
)
from .precode_physics_stubs import (
    fast_check_operator_cli,
    init_physics_stubs_template_cli,
    lock_physics_stubs_cli,
)
from .ratchet_and_hazard import run_project_local_ratchet_suite, scan_project_preflight_hazard
from .command_receipts import run_and_record_command_receipt
from .claims import verify_agent_turn_claims


def _run_self_test() -> int:
    """Delegate to the modular 14-Slot self-test suite (positive checks + negative controls + dogfood audit)."""
    scripts_dir = str(Path(__file__).resolve().parent.parent)
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    prev_dont_write = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        from awf_anti_goodhart_selftest_suite import run_comprehensive_54_gate_selftest
    finally:
        sys.dont_write_bytecode = prev_dont_write

    return run_comprehensive_54_gate_selftest()


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="AWF Guard: Universal 7-Gate x 14-Slot Anti-Goodhart & Self-Hosting Verification Engine (v3.16.0-rc.1)"
    )
    parser.add_argument("--self-test", action="store_true", help="Run built-in 14-Slot x 105-Subcheck positive self-test, negative controls, and Self-Hosting Dogfood audit")
    parser.add_argument("--init-physics-stubs", type=Path, help="Generate a starter pre-code physics anchor JSON template (heterogeneous Red-role authoring)")
    parser.add_argument("--operator-name", type=str, default="scientific_operator", help="Target operator function name for --init-physics-stubs")
    parser.add_argument("--lock-physics-stubs", type=Path, help="Run Gate G1h (closed-form formula + confounder lock + dumb-surrogate kill test) and write .lock.json")
    parser.add_argument("--stubs-lock", type=Path, help="Optional explicit .lock.json path for --lock-physics-stubs or --fast-check-operator")
    parser.add_argument("--coder-prompt-file", type=Path, help="Optional coder brief text file scanned for target-benchmark leakage during --lock-physics-stubs")
    parser.add_argument("--fast-check-operator", type=Path, help="Run <0.2s Gate G6x operator check (auto SO3/PBC/FD + locked anchors + exact file:line + 2-strike breaker)")
    parser.add_argument("--operator-fn", type=str, help="Function name inside --fast-check-operator script")
    parser.add_argument("--stubs", type=Path, help="Path to locked physics_stubs.json for --fast-check-operator")
    parser.add_argument("--force-fn", type=str, help="Optional analytic force/gradient function name inside --fast-check-operator script")
    parser.add_argument("--plot-readonly-script", action="append", type=Path, help="Optional downstream plotting/summary script(s) audited for single-source read-only compliance")
    parser.add_argument("--batch-summary-json", type=Path, help="Optional batch summary JSON checked for sample conservation (n_input == n_succeeded + n_explicit_failed)")
    parser.add_argument("--reset-circuit", action="store_true", help="Reset an opened 2-strike physical circuit-breaker (requires --human-signoff)")
    parser.add_argument("--preflight-hazard", type=Path, help="Scan a project directory for pre-flight Goodhart hazard score and verifier isolation")
    parser.add_argument("--run-ratchet", type=Path, help="Verify and run deterministic L1 project-local `.ag_ratchet/` regression rules")
    parser.add_argument("--init-pomodoro", type=Path, help="[Blind-holdout benchmark airlock ONLY; use pomodoro-task-slicer for docs/reports/normal tasks] Initialize blind-holdout EXECUTION_LEDGER.json")
    parser.add_argument("--force-init", action="store_true", help="Overwrite existing EXECUTION_LEDGER.json when used with --init-pomodoro")
    parser.add_argument("--compile-pomodoro", type=Path, help="[Blind-holdout benchmark airlock ONLY] Verify pre-flight Pomodoro schedule (G6v) and lock schedule_lock.json")
    parser.add_argument("--verify-bell", type=Path, help="[Blind-holdout benchmark airlock ONLY] Run end-of-Pomodoro bell gate (G6w) and record receipt")
    parser.add_argument("--unlock-next", type=Path, help="[Blind-holdout benchmark airlock ONLY] Verify 1-hop airlock & readonly freezes (G7o) and emit brief card")
    parser.add_argument("--pomo-id", type=str, help="Target Pomodoro ID (e.g. POMO-01) for --verify-bell, --unlock-next, or --export-blind-card")
    parser.add_argument("--tool-calls", type=int, default=1, help="Observed tool call count for --verify-bell")
    parser.add_argument("--human-signoff", type=str, help="Optional human reviewer sign-off note recorded on --verify-bell or --unlock-next")
    parser.add_argument("--observed-read", action="append", type=str, help="Optional file path(s) read during the Pomodoro for --verify-bell")
    parser.add_argument("--cross-audit-json", type=Path, help="Optional heterogeneous cross-family review receipt JSON for --verify-bell")
    parser.add_argument("--export-blind-card", type=Path, help="Export comment-stripped, variable-denamed AST physics card for --pomo-id")
    parser.add_argument("--audit-self", action="store_true", help="Run G6n Self-Hosting Zero-Violation Dogfood Audit on AWF Guard itself")
    parser.add_argument("--audit-ast", type=Path, help="Run static AST/dataflow/intent/tamper audit on a Python file or directory")
    parser.add_argument("--audit-ncc-tests", type=Path, help="Optional test file path to check NCC test-literal overlap with --audit-ast")
    parser.add_argument("--audit-existing", type=Path, help="Run post-hoc stripped-AST physics card, outer-glue & JSON variance audit on existing code")
    parser.add_argument("--results-json", action="append", type=Path, help="Optional results JSON file(s) to scan for frozen dynamic features with --audit-existing")
    parser.add_argument("--companion-script", action="append", type=Path, help="Optional companion Python script(s) for cross-station single-source duplicate detection")
    parser.add_argument("--audit-pair", nargs=2, type=Path, metavar=("ORIG_PY", "GEN_PY"), help="Run Pair-Mode structural regression audit between original and generated Python files")
    parser.add_argument("--audit-benchmark", type=Path, help="Run BenchJack V1-V8 evaluator hackability & trust-boundary scan on a directory")
    parser.add_argument("--record-run", nargs=argparse.REMAINDER, help="Execute command and record a tamper-evident CommandReceipt")
    parser.add_argument("--receipt-ledger", type=Path, default=Path(".ag_receipts.json"), help="Path to CommandReceipt JSON ledger")
    parser.add_argument("--verify-claims", type=str, help="Verify an agent turn message against repo AST, git diff, and recorded receipts")
    parser.add_argument("--repo", type=Path, default=Path("."), help="Repository root for --verify-claims")
    parser.add_argument("--inspect-manifest", type=Path, help="Load and inspect an atom_manifest.json file")
    parser.add_argument("--trace-impact", type=str, help="Atom-ID to trace downstream DAG impact (used with --inspect-manifest)")
    args = parser.parse_args(argv)

    if args.init_physics_stubs is not None:
        rep = init_physics_stubs_template_cli(args.init_physics_stubs, args.operator_name)
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0

    if args.lock_physics_stubs is not None:
        rep = lock_physics_stubs_cli(
            args.lock_physics_stubs,
            lock_out_path=args.stubs_lock,
            coder_prompt_path=args.coder_prompt_file,
        )
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["status"] == "PASS" else 2

    if args.fast_check_operator is not None:
        if not args.operator_fn or args.stubs is None:
            print(json.dumps({"status": "FAIL", "violations": ["--fast-check-operator requires --operator-fn and --stubs"]}, indent=2))
            return 2
        rep = fast_check_operator_cli(
            args.fast_check_operator,
            operator_fn_name=args.operator_fn,
            stubs_json_path=args.stubs,
            lock_json_path=args.stubs_lock,
            force_fn_name=args.force_fn,
            plot_readonly_paths=args.plot_readonly_script,
            batch_summary_json=args.batch_summary_json,
            reset_circuit=bool(args.reset_circuit),
            human_signoff=args.human_signoff,
        )
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["status"] == "PASS" else 2

    if args.audit_self:
        rep = audit_engine_self_hosting_integrity()
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["status"] == "PASS" else 1

    if args.audit_benchmark is not None:
        rep = audit_benchmark_directory(args.audit_benchmark.expanduser().resolve())
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["status"] == "PASS" else 1

    if args.record_run:
        cmd_list = [c for c in args.record_run if c != "--"]
        rec = run_and_record_command_receipt(cmd_list, receipt_ledger_path=args.receipt_ledger.expanduser().resolve())
        print(json.dumps(rec.to_dict(), indent=2, ensure_ascii=False))
        return 0 if rec.exit_code == 0 else rec.exit_code

    if args.verify_claims is not None:
        ledger_p = args.receipt_ledger.expanduser().resolve()
        loaded_receipts: List[CommandReceipt] = []
        if ledger_p.is_file():
            try:
                loaded_receipts = [CommandReceipt.from_dict(x) for x in json.loads(ledger_p.read_text(encoding="utf-8"))]
            except Exception:
                loaded_receipts = []
        rep = verify_agent_turn_claims(
            args.verify_claims,
            repo_root=args.repo.expanduser().resolve(),
            command_receipts=loaded_receipts,
        )
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["status"] == "PASS" else 1

    if args.audit_pair is not None:
        orig_p, gen_p = args.audit_pair[0].expanduser().resolve(), args.audit_pair[1].expanduser().resolve()
        report = audit_ast_pair_diff(orig_p.read_text(encoding="utf-8"), gen_p.read_text(encoding="utf-8"))
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["status"] == "PASS" else 1

    if args.audit_existing is not None:
        rep = run_audit_existing_cli(
            args.audit_existing,
            results_json_paths=args.results_json,
            companion_paths=args.companion_script,
        )
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["status"] == "PASS" else 2

    if args.audit_ast is not None:
        ncc_p = args.audit_ncc_tests.expanduser().resolve() if args.audit_ncc_tests else None
        report = audit_ast_path(args.audit_ast.expanduser().resolve(), test_suite_path=ncc_p)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["status"] == "PASS" else 1

    if args.inspect_manifest is not None:
        manifest = AtomManifestIndex.load(args.inspect_manifest.expanduser().resolve())
        out: Dict[str, Any] = {
            "project": manifest.project_name,
            "atom_count": len(manifest.atoms),
            "atoms": list(manifest.atoms.keys()),
        }
        if args.trace_impact:
            out["modified_atom"] = args.trace_impact
            out["downstream_impact_dag"] = manifest.trace_downstream_impact(args.trace_impact)
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    if args.preflight_hazard is not None:
        rep = scan_project_preflight_hazard(args.preflight_hazard)
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["status"] == "PASS" else 2

    if args.run_ratchet is not None:
        rep = run_project_local_ratchet_suite(args.run_ratchet)
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["status"] == "PASS" else 2

    if args.init_pomodoro is not None:
        rep = init_project_pomodoro_ledger(args.init_pomodoro, force_overwrite=bool(args.force_init))
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["status"] in ("PASS", "SKIPPED_EXISTS") else 2

    if args.compile_pomodoro is not None:
        rep = compile_project_pomodoro_cli(args.compile_pomodoro)
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["status"] == "PASS" else 2

    if args.verify_bell is not None:
        if not args.pomo_id:
            print(json.dumps({"status": "FAIL", "violations": ["--verify-bell requires --pomo-id"]}, indent=2))
            return 2
        rep = run_pomodoro_bell_cli(
            args.verify_bell,
            args.pomo_id,
            observed_tool_calls=args.tool_calls,
            human_signoff=args.human_signoff,
            observed_reads=args.observed_read,
            cross_audit_json=args.cross_audit_json,
        )
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["status"] == "PASS" else 2

    if args.export_blind_card is not None:
        if not args.pomo_id:
            print(json.dumps({"status": "FAIL", "violations": ["--export-blind-card requires --pomo-id"]}, indent=2))
            return 2
        rep = export_pomodoro_blind_card_cli(args.export_blind_card, args.pomo_id)
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["status"] == "PASS" else 2

    if args.unlock_next is not None:
        rep = unlock_next_pomodoro_cli(args.unlock_next, pomo_id=args.pomo_id, human_signoff=args.human_signoff)
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        return 0 if rep["status"] in ("PASS", "ALL_COMPLETED") else 2

    return _run_self_test()
