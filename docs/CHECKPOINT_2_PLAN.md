# CHECKPOINT 2 plan — service activation with `dry_run = true`

**DRAFT — NOT APPROVED FOR EXECUTION. This document does not authorize
installation, service activation, media initialization, or host changes.**

Every command below is **NOT AUTHORIZED**. This is a review plan for John, not
an approval record and not a script. Run nothing from it. CHECKPOINT 2 requires
a separate, explicit approval after its prerequisites and scope are reviewed.
SPEC remains v1.0.

## 1. Scope and two ordering constraints

The proposed scope is `systemctl daemon-reload`, activation of
`mediaflow.service` with `dry_run = true`, and read-only observation. The two
timers stay disabled/inactive and their two oneshot services stay inactive and
`static` (they have no `[Install]` section). The first
real conversion and `dry_run = false` remain behind CHECKPOINT 3; only the
minimal directory-layout prerequisite discussed below may need to move before
the CHECKPOINT 2 service start.

Two code facts affect the ordering:

1. **The daemon cannot start on the host-only layout alone.** `Engine.start()`
   requires `movies/`, `inbox/`, `convert/movies/`, `work/`, `review/`,
   `failed/`, and `trash/` to be directories and raises `EngineError` listing
   every missing path (`src/mediaflow/engine.py:257-267`). The default
   `manage_media_dirs=False` path deliberately does not create them
   (`src/mediaflow/engine.py:273-292`). Therefore the minimal media layout in
   `docs/CHECKPOINT_3_PLAN.md` section 3 must be created under its own explicit
   approval **before** the main service is started, even though real conversion
   remains behind CHECKPOINT 3. If that reordering is not approved, CHECKPOINT
   2 may stage and inspect the units but may not start `mediaflow.service`.
2. **A fresh live queue has a separate capability-bootstrap blocker.** On every
   daemon pass, `_check_ffmpeg()` runs `ffmpeg -version`; when no versioned
   capability file exists it adds the global `capability-unknown` hold
   (`src/mediaflow/daemon.py:285-300,357-366`). That hold is passed into every
   job start gate (`src/mediaflow/engine.py:3326-3353`). Default doctor does not
   probe, and even `doctor --capabilities` says doctor does not write the
   capability file (`src/mediaflow/doctor.py:916-925`); its `_write_capabilities`
   helper has no caller in `src/mediaflow` at this revision. The only located
   writer is the daemon's **version-change** retest path, which requires a prior
   version (`src/mediaflow/daemon.py:298-341`). Consequently a fresh daemon can
   run in dry-run and report this hold, but this plan does **not** claim that a
   doctor command clears it. Live conversion requires a separately designed,
   reviewed and approved resolution; no code or state-file workaround is
   proposed here.

These are stop conditions, not details to absorb silently.

## 2. What must be true first

- The host-only Stages 1–3 and F.2 acceptance in
  `docs/MANUAL_INSTALL_DRAFT.md` are complete, including manifest reconciliation
  and the five installed unit files. Stage 3 deliberately performs no reload,
  enable or start (`docs/MANUAL_INSTALL_DRAFT.md`, Stage 3).
- John has approved the exact CHECKPOINT 2 scope. The delegated-decision record
  approves no stage or command.
- The configuration still contains `dry_run = true`, `state_dir =
  "/var/lib/mediaflow/state"`, `root = "/srv/media"`, and the intended ffmpeg
  and ffprobe paths. `dry_run` defaults to true and is a live-reload key
  (`src/mediaflow/config.py:153,453`; `config/config.toml.example:16-20,47-48`).
- `/etc/mediaflow`, `presets.d/` and `experimental/` are `root:media 0750`,
  and secrets are `root:media 0640`, matching the manual plan's documented
  compatibility correction. With no supplementary memberships, the unit's
  `Group=media` cannot traverse the installer/SPEC example's
  `root:mediaflow 0750` (`systemd/mediaflow.service:10-12`;
  `docs/MANUAL_INSTALL_DRAFT.md`, section B).
- The nested state directory and its `backup/` and `logs/` children have the
  approved ownership/mode. The daemon creates its state database rather than
  using an observational read-only open (`src/mediaflow/cli.py:71-86,416-428`),
  and startup creates non-media runtime paths (`src/mediaflow/engine.py:273-286`).
- The minimal media-layout prerequisite above has been separately approved and
  accepted. `/srv/media/movies` must exist; the current `media_init.py` does not
  create it (`tools/media_init.py:11-25,55-88`). All seven startup paths must be
  on one filesystem (`src/mediaflow/engine.py:294-299`;
  `src/mediaflow/safety.py:292-306`).
