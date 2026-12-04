# CHECKPOINT 3 plan — first real conversion, remux-only

**DRAFT — NOT APPROVED FOR EXECUTION. This document does not authorize
installation, service activation, media initialization, or host changes.**

Every command below is **NOT AUTHORIZED**. Apply nothing. This is a proposal
for John, not a script, an approval record, or a specification change. SPEC
remains v1.0. The minimal media layout and its permission choice require a
separate **PRE-ACTIVATION MEDIA-LAYOUT approval before CHECKPOINT 2**. The
first real conversion, global `dry_run=false`, and the remux-only waiver require
a later, separate **CHECKPOINT 3** approval. Neither is granted here.

## 1. Current stop conditions and proposed scope

The proposed live scope is the first **one or two sacrificial files**, using
only `keep-remux-mp4` and `keep-remux-mkv`. The three video-encode presets stay
disabled and have no convert folders. No encode preset is enabled by this plan.

Before any live job, all of these must be resolved and recorded:

1. Host-only Stages 1–3 are accepted.
2. The **PRE-ACTIVATION MEDIA-LAYOUT approval** for sections 2–3 has been
   granted and completed: the `/srv/media` permission choice is accepted and
   the required layout exists, including `/srv/media/movies`
   (`src/mediaflow/engine.py:257-267`).
3. CHECKPOINT 2 acceptance is then complete with `dry_run = true` and no
   active job.
4. The capability-bootstrap blocker in `docs/CHECKPOINT_2_PLAN.md` section 1 is
   resolved by a separately designed, reviewed and approved change. At this
   revision, a missing versioned capability file adds `capability-unknown`
   (`src/mediaflow/daemon.py:298-300,357-366`), which reaches every job start
   gate (`src/mediaflow/engine.py:3326-3353`; `src/mediaflow/guards.py:1407-1414`).
   Doctor explicitly does not write that file (`src/mediaflow/doctor.py:916-925`).
   This plan supplies no workaround.
5. Every item marked **Required** in section 4 is included in the gate.
   Pre-live items (for example HW-030/031 and the scratch protection drills)
   need evidence before `dry_run=false`; execution/acceptance items (for
   example HW-015/016/034/041/042) must be evidenced during the one/two-file
   gate before it can be accepted or expanded. The registry is authoritative
   for status, and only John's recorded evidence can change it
   (`docs/hardware_checks.toml:1-3`; `docs/QUESTIONS.md:1-11`).
6. John signs the scoped waiver record in section 4. The normal fresh-install
   rule is stricter: do not set `dry_run = false` until the QUESTIONS list is
   clear (`docs/QUESTIONS.md:3-11`; `docs/RUNBOOK.md:32-45`). Gradual real-title
   enablement otherwise waits for every required item
   (`docs/FIRST_RUN.md:120-125`; `docs/DEPLOYMENT.md:34-47`).

A failed prerequisite means stop. A technical ability to edit `dry_run` is not
approval to do so.

## 2. Pre-activation `/srv/media` ownership and permission decision

### 2.1 John-reported observations and the actual access problem

John supplied these host facts on **2026-12-04**. They are evidence for
planning, **not builder-verified observations**, and must be rechecked
read-only before approval:

| Path/fact | Reported state |
|---|---|
| `agentwork` group | GID `1002`; members `john` and `agent`; `agent` is an account on john-server |
| `/srv/media` | `john:jellyfin 0755` |
| `/srv/media/movies` | `john:agentwork 2775` |
| Existing movie folders | Mostly `agent:agentwork 2755` (not group-writable); one is `root:jellyfin` with its mode not reported |
| One loose file | `Clayface...mp4`, `root:agentwork 0644` |
| `/srv/media/music` | `john:agentwork 2775` |
| `/srv/media/tv` | `john:john 0775` |
| `/srv/media/_pipeline` | Absent |
| ACL tooling | `getfacl` is not installed; package `acl` is absent |
| Kernel setting | `fs.protected_hardlinks = 1` |
| Filesystem/free space | One ext4 root filesystem; `333G` free in the units John supplied |

The main unit runs `User=mediaflow`, `Group=media`, with
`ReadWritePaths=/srv/media /var/lib/mediaflow /run/mediaflow`
(`systemd/mediaflow.service:10-12,37-48`). `ReadWritePaths` relaxes the systemd
filesystem sandbox; it does **not** override POSIX ownership, mode bits or ACLs.
Two distinct write problems follow from the reported metadata:

1. Root `john:jellyfin 0755` gives mediaflow no create permission for the new
   `_pipeline/`.
2. Existing `movies/` is `john:agentwork 2775`. Mediaflow is not reported to be
   in `agentwork`, so other-bits `r-x` does not permit publishing into
   `movies/`. The delegated choice adds mediaflow to no supplementary group,
   while `Group=media` sets only the unit process's primary group
   (`systemd/mediaflow.service:10-12`).

The existing nested folders being mostly `2755` means their group has
read/traverse but not write; the loose `0644` file is readable by mediaflow
through other bits. The `root:jellyfin` folder's unreported mode prevents an
access conclusion. None of these existing files or folders is recursively
re-owned or re-moded by this plan.

### 2.2 Compare the three permission routes

All changes below are **proposed, NOT AUTHORIZED**, non-recursive, and subject
to fresh metadata, mount and content checks. Each leaves root, music and tv
unchanged and creates `_pipeline` as `mediaflow:media 2775` through the helper.

| Route | mediaflow | John | Jellyfin | John and `agent` / `agentwork` |
|---|---|---|---|---|
| **A. Install `acl`, then add only `user:mediaflow:rwx` on movies** | Gets a named-user write grant on movies and owns/writes the pipeline; no group membership or unit edit. Package installation itself is a separate host/network/package-database change with dependency and availability questions. | Remains owner of root and movies. The pipeline is still `mediaflow:media`, so the normal unprivileged preset drop needs a separate approved direct-write grant. | Root/movies/music/tv owner/group names and non-ACL mode bits are not intentionally changed, but `setfacl -m` can recalculate the ACL mask and effective group permissions; baseline ACL/mode evidence is mandatory. New staged outputs remain mediaflow:media with other-read as analyzed below. | `agentwork` retains group ownership, but effective group access depends on the preserved/restored ACL mask. Existing nested files/folders are not recursively edited. No group member is added. |
| **B. Add mediaflow to `agentwork`** | `User=mediaflow` initializes the account's default supplementary group list at service start, so account membership is effective at the next approved start; an already-active service needs an approved restart. Adding `agentwork` to the unit's `SupplementaryGroups=` is a separate sufficient alternative, not a second requirement; see the `systemd.exec` citation below. | John is already a member; no change to his ownership. His pipeline hand-off still needs a separate direct-write grant. | No intended Jellyfin metadata change, but `id jellyfin` must check primary-group effects not shown by `getent group`. New staged outputs remain group `media`. | Adds mediaflow to a shared group and grants it group-write on **all** accessible `agentwork 2775` directories, including movies and music, not just movies. Existing `2755` folders offer group read/traverse, not write. This is broader than required and is not recommended. |
| **C. `chgrp media` on movies only** | Primary `Group=media` grants publish write on movies; no package or account membership change. The pipeline is owned by the helper. | Remains user-owner of root and movies and needs no new membership for movies. His pipeline hand-off still needs a separate direct-write grant. | Movies' group changes from `agentwork` to `media`; read/traverse through other bits remains. Jellyfin is not a reported `agentwork` member, but its primary group must still be checked. New staged outputs remain group `media` and other-read. | `agentwork` loses group ownership and group-write on the movies parent; John and agent retain other-bits `r-x` there and all rights on `music`. Existing nested ownership/modes are untouched. This is one metadata change on one directory. |

