#!/usr/bin/env python3
"""Validate and publish Guard 3.16.0-rc.1 and Verifier 1.0.0-rc.11 as immutable successors."""
from __future__ import annotations

import argparse
import copy
import datetime
import json
import os
import pwd
import shutil
import subprocess
import sys
from pathlib import Path

from release_hashes import canonical_hash, file_hash, paths, read, tree_hash, tree_v2, write

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "registry.yaml").is_file())
WID = "anti-goodhart-verification"
VERSION = "3.16.0-rc.1"
PREV_WF_VERSION = "3.15.0-rc.1"
TOOL_VERSION = "1.0.0-rc.11"
PREV_TOOL_VERSION = "1.0.0-rc.10"
OBSERVED_DATE = "2026-12-09"
WF = ROOT / f"workflows/{WID}/releases/{VERSION}"
REPORT = ROOT / "reports/guard-rc316-precode-stubs-20261209"
UNITS = {
    "skill.anti-goodhart-verification": ("skills/anti-goodhart-verification", VERSION, PREV_WF_VERSION),
    "tool.awf-repository-verifier": ("tools/awf-repository-verifier", TOOL_VERSION, PREV_TOOL_VERSION),
}
SOURCES = {cid: ROOT / f"components/{directory}/releases/{version}/source" for cid, (directory, version, _prev) in UNITS.items()}
GUARD = SOURCES["skill.anti-goodhart-verification"]
TOOL = SOURCES["tool.awf-repository-verifier"]
sys.path.insert(0, str(TOOL))
from guard_receipt_contract import validate_guard_receipt  # noqa: E402


def fingerprints() -> dict[str, dict[str, str]]:
    return {
        str(path.relative_to(ROOT)): {"legacy": tree_hash(path), "v2": tree_v2(path)}
        for path in [*SOURCES.values(), WF / "source"]
    }


def _clean_pycache() -> None:
    for root in (*SOURCES.values(), WF / "source"):
        for cache_dir in list(root.rglob("__pycache__")):
            if cache_dir.is_dir():
                shutil.rmtree(cache_dir)