- Only the two remux convert folders are enabled for any future job. The three
  video-encode presets are disabled and their folders are absent, as detailed
  in CHECKPOINT 3. A read-only inventory has confirmed that both remux folders
  are empty and that the entire pipeline contains only the approved directory
  skeleton. This matters both because the scanner examines every enabled
  preset child (`src/mediaflow/engine.py:615-653`) and because startup recovery
  deletes unknown `work/<child>` directories (`src/mediaflow/engine.py:2855-2865`).
  Existing `movies/` content is inventoried and preserved.
  No source has been dropped and there are no pre-existing jobs. This
  fresh-state condition matters because dry-run is a start gate, not a
  universal undo or stop for work already past planning (`docs/SPEC.md:283-286`;
  `src/mediaflow/engine.py:704-731,788-859`).
- Both timers are confirmed inactive/disabled; both oneshot services are
  confirmed inactive and `static`, not "disabled" (their unit files have no
  `[Install]` section: `systemd/mediaflow-trash.service:1-19`;
  `systemd/mediaflow-doctor.service:1-17`). The daily maintenance command
  performs a database backup and trash/failed retention operations
  (`src/mediaflow/cli.py:533-559`), so it is not part of this first activation.
- If John supplies real TMDb or notification tokens, he supplies them directly
  on the host at this checkpoint, never through repository or chat. Secret
  changes require daemon restart, not merely reload (`docs/SPEC.md:283-286`;
  `src/mediaflow/daemon.py:220-251`). The recommended first-run scope can keep
  the placeholders: doctor reports missing optional TMDb/notification
  configuration without contacting TMDb (`src/mediaflow/doctor.py:1119-1133`).
- No capability probe is implicitly approved. Default doctor invokes only the
  bounded `ffmpeg -version` subprocess; capability mode adds the actual
  hardware-only encode probes (`src/mediaflow/doctor.py:831-855,1194-1197`;
  `src/mediaflow/doctor.py:412-434,523-567`).

## 3. Exact units and activation commands

The five staged unit files are:

| Unit | Role at this checkpoint | Repository definition |
|---|---|---|
| `mediaflow.service` | The only unit proposed for enable/start now; runs the continuous daemon as `mediaflow:media` with `render video` supplementary groups | `systemd/mediaflow.service:8-23,55-56` |
| `mediaflow-trash.timer` | **Remain disabled/inactive**; daily at 04:45, persistent, with up to 300 s jitter | `systemd/mediaflow-trash.timer:1-10` |
| `mediaflow-trash.service` | **Do not start**; oneshot backup/retention command | `systemd/mediaflow-trash.service:1-19` |
| `mediaflow-doctor.timer` | **Remain disabled/inactive**; Mondays at 05:15, persistent, with up to 600 s jitter | `systemd/mediaflow-doctor.timer:1-10` |
| `mediaflow-doctor.service` | **Do not start on a schedule**; oneshot default doctor | `systemd/mediaflow-doctor.service:1-17` |

Proposed control-plane activation (each line individually reviewed and run by
John only after explicit approval):

```sh
# NOT AUTHORIZED: full content inventory immediately before activation.
# The fresh pipeline must contain only the approved directory skeleton: no
# sources, files, trash payloads or work/review/failed children. In particular,
# recovery deletes unknown work/<child> directories even in dry-run
# (src/mediaflow/engine.py:2855-2865); never start to "clean" unknown content.
find /srv/media/_pipeline -xdev -printf '%y %U:%G %m %P\n' | sort
# Also record the preserved library inventory; movies/ is not a preset scan.
find /srv/media/movies -xdev -maxdepth 2 -printf '%y %U:%G %m %P\n' | sort

# NOT AUTHORIZED: load the five staged unit definitions; starts nothing.
sudo systemctl daemon-reload

# NOT AUTHORIZED: confirm exactly what systemd has loaded before any start.
sudo systemctl cat mediaflow.service mediaflow-trash.service mediaflow-trash.timer mediaflow-doctor.service mediaflow-doctor.timer

# NOT AUTHORIZED: enable and start only the main daemon, with dry_run=true.
sudo systemctl enable --now mediaflow.service
```