The group semantics are documented in
[`systemd.exec(5)`, `User=` and `SupplementaryGroups=`](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html):
`User=` initializes the specified user's default group list, and
`SupplementaryGroups=` extends rather than replaces it. The unit itself is at
`systemd/mediaflow.service:10-12`. Actual systemd 259 behavior on john-server
was not exercised.

**Recommendation — pending John's explicit PRE-ACTIVATION MEDIA-LAYOUT
approval before CHECKPOINT 2: route C, `chgrp media` on movies only.** With the
ACL package absent, this avoids a package/network change and avoids route B's
unnecessary group-write exposure on music. It deliberately trades one movies
group-owner change for the smallest service-only grant. Choose route A instead
only if preserving movies' `agentwork` owner is more important and John
separately approves installing the ACL package. Route B is not recommended.

The earlier broader root conversion and John `media` membership are not needed
for this publishing route. Root stays `john:jellyfin 0755`; the helper run by
root creates `_pipeline`. John still needs a separately approved direct-write
grant into the `mediaflow:media` preset folders; acceptance does not assume a
privileged hand-off that bypasses those checks.

```sh
# NOT AUTHORIZED: reconfirm facts, memberships, nested metadata and package state.
stat -c '%U:%G %a %A %n' /srv/media /srv/media/movies /srv/media/music /srv/media/tv
find /srv/media/movies -xdev -maxdepth 2 -printf '%y %U:%G %m %P\n' | sort
id mediaflow
id john
id jellyfin
getent group media agentwork jellyfin
command -v getfacl setfacl || true
apt-cache policy acl
sysctl fs.protected_hardlinks

# NOT AUTHORIZED: route A only; inspect package availability/simulate first,
# then install only with separate package/network approval.
apt-get -s install acl
sudo apt-get install acl
# Save the COMPLETE pre-change ACL/mask before setfacl can recalculate it.
getfacl -p /srv/media/movies > <approved-acl-backup>
sudo setfacl -m u:mediaflow:rwx /srv/media/movies
getfacl -p /srv/media/movies

# NOT AUTHORIZED: route B, account-membership alternative. If the service is
# already active, a separately approved restart at CHECKPOINT 2 is required;
# if it is inactive, leave it stopped until the approved start. Do not add the
# unit group as well, and do not start/restart it during media layout.
sudo usermod -aG agentwork mediaflow

# NOT AUTHORIZED: route B, unit-only alternative (choose INSTEAD of usermod).
# Add agentwork to SupplementaryGroups=render video. daemon-reload and any
# restart are deferred to approved CHECKPOINT 2 activation; an inactive service
# stays stopped until then. Do not run either command during media layout.
sudoedit /etc/systemd/system/mediaflow.service

# NOT AUTHORIZED: route C (recommended) only; movies is already mode 2775.
# Do not recurse and do not change root, music, tv or existing nested entries.
sudo chgrp media /srv/media/movies

# NOT AUTHORIZED: verify the selected route's effective access without writing.
stat -c '%U:%G %a %A %n' /srv/media/movies
sudo -u mediaflow -g media test -w /srv/media/movies

# NOT AUTHORIZED: ROUTE B UNIT-ONLY acceptance, which sudo cannot reproduce
# because it does not inherit the unit directive. DEFER to approved activation;
# do not run this transient review service during pre-CHECKPOINT-2 media layout.
sudo systemd-run --wait --pipe \
  -p User=mediaflow -p Group=media \
  -p SupplementaryGroups="render video agentwork" \
  -p ReadWritePaths=/srv/media \
  /usr/bin/test -w /srv/media/movies
```

Route A reversal must restore the **complete saved ACL and mask** with
`setfacl --set-file=<approved-acl-backup> /srv/media/movies`
(**NOT AUTHORIZED**), not merely delete `u:mediaflow`: entry deletion would
not restore a pre-existing entry and would not guarantee the old mask or
effective group permissions. Route C reversal restores `agentwork` with
`chgrp agentwork /srv/media/movies` (**NOT AUTHORIZED**). Stop the service and
active jobs before either reversal, and verify the restored ACL/mask or group.

### 2.3 Do the unit and publish code give new outputs other-read?

The code supports other-read for newly produced outputs:

- The main unit sets `UMask=0002` and `Group=media`
  (`systemd/mediaflow.service:10-12,20-23`). The publish folder is created under
  the setgid `mediaflow:media 2775` work tree (`tools/media_init.py:26,73-88`)
  with `folder.mkdir()` and no restrictive mode
  (`src/mediaflow/engine.py:2161-2187`). Its normal resulting
  mode is therefore `2775`, with other read/traverse. Rename into movies does
  not rewrite that mode (`src/mediaflow/engine.py:2196-2197`;
  `src/mediaflow/safety.py:231-275`).
- ffmpeg is started through `subprocess.Popen` without a umask override
  (`src/mediaflow/supervision.py:633-650`; call at
  `src/mediaflow/ffmpeg.py:967-977`), so it inherits the unit's `0002`. For an
  ordinary output created with mode `0666`, the result is `0664` (other-read).
- Hidden markers/manifests use `atomic_write_json`; its underlying
  `atomic_write_bytes` requests mode `0664`, which remains `0664` under this
  umask (`src/mediaflow/safety.py:60-84`). Text sidecars use
  `shutil.copyfile` (`src/mediaflow/engine.py:2219-2228`), whose newly created
  destination is normally `0666` before umask, yielding `0664`.
- No publish-path chmod was found that removes other-read. The final rename
  preserves the staged owner/group/mode; it does not inherit a new group from
  movies (`src/mediaflow/engine.py:2150-2197`).

This is a code/unit analysis, not an on-box mode measurement. Actual ffmpeg
output and marker/sidecar modes must still be checked with read-only `stat`
after the sacrificial publish. Existing nested outputs are not normalized:
`2755` folders and the loose `0644` file already have other-read, while the
`root:jellyfin` folder needs its mode checked before claiming Jellyfin access.

### 2.4 `fs.protected_hardlinks=1`: no hard-link path was found

No `os.link`, `os.linkat`, or `linkat()` call was found in `src/` for publish,
retire or restore:

- Publish moves the verified output into the staged folder with `os.rename`,
  then publishes that folder with one no-replace rename; it explicitly says no
  output hard link or byte copy is used (`src/mediaflow/engine.py:2150-2197`;
  `src/mediaflow/safety.py:231-275`). Only text sidecars are copied or
  converted (`src/mediaflow/engine.py:2219-2240`).
- Retire moves the original and remaining sidecars with `FileSafety.rename`
  (`src/mediaflow/engine.py:2299-2324`; `src/mediaflow/safety.py:203-229`).
- Restore renames the published folder into trash and the original's children
  back into inbox (`src/mediaflow/engine.py:3146-3205`).

Therefore protected-hardlinks policy does not block these operations: no path
tries to hard-link a root-owned, agent-owned, or other non-mediaflow-owned
file. It also does not change the directory-write requirements for rename.
The loose root-owned `0644` file is readable and is renamed through directory
permissions, not linked. The sidecar copies create new mediaflow-owned files
rather than linking the originals. This is a static code conclusion, not a
claim about third-party tools or unreviewed future helpers.

### 2.5 Read-only checks still required

- Current metadata drift, the `root:jellyfin` folder's actual mode, and every
  existing movie/sidecar's effective readability by the intended Jellyfin user.
- `id jellyfin`, `id mediaflow`, `id john`, and `getent group agentwork`:
  supplementary membership lists do not establish every user's primary group.
