# SPEC v1.0 addendum — explicit capability persistence

**DRAFT — NOT APPROVED FOR EXECUTION. This document does not authorize
installation, service activation, media initialization, or host changes.**

This is a small addendum to SPEC v1.0, not a replacement for it. It does not
edit `docs/SPEC.md` or `docs/INVARIANTS.md`. Doctor remains a read-only
preflight. The separate operator command below is the only new persistence
route. Every command shown is **NOT AUTHORIZED**.

## 1. CLI boundary

The CLI section in `docs/SPEC.md` previously had no explicit capability
persistence command. The existing daemon writer remains the automatic
ffmpeg-version-change retest (`src/mediaflow/daemon.py:298-344`). The new
operator command is:

```sh
# NOT AUTHORIZED: explicit operator-requested probe and persistence only.
/opt/mediaflow/venv/bin/mediaflow --config /etc/mediaflow/config.toml \
  capabilities persist --backends qsv,vaapi --json
```

`capabilities persist` is a separate operator mutation, not a doctor option.
`doctor` and `doctor --capabilities` never write `state_dir/capabilities.json`.
Doctor's DEPLOY-2 behavior and `docs/INVARIANTS.md` are unchanged.

## 2. Persistence gate

The subcommand probes through the existing supervised QSV/VAAPI path and writes
through the existing atomic `_write_capabilities` helper. It persists only
when all of these hold:

- `caps["completed"] is True`;
- `caps["state"] == OperationState.SUCCEEDED.value`;
- `ffmpeg_version` is non-empty and comes from the same configured binary used
  for the probes;
- `libvmaf` is not None (`False` is a valid negative fact);
- every requested backend has a complete record with `state == "succeeded"`,
  `incomplete` absent or `False`, `spawn_failed` absent or `False`, and
  non-null `available`/`hevc8`/`hevc10` facts;
- every requested backend was actually probed, with no software or unknown
  backend.

Completed **negative** backend facts may persist. Any incomplete, deferred,
cancelled, failed, spawn-failed, missing-version, null-`libvmaf`, missing
backend, or null backend fact refuses with **exit 5** and leaves an existing
valid file untouched. Exit 5 is distinct from doctor outcomes 0/2/3/4 and
ConfigError 4.

A render-device open or permission failure is incomplete, never a hardware
negative. If atomic replacement fails, the prior valid file remains and the
temporary file is removed.

## 3. Doctor acceptance remains independent

`doctor --accept-backends none` changes only doctor's report class. It does not
persist and is not an option to `capabilities persist`. Negative persisted
facts are not encode capability and do not satisfy HW-001 or HW-002. They may
satisfy only the daemon's version-presence check for remux bootstrap; encode
planning still requires a capable backend.

## 4. Path, ownership and probe artifacts

The persisted path is `state_dir/capabilities.json`
(`src/mediaflow/config.py:267-269`). With the nested manual-install layout,
that is `/var/lib/mediaflow/state/capabilities.json`.

The service identity owns the file as `mediaflow:media`. Ordinary creation
mode `0666` filtered by the unit's `UMask=0002` yields `0664`
(`systemd/mediaflow.service:20-23`).

Probe videos are created under `tempfile.TemporaryDirectory(prefix=
"mediaflow-caps-")` (`src/mediaflow/doctor.py:577-600`), normally `/tmp` or
`TMPDIR`, not the media library. `run_capability_tests` does not call
`Engine.start()` and does not require the media pipeline; it needs its runtime
lock directory and writable system temporary directory
(`src/mediaflow/doctor.py:538-554`). Full doctor acceptance still checks the
media layout (`src/mediaflow/doctor.py:1011-1046,1126-1149`).

### `ffmpeg_version` comes from the probe binary

