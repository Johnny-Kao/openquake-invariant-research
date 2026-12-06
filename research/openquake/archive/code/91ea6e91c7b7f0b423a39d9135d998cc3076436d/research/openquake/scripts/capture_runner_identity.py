#!/usr/bin/env python3
"""Capture a reproducible GitHub Actions runner identity for OQ-11 research."""
import argparse
import hashlib
import json
import os
import platform
import shlex
import subprocess
import sys
from pathlib import Path


def command_output(args):
    result = subprocess.run(
        args, check=False, capture_output=True, text=True)
    if result.returncode:
        return f"UNKNOWN (exit {result.returncode})"
    return result.stdout.strip()


def parse_key_value_lines(text):
    values = {}
    for line in text.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            values[key.strip()] = value.strip()
    return values


def parse_integer(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return "UNKNOWN"


def read_os_release():
    path = Path("/etc/os-release")
    if not path.exists():
        return {"name": "UNKNOWN", "version": "UNKNOWN"}
    values = {}
    for line in path.read_text().splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key] = shlex.split(value)[0] if value else ""
    return {
        "name": values.get("PRETTY_NAME", "UNKNOWN"),
        "version_id": values.get("VERSION_ID", "UNKNOWN"),
    }


def read_memory_total():
    path = Path("/proc/meminfo")
    if not path.exists():
        return "UNKNOWN"
    for line in path.read_text().splitlines():
        if line.startswith("MemTotal:"):
            return line.split(":", 1)[1].strip()
    return "UNKNOWN"


def read_protocol_hash(path_value):
    if not path_value:
        return "UNKNOWN"
    path = Path(path_value)
    if not path.exists():
        return "UNKNOWN"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", default=".")
    args = parser.parse_args()

    lscpu_raw = command_output(["lscpu"])
    lscpu = parse_key_value_lines(lscpu_raw)
    cores_per_socket = parse_integer(lscpu.get("Core(s) per socket"))
    sockets = parse_integer(lscpu.get("Socket(s)"))
    if isinstance(cores_per_socket, int) and isinstance(sockets, int):
        physical_cores = cores_per_socket * sockets
    else:
        physical_cores = "UNKNOWN"

    protocol_path = os.environ.get("OQ11_PROTOCOL_FILE", "")
    pip_freeze = command_output([sys.executable, "-m", "pip", "freeze"])
    source_dir = str(Path(args.source_dir).resolve())
    source_sha = command_output(
        ["git", "-C", source_dir, "rev-parse", "HEAD"])
    if source_sha.startswith("UNKNOWN"):
        source_sha = "UNKNOWN"

    os_release = read_os_release()
    identity = {
        "run": {
            "github_run_id": os.environ.get("GITHUB_RUN_ID", "UNKNOWN"),
            "github_run_attempt": os.environ.get(
                "GITHUB_RUN_ATTEMPT", "UNKNOWN"),
            "github_job": os.environ.get("GITHUB_JOB", "UNKNOWN"),
            "workflow_commit_sha": os.environ.get(
                "GITHUB_SHA", "UNKNOWN"),
            "checked_out_source_sha": source_sha,
            "workflow_url": (
                os.environ.get("GITHUB_SERVER_URL", "UNKNOWN")
                + "/" + os.environ.get("GITHUB_REPOSITORY", "UNKNOWN")
                + "/actions/runs/"
                + os.environ.get("GITHUB_RUN_ID", "UNKNOWN")
            ),
            "runner_name": os.environ.get("RUNNER_NAME", "UNKNOWN"),
            "runner_os": os.environ.get("RUNNER_OS", "UNKNOWN"),
            "runner_arch": os.environ.get("RUNNER_ARCH", "UNKNOWN"),
            "image_os": os.environ.get("ImageOS", "UNKNOWN"),
            "image_version": os.environ.get("ImageVersion", "UNKNOWN"),
        },
        "software": {
            "os_name": os_release["name"],
            "os_version": os_release["version_id"],
            "kernel": platform.release(),
            "platform": platform.platform(),
            "python": sys.version,
            "python_implementation": platform.python_implementation(),
            "pip_version": command_output(
                [sys.executable, "-m", "pip", "--version"]),
            "pip_freeze_sha256": hashlib.sha256(
                pip_freeze.encode("utf-8")).hexdigest(),
        },
        "hardware": {
            "cpu_model": lscpu.get("Model name", "UNKNOWN"),
            "logical_cpus": os.cpu_count() or "UNKNOWN",
            "physical_cores": physical_cores,
            "sockets": lscpu.get("Socket(s)", "UNKNOWN"),
            "numa_nodes": lscpu.get("NUMA node(s)", "UNKNOWN"),
            "cache_l1d": lscpu.get("L1d cache", "UNKNOWN"),
            "cache_l1i": lscpu.get("L1i cache", "UNKNOWN"),
            "cache_l2": lscpu.get("L2 cache", "UNKNOWN"),
            "cache_l3": lscpu.get("L3 cache", "UNKNOWN"),
            "memory_total": read_memory_total(),
        },
        "experiment": {
            "protocol_file": protocol_path or "UNKNOWN",
            "protocol_sha256": read_protocol_hash(protocol_path),
            "protocol_version": os.environ.get(
                "OQ11_PROTOCOL_VERSION", "UNKNOWN"),
            "baseline_commit_sha": os.environ.get(
                "OQ11_BASELINE_SHA", "UNKNOWN"),
            "fixed_commit_sha": os.environ.get(
                "OQ11_FIXED_SHA", "UNKNOWN"),
            "qa_case": os.environ.get("OQ11_QA_CASE", "UNKNOWN"),
            "distribution_mode": os.environ.get(
                "OQ_DISTRIBUTE", "UNKNOWN"),
            "claim_type": "functional correctness; no performance claim",
        },
    }

    Path("runner-identity.json").write_text(
        json.dumps(identity, indent=2, sort_keys=True) + "\n")
    Path("pip-freeze.txt").write_text(pip_freeze + "\n")
    diagnostics = "\n".join([
        "=== lscpu ===", lscpu_raw,
        "=== uname ===", command_output(["uname", "-a"]),
        "=== os-release ===", Path("/etc/os-release").read_text()
        if Path("/etc/os-release").exists() else "UNKNOWN",
    ])
    Path("runner-diagnostics.txt").write_text(diagnostics + "\n")

    print(json.dumps(identity, indent=2, sort_keys=True))
    print("PIP_FREEZE_SHA256="
          + identity["software"]["pip_freeze_sha256"])
    print("PIP_FREEZE_PACKAGE_COUNT="
          + str(len(pip_freeze.splitlines())))


if __name__ == "__main__":
    main()