- Current ACL entries and mask if route A is chosen; `apt-cache policy acl`
  output and the simulated package transaction before any ACL installation.
- Matching `st_dev` for movies and every required pipeline path after creation
  (`src/mediaflow/safety.py:292-306`; `src/mediaflow/doctor.py:971-977`), plus
  mount options and symlink components.
- Current free space in bytes and the actual source/sidecar envelope. `333G`
  free does not prove HW-044's near-threshold behavior
  (`docs/hardware_checks.toml:736-751`).
- Effective mediaflow write access to movies and John's separately approved
  hand-off access to both preset folders, tested without creating a probe file.
- Post-publish `stat` on the actual folder, video, marker and sidecars, then
  Jellyfin readability and Direct Play. Code-derived other-read is not a
  substitute for this evidence.

## 3. Pre-activation media initialization through `tools/media_init.py`

### 3.1 Gates and limitations verified from the helper

`tools/media_init.py` has these gates:

- It first executes `Path(root).resolve()`, then refuses the **resolved** root
  exactly `/srv/media` without `MEDIAFLOW_MEDIA_INIT_APPROVED=1`, even without
  `--apply` (`tools/media_init.py:42-53`).
- After that resolution it refuses symlinks still visible in existing
  components before the UID/GID check (`tools/media_init.py:29-39,51-63`).
  **Limit:** a symlink in the supplied `/srv/media` path or its ancestors can
  be dereferenced before both checks, making the original link invisible and
  potentially bypassing the exact production-root comparison. An external
  physical-path review is therefore mandatory; the helper alone does not prove
  the supplied path is symlink-free.
- `--apply` fails closed unless numeric `MEDIAFLOW_MEDIA_INIT_UID` and
  `MEDIAFLOW_MEDIA_INIT_GID` are both supplied (`tools/media_init.py:65-71,97-106`).
- Each intended path must be absent or already a directory; a non-directory is
  an error. Creation is non-recursive per entry, then mode `02775` and the
  explicit UID/GID are applied (`tools/media_init.py:73-88`). Existing dirs are
  skipped without normalization.

Its fixed `REQUIRED` list creates `_pipeline`, `inbox`, `convert`,
`convert/movies`, `work`, `review`, `failed`, and `trash`; its fixed `PRESETS`
list creates **all five** normal preset folders (`tools/media_init.py:11-25,
55-59`). Two consequences must not be hidden:

1. `/srv/media/movies` is **not** in the helper's list, but daemon startup
   requires it (`src/mediaflow/engine.py:257-267`). John now reports that it
   already exists as `john:agentwork 2775`, so the former separate creation
   step is removed: verify it instead. Recommended route C changes only its
   group to `media`; route A instead preserves that metadata and adds the ACL.
2. The helper has no remux-only selection option. To reach the two-folder gate,
   the proposed scope must subsequently disable the three encode presets and
   remove only their three verified-empty folders. Until then, the exact
   two-folder condition does not exist.

### 3.2 Proposed dry-run and apply forms

Replace `<mediaflow-uid>` and `<media-gid>` only with numeric values John has
independently confirmed. No output is accepted as authorization.

```sh
# NOT AUTHORIZED: identify numeric IDs; do not guess them.
id -u mediaflow
getent group media

# NOT AUTHORIZED: external supplied-root/ancestor review required because the
# helper resolves first. Any symlink component or unexpected physical target
# is a stop; do not proceed on the helper's approval/symlink gates alone.
namei -l /srv/media
readlink -f /srv/media

# NOT AUTHORIZED: helper dry-run. The production-root approval variable is
# nevertheless mandatory; without --apply the helper prints intended paths.
sudo env MEDIAFLOW_MEDIA_INIT_APPROVED=1 \
  MEDIAFLOW_MEDIA_INIT_UID=<mediaflow-uid> \
  MEDIAFLOW_MEDIA_INIT_GID=<media-gid> \
  /opt/mediaflow/venv/bin/python /opt/mediaflow/tools/media_init.py \
  --root /srv/media

# NOT AUTHORIZED: movies already exists; do NOT create or chmod it here.
# Under recommended route C, section 2's non-recursive `chgrp media` is the
# only movies metadata change; under route A only the ACL is added instead.

# NOT AUTHORIZED: apply the reviewed helper plan.
sudo env MEDIAFLOW_MEDIA_INIT_APPROVED=1 \
  MEDIAFLOW_MEDIA_INIT_UID=<mediaflow-uid> \
  MEDIAFLOW_MEDIA_INIT_GID=<media-gid> \
  /opt/mediaflow/venv/bin/python /opt/mediaflow/tools/media_init.py \
  --root /srv/media --apply
```

After the helper, manually set `enabled = false` under `[meta]` in exactly
`/etc/mediaflow/presets.d/1080p-balanced-mp4.toml`,
`1080p-small-mp4.toml`, and `720p-small-mp4.toml`. All three ship enabled and
with `video.action = "encode"` (`presets/1080p-balanced-mp4.toml:6-14`;
`presets/1080p-small-mp4.toml:6-14`; `presets/720p-small-mp4.toml:6-14`).
Each edit is **NOT AUTHORIZED** and must be individually reviewed. Then:

```sh
# NOT AUTHORIZED: verify the three encode folders are empty before any rmdir.
find /srv/media/_pipeline/convert/movies/1080p-balanced-mp4 -mindepth 1 -maxdepth 1 -print
find /srv/media/_pipeline/convert/movies/1080p-small-mp4 -mindepth 1 -maxdepth 1 -print
find /srv/media/_pipeline/convert/movies/720p-small-mp4 -mindepth 1 -maxdepth 1 -print

# NOT AUTHORIZED: only if every preceding find printed nothing and all three
# presets are disabled. rmdir fails rather than removing unexpected content.
sudo rmdir /srv/media/_pipeline/convert/movies/1080p-balanced-mp4
sudo rmdir /srv/media/_pipeline/convert/movies/1080p-small-mp4
sudo rmdir /srv/media/_pipeline/convert/movies/720p-small-mp4

# NOT AUTHORIZED: verify the final trigger set contains exactly these two dirs.
find /srv/media/_pipeline/convert/movies -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort
# Expected only: keep-remux-mp4 and keep-remux-mkv.

# NOT AUTHORIZED: verify every required path, including every pre-existing one.
# Under recommended route C the expected values are:
# root john:jellyfin 755; movies john:media 2775; music john:agentwork 2775;
# tv john:john 775; new pipeline and managed children mediaflow:media 2775.
# Under route A, movies remains john:agentwork 2775 and instead has the ACL.
# Under route B, movies remains john:agentwork 2775 and either the account or
# unit group alternative is effective at the next approved start. Any other
# value is a stop.
stat -c '%U:%G %a %A %n' /srv/media /srv/media/movies \
  /srv/media/music /srv/media/tv \
  /srv/media/_pipeline /srv/media/_pipeline/inbox \
  /srv/media/_pipeline/convert /srv/media/_pipeline/convert/movies \
  /srv/media/_pipeline/work /srv/media/_pipeline/review \
  /srv/media/_pipeline/failed /srv/media/_pipeline/trash \
  /srv/media/_pipeline/convert/movies/keep-remux-mp4 \
  /srv/media/_pipeline/convert/movies/keep-remux-mkv
# ROUTE A ONLY: show user:mediaflow:rwx in the movies ACL, with an effective
# mask that does not remove that access. Route C skips this command because
# getfacl is absent and needs no ACL; it instead verifies movies group media.
# All routes: staged outputs originate under work/ and remain group media.
getfacl -p /srv/media/movies
# Account-membership and chgrp routes use the following test. For route B's
# unit-only alternative, instead run the transient in-unit check in section 2.2;
# this sudo form cannot reproduce SupplementaryGroups=.
sudo -u mediaflow -g media test -w /srv/media/movies
# NOT AUTHORIZED: record decimal and hex device IDs for movies and every
# required pipeline path. All must match; the ext4 report alone is insufficient.
stat -c '%d %D %n' /srv/media/movies \
  /srv/media/_pipeline /srv/media/_pipeline/inbox \
  /srv/media/_pipeline/convert /srv/media/_pipeline/convert/movies \
  /srv/media/_pipeline/work /srv/media/_pipeline/review \
  /srv/media/_pipeline/failed /srv/media/_pipeline/trash \
  /srv/media/_pipeline/convert/movies/keep-remux-mp4 \
  /srv/media/_pipeline/convert/movies/keep-remux-mkv
# NOT AUTHORIZED: after John's separately approved direct-write grant,
# verify his effective access to BOTH trigger folders without writing a probe.
# No route supplies John's pipeline access by itself; failure here is a stop.
sudo -u john test -w /srv/media/_pipeline/convert/movies/keep-remux-mp4
sudo -u john test -w /srv/media/_pipeline/convert/movies/keep-remux-mkv
# The helper skips existing dirs without normalization, so any different
# owner/mode is a stop-and-review, not a silent chmod.
#
# Inventory the ENTIRE pipeline, not just convert/movies. For the fresh gate,
# only the approved directory skeleton may be present: no files, sources,
# trash payloads or work/review/failed children. Startup recovery deletes
# unknown non-symlink child directories in work/ even in dry-run
# (src/mediaflow/engine.py:2855-2865), so never "let recovery clean" an
# unreviewed pre-existing tree.
find /srv/media/_pipeline -xdev -printf '%y %U:%G %m %P\n' | sort
# Record the existing library too; movies/ content is preserved, not scanned
# as a preset trigger. Any unexpected library change later is a stop.
find /srv/media/movies -xdev -maxdepth 2 -printf '%y %U:%G %m %P\n' | sort
```

