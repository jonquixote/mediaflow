#!/usr/bin/env bash
# Manually staged, create-only mediaflow installer. The payload is always the
# caller-supplied commit, never this script's own commit.
set -euo pipefail
umask 022

MODE=real
if [[ ${1:-} == "--check" ]]; then
    MODE=check
    shift
fi
if [[ $# -ne 1 || ! $1 =~ ^[0-9a-fA-F]{40}$ ]]; then
    echo "usage: tools/manual_install.sh [--check] <payload-40-hex-sha>" >&2
    exit 2
fi
PAYLOAD_SHA="$1"
TRUSTED_CHECKOUT="${MEDIAFLOW_SOURCE_REPO:-$HOME/mediaflow-src}"
PREFIX="${MEDIAFLOW_INSTALL_PREFIX:-/opt/mediaflow}"
CONFIG_DIR="${MEDIAFLOW_INSTALL_CONFIG_DIR:-/etc/mediaflow}"
STATE_DIR="${MEDIAFLOW_INSTALL_STATE_DIR:-/var/lib/mediaflow/state}"
DOC_DIR="${MEDIAFLOW_INSTALL_DOC_DIR:-/usr/share/doc/mediaflow}"
SYSTEMD_DIR="${MEDIAFLOW_INSTALL_SYSTEMD_DIR:-/etc/systemd/system}"
MEDIA_ROOT="${MEDIAFLOW_INSTALL_ROOT:-/srv/media}"
MANIFEST_PATH="$STATE_DIR/install-manifest.json"
STATE_PARENT="${MEDIAFLOW_INSTALL_STATE_PARENT:-$(dirname "$STATE_DIR")}"
FFMPEG_BIN="${MEDIAFLOW_FFMPEG:-/usr/lib/jellyfin-ffmpeg/ffmpeg}"
FFPROBE_BIN="${MEDIAFLOW_FFPROBE:-/usr/lib/jellyfin-ffmpeg/ffprobe}"
RENDER_NODE="${MEDIAFLOW_RENDER_NODE:-/dev/dri/renderD128}"
WHEELHOUSE="${MEDIAFLOW_WHEELHOUSE:-}"
PRIVILEGE="${MEDIAFLOW_MANUAL_PRIVILEGE-sudo}"
PRIV_ENV_LIST="MF_MANIFEST_PATH,MF_KIND,MF_PATH,MF_REPO,MF_REVISION,MF_STATE_DIR,MF_STATE_PARENT,WHEELHOUSE,FAKE_COMMAND_LOG"
UNITS=(mediaflow.service mediaflow-trash.service mediaflow-trash.timer mediaflow-doctor.service mediaflow-doctor.timer)

run() {
    printf '+ '
    printf '%q ' "$@"
    printf '\n'
    "$@"
}
run_priv() {
    if [[ -n "$PRIVILEGE" ]]; then
        run "$PRIVILEGE" --preserve-env="$PRIV_ENV_LIST" "$@"
    else
        run "$@"
    fi
}
plan() {
    printf 'WOULD: %s\n' "$*"
}
fail() {
    echo "refusing: $*" >&2
    exit 3
}
require_absent() {
    local path="$1"
    if [[ -L "$path" || -e "$path" ]]; then
        fail "conflict: $path already exists"
    fi
}
require_file() {
    local path="$1"
    [[ -f "$path" ]] || fail "required file missing: $path"
}
require_group_absent() {
    if getent group "$1" >/dev/null 2>&1; then
        fail "group already exists: $1"
    fi
}
require_stat() {
    local path="$1" expected="$2"
    local actual
    actual="$(stat -c '%a %U:%G' "$path")"
    [[ "$actual" == "$expected" ]] || fail "$path: expected $expected, found $actual"
}

stage0() {
    plan "re-run Stage 0 drift checks without changing the host"
    run uname -a
    run python3 --version
    run systemctl --version
    run stat -c '%U:%G %a %n' "$PREFIX" "$CONFIG_DIR" /var/lib/mediaflow "$MEDIA_ROOT" "$DOC_DIR" 2>&1 || true
    require_group_absent mediaflow
    require_group_absent media
    if getent passwd mediaflow >/dev/null 2>&1; then
        fail "user already exists: mediaflow"
    fi
    for group in render video; do
        getent group "$group" >/dev/null || fail "required existing group missing: $group"
    done
    require_file "$FFMPEG_BIN"
    require_file "$FFPROBE_BIN"
    run ls -ld "$FFMPEG_BIN" "$FFPROBE_BIN"
    run ls -l "$RENDER_NODE"
    require_stat "$STATE_PARENT" '755 root:root'
    if [[ -e "$STATE_PARENT/evidence" ]]; then
        require_stat "$STATE_PARENT/evidence" '755 root:root'
    fi
    require_absent /run/mediaflow
    require_absent "$STATE_DIR"
    require_absent "$PREFIX"
    require_absent "$CONFIG_DIR"
    require_absent "$DOC_DIR"
    require_absent "$MANIFEST_PATH"
    for unit in "${UNITS[@]}"; do
        require_absent "$SYSTEMD_DIR/$unit"
    done
    for file in "$CONFIG_DIR/config.toml" "$CONFIG_DIR/tmdb.env" "$CONFIG_DIR/notify.env"; do
        require_absent "$file"
    done
    run python3 "$TRUSTED_CHECKOUT/tools/service_state.py" "${UNITS[@]}"
    plan "Stage 0 complete; no drift or conflict detected"
}

stage0b() {
    plan "Stage 0B: archive payload $PAYLOAD_SHA and verify its Git tree"
    run stat -c '%U:%G %a %A %n' "$TRUSTED_CHECKOUT"
    run git -C "$TRUSTED_CHECKOUT" rev-parse "$PAYLOAD_SHA^{commit}"
    run git -C "$TRUSTED_CHECKOUT" archive --format=tar \
        --output="$EXPORT_PARENT/mediaflow.tar" "$PAYLOAD_SHA"
    run mkdir "$EXPORT_PARENT/tree"
    run tar -xf "$EXPORT_PARENT/mediaflow.tar" -C "$EXPORT_PARENT/tree"
    REPO="$EXPORT_PARENT/tree"
    run echo "$REPO"
    run git -C "$TRUSTED_CHECKOUT" rev-parse "$PAYLOAD_SHA^{tree}"
    run git init --quiet "$EXPORT_PARENT/verify"
    run git --git-dir="$EXPORT_PARENT/verify/.git" --work-tree="$REPO" config core.autocrlf false
    run git --git-dir="$EXPORT_PARENT/verify/.git" --work-tree="$REPO" config core.filemode true
    run git --git-dir="$EXPORT_PARENT/verify/.git" --work-tree="$REPO" add -A
    local actual expected
    actual="$(git --git-dir="$EXPORT_PARENT/verify/.git" --work-tree="$REPO" write-tree)"
    expected="$(git -C "$TRUSTED_CHECKOUT" rev-parse "$PAYLOAD_SHA^{tree}")"
    [[ "$actual" == "$expected" ]] || fail "exported tree $actual does not match payload tree $expected"
}

stage0c() {
    plan "Stage 0C: download exactly five lock wheels and setuptools into $WHEELHOUSE"
    run python3 -m pip download --dest "$WHEELHOUSE" \
        --require-hashes --only-binary=:all: -r "$REPO/requirements.lock"
    run python3 -m pip download --dest "$WHEELHOUSE" --only-binary=:all: 'setuptools>=69'
    WHEELHOUSE="$WHEELHOUSE" python3 - <<'PY'
import os
from pathlib import Path
root = Path(os.environ["WHEELHOUSE"])
expected = ("babelfish", "guessit", "python_dateutil", "rebulk", "tzdata", "setuptools")
files = sorted(root.iterdir())
if len(files) != 6 or any(not p.is_file() or p.suffix != ".whl" for p in files):
    raise SystemExit(f"expected exactly six wheels, found: {[p.name for p in files]}")
for package in expected:
    matches = [p for p in files if p.name.startswith(package + "-")]
    if len(matches) != 1:
        raise SystemExit(f"expected one {package} wheel, found: {[p.name for p in matches]}")
print("wheelhouse validated: " + ", ".join(p.name for p in files))
PY
    run sha256sum "$WHEELHOUSE"/*.whl
    sha256sum "$WHEELHOUSE"/*.whl > "$WHEELHOUSE/SHA256SUMS"
    run sha256sum --check "$WHEELHOUSE/SHA256SUMS"
}

manifest_append() {
    local kind="$1" path="$2"
    MF_MANIFEST_PATH="$MANIFEST_PATH" MF_KIND="$kind" MF_PATH="$path" run_priv python3 - <<'PY'
import json, os
from pathlib import Path
path = Path(os.environ["MF_MANIFEST_PATH"])
data = json.loads(path.read_text())
kind = os.environ["MF_KIND"]
created = os.environ["MF_PATH"]
if kind not in {"DIR", "FILE"} or not created.startswith("/"):
    raise SystemExit("invalid created_files entry")
if not any(item.get("path") == created for item in data["created_files"]):
    data["created_files"].append({"kind": kind, "path": created, "sha256": None})
path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
}

manifest_initial() {
    MF_MANIFEST_PATH="$MANIFEST_PATH" MF_REPO="$REPO" MF_REVISION="$PAYLOAD_SHA" \
        MF_STATE_DIR="$STATE_DIR" MF_STATE_PARENT="$STATE_PARENT" run_priv python3 - <<'PY'
import json, os, stat
from pathlib import Path
manifest = Path(os.environ["MF_MANIFEST_PATH"])
state = Path(os.environ["MF_STATE_DIR"])
preserved = []
for raw in (os.environ["MF_STATE_PARENT"], os.environ["MF_STATE_PARENT"] + "/evidence"):
    path = Path(raw)
    if path.exists():
        info = path.stat()
        preserved.append({"path": raw, "uid": info.st_uid, "gid": info.st_gid,
                          "mode": oct(stat.S_IMODE(info.st_mode))})
data = {
    "schema": 2,
    "revision": os.environ["MF_REVISION"],
    "repo": os.environ["MF_REPO"],
    "host_only": True,
    "test_mode": False,
    "model": "create-only",
    "created_files": [{"kind": "DIR", "path": str(state), "sha256": None}],
    "replaced": [],
    "preserved": preserved,
    "principals": {
        "mediaflow_group": "created-or-existing",
        "media_group": "created-or-existing",
        "mediaflow_user": "created-or-existing",
    },
}
manifest.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
}

manifest_finalize() {
    run_priv python3 -m json.tool "$MANIFEST_PATH" >/dev/null
    MF_MANIFEST_PATH="$MANIFEST_PATH" run_priv python3 - <<'PY'
import hashlib, json, os
from pathlib import Path
manifest = Path(os.environ["MF_MANIFEST_PATH"])
data = json.loads(manifest.read_text())
for item in data["created_files"]:
    path = Path(item["path"])
    item["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
manifest.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
PY
}

manifest_validate() {
    MF_MANIFEST_PATH="$MANIFEST_PATH" run_priv python3 - <<'PY'
import hashlib, json, os
from pathlib import Path
manifest = Path(os.environ["MF_MANIFEST_PATH"])
data = json.loads(manifest.read_text())
required = {"schema", "revision", "repo", "host_only", "test_mode", "model",
            "created_files", "replaced", "preserved", "principals"}
if set(data) != required or data["schema"] != 2 or data["model"] != "create-only":
    raise SystemExit("manifest top-level schema mismatch")
if data["host_only"] is not True or data["test_mode"] is not False:
    raise SystemExit("manifest mode mismatch")
paths = set()
for item in data["created_files"]:
    path = item.get("path", "")
    kind = item.get("kind")
    if not path.startswith("/") or path in paths or kind not in {"DIR", "FILE"}:
        raise SystemExit(f"invalid created_files entry: {item}")
    paths.add(path)
    p = Path(path)
    if not p.exists():
        raise SystemExit(f"created path missing: {path}")
    expected = item.get("sha256")
    if p.is_file():
        actual = hashlib.sha256(p.read_bytes()).hexdigest()
        if expected != actual:
            raise SystemExit(f"hash mismatch: {path}")
    elif expected is not None:
        raise SystemExit(f"non-file must have null hash: {path}")
for path in data["preserved"]:
    if set(path) != {"path", "uid", "gid", "mode"}:
        raise SystemExit("invalid preserved entry")
for name in ("mediaflow_group", "media_group", "mediaflow_user"):
    if data["principals"].get(name) != "created-or-existing":
        raise SystemExit("invalid principals")
if data["replaced"] != []:
    raise SystemExit("create-only manifest must not have replacements")
print(f"manifest validated: {len(paths)} created paths")
PY
    run_priv python3 "$REPO/tools/install_rollback.py" "$MANIFEST_PATH"
    run_priv find "$PREFIX" "$DOC_DIR" "$CONFIG_DIR" "$STATE_DIR" -xdev -printf '%y %p\n' | sort
}

stage1() {
    plan "Stage 1: create only the delegated system user and groups; no usermod"
    getent group mediaflow >/dev/null 2>&1 || run_priv groupadd --system mediaflow
    getent group media >/dev/null 2>&1 || run_priv groupadd --system media
    if ! id -u mediaflow >/dev/null 2>&1; then
        run_priv useradd --system --gid mediaflow --home-dir "$PREFIX" \
            --no-create-home --shell /usr/sbin/nologin mediaflow
    fi
    run getent passwd mediaflow || true
    run getent group mediaflow || true
    run getent group media || true
    run id mediaflow || true
}

stage2() {
    plan "Stage 2: nested state, manifest, code, offline venv, config placeholders"
    run_priv install -d -o mediaflow -g media -m 2775 "$STATE_DIR"
    run_priv install --version
    require_stat "$STATE_DIR" '2775 mediaflow:media'
    manifest_initial
    run_priv install -d -o root -g media -m 0750 "$CONFIG_DIR"
    manifest_append DIR "$CONFIG_DIR"
    run_priv install -d -o root -g media -m 0750 "$CONFIG_DIR/presets.d" "$CONFIG_DIR/experimental"
    manifest_append DIR "$CONFIG_DIR/presets.d"
    manifest_append DIR "$CONFIG_DIR/experimental"
    run_priv install -d -o mediaflow -g media -m 2775 "$STATE_DIR/backup" "$STATE_DIR/logs"
    manifest_append DIR "$STATE_DIR/backup"
    manifest_append DIR "$STATE_DIR/logs"
    run_priv install -d -o root -g root -m 0755 "$PREFIX"
    manifest_append DIR "$PREFIX"
    for item in pyproject.toml requirements.lock README.md src tools docs; do
        run_priv cp -R "$REPO/$item" "$PREFIX/"
        manifest_append FILE "$PREFIX/$item"
    done
    run_priv install -d -o root -g root -m 0755 "$DOC_DIR"
    manifest_append DIR "$DOC_DIR"
    run_priv cp -R "$REPO/docs/." "$DOC_DIR/"
    run_priv python3 -m venv "$PREFIX/venv"
    manifest_append FILE "$PREFIX/venv"
    run_priv "$PREFIX/venv/bin/pip" install --no-index --find-links "$WHEELHOUSE" \
        --require-hashes --only-binary=:all: -r "$PREFIX/requirements.lock"
    run_priv "$PREFIX/venv/bin/pip" install --no-index --find-links "$WHEELHOUSE" \
        --no-deps "$PREFIX"
    run_priv install -o root -g root -m 0644 "$REPO/config/config.toml.example" "$CONFIG_DIR/config.toml"
    manifest_append FILE "$CONFIG_DIR/config.toml"
    run_priv install -o root -g media -m 0640 "$REPO/config/tmdb.env.example" "$CONFIG_DIR/tmdb.env"
    manifest_append FILE "$CONFIG_DIR/tmdb.env"
    run_priv install -o root -g media -m 0640 "$REPO/config/notify.env.example" "$CONFIG_DIR/notify.env"
    manifest_append FILE "$CONFIG_DIR/notify.env"
    for preset in "$REPO"/presets/*.toml; do
        run_priv install -o root -g root -m 0644 "$preset" "$CONFIG_DIR/presets.d/$(basename "$preset")"
        manifest_append FILE "$CONFIG_DIR/presets.d/$(basename "$preset")"
    done
    run_priv install -o root -g root -m 0644 \
        "$REPO/presets/experimental/1080p-best-x265-mp4.toml" \
        "$CONFIG_DIR/experimental/1080p-best-x265-mp4.toml"
    manifest_append FILE "$CONFIG_DIR/experimental/1080p-best-x265-mp4.toml"
    run_priv sed -i 's|^state_dir = .*|state_dir = "/var/lib/mediaflow/state"|' "$CONFIG_DIR/config.toml"
    for path in "$PREFIX/build" "$PREFIX/mediaflow.egg-info" "$PREFIX/src/mediaflow.egg-info"; do
        if [[ -d "$path" ]]; then
            manifest_append FILE "$path"
        fi
    done
    require_stat "$STATE_DIR" '2775 mediaflow:media'
    require_stat "$STATE_DIR/backup" '2775 mediaflow:media'
    require_stat "$STATE_DIR/logs" '2775 mediaflow:media'
    manifest_finalize
    manifest_validate
}

stage3() {
    plan "Stage 3: install five units inactive; no reload, enable or start"
    if [[ ! -e "$SYSTEMD_DIR" ]]; then
        run_priv install -d -o root -g root -m 0755 "$SYSTEMD_DIR"
        manifest_append DIR "$SYSTEMD_DIR"
    fi
    for unit in "${UNITS[@]}"; do
        run_priv install -o root -g root -m 0644 "$REPO/systemd/$unit" "$SYSTEMD_DIR/$unit"
        manifest_append FILE "$SYSTEMD_DIR/$unit"
    done
    manifest_finalize
    manifest_validate
    plan "host-only stages complete; service and timers remain stopped"
}

EXPORT_PARENT=""
REPO=""
stage0
if [[ "$MODE" == check ]]; then
    plan "Stage 0B: git archive $PAYLOAD_SHA and verify its tree (not run in --check)"
    plan "Stage 0C: download and hash exactly six wheels in $WHEELHOUSE (not run in --check)"
    plan "Stage 1: create mediaflow/mediaflow user and media group only if absent; no usermod"
    plan "Stage 2: create nested state, write manifest before other writes, install payload, offline venv and placeholder config"
    plan "Stage 3: install five units without daemon-reload, enable or start"
    plan "finalize hashes and validate manifest plus tools/install_rollback.py in dry-run"
    exit 0
fi
[[ "${MEDIAFLOW_MANUAL_APPROVED:-}" == "1" ]] || fail "real mode requires MEDIAFLOW_MANUAL_APPROVED=1"
EXPORT_PARENT="$(mktemp -d /var/tmp/mediaflow-export.XXXXXXXX)"
REPO="$EXPORT_PARENT/tree"
if [[ -z "$WHEELHOUSE" ]]; then
    WHEELHOUSE="$(mktemp -d /var/tmp/mediaflow-wheelhouse.XXXXXXXX)"
fi
stage0b
stage0c
stage1
stage2
stage3
