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

- `doctor._write_capabilities` exists and would create the parent and replace
  the file (`src/mediaflow/doctor.py:662-669`), but **no caller exists in
  `src/mediaflow` at this revision**. In particular, `run_doctor` does not call
  it. Doctor explicitly says capability facts are written by the daemon after a
  deliberate retest, never by doctor (`src/mediaflow/doctor.py:916-925`).
- `Daemon._write_capabilities` is the located production writer
  (`src/mediaflow/daemon.py:272-283`). It is called only when a prior capability
  file has an `ffmpeg_version`, the current version differs, and the automatic
  retest completes with a non-null `libvmaf` fact. The daemon then merges the
  results, records the current version, writes the file, and clears the
  `ffmpeg-changed` hold (`src/mediaflow/daemon.py:298-344`). A missing,
  incomplete, deferred or failed retest does not establish that file.

This creates the fresh-install bootstrap problem: the only production write
path requires a prior versioned file, but there is no initial writer.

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

**Result:** even a fully completed probe with `--accept-backends none` does not
produce the versioned on-disk state the daemon needs. It is evidence output for
John to review, not a usable bootstrap by itself. Default doctor also does not
create that state (`src/mediaflow/doctor.py:916-925`).

<!-- Page 2 -->

## 5. Service identity without `render`/`video` account membership

The main unit already supplies `User=mediaflow`, `Group=media`,
`SupplementaryGroups=render video`, `UMask=0002`, and the render device grant
(`systemd/mediaflow.service:10-23,48-53`). `systemd.exec(5)` documents that
`User=` initializes the account's group list and `SupplementaryGroups=` extends
it, so no account `usermod` is needed. Actual behavior on john-server's
systemd 259 remains unverified.

A future, separately approved persistence command could run in a transient
unit with the same identity and device access. The following is **an example
for the proposed flag in section 7; it does not work at current code** because
`--persist-capabilities` is not implemented:

```sh
# NOT AUTHORIZED: FUTURE DESIGN ONLY; current CLI rejects this flag.
# Run only after the new flag is separately reviewed, tested and approved.
sudo systemd-run --wait --pipe \
  -p User=mediaflow -p Group=media \
  -p SupplementaryGroups="render video" \
  -p UMask=0002 -p ProtectSystem=strict \
  -p RuntimeDirectory=mediaflow -p RuntimeDirectoryMode=2775 \
  -p ReadWritePaths=/srv/media \
  -p ReadWritePaths=/var/lib/mediaflow \
  -p ReadWritePaths=/run/mediaflow \
  -p DevicePolicy=closed \
  -p DeviceAllow=/dev/null rw \
  -p DeviceAllow=/dev/random rw \
  -p DeviceAllow=/dev/urandom rw \
  -p DeviceAllow=/dev/dri/renderD128 rw \
  /opt/mediaflow/venv/bin/mediaflow --config /etc/mediaflow/config.toml \
  doctor --capabilities --backends qsv,vaapi \
  --accept-backends none --persist-capabilities --json
```

This supplies render/video in the process context rather than the account
database. It must not run concurrently with another expensive operation:
capability probes take the exclusive processing slot
(`src/mediaflow/doctor.py:505-521`; `src/mediaflow/supervision.py:983-1024`).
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

There is **no supported documentation-only CLI route** at this revision:

- default doctor does not write;
- `doctor --capabilities` does not write;
- `--accept-backends none` changes acceptance, not persistence;
- the daemon's only writer requires a prior versioned file.

A hand-written JSON file is not acceptable: schema 2 alone would not prove
complete probes, and guessing `ffmpeg_version`, `completed`, backend facts or
`libvmaf` would fabricate evidence. Calling private helpers from a custom
Python one-liner is also not an approved route. It would be new operator code,
would bypass the reviewed CLI/acceptance boundary, and would be harder to
review and test than one explicit flag. Do not use either workaround.

The smallest honest production route therefore needs a small code change and
its own separate code-review task. Nothing in this document implements it.

## 7. Proposed smallest code change: `--persist-capabilities`

Add one explicit doctor option, **`--persist-capabilities`**, with this narrow
contract:

1. It is valid only together with `--capabilities`; using it alone is an error.
2. `cmd_doctor` passes a boolean into `run_doctor`, which already owns the
  `caps` result (`src/mediaflow/cli.py:433-455`;
  `src/mediaflow/doctor.py:821-845`).
3. After probing, persistence is allowed only when all are true:
   - `caps["completed"] is True`;
   - `caps["state"] == OperationState.SUCCEEDED.value`;
   - `caps["ffmpeg_version"]` is non-empty;
   - `caps["libvmaf"] is not None`;
   - every requested backend was actually probed, with no software backend.
4. Only then call the existing `_write_capabilities(config, caps)` helper
   (`src/mediaflow/doctor.py:662-669`). This preserves its atomic
   temporary-file/replace behavior and the nested `state_dir` path.
5. Any incomplete, deferred, cancelled, failed, unknown or spawn-failed result
   returns nonzero and **does not replace an existing valid file**. The new
   pre-write gate must enforce this rule: `_write_capabilities` itself
   unconditionally replaces when called (`src/mediaflow/doctor.py:662-669`);
   the tri-state docstring (`doctor.py:423-430`) is not enforcement.
6. `--accept-backends none` remains independent: it affects report acceptance,
   not whether completed facts may be persisted. Completed negative backend
   facts may be useful for remux bootstrap, but must not be presented as encode
   capability or as satisfying HW-001/HW-002.

Required future tests, not run here: first-file creation; complete negative
facts; incomplete/deferred/no-version preservation of a prior valid file;
non-null `libvmaf` requirement; no software; `state_dir` nesting; service
identity and render access; and proof that `--accept-backends none` changes
report class only. The change is small because it adds an explicit CLI gate
around the existing probe and writer rather than a new probe or persistence
format.

## 8. Acceptance boundary

Until that separately reviewed code change exists, this note supplies no
bootstrap command. Do not hand-edit `capabilities.json`, invoke private helpers,
or treat a doctor report as persisted state. If the flag is later implemented,
its command and evidence still require explicit approval before the probes and
write, and remux-only operation remains subject to every other checkpoint and
hardware gate.