The disabled-preset edits also prevent doctor from demanding those missing
folders: doctor checks folder existence only for presets it loaded as enabled
(`src/mediaflow/doctor.py:1086-1107`). The two remux presets ship enabled with
`video.action = "remux"` and no encoder backend (`presets/keep-remux-mp4.toml:6-19`;
`presets/keep-remux-mkv.toml:7-20`).

## 4. Proposed REMUX-ONLY FIRST-FILE GATE

### 4.1 Waiver, not a spec reinterpretation

The ordinary rules do not contain a real-library remux exception:
`docs/QUESTIONS.md` says not to disable dry-run until its list is clear
(`docs/QUESTIONS.md:3-11`), the runbook says every unchecked item must be
tested and ticked (`docs/RUNBOOK.md:32-45`), and gradual enablement waits for
every required registry item (`docs/FIRST_RUN.md:120-125`). The scratch-kit
permission for one disposable encode is a different, scratch-only exception
(`docs/FIRST_RUN.md:82-88`).

John must therefore approve this as a **scoped, recorded waiver of the normal
all-hardware-items rule**. It does not mark any registry item verified, alter
SAF-1..14, weaken verification, or authorize an encode. “Deferred” means the
item returns before encode activation; it does not mean verified. “Not
applicable” applies only to the tightly restricted remux scope stated here.

| Field | Proposed value |
|---|---|
| Scope | First one or two sacrificial files only; no batch and no irreplaceable media |
| Presets | `keep-remux-mp4`, `keep-remux-mkv` only |
| Encode presets | `1080p-balanced-mp4`, `1080p-small-mp4`, `720p-small-mp4` disabled, folders absent; experimental x265 remains disabled/outside normal folders |
| Input restriction | Short, disposable, SDR 8-bit HEVC with a year-bearing movie filename; MP4 test has multiple audio tracks and a text sidecar. HDR, 10-bit, interlaced, multi-video, multi-disc, unclear identity and unsupported inputs stop for separate review |
| Jobs | No jobs before the dry-run review; at the live flip only the reviewed remux PLANNED job(s), no encode job and no later-state job; one job at a time |
| Required evidence | Every **Required** row below, with revision/timestamp/output in John's evidence bundle |
| Expiry | Immediately after the second accepted sacrificial file, any scope violation, any failure requiring an encode, or any unapproved config/preset change |
| Return to normal rule | Before any encode preset or real non-sacrificial library title is enabled |
| John decision / date / evidence reference | **BLANK — no waiver approved** |

### 4.2 All 44 registry items

Every row was checked against `docs/hardware_checks.toml`, the corresponding
line in `docs/QUESTIONS.md`, and the code path named in the reason. All 44 are
currently `status = "unverified"`; a classification here is a proposed gate
role, not a status update.

The complete source crosswalk is:

- HW-001..005 ↔ `docs/QUESTIONS.md:17-21` ↔ SPEC §5.5.
- HW-006..009 ↔ `docs/QUESTIONS.md:25-28` ↔ SPEC §7/SAF-9.
- HW-010 ↔ `docs/QUESTIONS.md:29` ↔ SPEC §5.5/SAF-9.
- HW-011..012 ↔ `docs/QUESTIONS.md:30-31` ↔ SPEC §7/SAF-9.
- HW-013 ↔ `docs/QUESTIONS.md:32` ↔ SPEC §5.5/SAF-9.
- HW-014..016 ↔ `docs/QUESTIONS.md:36-38` ↔ SPEC §12.
- HW-017 ↔ `docs/QUESTIONS.md:39` ↔ SPEC §8.
- HW-018 ↔ `docs/QUESTIONS.md:43` ↔ SPEC §5.4.
- HW-019..020 ↔ `docs/QUESTIONS.md:44-45` ↔ SPEC §5.4/SAF-14.
- HW-021 ↔ `docs/QUESTIONS.md:46` ↔ SPEC §5.4/SAF-14 (registry procedure also §12).
- HW-022 ↔ `docs/QUESTIONS.md:47` ↔ SPEC §5.4.
- HW-023 ↔ `docs/QUESTIONS.md:48` ↔ SPEC §5.4 and the §5.1 experimental window.
- HW-024..025 ↔ `docs/QUESTIONS.md:52-53` ↔ SPEC §7/SAF-2.
- HW-026 ↔ `docs/QUESTIONS.md:54` ↔ SPEC §5.5/SAF-2.
- HW-027..029 ↔ `docs/QUESTIONS.md:55-57` ↔ SPEC §7/SAF-2.
- HW-030 ↔ `docs/QUESTIONS.md:61` ↔ SPEC §7/SAF-8; HW-031 ↔ `docs/QUESTIONS.md:62` ↔ §7/SAF-9.
- HW-032 ↔ `docs/QUESTIONS.md:63` ↔ SPEC §8; HW-033 ↔ `docs/QUESTIONS.md:64` ↔ §9.1/SAF-10.
- HW-034 ↔ `docs/QUESTIONS.md:68` ↔ SPEC §5.5/SUP-3.
- HW-035..036 ↔ `docs/QUESTIONS.md:69-70` ↔ SPEC §5.5/SUP-1.
- HW-037 ↔ `docs/QUESTIONS.md:71` ↔ SPEC §5.5/SUP-3 (registry procedure also §10).
- HW-038 ↔ `docs/QUESTIONS.md:75` ↔ SPEC §3.1/COMPAT-1.
- HW-039..040 ↔ `docs/QUESTIONS.md:76-77` ↔ SPEC §10.1/CONFIG-1.
- HW-041 ↔ `docs/QUESTIONS.md:78` ↔ SPEC §3.1/STATE-1.
- HW-042 ↔ `docs/QUESTIONS.md:79` ↔ SPEC §7/SAF-3.
- HW-043 ↔ `docs/QUESTIONS.md:80` ↔ SPEC §10.1/CONFIG-1.
- HW-044 ↔ `docs/QUESTIONS.md:81` ↔ SPEC §7/SAF-8.

