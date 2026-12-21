import os
import platform
import shutil
import sys
import tempfile
from typing import Any, Dict, Optional

import duckdb
import psutil

from hexanna import __version__
from hexanna.adapters.engine.dataset_readers import SUPPORTED_FORMATS


def _temp_directory_status(directory: str) -> Dict[str, Any]:
    path = os.path.abspath(directory)
    try:
        os.makedirs(path, exist_ok=True)
        probe = tempfile.NamedTemporaryFile(dir=path, prefix=".hexanna_probe_", delete=True)
        probe.close()
        writable = True
        error = None
    except OSError as err:
        writable = False
        error = str(err)
    usage = shutil.disk_usage(path if os.path.isdir(path) else os.path.dirname(path) or ".")
    return {
        "path": path,
        "writable": writable,
        "error": error,
        "free_disk_gb": round(usage.free / (1024 ** 3), 2),
    }


def build_doctor_report(
    memory_limit: str = "2GB",
    model_name: Optional[str] = None,
    base_url_configured: bool = False,
    api_key_configured: bool = False,
    temp_directory: Optional[str] = None,
) -> Dict[str, Any]:
    temp_dir = temp_directory or os.getenv("HEXANNA_TEMP_DIR", os.path.expanduser("~/.hexanna_tmp"))
    temp_status = _temp_directory_status(temp_dir)
    memory = psutil.virtual_memory()
    return {
        "hexanna_version": __version__,
        "python_version": platform.python_version(),
        "python_executable": sys.executable,
        "platform": platform.platform(),
        "duckdb_version": duckdb.__version__,
        "hardware": {
            "cpu_physical_cores": psutil.cpu_count(logical=False),
            "cpu_logical_cores": psutil.cpu_count(logical=True),
            "total_ram_mb": round(memory.total / (1024 ** 2), 2),
            "available_ram_mb": round(memory.available / (1024 ** 2), 2),
        },
        "runtime": {
            "memory_limit": memory_limit,
            "threads": 4,
            "temp_directory": temp_status,
            "supported_formats": [item.lstrip(".") for item in SUPPORTED_FORMATS],
        },
        "credentials": {
            "model_name": model_name,
            "base_url_configured": bool(base_url_configured),
            "api_key_configured": bool(api_key_configured),
            "secrets_redacted": True,
        },
        "status": "ok" if temp_status["writable"] else "degraded",
    }
