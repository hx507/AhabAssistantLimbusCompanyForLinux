# Merging upstream changes into the Linux fork

This document is for maintainers and AI agents working on
`hx507/AhabAssistantLimbusCompanyForLinux`.

- Fork: <https://github.com/hx507/AhabAssistantLimbusCompanyForLinux>
- Upstream: <https://github.com/KIYI671/AhabAssistantLimbusCompany>
- Target branch: `main`
- Contribution guide: `UPSTREAM_CONTRIBUTIONS.md`
- This fork is Linux-first source-run; Windows backends are retained for upstream compatibility.

## Architecture

The fork keeps upstream task logic and separates platform-specific window,
screenshot and input code.

| Area | Upstream location | Fork location |
|------|-------------------|---------------|
| Window handle | `module/game_and_screen/screen.py` | `screen.py` facade → `handle_windows.py`, `handle_linux.py` |
| Screen/display | `module/game_and_screen/screen.py` | `linux_x11.py` (X11 display/window/XTest), `kwin_capture.py` (gamescope screenshots) |
| HDR | `module/game_and_screen/hdr.py` | `hdr.py` facade → `hdr_windows.py` (Linux returns no HDR info) |
| Input | `module/automation/input_handlers/input.py` | `input.py` facade → `input_windows.py`, `input_linux.py` |
| Screenshot | `module/automation/screenshot.py` | Same file; Windows functions + Linux `take_screenshot_x11` branch |
| Game process detection | `game.py`, `utils/utils.py`, `tasks/base/retry.py` | `utils/process_utils.py` shared matcher |
| Platform extras | `main.py`, toasts, system layer, updater | Linux guards/branches in the same files and `module/system/{power,scheduler,secret_store}.py` |

Important invariants:

- `screen.py`, `input.py` and `hdr.py` are **platform facades**. Do not move
  Windows implementation code back into them without keeping the Linux imports
  working.
- Upstream changes to Windows window/input/HDR behavior should be applied to
  `handle_windows.py`, `input_windows.py`, and `hdr_windows.py`.
- Upstream changes to screenshot behavior may need to be applied to both the
  Windows functions and the Linux branch in `screenshot.py`.
- Keep Linux files (`linux_x11.py`, `handle_linux.py`, `kwin_capture.py`,
  `input_linux.py`, `process_utils.py`) unless an upstream API change requires
  adaptation.
- Spring Cultivation BokGak is treated as a **regular rerun**: the new cover is
  mapped to the existing `spring` / `琢春` key and weight in the normal list,
  like Miracle in District 20 and the other BokGak packs. Do not add a separate
  `cultivationbokgak` / `琢春复刻` key, hard-list entry, or hard-first matching
  order for this pack; that approach was tried and deferred. A future rerun that
  genuinely needs a different weight must be designed separately because
  upstream matching is first-match-by-list-order. The fork's local example sets
  `spring` / `琢春` / `切琢` to `10` so both the original and rerun are
  prioritized; the upstream contribution branch keeps upstream's `-4` default.
  This `10` is **temporary for the current event** (about 25 days, ending around
  2027-01-06); restore all three to `-4` after the event. Do not include the
  fork's weight change in the upstream PR.
- Upstream contributions keep upstream's first-match matcher. For a regular
  rerun, reuse the original normal key and only swap the cover; do not port
  fork-only matcher or ordering changes. See `UPSTREAM_CONTRIBUTIONS.md`.
- Team formation must keep the delayed reset-dialog check and the
  `teams/selected.png` verification. The 「要重置编队顺序吗？」 dialog can appear
  several seconds after the reset click while the formation screen is still
  loading; a single 0.5s template check misses it and the dialog then swallows
  sinner clicks, leaving only part of the configured team selected.
- Enkephalin conversion must keep the cancel-button-relative confirm fallback in
  `_click_enkephalin_confirm`. The old `enkephalin_confirm_assets.png` template
  now scores around 0.3; without the fallback the code clicks cancel and reports
  success without converting stamina.
- Manual stop uses `STOP_EVENT` checked by `take_screenshot`, input wrappers and
  pause waits. Keep the cooperative stop: hard `QThread.terminate()` while the
  game window is gone can freeze AALC in a screenshot-failure loop. Manual stop
  also runs the configured after-completion actions (exit game / exit AALC) in a
  background thread.
- `userStopError` intentionally inherits `BaseException`, so task-level
  `except Exception` recovery blocks cannot swallow a manual stop and restart
  the loop. Keep an explicit `except userStopError: raise` where a broad catch
  is unavoidable, and keep `wait_pause()` in `take_screenshot` so pause also
  works while the worker is between input actions. Do not reintroduce bare
  `except:` in task loops: it catches `BaseException` and would swallow the
  stop; use `except Exception:` for OCR/parse recovery.
