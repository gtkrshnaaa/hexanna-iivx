import os
import sys
import json
import time
import signal
import shutil
import subprocess
from dataclasses import dataclass, asdict
from typing import Any, Dict, Optional

import psutil

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


@dataclass
class MeasuredRun:
    status: str
    peak_rss_mb: float
    wall_clock_sec: float
    disk_spill_mb: float
    output_rows: Optional[int]
    iterations: Optional[int]
    prompt_tokens: int
    completion_tokens: int
    error: Optional[str]
    exit_code: Optional[int]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def directory_size_bytes(path: str) -> int:
    total = 0
    if not os.path.isdir(path):
        return 0
    for root, _dirs, files in os.walk(path):
        for filename in files:
            try:
                total += os.path.getsize(os.path.join(root, filename))
            except OSError:
                continue
    return total


def _kill_process_group(proc: subprocess.Popen) -> None:
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        try:
            proc.kill()
        except OSError:
            pass


def _parse_worker_payload(stdout: str) -> Optional[Dict[str, Any]]:
    for line in reversed(stdout.strip().splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            parsed = json.loads(line)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            continue
    return None


def run_measured_worker(
    system: str,
    profile: str,
    data_dir: str,
    output_path: str,
    temp_dir: str,
    memory_limit: str = "2GB",
    memory_cap_mb: int = 4096,
    timeout_sec: float = 900.0,
    enable_sketcher: bool = True,
) -> MeasuredRun:
    os.makedirs(temp_dir, exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    env = os.environ.copy()
    env["HEXANNA_TEMP_DIR"] = temp_dir
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    cmd = [
        sys.executable,
        "-m",
        "benchmarks.worker",
        "--system",
        system,
        "--profile",
        profile,
        "--data-dir",
        data_dir,
        "--output",
        output_path,
        "--memory-limit",
        memory_limit,
    ]
    if not enable_sketcher:
        cmd.append("--no-sketcher")

    started = time.perf_counter()
    proc = subprocess.Popen(
        cmd,
        cwd=REPO_ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )

    peak_rss_mb = 0.0
    peak_spill_mb = 0.0
    killed_reason: Optional[str] = None
    last_spill_check = 0.0

    try:
        ps_proc = psutil.Process(proc.pid)
    except psutil.NoSuchProcess:
        ps_proc = None

    while proc.poll() is None:
        elapsed = time.perf_counter() - started
        if ps_proc is not None:
            try:
                rss_mb = ps_proc.memory_info().rss / (1024 * 1024)
                peak_rss_mb = max(peak_rss_mb, rss_mb)
                if rss_mb > memory_cap_mb:
                    killed_reason = "OOM_KILLED"
                    _kill_process_group(proc)
                    break
            except psutil.NoSuchProcess:
                ps_proc = None
        if elapsed > timeout_sec:
            killed_reason = "timeout"
            _kill_process_group(proc)
            break
        if elapsed - last_spill_check >= 0.05:
            spill_mb = directory_size_bytes(temp_dir) / (1024 * 1024)
            peak_spill_mb = max(peak_spill_mb, spill_mb)
            last_spill_check = elapsed
        time.sleep(0.01)

    try:
        stdout, stderr = proc.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        _kill_process_group(proc)
        stdout, stderr = proc.communicate(timeout=10)

    elapsed_total = time.perf_counter() - started
    payload = _parse_worker_payload(stdout or "")

    status: str
    output_rows: Optional[int] = None
    iterations: Optional[int] = None
    prompt_tokens = 0
    completion_tokens = 0
    error: Optional[str] = None

    if killed_reason is not None:
        status = killed_reason
        error = f"Worker terminated by monitor: {killed_reason}"
    elif payload is None:
        status = "failed"
        error = (stderr or stdout or "worker produced no JSON payload").strip()[-500:]
    else:
        status = payload.get("status", "failed")
        error = payload.get("error")
        worker_result = payload.get("worker_result") or {}
        raw_rows = worker_result.get("rows")
        if raw_rows is None:
            output_info = payload.get("output") or {}
            raw_rows = 1 if output_info.get("output_exists") else None
        output_rows = int(raw_rows) if isinstance(raw_rows, (int, float)) else None
        iterations = worker_result.get("iterations")
        prompt_tokens = int(worker_result.get("prompt_tokens") or 0)
        completion_tokens = int(worker_result.get("completion_tokens") or 0)

    shutil.rmtree(temp_dir, ignore_errors=True)

    return MeasuredRun(
        status=status,
        peak_rss_mb=round(peak_rss_mb, 2),
        wall_clock_sec=round(elapsed_total, 4),
        disk_spill_mb=round(peak_spill_mb, 2),
        output_rows=output_rows,
        iterations=iterations,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        error=error,
        exit_code=proc.returncode,
    )
