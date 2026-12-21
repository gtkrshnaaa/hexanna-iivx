"""Deterministic error classification and recovery hints for tool failures."""

import re
from typing import Any, Dict, Optional

ERROR_CLASSES = ("syntax", "schema", "type", "empty_result", "resource", "unknown")

_PATTERNS = {
    "empty_result": (
        r"empty[_\s-]?result",
        r"zero\s+rows",
        r"0\s+rows",
    ),
    "syntax": (
        r"parser error",
        r"syntax error",
        r"unterminated",
        r"expected .* near",
    ),
    "schema": (
        r"binder error",
        r"catalog error",
        r"referenced column .* not found",
        r"column .* does not exist",
        r"table .* does not exist",
        r"no such column",
        r"no such table",
    ),
    "type": (
        r"conversion error",
        r"could not convert",
        r"type mismatch",
        r"cannot cast",
        r"invalid date field format",
        r"no function matches",
    ),
    "resource": (
        r"out of memory",
        r"out-of-memory",
        r"memory limit",
        r"oom",
    ),
}

_RECOVERY_HINTS = {
    "syntax": "Inspect SQL syntax, verify keywords, delimiters, and quoting, then issue one corrected statement.",
    "schema": "Compare referenced columns and tables with the inspected schema before reissuing the query.",
    "type": "Check column data types from the inspected schema and add explicit casts where required.",
    "empty_result": "Calibrate filter predicates using profile_column_sketches boundaries or relax the predicate.",
    "resource": "Reduce query scope or raise the configured memory ceiling within host safety limits.",
    "unknown": "Inspect the tool error message and adjust the request to satisfy tool and engine constraints.",
}


def classify_error_message(message: str) -> str:
    lowered = (message or "").lower()
    for error_class in ("empty_result", "syntax", "schema", "type", "resource"):
        for pattern in _PATTERNS[error_class]:
            if re.search(pattern, lowered):
                return error_class
    return "unknown"


def recovery_hint(error_class: str) -> str:
    return _RECOVERY_HINTS.get(error_class, _RECOVERY_HINTS["unknown"])


def diagnose_error(message: str) -> Dict[str, Any]:
    error_class = classify_error_message(message)
    return {
        "error_class": error_class,
        "recovery_hint": recovery_hint(error_class),
    }


def annotate_tool_result(result: Any) -> Any:
    if not isinstance(result, dict):
        return result
    message = result.get("error")
    if message is None:
        return result
    if "error_class" not in result:
        result = dict(result)
        result.update(diagnose_error(str(message)))
    elif "recovery_hint" not in result:
        result = dict(result)
        result["recovery_hint"] = recovery_hint(str(result.get("error_class", "unknown")))
    return result


def classify_tool_result(result: Any) -> Optional[str]:
    if not isinstance(result, dict):
        return None
    if "error" not in result and result.get("success", True):
        return None
    if isinstance(result.get("error_class"), str):
        return result["error_class"]
    message = result.get("error", "unknown error")
    return classify_error_message(str(message))