| Item | Remux-gate role | Reason and citation |
|---|---|---|
| HW-001 | Deferred | Real QSV HEVC/rate control is encode-only (`docs/hardware_checks.toml:5-20`). Backend selection occurs only in the planner's `action == "encode"` branch; remux copies codec/geometry (`src/mediaflow/plan.py:2181-2189,2232-2249`). |
| HW-002 | Deferred | Real VAAPI fallback/rate control is likewise encode-only (`docs/hardware_checks.toml:22-37`; `src/mediaflow/plan.py:1948-2018,2232-2240`). |
| HW-003 | Deferred under restricted input | Its hardware 10-bit encode claim is not used (`docs/hardware_checks.toml:39-54`). This waiver excludes 10-bit/HDR first files; if John expands scope to a 10-bit MKV remux, the item's remux portion becomes required first. Generic remux pixel-format verification remains active (`src/mediaflow/verify.py:1224-1232,1562-1585`). |
| HW-004 | Deferred | ffmpeg debug detection of the engaged encoder rate-control mode concerns an actual encode (`docs/hardware_checks.toml:56-71`); remux emits `-c:v copy` (`src/mediaflow/ffmpeg.py:366-377`). |
| HW-005 | Deferred | Software-decode + hardware-upload is explicitly an encode-preset path (`docs/hardware_checks.toml:73-88`); no video encoder is selected for remux (`src/mediaflow/plan.py:2245-2249`). |
| HW-006 | Deferred | Informational I/O-scheduler check asks for a real encode (`docs/hardware_checks.toml:90-105`). Record remux I/O behavior if useful, but do not claim this encode item verified. Unit setting: `systemd/mediaflow.service:27-31`. |
| HW-007 | Deferred | The stated peak-RSS targets are software decode + HEVC encode and x265 slow (`docs/hardware_checks.toml:107-122`). Bounded **verifier** memory is separately required as HW-036. |
| HW-008 | Deferred | CPU-quota/temperature procedure is explicitly a real encode (`docs/hardware_checks.toml:124-139`). The quota still constrains the unit (`systemd/mediaflow.service:27-31`), but this does not verify the encode case. |
| HW-009 | Deferred | DeviceAllow/QSV/VAAPI plus real-encode acceptance is not exercised by video copy (`docs/hardware_checks.toml:141-156`). The recommended token-free first job also avoids TMDb; `RestrictAddressFamilies` remains in force (`systemd/mediaflow.service:46-53`). |
| HW-010 | Deferred | Its distinguishing test is SIGSTOP/SIGCONT of a real QSV/VAAPI encoder with an open GPU context (`docs/hardware_checks.toml:158-173`). No such context is used by video copy. Shared pause behavior is covered only in scoped form by HW-011/012/034; this item is not claimed. |
| HW-011 | **Required, scoped** | Thermal pause/resume and the 60-second threshold protect the shared operation/verification monitors, not just an encoder (`docs/hardware_checks.toml:175-190`; `src/mediaflow/engine.py:1514-1553,1675-1709`). Exercise with a disposable remux and record all events; full encode soak remains deferred. |
| HW-012 | **Required, scoped** | AC-loss/replug applies to the common start and active-operation guards (`docs/hardware_checks.toml:192-207`; `src/mediaflow/guards.py:1372-1375`; `src/mediaflow/engine.py:1697-1709`). Verify pause/resume and output verification on the sacrificial remux. |
| HW-013 | **Required, scoped** | Record the actual fan/PROCHOT profile with HW-011; mediaflow must not change it (`docs/hardware_checks.toml:209-224`). This establishes the remux-test context, **not** adequacy for a later encode. |
| HW-014 | Deferred | This is specifically the destructive pulled-plug **encode** drill (`docs/hardware_checks.toml:226-241`). It is not silently replaced by controlled stops; John accepts that power-loss evidence remains outstanding under the waiver. HW-034 and HW-042 provide different, non-equivalent evidence. |
| HW-015 | **Required, remux half only** | Registry explicitly requires phone/iPhone Direct Play of an HEVC remux including `hvc1`; the encoded-MP4 half stays deferred (`docs/hardware_checks.toml:243-258`). Command and verifier enforce `hvc1` (`src/mediaflow/ffmpeg.py:426-429`; `src/mediaflow/verify.py:1553-1560`). Also test the actual MKV output if used; no extra registry pass is inferred. |
| HW-016 | **Required** | Jellyfin must show one movie and ignore the hidden marker (`docs/hardware_checks.toml:260-275`). Publisher writes `.mediaflow-<job-id>` last before the no-replace rename (`src/mediaflow/engine.py:2161-2197`). |
| HW-017 | Not applicable while disabled | Optional `[tmdbid-N]` remains off (`docs/hardware_checks.toml:277-292`; `config/config.toml.example:28`). Enabling it requires this item before use. |
| HW-018 | Deferred | Animation/live-action/grain calibration measures production **encoding** (`docs/hardware_checks.toml:294-309`; `src/mediaflow/calibrate.py:706-708` identifies remux as not applicable). |
| HW-019 | Deferred | Calibrate-vs-plan backend agreement concerns an encode backend (`docs/hardware_checks.toml:311-326`); remux has no encode-backend speed row (`src/mediaflow/engine.py:3405-3424`). |
| HW-020 | Deferred | VMAF/SSIM calibration scoring is encode-trial evidence (`docs/hardware_checks.toml:328-343`). No calibration trial is part of this waiver. |
| HW-021 | Deferred | Speed-table seed rediscovery follows calibration/encode (`docs/hardware_checks.toml:345-360`). Remux uses an explicit `copy-estimate` (`src/mediaflow/plan.py:2327-2351`). |
| HW-022 | Deferred | Compare-estimate-to-real-encode-time is not a remux acceptance metric (`docs/hardware_checks.toml:362-377`). |
| HW-023 | Not applicable while disabled | Experimental x265 stays disabled and has no normal convert folder (`docs/hardware_checks.toml:379-394`; `docs/RUNBOOK.md:97-101`). Any enablement reactivates the full rule. |
| HW-024 | Deferred, with generic remux check retained | The registry item targets QSV/VAAPI **encode** colour propagation (`docs/hardware_checks.toml:396-411`). Remux does not add encoder colour options (`src/mediaflow/ffmpeg.py:430-435,494-512`), but SAF-2 still verifies every stated source colour property (`src/mediaflow/verify.py:1597-1619`). |
| HW-025 | Deferred | Complete `colr` box inspection is specifically for hardware-encoded MP4 (`docs/hardware_checks.toml:413-428`); no hardware encoder produces this remux. |
| HW-026 | Deferred | Planner/estimate/backend agreement and canonical target-height speed key are encode concerns (`docs/hardware_checks.toml:430-445`); remux has neither that backend key nor scaling (`src/mediaflow/engine.py:3405-3424`; `src/mediaflow/plan.py:2276-2282`). |
| HW-027 | Deferred | The empirical `min_bpp` calibration applies when the verifier computes the metric for `action == "encode"` (`docs/hardware_checks.toml:447-462`; `src/mediaflow/verify.py:1677-1742`). It is not silently evaluated as an encode metric for remux. |
| HW-028 | Not applicable to remux verification | The presented-frame-count basis feeds the BPP metric (`docs/hardware_checks.toml:464-479`), which the verifier computes only for encode (`src/mediaflow/verify.py:1677-1697`). Packet count/presentation-tail checks still run independently and are covered by HW-035. |
| HW-029 | **Required for MP4** | The MP4 muxer's default-track behavior applies to remux as well as encode (`docs/hardware_checks.toml:481-496`). The planner puts the selected default audio first and marks it default (`src/mediaflow/plan.py:1127-1149`); ffmpeg writes dispositions and verification checks the planned audio contract (`src/mediaflow/ffmpeg.py:558-580`; `src/mediaflow/verify.py:1642-1646`). Use a multi-track source and inspect the published file. |
| HW-030 | **Required** | All pipeline paths and `movies/` must share one `st_dev` (`docs/hardware_checks.toml:498-513`). Both daemon startup and doctor enforce/check this (`src/mediaflow/engine.py:294-299`; `src/mediaflow/doctor.py:971-977`; `src/mediaflow/safety.py:292-306`). |
| HW-031 | **Required — added beyond candidate list** | Jellyfin-transcoding detection is a common start gate for remux too (`docs/hardware_checks.toml:515-530`; `src/mediaflow/guards.py:939-997,1341-1370`). A dry-run job stops at PLANNED and cannot exercise that gate (`src/mediaflow/engine.py:849-859,897-908`), so obtain evidence in an explicitly approved isolated scratch remux with `dry_run=false` and a real Jellyfin transcode **before** the real-library flip; confirm it queues, then stop the transcode before continuing. |
| HW-032 | Not applicable in token-free scope | TMDb is optional (`docs/hardware_checks.toml:532-547`). Keep the placeholder and parse-only naming; doctor does not contact TMDb (`src/mediaflow/doctor.py:1119-1127`). If a token is enabled, this item becomes required before the first job. |
| HW-033 | Not applicable in notification-free scope | Optional notification delivery/cooldown is not exercised when no notify URL exists (`docs/hardware_checks.toml:549-564`; `src/mediaflow/doctor.py:1128-1133`). Enabling it makes this item required before the first job. |
| HW-034 | **Required, remux + verification phases** | Controlled SIGTERM is supervised for both the ffmpeg operation and verification (`docs/hardware_checks.toml:566-581`; `src/mediaflow/engine.py:1634-1928`). A remux still travels through the `ENCODING` branch and the same production encoder wrapper (`src/mediaflow/engine.py:709-717,896-960,1115-1143`). Stop during each phase on disposable input; confirm child reaping, original preservation, no partial publish, and the documented recovery. |
| HW-035 | **Required — added beyond candidate list** | Reordered/VFR packet presentation is checked for every output, not just encode (`docs/hardware_checks.toml:583-598`; `src/mediaflow/verify.py:1490-1526`). Production aggregation uses maximum `pts + duration` rather than final file-order packet (`src/mediaflow/verify.py:457-482`). Use a suitable VFR/reordered disposable source. |
| HW-036 | **Required — added beyond candidate list** | The bounded-memory packet scan runs for remux output too (`docs/hardware_checks.toml:600-615`; `src/mediaflow/verify.py:1490-1504`). Production does not retain packet records except in the explicit compatibility wrapper (`src/mediaflow/verify.py:428-533,536-562`). Measure peak RSS against the unit limit. |
| HW-037 | Deferred; bootstrap remains a blocker | Interrupted/deferred **capability probes** are not needed by remux planning (`docs/hardware_checks.toml:617-632`). Do not use this to wave away `capability-unknown`: doctor does not persist a new file (`src/mediaflow/doctor.py:916-925`), so the separate bootstrap resolution in section 1 remains mandatory. |
| HW-038 | Not applicable to a new current-schema DB; conditional for a pre-existing one | Migration applies to an **older** real `state.db` (`docs/hardware_checks.toml:634-649`). The 2026-11-26 observation had no DB, but drift must be checked **before CHECKPOINT 2 starts the daemon**. A pre-existing DB then is a stop for schema/upgrade review; a DB newly created by the approved current-revision CHECKPOINT 2 startup is expected and is not itself a migration blocker. Confirm its schema/integrity read-only; doctor never migrates/creates one (`src/mediaflow/doctor.py:1008-1057`). |
| HW-039 | Deferred | Live/restart-required reload during a running encode is not part of a controlled first remux (`docs/hardware_checks.toml:651-666`). The only approved config change is the dry-run flip **before** the job; do not edit config mid-job. |
| HW-040 | Deferred | Secret rotation/reload is not needed with placeholder optional integrations (`docs/hardware_checks.toml:668-683`). Redaction checks at CHECKPOINT 2 do not mark rotation verified. Real tokens/rotation bring this item back. |
| HW-041 | **Required — added beyond candidate list** | Restore is the first-file reversal path (`docs/hardware_checks.toml:685-700`). Restore checks DONE state, original/manifest and published hash, moves the published folder to trash and original to inbox, then records RESTORED (`src/mediaflow/engine.py:3124-3206`). Re-drop the same sacrificial entry and confirm a fresh job ID with retained history. |
| HW-042 | **Required** | Staged publish is identical in safety scope for remux (`docs/hardware_checks.toml:702-717`): output moves into `work/<job>/pub`, marker is written last, and one no-replace rename exposes the folder (`src/mediaflow/engine.py:2150-2203`; `src/mediaflow/safety.py:231-275`). Interrupt a disposable attempt before the rename and confirm no partial library folder. |
| HW-043 | Deferred | Thermal-input reload during a running encode is deliberately excluded; no mid-job config edits (`docs/hardware_checks.toml:719-734`). It returns before encode/live-reload acceptance. |
| HW-044 | **Required — added beyond candidate list** | Publish's sidecar reserve applies to remux and is part of SAF-8 (`docs/hardware_checks.toml:736-751`). `_space_gate` adds staged sidecar bytes while output is moved, not copied (`src/mediaflow/engine.py:3365-3394,2205-2240`; `src/mediaflow/guards.py:438-499`). Complete the near-threshold large-sidecar drill with disposable data before real-library enablement; do not use a small ordinary remux as proof. |

