# Manual installation plan — DRAFT

**DRAFT — NOT APPROVED FOR EXECUTION. This document does not authorize
installation, service activation, media initialization, or host changes.**

| Field | Value |
|---|---|
| Status | Draft for review; **unapproved**; no stage may be executed |
| Starting reference | `c667ce77170e2cb84abbfeb60db8d6749e2f1438` (branch `pass-d-install-lock`; this draft is revised at its branch head — re-pin at approval time) |
| SPEC | v1.0 (see `docs/SPEC.md`; safety subset in generated `docs/INVARIANTS.md`) |
| Installer state | `install.sh` is sandbox-only (locked); this draft does **not** unlock it |
| Every command below | **NOT AUTHORIZED** — shown for review of intent only |
| Reviewed base | `c667ce77170e2cb84abbfeb60db8d6749e2f1438` for this documentation revision; re-pin at approval time |

## Delegated decisions (planning choices — no stage or command approved)

On **2026-12-02 at 03:08 PST**, John said **"You decide"** and delegated these
planning choices to the assistant. The choices below are now the draft's
baseline; the earlier recommendation analysis remains so John can review the
reasoning and alternatives. **John may change any entry before CHECKPOINT 1.**
The record approves **no stage and no command**: the document and all commands
remain unapproved and NOT AUTHORIZED, and each checkpoint still requires its
own explicit approval.

| Decision | Delegated choice (2026-12-02) | Main alternative | Scope if separately approved at a checkpoint | Where |
|---|---|---|---|---|
| State directory location/ownership | Nested `state_dir`: `/var/lib/mediaflow/state`, `mediaflow:media 2775`; parent stays `root:root 755`; `evidence/` untouched | Change ownership of the top-level directory to `mediaflow:media 2775` | The `state_dir` config edit and creation of the nested directory (one added entry under an unchanged parent) | C.3 item 1, C.7 (option D) |
| Account creation | Create user `mediaflow` and groups `mediaflow`+`media` (all observed absent) | Reuse existing accounts (none exist to reuse) | Stage 1's `groupadd`/`useradd` commands | C.3 item 2, Stage 1 |
| Supplementary memberships (`media`, `render`, `video`) | Add `mediaflow` to **none** of them; `Group=media` and `SupplementaryGroups=render video` are supplied by the unit | Add all three memberships (installer parity) | No membership command; Stage 1 contains only commented parity alternatives | C.3 item 2, inventory item 4, Stage 1 |
| Procedure form | Hand-run for the host-only stages; Stage 1 account reconciliation plus read-only manifest/filesystem reconciliation after Stages 2 and 3; no helper script | A reviewed helper script | The hand-run procedure, its checkpoints, and the reconciliation steps | C.6, Stage 2 reconciliation |
| Venv network policy | One online window: the five hashed, binary-only lock wheels plus `setuptools` for the local package build; offline wheelhouse fallback | A fully offline wheelhouse from the start | The network window (or the wheelhouse route) and its scope | C.3 item 5, Stage 2 (7) |
| Secrets | Install example placeholders at the host-only stage; real tokens supplied by John only at CHECKPOINT 2, never through the repository or chat | Supplying tokens earlier | Placeholder installation now, and the token-handling rule | C.3 item 4, Stage 2 (8), F.3 |

### Delegated-decision record (not a stage-approval record)

John delegated the choice on 2026-12-02; the assistant selected the entries
below. John may change any entry before CHECKPOINT 1. **This record approves no
stage and no command.** CHECKPOINT 1, CHECKPOINT 2 and CHECKPOINT 3 remain
separate, explicit gates.

| Decision | Delegated option | Date |
|---|---|---|
| State directory location/ownership | Nested `/var/lib/mediaflow/state`, `mediaflow:media 2775`; parent `root:root 755`; `evidence/` untouched | 2026-12-02 |
| Account creation | Create user `mediaflow` and groups `mediaflow` and `media` | 2026-12-02 |
| Supplementary memberships | None of `media`, `render` or `video` | 2026-12-02 |
| Procedure form | Hand-run with read-only manifest reconciliation; no helper script | 2026-12-02 |
| Manifest append mode | **New choice, not covered by the 2026-12-02 delegation:** immediate per-write append is the default; batch after Stage 2 step (9) only if John records that choice here. **STOP RULE:** any failure before a batch append stops the stage; rollback is incomplete and no installation is accepted. Choice/date: ______ | ______ |
| Venv network policy | One online window for five lock wheels plus `setuptools`; offline wheelhouse fallback | 2026-12-02 |
| Secrets | Placeholders at host-only stage; real tokens only at CHECKPOINT 2, never via repository or chat | 2026-12-02 |

## A. Scope and current state

### A.1 What this draft is and is not

- `install.sh` is a sandbox-only create-only rehearsal tool. Without
  `MEDIAFLOW_INSTALL_TEST` exactly equal to `1` it exits 3 immediately after
  the shell safety options, before directory resolution, external commands,
  service queries, account operations, destination writes, or EXIT-trap setup
  (`install.sh` lines 11–22, "unconditional production lock"; matching A.3's
  `install.sh:11-22`). There is no
  production override.
- This draft is **not** an alternative way to unlock or run that installer. It
  proposes a separately reviewed, manually executed, stage-gated installation
  that would — if ever approved — perform the same create-only layout the
  installer rehearses, by hand, with explicit approval checkpoints.
- Nothing in this draft authorizes execution. Approval of the *plan* would be
  required first; approval of *each stage* would be required separately, at
  the checkpoints in section D.

### A.2 Evidence classes used in this document

1. **Repository-verified** — read directly from this checkout at the starting
   reference. Cited as `path:symbol` or `path:lines`. This is the strongest
   class used here.
2. **Builder-reported evidence** — results of runs the builder executed in the
   development sandbox, or claims recorded in earlier handoff documents
   (`docs/VERIFIED.md`, `docs/DEPLOYMENT_SAFETY_HANDOFF.md`) at other
   revisions. Reproducible but tied to the sandbox, not to the target host.
3. **Historical host observations** — statements about the real machine
   ("john-server", its GPU, CPU, `/srv/media`, users) that appear in repository
   documents or git history. **Not re-verified and not current verified
   state.** Treated as assumptions to confirm (section C).
4. **Unresolved questions** — open decisions that block approval.

### A.3 Repository-verified facts (material claims)

- **Lock.** `install.sh:11-22` — unconditional production lock, exit 3,
  applies to root and non-root, no override.
- **Rehearsal-only execution path.** With `MEDIAFLOW_INSTALL_TEST=1`, the
  installer requires `MEDIAFLOW_INSTALL_SCRATCH_ROOT` validated by
  `tools/scratch.py:validate_scratch` (under `/tmp`, name
  `mediaflow-rehearsal.*`, `.mediaflow-scratch` marker `created-by-rehearsal`,
  symlink rejection) and resolves the validator from the executing script's
  directory (`install.sh:51-69`). Every destination must resolve strictly
  inside that validated scratch root (`install.sh:72-117`), including derived
  targets (venv, manifest, state subdirectories, preset subdirectories, media
  layout).
- **Production media root refusal.** `install.sh:42-45` — in test mode the
  media destination `/srv/media` (or anything under it) exits 2.
- **Preflight order** (`install.sh:189-262`): repo/provenance checks → full
  revision determination → `MEDIAFLOW_INSTALL_EXPECTED_SHA` match → dirty
  tracked-checkout check (`git status --porcelain --untracked-files=no`) →
  service-state gate → create-only conflicting-destination loop (including
  masked-unit preservation) → `PREFIX`/`DOC_DIR`/`CONFIG_DIR` existence
  refusals → existing-manifest refusal → state-directory precondition.
- **Service-state gate.** `install.sh:215-226` always calls
  `python3 "$REPO_DIR/tools/service_state.py"` for the five units. The helper
  (`tools/service_state.py:classify`) passes only when every unit reports
  `LoadState=not-found`; loaded units in any state, nonzero exits, timeouts,
  and unparseable output all refuse. There is no override seam: an inherited
  `MEDIAFLOW_INSTALL_SERVICE_STATE` is ignored (regression tests:
  `tests/test_service_state_gate.py::test_inherited_override_cannot_convert_rejecting_stub_to_success`,
  `::test_inherited_override_cannot_mask_query_failure`).
- **Create-only conflict model.** `install.sh:226-239` refuses if any of
  `$CONFIG_DIR/config.toml`, `tmdb.env`, `notify.env`, the three unit files
  the loop lists (`mediaflow.service`, `mediaflow-trash.timer`,
  `mediaflow-doctor.timer`), or `MANIFEST_PATH` exists (preserving masked
  units — symlink to `/dev/null`),
  and refuses existing `PREFIX`, `DOC_DIR`, `CONFIG_DIR`. Re-running over an
  existing installation is a conflict, not an upgrade.
- **Manifest before writes.** `install.sh:266-306` writes
  `$STATE_DIR/install-manifest.json` (schema 2: revision, repo, host_only,
  test_mode, created_files, preserved, principals) before any installation
  write; an EXIT trap finalizes SHA-256 hashes (`install.sh:160-187`,
  `finalize_manifest`).
- **Rehearsal privilege suppression.** `install.sh:127-133` (`run_priv`):
  account and systemctl operations are only echoed (`+ [rehearsal] ...`) in
  test mode.
- **Runtime dependencies.** `requirements.lock` pins five packages
  (babelfish, guessit, python-dateutil, rebulk, tzdata) with hashes; the
  (currently unreachable) install path would create `$PREFIX/venv` and run
  `pip install --require-hashes --only-binary=:all: -r requirements.lock`
  plus `pip install --no-deps "$PREFIX"` (`install.sh:349-353`).
- **Sandbox suite.** At this revision the builder ran, in the development
  sandbox: `scripts/check.sh` → traceability `6 passed`; unit/integration
  `990 passed`; all-tests `990 passed`; exit 0 (excluded the unrelated
  untracked `tests/test_scratch_lock.py` via `PYTEST_ADDOPTS`). This is
  builder-reported evidence about the sandbox only.

### A.4 Historical host observations, and what the 2026-11-26 fact sheet now observes

**Now observed on the host** (read-only run by John on john-server on
2026-11-26; see the fact sheet in section D, Stage 0 — not verified by the
builder): host name `john-server`; Ubuntu kernel `7.0.0-44-generic` x86_64;
Python `3.14.4` with `venv`/`ensurepip` importable; systemd `259`;
`/usr/lib/jellyfin-ffmpeg/ffmpeg` and `ffprobe` present (`root:root 0755`);
`/dev/dri/renderD128` present (`root:render`, `0660`); `/srv/media` present
(`john:jellyfin 755`); `/var/lib/mediaflow` `root:root 755` containing only
`evidence/` (subdirectories `20261123T042753` `root:root 755` and
`20261123T042940` `john:john 750`); `/opt/mediaflow`, `/etc/mediaflow`,
`/usr/share/doc/mediaflow`, and `/run/mediaflow` absent; the five mediaflow
unit names absent with `LoadState=not-found`; user `mediaflow` and groups
`mediaflow`/`media` absent; groups `render` (GID 991) and `video` (GID 44)
present with members `jellyfin,john,ether`.

**Still historical / unverified** (do not act on them; the fact sheet does not
cover them):

- The GPU model ("Kaby Lake") and CPU topology ("2-core/4-thread") named in
  `docs/QUESTIONS.md` (HW items) and `systemd/mediaflow.service` comments —
  the kernel line and device listing do not identify either.
- The 44 `[HW-xxx]` hardware items: a device node's presence is not encode
  capability (HW-001..005 etc. remain unchecked).
- `/srv/media` contents, free space, and the single-filesystem requirement
  (HW-030); Jellyfin, SSH, ufw, Tailscale, and vault state (inventory item 20).
- Secret provisioning (C.3 item 4) and the pip network policy (C.3 item 5).
- Git history contains an older installer message addressing user `john`
  (removed at `27130be`) — historical only.
- `docs/DEPLOYMENT_SAFETY_HANDOFF.md`/`docs/VERIFIED.md` record that
  `/dev/dri/renderD128` was inaccessible **from the sandbox** — a sandbox
  measurement; the host node is now observed (above), its usability by the
  service is not.

### A.5 Unresolved questions (top-level)

See the ranked register in section C.3; the canonical on-hardware list is
`docs/QUESTIONS.md` (44 unchecked `[HW-xxx]` items at this revision).

## B. Proposed installation inventory

Source revision: `c667ce77170e2cb84abbfeb60db8d6749e2f1438` (must be re-pinned
at approval time; the installer's own rehearsal flow pins `EXPECTED_SHA` to
the checkout head).

Action labels: **create** (new artifact), **preserve** (must not be modified),
**proposed change** (mutates something that may exist), **unresolved**
(decision or host fact missing).

