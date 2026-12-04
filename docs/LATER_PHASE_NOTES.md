# Later-phase workflow notes — plans only

**DRAFT — NOT APPROVED FOR EXECUTION. This document does not authorize
installation, service activation, media initialization, or host changes.**

Nothing here is built or approved. These are future design notes, not new SPEC
requirements and not an installer/helper specification. SPEC remains v1.0.
Any future helper that extracts, moves, renames, deletes or publishes files
requires its **own design, safety review, tests and explicit John approval**.
No such helper is authorized by this document.

## 1. ZIP downloads and other non-video containers

### Current v1 boundary

- SPEC section 1 excludes **downloading** from v1 (`docs/SPEC.md:25-34`).
- SPEC section 4 says PROBED validates the container allowlist and finds the
  main video (`docs/SPEC.md:96-100`); section 7 SAF-13 requires the protocol
  whitelist, format allowlist and regular files (`docs/SPEC.md:210-225`).
- The accepted ffprobe demuxer families are Matroska/WebM, MOV/MP4, AVI,
  MPEG-TS/PS and ASF. ZIP is not accepted; unlisted demuxers fail the all-token
  allowlist test (`src/mediaflow/probe.py:27-59,93-107`).
- A directory is searched only for recognized video suffixes
  (`src/mediaflow/engine.py:61-64,3273-3279`). A lone archive is not extracted;
  if no candidate probes successfully, inspection produces `unsupported-format`
  (`src/mediaflow/engine.py:3285-3299`). Unsupported format is reject-only in
  the review vocabulary (`src/mediaflow/state.py:103-143`).

An audio-only but otherwise allowlisted container is not guaranteed the same
review path: planning raises `PlanError("source has no video stream")`, which
the engine handles as `planning-failed` (`src/mediaflow/plan.py:2062-2069`;
`src/mediaflow/engine.py:824-841`). Therefore a future design must not claim
uniform REVIEW handling for every non-video input.

### Later plan only

A future intake design may classify completed downloads **before** any entry
reaches a preset folder: reject or separately handle ZIP/archives, playlists,
audio-only and unknown content; never auto-extract untrusted archives into a
media root. Archive extraction would need explicit rules for path traversal,
symlinks, duplicate names, size/count limits, free space, incomplete downloads,
quarantine and cleanup. None is designed or approved here.

## 2. Missing hand-off from `/srv/transferbox/completed`

SPEC section 3 defines `_pipeline/inbox/` and
`_pipeline/convert/movies/<preset>/`, and states: **“A human moving an entry
into a preset folder is the trigger”** (`docs/SPEC.md:50-57`). The runbook's
Daily operation section likewise says to download into `_pipeline/inbox/`, then
move the movie folder into the chosen preset folder (`docs/RUNBOOK.md:62-70`).
The engine scans `convert_movies`, not inbox or an external completed directory
(`src/mediaflow/engine.py:615-653`). The shipped configuration has no
transferbox watch setting (`config/config.toml.example:16-21`;
`src/mediaflow/config.py:203-252`).

The requested wording for the gap is: **“a human or a later helper”** must
inspect a completed entry and move an eligible movie into
`/srv/media/_pipeline/convert/movies/<preset>/`. At this revision, however,
`/srv/transferbox/completed` and that exact quoted phrase are **not present** in
`docs/SPEC.md`; the citations above are the actual v1 human-trigger contract.
This is a documented verification limitation, not evidence that an automatic
hand-off exists.

A later helper would need, at minimum:

- completed/stable-file detection compatible with the engine's unchanged
  size/mtime and temporary-marker gate (`src/mediaflow/engine.py:737-757`);
- the ZIP/non-video/TV classification boundaries in these notes;
- explicit preset selection rather than guessing;
- source/destination filesystem analysis. Mediaflow's one-filesystem guarantee
  covers inbox, convert, work, review, failed, trash and movies, not
  `/srv/transferbox` (`docs/requirements.toml:24-30`);
- no-overwrite, symlink, regular-file, duplicate, crash/recovery, audit and
  failure-destination rules;
- proof that a hand-off does not itself approve live processing or bypass the
  dry-run/on-hardware gates.

No watcher, timer, move command or transferbox configuration is proposed for
execution.

## 3. TV episodes — later phase

SPEC section 1 explicitly excludes **TV** and makes the v1 goal movie-specific:
`Title (Year)` under `/srv/media/movies/` (`docs/SPEC.md:25-34`). The runbook's
input and publication model is likewise a movie folder and `Title (Year)`
(`docs/RUNBOOK.md:10-18`).

TV support should therefore be treated as a **new later-phase plan**, not an
existing v1 feature. The SPEC's explicit “phase 2” reservations concern the
encoder interface/segmented encoding and `resume_from`, not a promised TV
implementation (`docs/SPEC.md:32-34,238-240`). Calling TV “phase 2” here is a
planning label only.

A future TV design would need its own show/season/episode identity model,
series/season/episode naming and library layout, multi-episode/multi-video
rules, metadata provider behavior, review semantics, sidecars, direct-play
checks, tests and approval. The current movie planner requires a main video and
uses the movie-oriented workflow (`src/mediaflow/plan.py:2029-2069`); no episode
pipeline is built by these notes.

## 4. Common approval boundary

For all three gaps, mediaflow's probe/review behavior is a safety backstop, not
an archive manager, transferbox watcher or TV organizer. A later implementation
must preserve the v1 safety invariants unless John separately approves a SPEC
revision. In particular, any file-moving helper needs its own design and
approval covering atomicity, one-filesystem assumptions, no overwrite,
originals/trash, crash recovery, dry-run behavior and evidence. No code,
systemd unit, script, configuration or host change is included in this task.