### 4.3 Reconciliation with the existing manual draft

The existing manual draft's C.5 row requires CHECKPOINT 3 approval, media-root
contents/free-space/one-filesystem evidence, HW-001..005, HW-014, HW-015 and
HW-018..030, and says `dry_run=false` waits for QUESTIONS to clear
(`docs/MANUAL_INSTALL_DRAFT.md`, C.4/C.5). Its F.3 text separately describes a
first real **encode** under HW-001..005/014/015/024/042. Those are the normal
rules, not a remux waiver.

This proposal reconciles them as follows:

- The manual draft's CHECKPOINT 3 approval, media-root review and HW-030 are
  retained. The old `john:jellyfin 0755` access problem is now analyzed in
  section 2 instead of left out of scope.
- HW-001..005, HW-014, HW-017..028 and HW-032/033 are explicitly deferred or
  conditionally not applicable above; none is marked verified. John must accept
  each such deferral as part of the waiver. HW-015/016/029/030 are required in
  their remux-relevant scope.
- The matrix adds shared-path requirements that C.5's abbreviated list did not
  name: HW-011/012/013, HW-031, HW-034/035/036, HW-041/042/044. HW-006..010
  remain activation/encode evidence rather than being silently claimed.
- The normal all-unchecked/all-required rule is waived **only** for the recorded
  first one or two sacrificial remux files. It returns in full for every encode
  preset and for ordinary real-library operation. Any conflict is resolved in
  favor of stopping, not in favor of the weaker gate.