`enable --now mediaflow.service` uses its `WantedBy=multi-user.target`
(`systemd/mediaflow.service:55-56`). It creates the runtime directory according
to `RuntimeDirectory=mediaflow` and mode `2775`
(`systemd/mediaflow.service:20-23`), opens/creates the state database, and
starts polling (`src/mediaflow/cli.py:416-428`; `src/mediaflow/daemon.py:36-63,
112-145`). It does not enable either timer.

**Not included in this checkpoint:** the following are shown only to make the
exclusion and reversal unambiguous. They would each need a later retention /
reporting approval.

```sh
# NOT AUTHORIZED — excluded future timer activation; do not run at CHECKPOINT 2.
sudo systemctl enable --now mediaflow-trash.timer
sudo systemctl enable --now mediaflow-doctor.timer

# NOT AUTHORIZED — excluded manual oneshot starts; do not run at CHECKPOINT 2.
sudo systemctl start mediaflow-trash.service
sudo systemctl start mediaflow-doctor.service
```

## 4. What to watch

All observation commands are also **NOT AUTHORIZED** for the builder. John may
use them only within an approved on-host checkpoint.

```sh
# NOT AUTHORIZED: service and timer state.
systemctl is-active mediaflow.service mediaflow-trash.service mediaflow-doctor.service
systemctl is-enabled mediaflow.service mediaflow-trash.timer mediaflow-doctor.timer
systemctl is-enabled mediaflow-trash.service mediaflow-doctor.service
systemctl is-active mediaflow-trash.timer mediaflow-doctor.timer
# Expected: main active/enabled; timers inactive/disabled; oneshots
# inactive/static (static is not disabled).

# NOT AUTHORIZED: bounded recent journal review; no follow command is needed.
journalctl -u mediaflow.service -b --no-pager -n 200

# NOT AUTHORIZED: observational CLI opens a read-only snapshot and does not
# create a missing state database (src/mediaflow/cli.py:71-86,145-180).
sudo -u mediaflow -g media /opt/mediaflow/venv/bin/mediaflow --config /etc/mediaflow/config.toml status --json
sudo -u mediaflow -g media /opt/mediaflow/venv/bin/mediaflow --config /etc/mediaflow/config.toml queue --json

# NOT AUTHORIZED: default, non-capability doctor only.
sudo -u mediaflow -g media /opt/mediaflow/venv/bin/mediaflow --config /etc/mediaflow/config.toml doctor --json
```

Stop and review if any of these occurs:

- the unit repeatedly restarts (`Restart=on-failure`, `RestartSec=15`,
  `systemd/mediaflow.service:14-18`);
- the journal reports missing media paths, a database/integrity failure, config
  rejection, or an unexpected subprocess;
- status does not say dry-run on, or shows a job beyond `PLANNED`;
- `capability-unknown`, `ffmpeg-missing`, `ffmpeg-changed`, `thermal-*`, AC,
  space or Jellyfin guards appear (record them; do not bypass them);
- any timer or oneshot became active, or any library entry moved, appeared in
  `movies/`, or entered trash;
- a source was dropped inadvertently. Do not try to compensate by flipping
  configuration or manually deleting work; stop the service and preserve the
  evidence.

Expected dry-run state writes include SQLite state/history, `status.json`,
`progress.json`, log/runtime files and per-job `work/<id>/job.json` snapshots
(`src/mediaflow/engine.py:257-286,334-339,3649-3719`;
`src/mediaflow/daemon.py:36-63`). These writes are **not** evidence of a media
conversion.

## 5. Stop and reverse

For an urgent stop, stop only the main service first. SIGTERM/SIGINT invokes
the daemon's shutdown path (`src/mediaflow/daemon.py:147-160`), and
`KillMode=mixed` with `TimeoutStopSec=120` governs systemd's stop behavior
(`systemd/mediaflow.service:15-18`). During an active operation, shutdown marks
it interrupted and prevents another stage/job from starting; the original is
not deliberately published after an accepted shutdown
(`src/mediaflow/engine.py:442-460,683-686,976-1039`).

```sh
# NOT AUTHORIZED: stop the daemon.
sudo systemctl stop mediaflow.service

# NOT AUTHORIZED: prevent future automatic starts; does not remove unit files,
# accounts, configuration, state, media, or the install manifest.
sudo systemctl disable mediaflow.service

# NOT AUTHORIZED: defensive reversal only if a timer was enabled by mistake.
sudo systemctl disable --now mediaflow-trash.timer mediaflow-doctor.timer

# NOT AUTHORIZED: defensive stop only if an oneshot was started by mistake.
sudo systemctl stop mediaflow-trash.service mediaflow-doctor.service
```

