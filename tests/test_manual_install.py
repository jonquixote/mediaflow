"""Scratch-only rehearsal of tools/manual_install.sh; no host commands or devices."""

from __future__ import annotations

import hashlib
import json
import os
import stat
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PAYLOAD = "e7e9467e0abbf8d51d2ac9f6147249038754ceeb"
SCRIPT = ROOT / "tools" / "manual_install.sh"


def _python_fake() -> str:
    return r'''#!/usr/bin/python3
import os, shutil, sys
from pathlib import Path
args = sys.argv[1:]
log = os.environ.get("FAKE_COMMAND_LOG")
if log:
    with open(log, "a") as fh:
        fh.write("python3 " + " ".join(args) + "\n")
if len(args) >= 3 and args[:2] == ["-m", "pip", "download"]:
    dest = Path(args[args.index("--dest") + 1])
    dest.mkdir(parents=True, exist_ok=True)
    packages = ["setuptools"] if "setuptools>=69" in args else [
        "babelfish", "guessit", "python_dateutil", "rebulk", "tzdata"
    ]
    for package in packages:
        (dest / f"{package}-1.0.0-py3-none-any.whl").write_bytes(b"fake wheel")
    raise SystemExit(0)
if len(args) >= 3 and args[:2] == ["-m", "pip", "install"]:
    raise SystemExit(0)
if len(args) >= 3 and args[:2] == ["-m", "venv", "install"]:
    raise SystemExit(0)
if len(args) >= 3 and args[:2] == ["-m", "venv"]:
    target = Path(args[2])
    (target / "bin").mkdir(parents=True, exist_ok=True)
    pip = target / "bin" / "pip"
    pip.write_text("#!/bin/sh\nexit 0\n")
    pip.chmod(0o755)
    (target / "bin" / "python").symlink_to("/usr/bin/python3")
    raise SystemExit(0)
os.execv("/usr/bin/python3", ["/usr/bin/python3", *args])
'''


def _install_fake() -> str:
    return r'''#!/usr/bin/python3
import os, shutil, sys
from pathlib import Path
args = sys.argv[1:]
log = os.environ.get("FAKE_COMMAND_LOG")
if log:
    with open(log, "a") as fh:
        fh.write("install " + " ".join(args) + "\n")
if args == ["--version"]:
    print("install (fake GNU coreutils) 1.0")
    raise SystemExit(0)
mode = int(args[args.index("-m") + 1], 8)
if "-d" in args:
    for raw in args[args.index("-m") + 2:]:
        path = Path(raw)
        path.mkdir(parents=True, exist_ok=True)
        path.chmod(mode)
    raise SystemExit(0)
src, dst = Path(args[-2]), Path(args[-1])
if str(dst).endswith("/") or dst.is_dir():
    dst = dst / src.name
shutil.copyfile(src, dst)
dst.chmod(mode)
'''


def _stat_fake() -> str:
    return r'''#!/usr/bin/python3
import os, sys
path = sys.argv[-1]
if "var/lib/mediaflow/state" in path:
    print("2775 mediaflow:media")
elif "var/lib/mediaflow" in path:
    print("755 root:root")
else:
    os.execv("/usr/bin/stat", ["/usr/bin/stat", *sys.argv[1:]])
'''


def _service_stub() -> str:
    return r'''#!/bin/sh
cat <<EOF
Id=$1
LoadState=not-found
ActiveState=inactive
UnitFileState=
EOF
'''


def _prepare(tmp_path: Path) -> tuple[dict, Path]:
    checkout = tmp_path / "checkout"
    subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", str(ROOT), str(checkout)], check=True)
    fake = tmp_path / "fakebin"
    fake.mkdir()
    (fake / "python3").write_text(_python_fake())
    (fake / "install").write_text(_install_fake())
    (fake / "stat").write_text(_stat_fake())
    (fake / "systemctl").write_text(_service_stub())
    for name in ("python3", "install", "stat", "systemctl"):
        (fake / name).chmod(0o755)
    for name in ("groupadd", "useradd"):
        (fake / name).write_text("#!/bin/sh\nexit 0\n")
        (fake / name).chmod(0o755)
    root = tmp_path / "root"
    (root / "var/lib/mediaflow/evidence").mkdir(parents=True)
    (root / "usr/bin").mkdir(parents=True)
    (root / "dev/dri").mkdir(parents=True)
    (root / "usr/bin/ffmpeg").write_text("fake")
    (root / "usr/bin/ffprobe").write_text("fake")
    (root / "dev/dri/renderD128").write_text("fake")
    wheelhouse = tmp_path / "wheels"
    wheelhouse.mkdir()
    env = dict(os.environ)
    env.update({
        "PATH": f"{fake}:{env['PATH']}",
        "MEDIAFLOW_SOURCE_REPO": str(checkout),
        "MEDIAFLOW_INSTALL_PREFIX": str(root / "opt/mediaflow"),
        "MEDIAFLOW_INSTALL_CONFIG_DIR": str(root / "etc/mediaflow"),
        "MEDIAFLOW_INSTALL_STATE_DIR": str(root / "var/lib/mediaflow/state"),
        "MEDIAFLOW_INSTALL_STATE_PARENT": str(root / "var/lib/mediaflow"),
        "MEDIAFLOW_INSTALL_DOC_DIR": str(root / "usr/share/doc/mediaflow"),
        "MEDIAFLOW_INSTALL_SYSTEMD_DIR": str(root / "etc/systemd/system"),
        "MEDIAFLOW_INSTALL_ROOT": str(root / "srv/media"),
        "MEDIAFLOW_FFMPEG": str(root / "usr/bin/ffmpeg"),
        "MEDIAFLOW_FFPROBE": str(root / "usr/bin/ffprobe"),
        "MEDIAFLOW_RENDER_NODE": str(root / "dev/dri/renderD128"),
        "MEDIAFLOW_WHEELHOUSE": str(wheelhouse),
        "MEDIAFLOW_MANUAL_PRIVILEGE": "",
        "MEDIAFLOW_MANUAL_APPROVED": "1",
        "MEDIAFLOW_INSTALL_TEST": "1",
        "MEDIAFLOW_SYSTEMCTL": str(fake / "systemctl"),
        "FAKE_COMMAND_LOG": str(tmp_path / "commands.log"),
    })
    return env, root