## 5. Why the two-folder layout cannot start a video encode

This proof assumes no jobs before the dry-run review, the three encode presets
disabled, exactly the two remux directories present, and only the reviewed
remux PLANNED job(s) at the live flip. Folder removal alone is not presented as
a sufficient control.

1. **Discovery is only by existing child of `convert/movies/`.** `scan()` walks
   that directory's immediate children, skips non-directories/symlinks, resolves
   each child name as a preset, and skips unknown or disabled presets before it
   looks for source entries (`src/mediaflow/engine.py:615-653`). It does not
   iterate all enabled preset definitions and synthesize jobs for them.
2. **An absent encode folder yields no source entry.** If an operator recreates
   `1080p-balanced-mp4/` and drops a file there, the disabled-preset test still
   skips it. A file directly under `convert/movies/` is not a preset directory
   and is skipped. An unknown folder likewise resolves to no preset and is
   skipped (`src/mediaflow/engine.py:620-631`). Doctor reports an unknown
   directory rather than treating it as authorization
   (`src/mediaflow/doctor.py:1101-1107`).
3. **Both remaining presets produce remux plans.** Their TOML says
   `action = "remux"`, `backend_order = []`, and `allow_software = false`
   (`presets/keep-remux-mp4.toml:10-22`; `presets/keep-remux-mkv.toml:11-23`).
   The planner selects an encoder only in its encode branch; the remux branch
   copies source codec, geometry and bit depth (`src/mediaflow/plan.py:2181-2189,
   2232-2249`). ffmpeg receives `-c:v copy`; QSV/VAAPI/x265 arguments occur only
   in encode branches (`src/mediaflow/ffmpeg.py:296-335,366-435`). MP4 accepts
   only copied H.264/HEVC video (`src/mediaflow/ffmpeg.py:319-326`).
4. **No old encode job may be smuggled through.** For a removed/disabled preset,
   `_step_plan()` holds `preset-unavailable`; its comment explicitly says jobs
   already past PLANNING continue under their recorded plan
   (`src/mediaflow/engine.py:788-793`). Therefore an existing later-state encode
   job would invalidate the proof. The queue/database must contain no jobs
   before the dry-run review; at the flip it may contain only the reviewed
   remux PLANNED job(s), never an old encode or later-state job.
5. **“Remux” is video-copy, not necessarily all-stream copy.** MP4 may transcode
   audio and convert subtitles; audio selection records `copy` versus
   `transcode` (`src/mediaflow/plan.py:1006-1056`). This does not create a video
   encode, but John must review the audio/subtitle actions before accepting the
   plan. MKV copies selected streams and attachments according to its preset
   (`presets/keep-remux-mkv.toml:25-39`; `src/mediaflow/ffmpeg.py:342-365,437-465`).

This proves that normal pipeline discovery cannot create an encode job under
the stated conditions. It is not a claim that separately invoked commands are
technically incapable of encoding: `doctor --capabilities` and `calibrate` have
their own probe/trial paths and are outside this waiver and unapproved
(`src/mediaflow/doctor.py:412-434`; `src/mediaflow/calibrate.py:699-714`).

### `dry_run = false` is global

`Engine` holds one `self.dry_run` for the configured engine, not one value per
preset (`src/mediaflow/engine.py:183-216`). Scanning stamps new jobs from that
global value, planning stores it, and a flip re-plans PLANNED jobs once
(`src/mediaflow/engine.py:644-648,819-858`). The daemon applies a live config
change and logs the dry-run change (`src/mediaflow/daemon.py:220-266`).

Consequences:

- the flip is **not technically restricted** to remux presets; the disabled
  presets, absent folders, controlled queue with only reviewed remux PLANNED
  job(s), and human checkpoint provide the scope;
- any already-PLANNED job is re-planned under live mode, and work already past
  PLANNING is not retroactively made safe (`docs/SPEC.md:283-286`);
- re-enabling an encode preset or creating its folder requires a new approval
  and the full hardware rule. Nothing in this waiver permits that change;
- after the one/two-file scope, restore `dry_run = true` and verify the logged
  flip before any further review. Do not leave global live processing running.

## 6. First-file safeguards and proposed sequence

### 6.1 Preserve the original and control retention

After successful verification and publication, the original is **not deleted**:
the `PUBLISHED` step moves it into `_pipeline/trash/<date>/<job-id>/`, writes
`manifest.json`, and then advances to RETIRED (`src/mediaflow/engine.py:2260-2357`).
The spec guarantees originals only move to trash with no early automatic purge
(`docs/SPEC.md:210-219`). Default trash retention is 14 days
(`config/config.toml.example:19-23`), but the daily maintenance timer performs
that purge (`src/mediaflow/cli.py:533-559`; `src/mediaflow/engine.py:3208-3229`).
Keep `mediaflow-trash.timer` disabled throughout this first-file gate so the
sacrificial original and manifests remain available for review. Failed/rejected
items have separate preservation/retention paths; do not clean them manually
(`src/mediaflow/engine.py:2423-2462,3231-3258`).

Use a **short, legally disposable sacrificial file** with a duplicate elsewhere
outside mediaflow's roots, not the only copy of a real title. Recommended
content is SDR 8-bit HEVC, with multiple audio tracks (including a non-first
intended default), a text sidecar, and a year-bearing movie name. A second
short disposable file should include reordered/VFR timestamps for HW-035 and be
large/packet-dense enough for a meaningful HW-036 measurement. The HW-044
near-threshold drill uses separate disposable data, not real library content.
The thermal sustain, AC-loss and interruption drills may also require longer
disposable scratch workloads than the first real file; a short first file is
not evidence that a 60-second or mid-operation test completed.

### 6.2 Review the complete plan with `dry_run = true` first

Place the sacrificial entry in exactly one remux folder while dry-run is on.
Let it reach PLANNED and review the saved job plan through the CLI.
`preview_plan()` returns an existing saved plan or builds one without moving,
encoding or publishing (`src/mediaflow/engine.py:2918-2950`); the CLI opens an
observational snapshot (`src/mediaflow/cli.py:241-263`). For an independently
rebuilt preview, point the same command at the outside-mediaflow duplicate with
an explicit `--preset`; do not use `--refresh` for this read-only review because
the refresh route can rewrite the job plan/snapshot
(`src/mediaflow/cli.py:250-255`; `src/mediaflow/engine.py:2976-3000`).

```sh
# NOT AUTHORIZED: preview only; substitute the reviewed preset and exact path.
sudo -u mediaflow -g media /opt/mediaflow/venv/bin/mediaflow \
  --config /etc/mediaflow/config.toml plan \
  /srv/media/_pipeline/convert/movies/keep-remux-mp4/<sacrificial-entry> \
  --preset keep-remux-mp4 --json

# NOT AUTHORIZED: observational status/queue review.
sudo -u mediaflow -g media /opt/mediaflow/venv/bin/mediaflow \
  --config /etc/mediaflow/config.toml status --json
sudo -u mediaflow -g media /opt/mediaflow/venv/bin/mediaflow \
  --config /etc/mediaflow/config.toml queue --json
```

John must inspect at least: `action=remux`, preset, effective container/ext,
source and output video codec, `hvc1` for HEVC MP4, unchanged geometry/pixel
format, every audio/subtitle action and default/forced/language disposition,
sidecars, name/year/destination, warnings/drops, free-space implications and
`would_review`. Any unexpected encode action, dropped intended track, wrong
name, duplicate, HDR/10-bit/interlaced input, or uncertain identity is a stop.
A remux has a `copy-estimate`, not an encode backend speed row
(`src/mediaflow/plan.py:2327-2351`).