After stopping, inspect the journal, status snapshot and queue before any
restart. A disable is not an uninstall and does not reverse media-layout or
state changes. Recovery from a half-completed conversion belongs to CHECKPOINT
3 and the runbook, not to an ad hoc `rm`, `mv`, database edit or unit removal.

## 6. What `dry_run = true` guarantees — and what it does not

### For a fresh job

- Scanning can create a job record; probing and planning can run. A dry-run plan
  is saved and `_step_plan()` returns without transitioning to `ENCODING`
  (`src/mediaflow/engine.py:615-653,759-859`).
- `_next_job()` skips a PLANNED dry-run job, and a PLANNED job with a saved
  dry-run plan returns without advancing (`src/mediaflow/engine.py:655-673,
  704-707`). Thus the ordinary fresh-job path does not invoke the production
  ffmpeg operation, verification, publish or retire stages.
- A dry-run review is recorded in the plan/job state rather than parking the
  original in `review/` (`src/mediaflow/engine.py:2423-2448`). Flipping dry-run
  off causes a PLANNED job to be re-planned once; flipping back also re-plans
  (`src/mediaflow/engine.py:819-858`; `src/mediaflow/daemon.py:260-266`).

### Not guaranteed

- **Not “no writes.”** Database, logs, status/progress, locks and job snapshots
  are written as cited above.
- **Not “no subprocesses.”** Source inspection uses ffprobe, and every daemon
  pass checks `ffmpeg -version` (`src/mediaflow/daemon.py:122-129,285-300`;
  `src/mediaflow/engine.py:759-785,3263-3274`). Default doctor also runs
  `ffmpeg -version` (`src/mediaflow/doctor.py:831-855`).
- **Not “no encoding process under any circumstance.”** An ffmpeg version
  change with a prior capability file triggers the daemon's hardware-only QSV /
  VAAPI capability retest, independent of the job dry-run gate
  (`src/mediaflow/daemon.py:301-341`; `src/mediaflow/doctor.py:523-567`). This
  must be watched and separately accepted; the initial deployment must never
  probe software/x265 (`src/mediaflow/doctor.py:432-438`).
- **Not a rollback of work already past PLANNING.** The state machine continues
  to dispatch `ENCODING`, `ENCODED`, `VERIFIED`, `NAMED`, `PUBLISHED` and
  `RETIRED`; those branches have no blanket dry-run check
  (`src/mediaflow/engine.py:678-731`). The spec expressly says work already past
  PLANNING completes under its recorded plan (`docs/SPEC.md:283-286`). The
  fresh-install/no-active-jobs precondition is therefore mandatory.
- **Not “no deletion under arbitrary pre-existing content.”** Startup recovery
  removes unknown non-symlink `work/<child>` directories through FileSafety,
  even with dry-run on (`src/mediaflow/engine.py:2855-2865`). The full empty-
  pipeline inventory is therefore a safety prerequisite, not a cosmetic check.
- **Not network silence.** Naming can use TMDb when a token is configured
  (`src/mediaflow/engine.py:3513-3541`), and housekeeping can send review or
  paused notifications when a notifier is configured
  (`src/mediaflow/engine.py:583-610`; `src/mediaflow/cli.py:416-427`). Placeholder
  secrets avoid those optional integrations.
- **Not maintenance safety.** The excluded maintenance oneshot backs up the DB
  and runs retention even though the main workflow is dry-run
  (`src/mediaflow/cli.py:533-559`; `src/mediaflow/engine.py:3208-3258`). Keep the
  trash timer off.
- **Not proof that live conversion is ready.** All registry items remain
  unverified until John's recorded on-box evidence changes their status
  (`docs/hardware_checks.toml:1-3`; `docs/QUESTIONS.md:1-11`). The scoped
  CHECKPOINT 3 waiver, if John approves it, is separate from this activation.

## 7. CHECKPOINT 2 acceptance record (blank; not approval)

| Observation | Required result | Recorded evidence |
|---|---|---|
| Exact revision/config reviewed | Pinned revision; `dry_run=true`; nested state path | |
| Main unit | Active once, stable, no restart loop | |
| Other four units | Timers disabled/inactive; oneshots inactive/static | |
| Jobs | None beyond PLANNED; no media moved/published/retired | |
| Journal/status | No unexplained failure; all holds recorded | |
| Default doctor | No capability flag; output and exit class captured | |
| Capability bootstrap | `capability-unknown` **not** claimed resolved by doctor | |
| CHECKPOINT 3 | Still unapproved; `dry_run=false` not performed | |