- Input humanization is optional (`humanize_input`, default false) and lives in
  `module/automation/humanize.py`. Keep click offsets inside the target,
  drag-path wobble small, and delays bounded; do not add extra pauses inside
  tight timed battle/retry sequences without a per-action profile.
- Named-team selection on Linux must keep the `mouse_scroll_at` wheel path in
  `select_battle_team`. The team list is a small scroll container; XTest swipe
  gestures under gamescope are flaky and can overshoot `编队#N`, while the wheel
  over the list is reliable. Reset to the top with wheel-up, then scan down in
  two-notch steps and OCR the left column.
- Reward claiming must keep `click_claim_reward_confirm`. The old
  `claim_rewards_confirm_assets.png` template is inverted (light check on dark
  background) versus the current beige confirm button, scoring around 0.4. The
  fallback OCRs 「是否领取奖励？」/“Claim the rewards” and clicks the old template
  center; without it the bot reopens the claim dialog forever.
- `Automation.click_element()` returns a success bool, not coordinates. If a
  follow-up action needs the match position, call `find_element()` first, as the
  upstream tutorial back-button fix does in `road_to_mir` and
  `select_battle_team`. Do not index the return value of `click_element()`.
- The image resource manifest can lag the app repository. A full exact-mirror
  sync may revert newly updated templates such as `home/back2_assets.png` to
  older versions; check the plan before applying a sync.
- Theme-pack selection: `mirror/theme_pack/theme_pack_features.png` matches the
  small red “Q” icon at the card’s top-right, not the card body. Drag from the
  card body (left-center or center offsets) and keep the slow
  `mouse_drag_stable` motion plus multiple retries; gamescope can drop fast XTest
  drag events. Dragging from the Q icon or with the old fast drag never
  reliably selects. The pack screen has **no back button**, so
  `back_init_menu` must select a pack (or the screen will reach the 90-second
  game restart path).

## Merge procedure

```bash
git remote add upstream https://github.com/KIYI671/AhabAssistantLimbusCompany.git  # once
git fetch upstream
git switch -c merge-upstream-YYYYMMDD
git merge upstream/main
```

Resolve conflicts with these rules:

1. **Platform guards stay.** `main.py` must keep the Windows-only DPI/pyuac
   guards; Linux must not import `pyuac`/`win32*`.
2. **Windows logic goes into `*_windows.py`.** If upstream edits the old
   monolithic `screen.py`/`input.py`/`hdr.py`, port those changes into the
   corresponding Windows file, not the facade.
3. **Linux behavior wins for Linux-only decisions.** Keep the Linux process
   matcher, XTest input, KWin screenshots, `notify-send`, systemd scheduling,
   Linux power actions, and Linux CDK encryption.
4. **Dependency markers stay.** Keep `sys_platform == 'win32'` markers for
   `pywin32`, `pyuac`, `windows-toasts`, and `PyAutoGUI`; keep
   `python-xlib`/`dbus-next` for Linux.
5. **Do not commit generated state.** `config.yaml*`, `logs/`, `update_temp/`,
   `image_resource_state.json`, `.venv/`, and theme-pack files are ignored.

## Post-merge checks

```bash
uv lock
uv sync --frozen
uv export --no-hashes --no-annotate --no-dev --format requirements-txt > requirements.txt
uv run python scripts/check_ruff.py
uv run pytest -ra
```

Then run the app and check:

1. The game is detected inside gamescope (nested display `:N`, not the desktop
   display).
2. A screenshot is not black and has the expected 16:9 client size.
3. Mouse, keyboard and text input work without stealing desktop focus.
4. `back_init_menu()` or the reward/mail flow completes.
5. Resource sync uses system `7z` and does not accidentally delete local-only
   images unless an exact mirror is intended.
6. No `窗口句柄无效` spam and no platform import errors in `logs/debugLog.log`.

## Linux-specific pitfalls

- **Do not re-add `assets/binary/7za.exe`.** Linux uses system
  `7z`/`7za`/`7zr`; the bundled Windows binary is not executable here.
  `utils/archive_7z.py` skips it on Linux.
- **`st_birthtime` does not exist on Linux.** Keep the
  `module/config/config.py` fallback (`st_mtime`).
- **Linux CDK encryption is not DPAPI.** Keep the base64 `linux:` wrapper in
  `module/system/secret_store.py`; do not replace it with `win32crypt` only.