| # | Item | Source / target | Action | Notes and citations |
|---|---|---|---|---|
| 1 | System group `mediaflow` | host account database | proposed change — delegated creation choice, not command approval | `system` group; `install.sh:309`. Observed absent on the host (fact sheet, section D). Creation is the 2026-12-02 delegated choice (C.3 item 2); re-check absence before CHECKPOINT 1. |
| 2 | System group `media` | host account database | proposed change — delegated creation choice, not command approval | `install.sh:310`. Observed absent (fact sheet). **Required to exist**: `systemd/mediaflow.service:11` sets `Group=media`; a missing group breaks unit startup. Creation is the delegated choice (C.3 item 2); re-check absence before CHECKPOINT 1. |
| 3 | System user `mediaflow` | host account database | proposed change — delegated creation choice, not command approval | `--system --gid mediaflow --home-dir /opt/mediaflow --no-create-home --shell /usr/sbin/nologin` (`install.sh:312-314`). Observed absent (fact sheet). Creation is the delegated choice; numeric UID and absence must be re-checked before CHECKPOINT 1. |
| 4 | Supplementary memberships | `mediaflow` → none of `media`, `render`, `video` | **no change — delegated choice, not command approval** | The service does **not** need these memberships: `systemd/mediaflow.service:10-12` sets `User=mediaflow`, `Group=media`, `SupplementaryGroups=render video`, so the unit's process receives its primary and device groups directly from the unit, not from usermod. The installer's per-group `usermod` loop (`install.sh:315-317`) is retained in Stage 1 only as a **commented installer-parity alternative**. Membership could still matter **outside the unit**: e.g. the F.2 doctor command (`sudo -u mediaflow -g media …`) does not get `SupplementaryGroups`, and `/dev/dri/renderD128` is `root:render 0660` (fact sheet); hardware probing is therefore deferred to the in-unit context. The existing `render`/`video` groups (observed members `jellyfin,john,ether`) and the new empty `media` group receive no supplementary member. |
| 5 | Code tree `/opt/mediaflow` | `pyproject.toml`, `requirements.lock`, `README.md`, `src/`, `tools/`, `docs/` from the pinned revision | create (only if absent) | mode 0755 `root:root` (`install.sh:338`). Existing tree ⇒ conflict, not upgrade (`install.sh:237`). |
| 6 | Virtualenv `/opt/mediaflow/venv` | created from host `python3` | create | `python3 -m venv` + hashed installs (`install.sh:349-353`). Observed: host `python3` is 3.14.4 and `import venv, ensurepip` succeeds (fact sheet, section D). Still unresolved: whether hashed wheels are available offline or a network window is needed (C.3 item 5). |
| 7 | Package install | `pip install --no-deps /opt/mediaflow` | create | `install.sh:353`. Depends on item 6. |
| 8 | Config dir `/etc/mediaflow` | mode 0750 `root:media` | create (only if absent) | `install.sh:333`. Existing dir ⇒ conflict (`install.sh:239`); existing content must never be normalized. |
| 9 | `config.toml` | from `config/config.toml.example`, mode 0644 | create | `install.sh:357`. Target observed absent (fact sheet, section D) — no conflict. Example ships `root = "/srv/media"`, `dry_run = true` (`config/config.toml.example`). **`dry_run` must stay `true`** until the `docs/QUESTIONS.md` list is clear. |
| 10 | Secret files `tmdb.env`, `notify.env` | from `config/*.env.example`, mode 0640 `root:media` | create + unresolved content | `install.sh:358-361`. Targets observed absent (fact sheet) — no conflict. Real tokens are a John-supplied input; the example files are placeholders. |
| 11 | Preset dirs `presets.d/`, `experimental/` | mode 0750 `root:media` | create | `install.sh:334-335`; presets 0644 from `presets/*.toml` (`install.sh:362-368`). With `/etc/mediaflow` observed absent (fact sheet), these subdirectories cannot pre-exist. |
| 12 | State dir `/var/lib/mediaflow/state` (**nested** — recommended, pending approval) | mode 2775 `mediaflow:media` | create (nested; parent `root:root 755` and `evidence/` preserved untouched) | C.3 item 1 / C.7 option D. The parent gains exactly one added entry; `install.sh:243-249` never triggers (the nested dir is new). `state_dir` is a config key (`config.py:48, 436`) — the installed `config.toml` must point here (Stage 2 step 9). |
| 13 | State subdirs `/var/lib/mediaflow/state/backup`, `/state/logs` | mode 2775 `mediaflow:media` | create (only if absent) | `install.sh:336-337`, under the nested `state_dir` per config (`config.py:261, 265`). |
| 14 | Install manifest `/var/lib/mediaflow/state/install-manifest.json` | written by the installing run | create | Schema 2 (`install.sh:267-306`); path = `STATE_DIR/install-manifest.json` (`install.sh:36`). Must exist after any approved install run; never removed by rollback (protected by path via `/var/lib/mediaflow` and by name). |
| 15 | Media root `/srv/media`, existing `movies/`, `music/`, `tv/`, and the new pipeline tree | Recommended: preserve root/music/tv; `_pipeline` `mediaflow:media 2775`; `chgrp media` on `movies/` only (ACL package + movies ACL is the alternative) | **out of scope for host-only**; separately approved pre-activation layout, then CHECKPOINT 3 processing | The installer's own media block creates `/srv/media`, `movies/`, and `_pipeline/convert/movies/<5 preset dirs>` (`install.sh:371-375`); the documented gated initializer `tools/media_init.py` creates a **fuller** set — `_pipeline`, `_pipeline/inbox`, `_pipeline/convert`, `_pipeline/convert/movies/<5 presets>`, `_pipeline/work`, `_pipeline/review`, `_pipeline/failed`, `_pipeline/trash`, all mode 2775 (`tools/media_init.py:12-26`). It refuses resolved `/srv/media` without `MEDIAFLOW_MEDIA_INIT_APPROVED=1` (`:51-53`), refuses symlink components still visible after that resolution (`:29-39, 61-63, 76-77`), and **fails closed without `MEDIAFLOW_MEDIA_INIT_UID`/`_GID` under `--apply`** (`:65-71`). Supplied-root symlinks can be dereferenced before those checks, so an external physical-path precheck is required. The helper omits `movies/` and always creates five preset folders; the pre-activation layout and subsequent two-folder conversion scope are defined, but not approved, in `docs/CHECKPOINT_3_PLAN.md`. John now reports root `john:jellyfin 755`, movies/music `john:agentwork 2775`, tv `john:john 775`, no `_pipeline`, one ext4 root with `333G` free, `agentwork` GID 1002 with members john/agent, mostly `agent:agentwork 2755` movie folders, one `root:jellyfin` folder, one root-owned `0644` loose file, no ACL package, and `fs.protected_hardlinks=1`. The recommended route is one non-recursive `chgrp media` on movies; the ACL alternative requires a separately approved package install, and adding mediaflow to agentwork (or using the unit-only SupplementaryGroups alternative) exposes music and takes effect at the next approved service start; an already-active service needs an approved restart. All are John-reported planning facts requiring read-only reconfirmation. |
| 16 | Docs `/usr/share/doc/mediaflow` | mode 0755 `root:root`, contents of repo `docs/` | create (only if absent) | `install.sh:346-347`. Observed absent (fact sheet, section D) — no conflict. |
| 17 | systemd units (5 files) | `systemd/mediaflow*.service|timer` → `/etc/systemd/system/`, mode 0644 | create (only if absent) | `install.sh:379-388`. Observed absent, and all five units report `LoadState=not-found` (fact sheet) — no conflict, and the service-state gate would pass on this input. A masked unit (symlink to `/dev/null`) would still block the install at the gate (see C.2). |
| 18 | Runtime dir `/run/mediaflow` | mode 2775, `mediaflow:media` | create by systemd, not by the install | `User=mediaflow`, `Group=media`, `RuntimeDirectory=mediaflow`, `RuntimeDirectoryMode=2775` (`systemd/mediaflow.service:10-12,20-22`). Observed absent (fact sheet, section D). Whether `doctor` works pre-activation without it remains unresolved (verify at F.2). |
| 19 | systemd daemon state | `daemon-reload`, `enable` | **not performed in host-only** | `install.sh:393-394` runs these only in the full (non-host-only) path; the host-only path leaves units stopped/disabled (`install.sh:390-391`). Both remain behind CHECKPOINT 2. |
| 20 | Existing media, Jellyfin config, SSH, firewall, Tailscale, vault | — | **preserve** | Out of scope entirely (`install.sh:2-9` header; `docs/DEPLOYMENT_SAFETY_HANDOFF.md`). |
| 21 | Hardware capability registry | `docs/hardware_checks.toml` (44 items) | preserve / unresolved | Only recorded on-box evidence can set `verified-on-hardware` (`docs/QUESTIONS.md` header). |

**Config-group compatibility correction (Recommended — pending John's
approval):** items 8, 10 and 11 deliberately use group `media`, not the
installer/SPEC example's `mediaflow` group (`install.sh:333-335,358-361`;
`docs/SPEC.md:264-269`). Under the delegated no-supplementary-membership choice,
the unit's `Group=media` and `SupplementaryGroups=render video`
(`systemd/mediaflow.service:10-12`) give no access to a `root:mediaflow 0750`
directory. `root:media 0750` lets the service traverse the config directory and
read the 0644 config/presets and 0640 secrets; the documented
`sudo -u mediaflow -g media` acceptance command needs the same access. This is
a deliberate manual-plan deviation requiring approval, not silent installer
parity. No live `usermod` is introduced to repair the mismatch.

No ownership, access, or existing-artifact conflict is silently resolved: any
"already exists" outcome is a stop-and-decide, not an overwrite.

## C. Preconditions and decision register

### C.1 Evidence required before an installation could be approved

1. Pinned source revision re-verified at approval time (`git rev-parse` of the
   branch head; matches the reviewed SHA; checkout clean of tracked changes).
2. Current sandbox suite green at the pinned revision (builder-reported:
   990/990 at `44a3b60`; re-run at approval time).
3. Host fact sheet produced from **read-only** checks (checkpoint 0, section
   D): OS/release, `python3 --version`, systemd version, existence/state of
   the five unit names, existence of users/groups in items 1–4, existence and
   mode/owner of `/opt/mediaflow`, `/etc/mediaflow`, `/var/lib/mediaflow`,
   `/srv/media`, `/usr/share/doc/mediaflow`, `/run/mediaflow`,
   `/usr/lib/jellyfin-ffmpeg/{ffmpeg,ffprobe}`, `/dev/dri/renderD128`.
   **Produced 2026-11-26** — see the fact sheet in section D.
4. Explicit John approval recorded for: the inventory (B), the chosen account
   plan (items 1–4), the state-directory ownership decision (C.3), and each
   subsequent stage — via the approval record at the top of this document.

### C.2 Conflicts and preservation requirements

- Any pre-existing `/opt/mediaflow`, `/etc/mediaflow`, `/usr/share/doc/mediaflow`,
  or unit file is a **conflict**: the create-only model refuses rather than
  upgrades (`install.sh:226-239`; `docs/DEPLOYMENT_SAFETY_HANDOFF.md`
  "chosen model"). Resolution options (keep existing, archive+remove with a
  new decision, or abandon) must be decided per artifact — never implied.
- `/var/lib/mediaflow` and its `evidence/` tree are preserved untouched,
  including metadata (`tests/test_deployment_safety_round3.py::test_installer_preserves_evidence_and_parent_metadata`).
- Existing state.db, backups, logs, and any existing manifest are preserved;
  an existing manifest refuses a new install run (`install.sh:250-255`).
- Masked units: on a real host a masked mediaflow unit **blocks the install**.
  The service-state gate (`install.sh:215-226`) runs before the conflict loop
  and refuses any `LoadState` other than `not-found` — including
  `LoadState=masked` (`tools/service_state.py:classify`). The masked-preserve
  branch inside the conflict loop (`install.sh:229-231`) is reachable only
  where the gate passes or is stubbed — scratch rehearsals and
  `tests/test_deployment_safety_round3.py::test_installer_preserves_masked_unit_symlink` —
  not on a host whose real unit is masked.
- Secrets (`tmdb.env`, `notify.env`) never live in `config.toml`
  (`config/config.toml.example` header).

### C.3 Outstanding ownership/permission decisions — now with recommendations

Each recommendation is **"Recommended — pending John's approval"**; the
approval record at the top of this document is the only decision record.

1. **State directory ownership/mode — Recommended: nested `state_dir`
   (`/var/lib/mediaflow/state`, `mediaflow:media 2775`), leaving the parent
   `root:root 755` and `evidence/` untouched.** The observed starting state
   (fact sheet, section D, 2026-11-26): `/var/lib/mediaflow` is `root:root
   755` with only `evidence/`; `install.sh:243-249` refuses exactly this for
   a top-level state dir. The nested option was evaluated against the code in
   C.7 (option D): the units' `ReadWritePaths` already covers it, rollback's
   `is_relative_to` keeps it protected, the guard config follows
   `state_dir`, and the service gets **no write permission on the parent**,
   so it cannot rename or move the `evidence/` entry. Main alternative
   (change the top-level ownership to `mediaflow:media 2775`) would work but
   gives the service write permission on the parent — the rename/move
   exposure for `evidence/` described in C.7. What John would be approving:
   the `state_dir` config edit and the creation of the nested directory —
   nothing else changes on the host. **Recommended — pending John's
   approval.**
2. **Accounts and memberships — delegated choice: create user `mediaflow`
   and groups `mediaflow`+`media` (all observed absent, fact sheet); add
   `mediaflow` to none of `media`, `render` or `video`.** The service needs
   no supplementary membership: `Group=media` sets the primary group directly
   (`systemd/mediaflow.service:11`) and `SupplementaryGroups=render video`
   (`:12`) supplies the device groups to the unit's process. The shared
   groups (`render`, `video` — members `jellyfin,john,ether`) and the new
   `media` group stay without a supplementary `mediaflow` member.
   Alternatives and the one place membership could still matter (an
   out-of-unit doctor run) are in C.7's reasoning and F.2/F.3. If CHECKPOINT 1
   is later approved, its scope is Stage 1's `groupadd`/`useradd` commands
   only: **no `usermod` line is live in Stage 1**. The installer's three
   `usermod` calls (`install.sh:315-317`) appear only as a commented
   installer-parity alternative that John may substitute before CHECKPOINT 1.
   This records the 2026-12-02 delegated planning choice; it approves no stage
   or command.
