"""Explicit capability persistence, using only fake probes and scratch paths."""

from __future__ import annotations

import copy
import json
import os
import stat
from pathlib import Path

import pytest

from mediaflow.capabilities import persist_capabilities
from mediaflow.config import load_config
from mediaflow.daemon import Daemon
from mediaflow.db import Store
from mediaflow.doctor import run_doctor
from mediaflow.plan import PlanError
from mediaflow.supervision import OperationState, ProcessResult

from tests.test_daemon import _config as daemon_config
from tests.test_doctor import _setup, _successful_process
from tests.test_plan import build, make_probe


EXPECTED_REFUSAL = 5
VERSION = "ffmpeg fake-6.1"


def _negative_caps() -> dict:
    return {
        "capabilities_schema": 2,
        "backends_requested": ["qsv", "vaapi"],
        "software_probing": False,
        "status": "ok",
        "state": OperationState.SUCCEEDED.value,
        "deferred": False,
        "completed": True,
        "reasons": [],
        "timeout_type": None,
        "ok": False,
        "reason": None,
        "ffmpeg_version": VERSION,
        "version_error": None,
        "tested_at": 123.0,
        "render_node": "/dev/dri/renderD128",
        "backends": {
            name: {
                "available": False,
                "hevc8": False,
                "hevc10": False,
                "rate_control": "unknown",
                "rate_control_10bit": "unknown",
                "error": "fake unsupported",
                "error_10bit": "fake unsupported",
                "state": OperationState.SUCCEEDED.value,
                "spawn_failed": False,
                "incomplete": False,
            }
            for name in ("qsv", "vaapi")
        },
        "libvmaf": False,
    }


def _write_prior(cfg) -> bytes:
    prior = {
        "capabilities_schema": 2,
        "ffmpeg_version": "prior-good-version",
        "completed": True,
        "state": OperationState.SUCCEEDED.value,
        "libvmaf": True,
        "backends": {"qsv": {"hevc8": True, "hevc10": False}},
    }
    cfg.capabilities_path.parent.mkdir(parents=True, exist_ok=True)
    cfg.capabilities_path.write_text(json.dumps(prior), encoding="utf-8")
    return cfg.capabilities_path.read_bytes()


def test_capabilities_persist_cli_delegates_and_rejects_software(tmp_path, monkeypatch):
    from mediaflow.cli import main
    from mediaflow.doctor import DoctorReport

    path, _cfg = _setup(tmp_path)
    calls = []
    monkeypatch.setenv("MEDIAFLOW_CONFIG", str(path))
    monkeypatch.setattr(
        "mediaflow.cli.persist_capabilities",
        lambda config, *, backends: calls.append(backends) or DoctorReport([]),
    )
    monkeypatch.setattr("mediaflow.cli.format_doctor", lambda report, short=False: "persisted")

    assert main(["capabilities", "persist", "--backends", "qsv,vaapi"]) == 0
    assert calls == [("qsv", "vaapi")]
    assert main(["capabilities", "persist", "--backends", "software"]) == EXPECTED_REFUSAL


def test_first_file_creation_persists_complete_negative_facts(tmp_path, monkeypatch):
    path, cfg = _setup(tmp_path)
    nested = tmp_path / "var" / "lib" / "mediaflow" / "state"
    object.__setattr__(cfg, "state_dir", nested)
    caps = _negative_caps()
    monkeypatch.setattr("mediaflow.capabilities.run_capability_tests", lambda *a, **k: caps)
    old_umask = os.umask(0o002)
    try:
        report = persist_capabilities(cfg, backends=("qsv", "vaapi"))
    finally:
        os.umask(old_umask)

    assert cfg.capabilities_path == nested / "capabilities.json"
    assert cfg.capabilities_path.is_file()
    data = json.loads(cfg.capabilities_path.read_text())
    assert data["capabilities_schema"] == 2
    assert data["ffmpeg_version"] == VERSION
    assert data["backends"]["qsv"]["hevc8"] is False
    assert data["backends"]["vaapi"]["hevc8"] is False
    assert stat.S_IMODE(cfg.capabilities_path.stat().st_mode) == 0o664
    persisted = next(c for c in report.checks if c.name == "capability-persist")
    assert persisted.status == "ok"


def test_plain_and_unpersisted_doctor_never_write(tmp_path, monkeypatch):
    path, cfg = _setup(tmp_path)
    monkeypatch.setattr(
        "mediaflow.doctor.run_capability_tests",
        lambda *a, **k: _negative_caps(),
    )
    monkeypatch.setattr(
        "mediaflow.doctor._ffmpeg_version_process",
        lambda *a, **k: (_successful_process(f"{VERSION}\n"), VERSION, None),
    )
    run_doctor(cfg, config_path=path, presets_dir=path.parent / "presets.d")
    assert not cfg.capabilities_path.exists()
    run_doctor(
        cfg,
        config_path=path,
        presets_dir=path.parent / "presets.d",
        run_capabilities=True,
        capability_backends=("qsv", "vaapi"),
    )
    assert not cfg.capabilities_path.exists()


