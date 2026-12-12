# Contributing changes back upstream

This fork is Linux-first, but some fixes and data additions are useful to
`KIYI671/AhabAssistantLimbusCompany`. Keep upstream contributions on a separate
branch created from `upstream/main`.

## Ground rules

- Branch from `upstream/main`, never from the fork's `main`.
- Include only the upstream-relevant files. Do **not** include:
  - `UPSTREAM_MERGE.md` or `UPSTREAM_CONTRIBUTIONS.md`
  - Linux backend files (`linux_x11.py`, `handle_linux.py`, `input_linux.py`, ...)
  - fork-specific docs, tests, or fixes that depend on Linux-only code.
- Follow upstream's existing formats, naming, and tests.
- Keep the upstream diff minimal and generic. Do not special-case one pack in
  matcher/config logic; add data/mappings the same way as any other pack.
- Do not push the branch or open a PR until the user explicitly asks.

## Theme pack storage

| Item | Upstream location |
|------|-------------------|
| Pack weights and OCR keywords | `assets/config/theme_pack_list.example.yaml` |
| Pack cover art | `assets/app/theme_packs/<English name>.png` |
| Display names, OCR aliases, cover mapping | `app/theme_pack_setting_interface.py` |
| Catalog/mapping tests | `tests/test_theme_pack_catalog.py` |
| OCR templates for the pack-selection screen | `assets/images/default/share/mirror/theme_pack/` |

`KIYI671/AALCImageResources` (`manifest.json` + `packages/images.7z`) mirrors
`assets/images`, but it does **not** contain theme-pack covers. Pack covers
belong in the main app repository.

## Adding or maintaining a theme pack

1. Add the cover to `assets/app/theme_packs/` using the English pack name as the
   filename. Existing covers are 380x690 RGBA with a transparent background.
2. For a **regular rerun/BokGak** (same priority as the original):
   - Reuse the original normal-list key and weight. Do not add a new YAML key.
   - Point `THEME_PACK_IMAGE_MAP` (or the Chinese image map) at the rerun
     cover.
   - Remove the original cover if it is no longer shown, matching existing
     rerun packs such as Miracle in District 20.
3. Only if a rerun genuinely needs a different weight:
   - It needs a separate key plus a matching-order or matcher change.
   - Treat that as a separate design; do not bolt it onto a regular rerun. The
     `cultivationbokgak` experiment was deferred for this reason.
4. Add tests in `tests/test_theme_pack_catalog.py`:
   - Add the original/rerun pair to
     `test_rerun_theme_packs_share_the_original_keyword`.
   - The cover and display mappings exist.
5. Run the checks described below.

## Matching behavior

Upstream uses first-match-by-dict-order. For a regular rerun, the shared
original keyword matches both the original and rerun names, so no order change
is needed. The fork also uses upstream's first-match matcher again; do not
reintroduce a longest-keyword matcher or hard-first merge for this pack.

## Worked example: Spring Cultivation BokGak

Treated as a regular rerun:

- Reuses `spring` / `琢春`; the upstream branch keeps the existing `-4` weight.
- The cover is `Spring Cultivation BokGak.png`.
- `Spring Cultivation.png` is removed because the shared key now shows the
  rerun cover, matching the other BokGak packs.
- No YAML, matcher, config, hard-list, or collision changes.

The fork's local `theme_pack_list.yaml` and
`assets/config/theme_pack_list.example.yaml` use `10` because the user wants
both the original and rerun prioritized. This is **temporary for the current
event** (about 25 days, ending around 2027-01-06); restore `spring`, `琢春`,
and `切琢` to `-4` afterwards. The weight change is fork-only; do not add it to
the upstream PR.

Branch:

- `feat/spring-cultivation-bokgak`
- Base: `upstream/main` (`a742895`)
- Commit: `663746b` (`feat(theme-pack): add Spring Cultivation BokGak cover`)
- Files:
  - add `assets/app/theme_packs/Spring Cultivation BokGak.png`
  - delete `assets/app/theme_packs/Spring Cultivation.png`
  - change one `THEME_PACK_IMAGE_MAP` line in
    `app/theme_pack_setting_interface.py`
  - add English and Chinese matching cases in
    `tests/test_theme_pack_catalog.py`
- Checks: ruff passed; 14 catalog tests passed.
- PR opened: <https://github.com/KIYI671/AhabAssistantLimbusCompany/pull/1082>
- PR status as of 2026-12-12: open, 1 commit, 4 files. The CI run is
  `action_required` because GitHub is waiting for a maintainer to approve the
  first-time contributor workflow; no code change is needed for that.

Review link:

<https://github.com/hx507/AhabAssistantLimbusCompanyForLinux/compare/a742895...feat/spring-cultivation-bokgak>

The earlier `fix/tyrannical-pride-keyword` branch and the hard-first/separate-key
experiment are not part of this change. The branch may still exist in the fork
for reference, but it is not a prerequisite.

## Checks

```bash
# Create a worktree from the real upstream, not from the fork's main.
git worktree add -b feat/<name> /tmp/opencode/<name> upstream/main
cd /tmp/opencode/<name>

# Use the fork venv; the worktree itself has no .venv.
/home/d0048/Desktop/LimbusAutomation/AhabAssistantLimbusCompanyForLinux/.venv/bin/python \
  -m py_compile module/automation/automation.py module/config/config.py \
  app/theme_pack_setting_interface.py

/home/d0048/Desktop/LimbusAutomation/AhabAssistantLimbusCompanyForLinux/.venv/bin/python \
  scripts/check_ruff.py

/home/d0048/Desktop/LimbusAutomation/AhabAssistantLimbusCompanyForLinux/.venv/bin/python \
  -m pytest -q tests/test_theme_pack_catalog.py
```

The regular BokGak test only reads the YAML and interface data, so it runs on
Linux and Windows. Upstream CI still runs the full suite on Windows.

## Opening the PR (only when approved)

1. Push the branch to the fork:
   `git push -u origin feat/spring-cultivation-bokgak`
2. Open a PR against `KIYI671/AhabAssistantLimbusCompany:main` from
   `hx507/AhabAssistantLimbusCompanyForLinux:feat/spring-cultivation-bokgak`.
3. Keep the PR body focused on the cover swap and the shared-keyword tests.
   Mention that the change follows the existing BokGak pattern.
4. Do not add fork-only documentation or Linux backend changes to the PR.

## Resource sync caveat

Pack covers are not part of `AALCImageResources`. If a change also touches
`assets/images` OCR templates, the resource manifest/package may need a separate
upstream update; do not assume the app-repo image will be distributed by sync.