def validate() -> bool:
    _clean_pycache()
    REPORT.mkdir(parents=True, exist_ok=True)
    before = fingerprints()
    scripts = GUARD / "scripts"
    engine = scripts / "awf_universal_anti_goodhart_gates.py"
    commands = {
        "selftest": [str(engine), "--self-test"],
        "audit": [str(engine), "--audit-self"],
        "escapes": [str(scripts / "test_evidence_escapes.py")],
        "full_route": [str(WF / "source/verify_full_route_rc316.py")],
        "ag_review_rc315": [str(WF / "source/ag_review_rc315.py")],
        "receipts": [str(TOOL / "test_receipt_contract.py")],
        "boundary": [str(scripts / "test_function_line_limit.py")],
        "mutation": [str(scripts / "awf_anti_goodhart_mutation_adequacy.py"), "--workers", "16"],
        "nonfinite": [str(scripts / "test_nonfinite_campaign.py")],
        "modular": [str(scripts / "test_modular_integrity.py")],
        "execution": [str(scripts / "test_execution_flow.py")],
        "contracts": [str(scripts / "test_rc3_contracts.py")],
        "optimized": [str(engine), "--self-test"],
    }
    steps, receipts = {}, {}
    for name, args in commands.items():
        stdout, stderr = REPORT / f"final-{name}.json", REPORT / f"final-{name}.stderr.txt"
        command = [sys.executable, "-B"] + (["-O"] if name == "optimized" else []) + args
        with stdout.open("w", encoding="utf-8") as out, stderr.open("w", encoding="utf-8") as err:
            proc = subprocess.run(command, cwd=ROOT, stdout=out, stderr=err, timeout=1800, check=False)
        steps[name] = {
            "returncode": proc.returncode,
            "stdout": str(stdout.relative_to(ROOT)),
            "stdout_sha256": file_hash(stdout),
            "stderr": str(stderr.relative_to(ROOT)),
            "stderr_sha256": file_hash(stderr),
        }
        if proc.returncode == 0 and name != "optimized":
            receipts[name] = read(stdout)
        print(f"{name}: rc={proc.returncode}", flush=True)

    _clean_pycache()
    checks = {name: step["returncode"] == 0 for name, step in steps.items() if name != "optimized"}
    checks.update(
        strict_receipt=not validate_guard_receipt(receipts.get("selftest", {})),
        subcheck_count_105=receipts.get("selftest", {}).get("subchecks_verified_count") == 105,
        audit_pass=receipts.get("audit", {}).get("status") == "PASS" and receipts.get("audit", {}).get("violation_count") == 0,
        advisory_policy=receipts.get("audit", {}).get("size_policy") == "advisory_by_default_explicit_limits_enforced",
        no_size_waivers=receipts.get("audit", {}).get("declared_waivers") == [],
        no_filename_exemptions=receipts.get("audit", {}).get("magic_number_exempt_test_role_files") == [],
        escape_groups=receipts.get("selftest", {}).get("evidence_escape_regressions", {}).get("status") == "PASS",
        rc7_clusters_closed=receipts.get("ag_review_rc315", {}).get("status") == "PASS"
        and receipts.get("ag_review_rc315", {}).get("frozen_release_unchanged") is True,
        mutation_pass=receipts.get("mutation", {}).get("status") == "PASS"
        and receipts.get("mutation", {}).get("mutants_total") == 100
        and receipts.get("mutation", {}).get("survivors") == [],
        mutation_no_crashes=receipts.get("mutation", {}).get("killed_by_crash") == 0,
        mutation_bindings=bool(receipts.get("mutation", {}).get("rows"))
        and all(r.get("patched_bindings") for r in receipts["mutation"]["rows"]),
        nonfinite_pass=receipts.get("nonfinite", {}).get("status") == "PASS",
        contracts_clean=receipts.get("contracts", {}).get("scanner") == {},
        optimized_refused=steps["optimized"]["returncode"] != 0,
        sources_unchanged=before == fingerprints(),
    )
    result = {
        "passed": all(checks.values()),
        "checks": checks,
        "sources": before,
        "steps": steps,
        "observed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    write(REPORT / "validation.json", result)
    print({"passed": result["passed"], "failed": [name for name, passed in checks.items() if not passed]}, flush=True)
    return result["passed"]


def _chown_tree_zc(target: Path, uid: int, gid: int) -> None:
    os.lchown(target, uid, gid)
    if target.is_dir() and not target.is_symlink():
        for p in target.rglob("*"):
            os.lchown(p, uid, gid)


def freeze(path: Path) -> None:
    entries = [p for p in paths(path) if not p.is_symlink()] if path.is_dir() else []
    subprocess.run(["chattr", "+i", *map(str, entries), str(path)], check=True)


def publish() -> None:
    if os.geteuid() != 0:
        raise RuntimeError("Root is required to freeze the new releases")
    _clean_pycache()
    registry = read(ROOT / "registry.yaml")
    workflow = next(w for w in registry["workflows"] if w["id"] == WID)
    if workflow["descriptor"] != f"workflows/{WID}/releases/{PREV_WF_VERSION}/workflow.yaml":
        raise RuntimeError(f"Workflow current changed: {workflow['descriptor']}")
    active = ROOT / "bin/verify.py"
    old_tool = ROOT / f"components/tools/awf-repository-verifier/releases/{PREV_TOOL_VERSION}/source/verify.py"
    if not active.is_symlink() or active.resolve() != old_tool.resolve():
        raise RuntimeError("Active verifier changed")
    if (WF / "workflow.yaml").exists() or (WF / "versions.lock").exists():
        raise RuntimeError("Guard workflow release already exists")

    descriptors = {}
    for cid, (directory, version, previous) in UNITS.items():
        path = ROOT / f"components/{directory}/component.yaml"
        document = read(path)
        if version in document["releases"]:
            raise RuntimeError("Component release already exists: " + cid)
        if cid in registry["global_components"] and registry["global_components"][cid] != previous:
            raise RuntimeError("Global component current changed: " + cid)
        descriptors[cid] = (path, document)

    evidence = read(REPORT / "validation.json")
    if not evidence["passed"] or not all(evidence["checks"].values()) or evidence["sources"] != fingerprints():
        raise RuntimeError("Failed or stale validation")
    for step in evidence["steps"].values():
        for stream in ("stdout", "stderr"):
            if file_hash(ROOT / step[stream]) != step[stream + "_sha256"]:
                raise RuntimeError("Validation output changed")

    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = ROOT / f"backups/guard-rc316-precode-stubs-{stamp}"
    backup.mkdir(parents=True)
    shutil.copy2(ROOT / "registry.yaml", backup / "registry.yaml")
    (backup / "verify-symlink-target.txt").write_text(os.readlink(active), encoding="utf-8")
    for cid, (path, _document) in descriptors.items():
        shutil.copy2(path, backup / (cid + ".yaml"))

    evidence_path = ROOT / f"reports/anti-goodhart-verification-{VERSION}-validation-{stamp}.json"
    write(evidence_path, evidence, exclusive=True)

    attestations = {}
    for cid, (_directory, version, previous) in UNITS.items():
        path, document = descriptors[cid]
        source = SOURCES[cid]
        meta = copy.deepcopy(document["releases"][previous])
        meta.update(
            observed_at=OBSERVED_DATE,
            source_snapshot=str(source.relative_to(ROOT)),
            tree_sha256=tree_hash(source),
            provenance=f"pre-code anti-collusion physics anchors, dumb-surrogate meta-kill & <0.2s fast operator 2-strike circuit-breaker validation: {evidence_path.relative_to(ROOT)} sha256={file_hash(evidence_path)}",
        )
        if cid == "skill.anti-goodhart-verification":
            meta["change_summary"] = (
                "Purely additive upgrade from 103 to 105 automated subchecks (100 force-PASS mutants, 156 negative controls): "
                "integrate Pre-Code Anti-Collusion Physics Anchor & Dumb-Surrogate Meta-Kill Gate (G1h), <0.2s Fast Operator "
                "Verifier, Sample-Conservation & 2-Strike Physical Circuit-Breaker Gate (G6x), and turnkey CLI "
                "`--init-physics-stubs` / `--lock-physics-stubs` / `--fast-check-operator`."
            )
            for cap in (
                "precode-anti-collusion-physics-anchors-and-dumb-surrogate-kill",
                "closed-form-elementary-oracle-zero-magic-float-lock",
                "sub-200ms-fast-operator-verifier-and-2strike-physical-circuit-breaker",
                "full-100-function-force-pass-mutation-adequacy",
            ):
                if cap not in meta["capabilities"]:
                    meta["capabilities"].append(cap)
        elif cid == "tool.awf-repository-verifier":
            for cap in (
                "14-slot-105-subcheck-receipt-contract-and-v316-precode-physics-stubs-evidence",
                "legacy-v315-v314-v313-v312-v311-v310-v39-v38-and-v37-scoped-backward-compatibility-for-unchanged-workflows",
            ):
                if cap not in meta["capabilities"]:
                    meta["capabilities"].append(cap)

        document["releases"][version] = meta
        write(path, document)
        entry = next(c for c in registry["components"] if c["id"] == cid)
        entry.update(latest_release=version, descriptor_sha256=file_hash(path))
        if cid in registry["global_components"]:
            registry["global_components"][cid] = version
        key = f"{cid}@{version}"
        if key not in registry["integrity_policy"]["required_release_attestations"]:
            registry["integrity_policy"]["required_release_attestations"].append(key)
        entries = paths(source)
        attestations[key] = {
            "coverage": "tree",
            "descriptor": str(path.relative_to(ROOT)),
            "descriptor_file_sha256": file_hash(path),
            "entry_count": len(entries),
            "legacy_tree_sha256": tree_hash(source),
            "metadata_sha256": canonical_hash(meta),
            "regular_file_bytes": sum(p.lstat().st_size for p in entries if p.is_file() and not p.is_symlink()),
            "root": str(source.relative_to(ROOT)),
            "symlink_count": sum(p.is_symlink() for p in entries),
            "tree_sha256": tree_v2(source),
        }

    attestation = ROOT / f"attestations/release-integrity-guard-rc316-{stamp}.yaml"
    write(
        attestation,
        {
            "schema_version": 1,
            "digest_contract": "awf-tree-v2",
            "observed_at": OBSERVED_DATE,
            "owner": "guard-rc316-precode-physics-stubs-pack",
            "provenance": str(evidence_path.relative_to(ROOT)),
            "releases": attestations,
        },
        exclusive=True,
    )

    guard_doc = read(ROOT / workflow["descriptor"])
    guard_doc.update(
        release=VERSION,
        purpose=(
            "AWF Guard with 14 canonical slots x 105 automated subchecks: pre-code anti-collusion physics anchors & dumb-surrogate meta-kill (G1h), "
            "<0.2s fast operator check & 2-strike physical circuit-breaker (G6x), Pomodoro airlock pack (G6v/G6w/G7o), executable escape ratchet (G6t), "
            "heterogeneous blind cross-audit (G7n), pre-flight hazard scorer (G6u), computational chemistry semantic pack (G2e/G5x), "
            "institutional pack (G2d/G7m/G6s/G4e/G3q), gedanken/boundary pack (G6r/G3p/G7k/G7l), formal proof pack (G3o/G5v/G1g/G3n/G2c/G5w), "
            "and 100-function force-PASS mutation adequacy."
        ),
        engineering_source_tree_sha256=tree_hash(WF / "source"),
    )
    rc316_note = (
        " Pre-code anti-collusion physics anchors with closed-form oracle lock & dumb-surrogate meta-kill (G1h), "
        "<0.2s fast operator verification with exact file:line diagnostics, sample conservation & 2-strike physical circuit-breaker (G6x), "
        "and 100-gate mutation adequacy are enforced."
    )
    if rc316_note not in guard_doc["engineering_gate"]:
        guard_doc["engineering_gate"] += rc316_note
    guard_doc["scientific_gate"] = guard_doc["scientific_gate"].replace("103 concrete sub-checks", "105 concrete sub-checks")
    write(WF / "workflow.yaml", guard_doc, exclusive=True)

    guard_lock = read(ROOT / workflow["lock"])
    guard_lock.update(workflow_release=VERSION, locked_at=OBSERVED_DATE)
    guard_lock["components"]["skill.anti-goodhart-verification"] = VERSION
    guard_lock["components"]["tool.awf-repository-verifier"] = TOOL_VERSION
    write(WF / "versions.lock", guard_lock, exclusive=True)

    guard_ref = {
        "descriptor": str((WF / "workflow.yaml").relative_to(ROOT)),
        "descriptor_sha256": file_hash(WF / "workflow.yaml"),
        "lock": str((WF / "versions.lock").relative_to(ROOT)),
        "lock_sha256": file_hash(WF / "versions.lock"),
        "status": "validated",
    }
    workflow.update(guard_ref)
    workflow["releases"][VERSION] = guard_ref.copy()

    registry["integrity_attestations"].append(str(attestation.relative_to(ROOT)))
    registry["integrity_policy"]["required_release_attestations"].sort()

    temporary = active.with_name("verify.py.rc316-new-link")
    if temporary.exists() or temporary.is_symlink():
        temporary.unlink()
    temporary.symlink_to(TOOL / "verify.py")
    os.replace(temporary, active)
    write(ROOT / "registry.yaml", registry)

    result = {
        "guard_release": VERSION,
        "verifier_release": TOOL_VERSION,
        "backup": str(backup),
        "evidence": str(evidence_path),
        "attestation": str(attestation),
    }
    write(REPORT / "publication.json", result, exclusive=True)

    owner = pwd.getpwnam("zc")
    for chown_target in (
        ROOT / "registry.yaml",
        active,
        *[item[0] for item in descriptors.values()],
        *(s.parent for s in SOURCES.values()),
        WF,
        REPORT,
        backup,
        evidence_path,
        attestation,
    ):
        _chown_tree_zc(chown_target, owner.pw_uid, owner.pw_gid)

    for frozen_target in (
        *SOURCES.values(),
        WF / "source",
        WF / "workflow.yaml",
        WF / "versions.lock",
        evidence_path,
        attestation,
    ):
        freeze(frozen_target)

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--validate-only", action="store_true")
    mode.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    if args.validate_only:
        raise SystemExit(0 if validate() else 1)
    publish()
