"""Explicit operator-requested capability persistence, separate from doctor."""

from __future__ import annotations

from typing import Any

from .doctor import (
    Check,
    DoctorReport,
    _write_capabilities,
    run_capability_tests,
)
from .supervision import OperationState

#: Distinct from doctor outcomes 0/2/3/4 and ConfigError 4.
PERSIST_REFUSED_EXIT = 5


def _refusal(reason: str) -> DoctorReport:
    return DoctorReport(
        [Check("capability-persist", "fail", reason, {"persisted": False})],
        persist_refused=True,
    )


def _problem(caps: dict, backends: tuple[str, ...]) -> str | None:
    if not backends or any(name not in {"qsv", "vaapi"} for name in backends):
        return "capabilities persist requires only qsv/vaapi; software is not allowed"
    if caps.get("completed") is not True:
        return "capability probes are incomplete; refusing to persist"
    if caps.get("state") != OperationState.SUCCEEDED.value or caps.get("deferred"):
        return "capability probes did not complete successfully; refusing to persist"
    version = str(caps.get("ffmpeg_version") or "").strip()
    if not version or version.casefold() == "unknown":
        return "ffmpeg version is missing; refusing to persist"
    if caps.get("libvmaf") is None:
        return "libvmaf fact is unknown; refusing to persist"
    observed = caps.get("backends")
    if not isinstance(observed, dict) or set(observed) != set(backends):
        return "not every requested backend was actually probed; refusing to persist"
    for name in backends:
        result = observed.get(name)
        if not isinstance(result, dict):
            return f"backend {name} has no complete fact record; refusing to persist"
        if result.get("state") != OperationState.SUCCEEDED.value:
            return f"backend {name} did not succeed; refusing to persist"
        if result.get("incomplete") is True:
            return f"backend {name} is incomplete; refusing to persist"
        if result.get("spawn_failed") is True:
            return f"backend {name} could not start; refusing to persist"
        for key in ("available", "hevc8", "hevc10"):
            if result.get(key) is None:
                return f"backend {name} has unknown {key}; refusing to persist"
    return None


def persist_capabilities(
    config: Any,
    *,
    backends: tuple[str, ...] = ("qsv", "vaapi"),
) -> DoctorReport:
    """Probe and persist only complete tri-state facts through an explicit command."""
    if not backends or any(name not in {"qsv", "vaapi"} for name in backends):
        return _refusal(
            "capabilities persist requires only qsv/vaapi; software is not allowed"
        )
    caps = run_capability_tests(config, backends=backends, allow_software=False)
    problem = _problem(caps, backends)
    if problem:
        return _refusal(problem)
    try:
        _write_capabilities(config, caps)
    except OSError as exc:
        return _refusal(f"could not persist capabilities.json: {exc}")
    return DoctorReport([Check(
        "capability-persist", "ok",
        f"persisted capabilities at {config.capabilities_path}",
        {"persisted": True, "path": str(config.capabilities_path)},
        check_class="informational",
    )])
