# Capability bootstrap note — unapproved design

**DRAFT — NOT APPROVED FOR EXECUTION. This document does not authorize
installation, service activation, media initialization, or host changes.**

Every command below is **NOT AUTHORIZED**. This is analysis and a proposed
smallest code-change design, not a supported workaround and not approval to
change code. SPEC remains v1.0. No command or design in this note was executed.

<!-- Page 1 -->

## 1. What `capabilities.json` is, and who writes it

The configured path is `state_dir/capabilities.json`
(`src/mediaflow/config.py:267-269`), which is
`/var/lib/mediaflow/state/capabilities.json` under the manual draft's nested
layout. `read_capabilities` accepts only the current tri-state schema
(`capabilities_schema = 2`); a missing, unreadable, malformed or pre-schema
file becomes `{}` (`src/mediaflow/doctor.py:35-55`). A JSON file with an
`ffmpeg_version` but no current tri-state schema is therefore not evidence.

Two similarly named writers must not be confused:

- `doctor._write_capabilities` exists and creates the parent and replaces the
  file (`src/mediaflow/doctor.py:695-709`). Before the new subcommand it had no
  caller in `src/mediaflow`. In particular, `run_doctor` does not call it.
  Doctor explicitly says capability facts are written by the daemon after a
  deliberate retest, never by doctor (`src/mediaflow/doctor.py:956-965`). The
  new caller is the separate `capabilities persist` operator path
  (`src/mediaflow/capabilities.py:66-73`).
- `Daemon._write_capabilities` is the located production writer
  (`src/mediaflow/daemon.py:272-283`). It is called only when a prior capability
  file has an `ffmpeg_version`, the current version differs, and the automatic
  retest completes with a non-null `libvmaf` fact. The daemon then merges the
  results, records the current version, writes the file, and clears the
  `ffmpeg-changed` hold (`src/mediaflow/daemon.py:298-344`). A missing,
  incomplete, deferred or failed retest does not establish that file.

Before the explicit subcommand described below, this created the fresh-install
bootstrap problem: the daemon write path required a prior versioned file. The
new `capabilities persist` operator subcommand adds a second, separately gated
writer for complete tri-state probe facts; doctor itself remains read-only.

## 2. What the daemon needs before it starts work

The daemon process can start and write dry-run state. At startup it takes the
single-writer lock, starts the engine, and calls `_check_ffmpeg` before the
first tick and again during the loop (`src/mediaflow/daemon.py:112-145`).
`_check_ffmpeg` itself runs `ffmpeg -version` (`src/mediaflow/daemon.py:285-300`).

If no prior `ffmpeg_version` exists, it adds the global `capability-unknown`
hold and records `capability_unknown_hold`
(`src/mediaflow/daemon.py:357-366`). `_start_gate` passes all global pause
reasons to the guard for every job (`src/mediaflow/engine.py:3326-3353`;
`src/mediaflow/guards.py:1407-1414`). Therefore:

- process startup and dry-run probing/planning are possible;
- a fresh PLANNED job that must execute is held;
- this is not a statement that service startup itself crashes;
- `run --force` filters only schedule reasons, not `capability-unknown`
  (`src/mediaflow/engine.py:3354-3359`). It is not a bypass.

Other guards (AC, temperature, space, Jellyfin activity, user pause and ffmpeg
version changes) are independent and still apply.

## 3. Does the gate apply to remux-only presets?

**Yes, at current code.** Remux planning does not choose a hardware backend;
backend selection is in the `action == "encode"` branch, while remux copies
codec, geometry and bit depth (`src/mediaflow/plan.py:2181-2189,2232-2249`).
That does not bypass the global start gate. A remux still enters the
`ENCODING` state and `_step_encode`, whose first operation is the common start
gate (`src/mediaflow/engine.py:709-717,896-908`).

Thus “no hardware encoder is needed for video copy” and “no capability hold
applies” are not equivalent. The hold is action-independent. A versioned file
with completed **negative** hardware facts can satisfy the daemon's
`ffmpeg_version` check for remux, but it is not encode acceptance evidence.
Encode presets still need their capable-backend and on-hardware requirements.

## 4. What `doctor --capabilities --accept-backends none` does

`--capabilities` runs the explicitly approved QSV/VAAPI probes; software is
rejected (`src/mediaflow/cli.py:433-449`). The probes produce tri-state facts:
completed `True` or `False`, and `None` for incomplete, deferred or spawn-failed
work (`src/mediaflow/doctor.py:412-434`). Temporary 8-bit and 10-bit outputs are
created, with the second probe suppressed after an incomplete first
(`src/mediaflow/doctor.py:523-597`). A complete run also obtains the `libvmaf`
fact (`src/mediaflow/doctor.py:621-659`).