- **`app/windows_toast.py` must keep the Linux `notify-send` branch.**
- **`module/system/scheduler.py` must keep `LinuxSystemdScheduler`** (systemd
  user timers + XDG autostart).
- **`module/system/power.py` must keep the Linux `systemd-inhibit` keep-awake
  and `systemctl`/`loginctl` power branches. `module/system_actions.py` must
  keep Linux after-completion exit-game/exit-AALC behavior.**
- **`module/update/check_update.py`** skips program auto-update on Linux but
  allows image resource sync to continue.
- **`module/resource_sync/service.py`** uses GitHub-first `Auto` on Linux;
  keep Gitee as fallback.
- **Process matching must use `utils/process_utils.py`.** Do not match any
  command-line argument containing `LimbusCompany.exe`; Steam/Proton launch
  helpers would be killed as if they were the game. Match only the **basename**
  of `cmdline[0]` and exclude the current PID: the AALC directory name contains
  `LimbusCompany`, so full-path matching can make AALC terminate itself during
  the exit-game action and leave the game running.
- **`app/__init__.py`** has platform-specific input-mode labels. Keep the Linux
  options (`background`, `foreground`).
- **`scripts/check_ruff.py`** has a legacy allowlist. Add new files only if
  they are intentionally legacy; otherwise keep them lint-clean.
- **`UPSTREAM_MERGE.md`** is tracked. `AGENTS.md`/`CLAUDE.md` are intentionally
  ignored by `.gitignore`; do not rely on them for repository notes.

## Release packaging

- **`main.spec` is shared with Windows.** Keep Windows-only options
  (`uac_admin`, `.ico`) behind `sys.platform == "win32"`; do not add a separate
  Linux spec unless the shared one becomes unmaintainable.
- **`scripts/build_linux.py` is the Linux packager.** It copies `assets`,
  translations, README/LICENSE and the version marker, then writes
  `dist/AALC_<version>_linux_x86_64.tar.zst`.
- **Release builds run headless.** `pynput` selects its X11 backend at runtime
  and its PyInstaller hook imports the backend while collecting submodules; a
  build without `DISPLAY` silently drops `pynput.keyboard._xorg` unless
  `main.spec` force-includes the X11 modules. `scripts/smoke_test_linux.sh`
  starts the extracted archive under Xvfb in CI, so keep that step.
- **Do not import `playsound3` at module load on Linux.** It probes
  `gst-play-1.0` while importing, and PyInstaller's bundled
  `LD_LIBRARY_PATH` can make the child exit 127. Play the optional sound
  through `gst-play-1.0` with a sanitized environment, or skip it.
- **Test the archive, not only `dist/AALC`.** The smoke test extracts the
  archive and checks that the GUI is still alive after startup; it catches
  missing dynamic imports and startup-only failures that a source run would
  not.
- **Manual Linux releases use `V*-linux*` tags** and
  `.github/workflows/release-linux.yaml`. The workflow runs ruff/pytest, builds
  on Ubuntu 22.04 (glibc 2.35), smoke-tests the archive, removes obsolete
  assets, and publishes the latest full release with a SHA-256 file. The
  upstream Windows `release.yaml` explicitly ignores these tags. Cut manual
  releases only when requested; do not tag every fix.
- **Nightly builds use `.github/workflows/nightly-linux.yaml`** on a 02:00
  Asia/Shanghai schedule. They publish the rolling `linux-nightly` prerelease
  with the fixed asset `AALC_nightly_linux_x86_64.tar.zst`; this tag does not
  match the manual `V*-linux*` release workflow.
- **Fork-only workflow guards** keep Windows/MirrorChyan publishing on the
  upstream repository. Do not remove `if: github.repository ==
  'KIYI671/AhabAssistantLimbusCompany'` from `ci.yaml`,
  `image_resource_publish.yaml`, or `mirrorchyan_release_note.yml`.
- **Do not bundle system tools** (`gamescope`, `7z`, Steam/Proton, GPU drivers)
  in the release. Document them in the release notes and build guide instead.
- **Update both languages** of `README`, `How_to_use`, and the build guide when
  a user-facing feature changes. Release notes live in
  `.github/release-notes-linux.md`.

## Resource images

The app repository and the separate `AALCImageResources` repository can be at
different revisions. Exact-mirror sync may delete local-only images (for
example Schemacraft assets). Before applying a resource sync, check the plan.
To restore the local git state:

```bash
git checkout -- assets/images
```

Do not commit unintended `assets/images` deletions unless the mirror result is
intended.

## Current baseline

- Linux backend commit: `445007d feat(linux): add gamescope/X11 Linux backend`
- Rules and paths above are based on that commit. Update this section when the
  platform architecture changes.