3. **Media root** (`/srv/media`): observed `john:jellyfin 755` (fact sheet).
   **Out of scope for host-only Stages 1–3.** The daemon requires a minimal
   media layout before it can start (`src/mediaflow/engine.py:257-267`), so
   `docs/CHECKPOINT_3_PLAN.md` sections 2–3 define a **separately approved
   pre-CHECKPOINT-2 layout/permission prerequisite**. Real conversion and
   `dry_run=false` remain behind CHECKPOINT 3. Contents, free space and the
   single-filesystem requirement (SAF-8, HW-030) remain unverified until that
   prerequisite is reviewed; no media ownership or permission command is
   authorized here.
4. **Secret provisioning — Recommended: install the example placeholders at
   the host-only stage (mode 0640 `root:media`); real tokens supplied by
   John only at CHECKPOINT 2, never through the repository or chat.**
   Evidence: `load_secrets` (`src/mediaflow/config.py:952-998`) treats
   missing files as normal and reads `TMDB_READ_TOKEN` from `tmdb.env` (the
   TMDb v4 read token used for title lookups) and `NOTIFY_URL` from
   `notify.env` (the optional ntfy/webhook/Healthchecks URL used by the
   notifier, `src/mediaflow/cli.py:93, 421`); the shipped examples have both
   keys commented out, so a placeholder installation yields
   `token=None`/`url=None` — TMDb enrichment and notifications are simply
   disabled, with no crash. The directory/files use group `media` for the
   no-membership compatibility reason in section B. What John would be
   approving: placeholder installation now, and the rule that real tokens
   never pass through the repository or chat. **Recommended — pending John's
   approval.**
5. **Venv network policy — Recommended: one online window covering the five
   hashed, binary-only lock wheels plus `setuptools` for the local package
   build; then no further network need.** Evidence: `requirements.lock`
   pins `babelfish==0.6.1`, `guessit==4.5.3`, `python-dateutil==4.0.0`,
   `rebulk==6.0.2`, `tzdata==2026.6` — all pure-Python projects, so
   `py3-none-any` wheels are interpreter-agnostic and are *likely* available
   for Python 3.14.4; this is **unverified**. `pip install --no-deps
   /opt/mediaflow` builds the local package with
   `setuptools.build_meta` (`pyproject.toml`) under build isolation, which
   downloads `setuptools` — the online window must cover it. Builder-reported
   evidence: the development sandbox runs Python 3.14.4 with this lock
   installed and the full suite passes — the pinned set installs and imports
   on 3.14.4. The build requirement is explicitly `setuptools>=69`
   (`pyproject.toml:1-3`). Fallback: an offline wheelhouse built on any
   networked machine with **both** the lock wheels and that build requirement,
   then installed with `--no-index --find-links`:

   ```sh
   # NOT AUTHORIZED: network reads plus writes to the explicitly approved
   # wheelhouse and pip cache; this is not the read-only lock check below.
   python3 -m pip download -d <wheelhouse> -r <trusted-checkout>/requirements.lock 'setuptools>=69'
   ```

   Read-only availability check for the **five lock wheels only** — pointed at
   the repository copy of the lock, which exists before Stage 2 (the
   `/opt/mediaflow` copy does not exist yet). This does not resolve or prove
   the separate package-build dependency:

   ```sh
   # read-only for the system, NOT AUTHORIZED; run from a checkout of the
   # approved revision. Precondition: a pip for the host interpreter — the
   # fact sheet shows python3 3.14.4 with venv/ensurepip importable, but
   # whether `pip` or `python3 -m pip` is installed system-wide is
   # unverified; if absent, run the check inside any venv created with
   # `python3 -m ensurepip`, or after provisioning one.
   python3 -m pip install --dry-run --require-hashes --only-binary=:all: \
       -r <trusted-checkout>/requirements.lock
   ```

   These early C.3 commands use `<trusted-checkout>` (possibly on another
   machine), not Stage 0B's later `$REPO` export variable. The lock-only dry
   run performs **network reads** of PyPI and writes **only
   to the invoking user's pip cache** (typically `~/.cache/pip`) — no system
   path, venv, or install target is touched. Setuptools availability needs a
   separate resolution/download check; it is not inferred from this command.
   What John would be approving: the network window and its scope, or the
   complete lock-plus-setuptools wheelhouse route. **Recommended — pending
   John's approval.**

### C.4 Unverified hardware and deployment prerequisites

- All 44 `docs/QUESTIONS.md` items are unchecked at this revision, including
  QSV/VAAPI encode and rate control (HW-001..005), systemd resource limits
  versus real encodes (HW-006..013), power-loss behavior (HW-014), and
  Jellyfin direct-play (HW-015). These gate **service activation and real
  media processing**, not host-only installation.
- The doctor's default run is non-encoding but not subprocess-free (one
  bounded `ffmpeg -version`) — `docs/DEPLOYMENT_SAFETY_HANDOFF.md` (Priority 2
  note). Hardware capability probes are separate and need their own approval.

### C.5 Prerequisite split

| Stage family | Prerequisites |
|---|---|
| Host-only installation (files, accounts, config, units staged inactive) | C.1 items 1–4 — the fact sheet (section D, 2026-11-26) covers the host-fact checks and found **no conflicts**; remaining: decisions C.3 item 1 (brief in C.7, four options), item 2 (including the separate render/video membership decision), item 5; **no** hardware evidence required |
| Service activation (`daemon-reload`, `enable`, `start`) | host-only accepted (F.2); CHECKPOINT 2 approval; the separately approved minimal media layout in `docs/CHECKPOINT_3_PLAN.md` sections 2–3 (daemon startup requires it, `src/mediaflow/engine.py:257-267`); HW-006..013 relevant; secrets provisioned; `dry_run` still `true` |
| Real processing after the pre-activation layout | CHECKPOINT 3 approval; `/srv/media` observed `john:jellyfin 755` (fact sheet) — contents, free space and SAF-8 single-filesystem check still unverified (HW-030); HW-001..005, 014, 015, 018..030; `dry_run=false` only after `docs/QUESTIONS.md` is clear, unless John explicitly approves the scoped first-remux waiver in `docs/CHECKPOINT_3_PLAN.md` |