`--accept-backends none` changes only report classification: backend checks are
informational and the appended backend-acceptance check says “no backend
acceptance policy” (`src/mediaflow/doctor.py:743-796`). It does **not** suppress
probes, turn an incomplete result into a complete one, or persist the results.
`cmd_doctor` prints the report and returns its exit code without calling a
capability writer (`src/mediaflow/cli.py:433-455`).

**Result:** `--accept-backends none` alone still does not produce on-disk
state. It is independent of persistence. A completed probe also needs the
separate `capabilities persist` operator command and its pre-write gate;
doctor never writes (`src/mediaflow/doctor.py:956-965`). Negative completed
facts may be persisted for remux bootstrap, but are not encode capability or
HW-001/002 acceptance evidence.

<!-- Page 2 -->

## 5. Service identity without `render`/`video` account membership

The main unit already supplies `User=mediaflow`, `Group=media`,
`SupplementaryGroups=render video`, `UMask=0002`, and the render device grant
(`systemd/mediaflow.service:10-23,48-53`). `systemd.exec(5)` documents that
`User=` initializes the account's group list and `SupplementaryGroups=` extends
it, so no account `usermod` is needed. Actual behavior on john-server's
systemd 259 remains unverified.

The implemented `capabilities persist` operator command can run in a transient
unit with the same identity and device access. It remains **NOT AUTHORIZED**,
and the new subcommand must be used only after separate approval:

```sh
# NOT AUTHORIZED: the subcommand is implemented, but no host run is approved.
# Run only after separate approval.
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

`run_capability_tests` chooses `ffmpeg` from its argument or `config.ffmpeg`
(`src/mediaflow/doctor.py:445-478`). It passes that same variable to
`_ffmpeg_version_process(ffmpeg, ...)` and stores the result in
`results["ffmpeg_version"]` (`src/mediaflow/doctor.py:556-564`), then passes
the identical variable to each `_encode_probe` and the libvmaf filter probe
(`src/mediaflow/doctor.py:577-600,621-645`). The persisted version therefore
comes from the same binary used by the probes. Empty version stdout becomes
`"unknown"` (`src/mediaflow/doctor.py:194-205`) and is refused
(`src/mediaflow/capabilities.py:33-35`).

The main unit sets `PrivateTmp=yes` and permits writes only to
`/var/lib/mediaflow` and `/run/mediaflow` (`systemd/mediaflow.service:33-48`).
The transient example mirrors that private temporary directory, so its probe
videos are not written into the host's ordinary `/tmp` namespace. Actual
presence and accessibility of `/dev/dri/renderD128` on john-server is
**unverified**; `DeviceAllow` is a configured grant, not evidence of a working
render device.

This supplies render/video in the process context rather than the account
database. It must not run concurrently with another expensive operation:
capability probes take the exclusive processing slot
(`src/mediaflow/doctor.py:538-554`; `src/mediaflow/supervision.py:983-1024`).
The transient `RuntimeDirectory` properties create the configured runtime
directory before the main service starts (`systemd/mediaflow.service:20-23`).
Run the transient unit **only with the main service stopped**, both to avoid
processing-slot overlap and to avoid sharing that directory's lifecycle with
an active main unit. If a file is produced while the main daemon is already
running, an approved restart is still required: the `if prior:` branch clears
the database setting but not the engine's existing in-memory
`capability-unknown` reason (`src/mediaflow/daemon.py:298-303,357-366`).
Starting with the file already present avoids that stale hold. No probe or
restart is implicitly approved by this note.

## 6. Is there a documentation-only route?

Before this implementation there was no supported CLI route. The new
`capabilities persist` operator subcommand is the deliberately small production
route; it is not a documentation-only workaround and no host run has been
approved.

A hand-written JSON file remains unacceptable: schema 2 alone would not prove
complete probes, and guessing `ffmpeg_version`, `completed`, backend facts or
`libvmaf` would fabricate evidence. Calling private helpers from a custom
Python one-liner is also not an approved route because it bypasses the reviewed
CLI/acceptance boundary. Do not use either workaround.

## 7. Implemented smallest code change: `capabilities persist`

The implemented explicit operator subcommand, **`capabilities persist`**, has
this narrow contract:

1. It is a separate command, not a doctor option. Doctor never receives a
   persistence flag and never writes state (`src/mediaflow/cli.py:433-458`).
   `cmd_capabilities` loads the configuration and calls the persistence
   function; an unsupported backend is refused before probing.
2. `persist_capabilities` invokes the same fake-or-real
   `run_capability_tests` used by doctor, then applies its own gate
   (`src/mediaflow/capabilities.py`). The doctor report and its
   `--accept-backends` policy are not inputs to persistence.
3. Persistence is allowed only when all are true:
   - `caps["completed"] is True`;
   - `caps["state"] == OperationState.SUCCEEDED.value`;
   - `caps["ffmpeg_version"]` is non-empty and comes from the same configured
     ffmpeg binary used for the probes;
   - `caps["libvmaf"] is not None` (`False` is a valid negative fact);
   - every requested backend has a complete record with `state == "succeeded"`,
     `incomplete` absent or `False`, `spawn_failed` absent or `False`, and
     non-null `available`/`hevc8`/`hevc10` facts;
   - only QSV/VAAPI was requested. Software and unknown backends are refused
     before probing.
4. Only then is the existing atomic `_write_capabilities(config, caps)` helper
   called (`src/mediaflow/doctor.py:695-709`). It writes the current tri-state
   schema under the nested `state_dir` path.
5. Any incomplete, deferred, cancelled, failed, unknown or spawn-failed result
   returns **exit 5**, distinct from probe/doctor outcomes 0/2/3/4 and from
   ConfigError 4, and does not replace an existing valid file. The new
   pre-write gate enforces that rule; `_write_capabilities` itself replaces
   when called (`src/mediaflow/doctor.py:695-709`). If atomic replacement
   fails, the previous file remains and the temporary `.tmp` file is removed.
6. Doctor's `--accept-backends none` remains independent: it changes only
   doctor's report acceptance class and never writes. The separate persist
   subcommand has no acceptance-policy option. Completed negative backend facts
   may be useful for remux bootstrap, but must not be presented as encode
   capability or as satisfying HW-001/HW-002.
7. A render-device open or permission failure is classified as incomplete, not
   as a hardware negative. The persistence gate therefore refuses it and leaves
   any prior valid file unchanged.

Verification with fake probes and scratch paths only: first-file creation;
complete negative facts; incomplete/deferred/cancelled/failed/no-version
preservation; null `libvmaf`; no software; nested `state_dir`; render-open
failure; failed atomic replacement and temporary cleanup; daemon hold removal
with negative facts while encode planning still fails; and independence of
`--accept-backends none`. The change is small because it adds an explicit CLI
gate around the existing probe and writer rather than a new probe or format.

## 8. Probe paths, file ownership and acceptance boundary

Probe outputs are written under `tempfile.TemporaryDirectory(prefix=
"mediaflow-caps-")` (`src/mediaflow/doctor.py:577-600`), which means the
system temporary directory (normally `/tmp`, or `TMPDIR` if set), **not** the
media library. `run_capability_tests` itself does not call `Engine.start()` and
does not require the media pipeline to exist; it needs the configured runtime
lock directory and writable system temporary directory
(`src/mediaflow/doctor.py:538-554`; `src/mediaflow/supervision.py:983-1024`).
A full `run_doctor` subsequently reports missing media paths and enabled-preset
folders as doctor failures (`src/mediaflow/doctor.py:1011-1046,1126-1149`), so
media initialization is still required for full doctor acceptance, but not for
the capability probe operation itself.

The file is created by the service identity. Its owner/group are therefore
`mediaflow:media` when run with the unit identity. `tmp.write_text` creates the
file with ordinary `0666` permissions filtered by the process umask, yielding
`0664` under the unit's `UMask=0002` (`systemd/mediaflow.service:20-23`;
`src/mediaflow/doctor.py:695-709`). No recursive ownership change is needed.

The implemented command remains **NOT AUTHORIZED**. Do not hand-edit
`capabilities.json`, invoke private helpers, or treat a printed doctor report
as persisted state. Before any real probe/write, record separate approval for
the exact transient unit, binary, backends, and state path. Persist refusal is
exit **5**; a null `libvmaf` refuses rather than writing. Remux-only operation
remains subject to every other checkpoint and hardware gate.

## 9. Later complete runs and correcting a wrong negative

A later **complete** persistence run atomically replaces the existing file:
the helper writes and fsyncs a temporary file, then calls `os.replace(tmp,
path)` (`src/mediaflow/doctor.py:695-709`). There is no automatic backup, so
preserve a separate known-good copy before a later run if rollback may be
needed. A later incomplete run refuses and leaves the old file unchanged.

If the daemon is running when a valid new file is written, an approved restart
is required because `if prior:` clears only the database setting, not the
engine's in-memory `capability-unknown` reason
(`src/mediaflow/daemon.py:298-303,357-366`). Starting with the file already
present avoids that stale hold.

To correct a mistakenly persisted negative, run a new **complete** probe whose
result is correct; its atomic replace overwrites the mistaken file. An
incomplete or failed correction attempt is not evidence and does not correct
it. Stop, restore the separately preserved known-good copy or obtain separate
approval for removal and a fresh probe, and never hand-edit the JSON to turn a
negative into a positive.