### 6.3 Live flip and watch

**HW-031 ordering:** before this real-library flip, run the separately
approved isolated scratch rehearsal described in section 4.2: a disposable
remux, `dry_run=false` only in that scratch configuration, and a real Jellyfin
transcode. Record that the remux refuses to start/queues **with the specific
`jellyfin-transcoding` reason** (an unrelated capability hold is not evidence
for HW-031), stop the transcode, and accept the evidence before returning to
the real configuration. Dry-run alone cannot test the start gate. The scratch kit already distinguishes
one-disposable-job live drills from real-library enablement
(`docs/FIRST_RUN.md:82-88`); this remux rehearsal is part of the proposed
waiver, not an additional authorization.

Only after the **pre-live** prerequisites in sections 1–5 and the dry-run
review are accepted (execution/acceptance checks remain pending):

```sh
# NOT AUTHORIZED: manually edit the one live key to dry_run=false; no other key.
sudoedit /etc/mediaflow/config.toml

# NOT AUTHORIZED: confirm the daemon logged/applied the global flip and that no
# encode preset/folder appeared. Do not edit config again during the job.
sudo -u mediaflow -g media /opt/mediaflow/venv/bin/mediaflow \
  --config /etc/mediaflow/config.toml status --json
journalctl -u mediaflow.service -b --no-pager -n 200
find /srv/media/_pipeline/convert/movies -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort
# Expected only: keep-remux-mp4 and keep-remux-mkv.
```

`dry_run` is live and the flip is logged (`src/mediaflow/config.py:453`;
`src/mediaflow/daemon.py:260-266`). Watch job state, progress, journal, AC and
thermal events, Jellyfin-transcoding holds, free space, restart count, output
verification, marker order, publish and trash manifest. The separately
approved HW-031 scratch transcode must already be finished. Do not run other
media workloads or calibration/probes concurrently with this real-library job;
the engine uses an exclusive operation slot and treats a busy slot as deferral
(`src/mediaflow/engine.py:1721-1743`).

For a controlled stop:

```sh
# NOT AUTHORIZED: request controlled daemon shutdown; do not kill ffmpeg or
# remove work manually. Review recovery before any restart.
sudo systemctl stop mediaflow.service
```

SIGTERM requests shutdown through the daemon (`src/mediaflow/daemon.py:147-160`).
An accepted shutdown wins over late success and suppresses the next stage;
partial output is removed through the supervised recovery path
(`src/mediaflow/engine.py:976-1039,1089-1112`). HW-034 requires doing this once
during remux and once during verification on disposable jobs, then recording
the actual resulting state rather than assuming it.

### 6.4 Post-publish review and reversal

Confirm the published output hash/manifest, intended streams, one Jellyfin
entry, Direct Play/`hvc1`, and exactly one original in the job's trash folder.
Do not manually move or delete anything in `movies/`; the runbook requires the
restore/REVIEW paths so DB and marker state stay coherent
(`docs/RUNBOOK.md:150-173`).

```sh
# NOT AUTHORIZED: verify the code-derived other-read expectation on the actual
# sacrificial publish. Expected: folder 2775; video/marker/sidecars 0664.
find /srv/media/movies/<Title-Year> -maxdepth 1 \
  -exec stat -c '%a %U:%G %A %n' '{}' +
```

Any restrictive mode is a stop for evidence review, not something to chmod
silently. Then verify Jellyfin readability and Direct Play as required above.

For the approved HW-041 reversal drill:

```sh
# NOT AUTHORIZED: restore only the identified DONE sacrificial job.
sudo -u mediaflow -g media /opt/mediaflow/venv/bin/mediaflow \
  --config /etc/mediaflow/config.toml restore <job-id>
```

Restore verifies the original and published hash, records an intent, moves the
published folder to a separate trash destination and the original to inbox,
and commits RESTORED (`src/mediaflow/engine.py:3124-3206`). Re-dropping the same
entry under a remux preset must create a new job ID while RESTORED history stays
visible (`docs/SPEC.md:90-94`; `src/mediaflow/engine.py:633-648`). This is the
recommended second use of the first sacrificial file, not a new real title.

After the accepted one/two-file scope, manually restore `dry_run = true`
(**NOT AUTHORIZED**), confirm the logged flip and empty active queue, and leave
all three encode presets disabled. Any unexpected failure stops expansion and
preserves the original/evidence for review.

## 7. When the full requirement returns

The waiver expires before any of the following:

- enabling `1080p-balanced-mp4`, `1080p-small-mp4`, `720p-small-mp4`, or the
  experimental x265 preset;
- creating an encode convert folder, moving a review to an encode preset, or
  processing any non-sacrificial/batch title;
- enabling TMDb, notifications, append-TMDb-id, timers, mid-job live reload, or
  any other feature marked conditional above;
- claiming that deferred power-loss, GPU encoder, calibration, colour-box,
  speed-table or reload checks passed.

At that point the ordinary rules return: the QUESTIONS list must be clear (no
unchecked items) and every required registry item must be verified by John's
recorded on-box evidence before real-library encode enablement
(`docs/QUESTIONS.md:1-11`; `docs/RUNBOOK.md:32-45`;
`docs/FIRST_RUN.md:120-125`). Encode-specific doctor /
capability, rate-control, resource, SIGSTOP/GPU, power-loss, calibration,
colour/`colr`, speed-table, reload and direct-play evidence is still required.
Create an encode folder only as part of that separately approved preset
activation. SIZE-1/SIZE-2 remux fallbacks are not a way around the encode gate:
SIZE-2 occurs only after an encode (`docs/SPEC.md:130-136`;
`src/mediaflow/engine.py:1634-1653`).

## 8. Blank CHECKPOINT 3 acceptance record

| Decision/evidence | Required entry | Recorded value |
|---|---|---|
| Permission option | Route C (`chgrp media` on movies) recommended, route A (ACL package + movies ACL) alternative, or route B explicitly rejected/accepted with its account-or-unit group choice; root/movies/music/tv metadata, group membership, package simulation, mount/device review, and John's separate pipeline hand-off decision referenced | |
| Initializer | Dry-run output, numeric UID/GID, apply output; under C root remains `john:jellyfin 755`, movies becomes `john:media 2775`, music remains `john:agentwork 2775`, tv remains `john:john 775`, and pipeline children are `mediaflow:media 2775`; under A movies instead remains `john:agentwork 2775` with effective `user:mediaflow:rwx`; no other pre-existing metadata silently normalized; full pipeline/library inventory, matching device IDs, byte-level free space, and John's effective access to both preset folders accepted | |
| Two-folder proof | Exactly two remux folders; three encode presets disabled; only reviewed remux PLANNED job(s), no encode/later-state job | |
| Bootstrap resolution | Separate design/approval and evidence that no global hold blocks the remux | |
| Waiver | John's explicit approval, date, revision, expiry | |
| Dry-run plan | Full plan reviewed; action/container/streams/name/sidecars accepted | |
| Required HW items | Evidence reference for every Required row; no self-marked verification | |
| Stop/recovery | HW-034 and HW-042 actual outcomes | |
| Publish/client | Hash/manifest, actual folder/video/marker/sidecar modes (2775/0664 expected), one Jellyfin entry, Direct Play and `hvc1` where applicable | |
| Restore/re-drop | Original restored, fresh job ID, RESTORED history retained | |
| Exit from waiver | `dry_run=true` restored; encode presets still disabled; timers off | |