def test_doctor_has_no_persistence_option_and_never_writes_state(tmp_path, monkeypatch):
    from mediaflow.cli import main

    path = tmp_path / "config.toml"
    path.write_text(
        f'root = "{tmp_path / "media"}"\n'
        f'state_dir = "{tmp_path / "state"}"\n'
        f'runtime_dir = "{tmp_path / "run"}"\n'
        "dry_run = true\npause_on_battery = false\ntemp_sensor = \"none\"\n",
    )
    (tmp_path / "presets.d").mkdir()
    monkeypatch.setenv("MEDIAFLOW_CONFIG", str(path))
    monkeypatch.setattr("mediaflow.doctor.run_capability_tests", lambda *a, **k: _negative_caps())
    with pytest.raises(SystemExit) as exc:
        main(["doctor", "--persist-capabilities"])
    assert exc.value.code == 2
    assert not (tmp_path / "state" / "capabilities.json").exists()

    run_doctor(
        load_config(path, environ={}),
        config_path=path,
        presets_dir=path.parent / "presets.d",
        run_capabilities=True,
    )
    assert not (tmp_path / "state" / "capabilities.json").exists()


@pytest.mark.parametrize(
    "mutation",
    [
        "deferred",
        "cancelled",
        "failed",
        "no-version",
        "null-libvmaf",
        "none-backend-fact",
        "incomplete-backend",
        "spawn-failed-backend",
        "missing-backend",
    ],
)
def test_refusals_preserve_prior_valid_file(tmp_path, monkeypatch, mutation):
    path, cfg = _setup(tmp_path)
    before = _write_prior(cfg)
    caps = _negative_caps()
    if mutation == "deferred":
        caps.update(
            completed=False,
            state=OperationState.DEFERRED.value,
            deferred=True,
            status="deferred",
        )
    elif mutation == "cancelled":
        caps.update(completed=False, state=OperationState.CANCELLED.value, status="cancelled")
    elif mutation == "failed":
        caps.update(completed=False, state=OperationState.FAILED.value, status="failed")
    elif mutation == "no-version":
        caps["ffmpeg_version"] = None
    elif mutation == "null-libvmaf":
        caps["libvmaf"] = None
    elif mutation == "none-backend-fact":
        caps["backends"]["qsv"]["hevc8"] = None
    elif mutation == "incomplete-backend":
        caps["backends"]["qsv"]["incomplete"] = True
    elif mutation == "spawn-failed-backend":
        caps["backends"]["qsv"]["spawn_failed"] = True
    elif mutation == "missing-backend":
        del caps["backends"]["vaapi"]
    monkeypatch.setattr("mediaflow.capabilities.run_capability_tests", lambda *a, **k: caps)

    report = persist_capabilities(cfg, backends=("qsv", "vaapi"))

    assert report.exit_code == EXPECTED_REFUSAL
    assert cfg.capabilities_path.read_bytes() == before
    refusal = next(c for c in report.checks if c.name == "capability-persist")
    assert refusal.status == "fail"
    assert refusal.meta["persisted"] is False


def test_software_backend_is_refused_before_probe_and_preserves_file(tmp_path, monkeypatch):
    path, cfg = _setup(tmp_path)
    before = _write_prior(cfg)
    monkeypatch.setattr(
        "mediaflow.capabilities.run_capability_tests",
        lambda *a, **k: pytest.fail("software probe was invoked"),
    )

    report = persist_capabilities(cfg, backends=("software",))

    assert report.exit_code == EXPECTED_REFUSAL
    assert cfg.capabilities_path.read_bytes() == before


def _fake_negative_backend(_ffmpeg, _backend, ten_bit, _output, **_kwargs):
    return {
        "available": False,
        "hevc8": False,
        "hevc10": False,
        "rate_control": "unknown",
        "error": "fake unsupported",
        "state": OperationState.SUCCEEDED.value,
        "reasons": [],
        "timeout_type": None,
        "spawn_failed": False,
        "incomplete": False,
        "command": ["fake"],
    }


def _fake_filters_empty(*args, **kwargs):
    return _successful_process("")


def test_real_aggregator_persists_negative_facts(tmp_path, monkeypatch):
    path, cfg = _setup(tmp_path)
    monkeypatch.setattr(
        "mediaflow.doctor._ffmpeg_version_process",
        lambda *a, **k: (_successful_process(f"{VERSION}\n"), VERSION, None),
    )
    monkeypatch.setattr("mediaflow.doctor._encode_probe", _fake_negative_backend)
    monkeypatch.setattr("mediaflow.doctor._run_supervised", _fake_filters_empty)

    report = persist_capabilities(cfg, backends=("qsv", "vaapi"))

    assert report.exit_code == 0
    data = json.loads(cfg.capabilities_path.read_text())
    assert data["completed"] is True
    assert data["libvmaf"] is False
    assert data["backends"]["qsv"]["hevc8"] is False
    assert data["backends"]["vaapi"]["hevc8"] is False