`run_capability_tests` selects `ffmpeg` from its argument or `config.ffmpeg`
(`src/mediaflow/doctor.py:445-478`). It passes that same variable to
`_ffmpeg_version_process(ffmpeg, ...)` and assigns the returned value to
`results["ffmpeg_version"]` (`src/mediaflow/doctor.py:556-564`). It then passes
the same `ffmpeg` variable to `_encode_probe` for each requested backend
(`src/mediaflow/doctor.py:577-600`) and to the libvmaf filter probe
(`src/mediaflow/doctor.py:621-645`). Thus the persisted version belongs to the
binary used for the probes, not to an unrelated system ffmpeg. Empty stdout
becomes the sentinel `"unknown"` (`src/mediaflow/doctor.py:194-205`) and the
persistence gate refuses it (`src/mediaflow/capabilities.py:33-35`).

The main unit sets `PrivateTmp=yes` and permits writes only to
`/var/lib/mediaflow` and `/run/mediaflow` (`systemd/mediaflow.service:33-48`).
The transient example mirrors that private temporary directory, so its probe
videos are not written into the host's ordinary `/tmp` namespace. Actual
presence and accessibility of `/dev/dri/renderD128` on john-server is
**unverified**; the `DeviceAllow` line is only a configured grant, not evidence
that the device works.

## 5. Service identity and approval

The unit already supplies `User=mediaflow`, `Group=media`,
`SupplementaryGroups=render video`, `UMask=0002`, and the render device grant
(`systemd/mediaflow.service:10-23,48-53`). `systemd.exec(5)` documents that
`User=` initializes the account's group list and `SupplementaryGroups=` extends
it, so no account membership is added.

The following is the same service-identity shape used by the bootstrap note.
It creates a transient unit only with the main service stopped and only after
separate approval. It is **NOT AUTHORIZED**:

```sh
# NOT AUTHORIZED: example only; no host run is approved.
sudo systemd-run --wait --pipe \
  -p User=mediaflow -p Group=media \
  -p SupplementaryGroups="render video" \
  -p UMask=0002 -p ProtectSystem=strict -p PrivateTmp=yes \
  -p RuntimeDirectory=mediaflow -p RuntimeDirectoryMode=2775 \
  -p ReadWritePaths=/var/lib/mediaflow \
  -p ReadWritePaths=/run/mediaflow \
  -p DevicePolicy=closed \
  -p DeviceAllow=/dev/null rw \
  -p DeviceAllow=/dev/random rw \
  -p DeviceAllow=/dev/urandom rw \
  -p DeviceAllow=/dev/dri/renderD128 rw \
  /opt/mediaflow/venv/bin/mediaflow --config /etc/mediaflow/config.toml \
  capabilities persist --backends qsv,vaapi --json
```

A file produced while the daemon is already running requires an approved
restart: the `if prior:` branch does not clear the existing in-memory
`capability-unknown` reason (`src/mediaflow/daemon.py:298-303,357-366`).
Starting with the file already present avoids that stale hold. No probe or
restart is implicitly approved.

## 6. Later runs, overwrite and correcting a wrong negative

A later **complete** persistence run replaces the existing file atomically with
the new result: `_write_capabilities` writes and fsyncs a temporary file, then
calls `os.replace(tmp, path)` (`src/mediaflow/doctor.py:695-709`). There is no
automatic backup of the previous content, so preserve a separate known-good
copy before a later run if rollback may be needed. A later incomplete run
refuses and leaves the existing file unchanged.

If the daemon is running when a valid new file is written, an approved restart
is required. The `if prior:` branch clears only the database setting, not the
engine's existing in-memory `capability-unknown` reason
(`src/mediaflow/daemon.py:298-303,357-366`). Starting with the file already
present avoids that stale hold.

To correct a mistakenly persisted negative, run a new **complete** probe whose
result is correct; its atomic replace overwrites the mistaken file. An
incomplete or failed correction attempt is not evidence and does not correct
it. In that case stop, restore the separately preserved known-good copy or
obtain separate approval for removal and a fresh probe, and never hand-edit the
JSON to turn a negative into a positive.
