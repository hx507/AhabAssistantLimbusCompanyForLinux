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
2. Add the weight/OCR key to `assets/config/theme_pack_list.example.yaml`:
   - Normal pack: `theme_pack_list` and `theme_pack_list_cn`.
   - Hard-only pack: `theme_pack_list_hard` and `theme_pack_list_hard_cn`.
   - A rerun/BokGak pack that has a different weight from the original needs a
     separate key. Do not reuse the original keyword; otherwise the original
     keyword wins and gives the rerun the wrong weight.
3. Add the interface mappings in `app/theme_pack_setting_interface.py`:
   - `THEME_PACK_NAME_MAP` or `THEME_PACK_HARD_NAME_MAP` for the Chinese display
     name.
   - `CN_OCR_ALTERNATIVES` when the Chinese client can fall back to the English
     pack name.
   - `THEME_PACK_IMAGE_MAP` or `THEME_PACK_HARD_IMAGE_MAP` for the cover file.
4. Add tests in `tests/test_theme_pack_catalog.py`:
   - The key is in the expected normal/hard section.
   - The original and rerun names map to different keys.
   - The cover and display mappings exist.
   - Existing hard packs still match correctly after the order change.
5. Run the checks described below.

## Matching order and wrapped names

Upstream uses first-match-by-dict-order for theme-pack OCR. For hard mode,
`Theme_pack_list.build_setting_key` returns the hard list first and
`get_effective_theme_pack_list` merges with `setdefault`, so hard weights win
while hard keywords are checked before normal keywords.

`Automation._find_target_in_ocr_dict` keeps that order, but also falls back to
the concatenated OCR text when a card name is split across lines (e.g.
`Spring Cultivation` / `BokGak`). This is generic behavior for every hard-only
pack; do not add a special case for `cultivationbokgak`.

The fork's own `main` branch intentionally uses a longest-keyword matcher. Do
not port that matcher into the upstream branch unless upstream asks for it.

## Worked example: Spring Cultivation BokGak

The pack is hard-only (`切磋琢春 复刻` / `Spring Cultivation BokGak`) and has a
different weight from the original `spring` / `琢春` pack.

- Upstream branch: `feat/spring-cultivation-bokgak`
- Base: `upstream/main` (`a742895`)
- Local commit: `33d3fef` (`feat(theme-pack): add Spring Cultivation BokGak`)
- Files:
  - `assets/app/theme_packs/Spring Cultivation BokGak.png`
  - `assets/config/theme_pack_list.example.yaml`
  - `app/theme_pack_setting_interface.py`
  - `module/automation/automation.py` (wrapped-name fallback)
  - `module/config/config.py` (hard-first effective list)
  - `tests/test_theme_pack_catalog.py`
- Not pushed and no PR while this note was written. The branch lives in the
  main repo; the worktree at `/tmp/opencode/aalc-upstream-bokgak` is temporary.
- Local checks: ruff passed; `tests/test_theme_pack_catalog.py` had 17 passed
  and 1 skipped (the matcher test skips on Linux because upstream's input
  backend imports `pyautogui`).

Hard-first matching exposed an existing collision: the hard keyword `pride`
also matched the normal cover `Vain Pride`. The hard key was made more specific
(`tyrannical`) and `test_hard_keywords_do_not_shadow_normal_pack_names` now
guards the whole hard list against normal cover/display names. This is part of
the same generic order change, not a special case for the new pack.

The hard-first merge and wrapped-name fallback are general improvements, not
pack-specific exceptions. Any future hard-only pack with its own key behaves the
same way.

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

Upstream CI runs on Windows. The full matcher test imports the Windows input
backend, so on Linux it is skipped with `pytest.importorskip("pyautogui")`; the
catalog tests still run. Windows CI will execute the matcher test.

## Opening the PR (only when approved)

1. Push the branch to the fork:
   `git push -u origin feat/<name>`
2. Open a PR against `KIYI671/AhabAssistantLimbusCompany:main` from
   `hx507/AhabAssistantLimbusCompanyForLinux:feat/<name>`.
3. Keep the PR body focused on the user-visible change, the matching-order
   behavior, and the tests. Mention that the branch was tested on the Linux
   fork's environment and that Windows CI covers the input backend.
4. Do not add fork-only documentation or Linux backend changes to the PR.

## Resource sync caveat

Pack covers are not part of `AALCImageResources`. If a change also touches
`assets/images` OCR templates, the resource manifest/package may need a separate
upstream update; do not assume the app-repo image will be distributed by sync.
