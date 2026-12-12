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

Two stacked local branches:

| Branch | Commit | Base | Purpose |
|--------|--------|------|---------|
| `fix/tyrannical-pride-keyword` | `b26d518` | `a742895` | standalone keyword collision fix |
| `feat/spring-cultivation-bokgak` | `8ab4ae0` | `b26d518` | new hard-only pack |

The fix commit is first and independent:

- `assets/config/theme_pack_list.example.yaml`: hard keyword `pride` ->
  `tyrannical`.
- `app/theme_pack_setting_interface.py`: hard name/cover mappings follow the
  rename.
- `tests/test_theme_pack_catalog.py`: Vain Pride / Tyrannical Pride match cases
  plus `test_hard_keywords_do_not_shadow_normal_pack_names`.
- Checks: ruff passed; 15 catalog tests passed.

The feature commit is stacked on the fix and adds:

- `assets/app/theme_packs/Spring Cultivation BokGak.png`
- the new hard-only YAML keys and UI mappings
- `module/automation/automation.py` wrapped-name fallback
- `module/config/config.py` hard-first effective list
- the new pack, matching-order, and matcher tests
- Checks: ruff passed; 17 catalog tests passed, 1 skipped (the matcher test
  skips on Linux because upstream's input backend imports `pyautogui`; Windows
  CI runs it).

If the fix PR is merged first, rebase `feat/spring-cultivation-bokgak` onto
`upstream/main`; only the feature commit remains. If both are submitted
together, open the fix PR first and stack the feature PR on it. The branches
are pushed to the fork for review; no PR has been opened. The branches live in
the main repo; the worktree at `/tmp/opencode/aalc-upstream-bokgak` is
temporary.

Review links:

- Feature-only:
  <https://github.com/hx507/AhabAssistantLimbusCompanyForLinux/compare/b26d518...feat/spring-cultivation-bokgak>
- Fix + feature:
  <https://github.com/hx507/AhabAssistantLimbusCompanyForLinux/compare/a742895...feat/spring-cultivation-bokgak>
- Collision fix only:
  <https://github.com/hx507/AhabAssistantLimbusCompanyForLinux/compare/a742895...fix/tyrannical-pride-keyword>

The collision fix is separate because it is valid on its own: under hard-first
or longest-keyword matching, `pride` also matches the normal **Vain Pride**
(`虚张声势`) pack and would apply the hard **Tyrannical Pride** (`自以为`)
weight there. The guard test protects all hard keywords against normal cover and
display names. It is not a special case for Spring Cultivation BokGak.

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

## Opening the PRs (only when approved)

1. Push both branches to the fork:
   `git push -u origin fix/tyrannical-pride-keyword`
   `git push -u origin feat/spring-cultivation-bokgak`
2. Open the fix PR first, against `KIYI671/AhabAssistantLimbusCompany:main`
   from `hx507/AhabAssistantLimbusCompanyForLinux:fix/tyrannical-pride-keyword`.
3. Open the feature PR from `hx507/AhabAssistantLimbusCompanyForLinux:feat/spring-cultivation-bokgak`.
   Keep it stacked on the fix branch while the fix is under review; if the fix
   merges first, rebase the feature branch onto `upstream/main` so the feature
   PR contains only the new-pack commit.
4. Keep each PR body focused on its own change. Mention that the branch was
   tested on the Linux fork's environment and that Windows CI covers the input
   backend.
5. Do not add fork-only documentation or Linux backend changes to either PR.

## Resource sync caveat

Pack covers are not part of `AALCImageResources`. If a change also touches
`assets/images` OCR templates, the resource manifest/package may need a separate
upstream update; do not assume the app-repo image will be distributed by sync.