def test_unknown_version_sentinel_refuses_and_preserves_prior_file(tmp_path, monkeypatch):
    path, cfg = _setup(tmp_path)
    before = _write_prior(cfg)
    monkeypatch.setattr(
        "mediaflow.doctor._ffmpeg_version_process",
        lambda *a, **k: (_successful_process(""), "unknown", None),
    )
    monkeypatch.setattr("mediaflow.doctor._encode_probe", _fake_negative_backend)
    monkeypatch.setattr("mediaflow.doctor._run_supervised", _fake_filters_empty)

    report = persist_capabilities(cfg, backends=("qsv", "vaapi"))

    assert report.exit_code == EXPECTED_REFUSAL
    assert cfg.capabilities_path.read_bytes() == before


def test_render_open_failure_is_incomplete_not_hardware_negative(tmp_path, monkeypatch):
    from mediaflow.doctor import _encode_probe

    output = tmp_path / "probe.mp4"
    monkeypatch.setattr(
        "mediaflow.doctor.run_process",
        lambda *a, **k: ProcessResult(
            state=OperationState.FAILED,
            returncode=1,
            stderr="Cannot open /dev/dri/renderD128: Permission denied",
            spawn_failed=False,
        ),
    )

    result = _encode_probe("/fake/ffmpeg", "vaapi", False, output)

    assert result["incomplete"] is True
    assert result["available"] is None
    assert result["hevc8"] is None
    assert result["hevc10"] is None
    assert result["available"] is not False


def test_render_failure_refuses_persistence_and_preserves_prior_file(tmp_path, monkeypatch):
    path, cfg = _setup(tmp_path)
    before = _write_prior(cfg)
    monkeypatch.setattr(
        "mediaflow.doctor._ffmpeg_version_process",
        lambda *a, **k: (_successful_process(f"{VERSION}\n"), VERSION, None),
    )
    monkeypatch.setattr(
        "mediaflow.doctor.run_process",
        lambda *a, **k: ProcessResult(
            state=OperationState.FAILED,
            returncode=1,
            stderr="Cannot open /dev/dri/renderD128: Permission denied",
            spawn_failed=False,
        ),
    )

    report = persist_capabilities(cfg, backends=("vaapi",))

    assert report.exit_code == EXPECTED_REFUSAL
    assert cfg.capabilities_path.read_bytes() == before


def test_failed_atomic_replace_preserves_valid_file_and_removes_tmp(tmp_path, monkeypatch):
    path, cfg = _setup(tmp_path)
    before = _write_prior(cfg)
    monkeypatch.setattr("mediaflow.capabilities.run_capability_tests", lambda *a, **k: _negative_caps())
    monkeypatch.setattr(
        "mediaflow.doctor.os.replace",
        lambda *a, **k: (_ for _ in ()).throw(OSError("fake replace failure")),
    )

    report = persist_capabilities(cfg, backends=("qsv", "vaapi"))

    assert report.exit_code == EXPECTED_REFUSAL
    assert cfg.capabilities_path.read_bytes() == before
    assert not cfg.capabilities_path.with_suffix(".tmp").exists()


def test_persisted_negative_facts_clear_unknown_hold_but_encode_still_blocks(tmp_path, monkeypatch):
    path, cfg = daemon_config(tmp_path)
    caps = _negative_caps()
    cfg.capabilities_path.write_text(json.dumps(caps), encoding="utf-8")

    class Completed:
        stdout = f"{VERSION}\n"

    monkeypatch.setattr("mediaflow.daemon.subprocess.run", lambda *a, **k: Completed())
    store = Store(cfg.db_path)
    store.initialize()
    try:
        daemon = Daemon(cfg, store, {}, config_path=path)
        daemon._check_ffmpeg()
        assert store.get_setting("capability_unknown_hold", "") == ""
        assert "capability-unknown" not in daemon.engine.pause_reasons

        from mediaflow.doctor import read_capabilities

        with pytest.raises(PlanError, match="no capable hardware encoder"):
            build(
                make_probe(tmp_path),
                capabilities=read_capabilities(cfg.capabilities_path),
            )
    finally:
        store.close()


def test_accept_backends_none_changes_report_class_only(tmp_path, monkeypatch):
    path, cfg = _setup(tmp_path)
    monkeypatch.setattr("mediaflow.doctor.run_capability_tests", lambda *a, **k: _negative_caps())
    monkeypatch.setattr("mediaflow.capabilities.run_capability_tests", lambda *a, **k: _negative_caps())

    report = run_doctor(
        cfg,
        config_path=path,
        presets_dir=path.parent / "presets.d",
        run_capabilities=True,
        backend_acceptance="none",
    )

    acceptance = next(c for c in report.checks if c.name == "backend-acceptance")
    assert acceptance.check_class == "informational"
    assert acceptance.detail == "no backend acceptance policy"
    assert not cfg.capabilities_path.exists()

    persisted = persist_capabilities(cfg, backends=("qsv", "vaapi"))
    assert persisted.exit_code == 0
    assert cfg.capabilities_path.is_file()
    data = json.loads(cfg.capabilities_path.read_text())
    assert data["backends"]["qsv"]["hevc8"] is False
    assert data["backends"]["vaapi"]["hevc8"] is False
