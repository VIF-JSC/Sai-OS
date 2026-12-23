---
phase: 1
title: "Safe overlay ownership, 4K glass wallpaper and system defaults"
status: completed
priority: P1
effort: "1d"
dependencies: []
---

# Phase 1: Safe overlay ownership, 4K glass wallpaper and system defaults

## Goal

Make the light-blue liquid-glass wallpaper, regenerated at 4K, the default backdrop for the desktop, lock screen and `sai-hello`. Ship a darker-centre variant for the login screen. List the Sai wallpapers in Settings → Backgrounds. Make the pre-load background colour light. First, fix the existing ISO overlay ownership bug, because every later phase adds files through that overlay.

<!-- Red team: findings 1, 11, 15 applied. Validation: wallpaper source = regenerate at 4K; extras "Wallpapers in Settings" added. -->

## Context

- **Overlay ownership bug (red team Critical).** `builder/rootfs.sh:55` copies the overlay with `rsync -a "$src/" "$ROOTFS/"` and no `--chown`. Files keep the checkout user's uid, which becomes uid 1000 (the first installed user). Repo directories have mode 0775, and `rsync -a` also rewrites the attributes of existing parent directories. The disk path already does this correctly: `builder/disk.sh:128` uses `rsync -a --chown=root:root`.
- **Who reads `default.png`:**
  - `99_sai.gschema.override:12,17,24`
  - `slick-greeter.conf:3`
  - `sai-theme-apply:21-22`
  - `sai-hello:28`
  - `20-appearance.sh:86,93`
  - `tests/test_configs.py:51-57`
  - `docs/REBRAND.md:87`, which states 2000×1121

  `00-sai-desktop` does not read it. Replacing the *content* of `default.png` switches every reader at once.
- **Background colour.** `mint-artwork.gschema.override` sorts after `99_sai…` and sets `primary-color` / `secondary-color` to `#000000`. Our values in `99_sai` therefore never apply; the dconf system database does win. (Red team finding 11.)
- **Wallpaper sources.**
  - `brand/apply.py` needs four uncommitted designer sources in `brand/tmp/`, which does not exist. Running it also regenerates 66 Plymouth frames and every other wallpaper.
  - The only glass source today is `wallpaper-light-blue-clean.png`: 1920×1080, upscaled from a 1344×756 AI render (mean luminance 0.896, bottom strip 0.94).
- **Backgrounds picker.** Cinnamon's picker lists collections from `/usr/share/cinnamon-background-properties/*.xml`. Today only Mint's collection is listed (UI audit, `03-settings-backgrounds.png`).

## Files to Create / Modify

- Modify `builder/rootfs.sh:55`: change the copy to `rsync -a --chown=root:root --chmod=D755,Fgo-w "$src/" "$ROOTFS/"`. Add a `rootfs_validate` check that `stat -c %u` is 0 for `/etc/dconf`, `/usr/bin/sai-hello` and `/usr/share/sai`.
- Modify `brand/apply.py`: add a `--glass-only` mode. It needs only `brand/tmp/wallpaper-light-blue-glass-4k.png` and writes:
  - `default.png` (3840×2160, PNG)
  - `default.jpg`, `wallpaper.jpg` and `brand/wallpaper.jpg`
  - `greeter.png`: the same art with a soft radial darkening behind the centred login card (phase 4)

  It uses a plain cover-resize, not `wall()`'s logo crop. It does not touch spinner frames or other wallpapers.
- Create `brand/source/wallpaper-light-blue-glass-4k.png`, the committed glass source, so the build can be reproduced. Record its SHA-256 in `brand/source/SOURCES.md` along with its origin.
- Modify (regenerated binaries): `os/rootfs/usr/share/backgrounds/sai/default.png`, `default.jpg`, `wallpaper.jpg` and `brand/wallpaper.jpg`.
- Create `os/rootfs/usr/share/backgrounds/sai/greeter.png`.
- Create `os/rootfs/usr/share/cinnamon-background-properties/sai.xml`. It lists `default.png` (Sai Glass Light), `sai-light.png`, `sai-dark.png`, `sai-wallpaper.png` and `wallpaper2.png`, each with a name.
- Modify `os/rootfs/etc/dconf/db/local.d/00-sai-desktop`: add `[org/cinnamon/desktop/background]` and `[org/gnome/desktop/background]` with `primary-color='#EAF4FF'`, `secondary-color='#DCEEFF'` and `color-shading-type='solid'`. Delete the dead colour keys from `99_sai.gschema.override`.
- Modify `docs/REBRAND.md:87` (size) and `tests/test_configs.py:51-57`, if the asserted path or size changes.
- Create `tests/test_liquid_glass.py` with:
  - `WallpaperTests`: `default.png` is at least 3840 px wide; mean luminance is above 0.75; the bottom 10% strip is above 0.80; `greeter.png` exists and its centre is darker than its edges. Skip if PIL is missing.
  - `OverlayOwnershipTests`: `builder/rootfs.sh` uses `--chown=root:root`.
  - `BackgroundsTests`: every file in `sai.xml` exists in the overlay.

## Tasks & Steps

1. **Ownership fix first.** Change `rootfs.sh:55`, add the validation, and note in the phase report that already-built ISOs carry the bug.
2. **Regenerate the wallpaper at 4K.** Use `/ak-ai-artist` with `wallpaper-light-blue-clean.png` as the reference. Keep the composition, palette, empty left side and bright bottom strip, and add no logo or text. Show the candidate to the user, then commit it to `brand/source/`.
3. **Write `--glass-only`, then run it.** Also produce `greeter.png`. The darkening is a radial ellipse, about 60% of the screen, centred, reaching about 35% darker at the centre. Tune it in phase 4 against measured contrast.
4. **Wire the defaults.** Write `sai.xml` and the dconf colours. Delete the shadowed keys.
5. **Write the tests.** Then run `make test`.

## Verification

- `make test` passes.
- `default.png` is 3840×2160 and visibly the same artwork as the backdrop in render 1. Compare them side by side at 1:1.
- Phase 8 checks on the built image:
  - `stat` shows `root:root` for overlay files;
  - Settings → Backgrounds lists the Sai collection;
  - the background colour shown before the wallpaper loads is light.

## Risk Assessment

- **The AI regeneration drifts from the approved preview.** Signal: the user rejects the candidate. Response: iterate the prompt, or fall back to a designer export. In both cases the phase waits; no replan is needed.
- **The ownership fix changes the mode of overlay executables.** `Fgo-w` only removes group/other write, so execute bits survive. The builder's `test -x` checks catch any regression.
- **Licensing of an AI-generated image.** Record its origin in `brand/source/SOURCES.md` and in `CREDITS.md` (phase 8).
- **Rollback.** Revert the binaries and `sai.xml`. The ownership fix stays, because it corrects an existing bug.

## Implementation notes

Deviations from the text above, recorded during implementation:

- The 4K wallpaper is the approved light-blue render upscaled with Real-ESRGAN (`brand/source/SOURCES.md`), not a fresh generation; the project owner chose this.
- The overlay copy runs `rsync --chown=root:root --chmod=D755,Fgo-w --exclude=__pycache__`, and the build validation fails on any non-root-owned system path.