### C.6 Procedure form — Recommended: hand-run, with read-only reconciliation
(**pending John's approval**)

**Recommended — pending John's approval:** the host-only stages are performed
by hand exactly as written in section D. Stage 1 is followed by an account
`getent` reconciliation because no manifest can exist yet; Stages 2 and 3 are
each followed by the read-only manifest/filesystem check below, which compares
the manifest's `created_files` to what the filesystem actually shows. No helper
script is proposed or provided.

Read-only reconciliation (NOT AUTHORIZED; paste per invocation — this is a
command list, not a stored script; adjust the manifest path if a different
option was approved):

```sh
# read-only, NOT AUTHORIZED: compare manifest created_files to disk
python3 -c 'import json, hashlib, os
m = json.load(open("/var/lib/mediaflow/state/install-manifest.json"))
bad = 0
for it in m.get("created_files", []):
    p, k, h = it.get("path", ""), it.get("kind", ""), it.get("sha256")
    if not os.path.exists(p):
        print("MISSING", k, p); bad += 1; continue
    if k == "FILE" and os.path.isfile(p) and h:
        if hashlib.sha256(open(p, "rb").read()).hexdigest() != h:
            print("HASH-MISMATCH", p); bad += 1; continue
    print("ok", k, p)
print("entries with problems:", bad)
'
# read-only, NOT AUTHORIZED: list managed roots for exact-entry/tree-
# containment review, including the nested state directory (see limitation
# below about unexpected descendants inside a recorded tree)
sudo find /opt/mediaflow /usr/share/doc/mediaflow /etc/mediaflow /var/lib/mediaflow/state -xdev -printf '%y %p\n' | sort
# read-only, NOT AUTHORIZED, STAGE 3 ONLY: the five unit files (individual
# files, not a sweep of /etc/systemd/system — compare presence, owner and mode
# 0644 root:root against the manifest). After Stage 2, skip this block: those
# units must still be absent and must not yet be manifest entries.
stat -c '%y %U:%G %a %n' \
  /etc/systemd/system/mediaflow.service \
  /etc/systemd/system/mediaflow-trash.service \
  /etc/systemd/system/mediaflow-trash.timer \
  /etc/systemd/system/mediaflow-doctor.service \
  /etc/systemd/system/mediaflow-doctor.timer
```

What a human compares the output against: the `created_files` listing the
first check prints, and the Stage 0 fact sheet for the **preserved** inputs —
`/var/lib/mediaflow` (still `root:root 755`, exactly one added entry `state/`),
the two `evidence/` subdirectories, and everything outside the managed roots.
Copied trees (`src/`, `tools/`, `docs/`, and the manual-only `venv/` entry) are
recorded as **one tree-level entry**, so an on-disk path is covered when it is
either an exact manifest entry or a descendant of such a recorded tree root;
requiring every descendant to have its own manifest row would be wrong. The
venv must not be silently exempted: if its tree-level entry is absent, that is
a manifest defect. Anything outside the exact entries, recorded tree roots,
and preserved inputs is undocumented; anything recorded but absent is a
`MISSING`. Both are stop-and-decide. This containment check does **not** prove
that no unexpected descendant was added inside a recorded tree; that requires
a separate expected-tree comparison, and is a stated limitation rather than a
false exact-match claim.

Any `MISSING` or `HASH-MISMATCH` line, or an undocumented file in a managed
root, is a stop-and-decide — it feeds directly into the section-E rollback
scope, which trusts the manifest.

**Alternatives and why not chosen:** a reviewed helper script would give
deterministic ordering, automatic manifest/hash handling, and repeatability,
but it is new privileged code needing its own review, tests, and approval,
recreates a subset of `install.sh`, risks being mistaken for a general-purpose
installer, and for a one-shot, four-stage, individually approved sequence the
transcription risk is bounded by the reconciliation check above.

**What would make the helper script the better choice:** if the stages are
expected to be re-run or extended (upgrades, additional hosts), if the
manifest format or destination layout changes after approval, if the
reconciliation needs to grow beyond one manifest (for example proving the
absence of extra files across large trees), or if an approved run ever shows
a transcription-induced `MISSING`/`HASH-MISMATCH` — at that point a script,
reviewed and tested with the same discipline as any code change, becomes the
lower-risk path. **Recommended — pending John's approval.**

### C.7 Decision brief — C.3 item 1: state directory ownership

**Recommended — pending John's approval: option D, the nested `state_dir`**
(`/var/lib/mediaflow/state`, `mediaflow:media 2775`; parent left `root:root
755`; `evidence/` untouched). The four options below are all still stated so
the delegated choice can be checked against the alternatives. The record at
the top documents the 2026-12-02 planning choice only; it approves no stage or
command, and John may change the entry before CHECKPOINT 1.

Inputs read for this brief: `config/config.toml.example`, `src/mediaflow/config.py`,
`src/mediaflow/engine.py`, `src/mediaflow/guards.py`, `src/mediaflow/daemon.py`,
`src/mediaflow/cli.py`, `systemd/mediaflow*.service`, `tools/install_rollback.py`,
`install.sh`, plus the 2026-11-26 fact sheet (section D).

**Observed starting state (host, 2026-11-26):** `/var/lib/mediaflow` is
`root:root 755`, containing only `evidence/` (two subdirectories:
`20261123T042753` `root:root 755`; `20261123T042940` `john:john 750`); no
`state.db`, `backup/`, `logs/`, or manifest. `install.sh:243-249` refuses
exactly this owner/mode.

**What the service must write under `state_dir`** (all derived from the
configured `state_dir`, `src/mediaflow/config.py:257-277`):

- `state.db` (SQLite; read-only opens additionally create `-wal`/`-shm`
  auxiliary files — documented in `docs/DEPLOYMENT_SAFETY_HANDOFF.md`);
- `backup/` — database backups written by the maintenance command
  (`src/mediaflow/cli.py:540-556`; path `config.py:261`);
- `logs/` — daemon log directory (`config.py:265`; `src/mediaflow/engine.py:203`);
- `capabilities.json`, `status.json`, `progress.json` — atomically replaced
  runtime state (`config.py:269-277`; `src/mediaflow/daemon.py:274-298`;
  `src/mediaflow/engine.py:203-207`);
- `evidence/` — **no writer found**: nothing in `src/` or `tools/` writes
  under `state_dir/evidence`. `tools/evidence.py` operates on explicitly
  named bundle directories (`tools/evidence.py:2` and `validate`), and the
  handoff's examples use an `$EVIDENCE` variable. The installer and rollback
  protect that path regardless (`install.sh:254-256`;
  `tools/install_rollback.py:63`). Who created the host's two evidence
  subdirectories could not be verified from the repository.

**Is `state_dir` configurable, and what else assumes `/var/lib/mediaflow`?**

- Configurable: yes — `state_dir` is a config key
  (`config/config.toml.example`; `src/mediaflow/config.py:48`
  `DEFAULT_STATE_DIR = Path("/var/lib/mediaflow")`), classified
  `RESTART_REQUIRED` on change (`config.py:436`). All the paths above follow
  it (`config.py:257-277`), as do the engine's derivations
  (`engine.py:203-207, 429-435, 3384-3390`).
- Hardcoded assumptions on the old path remain in:
  - the three service units: `ReadWritePaths=/srv/media /var/lib/mediaflow /run/mediaflow`
    (`systemd/mediaflow.service:48`, `mediaflow-trash.service:19`,
    `mediaflow-doctor.service:17`). `ProtectSystem=strict` (all three units)
    makes the whole file-system hierarchy read-only **except** the listed
    `ReadWritePaths` — it is `ReadWritePaths=/var/lib/mediaflow` that makes
    the parent writable. A relocated state_dir would be **read-only** to the
    service until `ReadWritePaths` is updated in all three units;
  - `tools/install_rollback.py:59-66`: the never-remove path list is
    hardcoded to `/var/lib/mediaflow` (+ `evidence/`, `backup/`, `logs/`);
    a relocated state dir would lose that protection (the by-name list at
    `:50` would still shield `install-manifest.json`, `evidence`, `backup`,
    `logs` at any depth);
  - `src/mediaflow/guards.py:162` defaults `db_dir` to
    `/var/lib/mediaflow` (overridable via the `db_dir` key,
    `guards.py:51-58`, applied at `:169/:191`), and `:531` falls back to the
    same path for the db-space check. Traced: `GuardConfig.from_config`
    (`guards.py:175-235`) derives `db_dir` from `db_path.parent` first and
    then from `state_dir` (`:199-204`); the engine builds its guard config
    that way (`GuardConfig.from_config(self.cfg)`, `engine.py:1444-1445,
    3400-3401`) and passes `db_path` from the config to `check_space`
    (`engine.py:3381-3391`; `db_path` = `state_dir/state.db`,
    `config.py:257`), so a relocated or nested `state_dir` **does** propagate
    into the guard config; the `db_dir` fallback applies only when no
    `db_path` is given (`guards.py:530-531`);
  - `install.sh` itself: `STATE_DIR` default, precondition, manifest path,
    evidence preservation (`install.sh:29, 243-256, 36`).
  - Nothing in the observed host tree (no `state.db`/`backup`/`logs` yet)
    would be stranded by a relocation today.

**If the top-level directory becomes `mediaflow:media 2775` while the
existing evidence subdirectories keep their owners (`root:root 755`,
`john:john 750`):**

- The service can create and write `state.db`, `capabilities.json`,
  `status.json`, `progress.json`, and populate `backup/` — that is the point
  of the mode (`install.sh:243-249` refuses 755 root:root precisely because
  the service user otherwise cannot create `state.db`).
- The service can **rename or move the `evidence/` directory entry**. The
  decisive factor is **write permission on the parent directory**, not
  ownership of the entry: POSIX rename/unlink requires write+execute on the
  parent, and a `2775` parent with no sticky bit grants that to every member
  of the group. So a `root:media 2775` parent carries the **same exposure**
  as a `mediaflow:media 2775` parent for the unit's process: `Group=media`
  (`systemd/mediaflow.service:11`) sets that process's primary group to
  `media` directly — it does **not** require, create, or consult a membership
  entry — and group-write on the non-sticky parent is what grants
  rename/unlink. (A `media` membership would extend the same exposure to
  out-of-unit processes run as `mediaflow`.) Ownership of the parent is
  irrelevant to rename/unlink. `ReadWritePaths=/var/lib/mediaflow` (all three units)
  **re-opens** the parent for writing — `ProtectSystem=strict` makes the whole
  hierarchy read-only except the listed `ReadWritePaths`, so it is the
  ReadWritePaths entry, not an absence of protection, that permits the write.
  The moved tree stays intact but the protected path no longer contains it,
  and a same-named replacement could be created in its place.
- The service **cannot** rename/delete entries *inside* `evidence/` (that
  needs write on `evidence/` itself, `root:root 755`), cannot modify
  `20261123T042753` (755 root:root), and has no access at all to
  `20261123T042940` (`750 john:john`; `mediaflow` is not user or group
  `john`).
- Rollback protection is ownership-independent: `NEVER_REMOVE_PATHS`
  (`tools/install_rollback.py:59-66`) shields the paths regardless of who
  owns them; the exposure above is the *service's* runtime capability, not a
  rollback behavior.
- Verified by reasoning over the observed modes plus the unit hardening;
  **not** exercised (no host action). POSIX ACLs beyond mode bits, and any
  `ProtectPaths`-style restriction beyond the listed directives, were not
  verifiable from the repository.

**Consequences per option:**

- **Change ownership** (`chown mediaflow:media`, mode 2775, top level only):
  unblocks `state.db` creation; no config or unit edits (paths unchanged;
  `state_dir` reload class irrelevant since the value does not change);
  rollback protections unchanged; the service gains the rename/move
  capability over the `evidence/` entry described above; the existing
  evidence subdirectories keep their owners and modes, and whether to change
  *their* metadata is a separate sub-decision. A metadata change to an
  existing directory is a **proposed change** in inventory terms and must
  never be performed silently.
- **Relocate `state_dir`** (config change to a new path, owned correctly from
  the start): avoids touching the observed tree; but requires editing
  `ReadWritePaths` in all three units (a **proposed change** to reviewed
  units), loses the rollback tool's hardcoded path protection for the new
  location (relying only on the by-name list), leaves the existing
  `evidence/` tree behind at the old path (or requires a separate move
  decision), and is a `RESTART_REQUIRED` config key (`config.py:436`). The
  guard config follows the relocation (`from_config` derives `db_dir` from
  `db_path.parent`/`state_dir`, `guards.py:199-204`); the residual risk is
  only the dataclass default (`guards.py:162`) applying where a config
  exposes neither `db_path` nor `state_dir`.
- **Nested `state_dir`** (config change to e.g. `/var/lib/mediaflow/state`,
  owned `mediaflow:media 2775`; the parent `/var/lib/mediaflow` stays
  `root:root 755` and `evidence/` is untouched): a **proposed change** (new
  config value plus one new subdirectory) that avoids both the ownership
  change of option 1 and the unit edits of the relocate option:
  - **Units need no edits.** `ReadWritePaths=/srv/media /var/lib/mediaflow /run/mediaflow`
    (`systemd/mediaflow.service:48`, `mediaflow-trash.service:19`,
    `mediaflow-doctor.service:17`) already covers the nested path, because it
    is inside `/var/lib/mediaflow`; under `ProtectSystem=strict` everything
    outside `ReadWritePaths` stays read-only, and the nested directory is not
    outside it.
  - **Rollback treats it as protected.** `_is_never_remove_by_path`
    (`tools/install_rollback.py:85-94`) resolves each path and tests
    `is_relative_to` against `NEVER_REMOVE_PATHS` (`:55-75`), which contains
    `/var/lib/mediaflow` — a nested state dir and everything under it
    (`state.db`, manifest, `backup/`, `logs/`) falls inside that protected
    root; the by-name list (`:50`) additionally shields
    `install-manifest.json`/`evidence`/`backup`/`logs` at any depth. Net:
    same "state is never removed" semantics as today.
  - **Guard config follows.** `GuardConfig.from_config` derives `db_dir`
    from `db_path.parent` and then `state_dir` (`guards.py:199-204`); the
    engine builds its guard config via `GuardConfig.from_config(self.cfg)`
    (`engine.py:1444-1445, 3400-3401`) and passes `db_path`
    (= `state_dir/state.db`, `config.py:257`) into `check_space`
    (`engine.py:3381-3391`), so the db-space check targets the nested
    location; the `db_dir` fallback to `/var/lib/mediaflow`
    (`guards.py:530-531`) applies only when no `db_path` is given. The daemon
    itself does not build guard config — it passes `guards` through to the
    engine (`daemon.py:76, 88`).
  - **How install.sh and the manual Stage 2 would treat it.** `STATE_DIR`
    (default `install.sh:29`, overridable via `MEDIAFLOW_INSTALL_STATE_DIR`)
    would be the nested path, so `MANIFEST_PATH`
    (`install.sh:36`) becomes `/var/lib/mediaflow/state/install-manifest.json`
    — a **different path** from the one Stage 0's conflict check looks for;
    if this option were chosen, that Stage 0 line and the manual Stage 2
    manifest step would need to move to the nested path. The root:root 755
    precondition (`install.sh:243-249`) applies to `STATE_DIR` itself, which
    would be **newly created** with correct owner/mode — the existing
    parent's 755 never triggers it. The preserve step for `$STATE_DIR/evidence`
    (`install.sh:254-256`) would look at `/var/lib/mediaflow/state/evidence`
    — a **different path from the existing `/var/lib/mediaflow/evidence`** —
    find nothing to preserve there, and leave the existing tree untouched
    under the old path (nothing in this plan writes to it).
  - **What creating the subdirectory changes in the existing directory:** one
    added entry `state/`; the parent's owner and mode are unchanged
    (`root:root 755`); `evidence/` is untouched. Creating it requires root
    (John), consistent with Stage 2.
  - **Exposure consequence:** the service cannot rename or move the existing
    `evidence/` entry — the parent remains `root:root 755`, giving the service
    no write permission there — so this option avoids the evidence-entry
    exposure described for option 1 entirely. The service also cannot create
    entries at the old top-level paths; everything it writes lives under the
    nested `state_dir` per config.
  - **Doctor/other code and the evidence path:** nothing in `src/` reads or
    writes `state_dir/evidence` (no matches for an evidence path in
    `src/mediaflow/`; the only code references are the installer's preserve
    step, `install.sh:254-256`, and the rollback protect list,
    `tools/install_rollback.py:63`); `doctor` derives its capabilities path
    from the configured `state_dir` (`src/mediaflow/doctor.py:663`), so it
    follows the nested location.
  - **Tradeoff (stated, not resolved):** the config value diverges from the
    installer default and from the paths used across the repository docs and
    tools (`install.sh:29`, rollback list, examples); any future operator
    tooling that assumes `/var/lib/mediaflow` needs the same care as the
    relocate option — but unlike a full relocation, the units need no edit.
- **Stop** (leave `root:root 755`; no host-only install yet): the installer
  refuses (`install.sh:243-249`), so no create-only installation can proceed
  until one of the other options is approved; the rehearsal path is
  unaffected (scratch-only); the evidence tree is untouched. Nothing else in
  the host-only inventory is blocked by this decision except items that
  derive from it.

**Could not be verified from the repository:** who/what created the two
evidence subdirectories; whether any component writes `state.db` WAL sidecars
under a different path; actual ACLs, mount flags, or additional systemd
restrictions on the host (including how systemd 259 applies
`ProtectSystem`/`ReadWritePaths` in practice — no host action was taken);
whether the service self-heals a missing `logs/`
subdirectory (`engine.py:286-292` uses `mkdir(parents=True, exist_ok=True)`
for some paths — which paths, unverified).

## D. Reviewable execution stages

Rules for every stage: one stage per approval; commands run individually by a
human, **never** as a scripted sequence; every mutating command below is
**NOT AUTHORIZED** and shown only to define what an approved stage would do;
`<VERIFY:...>` placeholders mark host facts that have not been confirmed.

### Stage 0 — read-only verification (no host changes)

Read-only commands (still **NOT AUTHORIZED** for the builder; for John on the
host):

```sh
# read-only: host facts for the C.1 fact sheet (forms as actually run on
# 2026-11-26 — see the fact sheet below)
uname -a; python3 --version; systemctl --version | head -1
for g in mediaflow media render video; do getent group "$g" || echo "group $g: absent"; done
getent passwd mediaflow || echo "user mediaflow: absent"
stat -c '%U:%G %a %n' /opt/mediaflow /etc/mediaflow /var/lib/mediaflow /srv/media /usr/share/doc/mediaflow 2>&1
ls -ld /usr/lib/jellyfin-ffmpeg/ffmpeg /usr/lib/jellyfin-ffmpeg/ffprobe 2>&1
ls -l /dev/dri/renderD128 2>&1
```

Read-only replication of the installer's service-state gate — the same
`systemctl show` form and properties `tools/service_state.py` uses
(`PROPS` at `tools/service_state.py:11`, command build `:23-27`):

```sh
# read-only: gate replication (tools/service_state.py contract)
for u in mediaflow.service mediaflow-trash.service mediaflow-trash.timer \
         mediaflow-doctor.service mediaflow-doctor.timer; do
  systemctl show -p Id -p LoadState -p ActiveState -p UnitFileState "$u"; echo "exit=$?"
done
```

Contract (from `tools/service_state.py:29-57`): the installation could only
proceed if **every** unit reports `LoadState=not-found`. A loaded or masked
unit in any state refuses; so does any **query failure** — nonzero
`systemctl` exit (`:38-39`), timeout (`:34-35`), `systemctl` not found
(`:32-33`), or output lacking `LoadState`/`ActiveState` ("unparseable",
`:45-46`). Anything other than five `LoadState=not-found` answers means the
installer's gate would refuse: stop and record the fact.

Read-only replication of the installer's conflict and precondition checks
(`install.sh:229-262`):

```sh
# read-only: conflict paths the installer refuses on (install.sh:226-236 —
# exactly seven paths). The two oneshot service files below are a deliberate,
# stricter addition by this draft: the installer's loop does not check them,
# but Stage 3 would create them, so detecting pre-existing copies early is
# useful. Read-only either way.
for p in /etc/mediaflow/config.toml /etc/mediaflow/tmdb.env /etc/mediaflow/notify.env \
         /etc/systemd/system/mediaflow.service /etc/systemd/system/mediaflow-trash.timer \
         /etc/systemd/system/mediaflow-doctor.timer /var/lib/mediaflow/state/install-manifest.json \
         /etc/systemd/system/mediaflow-trash.service /etc/systemd/system/mediaflow-doctor.service; do
  if [ -L "$p" ]; then echo "symlink $p -> $(readlink "$p")";
  elif [ -e "$p" ]; then echo "exists: $p"; else echo "absent: $p"; fi
done
# NOTE on masked units: a masked mediaflow unit on the host is NOT a
# preserved-exception at install time. The service-state gate runs first
# (install.sh:215-226) and refuses any LoadState other than not-found —
# including LoadState=masked — so a masked unit blocks the install before the
# conflict loop's masked-preserve branch (install.sh:229-231) is ever reached.
# That preserve branch applies only where the gate passes or is stubbed
# (scratch rehearsals; tests/test_deployment_safety_round3.py::test_installer_preserves_masked_unit_symlink).
# read-only: create-only directory conflicts (install.sh:237-239)
for d in /opt/mediaflow /usr/share/doc/mediaflow /etc/mediaflow; do
  [ -e "$d" ] && echo "conflict: $d"
done
# read-only: state-directory precondition (install.sh:243-249) — a
# root:root 0755 state dir would refuse; decision C.3 item 1 applies
stat -c '%a %U:%G %n' /var/lib/mediaflow 2>/dev/null
# read-only: runtime directory (systemd RuntimeDirectory; config runtime_dir)
ls -ld /run/mediaflow 2>/dev/null || echo "/run/mediaflow absent"
```

#### Stage 0 fact sheet (2026-11-26)

Read-only output **run by John on john-server on 2026-11-26**; not verified by
the builder. Reproduced verbatim in two parts: the full Stage 0 run (groups
1–6) and the follow-up checks (`ls -la`, `find`, `du`, and the `ensurepip`
import).

Part 1 — Stage 0 run:

```
john@john-server:~$ uname -a; python3 --version; systemctl --version | head -1
Linux john-server 7.0.0-44-generic #44-Ubuntu SMP PREEMPT_DYNAMIC Fri Nov  6 02:38:04 UTC 2026 x86_64 GNU/Linux
Python 3.14.4
systemd 259 (259.9-0ubuntu0.1)
john@john-server:~$ for g in mediaflow media render video; do getent group "$g" || echo "group $g: absent"; done
getent passwd mediaflow || echo "user mediaflow: absent"
group mediaflow: absent
group media: absent
render:x:991:jellyfin,john,ether
video:x:44:jellyfin,john,ether
user mediaflow: absent
john@john-server:~$ stat -c '%U:%G %a %n' /opt/mediaflow /etc/mediaflow /var/lib/mediaflow /srv/media /usr/share/doc/mediaflow 2>&1
ls -ld /run/mediaflow 2>&1
stat: cannot statx '/opt/mediaflow': No such file or directory
stat: cannot statx '/etc/mediaflow': No such file or directory
root:root 755 /var/lib/mediaflow
john:jellyfin 755 /srv/media
stat: cannot statx '/usr/share/doc/mediaflow': No such file or directory
ls: cannot access '/run/mediaflow': No such file or directory
john@john-server:~$ for u in mediaflow.service mediaflow-trash.service mediaflow-trash.timer \
         mediaflow-doctor.service mediaflow-doctor.timer; do
  systemctl show -p Id -p LoadState -p ActiveState -p UnitFileState "$u"; echo "exit=$?"
done
Id=mediaflow.service
LoadState=not-found
ActiveState=inactive
UnitFileState=
exit=0
Id=mediaflow-trash.service
LoadState=not-found
ActiveState=inactive
UnitFileState=
exit=0
Id=mediaflow-trash.timer
LoadState=not-found
ActiveState=inactive
UnitFileState=
exit=0
Id=mediaflow-doctor.service
LoadState=not-found
ActiveState=inactive
UnitFileState=
exit=0
Id=mediaflow-doctor.timer
LoadState=not-found
ActiveState=inactive
UnitFileState=
exit=0
john@john-server:~$ for p in /etc/mediaflow/config.toml /etc/mediaflow/tmdb.env /etc/mediaflow/notify.env \
         /etc/systemd/system/mediaflow.service /etc/systemd/system/mediaflow-trash.service \
         /etc/systemd/system/mediaflow-trash.timer /etc/systemd/system/mediaflow-doctor.service \
         /etc/systemd/system/mediaflow-doctor.timer /var/lib/mediaflow/install-manifest.json; do
  if [ -L "$p" ]; then echo "symlink $p -> $(readlink "$p")";
  elif [ -e "$p" ]; then echo "exists: $p"; else echo "absent: $p"; fi
done
absent: /etc/mediaflow/config.toml
absent: /etc/mediaflow/tmdb.env
absent: /etc/mediaflow/notify.env
absent: /etc/systemd/system/mediaflow.service
absent: /etc/systemd/system/mediaflow-trash.service
absent: /etc/systemd/system/mediaflow-trash.timer
absent: /etc/systemd/system/mediaflow-doctor.service
absent: /etc/systemd/system/mediaflow-doctor.timer
absent: /var/lib/mediaflow/install-manifest.json
john@john-server:~$ ls -ld /usr/lib/jellyfin-ffmpeg/ffmpeg /usr/lib/jellyfin-ffmpeg/ffprobe 2>&1
ls -l /dev/dri/renderD128 2>&1
-rwxr-xr-x 1 root root 448784 Oct  7 22:31 /usr/lib/jellyfin-ffmpeg/ffmpeg
-rwxr-xr-x 1 root root 211144 Oct  7 22:31 /usr/lib/jellyfin-ffmpeg/ffprobe
crw-rw---- 1 root render 226, 128 Nov 25 20:11 /dev/dri/renderD128
john@john-server:~$
```

Part 2 — follow-up checks:

```
john@john-server:~$ ls -la /var/lib/mediaflow
find /var/lib/mediaflow -maxdepth 2 -printf '%u:%g %m %y %p\n' 2>&1 | head -50
du -sh /var/lib/mediaflow 2>&1
total 12
drwxr-xr-x  3 root root 4096 Nov 22 20:28 .
drwxr-xr-x 59 root root 4096 Nov 22 20:28 ..
drwxr-xr-x  4 root root 4096 Nov 22 20:29 evidence
root:root 755 d /var/lib/mediaflow
root:root 755 d /var/lib/mediaflow/evidence
john:john 750 d /var/lib/mediaflow/evidence/20261123T042940
root:root 755 d /var/lib/mediaflow/evidence/20261123T042753
20K     /var/lib/mediaflow
john@john-server:~$ python3 -c 'import venv, ensurepip; print("venv and ensurepip import ok")' 2>&1
venv and ensurepip import ok
john@john-server:~$
```

What the output replaces with an observation (previously assumption or
"unresolved" labels, updated in A.4, C.3 item 2, and inventory items as
linked from each):

- Host identity and platform: `john-server`, kernel `7.0.0-44-generic`
  (Ubuntu, x86_64), Python `3.14.4`, systemd `259` — observed.
- Accounts: user `mediaflow` absent; groups `mediaflow` and `media` absent;
  `render` (GID 991) and `video` (GID 44) present with members
  `jellyfin,john,ether` — the facts for C.3 item 2 (the create/reuse and
  membership decisions remain open).
- Destinations: `/opt/mediaflow`, `/etc/mediaflow`, `/usr/share/doc/mediaflow`,
  `/run/mediaflow` absent — inventory items 5's target, 8–11, 16, 18 observed
  non-conflicting (with `/etc/mediaflow` absent, the preset subdirectories of
  item 11 cannot pre-exist).
- `/var/lib/mediaflow`: `root:root 755`, containing only `evidence/` (two
  subdirectories `20261123T042753` `root:root 755` and `20261123T042940`
  `john:john 750`), 20K total, no `state.db`, `backup/`, `logs/`, or
  manifest — the exact premise of C.3 item 1 and the C.7 brief.
- `/srv/media`: present, `john:jellyfin 755` — inventory item 15's
  existence/owner/mode observed (contents, free space, single-filesystem
  still unverified).
- Units: all five names report `Id=…`, `LoadState=not-found`,
  `ActiveState=inactive`, `UnitFileState=` empty with `exit=0` — under the
  `tools/service_state.py` contract this is a passing gate input, and the
  conflict-check listing shows all unit files absent (inventory item 17).
- ffmpeg/ffprobe present at `/usr/lib/jellyfin-ffmpeg/` (`root:root 0755`,
  dated Oct 7 22:31); `/dev/dri/renderD128` present (`root:render`, `0660`,
  dated Nov 25 20:11).
- venv capability: `import venv, ensurepip` succeeds on the host Python —
  inventory item 6's interpreter prerequisite observed.

What the output does **not** cover (still unverified; labels left alone):
the GPU and CPU models (A.4); the 44 `docs/QUESTIONS.md` hardware items —
device-node presence is not encode capability; `/srv/media` contents, free
space, and the single-filesystem requirement (HW-030); Jellyfin, SSH, ufw,
Tailscale, and vault state; secret provisioning (C.3 item 4); the pip
network policy (C.3 item 5); the state-directory ownership decision
(C.3 item 1 → C.7); the render/video membership decision (C.3 item 2); who
created the evidence subdirectories (C.7). No conclusions beyond the
transcripts are drawn here.

Expected outcome: the C.1 fact sheet, with every `<VERIFY:...>` placeholder in
this document replaced by an observed value, and every B-inventory conflict
listed explicitly.

#### Stage 0 re-run — precondition to CHECKPOINT 1

Host state can drift between the 2026-11-26 fact sheet and the day an
approval is granted, so immediately before CHECKPOINT 1 the same read-only
checks are re-run (all NOT AUTHORIZED for the builder; read-only for John),
plus one new check for the recommended nested layout:

```sh
# read-only, NOT AUTHORIZED: drift re-run + nested-layout precondition
stat -c '%U:%G %a %n' /opt/mediaflow /etc/mediaflow /var/lib/mediaflow /srv/media /usr/share/doc/mediaflow 2>&1
ls -ld /run/mediaflow 2>&1
[ -e /var/lib/mediaflow/state ] && echo "CONFLICT: nested state dir already exists" \
                             || echo "absent: /var/lib/mediaflow/state (expected for option D)"
```

Any difference from the 2026-11-26 fact sheet — a destination that now
exists, a unit that now loads, a group that appeared, or a nested state dir
already present — is a stop-and-decide before any approval, not something to
absorb silently.

**STOP / CHECKPOINT 1 — approval to perform any write (Stage 1+).** Requires:
re-run clean (no drift, nested state dir absent); fact sheet reviewed; C.3
decisions 1, 2 and 5 taken (per the approval record); inventory conflicts
resolved per artifact.

### Stage 0B — clean pinned-source export on john-server (temporary writes; NOT AUTHORIZED)

CHECKPOINT 1's approval must explicitly include this temporary export. Do not
copy from a possibly dirty working checkout. `git archive` reads the pinned
commit object, not uncommitted working-tree changes. The following commands
are run individually on john-server; the current reviewed pin is shown and must
be re-pinned if John approves a different revision. No cleanup is authorized:
retain the export through acceptance, with removal a separate later decision.

**Checkout location and reader:** the agent works **on john-server**. Stage 0B
uses `TRUSTED_CHECKOUT="$HOME/mediaflow-src"`, a **John-owned clone of the
agent's on-server repository**, not the agent's working checkout itself. John
runs the archive step as John. John ownership avoids Git's dubious-ownership
refusal without any `safe.directory` change; do not add such an entry silently.
The subsequent unqualified `git`, archive, extraction and verification commands
all run as **John**, not as root, mediaflow or the host `agent`. The extracted
export is created by John and is readable by John and by root for the later
install commands; mediaflow does not need to read the trusted checkout or
export.

```sh
# proposed, NOT AUTHORIZED: identify the trusted checkout and exact commit.
TRUSTED_CHECKOUT="$HOME/mediaflow-src"
# Verify John owns the clone of the agent's on-server repository and can
# resolve HEAD without a dubious-ownership error. No sudo and no safe.directory
# change is used; all unqualified commands below also run as John.
stat -c '%U:%G %a %A %n' "$TRUSTED_CHECKOUT"
git -C "$TRUSTED_CHECKOUT" rev-parse HEAD
PINNED_SHA=c667ce77170e2cb84abbfeb60db8d6749e2f1438
# This must print exactly the same 40-hex commit before archive creation.
git -C "$TRUSTED_CHECKOUT" rev-parse HEAD
test "$(git -C "$TRUSTED_CHECKOUT" rev-parse HEAD)" = "$PINNED_SHA"
git -C "$TRUSTED_CHECKOUT" rev-parse "$PINNED_SHA^{commit}"

# NOT AUTHORIZED: create a fresh temporary export directory and archive the
# commit, not the checkout's working tree. mktemp prints a unique path; retain
# and review that path. Do not reuse an existing export.
EXPORT_PARENT="$(mktemp -d /var/tmp/mediaflow-export.XXXXXXXX)"
git -C "$TRUSTED_CHECKOUT" archive --format=tar \
  --output="$EXPORT_PARENT/mediaflow.tar" "$PINNED_SHA"
mkdir "$EXPORT_PARENT/tree"
# Set ordinary 0755-directory/0644-file permissions before extraction.
umask 022
tar -xf "$EXPORT_PARENT/mediaflow.tar" -C "$EXPORT_PARENT/tree"
REPO="$EXPORT_PARENT/tree"
echo "$REPO"
# Every later $REPO reference in this document means this extracted tree.
# Keep this variable in the same reviewed shell/session; do not substitute the
# original working checkout.

# NOT AUTHORIZED: independently verify the extracted Git tree object. Initialize
# verification metadata in a SEPARATE temporary directory, not in $REPO, so the
# extracted source stays exactly the archive contents. This does not alter the
# trusted checkout. write-tree must equal the pinned commit's tree.
git -C "$TRUSTED_CHECKOUT" rev-parse "$PINNED_SHA^{tree}"
git init --quiet "$EXPORT_PARENT/verify"
git --git-dir="$EXPORT_PARENT/verify/.git" --work-tree="$REPO" config core.autocrlf false
git --git-dir="$EXPORT_PARENT/verify/.git" --work-tree="$REPO" config core.filemode true
git --git-dir="$EXPORT_PARENT/verify/.git" --work-tree="$REPO" add -A
test "$(git --git-dir="$EXPORT_PARENT/verify/.git" --work-tree="$REPO" write-tree)" = \
  "$(git -C "$TRUSTED_CHECKOUT" rev-parse "$PINNED_SHA^{tree}")"
# Re-confirm that the trusted checkout did not move during export.
test "$(git -C "$TRUSTED_CHECKOUT" rev-parse HEAD)" = "$PINNED_SHA"
```

The `echo "$REPO"` output must be exactly `$EXPORT_PARENT/tree`; any other
source path is a stop. A failed SHA test, archive error, or non-empty
pre-existing export is also a stop. The `write-tree` comparison verifies the
extracted file tree, including Git's
recorded executable bits; it does not validate host ownership, ACLs, mounts,
or later build products. The manifest's `repo` value is this export path and
its `revision` is `$PINNED_SHA`.

### Stage 0C — download the reviewed wheelhouse (temporary writes; NOT AUTHORIZED)

Before any Stage 1/2 installation write, create a John-owned wheelhouse under
`/var/tmp`. Only the wheelhouse, pip cache and network reads are in scope; this
is not an install. The lock's five hashed wheels and the local build's
`setuptools>=69` requirement (`pyproject.toml:1-3`) are downloaded separately
so `--require-hashes` applies only to the lock file.

```sh
# proposed, NOT AUTHORIZED: network reads plus wheelhouse/pip-cache writes only.
WHEELHOUSE="$(mktemp -d /var/tmp/mediaflow-wheelhouse.XXXXXXXX)"
echo "$WHEELHOUSE"
python3 -m pip download --dest "$WHEELHOUSE" \
  --require-hashes --only-binary=:all: \
  -r "$TRUSTED_CHECKOUT/requirements.lock"
python3 -m pip download --dest "$WHEELHOUSE" \
  --only-binary=:all: 'setuptools>=69'
# Review the exact six wheels before any install: five lock wheels plus
# setuptools. Unexpected files, sdists, missing wheels or a download error STOP.
find "$WHEELHOUSE" -maxdepth 1 -type f -printf '%f\n' | sort
```

Retain this exact directory for Stage 2. A failure or incomplete wheelhouse
stops before Stage 1; do not silently switch to the network. The existing
online Stage 2 variant below is a separate fallback requiring its own explicit
network approval.

### Stage 1 — accounts and groups (mutating; NOT AUTHORIZED)

```sh
# proposed, NOT AUTHORIZED; only for names confirmed absent at Stage 0
groupadd --system mediaflow
groupadd --system media
useradd --system --gid mediaflow --home-dir /opt/mediaflow --no-create-home --shell /usr/sbin/nologin mediaflow
# Delegated membership choice (2026-12-02): NO usermod command is live.
# systemd/mediaflow.service:11-12 supplies Group=media and
# SupplementaryGroups=render video directly to the unit's process.
#
# COMMENTED ALTERNATIVE ONLY — installer parity, NOT AUTHORIZED and not the
# delegated choice. John may select this alternative before CHECKPOINT 1.
# It mirrors install.sh:315-317 ("for grp in media render video; if getent
# group \"$grp\"; then usermod -aG \"$grp\" mediaflow; fi"), with one
# single-group -aG call per existing group:
#   usermod -aG media mediaflow
#   usermod -aG render mediaflow
#   usermod -aG video mediaflow
# Parity consequence: mediaflow gains a supplementary membership in media and
# in the render/video groups shared with jellyfin, john and ether. That would
# matter to out-of-unit processes run as mediaflow; the unit itself receives
# its groups from the unit file either way. Do not uncomment these lines
# without changing the delegated-decision record first.
```

Stage 1 reconciliation is account-only (NOT AUTHORIZED), not the C.6 manifest
check — the manifest does not exist until Stage 2:

```sh
# read-only, NOT AUTHORIZED: confirm the three new principals and that
# mediaflow has no supplementary media/render/video membership.
getent passwd mediaflow
getent group mediaflow
getent group media
id mediaflow
# Expected primary group: mediaflow. Expected supplementary groups: none of
# media, render or video. Do not run the manifest reconciliation yet.
```

Effects: system account(s) exist. Reversal: see section E (accounts are not
reversed by the manifest rollback).

### Stage 2 — directories, code, venv, configuration (mutating; NOT AUTHORIZED)

Commands follow the installer's own write sequence (`install.sh:266-368`);
media directories are deliberately absent here (Stage 5 only).

```sh
# proposed, NOT AUTHORIZED; every target must have been confirmed absent at Stage 0
# install -d semantics: the installer skips existing paths entirely
# (install.sh:140-142: "if [[ -e \"$path\" ]]; then return 0; fi") and never
# resets owner/mode on them. GNU install -d on an EXISTING directory would
# apply the given owner/mode — so every install -d below is "only if absent";
# the existing /var/lib/mediaflow tree is preserve-ALWAYS (only one added entry).
# File installs mirror install_file's real (non-rehearsal) form with explicit
# -o/-g (install.sh:150-158); the rehearsal form omits them, this draft does not.
# (1) nested state directory first: the manifest's parent (recommended option
#     D, C.3 item 1 / C.7) — parent /var/lib/mediaflow stays root:root 755 and
#     gains exactly this one entry; evidence/ is untouched
sudo install -d -o mediaflow -g media -m 2775 /var/lib/mediaflow/state   # only if absent
# Verify both the install implementation and the just-created mode/owner before
# any later write. STOP unless stat prints exactly 2775 mediaflow:media.
sudo install --version
sudo stat -c '%a %U:%G %n' /var/lib/mediaflow/state
# (2) manifest next, INSIDE the nested state dir — see "Manifest ordering"
#     below (install.sh:267-306). Create and manually populate it BEFORE any
#     later write. The reviewed JSON must include schema 2, revision/provenance,
#     preserved/principals, and initially only the state-directory DIR entry in
#     created_files. Append each created path immediately after its own write,
#     including copied trees and the manual-only venv tree entry; do not list
#     future Stage 3 units early. An empty file or '{}' is not a manifest and
#     stops the stage. No generator/helper is supplied.
sudo install -o root -g root -m 0644 /dev/null /var/lib/mediaflow/state/install-manifest.json
sudoedit /var/lib/mediaflow/state/install-manifest.json
python3 -m json.tool /var/lib/mediaflow/state/install-manifest.json >/dev/null
# (3) configuration directories (install.sh:333-335) — only if absent
sudo install -d -o root -g media -m 0750 /etc/mediaflow
sudo install -d -o root -g media -m 0750 /etc/mediaflow/presets.d /etc/mediaflow/experimental
# (4) state subdirectories, under the NESTED state_dir (install.sh:336-337;
#     config.py:261, 265 derive them from state_dir) — only if absent
sudo install -d -o mediaflow -g media -m 2775 /var/lib/mediaflow/state/backup /var/lib/mediaflow/state/logs
# (5) code tree (install.sh:338-345) — only if absent (existing tree = conflict)
sudo install -d -o root -g root -m 0755 /opt/mediaflow
sudo cp -R "$REPO"/pyproject.toml "$REPO"/requirements.lock "$REPO"/README.md "$REPO"/src "$REPO"/tools "$REPO"/docs /opt/mediaflow/
# (6) documentation (install.sh:346-347) — only if absent (existing dir = conflict)
sudo install -d -o root -g root -m 0755 /usr/share/doc/mediaflow && sudo cp -R "$REPO"/docs/. /usr/share/doc/mediaflow/
# (7) venv and package (install.sh:349-353) — PREFERRED OFFLINE ROUTE using
# the Stage 0C wheelhouse. --no-index prevents any package-index access;
# --find-links covers both the lock and isolated setuptools build.
sudo python3 -m venv /opt/mediaflow/venv
sudo /opt/mediaflow/venv/bin/pip install --no-index --find-links "$WHEELHOUSE" \
  --require-hashes --only-binary=:all: -r /opt/mediaflow/requirements.lock
sudo /opt/mediaflow/venv/bin/pip install --no-index --find-links "$WHEELHOUSE" \
  --no-deps /opt/mediaflow
# FALLBACK ONLINE VARIANT, only if John explicitly approves a new network
# window instead of Stage 0C (also NOT AUTHORIZED):
# sudo /opt/mediaflow/venv/bin/pip install --require-hashes --only-binary=:all: -r /opt/mediaflow/requirements.lock
# sudo /opt/mediaflow/venv/bin/pip install --no-deps /opt/mediaflow
# (8) configuration files (install.sh:357-368) — file targets must be absent
#     (the Stage 0 conflict check refuses any existing file)
sudo install -o root -g root -m 0644 "$REPO"/config/config.toml.example /etc/mediaflow/config.toml   # dry_run stays true
sudo install -o root -g media -m 0640 "$REPO"/config/tmdb.env.example /etc/mediaflow/tmdb.env    # placeholder contents; real tokens are a John-supplied input
sudo install -o root -g media -m 0640 "$REPO"/config/notify.env.example /etc/mediaflow/notify.env # placeholder contents; real tokens are a John-supplied input
sudo install -o root -g root -m 0644 "$REPO"/presets/*.toml /etc/mediaflow/presets.d/                # glob matches the five top-level presets only; presets/experimental/ is a directory and is not matched
sudo install -o root -g root -m 0644 "$REPO"/presets/experimental/1080p-best-x265-mp4.toml /etc/mediaflow/experimental/1080p-best-x265-mp4.toml
# (9) state_dir edit — RECOMMENDED (option D), pending John's approval;
#     a separate, explicit step. Point state_dir at the nested directory so
#     the doctor and the service read state.db, backup/, logs/,
#     capabilities.json, status.json and progress.json there
#     (config.py:257-277; doctor.py:663). The file keeps mode 0644 root:root;
#     the validator requires only an absolute path (config.py:793-797).
sudo sed -i 's|^state_dir = .*|state_dir = "/var/lib/mediaflow/state"|' /etc/mediaflow/config.toml
```

**Read access for John:** `/etc/mediaflow` is `root:media 0750`. The unit's
primary `media` group can traverse it, but John is not assumed to be in that
group, so John needs `sudo` to read the config, presets and secret files
(**NOT AUTHORIZED**). This does not change the delegated rule that mediaflow
has no supplementary memberships; it is an operator-access consequence, not a
reason to add John to `media` silently. By contrast, the
`mediaflow:media 2775` state directories give others read/traverse permission
and the manifest is `0644`, so John can read it without sudo. The C.6 `find`
sweep and applicable `sha256sum` commands still need sudo for `/etc/mediaflow`
and its descendants; the manifest JSON check itself does not.

#### Stage 2 mode verification (read-only; NOT AUTHORIZED)

Immediately after step (9), verify the three setgid state directories before
using them or running reconciliation. Do not proceed on a mismatch.

```sh
# read-only, NOT AUTHORIZED: expected owner mediaflow:media and mode 2775 for
# all three paths; no command below changes metadata.
sudo stat -c '%a %U:%G %n' \
  /var/lib/mediaflow/state \
  /var/lib/mediaflow/state/backup \
  /var/lib/mediaflow/state/logs
```

Expected output has mode `2775` and owner `mediaflow:media` on every line.
`/var/lib/mediaflow` itself remains `root:root 755`; it is deliberately not in
this list. F.2 acceptance repeats this requirement.

#### Exact initial manifest JSON

The initial manual manifest has the following exact structure. Replace only
`<absolute-export-tree>` with the actual `$REPO` value; if the approved source
pin changes, replace `revision` as well. All other values are the expected
initial values for the nested, host-only, real (non-rehearsal) installation.
`null` hashes are correct at this point: the state directory is not a regular
file, and no final regular-file hash pass has occurred.

```json
{
  "created_files": [
    {
      "kind": "DIR",
      "path": "/var/lib/mediaflow/state",
      "sha256": null
    }
  ],
  "host_only": true,
  "model": "create-only",
  "preserved": [
    {
      "gid": 0,
      "mode": "0o755",
      "path": "/var/lib/mediaflow",
      "uid": 0
    },
    {
      "gid": 0,
      "mode": "0o755",
      "path": "/var/lib/mediaflow/evidence",
      "uid": 0
    }
  ],
  "principals": {
    "media_group": "created-or-existing",
    "mediaflow_group": "created-or-existing",
    "mediaflow_user": "created-or-existing"
  },
  "repo": "<absolute-export-tree>",
  "replaced": [],
  "revision": "c667ce77170e2cb84abbfeb60db8d6749e2f1438",
  "schema": 2,
  "test_mode": false
}
```

Field derivation from the writer (`install.sh:267-305`): schema 2, revision,
repo, `host_only` and `test_mode` booleans, `model`, progressive
`created_files` with null initial hashes, empty `replaced`, `preserved` with
numeric uid/gid and `stat.S_IMODE` formatted as an octal string, and the three
`created-or-existing` principals. The writer sorts keys and indents JSON by
two spaces (`install.sh:183,303-304`). Its preservation loop records
`STATE_DIR` only if it pre-exists and `$STATE_DIR/evidence` only if that
nested path exists (`install.sh:241-256`). Under this draft's new nested state
directory those automatic entries would not cover the observed parent and old
evidence tree, so the two `preserved` entries above are a **deliberate manual
addition using the same schema**, recording `/var/lib/mediaflow` and
`/var/lib/mediaflow/evidence` from the 2026-11-26 fact sheet. They are not a
claim that install.sh discovers them automatically. Re-check their numeric
uid/gid/mode immediately before writing; drift stops the stage.

#### Manifest ordering (what a manual run would have to reproduce)

Grounded in `install.sh:266-306` (write) and `install.sh:160-187`
(`finalize_manifest`, EXIT trap). The installer's actual order is:

1. Create the manifest's parent — under the recommended nested option,
   `/var/lib/mediaflow/state` (mode 2775 `mediaflow:media`) — the only write
   that happens before the manifest exists (`install.sh:266` creates the
   state dir; the nested location follows the approved `state_dir`).
2. Write `/var/lib/mediaflow/state/install-manifest.json` **before every
   other write**: schema 2 with the pinned revision, repo, `host_only`,
   `test_mode`,
   `model: "create-only"`, `replaced: []`, `preserved` (path/uid/gid/mode of
   any pre-existing state/evidence), and `principals`
   (`install.sh:267-306`). At this point `created_files` contains **only
   paths created so far — just the state-directory `DIR` entry** — because
   `CREATED_FILES` is populated progressively by `mark_created` as writes
   happen (`install.sh:269` renders the array as it stands at write time).
3. Perform the remaining writes, appending each created path to
   `CREATED_FILES` (`install.sh:134-138, 339-345`).
4. Near the **end** of the script — after the units are written — export the
   accumulated list (`export MF_CREATED_FINAL`, `install.sh:397`).
5. At process exit, the trap (`install.sh:187`) appends any
   `MF_CREATED_FINAL` entries not already recorded and computes the hashes:
   for every `created_files` entry, `sha256` of the file bytes if it is a
   file, `null` otherwise, then writes the manifest back
   (`install.sh:160-186`).

   Hash-timing detail for the manual procedure: `config.toml` is installed at
   Stage 2 step (8) and **edited at step (9)** (the `state_dir` change), so
   its recorded hash must be computed **after step (9)**. Hashing it at
   install time would record the pre-edit bytes, and the C.6 reconciliation
   check would flag `HASH-MISMATCH` on the final file. The same rule applies
   to any file a later step touches: hash the final bytes, exactly as the
   installer's end-of-run trap does.

So the *installer* does **not** write the full created_files list up front;
the complete list reaches the manifest only via `finalize_manifest` from
`MF_CREATED_FINAL`, which is exported only after all writes
(`install.sh:397`). The manual procedure follows that progressive model:
initially record only the state directory, append each created path immediately
after its write, and do not list future Stage 3 units during Stage 2. This
keeps each stage's reconciliation free of false `MISSING` entries for work not
yet performed. It adds one deliberate manual-only entry,
`FILE:/opt/mediaflow/venv`, because the installer creates but does not record
the venv (`install.sh:348-353`); like the installer's copied-tree entries, this
is one tree-level record, not a claim that every descendant has its own hash.

**Tree-entry kind and rollback behavior:** a copied/generated tree is recorded
as `kind: "FILE"` even though it is a directory on disk (`install.sh:339-345`).
`DIR` is reserved for an individual directory creation such as the nested state
directory. The manifest kind is metadata; rollback tests the on-disk type. For
a directory it enters `path.is_dir()`, recursively visits children, applies the
never-remove filters, and prunes empty directories
(`tools/install_rollback.py:149-199`). It does **not** verify a SHA-256 for each
descendant; a top-level null/non-file hash is not per-file protection. The
`removed` report can include paths not actually removed
(`tools/install_rollback.py:135-141,169-171`, also E-4). C.6 reconciliation is
therefore two-sided: the manifest/hash check plus the explicit disk-side `find`
sweep of `/opt/mediaflow`, `/usr/share/doc/mediaflow`, `/etc/mediaflow`, and
`/var/lib/mediaflow/state` shown above. The sweep catches disk entries outside
recorded tree coverage; it cannot prove that every descendant inside a recorded
tree was expected.

After Stage 2 step (9), the human computes SHA-256 for every recorded regular
file with an explicit `sudo sha256sum <path>` invocation and edits the final hashes
into the manifest; directory/tree entries remain `null`. After Stage 3, the
human appends the five unit entries and repeats that final-file hash pass. A
missing append or hash is a stop, not a successful reconciliation. What
`tools/install_rollback.py` consumes is exactly `created_files[].path`
(absolute) and `created_files[].sha256`
(`tools/install_rollback.py:115-124`); its never-remove filters and its hash
gate (`:97-107`) then apply.

#### Optional batch manifest appends

The default remains **append each path immediately after its write**. If John
explicitly chooses fewer editor invocations, a batch append after Stage 2 step
(9) is an acceptable **alternative only when its tradeoff is recorded**: create
the initial manifest exactly as above, perform steps (3)–(9), then append every
path created by those steps in one edit before the final hash pass and C.6
reconciliation. Stage 3 remains a separate append/hash batch.

The tradeoff is a larger rollback blind window. A failure before the batch
append leaves the on-disk manifest with only the initial state-directory entry,
so those newer paths are outside rollback's `created_files` scope. This mirrors
the installer's pre-`MF_CREATED_FINAL` exposure documented in E-7
(`install.sh:160-187,397`; `tools/install_rollback.py:115-124`). Immediate
appends narrow that window; batching reduces editor operations but does not
make the missing entries recoverable by C.6 after a crash. No silent switch to
batching is permitted.

#### Expected setuptools build and egg-info artifacts

`pip install --no-deps /opt/mediaflow` uses `setuptools.build_meta`
(`pyproject.toml:1-3`). Depending on the pip/setuptools version and build path,
the source tree may contain top-level `build/`, top-level
`mediaflow.egg-info/`, and/or `src/mediaflow.egg-info/` after the local
package build. The `src/` layout makes the last location possible as well as
the conventional top-level one. Their presence is **not guaranteed** and was
not verified on john-server; the isolated build may instead leave its
temporary products outside the source tree. They are expected only as possible
post-build artifacts, not files in the clean `git archive` export.

Inspect them explicitly after step (7), and if present append one copied-tree
`FILE` entry per actual generated directory before reconciliation:

```sh
# read-only, NOT AUTHORIZED: expected possible build products only; no claim
# that both must exist. Any other unexpected top-level artifact stops review.
find /opt/mediaflow -maxdepth 2 \
  \( -name build -o -name '*.egg-info' \) \
  -printf '%y %U:%G %m %p\n'
# Possible outputs: /opt/mediaflow/build,
# /opt/mediaflow/mediaflow.egg-info, and/or
# /opt/mediaflow/src/mediaflow.egg-info. Append only directories actually found,
# using the copied-tree kind FILE (rollback sees directories on disk):
# FILE:/opt/mediaflow/build
# FILE:/opt/mediaflow/mediaflow.egg-info
# FILE:/opt/mediaflow/src/mediaflow.egg-info
# Their hashes remain null. Absence is not an error; presence is not
# "undocumented drift" once reviewed and appended.
```

Do not delete or normalize these directories, and do not add wildcard manifest
entries. The manifest records only artifacts that actually exist. Any other
build residue requires a separate stop-and-review rather than a blanket
"expected files" exemption.

**Limitation (not repaired here):** a hand-written manifest *can* match what
the rollback tool expects — the shape above is sufficient — but nothing
generates or validates it. A missed or misspelled path silently shrinks the
rollback scope, and a file entry left with an empty/`null` hash silently
disables the hash-mismatch protection (`tools/install_rollback.py:97-107`
treats a missing hash as matching). Any approved run would need the manifest
verified afterwards by an independent read-only listing against the recorded
`created_files`. No helper script is proposed or provided by this draft (that
choice is registered in C.6).

#### Stage-2 reconciliation table (inventory item → creating stage/command)

| B item | Created in | Command |
|---|---|---|
| 1 group `mediaflow` | Stage 1 | `groupadd --system mediaflow` (existence-gated) |
| 2 group `media` | Stage 1 | `groupadd --system media` (existence-gated) |
| 3 user `mediaflow` | Stage 1 | `useradd --system ...` (existence-gated) |
| 4 memberships | none under the delegated choice | No live `usermod`; three single-group calls are shown in Stage 1 only as a commented installer-parity alternative |
| 5 code tree `/opt/mediaflow` | Stage 2 (5) | `install -d` 0755 `root:root` (only if absent) + `cp -R` |
| 6 venv | Stage 2 (7) | `python3 -m venv` |
| 7 package install | Stage 2 (7) | `pip install --no-deps /opt/mediaflow` |
| 8 `/etc/mediaflow` | Stage 2 (3) | `install -d` 0750 `root:media` (only if absent) |
| 9 `config.toml` | Stage 2 (8) | `sudo install -o root -g root -m 0644` from example |
| 10 `tmdb.env`, `notify.env` | Stage 2 (8) | `sudo install -o root -g media -m 0640` from examples; real contents John-supplied |
| 11 `presets.d/`, `experimental/` + presets | Stage 2 (3, 8) | dirs 0750 `root:media` (only if absent); five presets + experimental preset via `sudo install -o root -g root -m 0644` |
| 12 `/var/lib/mediaflow/state` (nested) | Stage 2 (1) | `install -d` 2775 `mediaflow:media` (only if absent; parent `root:root 755` gains this one entry; recommended option D) |
| 13 `state/backup/`, `state/logs/` | Stage 2 (4) | `install -d` 2775 `mediaflow:media` (only if absent; under the nested `state_dir`) |
| 14 install manifest | Stage 2 (2, hash fill-in at end) | `/var/lib/mediaflow/state/install-manifest.json`; see "Manifest ordering" |
| 14b `state_dir` config edit | Stage 2 (9) | `sed -i` on `/etc/mediaflow/config.toml` → `state_dir = "/var/lib/mediaflow/state"` (0644 `root:root` preserved; recommended option D) |
| 15 media root set | Stage 5, split approval | Minimal layout before CHECKPOINT 2 start; real processing behind CHECKPOINT 3 — not a Stage 2 command |
| 16 `/usr/share/doc/mediaflow` | Stage 2 (6) | `install -d` 0755 `root:root` (only if absent) + `cp -R docs/.` |
| 17 five systemd units | Stage 3 | `sudo install -o root -g root -m 0644` (Stage 3; targets must be absent) |
| 18 `/run/mediaflow` | systemd | `RuntimeDirectory=mediaflow` at activation; no manual command |
| 19 daemon-reload/enable | deferred | behind CHECKPOINT 2 |
| 20 preserved artifacts | — | no command; conflicts refuse |
| 21 hardware registry | — | no command; evidence-only |

### Stage 3 — systemd units staged inactive (mutating; NOT AUTHORIZED)

```sh
# proposed, NOT AUTHORIZED; each target must have been confirmed absent at
# Stage 0 (the installer's conflict loop checks the service and both timers,
# install.sh:226-236; this draft also checks the two oneshot service files)
# -o/-g match install_file's real form (install.sh:150-158). /etc/systemd/system
# itself exists on any systemd host (installer: install.sh:379, skip-if-existing);
# do not create or re-mode it.
sudo install -o root -g root -m 0644 "$REPO"/systemd/mediaflow.service      /etc/systemd/system/
sudo install -o root -g root -m 0644 "$REPO"/systemd/mediaflow-trash.service /etc/systemd/system/
sudo install -o root -g root -m 0644 "$REPO"/systemd/mediaflow-trash.timer   /etc/systemd/system/
sudo install -o root -g root -m 0644 "$REPO"/systemd/mediaflow-doctor.service /etc/systemd/system/
sudo install -o root -g root -m 0644 "$REPO"/systemd/mediaflow-doctor.timer   /etc/systemd/system/
```

Before C.6 reconciliation, append the five unit entries to the manifest and
complete the final-file hash pass (**NOT AUTHORIZED**):

```sh
# Append the five newly created unit entries with a manual edit; do not add
# any path before it exists. Then hash each recorded regular file explicitly.
sudoedit /var/lib/mediaflow/state/install-manifest.json
sudo sha256sum /etc/systemd/system/mediaflow.service \
  /etc/systemd/system/mediaflow-trash.service \
  /etc/systemd/system/mediaflow-trash.timer \
  /etc/systemd/system/mediaflow-doctor.service \
  /etc/systemd/system/mediaflow-doctor.timer
# Edit these hashes (and every other recorded regular file's final hash) into
# the manifest, then validate the JSON. Tree/directory entries keep null hashes.
sudoedit /var/lib/mediaflow/state/install-manifest.json
python3 -m json.tool /var/lib/mediaflow/state/install-manifest.json >/dev/null
```

Units are copied but **not** enabled, started, or daemon-reloaded here. They
remain inactive until CHECKPOINT 2.

**STOP / CHECKPOINT 2 — approval for service activation** (detailed in
`docs/CHECKPOINT_2_PLAN.md`; includes `systemctl daemon-reload`, `enable`,
`start`, and the HW-006..013 verification plan). Not part of host-only
installation. The minimal media layout is a separate prerequisite approved
before the service start, not an implication of copying these units.

### Stage 4 — host-only acceptance (read-only verification; see F.2)

### Stage 5 — media layout prerequisite, then processing

Out of scope for host-only Stages 1–3 and split into two approvals:

1. **Minimal pre-CHECKPOINT-2 layout:** `docs/CHECKPOINT_3_PLAN.md` sections
   2–3 define the permission choice and required directories needed before
   `mediaflow.service` can start (`src/mediaflow/engine.py:257-267`). This is
   separately approved; it does not approve live conversion.
2. **Real processing:** requires **STOP / CHECKPOINT 3** and the separately
   approved `dry_run=false` decision (or the explicit scoped remux waiver).

The gated initializer is `tools/media_init.py`: after resolving the supplied
root, it refuses resolved `/srv/media` without
`MEDIAFLOW_MEDIA_INIT_APPROVED=1` (`tools/media_init.py:51-53`), refuses
symlinks it can still observe in the resolved path (`:29-39,61-63`), creates
its fixed pipeline tree and all five preset folders at mode 2775, and fails
closed when `--apply` lacks explicit UID/GID (`:65-71`). It does not create
`/srv/media/movies` or offer a two-remux-folder mode
(`tools/media_init.py:11-25,55-88`). Because `Path.resolve()` happens before
the production-root and symlink checks, a symlink in the **supplied** root can
be dereferenced before either check and can bypass the exact `/srv/media`
comparison; `docs/CHECKPOINT_3_PLAN.md` therefore requires an external
`namei`/physical-path precheck. No blanket "all supplied-root symlinks are
refused" claim is made.

There is deliberately **no one-shot installer, script, or command sequence in
this draft** that performs Stage 1→3 unattended; each command is reviewed and
run individually, and the checkpoints cannot be bypassed by construction
(no automation is provided).

## E. Failure handling and rollback

Grounded in a read of `tools/install_rollback.py` (all 213 lines) and
`install.sh:160-187, 266-306` at the starting reference. Passing sandbox tests
(`tests/test_deployment_safety_round3.py::test_installer_manifest_and_rollback_cover_created_files`)
prove the tested scenario only; they do **not** establish that rollback is
complete or safe on a real host.

What rollback can do (by design, `tools/install_rollback.py:110-199`):
remove files recorded in `created_files` whose recorded SHA-256 still matches,
prune empty new directories, and never touch protected roots.

What cannot be reversed, and known gaps (blockers/limitations — **not repaired
in this task**):

| # | Class | Gap |
|---|---|---|
| E-1 | **Blocker for "clean uninstall" claims** | The five `/etc/systemd/system/mediaflow-*` unit files are in `NEVER_REMOVE_PATHS` (`tools/install_rollback.py:70-74`) even though the module docstring (lines 25–29) says they may be removed when recorded. Rollback leaves the (inactive) units behind; docstring and code disagree. A manual unit-removal decision would be required. |
| E-2 | Limitation | `/etc/mediaflow` is unconditionally protected (`:61`): `config.toml`, presets and **secrets** survive any rollback by design. Removal is a separate decision. |
| E-2b | Limitation | `/usr/share/doc/mediaflow` is also in `NEVER_REMOVE_PATHS` (`tools/install_rollback.py:67`, "Documentation outside the install scope") although a create-only install **creates** it (`install.sh:346-347`). Rollback therefore leaves the installed documentation tree behind; its removal would be a separate manual decision. |
| E-3 | Limitation | The installer records each copied tree as a single entry (`FILE:$PREFIX/src`, `install.sh:339-345`). Rollback descends into such entries via `_remove_path_recursive` (`:175-199`) **without per-file hash verification** (the hash gate applies to top-level entries; a missing hash counts as matching, `:97-107`). Contrary to the docstring claim ("only when their SHA-256 still matches"), files modified after install under those trees may still be removed. |
| E-4 | Limitation | The `removed` report overstates: nonexistent paths and directories that could not be pruned are still appended to the output (`:135-141, 169-171`). Any future rollback must be verified with independent `find`/`stat` checks, not by trusting the list. |
| E-5 | Limitation | Accounts/groups (Stage 1) are not manifest artifacts — the manifest records principals only as "created-or-existing" (`install.sh:296-301, 319-330`) — and rollback never touches accounts. Reversal is a separate, explicitly approved manual action (`userdel`/`groupdel` **NOT AUTHORIZED** here). |
| E-6 | Limitation | There is no upgrade path. A repeat run over an existing installation is a conflict (`install.sh:226-239`); recovery from a half-approved manual state is a per-artifact decision, not a tool. |
| E-7 | Boundary (corrected 2026-11-26) | Failure **before** the manifest write = preflight refusal, nothing written, nothing to roll back. Failure **after the manifest write but before `export MF_CREATED_FINAL`** (`install.sh:397`) = the manifest contains **only the state-directory `DIR` entry with a null hash**: paths created in that window (config dirs, `backup/`/`logs/`, the code tree, docs, config files, units) are not in `created_files` and are therefore **outside the rollback tool's scope**, and no hashes exist for them (`finalize_manifest` can only iterate recorded entries; `install.sh:160-186`). Any command failure in that window aborts into it under `set -e` (e.g., a failed `cp -R` at `install.sh:339-345`). Failure **after the export** = `finalize_manifest` appends the complete list and hashes it. The existing test injects `MEDIAFLOW_INSTALL_FAIL_AFTER="config"` (`tests/test_deployment_safety_round3.py:169-182`), which fires **after** the export (`install.sh:398-401`), so it covers only the post-export case: it asserts each `created_files` item *has* a `sha256` key (`:177` — key presence, not non-null values) and does **not** cover the pre-export window. A failure during a Stage 2 manual execution before the manifest step has no tool support at all — which is why C.6 uses account-only reconciliation after Stage 1 and manifest/filesystem reconciliation after Stages 2 and 3. Not repaired here. |
| E-8 | Checked, no gap found at this revision | `NEVER_REMOVE_NAMES` (`tools/install_rollback.py:50`: `install-manifest.json`, `evidence`, `backup`, `logs`) applies by file name at every depth, including inside `/opt/mediaflow`. The copied trees (`pyproject.toml`, `requirements.lock`, `README.md`, `src/`, `tools/`, `docs/`) were scanned at the starting reference: **no path matches any of those names**, so no copied artifact is spuriously protected. This is revision-specific: a future tree containing a directory named `logs`, `backup`, or `evidence` under the prefix would be shielded from rollback. |

Preserved unconditionally under all failure modes: `/srv/media` and everything
under it, `/var/lib/mediaflow` including `evidence/`, `backup/`, `logs/`,
`/etc/mediaflow` contents, `/usr/share/doc/mediaflow`, the manifest itself
(`NEVER_REMOVE_PATHS`, `NEVER_REMOVE_NAMES`, `tools/install_rollback.py:50-75`).

## F. Acceptance evidence

### F.1 Principle

Each future stage produces evidence **before** the next stage may be
requested. Evidence is recorded in `docs/VERIFIED.md` (style: what ran, where,
revision, result). Sandbox test success — including the 990/990 run reported
in A.3 — proves sandbox behavior only and **does not establish production
readiness** (`docs/DEPLOYMENT_SAFETY_HANDOFF.md` "Stop point").

### F.2 Host-only installation acceptance (this draft's scope)

After an approved Stage 1–3 sequence, host-only acceptance requires:

1. `install-manifest.json` exists at `/var/lib/mediaflow/state/` with schema
   2, correct revision, and finalized hashes for created files.
2. Read-only checks (approved, on-host): the five unit files exist under
   `/etc/systemd/system/`; `systemctl is-active` reports inactive and
   `is-enabled` reports disabled/static for each — **no** activation occurred.
3. Non-encoding doctor run (NOT AUTHORIZED; proposed):
   `sudo -u mediaflow -g media /opt/mediaflow/venv/bin/mediaflow --config /etc/mediaflow/config.toml doctor --json`
   runs **without** `--capabilities` and must produce a parseable doctor
   report containing the expected checks (including `config-generation`,
   `presets`, and `subprocess-audit`). Exit status alone is not acceptance:
   doctor uses class-aware outcomes, but the CLI's generic `ConfigError`
   handler also exits 4 (`src/mediaflow/cli.py:433-455,620-636`). An
   unreadable/missing config, permission failure, traceback or `mediaflow:`
   ConfigError message is a stop, not a successful doctor unknown. Record and
   resolve report failures/unknowns by class rather than accepting every
   0/2/3/4 blindly. Separately, an observational `status --json` must load the
   config and report dry-run on (`src/mediaflow/cli.py:71-86,145-180`). The
   flag and its behavior, verified against the code: `--capabilities` is
   a `store_true` option documented as "run explicitly approved hardware-only
   capability probes", with `--backends` (default `qsv,vaapi`) and
   `--accept-backends` (`none`/`qsv-required`/`vaapi-required`/`either`,
   default `none`) beside it (`src/mediaflow/cli.py:589-592`);
   `cmd_doctor` (`src/mediaflow/cli.py:433-449`) refuses `software` backends
   with exit 2 and only sets `run_capabilities` when the flag is present;
   `run_doctor` then runs the probes (`src/mediaflow/doctor.py:822-845`),
   where `run_capability_tests` (`doctor.py:412-440`) yields tri-state facts
   (`True`/`False`, or `None` for incomplete/deferred/spawn-failed). Doctor
   does **not** persist a capability file (`src/mediaflow/doctor.py:916-925`);
   the only located production writer is the daemon's version-change retest
   path, which requires a prior version (`src/mediaflow/daemon.py:298-341`).
   The fresh-install `capability-unknown` bootstrap issue is a documented stop
   condition in `docs/CHECKPOINT_2_PLAN.md`, not something this draft claims a
   doctor run resolves. Under the delegated no-membership choice the F.2
   process is not in `render`/`video`, so it
   cannot open `/dev/dri/renderD128` (`root:render 0660`, fact sheet) and
   hardware probes would report missing/unknown; that is expected here and
   honest — capability verification is deferred to the activation stage,
   where the unit's `SupplementaryGroups=render video` applies without any
   membership.
4. Configuration: `dry_run = true`; `state_dir = "/var/lib/mediaflow/state"`;
   secrets 0640 `root:media`.
5. Pre-existing `/var/lib/mediaflow` tree unchanged: parent still `root:root
   755` with exactly one added entry (`state/`), `evidence/` and its two
   subdirectories untouched (compare with the Stage 0 fact sheet). The Stage 2
   `stat` output confirms `state/`, `state/backup/`, and `state/logs/` are all
   mode `2775` and owned `mediaflow:media`.
6. Explicitly **out of acceptance**: service activation, timers, real encoder
   runs, media initialization, registry status changes, and hardware
   capability probes.

### F.3 Later-stage acceptance (defined, not authorized)

- **Service activation acceptance** (after CHECKPOINT 2): follow
  `docs/CHECKPOINT_2_PLAN.md`; journal shows a clean start, the two timers and
  two oneshots remain inactive, and the daemon stays `dry_run=true`.
  `SupplementaryGroups=render video` (`systemd/mediaflow.service:12`) gives an
  in-unit process device access without account membership, but no capability
  probe is implicitly approved. Default doctor and `--capabilities` are
  distinct (`src/mediaflow/cli.py:433-449,589-595`), and doctor does not write
  the capability file (`src/mediaflow/doctor.py:916-925`). The fresh-install
  bootstrap hold must not be reported as resolved by a probe.
- **Media processing acceptance** (after CHECKPOINT 3): the normal path remains
  first real encode under HW-001..005/014/015/024/042 checks, with
  `docs/QUESTIONS.md` items moved to `verified-on-hardware` only by recorded
  on-box evidence. Any first-remux exception is only the separately approved,
  scoped waiver in `docs/CHECKPOINT_3_PLAN.md`; it marks no item verified and
  does not enable an encode preset.

## F.4 Explicit non-claims

- This draft does not claim the host facts in A.4 are true.
- It does not claim rollback is complete (see E-1..E-8).
- It does not claim approval for any command it contains.
- It does not claim that passing sandbox tests establishes production
  readiness.

## G. Optional later work (listed, not done)

Sandbox evidence that would raise confidence in the recommended path. **Each
item is a separate future task needing its own authorization**; none is
performed by this draft, and none substitutes for John's approval:

- A scratch rehearsal with a **nested state_dir**: run the real `install.sh`
  in rehearsal mode with `MEDIAFLOW_INSTALL_STATE_DIR` set to a directory
  *inside* the validated scratch root (for example
  `$SCRATCH/state`), plus a nested `$STATE_DIR/backup`/`logs` layout, to
  exercise nested creation, the manifest at the nested path, and
  `finalize_manifest` end-to-end inside the sandbox containment.
- A rehearsal plus `tools/install_rollback.py --apply` against that nested
  manifest, confirming the rollback scope and the never-remove behavior with
  the nested layout.
- A doctor run in the sandbox against a scratch config whose `state_dir` is
  nested, confirming that a missing capability file is reported honestly and
  that doctor does not create it (`src/mediaflow/doctor.py:916-925`). The
  separate daemon version-change writer (`src/mediaflow/daemon.py:298-341`)
  must not be represented as a doctor write path.
- A `pip install --dry-run --require-hashes --only-binary=:all: -r
  requirements.lock` resolution on Python 3.14.4 in the sandbox (network
  read), confirming wheel availability for the five pinned packages, plus a
  separate resolution/download of `setuptools>=69` for the local package build
  (`pyproject.toml:1-3`). The lock-only command does not cover setuptools.
- An install-lock test variant asserting a nested `STATE_DIR` passes
  containment and reaches the later preflight, mirroring the recommended
  layout.

Each of these would be sandbox-only work under the existing scratch
discipline; none touches the host.