def _run(env: dict, sha: str = PAYLOAD, *, check: bool = False) -> subprocess.CompletedProcess:
    args = ["bash", str(SCRIPT)]
    if check:
        args.append("--check")
    args.append(sha)
    return subprocess.run(args, env=env, capture_output=True, text=True, timeout=120)


def test_check_is_read_only_and_prints_all_actions(tmp_path):
    env, root = _prepare(tmp_path)
    proc = _run(env, check=True)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert "WOULD: Stage 0B:" in proc.stdout
    assert "WOULD: Stage 0C:" in proc.stdout
    assert "WOULD: Stage 1:" in proc.stdout
    assert "WOULD: Stage 2:" in proc.stdout
    assert "WOULD: Stage 3:" in proc.stdout
    assert not (root / "opt/mediaflow").exists()
    assert not (root / "var/lib/mediaflow/state").exists()
    assert not (tmp_path / "wheels" / "babelfish-1.0.0-py3-none-any.whl").exists()


def test_real_install_builds_payload_offline_and_manifest(tmp_path):
    env, root = _prepare(tmp_path)
    proc = _run(env)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    prefix = root / "opt/mediaflow"
    state = root / "var/lib/mediaflow/state"
    manifest_path = state / "install-manifest.json"
    assert (prefix / "pyproject.toml").is_file()
    assert (prefix / "tools/manual_install.sh").is_file() is False  # payload predates script
    assert (prefix / "venv/bin/pip").is_file()
    for unit in ("mediaflow.service", "mediaflow-trash.service", "mediaflow-trash.timer",
                 "mediaflow-doctor.service", "mediaflow-doctor.timer"):
        assert (root / "etc/systemd/system" / unit).is_file()
    data = json.loads(manifest_path.read_text())
    assert data["schema"] == 2
    assert data["revision"] == PAYLOAD
    assert data["host_only"] is True and data["test_mode"] is False
    assert data["model"] == "create-only" and data["replaced"] == []
    paths = {item["path"]: item for item in data["created_files"]}
    assert paths[str(state)]["kind"] == "DIR"
    assert paths[str(prefix / "venv")]["kind"] == "FILE"
    for item in data["created_files"]:
        path = Path(item["path"])
        assert path.exists()
        if path.is_file():
            assert item["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
        else:
            assert item["sha256"] is None
    config = (root / "etc/mediaflow/config.toml").read_text()
    assert 'dry_run = true' in config
    assert 'state_dir = "/var/lib/mediaflow/state"' in config
    assert "TMDB_READ_TOKEN=" not in config
    assert "NOTIFY_URL=" not in config
    wheels = list((tmp_path / "wheels").glob("*.whl"))
    assert len(wheels) == 6
    assert (tmp_path / "wheels/SHA256SUMS").is_file()
    commands = (tmp_path / "commands.log").read_text()
    assert "--no-index" in proc.stdout
    assert "usermod" not in commands
    assert "daemon-reload" not in commands
    assert " enable " not in commands
    assert " start " not in commands


def test_real_mode_requires_approval(tmp_path):
    env, root = _prepare(tmp_path)
    env["MEDIAFLOW_MANUAL_APPROVED"] = "0"
    proc = _run(env)
    assert proc.returncode != 0
    assert not (root / "opt/mediaflow").exists()


def test_check_refuses_existing_conflict(tmp_path):
    env, root = _prepare(tmp_path)
    (root / "opt/mediaflow").mkdir(parents=True)
    proc = _run(env, check=True)
    assert proc.returncode != 0
    assert "conflict" in proc.stderr


def test_payload_commit_must_exist(tmp_path):
    env, root = _prepare(tmp_path)
    proc = _run(env, "0" * 40)
    assert proc.returncode != 0
    assert not (root / "opt/mediaflow").exists()


def test_extra_wheel_stops_before_install(tmp_path):
    env, root = _prepare(tmp_path)
    (tmp_path / "wheels/seventh.whl").write_bytes(b"unexpected")
    proc = _run(env)
    assert proc.returncode != 0
    assert "expected exactly six wheels" in proc.stderr
    assert not (root / "opt/mediaflow").exists()


def test_rollback_dry_run_respects_modified_file_hash(tmp_path):
    env, root = _prepare(tmp_path)
    assert _run(env).returncode == 0
    config = root / "etc/mediaflow/config.toml"
    config.write_text(config.read_text() + "\n# local change\n")
    manifest = root / "var/lib/mediaflow/state/install-manifest.json"
    proc = subprocess.run(
        ["python3", str(root / "opt/mediaflow/tools/install_rollback.py"), str(manifest)],
        capture_output=True, text=True, timeout=30,
    )
    assert proc.returncode == 0
    assert str(config) not in proc.stdout
